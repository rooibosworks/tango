"""最近の単語 (2026-12-31): the sticker book of words added lately, and the date every new card gets.
Needs `serve_acct.py 5071 owner@example.com` on a fresh copy of the test data (ACCT_STORE).
Screenshots go to the folder given as the first argument."""
from playwright.sync_api import sync_playwright
import os, sys, tempfile
OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
URL = os.environ.get("TANGO_URL", "http://127.0.0.1:5071")
fails = []
# Print PASS or FAIL for one check.
def check(ok, text, extra=""):
    print(("PASS " if ok else "FAIL ") + text, "" if ok else extra)
    if not ok: fails.append(text)

with sync_playwright() as p:
    br = p.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"))
    # One browser: screen size and language, and the day it thinks it is.
    def page(width=393, height=793, lang="ja-JP", day=None):
        ctx = br.new_context(locale=lang, viewport={"width": width, "height": height}, has_touch=width < 700, is_mobile=width < 700, service_workers="block")
        ctx.set_default_timeout(8000); ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
        pg = ctx.new_page(); pg.errors = []; pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        if day: pg.clock.set_fixed_time(day)
        return pg

    # ----- The date on a card: new, moved, renamed, deleted and put back, imported -----
    pg = page(); pg.goto(URL + "/")
    api = pg.request
    recent = lambda: {w["word"]: w for w in api.get(URL + "/api/recent").json()["words"]}
    api.get(URL + "/api/me")
    today = max(w["added"] for w in recent().values())
    r = api.post(URL + "/api/vocabulary/save", data={"word": "風鈴テスト", "reading": "ふうりん", "meaning": "wind chime", "deck": "main"})
    new = recent().get("風鈴テスト", {})
    check(r.ok and len(new.get("added", "")) == 10, "a saved word gets today's date", (r.status, new))
    old = [w for w in api.get(URL + "/api/decks/main/words").json()["words"] if w["word"] != "風鈴テスト"]
    first, second, third = old[0], old[1], old[2]
    dated = recent()
    deck = api.post(URL + "/api/decks", data={"name": "移動先"}).json()["id"]
    api.post(URL + f"/api/decks/main/words/{first['id']}/move", data={"to": deck})
    check(recent().get(first["word"], {}).get("added") == dated[first["word"]]["added"], "a moved card keeps its date")
    api.put(URL + f"/api/decks/main/words/{second['id']}", data={"word": second["word"] + "改"})
    check(recent().get(second["word"] + "改", {}).get("added") == dated[second["word"]]["added"], "a renamed card keeps its date")
    saved = [w for w in api.get(URL + "/api/decks/main/words").json()["words"] if w["word"] == "風鈴テスト"][0]
    gone = api.delete(URL + f"/api/decks/main/words/{saved['id']}").json()["entry"]
    api.post(URL + "/api/decks/main/words", data={"entry": gone})
    check(recent().get("風鈴テスト", {}).get("added") == new["added"], "delete and undo keeps the date")
    cards = [{k: v for k, v in w.items() if k not in ("id", "added")} for w in api.get(URL + "/api/decks/main/words").json()["words"]]
    preview = api.post(URL + "/api/decks/main/import/preview", data={"words": cards}).json()
    check(not preview["changed"] and not preview["added"], "importing the same cards without dates changes nothing", preview)
    cards.append({"word": "取込テスト", "reading": "とりこみ", "meaning": "import"})
    api.post(URL + "/api/decks/main/import/apply", data={"words": cards})
    now = recent()
    check(now["風鈴テスト"]["added"] == new["added"] and len(now["取込テスト"]["added"]) == 10, "import keeps old dates and dates new cards")

    # ----- The sticker book on every screen -----
    for name, width, height, lang in (("phone-ja", 393, 793, "ja-JP"), ("phone-en", 393, 793, "en-US"), ("small", 375, 667, "en-US"), ("computer", 1280, 800, "ja-JP")):
        pg = page(width, height, lang); pg.goto(URL + "/"); pg.wait_for_selector(".deck-recent")
        pg.screenshot(path=f"{OUT}/home-{name}.png")
        check(pg.evaluate("document.documentElement.scrollHeight <= innerHeight + 1"), f"{name}: Home still doesn't scroll")
        pg.click(".deck-recent")
        pg.wait_for_selector("iframe.is-shown"); frame = pg.frame_locator("iframe.is-shown")
        frame.locator(".sticker").first.wait_for(); pg.wait_for_timeout(700)
        pg.screenshot(path=f"{OUT}/book-{name}.png")
        fit = frame.locator("body").evaluate("""() => { const book = document.querySelector('.book').getBoundingClientRect(), bar = document.querySelector('.tg-tabbar').getBoundingClientRect();
            const says = document.querySelector('.host').getBoundingClientRect();
            const out = [...document.querySelectorAll('.book .sticker')].filter(s => { const r = s.getBoundingClientRect(); return r.top < book.top - 8 || r.bottom > book.bottom + 8 || r.left < book.left - 8 || r.right > book.right + 8; }).length;
            return { out, scroll: document.documentElement.scrollHeight - innerHeight, under: innerWidth <= 720 ? says.bottom - bar.top : says.bottom - innerHeight, small: Math.min(...[...document.querySelectorAll('.book b')].map(b => parseFloat(getComputedStyle(b).fontSize))) }; }""")
        check(fit["out"] == 0 and fit["scroll"] <= 1 and fit["under"] <= 1 and fit["small"] >= 12, f"{name}: everything fits on one screen", fit)
        frame.locator(".book .sticker").first.click(force=True); frame.locator(".word-card").wait_for(); pg.wait_for_timeout(500)
        pg.screenshot(path=f"{OUT}/card-{name}.png")
        frame.locator(".peeled .tg-btn").click(); check(frame.locator(".peeled").count() == 0, f"{name}: the sticker goes back")
        month = frame.locator("#month").inner_text(); frame.locator("#older").click()
        check(frame.locator("#month").inner_text() != month, f"{name}: an earlier month opens")
        pg.wait_for_timeout(500); pg.screenshot(path=f"{OUT}/older-{name}.png")
        full = frame.locator("body").evaluate("""() => { const book = document.querySelector('.book').getBoundingClientRect();
            return [...document.querySelectorAll('.book .sticker')].filter(s => { const r = s.getBoundingClientRect(); return r.bottom > book.bottom + 8 || r.right > book.right + 8; }).length; }""")
        check(full == 0, f"{name}: a full page stays on the page", full)
        before = frame.locator("#page-number").inner_text(); frame.locator("#next-page").click()
        check(frame.locator("#page-number").inner_text() != before, f"{name}: the page turns")
        check(not pg.errors, f"{name}: no script errors", pg.errors)

    # ----- A month with nothing added goes back by itself -----
    pg = page(day="2027-01-05T12:00:00"); pg.goto(URL + "/recent"); pg.wait_for_selector(".book .sticker"); pg.wait_for_timeout(500)
    text = pg.locator("#says").inner_text()
    check("1月" in text and "12月" in text and "12月" in pg.locator("#month").inner_text(), "an empty month opens the month before", text)
    pg.screenshot(path=f"{OUT}/empty-month.png")
    br.close()
print("FAILED:" if fails else "All passed.", *fails)
