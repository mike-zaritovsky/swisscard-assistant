"""Swisscard assistant API: the knowledge base behind the shared storefront routes.

    uvicorn swisscard_demo.api.main:app --app-dir examples --reload --port 8000

With FOUNDRY_SUBSCRIPTION_KEY set, model calls go through the dentsu gateway
(``demo_common.gateway``); without it, through ANTHROPIC_API_KEY. The agent's wording lives
in ``agent_profile.py``, its own components in ``presentation.py``, and the data in
``data/`` (``scripts/build_knowledge.py`` builds it from the crawl).
"""

from __future__ import annotations

from pathlib import Path

from commerce_common.memory import InMemoryMemoryStore
from demo_common import MemorySeeder, build_storefront_host, load_demo_env
from demo_common.gateway import build_gateway_client
from shopping_agent import ShoppingAgentConfig
from shopping_agent_runtime import ShoppingAgent

from . import agent_profile as profile
from .presentation import SWISSCARD_COMPONENTS
from .swisscard_backend import SwisscardBackend

EXAMPLE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = EXAMPLE_DIR / "data"

load_demo_env(EXAMPLE_DIR)

backend = SwisscardBackend()

# The gateway client when FOUNDRY_SUBSCRIPTION_KEY is set, else None (default client).
client = build_gateway_client()

_defaults = ShoppingAgentConfig()
config = ShoppingAgentConfig(
    brand_name=profile.BRAND_NAME,
    assistant_name=profile.ASSISTANT_NAME,
    brand_voice=profile.BRAND_VOICE,
    setting=profile.SETTING,
    scope=profile.SCOPE,
    extra_rules=profile.EXTRA_RULES,
    domain_search_notes=profile.DOMAIN_SEARCH_NOTES,
    policies_tool_description=profile.POLICIES_TOOL_DESCRIPTION,
    model=profile.MODEL,
    memory_model=profile.MEMORY_MODEL,
    # Purely informational: no cart or application, no orders, nothing to deliver, and
    # nothing about the visitor is kept between conversations.
    enable_cart=False,
    enable_orders=False,
    enable_fulfillment=False,
    enable_memory=False,
    enable_memory_tools=False,
    max_tokens=3000,
    policy_intent_terms=(*_defaults.policy_intent_terms, *profile.POLICY_TERMS),
    policy_intent_cues=(*_defaults.policy_intent_cues, *profile.POLICY_CUES),
)

agent = ShoppingAgent(
    backend=backend,
    skills_dir=EXAMPLE_DIR / "skills",
    config=config,
    memory_store=InMemoryMemoryStore(),
    client=client,
    extra_presentation_tools=SWISSCARD_COMPONENTS,
)

host = build_storefront_host(
    title="Swisscard AI Assistant",
    example_root=EXAMPLE_DIR,
    backend=backend,
    agent=agent,
    memory_seeder=MemorySeeder(
        DATA_DIR / "memory-seed.json", marker=DATA_DIR / ".memory-seeded.json"
    ),
)
app = host.app
