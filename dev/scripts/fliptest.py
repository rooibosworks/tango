"""カード mode: the first tap on every card flips it, even right after a swipe or when the
finger slides a little (2026-12-27). Needs `python dev/scripts/serve.py` (port 5055)."""
from playwright.sync_api import sync_playwright
import os
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
fails = []
# Print PASS or FAIL for one check.
def check(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok: fails.append(text)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME)
    ctx = br.new_context(locale="ja-JP", service_workers="block", viewport={"width": 393, "height": 852}, has_touch=True, is_mobile=True)
    ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
    pg = ctx.new_page(); errors = []; pg.on("pageerror", lambda e: errors.append(str(e)))
    cdp = ctx.new_cdp_session(pg)
    # One finger from (x0, y0) to (x1, y1).
    def touch(x0, y0, x1, y1, steps=6):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
        for i in range(1, steps + 1):
            if (x0, y0) != (x1, y1):
                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + (x1 - x0) * i / steps, "y": y0 + (y1 - y0) * i / steps}]})
            pg.wait_for_timeout(12)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}); pg.wait_for_timeout(450)
    shown = lambda: pg.evaluate("answerRevealed")
    pg.goto("http://127.0.0.1:5055/"); pg.wait_for_timeout(1800)
    pg.tap(".tg-deck[data-deck='main']"); pg.wait_for_timeout(400)
    pg.tap("#setup-tabs [data-tab='free']"); pg.tap(".mode-option[data-mode=flip]"); pg.tap(".level-button[data-size='10']"); pg.tap("#start-session"); pg.wait_for_timeout(700)
    touch(196, 400, 196, 400); check(shown(), "the first tap flips the first card")
    touch(196, 400, 196, 400); check(not shown(), "a second tap flips it back")
    for n in range(3):
        touch(100, 400, 320, 400); pg.wait_for_timeout(350)
        pg.evaluate("chooseOption(currentDeck[currentIndex].word)"); pg.wait_for_timeout(700)
        touch(196, 400, 196, 400); check(shown(), f"first tap flips right after swipe {n + 1}")
    touch(196, 400, 196, 400)
    for dx, dy in ((9, 0), (12, 2), (16, 2), (20, 4), (0, 16), (3, 20)):
        touch(196, 400, 196 + dx, 400 + dy); check(shown(), f"a tap that slides {dx},{dy}px flips once")
        touch(196, 400, 196, 400)
    before = pg.evaluate("currentIndex"); touch(196, 400, 246, 400)
    check(not shown() and pg.evaluate("currentIndex") == before, "a 50px drag springs back: no flip, no answer")
    touch(300, 400, 80, 400); pg.wait_for_timeout(300); check(pg.evaluate("missedDialog.open"), "a real swipe left still counts as a miss")
    check(not errors, f"no script errors {errors[:1]}")
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
raise SystemExit(1 if fails else 0)
