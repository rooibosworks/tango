"""The top buttons within thumb reach: today, A (the whole bar moves down), B (戻る in the menu,
turned down by the owner) and C (a round ‹ just above the menu).
Laid over the real app. Needs `serve_acct.py 5071 owner@example.com`. Usage: shoot.py <now|a|b|c> [port]"""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT = Path(__file__).parent / "shots"
look = sys.argv[1]
port = sys.argv[2] if len(sys.argv) > 2 else "5071"
# The lesson is the same in A and B: ‹, the progress and ⌂ sit under the answer buttons, 🔊 at the card's lower corner.
LESSON = """
html:not(#_) body.in-session .session-header { order: 9; margin: 10px 0 0; }
html:not(#_) body.in-session main.container { padding-top: 14px; padding-bottom: calc(4px + var(--sab, 0px)); }
html:not(#_) .card-speak { top: auto; bottom: 10px; right: 10px; }
html:not(#_) .back-button, html:not(#_) .summary-nav { display: none; }
"""
A = LESSON + """
html:not(#_) .top-bar.top-bar, html:not(#_) body #page-header.top-bar { position: fixed; z-index: 39; top: auto; left: 0; right: 0; bottom: calc(50px + var(--sab, 0px)); height: 44px; margin: 0; padding: 0 16px; }
html:not(#_) body[data-screen="levels"] #page-header, html:not(#_) body[data-screen="summary"] #page-header { display: none !important; }
html:not(#_) .top-bar::after { top: 3px; bottom: auto; }
html:not(#_) body > main:not(#_) { padding-top: 14px !important; }
html:not(#_) .tg-tabbar { border-top: 0; }
html:not(#_) { --tabbar-space: calc(104px + var(--sab, 0px)) !important; }
"""
B = LESSON + """
html:not(#_) .top-bar .top-bar-back, html:not(#_) #page-header .settings-link { display: none !important; }
html:not(#_) .top-bar .top-bar-back + h1, html:not(#_) .top-bar .deck-title { padding-right: 0; }
html:not(#_) .tg-tabbar { padding-left: 4px; padding-right: 4px; gap: 0; }
html:not(#_) .tg-tab.slot { color: var(--ink); }
"""
C = LESSON + """
html:not(#_) .top-bar .top-bar-back, html:not(#_) #page-header .settings-link { display: none !important; }
html:not(#_) .top-bar .top-bar-back + h1, html:not(#_) .top-bar .deck-title { padding-right: 0; }
.round-nav { position: fixed; z-index: 39; left: 16px; bottom: calc(68px + var(--sab, 0px)); display: grid; place-items: center; width: 48px; height: 48px; box-sizing: border-box; border: 1px solid var(--edge); border-radius: 50%; background: var(--surface); box-shadow: var(--puff); color: var(--ink); }
/* On Home the gear stands in the row under the decks, so it never covers one. */
.round-nav.in-row { position: static; align-self: end; width: 44px; height: 44px; }
html:not(#_) .deck-actions:has(.round-nav) { grid-template-columns: 1fr 1fr 44px; }
html:not(#_) body[data-screen="summary"] .round-nav { left: 33px; bottom: calc(95px + var(--sab, 0px)); }
.round-nav .tg-icon { width: 24px; height: 24px; }
/* The main button on a deck's page makes room for it. */
html:not(#_) .deck-add { padding-left: 60px; }
html:not(#_) .recent-page .host { padding-left: 60px; }
"""
# Puts the extra pieces in: the bar for practice and results (A), the first place in the menu (B).
JS = """([look, screen]) => {
  const back = '<svg class="tg-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>';
  if (look === 'a' && (screen === 'setup' || screen === 'results')) {
    const bar = document.createElement('header'); bar.className = 'top-bar';
    bar.innerHTML = `<a class="top-bar-back">${back}</a><h1>${screen === 'setup' ? 'My vocabulary' : '結果'}</h1>`;
    document.querySelector('body > main').prepend(bar);
  }
  if (look === 'b') {
    const menu = document.querySelector('.tg-tabbar'), slot = document.createElement('a');
    const gear = document.querySelector('.tg-tab-settings svg').outerHTML;
    slot.className = 'tg-tab slot'; slot.innerHTML = screen === 'home' ? gear + '設定' : back + '戻る';
    menu.prepend(slot);
  }
  if (look === 'c' && screen !== 'lesson') {
    const round = document.createElement('a');
    round.className = 'round-nav' + (screen === 'home' ? ' in-row' : '');
    round.innerHTML = screen === 'home' ? document.querySelector('.tg-tab-settings svg').outerHTML : back;
    (screen === 'home' ? document.querySelector('.deck-actions') : document.body).append(round);
  }
}"""
CSS = {"now": "/* today */", "a": A, "b": B, "c": C}[look]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    ctx = browser.new_context(locale="ja-JP", service_workers="block", viewport={"width": 393, "height": 793}, device_scale_factor=2, has_touch=True, is_mobile=True)
    ctx.add_init_script("sessionStorage.setItem('tango-splash-seen', '1'); let n = 7; Math.random = () => (n = n * 16807 % 2147483647) / 2147483647; addEventListener('DOMContentLoaded', () => document.documentElement.style.setProperty('--sab', '34px'));")
    page = ctx.new_page(); page.set_default_timeout(5000)
    url = f"http://127.0.0.1:{port}"
    # The moved buttons, for the rings in compare.py.
    boxes = {}
    # One picture with this look laid over the page.
    def snap(name):
        page.add_style_tag(content=CSS); page.evaluate(JS, [look, name]); page.wait_for_timeout(500)
        page.screenshot(path=OUT / f"{name}-{look}.png")
        boxes[name] = page.evaluate("() => [...document.querySelectorAll('.top-bar-back, .settings-link, .slot, .round-nav, .session-header button, .summary-nav button, .back-button, .card-speak')].map(e => e.getBoundingClientRect()).filter(b => b.width).map(b => [b.x, b.y, b.width, b.height])")
        print(look, name, "scrolls by", page.evaluate("document.scrollingElement.scrollHeight - innerHeight"))
    page.goto(url); page.wait_for_timeout(900); snap("home")
    page.goto(url); page.wait_for_timeout(700); page.click(".tg-deck[data-deck='main']"); page.wait_for_timeout(400); snap("setup")
    page.goto(url); page.wait_for_timeout(700); page.click(".tg-deck[data-deck='main']"); page.click("#start-session"); page.wait_for_timeout(600); snap("lesson")
    page.goto(url); page.wait_for_timeout(700); page.click(".tg-deck[data-deck='main']"); page.click("#start-session"); page.wait_for_timeout(600)
    # Play the lesson to its end: the first three words are missed, the rest known.
    for turn in range(130):
        if page.evaluate("document.body.dataset.screen") == "summary": break
        page.evaluate("turn => { const d = document.getElementById('missed-dialog'); if (d.open) document.getElementById('missed-dialog-close').click(); else if (document.querySelector('#choice-area:not(.hidden)')) [...document.querySelectorAll('#choice-grid button:not(:disabled)')].forEach(b => b.click()); else document.getElementById(turn < 4 ? 'missed-button' : 'remembered-button').click(); }", turn)
        page.wait_for_timeout(300)
    page.wait_for_timeout(1200); snap("results")
    for name, path in {"settings": "/settings", "deck": "/deck/main", "recent": "/recent", "mascot": "/mascot"}.items():
        page.goto(url + path); page.wait_for_timeout(700); snap(name)
    (OUT / f"boxes-{look}.json").write_text(json.dumps(boxes))
    browser.close()
