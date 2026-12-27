"""↶ in a lesson: back to the last card, and the accidental answer is gone for good, also after
syncing (2026-12-27). Needs `serve.py` (5055) and `serve_acct.py 5071 owner@example.com`."""
from playwright.sync_api import sync_playwright
import os
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
fails = []
# Print PASS or FAIL for one check.
def check(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok: fails.append(text)
# The parts of the lesson that must come back exactly.
STATE = """() => JSON.stringify({i: currentIndex, r: currentRound, deck: currentDeck.map(c => c.word + (c.__repeat ? "*" : "")),
    m: missedThisRound.map(c => c.word), f: missedFirstRound.map(c => c.word), ok: [...firstRoundRemembered], c: [...correctedWords], q: [...repeatCounts], log: TangoLog.read().answers.length})"""
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME)
    def lesson(port, mode):
        ctx = br.new_context(locale="ja-JP", service_workers="block", viewport={"width": 393, "height": 852}, has_touch=True, is_mobile=True)
        ctx.set_default_timeout(5000); ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
        pg = ctx.new_page(); pg.errors = []; pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.goto(f"http://127.0.0.1:{port}/"); pg.wait_for_timeout(1800)
        pg.tap(".tg-deck[data-deck='main']"); pg.wait_for_timeout(300); pg.tap("#setup-tabs [data-tab='free']")
        pg.tap(f".mode-option[data-mode={mode}]"); pg.tap(".level-button[data-size='10']"); pg.tap("#start-session"); pg.wait_for_timeout(600)
        return pg
    # Flip, then 覚えた: a flipped card needs no proof.
    def know(pg): pg.evaluate("revealCurrentAnswer()"); pg.tap("#remembered-button")
    word = lambda pg: pg.evaluate("currentDeck[currentIndex].word")
    pg = lesson(5055, "flip")
    check(pg.is_disabled("#undo-button"), "nothing to undo on the first card")
    check(pg.evaluate("document.scrollingElement.scrollHeight - innerHeight") <= 0, "no scrolling")
    first, before = word(pg), pg.evaluate(STATE)
    know(pg); pg.wait_for_timeout(300); pg.tap("#undo-button"); pg.wait_for_timeout(400)
    check(word(pg) == first and pg.evaluate(STATE) == before, "覚えた by accident: everything is as it was")
    check(pg.is_disabled("#undo-button"), "and there is nothing more to undo")
    pg.tap("#missed-button"); pg.wait_for_timeout(400); pg.keyboard.press("Backspace"); pg.wait_for_timeout(400)
    check(not pg.evaluate("missedDialog.open") and pg.evaluate(STATE) == before, "もう一回 by accident: Backspace closes the meaning card and undoes it")
    seen = []
    for _ in range(3): seen.append(pg.evaluate(STATE)); know(pg); pg.wait_for_timeout(250)
    back = []
    for _ in range(3): pg.tap("#undo-button"); pg.wait_for_timeout(350); back.append(pg.evaluate(STATE))
    check(back == seen[::-1], "three cards back, one by one")
    # Miss the first card, know the rest: the review round starts; going back returns to round 1.
    pg.evaluate("repeatCounts.set(currentDeck[0].word, 2)")   # so it isn't asked again within the round
    pg.tap("#missed-button"); pg.wait_for_timeout(300); pg.evaluate("missedDialog.close()")
    last = ""
    while pg.evaluate("currentRound") == 1: last = pg.evaluate(STATE); know(pg); pg.wait_for_timeout(200)
    pg.tap("#undo-button"); pg.wait_for_timeout(300); check(pg.evaluate(STATE) == last, "back from the review round to the last card of the first")
    check(not pg.errors, f"no script errors {pg.errors[:1]}")
    pg = lesson(5055, "flip"); before = pg.evaluate(STATE); shown = "() => [proving, rememberedButton.offsetParent !== null, choiceArea.offsetParent !== null].join()"
    pg.tap("#remembered-button"); pg.wait_for_timeout(200); check(pg.evaluate(shown) == "true,false,true", "覚えた without flipping: the meanings show")
    pg.tap("#undo-button"); pg.wait_for_timeout(300); check(pg.evaluate(shown) == "false,true,false" and pg.evaluate(STATE) == before, "↶ while the meanings show: back to the card, nothing answered")
    pg.tap("#remembered-button"); pg.wait_for_timeout(200)
    pg.evaluate("[...document.querySelectorAll('.choice-button')].find(b => b.dataset.word !== currentDeck[0].word).click()"); pg.evaluate("undoLastAnswer()")
    pg.wait_for_timeout(1000); check(pg.evaluate("missedDialog.open"), "proving: going back waits until the answer has been shown")
    pg.evaluate("undoButton.click()"); pg.wait_for_timeout(300); check(pg.evaluate(STATE) == before, "proving: a wrong pick can be taken back")
    pg.tap("#remembered-button"); pg.wait_for_timeout(200)
    check(pg.evaluate("!typedResult && !document.querySelector('.choice-button.is-wrong')"), "proving: and the card can be answered again")
    # Through a sync: the server keeps every answer it saw, but not one taken back.
    pg = lesson(5071, "flip"); w = word(pg)
    saved = lambda: pg.evaluate("async w => (await (await fetch('/api/progress', {cache: 'no-store'})).json()).data.log.answers.filter(a => a[2] === w).length", w)
    n = saved(); know(pg); pg.wait_for_timeout(200); pg.evaluate("TangoAccount.syncNow()"); pg.wait_for_timeout(700)
    check(saved() == n + 1, "the answer reached the account")
    pg.tap("#undo-button"); pg.wait_for_timeout(200); pg.evaluate("TangoAccount.syncNow()"); pg.wait_for_timeout(700)
    check(saved() == n, "taken back: gone from the account too")
    pg.reload(); pg.wait_for_timeout(2000)
    check(pg.evaluate("w => TangoLog.read().answers.filter(a => a[2] === w).length", w) == n, "and it doesn't come back after opening Tango again")
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
raise SystemExit(1 if fails else 0)
