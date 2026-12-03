# Swisscard AI Assistant (demo)

A conversational search assistant for swisscard.ch. The API (`api/main.py`, port 8000) runs the
agent over data crawled from the Swisscard websites; the UI is `storefront-web/` (port 3000),
styled as swisscard.ch and built to open in a side panel on it. There is no shop or account
system behind it: the data is static files in `data/`.

## What it answers

- **Products**: which card fits (one or two clarifying questions, then cards from the catalog
  with links to their pages), the insurance included per card, mobile payment, Click to Pay.
- **Service**: a lost or stolen card (the 24/7 blocking number comes first), paying the card
  statement, eBill and paperless statements, the Swisscard app, phishing and SMS scams, declined
  transactions (no account access: it points to the app and the contact numbers).
- **Company**: who is behind Swisscard, accepting American Express as a merchant.

Every answer drawn from the websites ends with its sources (links to the pages it used, in the
visitor's language). The assistant never asks for card numbers or personal data.

## Configure

Create `.env` at the repo root (never committed; `.env.example` lists every variable):

```
FOUNDRY_SUBSCRIPTION_KEY=...           # dentsu AI gateway, primary key
FOUNDRY_PROJECT=...                    # the gateway project that key belongs to
FOUNDRY_SUBSCRIPTION_KEY_FALLBACK=...  # used when the primary is refused (401/403/429)
FOUNDRY_PROJECT_FALLBACK=...           # the fallback key's project
```

Check the keys with `python scripts/gateway_smoke.py`. Without `FOUNDRY_SUBSCRIPTION_KEY` the
API calls Anthropic with `ANTHROPIC_API_KEY`. Models default to `claude-sonnet-5` and
`claude-haiku-4-5` (`AGENT_MODEL`, `AGENT_MEMORY_MODEL`).

## Run

From the repo root, in two terminals:

```bash
source .venv/bin/activate
uvicorn swisscard_demo.api.main:app --app-dir examples --reload --port 8000
```

```bash
cd examples/swisscard_demo/storefront-web && npx next dev -p 3000
```

Open http://localhost:3000 (`?lang=de` or `?lang=en` picks the language; the DE | EN switch in
the header changes it, and a message written in the other language switches it too).

## On swisscard.ch

`embed/swisscard-embed.js` adds a **KI-Assistent ✦ / AI Assistant ✦** entry before "Search" in
the site's header and a blue button at the bottom right; both open the UI in a side panel in
the page's language. swisscard.ch's Content-Security-Policy blocks frames from other origins,
so the embed needs a browser that lifts it for the demo:

- `python scripts/swisscard_demo.py [--lang en]` opens swisscard.ch in a Playwright browser
  window with the embed and the CSP lifted (needs `pip install playwright && playwright install
  chromium` once).
- The Chrome extension (`chrome-extension/`, its README says how to install it) does the same in
  everyday Chrome or Edge. `python scripts/build_extension.py --agent-url <url>` builds a zip
  for a deployed UI; the source opens http://localhost:3000/.

## Data

| File | Contents | Made by |
|---|---|---|
| `data/raw/pages.jsonl` | The crawled pages (markdown, links, images, EN/DE alternates) | `scripts/crawl_sites.py` |
| `data/chunks.jsonl` | Passages of at most 1500 characters, split at headings, boilerplate removed | `scripts/build_knowledge.py` |
| `data/pages.json` | Page titles, sites, and EN/DE alternates (localizes source links) | `scripts/build_knowledge.py` |
| `data/cards.json` | The 14 cards: fee, network, bonus programme, insurance, page links | hand-curated from the card pages |
| `data/contacts.json` | Blocking, customer service, app support, and merchant numbers, EN/DE | hand-curated from the contact pages |
| `storefront-web/public/cards/` | The card images | `scripts/build_knowledge.py --images` |

To refresh the data: `python scripts/crawl_sites.py` (add `--fill` to fetch missing language
versions), then `python scripts/build_knowledge.py`.

## Where things live

- `api/knowledge.py`: BM25 search over the passages with umlaut folding, a light DE/EN stemmer,
  German compound splitting, and synonyms.
- `api/swisscard_backend.py`: the `StorefrontBackend`: the card catalog (`search_products`,
  `get_product_details`) and the website search (`search_policies`, which records the URLs each
  session saw). Cart, orders, and fulfilment are switched off in `api/main.py`.
- `api/presentation.py`: `present_sources` (links only URLs this session's searches returned)
  and `present_contact` (the contact cards from `data/contacts.json`).
- `api/agent_profile.py`: name, voice, scope, and the rules (sources on every answer, blocking
  number first, no personal data).
- `skills/`: `card-finder`, `card-features`, `service-help`.
- `storefront-web/`: `components/AssistantShell.tsx` (header, chat, composer),
  `components/HomeView.tsx` (the example questions), `components/generative/` (cards,
  comparison, guide, sources, contact), `lib/i18n-de.ts` (German interface text),
  `app/globals.css` (the Swisscard colours and type).
