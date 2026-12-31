"""Tango on a laptop and iPad, today's lesson from Home, Tango's own questions and the reminder setting (2026-12-30).
Start dev/scripts/serve_acct.py on port 5071 first (owner@example.com, a fresh ACCT_STORE).
Usage: python dev/scripts/widetest.py [wide|today|reminder]   (no word: everything)"""
import os, sys
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:5071"
part = sys.argv[1] if len(sys.argv) > 1 else "all"
fails = []
def check(good, name):
    print(("PASS " if good else "FAIL ") + name)
    if not good: fails.append(name)

PAGES = {"/stats": "stats", "/news": "news", "/vocabulary-search": "search", "/add-vocabulary": "add", "/settings": "settings", "/deck/main": "deck", "/mascot": "mascot"}
# Where the page's column starts and how wide it is, and where the bar's title starts.
EDGES = """() => { const f = document.querySelector('.nav-frame.is-shown'), d = f ? f.contentDocument : document;
  const m = d.querySelector('main').getBoundingClientRect(), b = d.querySelector('.top-bar').getBoundingClientRect(), h = d.querySelector('.top-bar h1, .top-bar .top-bar-back');
  return { left: Math.round(m.left), width: Math.round(m.width), barLeft: Math.round(b.left), barWidth: Math.round(b.width), title: h ? Math.round(h.getBoundingClientRect().left) : null,
    sideways: d.documentElement.scrollWidth - (f ? f.contentWindow : window).innerWidth } }"""

def open_home(browser, w, h, lang="ja-JP", script="", **more):
    context = browser.new_context(locale=lang, viewport={"width": w, "height": h}, service_workers="block", **more)
    context.add_init_script("sessionStorage.setItem('tango-splash-seen','1');" + script)
    page = context.new_page()
    page.on("dialog", lambda d: (check(False, "the browser's own grey box: " + d.message), d.dismiss()))
    page.on("pageerror", lambda e: check(False, f"script error: {e}"))
    page.goto(URL); page.wait_for_selector("#start-today:not(.hidden)"); page.wait_for_timeout(700)
    return page

def wide(browser):
    for name, w, h in (("iPad mini", 744, 1133), ("iPad", 820, 1180), ("iPad sideways", 1180, 820), ("Mac", 1440, 820)):
        for lang in ("ja-JP", "en-US"):
            page = open_home(browser, w, h, lang)
            at = f"{name} {lang}: "
            check(page.locator("h1:visible", has_text="Tango").count() == 0 and page.locator("#bar-today strong").is_visible(), at + "today's cards at the top, not the name")
            home = page.evaluate(EDGES)
            check(home["barLeft"] == 0 and home["barWidth"] == w, at + "the bar goes from edge to edge")
            menu = page.locator(".tg-tabbar").bounding_box()["width"]
            check(abs((home["left"] - menu) - (w - home["left"] - home["width"])) <= 1, at + "the same gap at the left and right of the page")
            for path in PAGES:
                page.evaluate(f"TangoNav.go('{path}')"); page.wait_for_selector(".nav-frame.is-shown"); page.wait_for_timeout(450)
                now = page.evaluate(EDGES)
                lit = page.locator(".tg-tabbar > [aria-current=page]").get_attribute("href")
                want = {"/deck/main": "/", "/mascot": "/settings"}.get(path, path)
                same = (now["left"], now["width"], now["barLeft"], now["barWidth"]) == (home["left"], home["width"], 0, w)
                check(same and now["sideways"] <= 0 and lit == want and page.locator(".tg-tabbar").is_visible(), at + f"{path} same place, menu stays, {want} lit {'' if same else (home, now)}")
            page.evaluate("TangoNav.go('/')"); page.wait_for_timeout(500)
            cut = page.evaluate("[...document.querySelectorAll('.tg-tab')].filter(a => a.scrollWidth > a.clientWidth).length")
            check(cut == 0, at + "the menu's words fit")
            page.goto(URL + "/stats"); page.wait_for_timeout(300)
            check(page.locator(".tg-tabbar").is_visible() and page.evaluate(EDGES)["left"] == home["left"], at + "a page opened directly has the same frame")
            page.context.close()

def today(browser):
    for name, w, h in (("phone", 393, 793), ("small phone", 375, 667), ("Mac", 1440, 820)):
        page = open_home(browser, w, h)
        if w < 720: check(page.evaluate("document.documentElement.scrollHeight - innerHeight") <= 0, name + ": Home fits without scrolling")
        page.click("#start-today"); page.wait_for_selector("#flashcard:visible")
        check(page.inner_text("#progress-label").endswith("/ 40"), name + ": one lesson of 40 cards")
        mixed = page.evaluate("[...new Set(currentDeck.map(card => card.deck))]")
        check(len(mixed) >= 3, f"{name}: from several decks {mixed}")
        check(w < 720 or not page.locator(".tg-tabbar").is_visible(), name + ": the menu steps aside in a lesson")
        # Answer twelve cards; each answer must be saved in the card's own deck.
        page.click("#exit-session-button"); page.wait_for_selector(".tg-dialog")
        page.keyboard.press("ArrowRight"); page.wait_for_timeout(200)
        check(page.inner_text("#progress-label").startswith("0 "), name + ": keys don't answer behind the question")
        page.keyboard.press("Escape"); page.wait_for_timeout(200)
        check(page.locator("#flashcard").is_visible() and page.locator(".tg-dialog").count() == 0, name + ": Esc keeps the lesson")
        for _ in range(12):
            page.keyboard.press("ArrowRight"); page.wait_for_timeout(230)
            if page.locator(".choice-button:visible").count():
                page.keyboard.press("ArrowRight")
        page.wait_for_timeout(300)
        decks = page.evaluate("[...new Set(TangoLog.read().answers.map(a => a[1]))]")
        check("today" not in decks and len(decks) >= 1, f"{name}: answers are saved in their own decks {decks}")
        page.click("#session-home-button"); page.click(".tg-dialog [data-yes]")
        page.wait_for_selector("#deck-section:visible"); page.wait_for_timeout(300)
        check(True, name + ": back on Home")
        page.click(".tg-deck[data-deck=main]"); page.wait_for_selector("#level-section:visible")
        check("My vocabulary" in page.inner_text("#active-deck-label"), name + ": a deck still opens after it")
        page.context.close()

# A pretend phone that allows notifications, so the setting can be tried in a test browser.
PRETEND = """
  window.__badge = null;
  navigator.setAppBadge = n => { window.__badge = n; return Promise.resolve(); };
  navigator.clearAppBadge = () => { window.__badge = 0; return Promise.resolve(); };
  let sub = null;
  const push = { getSubscription: async () => sub, subscribe: async o => sub = { endpoint: 'https://fcm.googleapis.com/fcm/send/test', unsubscribe: async () => { sub = null; },
    toJSON: () => ({ endpoint: 'https://fcm.googleapis.com/fcm/send/test', keys: { p256dh: 'BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4', auth: 'BTBZMqHH6r4Tts7J_aSIgg' } }) } };
  Object.defineProperty(navigator, 'serviceWorker', { value: { ready: Promise.resolve({ pushManager: push }), register: async () => ({}), addEventListener() {}, getRegistration: async () => null } });
  window.PushManager = window.PushManager || function () {};
  window.Notification = { permission: 'ANSWER' === 'granted' ? 'granted' : 'default', requestPermission: async () => { Notification.permission = 'ANSWER'; return 'ANSWER'; } };
"""

def reminder(browser):
    for lang, w, h in (("ja-JP", 393, 793), ("en-US", 375, 667), ("ja-JP", 1440, 820)):
        page = open_home(browser, w, h, lang, PRETEND.replace("ANSWER", "granted"))
        at = f"{lang} {w}: "
        shown = int(page.inner_text("#bar-today strong"))
        check(page.evaluate("window.__badge") == shown, at + f"the icon says {shown}, like the bar")
        page.evaluate("TangoNav.go('/settings')"); page.wait_for_timeout(800)
        frame = page.frame_locator(".nav-frame.is-shown")
        check(frame.locator("#reminder [aria-checked=true]").inner_text() in ("オフ", "Off"), at + "off at first")
        with page.expect_request(lambda r: r.url.endswith("/api/reminder") and r.method == "PUT") as sent:
            frame.locator("#reminder button").nth(1).click()
        check(sent.value.post_data_json["minute"] == 480 and sent.value.response().status == 200, at + "8:00 is saved on the server")
        frame.locator(".cheer").wait_for()
        check(frame.locator("#reminder button").nth(1).get_attribute("aria-checked") == "true", at + "8:00 is marked and the mascot says so")
        page.evaluate("TangoNav.go('/')"); page.wait_for_timeout(400); page.evaluate("renderDeckCards()")
        for _ in range(40):   # it is saved a moment after Home has settled
            if page.evaluate("caches.open('tango-reminder-v1').then(c => c.match('/reminder-plan')).then(Boolean)"): break
            page.wait_for_timeout(200)
        plan = page.evaluate("caches.open('tango-reminder-v1').then(c => c.match('/reminder-plan')).then(r => r.json())")
        days = sorted(plan["counts"])
        check(len(days) == 30 and plan["counts"][days[0]] == shown and plan["counts"][days[1]] >= shown, at + f"the numbers of the next 30 days are ready for the reminder ({len(days)} days, {shown}, {[plan["counts"][d] for d in days[:3]]})")
        page.evaluate("TangoNav.go('/settings')"); page.wait_for_timeout(500)
        with page.expect_request(lambda r: r.url.endswith("/api/reminder") and r.method == "DELETE"):
            frame.locator("#reminder button").nth(0).click()
        page.wait_for_timeout(300)
        check(frame.locator("#reminder button").nth(0).get_attribute("aria-checked") == "true", at + "off again")
        page.context.close()
    page = open_home(browser, 393, 793, "ja-JP", PRETEND.replace("ANSWER", "denied"))
    page.evaluate("TangoNav.go('/settings')"); page.wait_for_timeout(800)
    frame = page.frame_locator(".nav-frame.is-shown"); frame.locator("#reminder button").nth(2).click(); frame.locator(".cheer").wait_for()
    check(frame.locator("#reminder button").nth(0).get_attribute("aria-checked") == "true", "said no to notifications: it stays off and says how to allow them")
    page.context.close()

with sync_playwright() as p:
    options = {"executable_path": "/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}
    browser = p.chromium.launch(**options)
    for name, run in (("wide", wide), ("today", today), ("reminder", reminder)):
        if part in ("all", name): run(browser)
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(bool(fails))
