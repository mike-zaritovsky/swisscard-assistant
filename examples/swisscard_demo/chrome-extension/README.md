# Swisscard AI Assistant: Chrome extension (demo)

This extension adds the Swisscard AI Assistant to the live swisscard.ch website for demos. On
www.swisscard.ch, the header gets a new entry, **AI Assistant ✦ / KI-Assistent ✦**, before
"Search", and a blue **AI Assistant** button sits at the bottom right. Both open the assistant
in a side panel in the page's language (German or English).

It works only on www.swisscard.ch and changes nothing on Swisscard's side: the site normally
blocks embedded content from other domains, and the extension lifts that restriction in your
browser only, for swisscard.ch only. Every other site is untouched.

## Install (once, about a minute)

Works in Google Chrome and Microsoft Edge on Mac and Windows.

1. Unzip `swisscard-assistant-extension-<version>.zip` into a folder you keep, for example
   `Documents/swisscard-assistant-extension`. Chrome loads the extension from this folder, so
   do not delete or move it afterwards.
2. Open `chrome://extensions` (in Edge: `edge://extensions`).
3. Turn on **Developer mode** (top right in Chrome, left sidebar in Edge).
4. Click **Load unpacked** and select the unzipped folder (the one that contains
   `manifest.json`).
5. "Swisscard AI Assistant (demo)" appears in the list. Optionally pin it via the puzzle-piece
   icon in the toolbar.

## Use

1. Open https://www.swisscard.ch/de (or `/en` for English). If the page was already open, reload it.
2. Click **KI-Assistent ✦** in the header (or the blue button at the bottom right).
3. Close the panel with the ✕ next to it, the Esc key, or a click outside it.

The assistant answers in the language you write in; the DE | EN switch in its header changes
the interface. It answers from the Swisscard websites and has no access to any account.

## Turn off, update, remove

- **Turn off** between demos: switch the extension off on `chrome://extensions`. While it is
  on, swisscard.ch runs without its usual content-security restriction in your browser.
- **Update**: replace the folder's contents with the new version, then click the reload icon on
  the extension's card in `chrome://extensions`.
- **Remove**: click **Remove** on the extension's card.

## Troubleshooting

- **No "KI-Assistent" entry in the header**: reload swisscard.ch and check that the extension is
  switched on. Below tablet width the header hides its text links; use the button at the bottom right.
- **"Developer mode" or "Load unpacked" is greyed out**: your browser is managed by company IT
  policy, which blocks unpacked extensions. Ask IT, or use another browser profile or Edge.
- **The panel stays blank, or the assistant opens in a separate window**: the extension is off
  or outdated, or the assistant is not running at the configured URL.
