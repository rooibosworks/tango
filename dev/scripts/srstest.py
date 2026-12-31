"""今日の分 (spaced repetition, 2026-12-18): which cards are due, new words a day, kanji groups,
the 今日の分 / 自由に練習 tabs, the 「今日 N枚」 badge on Home, the 新しい tag, 設定.
Needs `python dev/scripts/serve.py` (port 5055, no accounts). Usage: python dev/scripts/srstest.py"""
from playwright.sync_api import sync_playwright
import json, os, time

BASE = "http://127.0.0.1:5055"
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
DAY = 86400000
fails = []
def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond: fails.append(msg)

# A study log made up for the test (timestamps in ms; noon of each day, so time zones don't matter).
now = int(time.time() * 1000)
def days_ago(n):
    t = time.localtime(now / 1000 - n * 86400)
    return int(time.mktime((t.tm_year, t.tm_mon, t.tm_mday, 12, 0, 0, 0, 0, -1)) * 1000)
answers = [
    [days_ago(1), "main", "意思表示", 1, "reading"],   # right yesterday → box 1 → due today
    [days_ago(0) - 3600000, "main", "傾向", 1, "reading"],  # first answered today → not due, counts as today's new word
    [days_ago(2), "main", "謙遜する", 0, "reading"],   # wrong 2 days ago → was due yesterday → due
    [days_ago(3), "main", "向上", 1, "reading"],       # right, right → box 2 → due 3 days after → tomorrow
    [days_ago(2), "main", "向上", 1, "reading"],
    [days_ago(1), "main", "構内", 1, "reading"],       # right then wrong the same day: only the first counts → due today
    [days_ago(1) + 60000, "main", "構内", 0, "reading"],
    [days_ago(1), "main", "散策", 0, "quiz"],          # the Home quiz doesn't count → still a new word
]
log = {"v": 1, "answers": sorted(answers), "sessions": [], "items": {}, "moves": {}}

with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME)
    ctx = br.new_context(locale="ja-JP", service_workers="block", viewport={"width": 393, "height": 852}, has_touch=True, is_mobile=True)
    ctx.add_init_script("""if (!sessionStorage.getItem('srs-seeded')) {
        sessionStorage.setItem('srs-seeded', '1'); sessionStorage.setItem('tango-splash-seen', '1');
        localStorage.setItem('tango-mascot-v1', 'owl');
        localStorage.setItem('tango-study-log-v1', %s); }""" % json.dumps(json.dumps(log)))
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(BASE + "/"); pg.wait_for_timeout(2500)

    # 1. Which cards are due, worked out from the log.
    words = pg.evaluate("fetch('/api/vocabulary?deck=main').then(r => r.json())")
    pile = pg.evaluate("w => TangoLog.todaysCards('main', w, 10)", words)
    due = sorted(item["word"] for item in pile["due"])
    fresh = [item["word"] for item in pile["fresh"]]
    check(due == sorted(["意思表示", "謙遜する", "構内"]), f"due today: right yesterday, wrong before, first answer of the day counts {due}")
    check("傾向" not in due and "向上" not in due, "cards answered today or in box 2 wait")
    check(len(fresh) == 9, f"new words: 10 a day minus the 1 started today = 9 ({len(fresh)})")
    check("散策" in [i["word"] for i in pg.evaluate("w => TangoLog.todaysCards('main', w, 30)", words)["fresh"]], "a Home-quiz answer doesn't make a word seen")
    check(pg.evaluate("TangoLog.todayCount('main', 18, 10)") == 12, "Home's count from the word count: 3 due + 9 new = 12")
    allnew = [i["word"] for i in pg.evaluate("w => TangoLog.todaysCards('main', w, 30)", words)["fresh"]]
    a, b = allnew.index("出世"), allnew.index("世辞")
    check(abs(a - b) == 1, f"new words sharing a kanji come together (出世, 世辞 at {a}, {b})")
    check("世" in pg.evaluate("w => TangoLog.todaysCards('main', w, 30)", words)["kanji"], "the shared kanji is named (世)")

    # 2. Home: 「今日 12枚」 badge on My vocabulary.
    badge = pg.inner_text(".tg-deck[data-deck='main'] [data-role='count']")
    check(badge == "今日 12枚", f"Home badge {badge!r}")

    # 3. どう練習する？ opens on 今日の分 with カード picked.
    pg.click(".tg-deck[data-deck='main']"); pg.wait_for_timeout(1200)
    check(pg.get_attribute("#setup-tabs [data-tab='today']", "aria-selected") == "true", "opens on 今日の分")
    check(pg.get_attribute(".mode-option[data-mode='flip']", "aria-checked") == "true", "カード is picked for 今日の分")
    check(pg.inner_text("#today-due") == "3" and pg.inner_text("#today-new") == "9", "box shows 復習 3 · 新しい 9")
    check(pg.inner_text("#start-session").startswith("はじめる"), f"start button: {pg.inner_text('#start-session')!r}")
    check(not pg.is_visible(".level-options") and not pg.is_visible("#random-start"), "word counts and おまかせ are only in 自由に練習")
    check(pg.evaluate("document.documentElement.scrollHeight <= innerHeight"), "今日の分 fits without scrolling")

    # 4. 自由に練習 keeps its own mode; 今日の分 keeps カード.
    pg.click("#setup-tabs [data-tab='free']"); pg.wait_for_timeout(200)
    check(pg.is_visible(".level-options") and not pg.is_visible("#today-box"), "自由に練習 shows word counts, hides the 今日の分 box")
    pg.click(".mode-option[data-mode='meaning']")
    check(pg.is_enabled("#start-session"), "free tab start button works")
    pg.click("#setup-tabs [data-tab='today']"); pg.wait_for_timeout(200)
    check(pg.get_attribute(".mode-option[data-mode='flip']", "aria-checked") == "true", "今日の分 still on カード after changing the free mode")
    pg.click(".mode-option[data-mode='reading']"); pg.click(".mode-option[data-mode='flip']")

    # 5. The lesson: due cards first, then new ones with the 新しい tag; answer them all.
    pg.click("#start-session"); pg.wait_for_timeout(1000)
    check(pg.inner_text("#progress-text") if pg.query_selector("#progress-text") else True, "lesson started")
    tags = []
    for i in range(40):
        if pg.evaluate("sessionFinished"): break
        tags.append(pg.evaluate("!document.getElementById('new-badge').classList.contains('hidden')"))
        pg.evaluate("revealCurrentAnswer(); markRemembered();")
        pg.wait_for_timeout(120)
    check(tags[:3] == [False] * 3 and tags[3:12] == [True] * 9, f"no tag on the 3 reviews, ✦ 新しい on the 9 new cards {tags}")
    pg.wait_for_timeout(800)
    check(pg.evaluate("document.body.dataset.screen") == "summary", "summary after the lesson")

    # 6. Done for today: Home shows ✓, the box says so, the button is off.
    pg.click("#summary-home-button"); pg.wait_for_timeout(800)
    check(pg.inner_text(".tg-deck[data-deck='main'] [data-role='percent']") == "✓", "Home: ✓ when today's cards are done")
    pg.click(".tg-deck[data-deck='main']"); pg.wait_for_timeout(1000)
    check(pg.inner_text("#today-title") == "今日の分はおわり" and pg.is_disabled("#start-session"), "今日の分はおわり, start button off")

    # 7. 設定: 1日の新しい単語.
    pg.goto(BASE + "/settings"); pg.wait_for_timeout(1200)
    check(pg.get_attribute("#new-per-day [data-value='10']", "aria-checked") == "true", "設定: 10 new words a day by default")
    pg.click("#new-per-day [data-value='20']")
    check(pg.evaluate("TangoSettings.get('newPerDay')") == 20, "設定: picking 20 saves it")
    check(not errors, f"no page errors {errors}")
    br.close()

print("ALL PASS" if not fails else f"{len(fails)} FAILED")
