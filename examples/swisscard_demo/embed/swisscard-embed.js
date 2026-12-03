// ==UserScript==
// @name         Swisscard AI Assistant (demo)
// @match        https://www.swisscard.ch/*
// @run-at       document-idle
// @grant        none
// ==/UserScript==
/*
 * Swisscard AI Assistant embed for www.swisscard.ch (demo).
 *
 * Adds the assistant two ways, each switchable below:
 *  - HEADER_ITEM: an "AI Assistant" / "KI-Assistent" entry in the site's meta navigation, before
 *    "Search", built from the site's own classes so it keeps the header's type and spacing;
 *  - BUTTON: a floating button in the site's button style (square, blue, uppercase) at the
 *    bottom right.
 * Both open the assistant in a side panel (an iframe of AGENT_URL) in the page's language.
 *
 * swisscard.ch's Content-Security-Policy allows iframes only from its own domains. When it blocks
 * AGENT_URL, the script opens the assistant in a popup window docked to the right instead. The
 * side panel works in a browser that lifts the CSP for the demo: the Chrome extension
 * (examples/swisscard_demo/chrome-extension) or scripts/swisscard_demo.py.
 */
(function () {
  // Only the top page of the site; never inside a frame (the assistant's own iframe included).
  if (window.top !== window || document.getElementById('sc-ai-panel')) return;

  var AGENT_URL = 'http://localhost:3000/'; // the assistant UI; a deployed https URL for a shared demo
  // The Chrome extension sets SWISSCARD_AI_CONFIG (its config.js) to the deployed URL.
  if (typeof SWISSCARD_AI_CONFIG !== 'undefined' && SWISSCARD_AI_CONFIG.agentUrl) AGENT_URL = SWISSCARD_AI_CONFIG.agentUrl;
  var HEADER_ITEM = true;
  var BUTTON = true;

  // Colours from swisscard.ch.
  var BLUE = '#4187de'; // primary buttons
  var BLUE_DARK = '#2a6fc4';
  var NAVY = '#263c53'; // headings

  var lang = (document.documentElement.lang || location.pathname.split('/')[1] || 'de').slice(0, 2).toLowerCase();
  var de = lang !== 'en';
  var LABEL = de ? 'KI-Assistent' : 'AI Assistant';
  var BUTTON_LABEL = de ? 'Fragen Sie unseren KI-Assistenten' : 'Ask our AI Assistant';
  var CLOSE_LABEL = de ? 'Schliessen' : 'Close';

  function spark(size, colour) {
    return (
      '<svg viewBox="0 0 24 24" width="' + size + '" height="' + size + '" fill="' + colour + '" aria-hidden="true">' +
      '<path d="M10 2.5l1.9 5.6 5.6 1.9-5.6 1.9L10 17.5l-1.9-5.6L2.5 10l5.6-1.9z"/>' +
      '<path d="M18.5 13.5l.9 2.1 2.1.9-2.1.9-.9 2.1-.9-2.1-2.1-.9 2.1-.9z"/></svg>'
    );
  }

  var css = document.createElement('style');
  css.textContent =
    '#sc-ai-button{position:fixed;right:32px;bottom:32px;z-index:2147483001;display:flex;align-items:center;gap:10px;' +
    'height:56px;padding:0 22px;border:none;border-radius:0;background:' + BLUE + ';color:#fff;cursor:pointer;' +
    'font:700 14px/1 Lato,"Helvetica Neue",Helvetica,Arial,sans-serif;letter-spacing:.06em;text-transform:uppercase;' +
    'box-shadow:0 6px 18px rgba(0,0,0,.18);transition:background .2s,transform .2s}' +
    '#sc-ai-button:hover{background:' + BLUE_DARK + ';transform:translateY(-2px)}' +
    '.sc-ai-header-link{color:' + BLUE + '!important}' +
    '.sc-ai-header-link .o-header-nav-meta__link-icon svg{display:block}' +
    '#sc-ai-overlay{display:none;position:fixed;inset:0;z-index:2147482999;background:rgba(0,0,0,.35)}' +
    '#sc-ai-panel{display:none;position:fixed;top:0;right:0;bottom:0;width:min(520px,100vw);z-index:2147483000;' +
    'background:#fff;box-shadow:-8px 0 32px rgba(0,0,0,.2);animation:sc-ai-in .28s cubic-bezier(.26,.62,.12,1)}' +
    '@keyframes sc-ai-in{from{transform:translateX(40px);opacity:0}to{transform:none;opacity:1}}' +
    '#sc-ai-panel iframe{width:100%;height:100%;border:none;display:block}' +
    // The close button sits outside the panel's left edge, clear of the assistant's own header.
    '#sc-ai-close{display:none;position:fixed;top:12px;right:calc(min(520px,100vw) + 12px);z-index:2147483001;' +
    'width:44px;height:44px;border:none;border-radius:0;background:' + NAVY + ';color:#fff;font-size:20px;' +
    'line-height:44px;cursor:pointer}' +
    '#sc-ai-close:hover{background:#000}' +
    '.sc-ai-open #sc-ai-overlay,.sc-ai-open #sc-ai-panel,.sc-ai-open #sc-ai-close{display:block}' +
    '.sc-ai-open #sc-ai-button{display:none}' +
    '@media (max-width:700px){#sc-ai-button{right:16px;bottom:16px;height:48px;padding:0 16px}' +
    '#sc-ai-button .sc-ai-text{display:none}#sc-ai-panel{top:56px;width:100vw}#sc-ai-close{top:6px;right:12px}}';
  document.head.appendChild(css);

  var overlay = document.createElement('div');
  overlay.id = 'sc-ai-overlay';
  var panel = document.createElement('div');
  panel.id = 'sc-ai-panel';
  panel.setAttribute('role', 'dialog');
  panel.setAttribute('aria-label', 'Swisscard ' + LABEL);
  var close = document.createElement('button');
  close.id = 'sc-ai-close';
  close.type = 'button';
  close.setAttribute('aria-label', CLOSE_LABEL);
  close.textContent = '✕';
  document.body.appendChild(overlay);
  document.body.appendChild(panel);
  document.body.appendChild(close);

  var src = AGENT_URL + (AGENT_URL.indexOf('?') < 0 ? '?' : '&') + 'lang=' + (de ? 'de' : 'en') + '&embed=1';
  var blocked = false;
  var popup = null;
  document.addEventListener('securitypolicyviolation', function (event) {
    if (event.blockedURI && AGENT_URL.indexOf(event.blockedURI.replace(/\/$/, '')) === 0) blocked = true;
  });

  function openPopup() {
    var width = 520;
    var left = (window.screenX || 0) + window.outerWidth - width;
    popup = window.open(src, 'sc-ai-assistant', 'popup,width=' + width + ',height=' + window.outerHeight + ',left=' + left + ',top=' + (window.screenY || 0));
  }

  function open() {
    if (blocked) return openPopup();
    if (!panel.firstChild) {
      var frame = document.createElement('iframe');
      frame.src = src;
      frame.title = 'Swisscard ' + LABEL;
      frame.allow = 'clipboard-write';
      panel.appendChild(frame);
      // A CSP block reports asynchronously; fall back to the popup once it does.
      setTimeout(function () {
        if (blocked) {
          shut();
          openPopup();
        }
      }, 400);
    }
    document.documentElement.classList.add('sc-ai-open');
  }

  function shut() {
    document.documentElement.classList.remove('sc-ai-open');
  }

  overlay.addEventListener('click', shut);
  close.addEventListener('click', shut);
  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') shut();
  });

  if (BUTTON) {
    var button = document.createElement('button');
    button.id = 'sc-ai-button';
    button.type = 'button';
    button.setAttribute('aria-label', BUTTON_LABEL);
    button.innerHTML = spark(20, '#fff') + '<span class="sc-ai-text">' + LABEL + '</span>';
    button.addEventListener('click', open);
    document.body.appendChild(button);
  }

  // The header renders server-side, so its search entry is there at document-idle; retry briefly
  // in case a script re-renders it.
  function addHeaderItem(attempt) {
    if (document.querySelector('.sc-ai-header-item')) return;
    var search = document.querySelector('.o-header-nav-meta [data-overlay-id="overlay-search"]');
    var item = search && search.closest('li');
    if (!item) {
      if (attempt < 20) setTimeout(function () { addHeaderItem(attempt + 1); }, 250);
      return;
    }
    var entry = document.createElement('li');
    entry.className = 'o-header-nav-meta__item sc-ai-header-item';
    entry.innerHTML =
      '<a class="o-header-nav-meta__link o-header-nav-meta__link-with-icon sc-ai-header-link" href="#" role="button">' +
      '<span class="o-header-nav-meta__link-text">' + LABEL + '</span>' +
      '<span class="o-header-nav-meta__link-icon">' + spark(22, BLUE) + '</span></a>';
    entry.querySelector('a').addEventListener('click', function (event) {
      event.preventDefault();
      open();
    });
    item.parentNode.insertBefore(entry, item);
  }
  if (HEADER_ITEM) addHeaderItem(0);

  // The assistant UI can ask to close the panel.
  window.addEventListener('message', function (event) {
    if (event.data === 'sc-ai-close') shut();
  });
  window.SwisscardAI = { open: open, close: shut };
})();
