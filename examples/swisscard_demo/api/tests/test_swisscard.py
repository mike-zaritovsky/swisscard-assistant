"""The Swisscard knowledge base, backend, and presentation components, on the shipped data."""

from __future__ import annotations

import asyncio

import pytest

from commerce_common.presentation import EnrichmentContext, PresentationRefused
from shopping_agent.types import PageContext, SearchFilters, ShoppingSessionContext
from swisscard_demo.api.knowledge import KnowledgeBase, fold, stem, terms
from swisscard_demo.api.presentation import (
    PresentContactPayload,
    PresentSourcesPayload,
    _enrich_contact,
    _enrich_sources,
)
from swisscard_demo.api.swisscard_backend import SwisscardBackend


@pytest.fixture(scope="module")
def backend() -> SwisscardBackend:
    return SwisscardBackend(KnowledgeBase())


def session(lang: str = "en", sid: str = "s1") -> ShoppingSessionContext:
    return ShoppingSessionContext(
        session_id=sid, user_id="u1", page=PageContext(extra={"ui_language": lang})
    )


def run(coro):
    return asyncio.run(coro)


def test_text_folding_and_stemming():
    assert fold("Gebühren für Kündigung") == "gebuehren fuer kuendigung"
    assert stem("sperrungen") == stem("sperrung")
    assert "diebstahl" in terms("Diebstahl der Karte")


@pytest.mark.parametrize(
    ("query", "lang", "expected"),
    [
        ("my card was stolen", "en", ("block", "lost", "theft", "stolen")),
        ("Karte gestohlen", "de", ("sperr", "verlust", "diebstahl")),
        ("Click to Pay", "en", ("click",)),
        ("pay with smartwatch", "en", ("mobile", "pay", "wallet")),
        ("phishing SMS", "en", ("phishing", "security", "fraud")),
    ],
)
def test_search_finds_the_topic(backend, query, lang, expected):
    hits = backend.kb.search(query, limit=4, lang=lang)
    assert hits
    top = " ".join(f"{p.url} {p.title} {p.heading or ''}".lower() for p, _ in hits[:3])
    assert any(word in top for word in expected), top


def test_search_policies_returns_localized_urls_and_records_them(backend):
    ctx = session("de", "policies")
    results = run(backend.search_policies(ctx, "Karte sperren"))
    assert results and all(r.url for r in results)
    assert all("/en/" not in r.url for r in results if "swisscard.ch" in r.url)
    assert {r.url for r in results} <= backend.session_urls["policies"]


def test_catalog_has_the_cards_and_filters_by_fee(backend):
    assert len(backend.products) >= 10
    free = run(backend.search_products(session(), "", SearchFilters(max_price=0), limit=20))
    assert free and all((card.price or 0) == 0 for card in free)
    miles = run(backend.search_products(session(), "Miles & More", limit=20))
    assert miles and all("miles" in card.title.lower() for card in miles[:3])


def test_sources_keep_only_urls_the_session_searched(backend):
    ctx = session("en", "sources")
    results = run(backend.search_policies(ctx, "pay card statement"))
    enrichment = EnrichmentContext(backend=backend, config=None, session=ctx, state=None)
    payload = PresentSourcesPayload.model_validate(
        {"sources": [{"url": results[0].url}, {"url": "https://example.com/elsewhere"}]}
    )
    out = run(_enrich_sources(payload, enrichment))
    assert [link["url"] for link in out["sources"]] == [results[0].url]
    assert out["sources"][0]["title"]
    assert enrichment.notes  # the dropped URL is reported to the model

    unseen = PresentSourcesPayload.model_validate({"sources": [{"url": "https://example.com/"}]})
    with pytest.raises(PresentationRefused):
        run(_enrich_sources(unseen, EnrichmentContext(backend, None, session("en", "x"), None)))


@pytest.mark.parametrize("lang", ["en", "de"])
def test_card_blocking_contact_has_the_24h_number(backend, lang):
    enrichment = EnrichmentContext(backend=backend, config=None, session=session(lang), state=None)
    card = run(_enrich_contact(PresentContactPayload(topic="card_blocking"), enrichment))
    assert "+41 44 659 69 03" in str(card)
    assert card["topic"] == "card_blocking"
