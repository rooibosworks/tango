"""Tabs stay instant on a slow server (2026-12-12), and swiping between tabs.
Needs `python dev/scripts/serve_slow.py 5074 owner@example.com` (slow while /tmp/tango-slow exists).
Usage: python dev/scripts/speedtest.py"""
from playwright.sync_api import sync_playwright
import os, time
BASE = "http://127.0.0.1:5074"
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
fails = []
def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond: fails.append(msg)
if os.path.exists("/tmp/tango-slow"): os.remove("/tmp/tango-slow")
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME)
    ctx = br.new_context(locale="ja-JP", service_workers="allow", viewport={"width": 393, "height": 852}, has_touch=True, is_mobile=True)
    ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1'); localStorage.setItem('tango-mascot-v1','owl')")
    pg = ctx.new_page(); errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    cdp = ctx.new_cdp_session(pg)
    pg.goto(BASE + "/")
    pg.wait_for_function("navigator.serviceWorker.controller !== null", timeout=30000)
    n = pg.evaluate("caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('tango-app-')).map(k => caches.open(k).then(c => c.keys())))).then(a => a.flat().length)")
    check(n >= 20, f"whole app saved on the phone ({n} files)")
    open("/tmp/tango-slow", "w").close()     # from now on every request takes 2.5 s
    t0 = time.time(); pg.reload(); pg.wait_for_selector(".tg-deck", timeout=20000); t_home = time.time() - t0
    check(t_home < 1.5, f"Home opens from the phone copy despite the slow server ({t_home:.2f}s)")
    pg.wait_for_timeout(3500)   # background loading of the other pages
    def tap_time(path, slot):
        t0 = time.time()
        pg.tap(f".tg-tabbar a[href='{path}']")
        pg.wait_for_function(f"TangoNav.current() === '{slot}' && TangoNav.frame('{slot}') && TangoNav.frame('{slot}').classList.contains('is-shown') && TangoNav.frame('{slot}').contentDocument.readyState !== 'loading'", timeout=20000)
        return time.time() - t0
    for path, slot in [("/stats", "stats"), ("/news", "news"), ("/vocabulary-search", "search"), ("/add-vocabulary", "add"), ("/", "home")]:
        if slot == "home":
            t0 = time.time(); pg.tap(".tg-tabbar a[href='/']"); pg.wait_for_function("TangoNav.current() === 'home'"); dt = time.time() - t0
        else:
            dt = tap_time(path, slot)
        check(dt < 0.6, f"tab {path} shows in {dt:.2f}s with a slow server")
    # After a lesson 記録 still opens at once (it refreshes behind)
    pg.evaluate("TangoLog.recordSession('main', ['a'], 1, 10, 'flip')")
    dt = tap_time("/stats", "stats")
    check(dt < 0.6, f"記録 after new progress still opens at once ({dt:.2f}s)")
    pg.wait_for_timeout(1500)
    os.remove("/tmp/tango-slow")
    pg.tap(".tg-tabbar a[href='/']"); pg.wait_for_timeout(500)

    def swipe(x0, x1, y=430, steps=10):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y}]})
        for i in range(1, steps + 1):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + (x1 - x0) * i / steps, "y": y + i}]})
            pg.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        pg.wait_for_timeout(500)
    cur = lambda: pg.evaluate("TangoNav.current()")
    swipe(330, 60)
    check(cur() == "search" and pg.url.endswith("/vocabulary-search"), "swipe left on Home → 検索")
    swipe(330, 60)
    check(cur() == "add", "swipe left on 検索 → 追加")
    swipe(330, 60)
    check(cur() == "add", "swipe left on 追加 (last tab) stays")
    swipe(60, 330)
    check(cur() == "search", "swipe right on 追加 → 検索")
    swipe(60, 330); swipe(60, 330)
    check(cur() == "news", "swipe right twice → ホーム → ニュース")
    swipe(200, 160)
    check(cur() == "news", "a short swipe springs back")
    swipe(60, 330); swipe(60, 330)
    check(cur() == "stats", "swipe right → 記録, and stays at the first tab")
    tr = pg.evaluate("[...document.querySelectorAll('main.container, #nav-stack iframe')].map(e => e.style.translate).filter(Boolean)")
    check(tr == [], f"nothing left shifted after swipes {tr}")
    # vertical scroll on 記録 doesn't switch tabs
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 200, "y": 600}]})
    for i in range(1, 10):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 200 + i * 2, "y": 600 - i * 30}]}); pg.wait_for_timeout(16)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}); pg.wait_for_timeout(400)
    check(cur() == "stats", "scrolling 記録 up and down doesn't switch tabs")
    swipe(60, 330, steps=10)
    swipe(330, 60); swipe(330, 60)
    check(cur() == "home", "back on Home by swiping")
    # Not on どう練習する？
    pg.locator(".tg-deck[data-deck]").first.click(position={"x": 60, "y": 30}); pg.wait_for_timeout(800)
    swipe(330, 60)
    check(cur() == "home" and pg.evaluate("document.body.dataset.screen") == "levels", "no tab swipe on どう練習する？")
    pg.click("#back-to-decks"); pg.wait_for_timeout(400)
    # In a frame, a text box doesn't start a tab swipe
    pg.tap(".tg-tabbar a[href='/vocabulary-search']"); pg.wait_for_timeout(500)
    box = pg.evaluate("(() => { const r = TangoNav.frame('search').contentDocument.querySelector('#search-word').getBoundingClientRect(); return [r.x + r.width/2, r.y + r.height/2]; })()")
    swipe(box[0] + 60, box[0] - 120, y=box[1])
    check(cur() == "search", "swiping on a text box doesn't switch tabs")
    check(not errors, f"no script errors {errors[:3]}")
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
