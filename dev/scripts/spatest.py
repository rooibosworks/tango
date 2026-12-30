"""One-page app test (2026-12-12): Home stays loaded, other pages open in frames on top,
back/edge-swipe/history, pages refresh after changes, haptics, pressed buttons shrink.
Needs `python dev/scripts/serve_acct.py 5071 owner@example.com`.
Usage: python dev/scripts/spatest.py [base] [locale]"""
from playwright.sync_api import sync_playwright
import os, sys, json
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5071"
LOC = sys.argv[2] if len(sys.argv) > 2 else "ja-JP"
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
fails = []
def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond: fails.append(msg)

with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME)
    ctx = br.new_context(locale=LOC, service_workers="block", viewport={"width": 393, "height": 852}, has_touch=True, is_mobile=True)
    ctx.add_init_script("""sessionStorage.setItem('tango-splash-seen','1'); localStorage.setItem('tango-mascot-v1','owl');
        localStorage.setItem('tango-edge-swipe','1');
        window.__buzz = []; navigator.vibrate = p => { (window.top.__buzz || window.__buzz).push(p); return true; };""")
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    cdp = ctx.new_cdp_session(pg)
    def swipe_from_edge(dx=200, y=420):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 4, "y": y}]})
        for i in range(1, 9):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 4 + dx * i / 8, "y": y}]})
            pg.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(600)
    cur = lambda: pg.evaluate("TangoNav.current()")
    shown = lambda: pg.evaluate("[...document.querySelectorAll('#nav-stack iframe.is-shown')].map(f => new URL(f.src).pathname)")
    tab = lambda: pg.evaluate("(document.querySelector('.tg-tabbar [aria-current=page]')||{}).pathname || null")
    def frame(slot):
        h = pg.evaluate_handle(f"TangoNav.frame('{slot}')").as_element()
        return h.content_frame() if h else None

    pg.goto(BASE + "/"); pg.wait_for_timeout(1500)
    check(pg.evaluate("document.documentElement.classList.contains('nav-mode-shell')"), "Home runs as the shell")
    pg.wait_for_timeout(7000)
    pre = pg.evaluate("[...document.querySelectorAll('#nav-stack iframe')].map(f => new URL(f.src).pathname)")
    check(len(pre) == 5, f"main pages preloaded in the background {pre}")
    pg.evaluate("window.__marker = 42")

    for path, slot in [("/stats", "stats"), ("/news", "news"), ("/vocabulary-search", "search"), ("/add-vocabulary", "add")]:
        pg.tap(f".tg-tabbar a[href='{path}']"); pg.wait_for_timeout(500)
        check(cur() == slot and shown() == [path] and tab() == path and pg.url.endswith(path), f"tab {path}: shown in a frame, tab lit, address {pg.url[len(BASE):]}")
        f = frame(slot)
        check(f.evaluate("document.documentElement.classList.contains('nav-mode-frame')") and f.evaluate("getComputedStyle(document.querySelector('.tg-tabbar')).visibility") == "hidden", f"{slot}: page knows it is in a frame, its own tab bar hidden")
    pg.evaluate("""() => { window.__anims = []; const a = Element.prototype.animate;
        Element.prototype.animate = function (k, o) { window.__anims.push((this.tagName || '') + ' ' + JSON.stringify(k)); return a.call(this, k, o); }; }""")
    pg.tap(".tg-tabbar a[href='/']"); pg.wait_for_timeout(40)
    ghost = pg.evaluate("[...document.querySelectorAll('#nav-stack iframe')].filter(f => getComputedStyle(f).visibility === 'visible').length")
    pg.wait_for_timeout(460)
    anims = pg.evaluate("window.__anims")
    check(not any("translateX" in x for x in anims) and any(x.startswith("MAIN") for x in anims), f"ホーム tab fades in like the other tabs (no slide) {anims}")
    check(ghost == 0, f"no ghost of the old page while Home rises ({ghost} frames still showing)")
    check(cur() == "home" and shown() == [] and pg.evaluate("window.__marker") == 42, "back to Home without reloading it")
    check(pg.evaluate("document.querySelector('main.container').hasAttribute('inert')") is False, "Home usable again (not inert)")

    # Settings (push) -> mascot (push) -> back link -> edge swipe -> Home
    pg.locator("a.settings-link").tap(); pg.wait_for_timeout(600)
    check(cur() == "settings" and not pg.locator(".tg-tab[aria-current=page]").is_visible(), "gear opens 設定 (no tab lit on a phone)")
    frame("settings").locator("a[href='/mascot']").first.tap(); pg.wait_for_timeout(1200)
    check(cur() == "mascot" and pg.url.endswith("/mascot"), "設定 → マスコット")
    frame("mascot").locator(".back-link").first.tap(); pg.wait_for_timeout(700)
    check(cur() == "settings", "マスコット ‹ goes back to 設定")
    swipe_from_edge()
    check(cur() == "home" and pg.evaluate("window.__marker") == 42, "edge swipe on 設定 goes back to Home")

    # Browser history back/forward
    pg.tap(".tg-tabbar a[href='/stats']"); pg.wait_for_timeout(500)
    pg.go_back(); pg.wait_for_timeout(700)
    check(cur() == "home", "history back returns to Home")
    pg.go_forward(); pg.wait_for_timeout(700)
    check(cur() == "stats", "history forward goes to 記録 again")
    pg.tap(".tg-tabbar a[href='/']"); pg.wait_for_timeout(500)

    # Home's own screens: edge swipe from setup goes back to the deck list
    first_deck = pg.locator(".tg-deck[data-deck]").first
    first_deck.click(position={"x": 60, "y": 30}); pg.wait_for_timeout(900)
    check(pg.evaluate("document.body.dataset.screen") == "levels", "deck opens どう練習する？")
    swipe_from_edge()
    check(pg.evaluate("document.body.dataset.screen") == "home", "edge swipe on どう練習する？ goes back Home")

    # A lesson, then 記録 shows it (the stats frame refreshes)
    before = frame("stats").evaluate("document.body.innerText")
    first_deck.click(position={"x": 60, "y": 30}); pg.wait_for_timeout(900)
    pg.tap("#setup-tabs [data-tab='free']"); pg.tap(".mode-option[data-mode=flip]"); pg.tap(".level-button[data-size='10']"); pg.tap("#start-session"); pg.wait_for_timeout(700)
    check(pg.evaluate("getComputedStyle(document.querySelector('.tg-tabbar')).display") == "none", "tab bar hidden during a lesson")
    for i in range(120):
        if pg.is_visible("#summary-section"): break
        pg.evaluate("if (cardMode === 'flip' && !answerRevealed) revealCurrentAnswer(); markRemembered()"); pg.wait_for_timeout(50)
        if pg.evaluate("document.getElementById('missed-dialog').open"): pg.evaluate("document.getElementById('missed-dialog').close()")
    pg.wait_for_timeout(800)
    check(pg.is_visible("#summary-section"), "lesson finished")
    pg.tap(".tg-tabbar a[href='/stats']"); pg.wait_for_timeout(1200)
    after = frame("stats").evaluate("document.body.innerText")
    check(after != before, "記録 shows the new lesson (page refreshed after the change)")
    pg.tap(".tg-tabbar a[href='/']"); pg.wait_for_timeout(500)
    check(pg.evaluate("document.body.dataset.screen") == "summary", "Home kept the results screen while away")

    # Haptics on answers (quiz bubble on Home is simplest: study again with typing off → use the bubble)
    pg.evaluate("window.__buzz = []")
    pg.evaluate("TangoHaptics.answer(true); TangoHaptics.answer(false)")
    check(pg.evaluate("window.__buzz") == [14, [26, 90, 26]], f"haptics: short buzz right, double buzz wrong {pg.evaluate('window.__buzz')}")
    pg.click("#summary-home-button"); pg.wait_for_timeout(500)

    # Deck page from the ⋯ menu; adding a word there updates Home
    more = pg.locator("[data-deck-more]").first
    deck_id = more.get_attribute("data-deck-more")
    count_before = pg.evaluate(f"TangoDecksUI.deckCount('{deck_id}')")
    more.tap(); pg.wait_for_timeout(500)
    pg.locator("[data-act=words]").tap(); pg.wait_for_timeout(1200)
    check(cur() == "deck" and "/deck/" in pg.url and tab() == "/", f"⋯ → 単語を見る opens the deck page in a frame ({pg.url[len(BASE):]})")
    res = frame("deck").evaluate(f"""fetch('/api/decks/{deck_id}/words', {{method:'POST', headers:{{'Content-Type':'application/json'}}, body: JSON.stringify({{entry: {{word:'試験語', reading:'しけんご', meaning:'test word'}}}})}}).then(r => r.status)""")
    check(res in (200, 201), f"word saved from the deck page ({res})")
    frame("deck").locator(".deck-back").tap(); pg.wait_for_timeout(1500)
    check(cur() == "home", "deck page ← ホーム goes Home")
    count_after = pg.evaluate(f"TangoDecksUI.deckCount('{deck_id}')")
    check(count_after == (count_before or 0) + 1, f"Home's deck count updated ({count_before} → {count_after})")

    # Stats "practice 苦手" style link with a deck: /?deck=<id> opens that deck on Home
    pg.tap(".tg-tabbar a[href='/stats']"); pg.wait_for_timeout(500)
    frame("stats").evaluate(f"TangoNav.go('/?deck={deck_id}')"); pg.wait_for_timeout(1500)
    check(cur() == "home" and pg.evaluate("document.body.dataset.screen") == "levels", "a link to /?deck=… opens that deck's どう練習する？")
    pg.tap(".tg-tabbar a[href='/']"); pg.wait_for_timeout(500)
    check(pg.evaluate("document.body.dataset.screen") == "home", "ホーム tab while on どう練習する？ goes to the deck list")

    # Pressed buttons shrink
    box = pg.locator(".tg-tabbar a[href='/stats']").bounding_box()
    pg.mouse.move(box["x"] + 20, box["y"] + 20); pg.mouse.down(); pg.wait_for_timeout(250)
    sc = pg.evaluate("getComputedStyle(document.querySelector(\".tg-tabbar a[href='/stats']\")).scale")
    pg.mouse.up(); pg.wait_for_timeout(600)
    check(sc == "0.96", f"pressed tab shrinks (scale {sc})")
    pg.tap(".tg-tabbar a[href='/']"); pg.wait_for_timeout(400)

    # Opening a page directly still works as a normal page
    pg2 = ctx.new_page(); pg2.goto(BASE + "/stats"); pg2.wait_for_timeout(1500)
    check(pg2.evaluate("document.documentElement.classList.contains('nav-mode-page')") and pg2.is_visible(".tg-tabbar"), "/stats opened directly works as a normal page")
    pg2.close()

    check(pg.evaluate("document.documentElement.scrollHeight - innerHeight") <= 0, "Home still fits without scrolling")
    check(not errors, f"no script errors {errors[:3]}")
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
