"""The daily reminder (tangoapp/reminders.py), without sending anything for real (2026-12-30).
Checks the locked message against the example in the web standard (RFC 8291), whose turn it is,
and what the addresses accept. Usage: python dev/scripts/remindertest.py"""
import os, sys, tempfile, json
from datetime import datetime, timezone
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.update({"ACCOUNTS_ENABLED": "true", "DEV_USER_EMAIL": "owner@example.com", "OWNER_EMAIL": "owner@example.com",
                   "ACCOUNTS_LOCAL_DIR": tempfile.mkdtemp()})
sys.path.insert(0, REPO + "/tangoapp"); os.chdir(REPO + "/tangoapp")
import app as tango
import accounts, reminders
from cryptography.hazmat.primitives.asymmetric import ec

fails = []
def check(good, name):
    print(("PASS " if good else "FAIL ") + name)
    if not good: fails.append(name)

# --- the example from RFC 8291, chapter 5
one_time = ec.derive_private_key(int.from_bytes(reminders.to_bytes("yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw"), "big"), ec.SECP256R1())
device_key = "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4"
locked = reminders.lock_message(b"When I grow up, I want to be a watermelon", reminders.to_bytes(device_key),
                                reminders.to_bytes("BTBZMqHH6r4Tts7J_aSIgg"), one_time, reminders.to_bytes("DGv6ra1nlYgDCS1FRnbzlw"))
expected = ("DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_"
            "yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN")
check(reminders.to_text(locked) == expected, "the locked message is the one in the web standard")

# --- the addresses
client = tango.app.test_client()
good = {"endpoint": "https://web.push.apple.com/abc", "p256dh": device_key, "auth": "BTBZMqHH6r4Tts7J_aSIgg", "minute": 480, "offset": 540, "lang": "ja"}
check(len(client.get("/api/reminder/key").get_json()["key"]) == 87, "Tango's key is given out")
for name, change in (("another website", {"endpoint": "https://example.com/x"}), ("a look-alike", {"endpoint": "https://evilpush.apple.com.example.com/x"}),
                     ("not https", {"endpoint": "http://web.push.apple.com/x"}), ("a broken key", {"p256dh": "abc"}), ("a wrong time", {"minute": 5000})):
    check(client.put("/api/reminder", json={**good, **change}).status_code == 400, "refused: " + name)
check(client.put("/api/reminder", json=good).status_code == 200, "a real device is saved")

# --- the timer: 8:00 in Japan is 23:00 UTC the day before
sent = []
def pretend(answer):
    """A pretend Apple that notes what arrives and gives this answer."""
    def post(url, **what):
        sent.append((url, what)); return mock.Mock(status_code=answer)
    return mock.patch.object(reminders.requests, "post", post)
def at(day, hour, minute): return datetime(2027, 1, day, hour, minute, tzinfo=timezone.utc)
with pretend(201):
    reminders.send_due(at(1, 22, 59)); check(len(sent) == 0, "7:59: nothing yet")
    reminders.send_due(at(1, 23, 0)); check(len(sent) == 1, "8:00: sent")
    reminders.send_due(at(1, 23, 1)); check(len(sent) == 1, "8:01: not a second time")
    client.put("/api/reminder", json=good)
    reminders.send_due(at(1, 23, 2)); check(len(sent) == 1, "opening Tango again doesn't send it twice")
    reminders.send_due(at(3, 4, 0)); check(len(sent) == 1, "five hours late: skipped")
    reminders.send_due(at(3, 23, 30)); check(len(sent) == 2, "the next morning, half an hour late: sent")
    # Studied at 7:00 in Japan that morning: no reminder.
    user = reminders.accounts.store().query("reminders", "all")[0]["user"]
    seven = at(4, 22, 0).timestamp() * 1000
    accounts.store().blob_put(f"users/{user}/progress.json", json.dumps({"keys": {}, "log": {"answers": [[seven, "main", "x", 1]]}}).encode())
    reminders.send_due(at(4, 23, 0)); check(len(sent) == 2, "already studied this morning: quiet")
headers = sent[0][1]["headers"]
import jwt
claims = jwt.decode(headers["Authorization"].split("t=")[1].split(",")[0], reminders.tango_key().public_key(), algorithms=["ES256"], audience="https://web.push.apple.com")
check(claims["sub"].startswith("https://") and headers["Content-Encoding"] == "aes128gcm", "the message says it comes from Tango")
with pretend(410):
    reminders.send_due(at(5, 23, 0))
check(accounts.store().query("reminders", "all") == [], "Tango was removed from the phone: forgotten")
client.put("/api/reminder", json=good); client.delete("/api/reminder", json=good)
check(accounts.store().query("reminders", "all") == [], "turned off: forgotten")
client.put("/api/reminder", json=good); client.delete("/api/account", json={"confirm": "DELETE"})
check(accounts.store().query("reminders", "all") == [], "account deleted: forgotten")
print("ALL PASS" if not fails else f"{len(fails)} FAILED"); sys.exit(bool(fails))
