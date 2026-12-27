"""カード: after 覚えた you prove it by picking the English meaning from 4 (2026-12-27).
Needs `python dev/scripts/serve.py` (port 5055)."""
from playwright.sync_api import sync_playwright
import json, os
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# The real word lists in the repo (up to 250 words from each).
DECKS = [json.load(open(f"{REPO}/{name}.json", encoding="utf-8"))[:250] for name in ("db", "common", "school")]
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
fails = []
# Print PASS or FAIL for one check.
def check(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok: fails.append(text)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME)
    for lang in ("ja-JP", "en-US"):
        ctx = br.new_context(locale=lang, service_workers="block", viewport={"width": 393, "height": 852}, has_touch=True, is_mobile=True)
        ctx.set_default_timeout(5000)
        ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
        pg = ctx.new_page(); errors = []; pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto("http://127.0.0.1:5055/"); pg.wait_for_timeout(1500)
        pg.tap(".tg-deck[data-deck='main']"); pg.wait_for_timeout(400); pg.tap("#setup-tabs [data-tab='free']")
        check(pg.locator(".mode-option").count() == 4, f"{lang}: 英語 is not a mode of its own")
        pg.tap(".mode-option[data-mode=flip]"); pg.tap(".level-button[data-size='10']"); pg.tap("#start-session"); pg.wait_for_timeout(600)
        check(not pg.is_visible("#choice-area"), f"{lang}: the card starts without the meanings")
        # Swipe right, like on the phone.
        cdp = ctx.new_cdp_session(pg)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 90, "y": 400}]})
        for i in range(1, 11): cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 90 + 22 * i, "y": 400}]}); pg.wait_for_timeout(12)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}); pg.wait_for_timeout(700)
        texts = pg.eval_on_selector_all(".choice-button", "bs => bs.map(b => b.textContent)")
        check(len(texts) == 4 and len(set(texts)) == 4, f"{lang}: swiping right shows 4 different meanings {texts}")
        check(pg.evaluate("choiceMeaning(currentDeck[0])") in texts and pg.evaluate("currentIndex") == 0, f"{lang}: the right one is there, same card")
        check(pg.inner_text("#word") == pg.evaluate("currentDeck[0].word") and not pg.is_visible("#meaning") and not pg.is_visible("#flip-hint"), f"{lang}: the card shows only the kanji")
        check(pg.evaluate("document.scrollingElement.scrollHeight - innerHeight") <= 0, f"{lang}: no scrolling")
        pg.screenshot(path=f"/tmp/prove-{lang[:2]}.png")
        pg.tap("#word"); pg.wait_for_timeout(200)
        check(not pg.evaluate("answerRevealed"), f"{lang}: no peeking while proving it")
        word = pg.evaluate("currentDeck[0].word"); n = pg.evaluate("TangoLog.read().answers.length")
        pg.tap(f'.choice-button[data-word="{word}"]'); pg.wait_for_timeout(800)
        check(pg.evaluate("currentIndex") == 1 and pg.is_visible("#remembered-button") and not pg.is_visible("#choice-area"), f"{lang}: right: the next card, back to normal")
        check(pg.evaluate("TangoLog.read().answers.at(-1).slice(2)") == [word, 1, "flip"] and pg.evaluate("TangoLog.read().answers.length") == n + 1, f"{lang}: saved once, as right, in カード")
        word = pg.evaluate("currentDeck[1].word"); pg.tap("#remembered-button"); pg.wait_for_timeout(300)
        wrong = pg.query_selector(f'.choice-button:not([data-word="{word}"])'); said = wrong.inner_text(); wrong.tap(); pg.wait_for_timeout(900)
        check(pg.evaluate("missedDialog.open") and said in pg.inner_text("#missed-dialog-yours"), f"{lang}: wrong: the meaning card, with what you picked")
        check(pg.evaluate("TangoLog.read().answers.at(-1).slice(2)") == [word, 0, "flip"], f"{lang}: saved as missed")
        pg.evaluate("missedDialog.close()"); pg.wait_for_timeout(200)
        pg.tap("#word"); pg.wait_for_timeout(450); pg.tap("#remembered-button"); pg.wait_for_timeout(300)
        check(pg.evaluate("currentIndex") == 3, f"{lang}: a flipped card goes straight on")
        # Every word in the bigger decks gets fair choices: 4 different, none sharing a meaning.
        bad = pg.evaluate("""decks => {
            const out = []; proving = true;
            for (const deck of decks) {
                originalDeck = deck;
                for (const item of originalDeck) {
                    if (!item.meaning) continue;
                    const wrong = englishDistractors(item), texts = [item, ...wrong].map(choiceMeaning), mine = new Set(meaningParts(item));
                    if (originalDeck.length > 20 && wrong.length !== 3 || new Set(texts).size !== texts.length || texts.some(x => !x) || wrong.some(w => meaningParts(w).some(m => mine.has(m)))) out.push(item.word);
                }
            }
            proving = false; return out; }""", DECKS)
        check(not bad, f"{lang}: fair choices for every word tried {bad[:5]}")
        check(not errors, f"{lang}: no script errors {errors[:1]}")
        ctx.close()
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
raise SystemExit(1 if fails else 0)
