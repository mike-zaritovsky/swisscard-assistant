"""The Swisscard assistant's own components, added to the shared presentation tools.

``present_sources``  the pages an answer is based on, as links. The model names URLs a
                     ``search_policies`` result returned this session; the server keeps
                     only those, puts each in the visitor's language, and adds the title.
``present_contact``  a contact card authored here in full (``data/contacts.json``): the
                     24/7 blocking line first when a card is lost or stolen, or the customer
                     service channels. The model picks the topic, never the number.
"""

from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import Field

from commerce_common.presentation import (
    EnrichmentContext,
    PresentationExtension,
    PresentationPayload,
    PresentationRefused,
)

from .knowledge import DATA_DIR, normalize_url
from .swisscard_backend import SwisscardBackend, ui_language

SITE_LABELS = {
    "www.swisscard.ch": "swisscard.ch",
    "www.miles-and-more-cards.ch": "miles-and-more-cards.ch",
    "www.cashback-cards.ch": "cashback-cards.ch",
    "www.getswisscard.ch": "getswisscard.ch",
    "www.americanexpress.ch": "americanexpress.ch",
}


class SourceRef(PresentationPayload):
    url: str = Field(max_length=500)


class PresentSourcesPayload(PresentationPayload):
    sources: list[SourceRef] = Field(min_length=1, max_length=4)


async def _enrich_sources(payload: PresentSourcesPayload, ctx: EnrichmentContext) -> dict[str, Any]:
    backend: SwisscardBackend = ctx.backend
    lang = ui_language(ctx.session)
    allowed = backend.session_urls.get(ctx.session.session_id, set())
    links: list[dict[str, str]] = []
    dropped: list[str] = []
    for ref in payload.sources:
        url = normalize_url(ref.url)
        if url not in allowed:
            dropped.append(ref.url)
            continue
        local = backend.kb.localized(url, lang)
        if any(link["url"] == local for link in links):
            continue
        page = backend.kb.page(local) or backend.kb.page(url)
        title = page.title if page else local
        links.append(
            {"url": local, "title": title, "site": SITE_LABELS.get(page.site if page else "", "")}
        )
    if dropped:
        ctx.notes.append(
            "Left out URLs no search_policies result returned in this conversation: "
            + ", ".join(dropped)
        )
    if not links:
        raise PresentationRefused(
            "None of these URLs came from a search_policies result in this conversation; "
            "cite only the url fields search_policies returned."
        )
    return {"sources": links}


ContactTopic = Literal["card_blocking", "customer_service", "app_support", "merchants"]


class PresentContactPayload(PresentationPayload):
    topic: ContactTopic
    note: str | None = Field(default=None, max_length=200)


def _contacts() -> dict[str, Any]:
    path = DATA_DIR / "contacts.json"
    return json.loads(path.read_text("utf-8")) if path.exists() else {}


async def _enrich_contact(payload: PresentContactPayload, ctx: EnrichmentContext) -> dict[str, Any]:
    lang = ui_language(ctx.session)
    entry = _contacts().get(payload.topic)
    if entry is None:
        raise PresentationRefused(f"No contact card for {payload.topic}.")
    localized = entry.get(lang) or entry.get("en") or {}
    card = {
        "topic": payload.topic,
        **{k: v for k, v in entry.items() if k not in ("en", "de")},
        **localized,
    }
    if payload.note:
        card["note"] = payload.note
    return card


SWISSCARD_COMPONENTS = (
    PresentationExtension(
        name="present_sources",
        component="sources",
        payload_model=PresentSourcesPayload,
        enrich=_enrich_sources,
        description=(
            "Show the website pages your answer is based on as links, so the visitor can "
            "check it and read on. Every answer drawn from search_policies ends with it, "
            "in the same round as present_suggestions. Pass the url fields of the results "
            "you used, the most relevant first; the UI adds titles and the visitor's "
            "language."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "sources": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 4,
                    "description": "Pages the answer used, most relevant first.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "url": {
                                "type": "string",
                                "description": "A url field from a search_policies result.",
                            }
                        },
                        "required": ["url"],
                        "additionalProperties": False,
                    },
                }
            },
            "required": ["sources"],
            "additionalProperties": False,
        },
    ),
    PresentationExtension(
        name="present_contact",
        component="contact",
        payload_model=PresentContactPayload,
        enrich=_enrich_contact,
        description=(
            "Show an official Swisscard contact card; the numbers and hours come from the "
            "server, never from you. card_blocking: the 24/7 line for a lost or stolen card "
            "or a suspected misuse; it is the first thing on such a turn, before any text "
            "or other component. customer_service: for anything that needs the visitor's "
            "own account (a transaction, a balance, a limit, a declined payment). "
            "app_support: problems with the Swisscard app or web services. merchants: "
            "card acceptance for businesses."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "enum": ["card_blocking", "customer_service", "app_support", "merchants"],
                    "description": "Which contact card to show.",
                },
                "note": {
                    "type": "string",
                    "maxLength": 200,
                    "description": "Optional one line on when to use it, in the reply's language.",
                },
            },
            "required": ["topic"],
            "additionalProperties": False,
        },
    ),
)
