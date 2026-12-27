"""Cloudflare sign-in and the SQLite store (2026-12-24, moving off Azure).

Checks: only tokens signed by Cloudflare's key, for this app, are accepted; people
who used Tango on Azure keep their account (found by email); new people get one;
after the email code on /login Tango's own 90-day cookie keeps you signed in, and
can't be faked; logout deletes it and goes to Cloudflare's; an export from Azure
loads into tango.db once; saved data survives a restart. Usage: python dev/scripts/cloudflaretest.py"""
import json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cf_token

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STORE = os.path.join(tempfile.gettempdir(), "tango-cloudflare-store")
shutil.rmtree(STORE, ignore_errors=True)
# The test copy of an Azure export: tables.json + blobs/ (owner and friend, with decks).
shutil.copytree(REPO + "/dev/test-data/acct-store", STORE)
os.environ.update({"ACCOUNTS_ENABLED": "true", "OWNER_EMAIL": "owner@example.com",
                   "ALLOWED_EMAILS": "friend@example.com", "ACCOUNTS_LOCAL_DIR": STORE, **cf_token.ENV})
sys.path.insert(0, REPO + "/tangoapp"); os.chdir(REPO + "/tangoapp")
import app as tango
import accounts
cf_token.trust_test_key(accounts)

fails = []
def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond: fails.append(msg)

# use_cookies=False: each request sends only the cookies a check gives it.
client = tango.app.test_client(use_cookies=False)

# 1. The export loads into tango.db on first use, then moves to imported/.
r = client.get("/api/me", headers=cf_token.cf_header("owner@example.com"))
me = r.get_json()
check(r.status_code == 200 and me.get("signedIn"), "owner signs in with a Cloudflare token")
check(me.get("id") == "dev-66f171d88474476c", "owner keeps the account ID from the export (found by email)")
check(len(me.get("decks", [])) >= 1, "owner's decks came over from the export")
check(os.path.exists(STORE + "/tango.db"), "tango.db was made")
check(not os.path.exists(STORE + "/tables.json") and os.path.exists(STORE + "/imported/tables.json"),
      "the export was moved to imported/")
check(os.path.isdir(STORE + "/imported/blobs"), "the export's files were moved to imported/ too")
progress_files = [n for n in os.listdir(STORE + "/imported/blobs/users")]
raw, _ = accounts.store().blob_get(f"users/{progress_files[0]}/progress.json")
check(raw is not None, "progress files from the export are in tango.db")

# 2. Email case doesn't matter; the friend keeps their account too.
r = client.get("/api/me", headers=cf_token.cf_header("Friend@Example.com"))
check(r.status_code == 200 and r.get_json().get("id") == "dev-c7363c9f0aec8c71", "friend found by email, any letter case")

# 3. Tokens that must be refused.
refused = {
    "no token": {},
    "signed with another key": cf_token.cf_header("owner@example.com", key=cf_token.other_key()),
    "for another app": cf_token.cf_header("owner@example.com", aud="someone-elses-app"),
    "from another team": cf_token.cf_header("owner@example.com", issuer="https://evil.cloudflareaccess.com"),
    "expired": cf_token.cf_header("owner@example.com", minutes=-5),
    "not a token": {"Cf-Access-Jwt-Assertion": "garbage"},
}
for name, headers in refused.items():
    r = client.get("/api/me", headers=headers)
    check(r.status_code == 401, f"refused: {name}")
r = client.get("/", headers={})
check(r.status_code == 302 and r.headers["Location"].startswith("/login"), "a page without a token goes to /login")
r = client.get("/login")
check(r.status_code == 200, "/login shows the page (no loop)")
# The old Azure header means nothing now.
r = client.get("/api/me", headers={"X-MS-CLIENT-PRINCIPAL": "eyJ9"})
check(r.status_code == 401, "Azure's old sign-in header is ignored")

# 4. Not invited: signed in at Cloudflare, but not on the list.
r = client.get("/api/me", headers=cf_token.cf_header("stranger@example.com"))
check(r.status_code == 403, "an email that isn't invited gets 403")

# 5. Tango's own 90-day login cookie (Cloudflare guards only /login).
def login_cookie(response):
    """The tango_login cookie a response sets, as "tango_login=…", or ""."""
    for header in response.headers.getlist("Set-Cookie"):
        if header.startswith("tango_login="):
            return header.split(";")[0]
    return ""

r = client.get("/login?next=/stats", headers=cf_token.cf_header("owner@example.com"))
set_cookie = next((h for h in r.headers.getlist("Set-Cookie") if h.startswith("tango_login=")), "")
check(r.status_code == 302 and r.headers["Location"] == "/stats", "after the email code, /login goes back to the page")
check("Max-Age=7776000" in set_cookie and "HttpOnly" in set_cookie and "Secure" in set_cookie,
      f"/login gives a 90-day, script-proof, https-only cookie ({set_cookie[-60:]})")
cookie = login_cookie(r)
r = client.get("/api/me", headers={"Cookie": cookie})
check(r.status_code == 200 and r.get_json().get("id") == "dev-66f171d88474476c", "the cookie alone signs you in (no Cloudflare token)")
check(login_cookie(r) != "", "each visit renews the cookie (the 90 days start again)")
r = client.get("/", headers={"Cookie": cookie})
check(r.status_code == 200, "pages open with the cookie")
name, value = cookie.split("=", 1)
tampered = name + "=" + value[:-2] + ("AA" if not value.endswith("AA") else "BB")
check(client.get("/api/me", headers={"Cookie": tampered}).status_code == 401, "a changed cookie is refused")
forged = name + "=" + accounts.URLSafeTimedSerializer("not-the-key", salt="tango-login").dumps({"email": "owner@example.com"})
check(client.get("/api/me", headers={"Cookie": forged}).status_code == 401, "a cookie signed with another key is refused")
from unittest import mock
real_time = __import__("time").time
with mock.patch("itsdangerous.timed.time.time", return_value=real_time() + 91 * 24 * 3600):
    r = client.get("/api/me", headers={"Cookie": cookie})
check(r.status_code == 401, "after 90 days without a visit the cookie stops working")
r = client.get("/login", headers=cf_token.cf_header("stranger@example.com"))
check(login_cookie(r) == "", "someone not invited gets no cookie")

# 6. Logout deletes the cookie and goes to Cloudflare's logout.
r = client.get("/logout", headers={"Cookie": cookie})
check(r.status_code == 302 and r.headers["Location"] == "/cdn-cgi/access/logout", "logout goes to Cloudflare's logout")
check(any(h.startswith("tango_login=;") and "Expires=Thu, 01 Jan 1970" in h for h in r.headers.getlist("Set-Cookie")),
      "logout deletes the login cookie")

# 7. A new invited person gets a new account, made from their email.
accounts.ALLOWED_EMAILS.add("newbie@example.com")
r = client.get("/api/me", headers=cf_token.cf_header("newbie@example.com"))
new = r.get_json()
check(r.status_code == 200 and new["id"].startswith("cf-"), "a new person gets a cf- account ID")
r = client.get("/api/me", headers=cf_token.cf_header("newbie@example.com"))
check(r.get_json()["id"] == new["id"], "and the same ID next time")
check(any(d["id"] == "main" for d in new["decks"]), "a new person gets My vocabulary")

# 7b. The name for the splash: asked once (option C), saved, then greeted with it.
newbie = cf_token.cf_header("newbie@example.com")
check(new.get("askName") is True and new.get("givenName") == "", "a new person is asked for a name")
r = client.post("/api/me/name", json={"name": "  ロブ\n "}, headers=newbie)
check(r.status_code == 200 and r.get_json()["givenName"] == "ロブ", "the name is saved (spaces and line breaks removed)")
me_now = client.get("/api/me", headers=newbie).get_json()
check(me_now["givenName"] == "ロブ" and me_now["askName"] is False, "not asked again; /api/me has the name")
check('data-name="ロブ"' in client.get("/", headers=newbie).get_data(as_text=True), "the splash greets with the name")
client.post("/api/me/name", json={"name": ""}, headers=newbie)
me_now = client.get("/api/me", headers=newbie).get_json()
check(me_now["givenName"] == "" and me_now["askName"] is False, "スキップ (empty name): no name, and not asked again")
check(client.post("/api/me/name", json={"name": "x"}).status_code == 401, "saving a name needs signing in")

# 8. Saving: a word added, progress saved, both still there after a restart.
owner = cf_token.cf_header("owner@example.com")
r = client.post("/api/decks/main/words", json={"entry": {"word": "猫舌", "reading": "ねこじた", "meaning": "can't take hot food"}}, headers=owner)
check(r.status_code in (200, 201), "owner adds a word")
r = client.get("/api/progress", headers=owner)
version = r.get_json().get("etag")
r = client.put("/api/progress", json={"data": {"tango-settings-v1": "{\"x\":1}"}, "etag": version}, headers=owner)
check(r.status_code == 200, "owner saves progress")
accounts._store = None  # like restarting Tango
words = [w["word"] for w in accounts.list_words("dev-66f171d88474476c", "main")]
check("猫舌" in words, "the new word is still there after a restart")
check(not os.path.exists(STORE + "/tables.json"), "a restart doesn't import again")

# 9. Saving a file only if nobody changed it in between (the "etag" check).
store = accounts.store()
first = store.blob_put("test/file.json", b'{"n": 1}', "new")
try:
    store.blob_put("test/file.json", b'{"n": 2}', "new"); check(False, "second \"new\" refused")
except accounts.ConflictError:
    check(True, "second \"new\" refused")
store.blob_put("test/file.json", b'{"n": 2}', first)
try:
    store.blob_put("test/file.json", b'{"n": 3}', first); check(False, "an old version is refused")
except accounts.ConflictError:
    check(True, "an old version is refused")
check(json.loads(store.blob_get("test/file.json")[0]) == {"n": 2}, "the file has the right contents")

# 10. Import a deck, undo it, export it, delete a deck, delete an account (newbie).
newbie = cf_token.cf_header("newbie@example.com")
incoming = [{"word": "林檎", "reading": "りんご", "meaning": "apple"}, {"word": "蜜柑", "reading": "みかん", "meaning": "mandarin"}]
r = client.post("/api/decks/main/import/preview", json={"words": incoming}, headers=newbie)
check(r.status_code == 200 and len(r.get_json().get("added", [])) == 2, "import preview: 2 new words")
r = client.post("/api/decks/main/import/apply", json={"words": incoming}, headers=newbie)
check(r.status_code == 200 and r.get_json()["count"] == 2, "import applied")
r = client.get("/api/decks/main/export", headers=newbie)
check(r.status_code == 200 and "林檎" in r.get_data(as_text=True), "export has the imported words")
r = client.post("/api/decks/main/import/undo", headers=newbie)
check(r.status_code == 200 and r.get_json()["count"] == 0, "undo puts the deck back as it was")
r = client.post("/api/decks", json={"name": "Travel"}, headers=newbie)
travel = (r.get_json() or {}).get("id") or (r.get_json() or {}).get("deck", {}).get("id")
check(r.status_code in (200, 201) and travel, "new deck made")
r = client.delete(f"/api/decks/{travel}", headers=newbie)
check(r.status_code == 200, "deck deleted")
r = client.delete("/api/account", json={"confirm": "DELETE"}, headers=newbie)
check(r.status_code == 200 and r.get_json().get("deleted"), "account deleted")
check(accounts.store().get("users", "user", new["id"]) is None, "the account row is gone")
check(accounts.store().query("decks", new["id"]) == [], "its decks are gone")

# 11. Health checks.
h = client.get("/api/health").get_json()
check(h.get("status") == "ok", "/api/health answers without signing in")
check(len(h.get("commit", "")) == 40, "/api/health says which commit is running")
h = client.get("/api/health/accounts").get_json()
check(h.get("storage_ok") and h.get("storage") == "SQLite (tango.db)" and h.get("sign_in"), "/api/health/accounts: SQLite and Cloudflare on")
w = client.get("/api/health/whoami", headers=owner).get_json()
check(w.get("signed_in") and w.get("email") == "owner@example.com", "/api/health/whoami shows the email")

print()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
sys.exit(1 if fails else 0)
