"""Buttons never have long text (house rule): at most 6 Japanese characters or 14 English ones.

Start dev/scripts/serve_acct.py on port 5071 first (owner@example.com, a fresh ACCT_STORE).
Every button in the page is measured, the ones that are hidden for now too.
"""
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5071"
PAGES = ["/", "/add-vocabulary", "/vocabulary-search", "/news", "/stats", "/settings", "/mascot", "/deck/main", "/recent"]
LIMIT = {"ja-JP": 6, "en-US": 14}
fails = 0

# The words on every real button. Answers, decks, rows in a list and tabs are content or choices, not buttons.
BUTTONS = """() => [...document.querySelectorAll('.tg-btn,.primary,.quiet-button,.small-button,.start-today,.random-start,.ai-button,.tip-button,.action-button')]
    .map(b => { const c = b.cloneNode(true); c.querySelectorAll('[aria-hidden],svg').forEach(x => x.remove()); return c.textContent.trim().replace(/[＋+›↗✦]/g, '').trim() })
    .filter(Boolean)"""


# Print one result and count the failures.
def check(ok, what):
    global fails
    fails += not ok
    print("PASS" if ok else "FAIL", what)


# The result Jisho would give, so its buttons can be measured too.
JISHO = {"results": [{"word": "意思", "reading": "いし", "meaning": "intention", "url": "https://jisho.org/word/x"}]}

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    for locale, limit in LIMIT.items():
        ctx = browser.new_context(locale=locale, viewport={"width": 393, "height": 793}, service_workers="block")
        ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
        page = ctx.new_page()
        for path in PAGES:
            page.goto(BASE + path)
            page.wait_for_timeout(900)
            words = page.evaluate(BUTTONS)
            long = [w for w in words if len(w) > limit]
            check(not long, f"{locale} {path}: {len(words)} buttons are short {long}")
        page.route("**/api/**jisho**", lambda route: route.fulfill(json=JISHO))
        page.goto(BASE + "/add-vocabulary")
        page.fill("#word-input", "募金テスト")   # not saved in any deck
        page.click("#jisho-button")
        page.wait_for_selector(".jisho-result", timeout=8000)
        words = page.evaluate(BUTTONS)
        long = [w for w in words if len(w) > limit]
        check(not long and len(words) == len(set(words)), f"{locale} 追加 with a Jisho result: short, and no two the same {words}")
        ctx.close()
    browser.close()

print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(bool(fails))
