"""The assistant's knowledge base: the Swisscard websites as searchable passages, and the
card catalog. Built by ``scripts/build_knowledge.py`` from the crawl; read-only at run time.

``data/chunks.jsonl``  one passage per line: id, url, lang, site, title, heading, text
``data/pages.json``    url -> title, lang, site, and the page's address in the other language
``data/cards.json``    the cards as ``ProductDetails`` records, with their page URLs

Search is BM25 over the passages in both languages. A passage's link is returned in the
language the visitor reads, through the page's language alternate.
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

_WORD = re.compile(r"[^\W_]+")
_STOPWORDS = frozenset(
    [
        "a",
        "an",
        "and",
        "any",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can",
        "could",
        "do",
        "does",
        "for",
        "from",
        "get",
        "has",
        "have",
        "how",
        "i",
        "if",
        "in",
        "is",
        "it",
        "its",
        "me",
        "my",
        "of",
        "on",
        "or",
        "so",
        "that",
        "the",
        "there",
        "this",
        "to",
        "up",
        "we",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "will",
        "with",
        "you",
        "your",
        "der",
        "die",
        "das",
        "den",
        "dem",
        "des",
        "ein",
        "eine",
        "einen",
        "einem",
        "einer",
        "und",
        "oder",
        "ist",
        "sind",
        "wie",
        "was",
        "wer",
        "wo",
        "wann",
        "warum",
        "ich",
        "mich",
        "mir",
        "mein",
        "meine",
        "meinen",
        "sie",
        "ihr",
        "ihre",
        "es",
        "zu",
        "im",
        "in",
        "am",
        "an",
        "auf",
        "aus",
        "bei",
        "mit",
        "von",
        "vom",
        "zum",
        "zur",
        "für",
        "fuer",
        "kann",
        "können",
        "koennen",
        "ich",
        "habe",
        "hat",
        "gibt",
        "nicht",
    ]
)
# Endings removed so plurals and inflections meet (cards/card, Karten/Karte).
_SUFFIXES = ("ungen", "ung", "ern", "en", "er", "es", "e", "s", "n")


def fold(text: str) -> str:
    """Lowercase, umlauts written out (ü -> ue) and other accents dropped, so 'Prämie',
    'Praemie', and 'premie' differ only where the words do."""
    text = text.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    text = text.replace("ß", "ss")
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


def stem(word: str) -> str:
    for suffix in _SUFFIXES:
        if len(word) - len(suffix) >= 4 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


def terms(text: str) -> list[str]:
    return [stem(w) for w in _WORD.findall(fold(text)) if w not in _STOPWORDS and len(w) > 1]


@dataclass(frozen=True)
class Passage:
    id: str
    url: str
    lang: str
    site: str
    title: str
    heading: str
    text: str


@dataclass(frozen=True)
class Page:
    url: str
    title: str
    lang: str
    site: str
    alternates: dict[str, str]


class BM25:
    """Okapi BM25 over pre-tokenized documents."""

    def __init__(self, docs: list[list[str]], k1: float = 1.4, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self.tf = [Counter(doc) for doc in docs]
        self.len = [len(doc) for doc in docs]
        self.avg = sum(self.len) / max(len(docs), 1)
        df: Counter[str] = Counter()
        for counts in self.tf:
            df.update(counts.keys())
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: list[str]) -> list[float]:
        out = []
        for counts, length in zip(self.tf, self.len, strict=True):
            score = 0.0
            norm = self.k1 * (1 - self.b + self.b * length / self.avg)
            for term in query:
                f = counts.get(term)
                if f:
                    score += self.idf[term] * f * (self.k1 + 1) / (f + norm)
            out.append(score)
        return out


class KnowledgeBase:
    def __init__(self, data_dir: Path = DATA_DIR) -> None:
        self.passages: list[Passage] = []
        chunks = data_dir / "chunks.jsonl"
        if chunks.exists():
            with chunks.open(encoding="utf-8") as fh:
                self.passages = [Passage(**json.loads(line)) for line in fh if line.strip()]
        pages_file = data_dir / "pages.json"
        raw_pages = json.loads(pages_file.read_text("utf-8")) if pages_file.exists() else {}
        self.pages: dict[str, Page] = {url: Page(url=url, **rec) for url, rec in raw_pages.items()}
        cards_file = data_dir / "cards.json"
        self.cards: list[dict] = (
            json.loads(cards_file.read_text("utf-8")) if cards_file.exists() else []
        )
        # The title and heading count twice: they say what the passage is about.
        docs = [
            terms(f"{p.title} {p.heading} {p.title} {p.heading} {p.text}") for p in self.passages
        ]
        self._vocab = {t for doc in docs for t in doc if len(t) >= 4}
        self._index = BM25([self._split_compounds(doc) for doc in docs])

    # -- Pages ----------------------------------------------------------------------

    def page(self, url: str) -> Page | None:
        return self.pages.get(normalize_url(url))

    def localized(self, url: str, lang: str | None) -> str:
        """The page's address in ``lang`` when the site has one, else the address given."""
        page = self.page(url)
        if page is None or not lang or page.lang == lang:
            return normalize_url(url) if page else url
        return page.alternates.get(lang) or page.url

    # -- Search ---------------------------------------------------------------------

    def search(
        self, query: str, *, limit: int = 5, per_page: int = 2, lang: str | None = None
    ) -> list[tuple[Passage, float]]:
        """The best passages for ``query``, at most ``per_page`` from one page. A page and
        its translation count as one page, so the results are not the same text twice;
        the passage in ``lang`` wins that tie."""
        query_terms = self._split_compounds(terms(query))
        query_terms += [syn for t in query_terms for syn in _SYNONYMS.get(t, ())]
        if not query_terms or not self.passages:
            return []
        scores = self._index.scores(query_terms)
        # Most visitors are private customers: business pages rank lower unless the
        # question is about business cards.
        if not _BUSINESS.search(fold(query)):
            scores = [
                score * 0.8 if _BUSINESS_URL.search(p.url) else score
                for score, p in zip(scores, self.passages, strict=True)
            ]
        ranked = sorted(range(len(scores)), key=lambda i: -scores[i])
        taken: list[tuple[Passage, float]] = []
        per: Counter[str] = Counter()
        for i in ranked:
            score = scores[i]
            if score <= 0 or len(taken) >= limit:
                break
            passage = self.passages[i]
            key = self._page_key(passage.url)
            if per[key] >= per_page:
                continue
            per[key] += 1
            taken.append((passage, score))
        if lang:  # prefer the visitor's language among near-equal hits
            taken.sort(key=lambda pair: -(pair[1] * (1.15 if pair[0].lang == lang else 1.0)))
        return taken

    def _split_compounds(self, words: list[str]) -> list[str]:
        """German compounds also count as their last word ('kreditkartensperre' adds
        'sperre'): any ending of four letters or more that is itself a word in the corpus."""
        out = list(words)
        for word in words:
            if len(word) < 8:
                continue
            for k in range(3, len(word) - 3):
                if word[k:] in self._vocab:
                    out.append(word[k:])
                    break
        return out

    def _page_key(self, url: str) -> str:
        page = self.page(url)
        if page is None:
            return url
        return min([page.url, *page.alternates.values()])


# Visitors' words for what the site calls by another name; keys and values are stemmed
# like the index terms.
_RAW_SYNONYMS = {
    "stolen": "theft block",
    "lost": "loss block",
    "gestohlen": "diebstahl sperren",
    "verloren": "verlust sperren",
    "declined": "limit blocked",
    "abgelehnt": "limite gesperrt",
    "smartwatch": "watch mobile payment",
    "smartphone": "mobile payment",
    "paperless": "ebill digital",
    "papierlos": "ebill digital",
    "scam": "phishing fraud",
}
_SYNONYMS: dict[str, tuple[str, ...]] = {
    stem(fold(k)): tuple(terms(v)) for k, v in _RAW_SYNONYMS.items()
}
_BUSINESS = re.compile(r"business|firm|company card|corporate|geschaeft|unternehm|kmu|sme|bank")
_BUSINESS_URL = re.compile(r"business-c|firmenkunden|geschaeftskunden|/banken|/banks")


def normalize_url(url: str) -> str:
    url = url.split("#")[0].split("?")[0]
    url = re.sub(r"^http://", "https://", url.strip())
    return url.rstrip("/") or url
