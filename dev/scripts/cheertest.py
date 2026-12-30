"""The mascot confirms (2026-12-30): saving, editing, moving, deleting, importing, exporting and failing each
play their animation first and show the words after it, and 追加 has one big button.
Needs `serve_acct.py 5071 owner@example.com`. Screenshots go to the folder given as the first argument.
Parts, to run side by side: `cheertest.py <folder> add|deck|home|guide`."""
from playwright.sync_api import sync_playwright
import json, os, sys, tempfile
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
PARTS = sys.argv[2:] or ["add", "deck", "home", "guide"]
URL = os.environ.get("TANGO_URL", "http://127.0.0.1:5071")
fails = []
# Print PASS or FAIL for one check.
def check(ok, text, extra=""):
    print(("PASS " if ok else "FAIL ") + text, "" if ok else extra)
    if not ok: fails.append(text)
# The bubble's words stay hidden until the card has landed; then they are readable and inside the screen.
def cheer(pg, label, kind, words="", shot=None, keep=False):
    pg.wait_for_selector(".cheer", timeout=5000)
    early = float(pg.evaluate("getComputedStyle(document.querySelector('.cheer-bubble')).opacity"))
    if shot: pg.wait_for_timeout(650); pg.screenshot(path=f"{OUT}/{shot}-1.png")
    pg.wait_for_timeout(1900)
    got = pg.evaluate("""() => { const c = document.querySelector('.cheer'); if (!c) return null; const b = c.querySelector('.cheer-bubble').getBoundingClientRect();
        const bar = document.querySelector('.tg-tabbar').getBoundingClientRect();
        return { cls: c.className, text: c.querySelector('.cheer-bubble').innerText, opacity: getComputedStyle(c.querySelector('.cheer-bubble')).opacity,
          inside: b.left >= 0 && b.right <= innerWidth && b.top >= 0 && b.bottom <= (bar.height && innerWidth <= 720 ? bar.top : innerHeight), mascot: !!c.querySelector('.cheer-mascot svg') }; }""")
    if shot: pg.screenshot(path=f"{OUT}/{shot}-2.png")
    check(got and early < .2 and got["opacity"] == "1" and kind in got["cls"] and words in got["text"] and got["inside"] and got["mascot"], f"{label}: animation first, then the words", (early, got))
    if not keep: pg.evaluate("TangoCheer.clear()")   # so the next check never looks at this one
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME)
    # One browser: phone or computer, language, and "Reduce Motion" on or off.
    def page(width=393, height=793, lang="ja-JP", calm=False):
        ctx = br.new_context(locale=lang, viewport={"width": width, "height": height}, has_touch=width < 700, is_mobile=width < 700, service_workers="block", accept_downloads=True, reduced_motion="reduce" if calm else "no-preference")
        ctx.set_default_timeout(6000); ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
        pg = ctx.new_page(); pg.errors = []; pg.on("pageerror", lambda e: pg.errors.append(str(e))); pg.on("dialog", lambda d: d.accept())
        return pg
    # Fill in 追加 by hand, as far as the save button.
    def draft(pg, word):
        pg.goto(URL + "/add-vocabulary"); pg.wait_for_timeout(900)
        pg.fill("#word-input", word); pg.click("#manual-button"); pg.wait_for_selector("#preview-section:not(.hidden)")
        for name, text in {"reading": "ぼきん", "meaning": "donation", "example": "募金をする。", "translation": "I donate."}.items(): pg.fill(f"#entry-{name}", text)
    SAVED = {"destination": "account", "deck": "main"}

    # ----- 追加: save, fail, and the buttons (the server's answer is made up, nothing is stored) -----
    if "add" in PARTS:
        for name, width, height, lang, calm in (("phone-ja", 393, 793, "ja-JP", False), ("phone-en", 393, 793, "en-US", False), ("small", 375, 667, "en-US", False), ("computer", 1280, 800, "ja-JP", False), ("calm", 393, 793, "ja-JP", True)):
            pg = page(width, height, lang, calm); pg.route("**/api/vocabulary/save", lambda r: r.fulfill(json=SAVED)); draft(pg, "募金テスト")
            pg.locator("#save-button").scroll_into_view_if_needed(); pg.wait_for_timeout(500); pg.screenshot(path=f"{OUT}/buttons-{name}.png")
            big = pg.evaluate("[...document.querySelectorAll('.save-actions button')].filter(b => getComputedStyle(b).backgroundColor !== 'rgba(0, 0, 0, 0)' || getComputedStyle(b).boxShadow !== 'none').map(b => b.id)")
            check(big == ["save-button"], f"{name}: only 保存 is a big button", big)
            check(pg.evaluate("document.querySelector('#example-field').contains(document.querySelector('#generate-jisho-example-button'))"), f"{name}: the AI button is with the example")
            check(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{name}: nothing sticks out sideways")
            pg.click("#save-button"); cheer(pg, f"{name}: save", "move-in", "My vocabulary", f"save-{name}", keep=True)
            if calm:
                pg.click("#save-button"); pg.wait_for_timeout(700)
                far = pg.evaluate("document.getAnimations().filter(a => a.effect.getKeyframes().some(k => /translate|rotate/.test(k.transform || ''))).map(a => a.animationName)")
                check(not far, "calm: nothing slides or turns", far)
            pg.wait_for_timeout(3200 if not calm else 4600); check(pg.locator(".cheer").count() == 0, f"{name}: it goes away by itself")
            pg.unroute("**/api/vocabulary/save"); pg.route("**/api/vocabulary/save", lambda r: r.fulfill(status=500, json={"error": "データベースに接続できません。"}))
            pg.click("#save-button"); cheer(pg, f"{name}: failed", "is-sorry", "データベース", f"failed-{name}")
            check(not pg.errors, f"{name}: no script errors", pg.errors); pg.context.close()

    # ----- The AI example waits beside its fields -----
    if "add" in PARTS:
        pg = page(); draft(pg, "募金テスト")
        pg.route("**/enrich-example/start", lambda r: r.fulfill(json={"job_id": "j", "status_url": "/pretend"})); pg.route("**/pretend", lambda r: r.fulfill(json={"status": "completed", "result": {"example": "新しい例文。", "translation": "A new example."}}))
        pg.click("#generate-jisho-example-button"); pg.wait_for_timeout(500)
        check(pg.evaluate("document.querySelector('#ai-progress').nextElementSibling.id") == "example-field", "the AI's mascot waits beside the example")
        pg.wait_for_timeout(3500); check(pg.input_value("#entry-example") == "新しい例文。" and pg.inner_text("#example-status") != "", "the example is filled in, with the note there"); pg.context.close()

    # ----- A deck's page: edit, delete, undo, move (on the test copy of the data) -----
    if "deck" in PARTS:
        pg = page(); pg.goto(URL + "/deck/main"); pg.wait_for_selector(".word-row")
        pg.click(".word-row >> nth=1"); pg.wait_for_timeout(400); pg.click("[data-save]"); cheer(pg, "edit", "move-in", "", "edit")
        pg.click(".word-row >> nth=1"); pg.wait_for_timeout(400); word = pg.input_value('[name="word"]'); pg.click("[data-delete]"); cheer(pg, "delete", "move-out", word, "delete", keep=True)
        before = pg.evaluate("document.querySelectorAll('.word-row').length"); pg.click(".cheer-action"); cheer(pg, "undo", "move-in")
        check(pg.evaluate("document.querySelectorAll('.word-row').length") == before + 1, "undo puts the card back")
        pg.click(".word-row >> nth=1"); pg.wait_for_timeout(400); pg.click("[data-move]"); pg.wait_for_timeout(400); pg.click("[data-to] >> nth=0"); cheer(pg, "move", "move-over", "", "move")
        check(not pg.errors, "deck page: no script errors", pg.errors); pg.context.close()

    # ----- Home: new deck, colour, export, import, delete -----
    if "home" in PARTS:
        pg = page(); pg.goto(URL); pg.wait_for_selector("[data-deck-more]"); pg.wait_for_timeout(1500)
        menu = lambda deck, act: (pg.evaluate("d => document.querySelector(`[data-deck-more='${d}'], .deck-item:has([data-deck='${d}']) [data-deck-more]`).click()", deck), pg.wait_for_timeout(400), pg.click(f"[data-act='{act}']"), pg.wait_for_timeout(300))
        menu("main", "export"); cheer(pg, "export", "is-cheer", ".json", "export")
        menu("main", "rename"); pg.click(".tg-sheet [data-save]"); cheer(pg, "name and colour", "is-cheer", "", "rename")
        words = [{"word": w, "reading": "よみ", "meaning": "meaning", "example": "", "translation": ""} for w in ("旅行", "空港", "切符", "地下鉄駅前")]
        pg.evaluate("TangoDecksUI.openNewDeck ? TangoDecksUI.openNewDeck() : document.querySelector('.deck-new').click()"); pg.wait_for_timeout(400)
        pg.fill("#new-deck-name", "旅行"); pg.click("[data-create]"); cheer(pg, "new deck", "is-cheer", "旅行", "newdeck")
        deck = pg.evaluate("TangoAccount.decks().find(d => d.name === '旅行').id")
        path = os.path.join(tempfile.mkdtemp(), "旅行.json"); open(path, "w").write(json.dumps(words, ensure_ascii=False))
        with pg.expect_file_chooser() as chooser: menu(deck, "import")
        chooser.value.set_files(path); pg.wait_for_selector("[data-apply]"); pg.click("[data-apply]"); cheer(pg, "import", "move-in", "4", "import", keep=True)
        pg.click(".cheer-action"); cheer(pg, "import undone", "is-cheer")
        menu(deck, "delete"); pg.click(".tg-dialog [data-delete]"); cheer(pg, "deck deleted", "is-calm", "旅行", "deckdeleted")
        check(not pg.errors, "Home: no script errors", pg.errors)
        # With the mascot turned off the deck and the card still play.
        pg.evaluate("TangoMascot.setChoice('none'); TangoCheer.show({ title: 'A', deck: { name: 'B', color: 'cocoa' }, cards: ['漢字'], move: 'in' })")
        check(pg.locator(".cheer-mascot").count() == 0 and pg.locator(".cheer-card").count() == 1, "mascot off: only the card and the deck"); pg.context.close()

    # ----- 設定 and 記録 -----
    if "home" in PARTS:
        pg = page(); pg.goto(URL + "/settings"); pg.wait_for_timeout(1500); pg.click("#account-name"); pg.wait_for_timeout(400); pg.fill("#name-input", "さくら"); pg.click("#name-save"); cheer(pg, "name", "no-deck", "さくら", "name")
        pg.goto(URL + "/stats"); pg.wait_for_timeout(1200); pg.evaluate("document.getElementById('export-button').click()"); cheer(pg, "記録 saved", "no-deck", ".json", "stats")
        check(not pg.errors, "設定 and 記録: no script errors", pg.errors); pg.context.close()
    # ----- The mascot explains, and one main button at a time (Jisho and the AI are made up) -----
    if "guide" in PARTS:
        WORD = {"word": "募金", "exact_word": "募金", "reading": "ぼきん", "meaning": "fund-raising", "url": "https://jisho.org"}
        for width, height, lang in ((393, 793, "ja-JP"), (375, 667, "en-US"), (1280, 800, "ja-JP")):
            pg = page(width, height, lang); name = f"{width} {lang[:2]}"
            pg.route("**/api/vocabulary/search", lambda r: r.fulfill(json={"source": "jisho", "results": [WORD, WORD]})); pg.route("**/api/vocabulary/jisho", lambda r: r.fulfill(json={"results": [WORD, WORD]}))
            pg.route("**/hint/start", lambda r: r.fulfill(json={"job_id": "j", "status_url": "/pretend"})); pg.route("**/pretend", lambda r: r.fulfill(json={"status": "completed", "result": {"example": "募金をする。", "translation": "I donate."}}))
            main_buttons = lambda box: pg.evaluate("b => [...document.querySelectorAll(b + ' button.primary')].filter(e => e.offsetParent).map(e => e.id)", box)
            pg.goto(URL + "/vocabulary-search"); pg.wait_for_timeout(900)
            told = pg.evaluate("[...document.querySelectorAll('[data-guide]')].filter(e => e.offsetParent).map(e => { const m = e.parentElement.querySelector('.guide-mascot svg'), p = m && m.parentElement.getBoundingClientRect(); return !!m && p.height > p.width && e.innerText.length > 5; })")
            check(told == [True], f"{name}: the whole mascot tells the explanation", told)
            pg.fill("#search-word", "募金"); pg.click("#search-button"); pg.wait_for_selector(".result-card"); check(main_buttons("#results") == [], f"{name}: results have no big buttons")
            pg.click(".result-card button >> nth=0"); check(main_buttons("#selected-section") == ["generate-example-button"], f"{name}: first the example is the main button")
            pg.click("#generate-example-button"); pg.wait_for_selector("#send-to-add-button:not(.hidden)"); check(main_buttons("#selected-section") == ["send-to-add-button"], f"{name}: then sending it to 追加 is"); pg.wait_for_timeout(300)
            pg.locator("#send-to-add-button").scroll_into_view_if_needed(); pg.screenshot(path=f"{OUT}/example-{width}.png")
            pg.goto(URL + "/add-vocabulary"); pg.wait_for_timeout(600); check(main_buttons("main") == ["generate-button"], f"{name}: 追加 starts with one main button")
            pg.fill("#word-input", "募金x"); pg.click("#jisho-button"); pg.wait_for_selector(".jisho-result"); pg.click(".jisho-result button >> nth=1"); cheer(pg, f"{name}: used from Jisho", "no-deck")
            check(pg.evaluate("document.documentElement.scrollWidth <= innerWidth") and not pg.errors, f"{name}: nothing sticks out, no script errors", pg.errors); pg.context.close()
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(bool(fails))
