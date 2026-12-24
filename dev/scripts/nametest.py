"""Splash name, option C (2026-12-24): Home asks once after the splash, the splash then
greets you by name, 設定 changes it, and the sheets fit (Japanese and English).
Runs as a brand-new invited person, who has never been asked. Needs its own server:
  rm -rf /tmp/tango-acct-store-name
  ACCT_STORE=/tmp/tango-acct-store-name python dev/scripts/serve_acct.py 5076 newbie@example.com
Screenshots go to dev/mockups/splash-name/built/."""
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5076"
OUT = "/home/user/tango/dev/mockups/splash-name/built/"
fails = []


# Print one check's result and remember failures.
def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


# A phone-sized browser in one language.
def phone(browser, locale):
    return browser.new_context(locale=locale, service_workers="block", viewport={"width": 393, "height": 852},
                               device_scale_factor=2, is_mobile=True, has_touch=True)


# The frame of a page opened on top of Home.
def frame_of(page, path):
    return [f for f in page.frames if f.url.endswith(path)][-1]


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")

    # 1. First visit: the splash, then the question.
    ctx = phone(browser, "ja-JP")
    page = ctx.new_page()
    page.goto(BASE + "/")
    page.wait_for_timeout(700)
    check(page.query_selector(".tg-sheet") is None, "no question while the splash shows")
    page.wait_for_timeout(2500)
    check(page.is_visible("#name-input"), "after the splash, Home asks for a name")
    page.fill("#name-input", "ロブ")
    check("ロブさん" in page.inner_text("#name-preview"), "the preview shows the greeting while typing")
    page.screenshot(path=OUT + "ja-home-ask.png")
    page.click("#name-save")
    page.wait_for_timeout(800)
    check(page.query_selector(".tg-sheet") is None, "はじめる saves and closes")

    # 2. Next time the app opens: greeted by name, not asked again.
    page2 = ctx.new_page()
    page2.goto(BASE + "/")
    page2.wait_for_timeout(600)
    check("ロブさん" in page2.inner_text("#splash"), "the splash greets you by name")
    page2.screenshot(path=OUT + "ja-splash.png")
    page2.wait_for_timeout(2600)
    check(page2.query_selector(".tg-sheet") is None, "not asked again")

    # 3. 設定: the name on the account card, changed in a sheet above the tab bar.
    page2.evaluate("u => TangoNav.go(u)", "/settings")
    page2.wait_for_timeout(2000)
    settings = frame_of(page2, "/settings")
    check(settings.inner_text("#account-name") == "ロブ", "設定 shows the name")
    check(settings.evaluate("() => document.documentElement.scrollHeight - innerHeight") <= 0, "設定 still fits without scrolling")
    page2.screenshot(path=OUT + "ja-settings.png")
    settings.click("#account-name")
    page2.wait_for_timeout(500)
    bottoms = settings.evaluate("""() => [document.getElementById('name-save').getBoundingClientRect().bottom,
        innerHeight - parseFloat(getComputedStyle(document.body).paddingBottom)]""")
    check(bottoms[0] <= bottoms[1], f"the 保存 button is above the tab bar ({bottoms})")
    page2.screenshot(path=OUT + "ja-settings-sheet.png")
    settings.fill("#name-input", "")
    check("名前なし" in settings.inner_text("#name-preview"), "an empty name says there will be no greeting")
    settings.fill("#name-input", "さくら")
    settings.click("#name-save")
    page2.wait_for_timeout(800)
    check(settings.inner_text("#account-name") == "さくら", "the new name shows on the card at once")
    ctx.close()

    # 4. English: the card and both sheets.
    ctx = phone(browser, "en-US")
    page = ctx.new_page()
    page.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
    page.goto(BASE + "/")
    page.wait_for_timeout(2000)
    page.evaluate("() => TangoAccount.nameSheet({ first: true })")
    page.wait_for_timeout(400)
    page.screenshot(path=OUT + "en-home-ask.png")
    check(page.is_visible("#name-skip"), "English: the question has Skip")
    page.click("#name-skip")
    page.wait_for_timeout(800)
    page.evaluate("u => TangoNav.go(u)", "/settings")
    page.wait_for_timeout(2000)
    settings = frame_of(page, "/settings")
    check("Add your name" in settings.inner_text("#account-name"), "after Skip the card offers + Add your name")
    check(settings.evaluate("() => document.documentElement.scrollHeight - innerHeight") <= 0, "English 設定 fits")
    page.screenshot(path=OUT + "en-settings.png")
    ctx.close()
    browser.close()

print("ALL PASS" if not fails else f"{len(fails)} FAILED")
