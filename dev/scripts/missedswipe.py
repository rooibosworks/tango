"""The answer card after a miss can be swiped away right away, without tapping first (2026-12-13).
Needs `python dev/scripts/serve.py` (port 5055). Usage: python dev/scripts/missedswipe.py"""
import sys
from playwright.sync_api import sync_playwright
import os
BASE = "http://127.0.0.1:5055"
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
fails = []
def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond: fails.append(msg)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME)
    ctx = br.new_context(locale="ja-JP", service_workers="block", viewport={"width": 393, "height": 852}, has_touch=True, is_mobile=True)
    ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
    pg = ctx.new_page(); errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    cdp = ctx.new_cdp_session(pg)
    def drag(x, y0, y1):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y0}]})
        for i in range(1, 9):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y0 + (y1 - y0) * i / 8}]})
            pg.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(500)
    def start(mode):
        pg.goto(BASE + "/"); pg.wait_for_timeout(1800)
        pg.tap(".tg-deck[data-deck='main']"); pg.wait_for_timeout(400)
        pg.tap("#setup-tabs [data-tab='free']"); pg.tap(f".mode-option[data-mode={mode}]"); pg.tap(".level-button[data-size='10']"); pg.tap("#start-session"); pg.wait_for_timeout(700)
    def center():
        return pg.evaluate("(() => {const r = missedDialog.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]})()")
    for mode, miss in (("flip", None), ("reading", "#missed-button")):
        if len(sys.argv) > 1 and mode not in sys.argv[1:]: continue   # e.g. `missedswipe.py flip`: only that part
        start(mode)
        if miss: pg.tap(miss)
        else:
            # カード mode: swipe the card to the left (didn't know it)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 300, "y": 400}]})
            for i in range(1, 11):
                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 300 - 22 * i, "y": 400}]}); pg.wait_for_timeout(16)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(500)
        check(pg.evaluate("missedDialog.open && missedDialog.classList.contains('is-counting')"), f"{mode}: answer card is counting down")
        x, y = center()
        drag(x, y, y - 200)   # swipe up straight away, no tap first
        check(not pg.evaluate("missedDialog.open"), f"{mode}: swiping up right away closes the card")
        pg.wait_for_timeout(300)
        pg.evaluate("1")
        # swipe down the same way
        start(mode)
        if miss: pg.tap(miss)
        else:
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 300, "y": 400}]})
            for i in range(1, 11):
                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 300 - 22 * i, "y": 400}]}); pg.wait_for_timeout(16)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(500)
        x, y = center(); drag(x, y, y + 200)
        check(not pg.evaluate("missedDialog.open"), f"{mode}: swiping down right away closes the card")
        # the whole screen can be swiped: below the card, above it, and on its own edge (2026-12-27)
        for where in ("below", "above", "edge"):
            start(mode)
            if miss: pg.tap(miss)
            else: pg.evaluate("showMissedCard(currentDeck[0], 3)")
            pg.wait_for_timeout(450)
            top, bottom, left = pg.evaluate("(() => {const r = missedDialog.getBoundingClientRect(); return [r.top, r.bottom, r.left]})()")
            sx, sy, ey = {"below": (196, bottom + 80, bottom - 120), "above": (196, top - 40, top + 160), "edge": (left + 8, (top + bottom) / 2, (top + bottom) / 2 - 200)}[where]
            drag(sx, sy, ey)
            check(not pg.evaluate("missedDialog.open"), f"{mode}: a swipe starting {where} the card closes it")
        # a tap still just stops the countdown
        start(mode)
        if miss: pg.tap(miss)
        else:
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 300, "y": 400}]})
            for i in range(1, 11):
                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 300 - 22 * i, "y": 400}]}); pg.wait_for_timeout(16)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(500)
        pg.tap("#missed-dialog-word"); pg.wait_for_timeout(300)
        check(pg.evaluate("missedDialog.classList.contains('is-paused')") and pg.evaluate("missedDialog.open"), f"{mode}: a tap still stops the countdown")
        # a small drag springs back and stays open
        x, y = center(); drag(x, y, y + 20)
        check(pg.evaluate("missedDialog.open") and pg.evaluate("missedDialog.style.transform") == "", f"{mode}: a small drag springs back")
        # a stationary wait: untouched card closes by itself
        start(mode)
        if miss: pg.tap(miss)
        else:
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 300, "y": 400}]})
            for i in range(1, 11):
                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 300 - 22 * i, "y": 400}]}); pg.wait_for_timeout(16)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(5200)
        check(not pg.evaluate("missedDialog.open"), f"{mode}: untouched card still fades away by itself")
    check(not errors, f"no script errors {errors[:3]}")
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
