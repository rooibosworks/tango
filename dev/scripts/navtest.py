"""Straight-line navigation test (2026-12-12): back goes one step, Home works from every step,
nothing scrolls. Needs `python dev/scripts/serve.py`. Usage: python dev/scripts/navtest.py [outdir]"""
from playwright.sync_api import sync_playwright
import os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/navtest"; os.makedirs(OUT, exist_ok=True)
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
fails = []
def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond: fails.append(msg)
def screen(pg): return pg.evaluate("document.body.dataset.screen")
def over(pg): return pg.evaluate("document.documentElement.scrollHeight - innerHeight")
def finish(pg):
    for i in range(120):
        if pg.is_visible("#summary-section"): return
        if pg.evaluate("currentRound") == 1 and pg.evaluate("currentIndex") < 3 and not pg.evaluate("!!(currentDeck[currentIndex] && currentDeck[currentIndex].__repeat)"):
            pg.evaluate("markMissed()")
        else:
            pg.evaluate("if (cardMode === 'flip' && !answerRevealed) revealCurrentAnswer(); markRemembered()")
        pg.wait_for_timeout(60)
        if pg.evaluate("document.getElementById('missed-dialog').open"):
            pg.evaluate("document.getElementById('missed-dialog').close()")
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME)
    for loc, (w, h) in [("ja-JP", (393, 852)), ("en-US", (393, 852)), ("ja-JP", (375, 667)), ("en-US", (375, 667))]:
        tag = f"{loc[:2]}-{h}"
        ctx = br.new_context(locale=loc, service_workers="block", viewport={"width": w, "height": h}, has_touch=True, is_mobile=True, device_scale_factor=2)
        ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1'); localStorage.setItem('tango-mascot-v1','owl')")
        pg = ctx.new_page(); pg.on("dialog", lambda d: d.accept())
        pg.goto("http://127.0.0.1:5055/"); pg.wait_for_timeout(1500)
        pg.tap(".tg-deck[data-deck='main']"); pg.wait_for_timeout(400)
        check(screen(pg) == "levels" and over(pg) <= 0, f"{tag} setup opens, no scroll ({over(pg)})")
        pg.screenshot(path=f"{OUT}/{tag}-1setup.png")
        pg.tap("#back-to-decks"); pg.wait_for_timeout(200)
        check(screen(pg) == "home", f"{tag} setup ‹ goes home")
        pg.tap(".tg-deck[data-deck='main']"); pg.wait_for_timeout(300)
        pg.tap("#setup-tabs [data-tab='free']"); pg.tap(".mode-option[data-mode=flip]"); pg.tap(".level-button[data-size='10']"); pg.tap("#start-session"); pg.wait_for_timeout(600)
        check(pg.is_visible("#session-home-button") and over(pg) <= 0, f"{tag} lesson has home button, no scroll")
        pg.screenshot(path=f"{OUT}/{tag}-2lesson.png")
        pg.tap("#exit-session-button"); pg.tap(".tg-dialog [data-yes]"); pg.wait_for_timeout(300)
        check(screen(pg) == "levels", f"{tag} lesson ‹ goes back to setup")
        check(pg.get_attribute(".mode-option[data-mode=flip]", "aria-checked") == "true", f"{tag} setup keeps last mode")
        pg.tap("#start-session"); pg.wait_for_timeout(600)
        pg.tap("#session-home-button"); pg.tap(".tg-dialog [data-yes]"); pg.wait_for_timeout(300)
        check(screen(pg) == "home", f"{tag} lesson home icon goes home")
        pg.tap(".tg-deck[data-deck='main']"); pg.wait_for_timeout(300)
        pg.tap("#start-session"); pg.wait_for_timeout(600)
        finish(pg); pg.wait_for_timeout(1200)
        check(pg.is_visible("#summary-section") and over(pg) <= 0, f"{tag} summary shows, no scroll ({over(pg)})")
        pg.screenshot(path=f"{OUT}/{tag}-3summary.png")
        pg.tap("#summary-back-button"); pg.wait_for_timeout(300)
        check(screen(pg) == "levels", f"{tag} summary ‹ goes back to setup")
        pg.tap("#setup-tabs [data-tab='free']")   # today's cards are done: practise freely (2026-12-18)
        pg.tap("#start-session"); pg.wait_for_timeout(600); finish(pg); pg.wait_for_timeout(1000)
        pg.tap("#repeat-level-button"); pg.wait_for_timeout(500)
        check(screen(pg) == "study", f"{tag} again starts a lesson ({screen(pg)})")
        finish(pg); pg.wait_for_timeout(1000)
        pg.tap("#summary-home-button"); pg.wait_for_timeout(300)
        check(screen(pg) == "home", f"{tag} summary home icon goes home")
        ctx.close()
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
