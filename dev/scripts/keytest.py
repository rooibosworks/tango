"""Tango with a keyboard: Space and Enter tap, arrows answer, no mouse needed (2026-12-27).
Needs `python dev/scripts/serve.py` (port 5055)."""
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
    ctx = br.new_context(locale="ja-JP", service_workers="block", viewport={"width": 1200, "height": 800})
    ctx.set_default_timeout(5000)
    ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
    pg = ctx.new_page(); errors = []; pg.on("pageerror", lambda e: errors.append(str(e)))
    # Press a key and give the page a moment.
    def key(name, wait=450): pg.keyboard.press(name); pg.wait_for_timeout(wait)
    is_open = lambda: pg.evaluate("missedDialog.open")
    paused = lambda: pg.evaluate("missedDialog.classList.contains('is-paused')")
    where = lambda: pg.evaluate("currentIndex")
    # Open どう練習する？ with a mode picked, and start the lesson with a key.
    def start(mode, with_key):
        pg.goto("http://127.0.0.1:5055/"); pg.wait_for_timeout(1200)
        pg.click(".tg-deck[data-deck='main']"); pg.wait_for_timeout(300); pg.click("#setup-tabs [data-tab='free']")
        pg.click(f".mode-option[data-mode={mode}]"); pg.click(".level-button[data-size='10']"); key(with_key, 600)
        check(pg.is_visible("#flashcard"), f"{mode}: {with_key} starts the lesson")
    for tap in ("Space", "Enter"):
        start("flip", tap)
        key(tap); check(pg.evaluate("answerRevealed"), f"{tap} flips the card")
        key(tap); check(not pg.evaluate("answerRevealed"), f"{tap} flips it back")
        key("ArrowRight"); check(where() == 0 and pg.is_visible("#choice-area"), "→ means got it: prove it")
        n = pg.evaluate("[...document.querySelectorAll('.choice-button')].findIndex(b => b.dataset.word === currentDeck[0].word) + 1")
        key(str(n), 900); check(where() == 1, "the right number goes to the next card")
        key("ArrowLeft"); check(is_open() and not paused(), "← opens the meaning card, counting down")
        at = where(); key("ArrowRight"); check(is_open() and where() == at, "→ doesn't answer the card behind it")
        n = pg.evaluate("TangoLog.read().answers.length")
        key("ArrowLeft"); check(is_open() and where() == at and pg.evaluate("TangoLog.read().answers.length") == n, "nor does ←, while it counts down")
        key(tap); check(is_open() and paused(), f"{tap} stops the countdown")
        key("ArrowLeft"); key("ArrowRight"); check(is_open() and paused() and where() == at and pg.evaluate("TangoLog.read().answers.length") == n, "nor either of them once it's stopped")
        check("スペースかEnter" in pg.inner_text(".missed-swipe-hint"), "the card names the keys")
        pg.wait_for_timeout(300); key(tap, 600); check(not is_open(), f"{tap} again goes on")
        key("ArrowLeft"); key("ArrowDown", 600); check(not is_open(), "↓ sends the meaning card away without stopping it first")
        # A button clicked with the mouse must not be pressed again by the next Space.
        pg.click("#missed-button"); pg.wait_for_timeout(400); key(tap); key(tap, 600); at = where()
        key(tap); check(where() == at and not is_open() and pg.evaluate("answerRevealed"), f"after clicking もう一回 with the mouse, {tap} flips the next card")
    start("flip", "Space"); key("ArrowRight")
    n = pg.evaluate("[...document.querySelectorAll('.choice-button')].findIndex(b => b.dataset.word !== currentDeck[0].word) + 1")
    key(str(n), 900); check(is_open(), "proving: a number key picks an answer")
    key("Space"); check(paused(), "proving: Space stops the countdown"); key("Space", 600); check(not is_open(), "proving: Space goes on")
    start("reading", "Enter")
    pg.focus("#kana-input"); pg.keyboard.type("んん"); key("Enter", 900); check(is_open(), "読み: Enter checks the typed answer")
    check(not paused(), "読み: that same Enter doesn't stop the countdown")
    key("Enter"); key("Enter", 600); check(not is_open(), "読み: Enter stops, Enter goes on")
    check(pg.evaluate("document.activeElement.id") == "kana-input", "読み: you can type the next one straight away")
    pg.keyboard.type("た く"); check(pg.input_value("#kana-input") == "た く", "Space still types a space in a text field")
    # Safari has no vibrate(): Tango flips a hidden switch instead, which must not keep the keyboard.
    pg.add_init_script("Object.defineProperty(Navigator.prototype, 'vibrate', {value: undefined}); const real = matchMedia; window.matchMedia = q => q === '(any-pointer: coarse)' ? {matches: true} : real.call(window, q);")
    start("flip", "Space")
    for turn in range(3):
        key("ArrowRight"); at = where()
        n = pg.evaluate("[...document.querySelectorAll('.choice-button')].findIndex(b => b.dataset.word === currentDeck[currentIndex].word) + 1")
        pg.click(f".choice-button:nth-child({n})") if turn == 1 else pg.keyboard.press(str(n))
        pg.wait_for_timeout(850)
        check(where() == at + 1 and pg.evaluate("document.activeElement.tagName") != "INPUT", f"like Safari: proved it, and nothing hidden holds the keyboard ({turn + 1})")
    key("ArrowRight"); check(pg.is_visible("#choice-area"), "like Safari: → works on the next card without a click")
    check(not errors, f"no script errors {errors[:1]}")
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
raise SystemExit(1 if fails else 0)
