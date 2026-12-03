"""The Swisscard backend: the card catalog and the website content, read from the knowledge
base (``knowledge.py``). There is no shop behind it: no cart, no orders, no account. The
config switches those systems off, and the methods the interface still requires answer
that the site does not offer them.

``search_policies`` is the website search: it returns passages with the URL of the page
each came from, in the visitor's language, and records the URLs per session so
``present_sources`` links only pages a search returned.
"""

from __future__ import annotations

from shopping_agent import (
    Cart,
    FulfillmentOption,
    NotOffered,
    Order,
    Policy,
    Product,
    ProductDetails,
    SearchFilters,
    ShoppingSessionContext,
    StorefrontBackend,
    UserPreferences,
)

from .knowledge import KnowledgeBase, terms

STORE_NAME = "Swisscard"
MAX_PASSAGE_CHARS = 1800


def ui_language(session: ShoppingSessionContext) -> str:
    lang = str(session.page.extra.get("ui_language") or "de")
    return lang if lang in ("en", "de") else "de"


class SwisscardBackend(StorefrontBackend):
    store_name = STORE_NAME

    def __init__(self, knowledge: KnowledgeBase | None = None) -> None:
        self.kb = knowledge or KnowledgeBase()
        self.products: dict[str, ProductDetails] = {
            card["product_id"]: ProductDetails.model_validate(card) for card in self.kb.cards
        }
        self._card_terms = {
            pid: terms(
                " ".join(
                    [
                        p.title,
                        p.title,
                        p.brand or "",
                        p.category or "",
                        " ".join(p.labels),
                        " ".join(p.attributes.values()),
                        p.short_description or "",
                        p.long_description or "",
                        " ".join(f"{k} {v}" for k, v in p.specs.items()),
                    ]
                )
            )
            for pid, p in self.products.items()
        }
        # URLs each session's searches returned: present_sources links only these.
        self.session_urls: dict[str, set[str]] = {}

    # -- Host helpers (demo_common.host.DemoStorefront) ---------------------------------

    def product(self, product_id: str) -> ProductDetails | None:
        return self.products.get(product_id)

    def reset_session(self, session_id: str) -> None:
        self.session_urls.pop(session_id, None)

    # -- Catalog ------------------------------------------------------------------

    async def search_products(
        self,
        session: ShoppingSessionContext,
        query: str,
        filters: SearchFilters | None = None,
        limit: int = 8,
    ) -> list[Product]:
        filters = filters or SearchFilters()
        query_terms = set(terms(query))
        scored: list[tuple[float, ProductDetails]] = []
        for pid, card in self.products.items():
            if filters.category and filters.category.lower() not in (card.category or "").lower():
                continue
            # A card whose fee the website does not state passes a fee filter: the visitor
            # sees it with the fee as "see the card page".
            if filters.max_price is not None and (card.price or 0) > filters.max_price:
                continue
            if filters.min_price is not None and (card.price or 0) < filters.min_price:
                continue
            if any(
                value.lower() not in card.attributes.get(key, "").lower()
                for key, value in filters.attributes.items()
            ):
                continue
            words = self._card_terms[pid]
            hits = sum(1 for t in words if t in query_terms)
            # An empty or generic query lists the whole catalog in its own order.
            scored.append((hits, card))
        if query_terms and any(score for score, _ in scored):
            scored = [pair for pair in scored if pair[0] > 0]
        if filters.sort == "price_asc":
            scored.sort(key=lambda pair: pair[1].price if pair[1].price is not None else 1e9)
        elif filters.sort == "price_desc":
            scored.sort(key=lambda pair: -(pair[1].price or 0))
        else:
            scored.sort(key=lambda pair: -pair[0])
        summary = {"long_description", "specs", "review_highlights", "variants"}
        return [
            Product.model_validate(card.model_dump(exclude=summary)) for _, card in scored[:limit]
        ]

    async def get_product_details(
        self, session: ShoppingSessionContext, product_id: str
    ) -> ProductDetails | None:
        return self.products.get(product_id)

    # -- Website content ------------------------------------------------------------

    async def search_policies(self, session: ShoppingSessionContext, query: str) -> list[Policy]:
        lang = ui_language(session)
        hits = self.kb.search(query, limit=6, per_page=2, lang=lang)
        seen = self.session_urls.setdefault(session.session_id, set())
        results = []
        for passage, _ in hits:
            url = self.kb.localized(passage.url, lang)
            seen.add(url)
            seen.add(passage.url)
            heading = (
                f" – {passage.heading}"
                if passage.heading and passage.heading != passage.title
                else ""
            )
            results.append(
                Policy(
                    policy_id=passage.id,
                    title=f"{passage.title}{heading}",
                    category=passage.site,
                    content=passage.text[:MAX_PASSAGE_CHARS],
                    url=url,
                )
            )
        return results

    # -- Systems this site does not have -------------------------------------------

    async def get_cart(self, session: ShoppingSessionContext) -> Cart:
        return Cart(currency="CHF")

    async def add_to_cart(
        self, session: ShoppingSessionContext, product_id: str, quantity: int
    ) -> Cart:
        raise NotOffered(
            "The assistant does not apply for cards; the card page has the application."
        )

    async def update_cart_item(
        self, session: ShoppingSessionContext, product_id: str, quantity: int
    ) -> Cart:
        raise NotOffered("No cart on this site.")

    async def remove_from_cart(self, session: ShoppingSessionContext, product_id: str) -> Cart:
        raise NotOffered("No cart on this site.")

    async def get_preferences(self, session: ShoppingSessionContext) -> UserPreferences:
        return UserPreferences(user_id=session.user_id)

    async def get_orders(self, session: ShoppingSessionContext, limit: int = 5) -> list[Order]:
        return []

    async def get_order(self, session: ShoppingSessionContext, order_id: str) -> Order | None:
        return None

    async def get_fulfillment_options(
        self, session: ShoppingSessionContext, product_ids: list[str]
    ) -> list[FulfillmentOption]:
        return []
