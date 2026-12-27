from playwright.sync_api import sync_playwright
import json
R=[]
def ok(name,c): R.append(c); print(("PASS " if c else "FAIL ")+name)
state={}
with sync_playwright() as p:
    br=p.chromium.launch(executable_path="/usr/bin/google-chrome")
    ctx=br.new_context(locale="ja-JP", service_workers="block", viewport={"width":393,"height":852}, has_touch=True, is_mobile=True, device_scale_factor=2)
    ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
    pg=ctx.new_page()
    def start(route):
        state['word']=json.loads(route.request.post_data)['word']; state['mask']=json.loads(route.request.post_data).get('mask')
        route.fulfill(json={"job_id":"j","status_url":"/hintstatus"})
    def status(route):
        w=state['word']
        route.fulfill(json={"status":"completed","stage":"completed","elapsed_seconds":1,"result":{"example":f"昨日、{w}について話した。","masked":"","translation":"We talked about it."}})
    pg.route("**/api/vocabulary/hint/start", start); pg.route("**/hintstatus", status)
    pg.goto("http://127.0.0.1:5055/"); pg.wait_for_timeout(800)
    pg.evaluate("localStorage.setItem('tango-study-mode-v1','random')"); pg.reload(); pg.wait_for_timeout(2000)
    pg.tap(".tg-deck[data-deck='main']"); pg.wait_for_timeout(600)
    modes=pg.eval_on_selector_all(".mode-option","e=>e.map(x=>x.dataset.mode)")
    ok("modes are reading/meaning/kanji/flip", modes==["reading","meaning","kanji","flip"])
    ok("old random setting falls back to 読み", pg.get_attribute(".mode-option[data-mode=reading]","aria-checked")=="true")
    ok("おまかせ button visible", pg.is_visible("#random-start"))
    ok("level picker still fits", pg.evaluate("document.documentElement.scrollHeight<=innerHeight+1"))
    pg.screenshot(path="/tmp/preview/flip-levels.png")
    # flip mode
    pg.tap(".mode-option[data-mode=flip]"); pg.tap(".level-button[data-size='10']"); pg.tap("#start-session"); pg.wait_for_timeout(700)
    ok("flip: no kana input", not pg.is_visible("#kana-answer"))
    ok("flip: hint タップでめくる", pg.inner_text("#flip-hint")=="タップでめくる")
    ok("flip: reading hidden before tap", not pg.is_visible("#reading"))
    pg.screenshot(path="/tmp/preview/flip-front.png")
    pg.tap("#word"); pg.wait_for_timeout(500)
    ok("flip: reading shown after tap", pg.is_visible("#reading") or pg.is_visible("#meaning"))
    ok("flip: hint is only on the front", not pg.is_visible("#flip-hint"))
    pg.screenshot(path="/tmp/preview/flip-back.png")
    before=pg.inner_text("#progress-label") if pg.query_selector("#progress-label") else ""
    pg.tap("#remembered-button"); pg.wait_for_timeout(500)
    ok("flip: 覚えた goes to next card", pg.inner_text("#flip-hint")=="タップでめくる" and not pg.is_visible("#reading"))
    # AI hint not masked in flip (word visible) — fine; meaning mode mask
    pg.goto("http://127.0.0.1:5055/"); pg.wait_for_timeout(1800)
    pg.tap(".tg-deck[data-deck='main']"); pg.wait_for_timeout(500)
    pg.tap(".mode-option[data-mode=meaning]"); pg.tap(".level-button[data-size='10']"); pg.tap("#start-session"); pg.wait_for_timeout(700)
    pg.tap("#example-hint-button"); pg.wait_for_timeout(1500)
    sent=pg.inner_text("#example-hint-sentence"); w=state['word']
    ok("meaning: mask requested", state['mask'] is True)
    ok("meaning: hint hides the word", "＿＿" in sent and w not in sent)
    pg.screenshot(path="/tmp/preview/hint-masked.png")
    pg.tap("#word"); pg.wait_for_timeout(500)
    ok("meaning: tapping the card doesn't reveal (no peeking)", "＿＿" in pg.inner_text("#example-hint-sentence") and not pg.evaluate("answerRevealed"))
    # reading mode: no mask
    pg.goto("http://127.0.0.1:5055/"); pg.wait_for_timeout(1800)
    pg.tap(".tg-deck[data-deck='main']"); pg.wait_for_timeout(500)
    pg.tap(".mode-option[data-mode=reading]"); pg.tap(".level-button[data-size='10']"); pg.tap("#start-session"); pg.wait_for_timeout(700)
    pg.tap("#example-hint-button"); pg.wait_for_timeout(1500)
    ok("reading: no mask", state['mask'] is False)
    # random
    pg.goto("http://127.0.0.1:5055/"); pg.wait_for_timeout(1800)
    pg.tap(".tg-deck[data-deck='main']"); pg.wait_for_timeout(500)
    pg.tap("#random-start"); pg.wait_for_timeout(1700)
    name=pg.inner_text("#mode-reveal-name")
    ok("おまかせ reveal shows mode and count: "+name, "モード" in name and "語" in name)
    pg.screenshot(path="/tmp/preview/random-reveal.png")
    pg.tap("#mode-reveal"); pg.wait_for_timeout(600)
    ok("おまかせ session started", pg.is_visible("#word"))
    ok("おまかせ doesn't change saved mode", pg.evaluate("localStorage.getItem('tango-study-mode-v1')")=="reading")
    # stations line picker hides random
    pg.goto("http://127.0.0.1:5055/"); pg.wait_for_timeout(1800)
    pg.tap(".tg-deck[data-deck='stations']"); pg.wait_for_timeout(700)
    pg.tap(".line-chip >> nth=1"); pg.wait_for_timeout(300)
    ok("line chosen hides おまかせ", not pg.is_visible("#random-start"))
    br.close()
print("SUMMARY", sum(R), "/", len(R))
