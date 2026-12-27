"""英語 mode: see the kanji, pick the English meaning from 4 (2026-12-27).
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
        pg.tap(".mode-option[data-mode=english]"); pg.tap(".level-button[data-size='10']"); pg.tap("#start-session"); pg.wait_for_timeout(600)
        texts = pg.eval_on_selector_all(".choice-button", "bs => bs.map(b => b.textContent)")
        check(len(texts) == 4 and len(set(texts)) == 4, f"{lang}: 4 different meanings {texts}")
        check(pg.evaluate("choiceMeaning(currentDeck[0])") in texts, f"{lang}: the right meaning is one of them")
        check(pg.inner_text("#word") == pg.evaluate("currentDeck[0].word") and not pg.is_visible("#meaning") and not pg.is_visible("#reading"), f"{lang}: the card shows only the kanji")
        check(pg.evaluate("document.scrollingElement.scrollHeight - innerHeight") <= 0, f"{lang}: no scrolling")
        pg.tap("#flashcard"); pg.wait_for_timeout(200)
        check(not pg.evaluate("answerRevealed"), f"{lang}: tapping the card doesn't give the answer away")
        word = pg.evaluate("currentDeck[0].word")
        pg.tap(f'.choice-button[data-word="{word}"]'); pg.wait_for_timeout(800)
        check(pg.evaluate("currentIndex") == 1, f"{lang}: the right one goes to the next card")
        check(pg.evaluate("TangoLog.read().answers.at(-1).slice(2)") == [word, 1, "english"], f"{lang}: saved as right")
        word = pg.evaluate("currentDeck[1].word")
        wrong = pg.query_selector(f'.choice-button:not([data-word="{word}"])'); said = wrong.inner_text(); wrong.tap(); pg.wait_for_timeout(900)
        check(pg.evaluate("missedDialog.open"), f"{lang}: a wrong one shows the meaning card")
        check(said in pg.inner_text("#missed-dialog-yours"), f"{lang}: it says what you picked, in English")
        # Every word in the bigger decks gets fair choices: 4 different, none sharing a meaning.
        bad = pg.evaluate("""decks => {
            const out = []; cardMode = "english";
            for (const deck of decks) {
                originalDeck = deck;
                for (const item of originalDeck) {
                    if (!item.meaning) continue;
                    const wrong = englishDistractors(item), texts = [item, ...wrong].map(choiceMeaning), mine = new Set(meaningParts(item));
                    if (originalDeck.length > 20 && wrong.length !== 3 || new Set(texts).size !== texts.length || texts.some(x => !x) || wrong.some(w => meaningParts(w).some(m => mine.has(m)))) out.push(item.word);
                }
            }
            return out; }""", DECKS)
        check(not bad, f"{lang}: fair choices for every word tried {bad[:5]}")
        check(not errors, f"{lang}: no script errors {errors[:1]}")
        ctx.close()
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
raise SystemExit(1 if fails else 0)
