"""Test phone_backup_to_export.py: turn a made-up phone backup into an export,
load it into Tango (as on the Mac) and check every card, deck and the study log.
Run: python3 dev/scripts/phonebackuptest.py"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent.parent / "tangoapp"), str(HERE)]
failures = 0


# Print PASS or FAIL for one check.
def check(condition, text):
    global failures
    print(("PASS " if condition else "FAIL ") + text)
    failures += 0 if condition else 1


# A made-up backup shaped like the one phone-backup.js makes.
user_id = "11111111-2222-3333-4444-555555555555"
main = [{"word": f"単語{i}", "reading": "たんご", "meaning": f"word {i}", "example": "例文。", "translation": "Example."} for i in range(120)]
school = [{"word": "校舎", "reading": "こうしゃ", "meaning": "school building", "example": "新しい校舎。"}]
log = {"v": 1, "answers": [[1796556823172, "main", "単語1", 1, "quiz"]], "sessions": [], "items": {}, "moves": {}}
storage = {
    "tango-account-cache-v1": json.dumps({"id": user_id, "email": "Owner@Example.com", "givenName": "ラファ",
        "decks": [{"id": "main", "name": "My vocabulary", "color": "sakura", "lineMode": False, "order": 0, "count": 120},
                  {"id": "school", "name": "School", "color": "matcha", "lineMode": False, "order": 1, "count": 1},
                  {"id": "stations", "name": "駅名", "color": "sora", "lineMode": True, "order": 2, "count": 9}]}),
    "tango-study-log-v1": json.dumps(log),
    "tango-study-mode-v1": "flip",
    "tango-study-shuffle-bag-v1:school": json.dumps({"version": 1}),
    "tango-reading-font-size": "22",
}
backup = {"made": "2026-12-25T00:00:00Z", "decks": {"main": main, "school": school}, "storage": storage}

work = Path(tempfile.mkdtemp())
(work / "tango-phone-backup.json").write_text(json.dumps(backup, ensure_ascii=False), encoding="utf-8")
result = subprocess.run([sys.executable, str(HERE / "phone_backup_to_export.py"), str(work / "tango-phone-backup.json")],
                        capture_output=True, text=True)
check(result.returncode == 0, "the converter runs")
folder = Path(result.stdout.strip().splitlines()[-1])
check(folder.parent == work and (folder / "tables.json").exists(), "it prints the new folder last, next to the backup")
check("駅名: 0 words" in result.stdout and "no saved word list for 駅名" in result.stdout, "a deck without a saved list is kept, empty, with a note")

# Load it the way the Mac does: the export folder is Tango's data folder.
import cf_token
os.environ.update({"ACCOUNTS_ENABLED": "true", "OWNER_EMAIL": "owner@example.com",
                   "ACCOUNTS_LOCAL_DIR": str(folder), **cf_token.ENV})
import app as tango
import accounts
cf_token.trust_test_key(accounts)
client = tango.app.test_client()
header = cf_token.cf_header("owner@example.com")

me = client.get("/api/me", headers=header).get_json()
check(me["id"] == user_id, "the account keeps its old ID (found by email)")
check(me["givenName"] == "ラファ" and not me["askName"], "the splash name is kept and not asked again")
check([(d["id"], d["color"], d["lineMode"], d["count"]) for d in me["decks"]] ==
      [("main", "sakura", False, 120), ("school", "matcha", False, 1), ("stations", "sora", True, 0)], "decks, colours, order and counts")
check(client.get("/api/vocabulary?deck=main", headers=header).get_json() == main, "every card is the same, in the same order")
check(client.get("/api/vocabulary?deck=school", headers=header).get_json() == school, "a card without a translation is kept as it was")
progress = client.get("/api/progress", headers=header).get_json()["data"]
check(progress["log"] == log, "the study log is kept")
check(progress["keys"] == {"tango-study-mode-v1": "flip", "tango-study-shuffle-bag-v1:school": storage["tango-study-shuffle-bag-v1:school"]},
      "only the synced settings are kept (not the account copy or font size)")
check(not (folder / "tables.json").exists(), "the export was loaded into tango.db")

print("ALL PASS" if failures == 0 else f"{failures} FAILED")
sys.exit(1 if failures else 0)
