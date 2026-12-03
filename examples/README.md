# examples

The Swisscard demo: its API and assistant UI in `swisscard_demo/`, and the host and web code
they build on.

| Path | Contents |
|---|---|
| `swisscard_demo/` | The Swisscard AI Assistant: the API over the website data (`api/`), the crawled pages, passages, cards, and contacts (`data/`), the flows (`skills/`), the assistant UI (`storefront-web/`), the swisscard.ch embed (`embed/`), and the Chrome extension (`chrome-extension/`); its README says how to run it |
| `demo_common/` | Host code the API uses: app and middleware (`host.py`), session store (`sessions.py`), storefront routes (`storefront.py`), memory routes and seeder (`memory.py`), the help-content search (`storefront_fixtures.py`), and the dentsu gateway client (`gateway.py`) |
| `web-shared/` | The npm package the UI imports: the API client, the session and turn hooks, the event types (`protocol.ts` mirrors `commerce_common/streaming.py`), the transcript and inspector components, the storefront frame (`storefront/`), interface language (`i18n.ts`), shared primitives and icons |
| `package.json` | The npm workspace: `web-shared` and `swisscard_demo/storefront-web` (`npm ci` installs both) |

Sessions live in one process's memory in `demo_common`, so the API runs one worker.
