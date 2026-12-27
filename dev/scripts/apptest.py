"""Server checks without the real AI (2026-12-14): background AI jobs, word checks,
saving, search ranking, reading practice. Accounts off, files in a temp folder.
Usage: python dev/scripts/apptest.py"""
import json, os, shutil, sys, time
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO + "/tangoapp"); os.chdir(REPO + "/tangoapp")
for name in ("GITHUB_TOKEN", "GITHUB_REPOSITORY", "ACCOUNTS_ENABLED", "AZURE_STORAGE_ACCOUNT_URL"):
    os.environ.pop(name, None)
import app as tango

TMP = "/tmp/tango-apptest"
shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP)
tango.DB_FILE = tango.Path(TMP) / "db.json"
tango.VISITS_FILE = tango.Path(TMP) / "visits.json"
tango.DB_FILE.write_text(json.dumps([
    {"word": "食べる", "reading": "たべる", "meaning": "to eat"},
    {"word": "飲む", "reading": "のむ", "meaning": "to drink"},
    {"word": "食堂", "reading": "しょくどう", "meaning": "dining hall"},
], ensure_ascii=False), encoding="utf-8")
# The other decks: none in this test.
tango.DECK_FILES = dict(tango.DECK_FILES, common=TMP + "/none.json", school=TMP + "/none.json", stations=TMP + "/none.json")

fails = []
def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond: fails.append(msg)

def ai_says(obj):
    """A pretend AI answer, shaped like the real one."""
    text = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)
    return {"choices": [{"message": {"content": text}}]}

client = tango.app.test_client()

def wait_job(url):
    for _ in range(50):
        job = client.get(url).get_json()
        if job.get("status") in ("completed", "failed"):
            return job
        time.sleep(0.05)
    return job

# --- background AI jobs
card = {"matched": True, "word": "走る", "reading": "はしる", "meaning": "to run", "example": "毎朝走る。", "translation": "I run every morning.", "alternatives": []}
with mock.patch.object(tango, "run_ai", return_value=ai_says("```json\n" + json.dumps(card, ensure_ascii=False) + "\n```")):
    r = client.post("/api/vocabulary/generate/start", json={"word": "走る"})
    start = r.get_json()
    check(r.status_code == 202 and start["status_url"].startswith("/api/vocabulary/ai-jobs/"), "new card: job starts (202, status_url)")
    job = wait_job(start["status_url"])
check(job["status"] == "completed" and job["stage"] == "completed" and job["result"]["entry"]["reading"] == "はしる", "new card: job finishes with the card (```json fences removed)")
check("elapsed_seconds" in job and "created_at" not in job, "job status shows elapsed_seconds, hides timestamps")

with mock.patch.object(tango, "run_ai", return_value=ai_says({"matched": "false", "alternatives": [{"word": "走る", "reading": "はしる", "meaning": "run"}] * 2})):
    job = wait_job(client.post("/api/vocabulary/generate/start", json={"word": "はしるる"}).get_json()["status_url"])
check(job["result"]["matched"] is False and len(job["result"]["alternatives"]) == 1, "unsure AI: alternatives instead of a card (duplicates removed)")

with mock.patch.object(tango, "run_ai", return_value=ai_says("not json at all")):
    job = wait_job(client.post("/api/vocabulary/generate/start", json={"word": "x"}).get_json()["status_url"])
check(job["status"] == "failed" and job["failed_at_stage"] == "response_received" and job["suggest_available"] is True, "unreadable AI answer: failed at response step, alternatives offered")

with mock.patch.object(tango, "run_ai", return_value=ai_says({"alternatives": [{"word": "犬", "reading": "いぬ", "meaning": "dog"}]})):
    job = wait_job(client.post("/api/vocabulary/suggest/start", json={"word": "いn"}).get_json()["status_url"])
check(job["result"]["alternatives"][0]["word"] == "犬", "suggest job returns alternatives")

with mock.patch.object(tango, "run_ai", return_value=ai_says({"example": "パンを食べた。", "masked": "", "translation": "I ate bread."})):
    job = wait_job(client.post("/api/vocabulary/hint/start", json={"word": "食べる", "reading": "たべる", "meaning": "eat", "mask": True}).get_json()["status_url"])
check(job["result"]["masked"] == "パンを＿＿。", f"hint with mask: conjugated word blanked ({job['result'].get('masked')})")

# --- the memory tip on the mistake card
tip = {"parts": [{"text": "子", "meaning": "child"}, {"text": "犬", "meaning": "dog"}, {"text": "孫", "meaning": "grandchild"}, "junk"], "story": "A child, then a grandchild, and on it goes."}
for header, language in (("ja-JP", "Japanese"), ("en-US", "English"), ("fr-FR", "English")):
    with mock.patch.object(tango, "run_ai", return_value=ai_says(tip)) as ai:
        job = wait_job(client.post("/api/vocabulary/memory-tip/start", json={"word": "子孫", "reading": "しそん", "meaning": "descendants"}, headers={"Accept-Language": header}).get_json()["status_url"])
    check(f"simple, friendly {language}" in ai.call_args[0][0][0]["content"], f"memory tip: {header} asks for {language}")
check([part["text"] for part in job["result"]["parts"]] == ["子", "孫"] and job["result"]["story"] == tip["story"], "memory tip: only parts that are in the word")
with mock.patch.object(tango, "run_ai", return_value=ai_says({"parts": None, "story": ""})):
    job = wait_job(client.post("/api/vocabulary/memory-tip/start", json={"word": "子孫"}).get_json()["status_url"])
check(job["status"] == "failed", "memory tip: no story means it failed")
check(client.post("/api/vocabulary/memory-tip/start", json={}).status_code == 400, "memory tip: a word is required")

with mock.patch.object(tango, "run_ai", return_value=ai_says({"example": "水を飲む。", "translation": "Drink water."})):
    r = client.post("/api/vocabulary/enrich-example", json={"word": "飲む", "reading": "のむ", "meaning": "drink"})
check(r.status_code == 200 and r.get_json()["example"] == "水を飲む。", "deck page example (waits for the answer)")

with mock.patch.object(tango, "run_ai", return_value=ai_says("食べるは…")):
    start = client.post("/api/vocabulary/explain", json={"word": "食べる"}).get_json()
    job = wait_job(start["status_url"])
check(start["status_url"].startswith("/api/vocabulary/explain/") and job["explanation"] == "食べるは…", "解説 job returns the explanation")
with mock.patch.object(tango, "run_ai", side_effect=RuntimeError("boom")):
    job = wait_job(client.post("/api/vocabulary/explain", json={"word": "食べる"}, headers={"Accept-Language": "en"}).get_json()["status_url"])
check(job["status"] == "failed" and job["error"], f"解説 failure gives a message ({job.get('error')})")
check(client.get("/api/vocabulary/ai-jobs/nope").status_code == 404, "unknown job: 404")

# --- ニュース: NHK headlines (the feed is faked), my words marked, nothing else from NHK passed on
FEED = """<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel><title>NHK</title>
<item><title>食堂で&lt;b&gt;新メニュー&lt;/b&gt;</title><link>https://news.web.nhk/newsweb/na/1</link>
<description>駅の食堂で
新しい料理を食べる人が…</description><pubDate>Thu, 24 Dec 2026 20:07:56 +0900</pubDate></item>
<item><title>二つ目</title><link>javascript:alert(1)</link><description>水</description><pubDate>bad date</pubDate></item>
</channel></rss>""".encode("utf-8")
feed_calls = []
def fake_feed(url, **kwargs):
    feed_calls.append(url)
    return mock.Mock(content=FEED, raise_for_status=lambda: None)
tango.news_cache.clear()
with mock.patch.object(tango.requests, "get", side_effect=fake_feed):
    news = client.get("/api/news?category=science").get_json()
    client.get("/api/news?category=science")
first, second = news["items"]
check(feed_calls == ["https://news.web.nhk/n-data/conf/na/rss/cat3.xml"], f"news: science is feed 3, asked once in 10 minutes ({feed_calls})")
check(first["title"] == "食堂で<b>新メニュー</b>" and first["time"] == "20:07" and first["summary"] == "駅の食堂で 新しい料理を食べる人が…", "news: title, time and first paragraph")
check(first["mine"] == ["食べる", "食堂"] or sorted(first["mine"]) == ["食堂", "食べる"], f"news: my words found ({first['mine']})")
check(second["link"] == "" and second["time"] == "" and second["mine"] == [], "news: only https links kept; bad date and 1-letter words skipped")
check(client.get("/api/news?category=nope").status_code == 400, "news: unknown category refused")
tango.news_cache.clear()
with mock.patch.object(tango.requests, "get", side_effect=tango.requests.ConnectionError("down")):
    r = client.get("/api/news?category=main")
check(r.status_code == 502 and r.get_json()["error"], "news: NHK down gives a message")
check(client.get("/reading").status_code == 302 and client.get("/reading").headers["Location"].endswith("/news"), "old 読解 address goes to ニュース")

# --- words: check, save, search
r = client.get("/api/vocabulary/exists?word=" + "食べる")
check(r.get_json()["exists"] and r.get_json()["deck_name"] == "My vocabulary" and "たべる" in r.get_json()["message"], "exists: finds the word, with a message")
check(client.get("/api/vocabulary/exists?word=" + "ＡＢＣ").get_json()["exists"] is False, "exists: unknown word")
r = client.post("/api/vocabulary/save", json={"word": "走る", "reading": "はしる", "meaning": "to run"})
saved = json.loads(tango.DB_FILE.read_text(encoding="utf-8"))
check(r.status_code == 200 and [w["reading"] for w in saved] == sorted(w["reading"] for w in saved), "save: added and kept in reading order")
check(client.post("/api/vocabulary/save", json={"word": "食べる", "reading": "たべる", "meaning": "eat"}).status_code == 409, "save: duplicate refused (409)")
check(client.post("/api/vocabulary/save", json={"word": "x"}).status_code == 400, "save: missing fields refused")
r = client.post("/api/vocabulary/search", json={"word": "食"})
check([w["word"] for w in r.get_json()["results"]] == ["食べる", "食堂"], f"search: partial matches, sorted ({[w['word'] for w in r.get_json()['results']]})")
r = client.post("/api/vocabulary/search", json={"word": "のむ"})
check(r.get_json()["results"][0]["word"] == "飲む", "search: exact reading first")
check(client.get("/api/vocabulary?deck=main").status_code == 200, "deck loads")
check(client.get("/api/vocabulary?deck=nope").status_code == 400, "unknown deck refused")

# --- session counter, pages, removed endpoints
check(client.post("/api/study-session/complete").get_json()["count"] == 1 and client.post("/api/study-session/complete").get_json()["count"] == 2, "session counter counts")
for page in ("/", "/stats", "/news", "/settings", "/mascot", "/add-vocabulary", "/vocabulary-search", "/jisho-search", "/sw.js", "/api/health"):
    check(client.get(page).status_code == 200, f"page {page} opens")
for gone in ("/api/vocabulary/generate", "/api/vocabulary/suggest", "/api/reading/start"):
    check(client.post(gone, json={"word": "x"}).status_code in (404, 405), f"unused endpoint removed: {gone}")
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
