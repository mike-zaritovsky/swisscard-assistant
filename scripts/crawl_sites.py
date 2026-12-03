"""Crawl the Swisscard websites into the assistant's knowledge base.

Renders each page in Chromium (the product finder and some page parts are built by
JavaScript), keeps the main content as Markdown, and writes one JSON record per page to
``examples/swisscard_demo/data/raw/pages.jsonl``. Image URLs are kept per page;
``scripts/build_knowledge.py`` turns the raw crawl into the cards
catalog and the search index.

    python scripts/crawl_sites.py            # full crawl
    python scripts/crawl_sites.py --max 20   # a quick sample
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import re
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlparse, urlunparse

from bs4 import BeautifulSoup
from markdownify import markdownify
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "examples" / "swisscard_demo" / "data" / "raw"
LANGS = ("en", "de")


@dataclass(frozen=True)
class Site:
    host: str
    # Path prefixes (after the language segment) that are crawled; empty means all.
    include: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()
    follow: bool = True  # follow links found on the site's pages
    max_pages: int = 400


SITES = [
    Site(
        "www.swisscard.ch",
        exclude=(
            "careers/job-vacancies",
            "online-privacy-statement/consent-management",
            "company/media/",
        ),
    ),
    Site(
        "www.miles-and-more-cards.ch",
        exclude=("online-privacy-statement/consent-management", "card-application"),
    ),
    Site("www.cashback-cards.ch", exclude=("apply",), max_pages=60),
    Site("www.getswisscard.ch", max_pages=40),
    Site(
        "www.americanexpress.ch",
        include=(
            "cards/private-customers-cards/platinum-card",
            "cards/private-customers-cards/gold-card",
            "cards/private-customers-cards/americanexpress-card",
            "karten/",
        ),
        follow=False,
        max_pages=10,
    ),
]

SEEDS = [
    *(f"https://www.swisscard.ch/{lang}" for lang in LANGS),
    *(f"https://www.miles-and-more-cards.ch/{lang}" for lang in LANGS),
    *(f"https://www.cashback-cards.ch/{lang}" for lang in LANGS),
    *(f"https://www.cashback-cards.ch/{lang}/cards" for lang in LANGS),
    *(f"https://www.getswisscard.ch/{lang}" for lang in LANGS),
    *(
        f"https://www.americanexpress.ch/{lang}/cards/private-customers-cards/{card}"
        for lang in LANGS
        for card in ("platinum-card", "gold-card", "americanexpress-card")
    ),
    # The German product finder links the Amex cards under their German paths.
    "https://www.swisscard.ch/de/privatkunden/produkte",
]

SKIP_EXT = re.compile(r"\.(pdf|jpe?g|png|gif|svg|webp|zip|docx?|xlsx?|ics|mp4)$", re.I)
NOISE = [
    "script", "style", "noscript", "header", "footer", "nav", "iframe", "form", "svg",
    "[class*=cookie]", "[id*=cookie]", "[class*=consent]", "[id*=onetrust]",
    "[class*=breadcrumb]", "[class*=skiplink]", "[class*=meta-nav]", "[class*=footer]",
]  # fmt: skip


def site_for(url: str) -> Site | None:
    host = urlparse(url).netloc
    return next((s for s in SITES if s.host == host), None)


def normalize(url: str) -> str | None:
    p = urlparse(url)
    if p.scheme not in ("http", "https") or "~" in p.path or SKIP_EXT.search(p.path):
        return None
    path = p.path.rstrip("/") or "/"
    return urlunparse(("https", p.netloc, path, "", "", ""))


def lang_of(url: str) -> str | None:
    seg = urlparse(url).path.strip("/").split("/")[0]
    return seg if seg in LANGS else None


def in_scope(url: str) -> bool:
    site = site_for(url)
    if site is None or lang_of(url) is None:
        return False
    rest = "/".join(urlparse(url).path.strip("/").split("/")[1:])
    if site.include and not any(rest.startswith(i) or not rest for i in site.include):
        return False
    return not any(x in rest for x in site.exclude)


def extract(html: str, url: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    title = (soup.title.get_text(strip=True) if soup.title else "").split("|")[0].strip()
    desc_tag = soup.find("meta", attrs={"name": "description"})
    description = desc_tag.get("content", "").strip() if desc_tag else ""
    alternates = {
        link["hreflang"]: normalize(urljoin(url, link["href"]))
        for link in soup.find_all("link", rel="alternate", hreflang=True, href=True)
        if link["hreflang"] in LANGS
    }
    main = soup.find("main") or soup.find(attrs={"role": "main"}) or soup.body or soup
    for sel in NOISE:
        for tag in main.select(sel):
            tag.decompose()
    links = []
    for a in main.find_all("a", href=True):
        href = urljoin(url, a["href"])
        text = a.get_text(" ", strip=True)
        if href.startswith("http") and text:
            links.append({"url": href, "text": text[:200]})
    images = []
    for img in main.find_all("img"):
        src = img.get("data-src") or img.get("src") or ""
        srcset = img.get("data-srcset") or img.get("srcset") or ""
        if srcset:  # take the widest candidate
            cands = [c.strip().split(" ") for c in srcset.split(",") if c.strip()]
            src = cands[-1][0] if cands else src
        if not src or src.startswith("data:") or src.endswith(".svg") or "/width/16/" in src:
            continue
        images.append({"src": urljoin(url, src), "alt": (img.get("alt") or "").strip()})
    md = markdownify(str(main), heading_style="ATX", strip=["img"])
    md = re.sub(r"\n\s*\n\s*\n+", "\n\n", md)
    md = re.sub(r"[ \t]+\n", "\n", md).strip()
    return {
        "url": url,
        "lang": lang_of(url),
        "site": urlparse(url).netloc,
        "title": title,
        "description": description,
        "alternates": alternates,
        "markdown": md,
        "links": links,
        "images": images,
    }


async def render(page, url: str) -> str | None:
    try:
        resp = await page.goto(url, wait_until="load", timeout=45000)
    except Exception as exc:  # noqa: BLE001 - a failed page is skipped, the crawl goes on
        print(f"  ! {url}: {exc.__class__.__name__}")
        return None
    if resp is None or resp.status >= 400:
        print(f"  ! {url}: HTTP {resp.status if resp else '?'}")
        return None
    # A page that keeps polling is read as it stands.
    with contextlib.suppress(Exception):
        await page.wait_for_load_state("networkidle", timeout=4000)
    # Open accordions and tabs so their text is in the DOM snapshot.
    await page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
    return await page.content()


async def _block_third_party(route) -> None:
    host = urlparse(route.request.url).netloc
    if site_for(f"https://{host}/") is None or route.request.resource_type in ("media", "font"):
        await route.abort()
    else:
        await route.continue_()


async def crawl(max_pages: int | None, workers: int = 4, fill: bool = False) -> None:
    """Crawl from the seeds; with ``fill``, keep the existing crawl and fetch only the
    language versions it links but lacks (pages that failed the first time)."""
    OUT.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    per_site: dict[str, int] = {}
    queue: deque[str] = deque(u for u in (normalize(s) for s in SEEDS) if u)
    records: list[dict] = []
    if fill:
        with (OUT / "pages.jsonl").open(encoding="utf-8") as fh:
            records = [json.loads(line) for line in fh]
        seen = {r["url"] for r in records}
        queue = deque(
            url
            for r in records
            for url in r.get("alternates", {}).values()
            if url and url not in seen and in_scope(url)
        )
        print(f"filling {len(queue)} missing language versions", flush=True)
    active = 0

    async def worker(page) -> None:
        nonlocal active
        while True:
            if max_pages is not None and len(records) >= max_pages:
                return
            if not queue:
                if active == 0:
                    return
                await asyncio.sleep(0.3)
                continue
            url = queue.popleft()
            if url in seen or not in_scope(url):
                continue
            site = site_for(url)
            if not fill and per_site.get(site.host, 0) >= site.max_pages:
                continue
            seen.add(url)
            active += 1
            try:
                html = await render(page, url)
                if html is None:
                    continue
                final = normalize(page.url) or url
                if final != url and (final in seen or not in_scope(final)):
                    continue
                seen.add(final)
                rec = extract(html, final)
                per_site[site.host] = per_site.get(site.host, 0) + 1
                records.append(rec)
                print(f"[{len(records):>3}] {final}  ({len(rec['markdown'])} chars)", flush=True)
                if site.follow and not fill:
                    soup = BeautifulSoup(html, "lxml")  # nav links too, not only main
                    for a in soup.find_all("a", href=True):
                        nxt = normalize(urljoin(final, a["href"]))
                        if nxt and nxt not in seen and in_scope(nxt):
                            queue.append(nxt)
            finally:
                active -= 1

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        ctx = await browser.new_context(viewport={"width": 1440, "height": 1000}, locale="de-CH")
        await ctx.route("**/*", _block_third_party)
        pages = [await ctx.new_page() for _ in range(workers)]
        await asyncio.gather(*(worker(p) for p in pages))
        await browser.close()

    records.sort(key=lambda r: r["url"])
    with (OUT / "pages.jsonl").open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"pages: {len(records)} {per_site}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=None, help="stop after this many pages")
    ap.add_argument("--fill", action="store_true", help="fetch the missing language versions")
    args = ap.parse_args()
    asyncio.run(crawl(args.max, workers=2 if args.fill else 4, fill=args.fill))
