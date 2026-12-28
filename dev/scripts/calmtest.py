"""Animations (2026-12-28): with "Reduce Motion" everything still fades but nothing slides or spins, the
splash always takes the same time, and the AI's mascot finishes its cheer before the answer shows.
Needs `serve_acct.py 5071 owner@example.com`. Part of it: `calmtest.py splash|app|ai`."""
from playwright.sync_api import sync_playwright
import os, sys, time
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
PARTS = sys.argv[1:] or ["splash", "app", "ai"]
URL = "http://127.0.0.1:5071"
fails = []
# Print PASS or FAIL for one check.
def check(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok: fails.append(text)
# The names of what is moving now, and those that slide or turn (never allowed when calm).
MOVING = """() => document.getAnimations().filter(a => a.playState === 'running').map(a => ({name: a.animationName || a.transitionProperty || 'page',
    far: a.effect.getKeyframes().some(k => /translate|rotate/.test(k.transform || '') && !/none/.test(k.transform)) }))"""
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME)
    # A phone; calm: with "Reduce Motion" on.
    def phone(calm, splash=False, slow=1):
        ctx = br.new_context(locale="ja-JP", service_workers="block", reduced_motion="reduce" if calm else "no-preference", viewport={"width": 393, "height": 793}, has_touch=True, is_mobile=True)
        ctx.set_default_timeout(6000)
        if not splash: ctx.add_init_script("if (window.top === window) sessionStorage.setItem('tango-splash-seen','1')")
        pg = ctx.new_page(); pg.errors = []; pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        if slow > 1: ctx.new_cdp_session(pg).send("Emulation.setCPUThrottlingRate", {"rate": slow})
        return pg
    if "splash" in PARTS:
        times = {}
        for calm in (False, True):
            for slow in (1, 4):
                pg = phone(calm, True, slow)
                # From the first picture with the splash on it until it is gone.
                pg.add_init_script("""const see = () => { const s = document.getElementById('splash'); if (!s) return requestAnimationFrame(see);
                    const from = performance.now(); new MutationObserver((_, o) => { if (!s.isConnected) { window.splashTook = performance.now() - from; o.disconnect(); } }).observe(document.body, {childList: true}); }; requestAnimationFrame(see);""")
                pg.goto(URL); pg.wait_for_timeout(300); pg.mouse.click(200, 400)
                pg.wait_for_function("window.splashTook", timeout=9000); times[(calm, slow)] = round(pg.evaluate("splashTook")); pg.context.close()
        print("     splash, ms:", {("calm" if c else "lively") + (" slow phone" if s > 1 else ""): t for (c, s), t in times.items()})
        check(min(times.values()) > 2300, "the splash is never cut short, not by a tap either"); check(max(times.values()) - min(times.values()) < 700, "and takes about the same time everywhere")
    if "app" in PARTS:
        pg = phone(True); pg.goto(URL); pg.wait_for_timeout(1600)
        now = lambda: pg.evaluate(MOVING)
        seen = {}
        def look(label, act, wait=70):
            act(); pg.wait_for_timeout(wait); found = now(); seen[label] = found
            check(found and not any(m["far"] for m in found), f"calm: {label} fades, nothing slides {sorted({m['name'] for m in found})[:4]}")
        pg.evaluate("TangoMascot.setSeasonal && TangoMascot.setSeasonal(true); renderSeasonDecor()"); look("the season on Home", lambda: None)
        look("tapping the mascot", lambda: pg.tap("#home-mascot"))
        look("opening a page", lambda: pg.evaluate("void TangoNav.go('/settings')"), 60); pg.wait_for_timeout(900)
        look("another tab", lambda: pg.evaluate("void TangoNav.go('/news')"), 60); pg.wait_for_timeout(900); pg.evaluate("TangoNav.go('/')"); pg.wait_for_timeout(700)
        look("choosing a deck", lambda: pg.tap(".tg-deck[data-deck='main']")); pg.wait_for_timeout(400)
        pg.tap("#setup-tabs [data-tab='free']"); pg.tap(".mode-option[data-mode=flip]"); pg.tap(".level-button[data-size='10']"); pg.tap("#start-session"); pg.wait_for_timeout(700)
        look("turning a card", lambda: pg.tap("#word")); pg.wait_for_timeout(500)
        look("the next card", lambda: pg.tap("#remembered-button")); pg.wait_for_timeout(500)
        look("the mistake card", lambda: pg.tap("#missed-button"), 120); pg.evaluate("missedDialog.close()"); pg.wait_for_timeout(300)
        look("back to the last card", lambda: pg.tap("#undo-button")); pg.wait_for_timeout(400)
        look("ランダム", lambda: pg.evaluate("revealMode('kanji', () => {}, 5)"), 300)
        check(not pg.errors, f"calm: no script errors {pg.errors[:1]}"); pg.context.close()
    if "ai" in PARTS:
        CARD = {"matched": True, "entry": {"word": "支度", "reading": "したく", "meaning": "preparation", "example": "支度をする。", "translation": "I get ready."}, "raw_output": "{}"}
        for calm in (True, False):
            pg = phone(calm); how = "calm" if calm else "lively"; job = {"status": "running", "stage": "inference", "thinking_limit": 30}
            pg.route("**/api/vocabulary/*/start", lambda r: r.fulfill(json={"job_id": "j", "status_url": "/pretend"})); pg.route("**/pretend", lambda r: r.fulfill(json=job)); pg.route("**/api/vocabulary/exists*", lambda r: r.fulfill(json={"exists": False})); pg.route("**/api/vocabulary/jisho", lambda r: r.fulfill(json={"results": []}))
            pg.goto(URL + "/add-vocabulary"); pg.wait_for_timeout(700); pg.fill("#word-input", "支度"); pg.tap("#generate-button"); pg.wait_for_timeout(900)
            check(pg.is_visible(".ai-wait-mascot svg") and "考えています" in pg.inner_text(".ai-wait") and "ai-wait-tilt" in str(pg.evaluate(MOVING)), f"{how}: the mascot thinks and moves")
            check(not calm or not any(m["far"] for m in pg.evaluate(MOVING)), f"{how}: without swaying" if calm else f"{how}: swaying")
            job.update(thinking="The word is 支度, a common noun."); pg.wait_for_timeout(700); check("common noun" in pg.inner_text(".ai-wait-thought"), f"{how}: you see what the AI thinks")
            box = pg.evaluate("[document.querySelector('.ai-wait').getBoundingClientRect().bottom, document.querySelector('.tg-tabbar').getBoundingClientRect().top]"); check(box[0] < box[1] and not pg.is_visible("#generate-actions"), f"{how}: the whole mascot is on screen, in the place of the buttons {[round(b) for b in box]}")
            pg.screenshot(path=f"/tmp/wait-{how}.png"); job.update(writing=True); pg.wait_for_timeout(700); check("答えを書いています" in pg.inner_text(".ai-wait"), f"{how}: and when it starts writing")
            job.update(status="completed", stage="completed", result=CARD); pg.wait_for_function("document.querySelector('.ai-wait').dataset.state === 'done'"); started = time.time()
            check(not pg.is_visible("#preview-section") and "できました" in pg.inner_text(".ai-wait"), f"{how}: ready: first the cheer"); pg.screenshot(path=f"/tmp/cheer-{how}.png")
            pg.wait_for_selector("#preview-section:not(.hidden)"); check(time.time() - started > 1.1, f"{how}: and only then the card ({time.time() - started:.1f} s)"); check(not pg.is_visible(".ai-wait"), f"{how}: the mascot leaves")
            job.clear(); job.update(status="failed", stage="failed", error="AIが30秒以上考え続けたので、止めました。漢字で入力してみてください。"); pg.fill("#word-input", "したく"); pg.tap("#generate-button"); pg.wait_for_timeout(1000)
            check("30秒以上" in pg.inner_text(".ai-wait") and pg.inner_text("#generate-status") == "" and pg.is_enabled("#generate-button") and pg.is_visible("#generate-actions"), f"{how}: when it's stopped, the mascot says why, once"); over = pg.evaluate("document.scrollingElement.scrollHeight - innerHeight"); check(over <= 0, f"{how}: and the page still fits ({over})"); pg.screenshot(path=f"/tmp/stop-{how}.png")
            # An answer in no time at all still gets its moment.
            job.clear(); job.update(status="completed", stage="completed", result=CARD); pg.fill("#word-input", "支度"); started = time.time(); pg.tap("#generate-button"); pg.wait_for_selector("#preview-section:not(.hidden)"); check(time.time() - started > 2.4, f"{how}: an instant answer isn't rushed ({time.time() - started:.1f} s)")
            check(not pg.errors, f"{how}: no script errors {pg.errors[:1]}")
            # 検索: the mascot waits next to the button
            pg.route("**/api/vocabulary/search", lambda r: r.fulfill(json={"source": "none", "results": []})); job.clear(); job.update(status="running", stage="inference")
            pg.goto(URL + "/vocabulary-search"); pg.wait_for_timeout(500); pg.evaluate("aiFallbackSection.classList.remove('hidden')"); pg.fill("#search-word", "支度"); pg.tap("#ai-lookup-button"); pg.wait_for_timeout(700)
            check(pg.is_visible(".ai-wait-mascot svg") and not pg.errors, f"{how}: 検索 shows it too {pg.errors[:1]}"); pg.context.close()
        # The hint and the explanation in a lesson, and the mascot turned off
        pg = phone(True); job = {"status": "running", "stage": "inference", "thinking": "SECRET"}; pg.route("**/hint/start", lambda r: r.fulfill(json={"job_id": "j", "status_url": "/pretend"})); pg.route("**/vocabulary/explain", lambda r: r.fulfill(json={"job_id": "j", "status_url": "/pretend"})); pg.route("**/pretend", lambda r: r.fulfill(json=job))
        pg.goto(URL); pg.wait_for_timeout(1600); pg.tap(".tg-deck[data-deck='main']"); pg.wait_for_timeout(300); pg.tap("#setup-tabs [data-tab='free']"); pg.tap(".mode-option[data-mode=flip]"); pg.tap(".level-button[data-size='10']"); pg.tap("#start-session"); pg.wait_for_timeout(600)
        pg.tap("#example-hint-button"); pg.wait_for_timeout(800); check(pg.is_visible("#example-hint-wait .ai-wait-mascot svg") and "SECRET" not in pg.inner_text("#example-hint-panel"), "a quiz hint: the mascot, without the AI's thoughts"); pg.screenshot(path="/tmp/wait-hint.png")
        check(pg.evaluate("document.scrollingElement.scrollHeight - innerHeight") <= 0, "and the lesson still doesn't scroll")
        job.update(status="completed", result={"example": "支度をする。", "translation": "I get ready."}); pg.wait_for_function("document.getElementById('example-hint-sentence').textContent"); check(not pg.is_visible("#example-hint-wait .ai-wait"), "then the sentence takes its place")
        job.clear(); job.update(status="running", thinking="open thoughts"); pg.evaluate("loadTutorExplanation(currentDeck[0]); TangoMascot.current = () => null"); pg.wait_for_timeout(900); check("open thoughts" in pg.evaluate("document.getElementById('tutor-wait').textContent"), "解説 shows the AI's thoughts")
        pg.evaluate("window.probe = document.body.appendChild(document.createElement('div')); TangoWait.start(probe)"); check(pg.evaluate("probe.querySelectorAll('.tg-dots span').length") == 4, "with the mascot turned off, the coloured dots wait"); check(not pg.errors, f"no script errors in the lesson {pg.errors[:1]}")
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
raise SystemExit(1 if fails else 0)
