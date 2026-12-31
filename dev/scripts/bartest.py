"""The bar at the top of every page on a phone, and no English on a Japanese phone (2026-12-28).
Sizes are the real page of a Home Screen app: 793 high on an iPhone with an 852-point screen.
Needs `serve_acct.py 5071 owner@example.com`."""
from playwright.sync_api import sync_playwright
import json, os, re
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
JA = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/../../tangoapp/i18n/ja.json", encoding="utf-8"))
fails = []
# Print PASS or FAIL for one check.
def check(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok: fails.append(text)
# Names that may stay in Latin letters: deck names come from the database.
ALLOWED = r"My vocabulary|Common|School|Tango|Jisho|JSON|AI|NHK|N2|iPhone|Google|Backspace|owner@example.com"
# Texts on the page that aren't in Japanese: only the short capital labels a page would write itself.
LABELS = """() => [...document.querySelectorAll('h1,h2,h3,label,button,.section-kicker,.card-title,.tg-tab,p')].filter(e => !e.closest('.bubble-choice,.tg-deck,#deck-list,.word-bubble-choices,[class*=choice]')).map(e => e.textContent.trim()).filter(Boolean)"""
PAGES = {"/stats": "記録", "/news": None, "/vocabulary-search": JA["nav.searchWords"], "/add-vocabulary": JA["nav.addWords"], "/settings": JA["nav.settings"], "/mascot": JA["settings.mascot"], "/deck/main": "My vocabulary"}
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME)
    def phone(lang="ja-JP", height=793, width=393):
        ctx = br.new_context(locale=lang, service_workers="block", viewport={"width": width, "height": height}, has_touch=True, is_mobile=True)
        ctx.set_default_timeout(5000); ctx.add_init_script("if (window.top === window) sessionStorage.setItem('tango-splash-seen','1')")
        pg = ctx.new_page(); pg.errors = []; pg.on("pageerror", lambda e: pg.errors.append(str(e))); pg.goto("http://127.0.0.1:5071/"); pg.wait_for_timeout(1700); return pg
    strip = lambda pg: pg.evaluate("[...new Set([...document.querySelectorAll('meta[name=theme-color]')].map(m => m.content))].join()")
    pg = phone(); brand, page = pg.evaluate("['--brand-fill','--bg'].map(n => getComputedStyle(document.documentElement).getPropertyValue(n).trim())")
    total = sum(int(n) for n in re.findall(r"今日 (\d+)枚", " ".join(pg.eval_on_selector_all(".tg-deck .is-today", "e => e.map(x => x.textContent)"))))
    check(total > 0 and pg.inner_text("#bar-today").replace(" ", "").replace("\n", "") == f"今日{total}枚", f"Home: today's cards from all decks ({total})")
    check(not pg.is_visible("h1"), "Home: no Tango title on a phone")
    box = pg.evaluate("(() => { const a = document.querySelector('#page-header').getBoundingClientRect(), g = document.querySelector('.settings-link').getBoundingClientRect(), icon = document.querySelector('.settings-link .tg-icon').getBoundingClientRect(), t = document.querySelector('#bar-today').getBoundingClientRect(); return [a.left, a.right, a.top, icon.right, g.top >= a.top && g.bottom <= a.bottom, (t.left + t.right) / 2] })()")
    check(box[:3] == [0, 393, 0] and box[3] <= 380 and box[4] and abs(box[5] - 196.5) < 3, f"Home: the bar goes edge to edge, ⚙ inside it, the count in the middle {box}")
    check(strip(pg) == brand, "Home: the clock strip has the bar's colour")
    pg.evaluate("renderBarToday(0, true)"); check(pg.inner_text("#bar-today") == JA["bar.done"], "Home: nothing left today says so")
    pg.evaluate("renderBarToday(0, false)"); check(pg.inner_text("#bar-today") == "", "Home: and nothing at all before the decks are known")
    for url, title in PAGES.items():
        pg.evaluate("u => TangoNav.go(u)", url); pg.wait_for_timeout(1500)
        f = next(f for f in pg.frames[1:] if f.url.endswith(url))   # not Home, whose address changes along
        bar = f.evaluate("(() => { const b = document.querySelector('.top-bar').getBoundingClientRect(); return [b.left, b.right, b.top, getComputedStyle(document.querySelector('.top-bar')).backgroundColor] })()")
        check(bar[:3] == [0, 393, 0] and (title is None or title in f.inner_text(".top-bar h1")) and strip(pg) == brand, f"{url}: its name in the bar")
        over = f.evaluate("document.scrollingElement.scrollHeight - innerHeight")
        check(url == "/stats" or over <= 0, f"{url}: fits the real phone ({over})")
        english = [t for t in f.evaluate(LABELS) if re.search(r"[A-Za-z]{4,}", re.sub(ALLOWED, "", t)) and not re.search(r"[ぁ-んァ-ン一-龥]", t)]
        check(not english, f"{url}: no English labels {english[:3]}")
    f = next(f for f in pg.frames[1:] if f.url.endswith("/deck/main")); f.tap(".top-bar-back"); pg.wait_for_timeout(700)
    check(pg.evaluate("TangoNav.current ? TangoNav.current() : 'home'") == "home", "the arrow in the bar goes one step back")
    pg.tap(".tg-deck[data-deck='main']"); pg.wait_for_timeout(600); check(strip(pg) == page, "choosing a mode has no bar, so the strip is the page's colour")
    check(not pg.errors, f"no script errors {pg.errors[:1]}")
    pg = phone("en-US"); pg.evaluate("TangoNav.go('/mascot')"); pg.wait_for_timeout(1500); f = next(f for f in pg.frames[1:] if f.url.endswith("/mascot"))
    over = f.evaluate("document.scrollingElement.scrollHeight - innerHeight"); check(over <= 0, f"/mascot fits in English too ({over})")
    pg = phone("en-US", 647, 375)   # an iPhone SE's page
    check("Today" in pg.inner_text("#bar-today") and pg.evaluate("(() => { const a = document.querySelector('.bar-streak').getBoundingClientRect(), t = document.querySelector('#bar-today').getBoundingClientRect(), g = document.querySelector('.settings-link').getBoundingClientRect(); return a.right <= t.left && t.right <= g.left })()"), "English on a small phone: nothing overlaps in the bar")
    ctx = br.new_context(locale="ja-JP", service_workers="block", viewport={"width": 1100, "height": 800}); ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')"); pg = ctx.new_page()
    pg.goto("http://127.0.0.1:5071/"); pg.wait_for_timeout(1200); check(pg.is_visible("#bar-today") and pg.is_visible(".tg-tab-settings"), "a computer has the same bar, and the menu at the left")
    off = pg.evaluate("(() => { const mid = r => (r.top + r.bottom) / 2, pill = document.getElementById('bar-streak'); return Math.abs(mid(pill.getBoundingClientRect()) - mid(document.getElementById('bar-streak-count').getBoundingClientRect())) })()")
    check(off < 2, f"the streak is in the middle of its pill ({off})")
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
raise SystemExit(1 if fails else 0)
