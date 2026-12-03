# Swisscard AI Assistant

A conversational search assistant on Claude for swisscard.ch. It answers questions about
Swisscard's credit cards, services, and security from the content of the Swisscard websites
(swisscard.ch, miles-and-more-cards.ch, cashback-cards.ch, getswisscard.ch, and the Swisscard
card pages on americanexpress.ch), links every answer to the pages it is based on, recommends
cards from a catalog of 14 cards, and shows the 24/7 blocking number first when a card is lost
or stolen. It is informational only: it has no access to accounts and performs no
transactions. It speaks English and Swiss Standard German, runs through the dentsu AI gateway,
and embeds in swisscard.ch for demos.

The assistant is built on the shopping agent from Anthropic's commerce-agents reference
(Messages API path); this repository keeps that path and the Swisscard demo around it. It is a
proof of concept that runs locally.

## Run

Python 3.11+ and Node 22. Create `.env` at the repo root (`.env.example` lists the variables),
then install once:

```bash
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
(cd examples && npm ci)
```

Start the API and the assistant UI in two terminals, and open http://localhost:3000:

```bash
uvicorn swisscard_demo.api.main:app --app-dir examples --reload --port 8000
cd examples/swisscard_demo/storefront-web && npx next dev -p 3000
```

To see it on swisscard.ch, run `python scripts/swisscard_demo.py` (needs `pip install
playwright && playwright install chromium` once), or load the Chrome extension.
[`examples/swisscard_demo/README.md`](examples/swisscard_demo/README.md) covers the data, the
embed, and where each part lives; [`examples/swisscard_demo/DEMO.md`](examples/swisscard_demo/DEMO.md)
lists the demo questions.

## Layout

| Directory | Contents | pip package, `import` name |
|---|---|---|
| [`commerce-common/`](commerce-common/) | Config, fencing, memory, skills, grounding, presentation, executor frame, events | `commerce-common`, `commerce_common` |
| [`shopping-agent/core/`](shopping-agent/core/) | Shopping types, `StorefrontBackend`, prompt, tool contracts, gates, executor | `shopping-agent-core`, `shopping_agent` |
| [`shopping-agent/runtime-messages-api/`](shopping-agent/runtime-messages-api/) | `ShoppingAgent`, the turn loop on the Messages API | `shopping-agent-runtime`, `shopping_agent_runtime` |
| [`shopping-agent/skills/`](shopping-agent/skills/) | The core flows, one `SKILL.md` each | — |
| [`examples/`](examples/) | The Swisscard demo (`swisscard_demo/`), its host code (`demo_common/`), shared web code (`web-shared/`) | — |
| [`scripts/`](scripts/) | `crawl_sites.py` and `build_knowledge.py` (the website data), `swisscard_demo.py` (swisscard.ch with the assistant), `build_extension.py` (the Chrome extension), `gateway_smoke.py` (checks the gateway keys), `install.sh` | — |
| [`tests/`](tests/) | Suites that span packages; each package also has its own `tests/` | — |

## Verify

```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check . && pytest
(cd examples && npm run build)
python scripts/gateway_smoke.py      # live: each gateway key, streaming, tools, caching
```
