"""Build the assistant's knowledge base from the crawl (``scripts/crawl_sites.py``).

Reads ``examples/swisscard_demo/data/raw/pages.jsonl`` and writes, next to it in ``data/``:

``chunks.jsonl``  the pages as passages of at most about 1500 characters, split at
                  headings, with link targets and repeated boilerplate removed
``pages.json``    url -> title, lang, site, and the page's address in the other language

Pages without value for visitors' questions (privacy statements, cookie settings, the
legal terms of the wallets) are left out. The card catalog, ``data/cards.json``, is curated
by hand from the card pages; ``--images`` downloads the card images it names into the
storefront's ``public/cards/``.

    python scripts/build_knowledge.py
    python scripts/build_knowledge.py --images
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "examples" / "swisscard_demo" / "data"
PUBLIC_CARDS = ROOT / "examples" / "swisscard_demo" / "storefront-web" / "public" / "cards"

SKIP = re.compile(
    r"online-privacy-statement|consent-management|datenschutz|terms-conditions-|"
    r"nutzungsbedingungen-|terms-conditions-digital|teilnahmebedingungen|"
    r"terms-of-participation|/online-cam|personal-advice|beratungstermin"
)
MAX_CHARS = 1500
MIN_CHARS = 200
_LINK = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
_HEADING = re.compile(r"^(#{1,4})\s+(.*)$")


def clean(markdown: str) -> str:
    text = _LINK.sub(lambda m: m.group(1), markdown)
    text = re.sub(r"^\s*#{1,6}\s*$", "", text, flags=re.M)  # empty headings
    text = re.sub(r"\*\*\s*\*\*", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# Image descriptions written for search engines, and stray tracking ids.
_NOISE = re.compile(
    r"^(das bild|dieses (lebendige |dynamische )?bild|the (image|picture)|this image|"
    r"zwei frauen|drei junge|eine junge|p\d+\.\d+)|<br/>|seo-optimiert|ki-crawlbar|"
    r"semantische ki|optimiert f(ü|ue)r",
    re.I,
)


def paragraphs(text: str) -> list[str]:
    return [
        p.strip() for p in re.split(r"\n\s*\n", text) if p.strip() and not _NOISE.search(p.strip())
    ]


def sections(text: str) -> list[tuple[str, str]]:
    """(heading, body) pairs split at H1-H3; text before the first heading has none."""
    out: list[tuple[str, list[str]]] = [("", [])]
    for line in text.splitlines():
        m = _HEADING.match(line.strip())
        if m and len(m.group(1)) <= 3 and m.group(2).strip():
            out.append((m.group(2).strip().strip("#").strip(), []))
        else:
            out[-1][1].append(line)
    return [(h, "\n".join(body).strip()) for h, body in out if "\n".join(body).strip() or h]


def chunk_page(page: dict, boilerplate: set[str]) -> list[dict]:
    text = clean(page["markdown"])
    text = "\n\n".join(p for p in paragraphs(text) if p not in boilerplate)
    chunks: list[dict] = []
    buf_heading, buf = "", ""

    def flush() -> None:
        nonlocal buf, buf_heading
        if buf.strip():
            chunks.append({"heading": buf_heading, "text": buf.strip()})
        buf, buf_heading = "", ""

    for heading, body in sections(text):
        block = f"{heading}\n{body}".strip() if heading else body
        if len(buf) + len(block) > MAX_CHARS and len(buf) >= MIN_CHARS:
            flush()
        if not buf:
            buf_heading = heading
        while len(block) > MAX_CHARS:  # a long section is cut at paragraph ends
            cut = block.rfind("\n\n", 0, MAX_CHARS)
            cut = cut if cut > MIN_CHARS else MAX_CHARS
            buf += block[:cut]
            flush()
            buf_heading = heading
            block = block[cut:].strip()
        buf += ("\n\n" if buf else "") + block
    flush()
    if page.get("description") and chunks and page["description"] not in chunks[0]["text"]:
        chunks[0]["text"] = page["description"] + "\n\n" + chunks[0]["text"]
    return chunks


def build() -> None:
    pages = [json.loads(line) for line in (DATA / "raw" / "pages.jsonl").open(encoding="utf-8")]
    pages = [p for p in pages if not SKIP.search(p["url"]) and len(p["markdown"]) > 150]
    # A paragraph that recurs on many pages (teasers, disclaimers, navigation) is boilerplate.
    counts: Counter[str] = Counter()
    for page in pages:
        counts.update(set(paragraphs(clean(page["markdown"]))))
    boilerplate = {p for p, n in counts.items() if n >= 6 and len(p) < 600}

    known = {p["url"] for p in pages}
    index: dict[str, dict] = {}
    passages: list[dict] = []
    for page in pages:
        title = page["title"] or page["url"]
        alternates = {
            lang: url for lang, url in page.get("alternates", {}).items()
            if url and url != page["url"] and url in known
        }  # fmt: skip
        index[page["url"]] = {
            "title": title,
            "lang": page["lang"],
            "site": page["site"],
            "alternates": alternates,
        }
        for n, chunk in enumerate(chunk_page(page, boilerplate)):
            passages.append(
                {
                    "id": f"{page['site'].removeprefix('www.')}{page['url'].split(page['site'])[1]}#{n}",
                    "url": page["url"],
                    "lang": page["lang"],
                    "site": page["site"],
                    "title": title,
                    "heading": chunk["heading"],
                    "text": chunk["text"],
                }
            )
    with (DATA / "chunks.jsonl").open("w", encoding="utf-8") as fh:
        for passage in passages:
            fh.write(json.dumps(passage, ensure_ascii=False) + "\n")
    (DATA / "pages.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8"
    )
    print(f"pages: {len(index)}  passages: {len(passages)}  boilerplate: {len(boilerplate)}")


def download_card_images() -> None:
    """Fetch each card's ``image_source`` into public/cards/<product_id>.<ext> and point
    ``image_url`` at it."""
    cards_file = DATA / "cards.json"
    cards = json.loads(cards_file.read_text("utf-8"))
    PUBLIC_CARDS.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=30, follow_redirects=True) as client:
        for card in cards:
            src = card.get("image_source")
            if not src:
                continue
            ext = Path(src.split("?")[0]).suffix.lower() or ".png"
            name = f"{card['product_id'].lower()}{ext}"
            resp = client.get(src)
            resp.raise_for_status()
            (PUBLIC_CARDS / name).write_bytes(resp.content)
            card["image_url"] = f"/cards/{name}"
            print(f"{card['product_id']}: {len(resp.content)} bytes")
    cards_file.write_text(json.dumps(cards, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", action="store_true", help="download the card images")
    args = ap.parse_args()
    if args.images:
        download_card_images()
    else:
        build()
