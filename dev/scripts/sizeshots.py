"""Pictures and measurements of every page at one screen size (2026-12-31).
Needs `serve_acct.py <port> owner@example.com`. Usage:
  sizeshots.py <port> <folder> [ja-JP|en-US] [width] [height] [light|dark]
Prints FAIL when a page scrolls, text is under 12px, or the last thing is under the tab bar."""
import sys
from playwright.sync_api import sync_playwright
port, out = sys.argv[1], sys.argv[2]
lang, width, height, scheme = (sys.argv[3:] + ["ja-JP", "393", "793", "light"][len(sys.argv) - 3:])[:4]
width, height = int(width), int(height)
phone = width <= 720
bad = []
# What a page looks like in numbers.
CHECK = """() => { const seen = e => { const b = e.getBoundingClientRect(); return b.width > 1 && b.height > 1 && b.top < innerHeight && !e.closest('.nav-stack, .season-decor, .cheer') && getComputedStyle(e).visibility !== 'hidden' };
  const all = [...document.querySelectorAll('body *')].filter(seen);
  const small = all.filter(e => [...e.childNodes].some(n => n.nodeType == 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 12).map(e => e.textContent.trim());
  const wide = all.filter(e => e.matches('button, a, p, h1, h2, strong') && e.getBoundingClientRect().right > innerWidth + 1 && !e.closest('.deck-picker')).map(e => e.textContent.trim().slice(0, 20));
  const bar = document.querySelector('.tg-tabbar'), top = bar && bar.offsetHeight && innerWidth <= 720 ? bar.getBoundingClientRect().top : innerHeight;
  const last = Math.max(0, ...all.filter(e => e.closest('main') && !e.closest('#word-list, .word-list, .deck-list, .is-scrolling, .card-stack, .tg-sheet')).map(e => e.getBoundingClientRect().bottom));
  return { over: document.scrollingElement.scrollHeight - innerHeight, left: Math.round(top - last), small, wide } }"""
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    ctx = browser.new_context(locale=lang, service_workers="block", viewport={"width": width, "height": height}, has_touch=True, is_mobile=phone, color_scheme=scheme)
    ctx.set_default_timeout(5000)
    # The room an iPhone keeps free above its home bar.
    ctx.add_init_script("sessionStorage.setItem('tango-splash-seen', '1');" + ("addEventListener('DOMContentLoaded', () => document.documentElement.style.setProperty('--sab', '34px'));" if phone and height > 700 else ""))
    page = ctx.new_page(); page.on("pageerror", lambda e: bad.append(str(e)))
    # One picture and its numbers.
    def snap(name, wait=500):
        page.wait_for_timeout(wait); page.screenshot(path=f"{out}/{name}.png"); r = page.evaluate(CHECK)
        ok = (name == "stats" or r["over"] <= 0 and (r["left"] >= 0 or name == "deck")) and not r["small"] and not r["wide"]
        print("PASS" if ok else "FAIL", name, r)
        if not ok: bad.append(name)
    # Runs one step; a step that can't be done is a failure, but the others still run.
    def step(name, do):
        try: do(); snap(name)
        except Exception as e: bad.append(name); print("FAIL", name, str(e).split("\n")[0])
    url = f"http://127.0.0.1:{port}"
    page.goto(url); snap("home", 900)
    step("menu", lambda: page.click(".deck-more >> nth=0"))
    page.goto(url); page.wait_for_timeout(700)
    step("setup", lambda: page.click(".tg-deck[data-deck='main']"))
    step("free", lambda: page.click("#setup-tabs button >> nth=1"))
    page.click("#setup-tabs button >> nth=0")
    step("lesson", lambda: page.click("#start-session"))
    step("flipped", lambda: page.click("#flashcard", position={"x": 60, "y": 200}))
    for name, path in {"add": "/add-vocabulary", "search": "/vocabulary-search", "deck": "/deck/main", "settings": "/settings", "stats": "/stats", "recent": "/recent", "mascot": "/mascot", "news": "/news"}.items():
        page.goto(url + path); snap(name, 700)
        if name == "add": step("byhand", lambda: page.click("#manual-button"))
        if name == "deck": step("word", lambda: page.click(".word-row >> nth=0"))
    browser.close()
print("ALL PASS" if not bad else f"{len(bad)} FAILED: {bad}")
raise SystemExit(1 if bad else 0)
