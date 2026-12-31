"""Accounts for Tango: sign-in, private decks and synced progress.

Turned on with ACCOUNTS_ENABLED=true. Without it, Tango works exactly as before
(one person, decks read from GitHub or local JSON files).

Who you are: Cloudflare Access guards the /login page with a code sent to your
email, and adds a signed token (Cf-Access-Jwt-Assertion) to that request. Tango
checks the signature, reads the email, and gives the browser its own login
cookie for 90 days (Cloudflare allows at most a month). Every other page checks
that cookie. Both are signed, so the browser can never choose who it is.

Where data lives: one SQLite file, tango.db, in the data folder (ACCOUNTS_LOCAL_DIR).
  * Decks and words, in three "tables" (kept from the Azure days):
      decks  PartitionKey = user ID, RowKey = deck ID
      words  PartitionKey = "<user ID>_<deck ID>", RowKey = hash of the word
      users  PartitionKey = "user", RowKey = user ID
  * Files (what Blob storage held on Azure): each person's progress
    (users/<user ID>/progress.json: study log, settings, mascot...) and undo
    copies of imports next to it.
"""
import hashlib
from datetime import datetime, timedelta, timezone
from i18n import t
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import unicodedata
from contextlib import contextmanager
from functools import wraps
from pathlib import Path
from urllib.parse import quote

from itsdangerous import BadSignature, URLSafeTimedSerializer
from flask import (
    Blueprint,
    Response,
    current_app,
    g,
    jsonify,
    redirect,
    render_template,
    request,
)
import jwt

ACCOUNTS_ENABLED = os.getenv("ACCOUNTS_ENABLED", "").strip().lower() in ("1", "true", "yes")
OWNER_EMAIL = os.getenv("OWNER_EMAIL", "").strip().lower()
ALLOWED_EMAILS = {
    email.strip().lower()
    for email in re.split(r"[,;\s]+", os.getenv("ALLOWED_EMAILS", ""))
    if email.strip()
}
if OWNER_EMAIL:
    ALLOWED_EMAILS.add(OWNER_EMAIL)
# "open": anyone who can sign in through Cloudflare gets their own Tango profile.
# "invite": only OWNER_EMAIL and ALLOWED_EMAILS (everyone else sees 招待されていません).
# Missing or unknown = "invite", so nothing opens up by accident. Terraform sets it.
SIGNUP_MODE = "open" if os.getenv("ACCOUNTS_SIGNUP_MODE", "").strip().lower() == "open" else "invite"
# Local development only: pretend this email is signed in (never set on the Mac).
DEV_USER_EMAIL = os.getenv("DEV_USER_EMAIL", "").strip().lower()
# Cloudflare Access: the team's sign-in address (yourteam.cloudflareaccess.com) and
# this app's "audience" tag. Terraform sets both. Not set = Cloudflare sign-in off.
CF_ACCESS_TEAM_DOMAIN = os.getenv("CF_ACCESS_TEAM_DOMAIN", "").strip()
CF_ACCESS_AUD = os.getenv("CF_ACCESS_AUD", "").strip()
# The data folder: tango.db lives here (and an export from Azure is loaded from here).
LOCAL_STORE_DIR = Path(os.getenv("ACCOUNTS_LOCAL_DIR", Path(__file__).resolve().parent / ".accounts-local"))

DECK_COLORS = ("sakura", "peach", "sand", "cocoa")
# The four original decks keep their IDs so existing study history still matches.
LEGACY_DECKS = [
    ("main", "My vocabulary", "sakura", False, "db.json"),
    ("common", "Common", "peach", False, "common.json"),
    ("school", "School", "sand", False, "school.json"),
    ("stations", "駅名", "cocoa", True, "stations.json"),
]
LEGACY_FILENAMES = {deck_id: filename for deck_id, _, _, _, filename in LEGACY_DECKS}
MAX_IMPORT_WORDS = 5000
MAX_DECKS = 50

bp = Blueprint("accounts", __name__)
_legacy_reader = None
_lock = threading.RLock()


# --------------------------------------------------------------------------- who is signed in
# Cloudflare Access asks for the email code on /login only, then adds a signed
# token to that request. Tango checks that Cloudflare really signed it, for this
# app, and reads the email. (cloudflared in the container checks it too.)
# Everywhere else Tango reads its own 90-day login cookie (see below).

_cloudflare_keys = None


def current_user():
    """The signed-in person as {"id", "email", "given_name"}, or None.

    given_name is the name the person gave Tango for the splash ("" when none)."""
    if "tango_user" in g:
        return g.tango_user
    user = None
    if _cloudflare_sign_in_on():
        # Tango's own cookie on every page; Cloudflare's token on /login.
        email = _email_from_login_cookie() or _email_from_cloudflare()
        if email:
            user = _user_for_email(email)
    elif DEV_USER_EMAIL:
        user = {"id": "dev-" + hashlib.sha1(DEV_USER_EMAIL.encode()).hexdigest()[:16], "email": DEV_USER_EMAIL,
                "given_name": _clean_name(os.getenv("DEV_USER_GIVEN_NAME", ""))}
        # A name saved in Tango (asked on Home, changed in 設定) wins.
        row = store().get("users", "user", user["id"])
        if row and row.get("name_asked"):
            user["given_name"] = _clean_name(row.get("given_name"))
    g.tango_user = user
    return user


def _cloudflare_sign_in_on():
    # Terraform sets both values when Tango runs behind Cloudflare Access.
    return bool(CF_ACCESS_TEAM_DOMAIN and CF_ACCESS_AUD)


def _email_from_cloudflare():
    """The email in Cloudflare's sign-in token, or "" if there is no valid token."""
    global _cloudflare_keys
    token = request.headers.get("Cf-Access-Jwt-Assertion", "")
    if not token:
        return ""
    try:
        if _cloudflare_keys is None:
            # Cloudflare's public keys, which prove a token is really from Cloudflare.
            # Fetched once; the library fetches them again when Cloudflare changes them.
            _cloudflare_keys = jwt.PyJWKClient(f"https://{CF_ACCESS_TEAM_DOMAIN}/cdn-cgi/access/certs")
        key = _cloudflare_keys.get_signing_key_from_jwt(token)
        claims = jwt.decode(token, key.key, algorithms=["RS256"], audience=CF_ACCESS_AUD,
                            issuer=f"https://{CF_ACCESS_TEAM_DOMAIN}")
    except jwt.PyJWTError as exc:  # not signed by Cloudflare, for another app, too old, or keys not reachable
        current_app.logger.warning("Cloudflare sign-in token not accepted: %s", exc)
        return ""
    return str(claims.get("email") or "").strip().lower()


def _user_for_email(email):
    """The account for this email. People who used Tango on Azure keep their old
    account ID (found by their email); someone new gets an ID made from their email."""
    for row in store().query("users", "user"):
        if str(row.get("email") or "").strip().lower() == email:
            return {"id": row["RowKey"], "email": email, "given_name": _clean_name(row.get("given_name"))}
    return {"id": "cf-" + hashlib.sha1(email.encode("utf-8")).hexdigest()[:16], "email": email, "given_name": ""}


# --------------------------------------------------------------------------- staying signed in
# After Cloudflare's email code, Tango gives the browser its own login cookie,
# signed so nobody can fake or change it. It holds only the email. Each visit
# starts the 90 days again; logging out deletes it.

LOGIN_COOKIE = "tango_login"
LOGIN_DAYS = 90
_login_signer = None


def _get_login_signer():
    """The tool that signs and checks the cookie. Its secret key is made once and
    kept in tango.db, so every restart uses the same key."""
    global _login_signer
    if _login_signer is None:
        key_file = "app/login-cookie-key.txt"
        key, _ = store().blob_get(key_file)
        if key is None:
            try:
                store().blob_put(key_file, secrets.token_hex(32).encode("utf-8"), "new")
            except ConflictError:
                pass  # another request made the key at the same moment; use that one
            key, _ = store().blob_get(key_file)
        _login_signer = URLSafeTimedSerializer(key.decode("utf-8"), salt="tango-login")
    return _login_signer


def _email_from_login_cookie():
    """The email in Tango's login cookie, or "" if there is none, or it's too old, or it was changed."""
    value = request.cookies.get(LOGIN_COOKIE)
    if not value:
        return ""
    try:
        saved = _get_login_signer().loads(value, max_age=LOGIN_DAYS * 24 * 60 * 60)
    except BadSignature:  # changed by hand, signed with another key, or too old
        return ""
    except Exception:  # storage not reachable: act as signed out rather than crash
        current_app.logger.exception("Could not check the login cookie")
        return ""
    return str(saved.get("email") or "").strip().lower() if isinstance(saved, dict) else ""


def remember_login(response):
    """after_request: give (or renew) the login cookie to anyone signed in and allowed."""
    if not ACCOUNTS_ENABLED or not _cloudflare_sign_in_on():
        return response
    if request.path == "/logout":  # logging out deletes the cookie; don't put it back
        return response
    user = g.get("tango_user")
    if not user or not is_allowed(user):
        return response
    try:
        value = _get_login_signer().dumps({"email": user["email"]})
    except Exception:  # storage not reachable: skip it this time
        current_app.logger.exception("Could not make the login cookie")
        return response
    # httponly: page scripts can't read it. secure: only sent over https.
    response.set_cookie(LOGIN_COOKIE, value, max_age=LOGIN_DAYS * 24 * 60 * 60,
                        httponly=True, secure=True, samesite="Lax")
    return response


def _clean_name(value):
    # One line, no control characters, short enough for the splash.
    name = re.sub(r"[\x00-\x1f\x7f]", "", str(value or "")).strip()
    return name[:40]


def is_allowed(user):
    """May this person use Tango? Everyone in "open" mode; otherwise only invited emails."""
    if not user:
        return False
    if SIGNUP_MODE == "open":
        return True
    return bool(user["email"] and user["email"] in ALLOWED_EMAILS)


def is_owner(user):
    return bool(user and OWNER_EMAIL and user["email"] == OWNER_EMAIL)


def _safe_key(value):
    # Table keys can't hold / \ # ? or control characters.
    return re.sub(r"[/\\#?\x00-\x1f\x7f]", "_", str(value))[:200]


PUBLIC_PREFIXES = ("/static/", "/login", "/not-invited", "/api/health")
PUBLIC_PATHS = {"/sw.js", "/manifest.json", "/favicon.ico"}


def gate():
    """before_request: everything except the login page needs an allowed account."""
    if not ACCOUNTS_ENABLED:
        return None
    path = request.path
    if path in PUBLIC_PATHS or path.startswith(PUBLIC_PREFIXES):
        return None
    user = current_user()
    wants_page = request.method == "GET" and not path.startswith("/api/")
    if user is None:
        if wants_page:
            return redirect("/login?next=" + quote(request.full_path.rstrip("?"), safe="/?=&"))
        return jsonify({"error": t("auth.signIn"), "login": "/login"}), 401
    if not is_allowed(user):
        if wants_page:
            return redirect("/not-invited")
        return jsonify({"error": t("auth.notInvited")}), 403
    return None


# --------------------------------------------------------------------------- storage backends

class SqliteStore:
    """All of Tango's data in one SQLite file, tango.db, in the data folder.

    rows:  the three tables (users, decks, words), each row saved as JSON text.
    files: what Blob storage held on Azure (progress, undo copies), as text.
    The first time, it loads an export from Azure (tables.json and blobs/ in the
    same folder), then moves the export into imported/."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path = self.folder / "tango.db"
        with self._db() as db:
            # WAL lets pages read while a save is being written.
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE IF NOT EXISTS rows "
                       "(tbl TEXT, pk TEXT, rk TEXT, data TEXT, PRIMARY KEY (tbl, pk, rk))")
            db.execute("CREATE TABLE IF NOT EXISTS files (name TEXT PRIMARY KEY, data TEXT)")
        self._load_export()

    @contextmanager
    def _db(self):
        """Open tango.db, run the block, save its changes (or none if it failed), close it."""
        db = sqlite3.connect(self.path, timeout=30)
        try:
            with db:
                yield db
        finally:
            db.close()

    def _load_export(self):
        """Load an export from Azure into an empty tango.db (never into one that has data)."""
        tables_file = self.folder / "tables.json"
        blobs = self.folder / "blobs"
        if not tables_file.exists():
            return
        with self._db() as db:
            if db.execute("SELECT COUNT(*) FROM rows").fetchone()[0] > 0:
                return
        # tables.json is {table: {PartitionKey: {RowKey: row}}}.
        tables = json.loads(tables_file.read_text(encoding="utf-8"))
        for table, partitions in tables.items():
            for rows in partitions.values():
                self.upsert_many(table, rows.values())
        # blobs/ has the files under their Blob names, e.g. blobs/users/<id>/progress.json.
        if blobs.is_dir():
            for path in sorted(blobs.rglob("*")):
                if path.is_file():
                    self.blob_put(path.relative_to(blobs).as_posix(), path.read_bytes())
        # Move the export aside, so it's clear it has been loaded.
        done = self.folder / "imported"
        done.mkdir(exist_ok=True)
        tables_file.rename(done / "tables.json")
        if blobs.is_dir():
            blobs.rename(done / "blobs")

    def get(self, table, pk, rk):
        with self._db() as db:
            found = db.execute("SELECT data FROM rows WHERE tbl = ? AND pk = ? AND rk = ?",
                               (table, pk, rk)).fetchone()
        return json.loads(found[0]) if found else None

    def query(self, table, pk):
        with self._db() as db:
            found = db.execute("SELECT data FROM rows WHERE tbl = ? AND pk = ? ORDER BY rk",
                               (table, pk)).fetchall()
        return [json.loads(data) for (data,) in found]

    def upsert_many(self, table, entities):
        rows = [(table, entity["PartitionKey"], entity["RowKey"], json.dumps(dict(entity), ensure_ascii=False))
                for entity in entities]
        with _lock, self._db() as db:
            db.executemany("INSERT OR REPLACE INTO rows (tbl, pk, rk, data) VALUES (?, ?, ?, ?)", rows)

    def delete_many(self, table, pk, rks):
        with _lock, self._db() as db:
            db.executemany("DELETE FROM rows WHERE tbl = ? AND pk = ? AND rk = ?",
                           [(table, pk, rk) for rk in rks])

    @staticmethod
    def _version(text):
        # A fingerprint of a file's contents (what Azure called an "etag").
        return hashlib.sha1(text.encode("utf-8")).hexdigest()

    def blob_get(self, name):
        with self._db() as db:
            found = db.execute("SELECT data FROM files WHERE name = ?", (name,)).fetchone()
        if not found:
            return None, None
        return found[0].encode("utf-8"), self._version(found[0])

    def blob_put(self, name, raw, etag=None):
        """etag None = overwrite; "new" = only if absent; otherwise must match."""
        text = raw.decode("utf-8") if isinstance(raw, bytes) else str(raw)
        with _lock, self._db() as db:
            found = db.execute("SELECT data FROM files WHERE name = ?", (name,)).fetchone()
            if etag == "new" and found:
                raise ConflictError()
            if etag not in (None, "new") and (not found or self._version(found[0]) != etag):
                raise ConflictError()
            db.execute("INSERT OR REPLACE INTO files (name, data) VALUES (?, ?)", (name, text))
        return self._version(text)

    def blob_delete(self, name):
        with _lock, self._db() as db:
            db.execute("DELETE FROM files WHERE name = ?", (name,))

    def check(self):
        with self._db() as db:
            db.execute("SELECT COUNT(*) FROM rows").fetchone()
        return "SQLite (tango.db)"


class ConflictError(Exception):
    """Somebody else changed (or created) the file first."""


_store = None


def store():
    """Where data lives: tango.db in the data folder (opened once, on first use)."""
    global _store
    with _lock:
        if _store is None:
            _store = SqliteStore(LOCAL_STORE_DIR)
    return _store


# --------------------------------------------------------------------------- when a word was added

# Cards only remember the day they were added since 2026-12-31 (in "added"). For the
# owner's older words the day comes from the history of db.json, saved in this file.
OLD_DATES_FILE = Path(__file__).parent / "added_dates.json"
OLD_DATES = json.loads(OLD_DATES_FILE.read_text(encoding="utf-8")) if OLD_DATES_FILE.exists() else {}
# Words too new for that history, but older than "added": only the month is known.
OLD_MONTH = "2026-12"


def today():
    """Today's date in Japan, such as "2026-12-31"."""
    return datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")


def added_date(user, deck_id, entry):
    """The day (or only the month) a card was added, or None if nobody knows."""
    if entry.get("added"):
        return str(entry["added"])
    if is_owner(user) and deck_id == "main":
        return OLD_DATES.get(normalize_word(entry.get("word")), OLD_MONTH)
    return None


def keep_date(user, deck_id, entry):
    """Write an older card's date on the card itself, before it is moved or renamed."""
    date = added_date(user, deck_id, entry)
    if date:
        entry["added"] = date


# --------------------------------------------------------------------------- decks and words

def normalize_word(word):
    """Compare words the way a person would: ignore full-/half-width
    differences and spaces, e.g. "ＡＩ 技術" matches "AI技術"."""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(word or "")))


def word_key(word):
    """A short, fixed-length ID for a word (used as its row ID in the table)."""
    return hashlib.sha1(normalize_word(word).encode("utf-8")).hexdigest()[:32]


def _words_pk(user_id, deck_id):
    return f"{user_id}_{deck_id}"


def _deck_out(entity, count=None):
    """A deck as the pages see it."""
    deck = {
        "id": entity["RowKey"],
        "name": entity.get("name", ""),
        "color": entity.get("color", "sakura"),
        "lineMode": bool(entity.get("lineMode")),
        "order": int(entity.get("order", 0)),
    }
    if count is not None:
        deck["count"] = count
    return deck


def list_decks(user_id, with_counts=False):
    """This person's decks, in their order."""
    rows = sorted(store().query("decks", user_id), key=lambda row: (int(row.get("order", 0)), row.get("created", 0)))
    decks = []
    for row in rows:
        count = int(row.get("count", 0)) if with_counts else None
        decks.append(_deck_out(row, count))
    return decks


def get_deck(user_id, deck_id):
    return store().get("decks", user_id, _safe_key(deck_id))


def list_words(user_id, deck_id):
    """Every word in a deck, in order. Each row keeps the whole card as JSON in "data"."""
    rows = store().query("words", _words_pk(user_id, deck_id))
    rows.sort(key=lambda row: int(row.get("pos", 0)))
    words = []
    for row in rows:
        try:
            words.append(json.loads(row["data"]))
        except (KeyError, ValueError):
            continue
    return words


def _word_entity(user_id, deck_id, entry, pos):
    return {
        "PartitionKey": _words_pk(user_id, deck_id),
        "RowKey": word_key(entry["word"]),
        "word": entry["word"],
        "pos": pos,
        "data": json.dumps(entry, ensure_ascii=False),
    }


def _set_deck_count(user_id, deck_id, count):
    deck = get_deck(user_id, deck_id)
    if deck is not None:
        deck["count"] = count
        store().upsert_many("decks", [deck])


def write_deck_words(user_id, deck_id, words):
    """Make the deck hold exactly these words, in this order."""
    pk = _words_pk(user_id, deck_id)
    existing = {row["RowKey"] for row in store().query("words", pk)}
    entities = [_word_entity(user_id, deck_id, entry, pos) for pos, entry in enumerate(words)]
    store().upsert_many("words", entities)
    stale = existing - {entity["RowKey"] for entity in entities}
    if stale:
        store().delete_many("words", pk, stale)
    _set_deck_count(user_id, deck_id, len(words))


def create_deck(user_id, name, color="sakura", line_mode=False, deck_id=None, order=None):
    """A new, empty deck, placed last unless an order is given."""
    decks = store().query("decks", user_id)
    if len(decks) >= MAX_DECKS:
        raise ValueError(t("deck.max", n=MAX_DECKS))
    deck_id = _safe_key(deck_id or "d" + secrets.token_hex(4))
    entity = {
        "PartitionKey": user_id,
        "RowKey": deck_id,
        "name": name.strip()[:40] or t("deck.new"),
        "color": color if color in DECK_COLORS else "sakura",
        "lineMode": bool(line_mode),
        "order": order if order is not None else (max([int(d.get("order", 0)) for d in decks] or [-1]) + 1),
        "created": int(time.time()),
        "count": 0,
    }
    store().upsert_many("decks", [entity])
    return entity


def delete_deck(user_id, deck_id):
    """Remove a deck, its words and its undo copy."""
    pk = _words_pk(user_id, deck_id)
    rks = [row["RowKey"] for row in store().query("words", pk)]
    if rks:
        store().delete_many("words", pk, rks)
    store().delete_many("decks", user_id, [deck_id])
    store().blob_delete(f"users/{user_id}/undo/{deck_id}.json")


def find_word_in_decks(user_id, word, decks=None):
    """(deck, card) of the first deck holding this word, or (None, None)."""
    target = normalize_word(word)
    for deck in decks or list_decks(user_id):
        row = store().get("words", _words_pk(user_id, deck["id"]), word_key(word))
        if row and normalize_word(row.get("word")) == target:
            return deck, json.loads(row["data"])
    return None, None


def add_word(user_id, deck_id, entry):
    """Put one new card into a deck, in reading order."""
    words = list_words(user_id, deck_id)
    words.append(entry)
    # Same order as the old db.json: by reading, then word.
    words.sort(key=lambda item: (str(item.get("reading", "")), str(item.get("word", ""))))
    pos = words.index(entry)
    # Only the new word and the ones after it move; write just those.
    store().upsert_many("words", [_word_entity(user_id, deck_id, item, i) for i, item in enumerate(words) if i >= pos])
    _set_deck_count(user_id, deck_id, len(words))


# --------------------------------------------------------------------------- first sign-in

def ensure_user(user):
    """First visit: record the person and give them decks. Returns the user row."""
    with _lock:
        row = store().get("users", "user", user["id"])
        if row is None:
            row = {"PartitionKey": "user", "RowKey": user["id"], "email": user["email"], "joined": int(time.time())}
        row["email"] = user["email"]
        row["seen"] = int(time.time())
        if not row.get("setup"):
            if not store().query("decks", user["id"]):
                if is_owner(user) and _legacy_reader is not None:
                    _copy_legacy_decks(user["id"])
                else:
                    create_deck(user["id"], "My vocabulary", "sakura", deck_id="main", order=0)
            row["setup"] = True
        store().upsert_many("users", [row])
        return row


def _copy_legacy_decks(user_id):
    """The owner's first sign-in: bring db.json, common.json, school.json and stations.json over."""
    for order, (deck_id, name, color, line_mode, _) in enumerate(LEGACY_DECKS):
        try:
            words = _legacy_reader(deck_id)
        except Exception:  # A missing file shouldn't stop the others.
            words = None
        if words is None and deck_id != "main":
            continue
        create_deck(user_id, name, color, line_mode, deck_id=deck_id, order=order)
        clean, _ = validate_words(words or [])
        if clean:
            write_deck_words(user_id, deck_id, clean)


# --------------------------------------------------------------------------- import / export

def validate_words(raw):
    """Check an imported list. Returns (clean words, problems)."""
    problems = []
    if not isinstance(raw, list):
        return [], [t("json.mustList")]
    if len(raw) > MAX_IMPORT_WORDS:
        return [], [t("json.tooMany", max=MAX_IMPORT_WORDS, n=len(raw))]
    clean, seen = [], {}
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            problems.append(t("json.notEntry", i=index))
            continue
        entry = {key: (value.strip() if isinstance(value, str) else value) for key, value in item.items()}
        missing = [field for field in ("word", "reading", "meaning") if not str(entry.get(field) or "").strip()]
        if missing:
            label = entry.get("word") or ""
            problems.append(t("json.missing", i=index, label=(f" ({label})" if label else ""), fields=", ".join(missing)))
            continue
        key = normalize_word(entry["word"])
        if key in seen:
            problems.append(t("json.duplicate", i=index, word=entry['word'], other=seen[key]))
            continue
        seen[key] = index
        clean.append(entry)
    return clean, problems


def diff_words(current, incoming):
    """What an import would do: which words change, which are new, which would go."""
    current_by_key = {normalize_word(item.get("word")): item for item in current}
    incoming_keys = set()
    changed, added, unchanged = [], [], 0
    for item in incoming:
        key = normalize_word(item["word"])
        incoming_keys.add(key)
        before = current_by_key.get(key)
        if before is None:
            added.append(item)
        elif {**before, "added": None} != {**item, "added": None}:
            changed.append({"before": before, "after": item})
        else:
            unchanged += 1
    missing = [item for key, item in current_by_key.items() if key not in incoming_keys]
    return {"changed": changed, "added": added, "missing": missing, "unchanged": unchanged}


def export_filename(deck_row):
    """The file name for a deck's export, e.g. "My deck.json"."""
    if deck_row["RowKey"] in LEGACY_FILENAMES:
        return LEGACY_FILENAMES[deck_row["RowKey"]]
    name = re.sub(r'[\\/:*?"<>|]+', "", deck_row.get("name", "deck")).strip() or "deck"
    return f"{name}.json"


# --------------------------------------------------------------------------- routes

def login_required(view):
    """Put @login_required on an API route: it then only runs for a signed-in,
    allowed person, and gets that person as its first argument."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not ACCOUNTS_ENABLED:
            return jsonify({"error": "Accounts are not turned on."}), 404
        user = current_user()
        if user is None:
            return jsonify({"error": t("auth.signIn")}), 401
        if not is_allowed(user):
            return jsonify({"error": t("auth.notInvited")}), 403
        ensure_user(user)
        return view(user, *args, **kwargs)
    return wrapper


def _deck_or_404(user, deck_id):
    """(deck row, None), or (None, a "deck not found" answer to send back)."""
    row = get_deck(user["id"], deck_id)
    if row is None:
        return None, (jsonify({"error": t("err.deckNotFound")}), 404)
    return row, None


@bp.route("/login")
def login_page():
    if ACCOUNTS_ENABLED and current_user() and is_allowed(current_user()):
        return redirect(_safe_next(request.args.get("next")))
    # Cloudflare shows its email-code page in front of /login, so the button only
    # has to open this page again. (Reached when sign-in didn't work.)
    next_path = _safe_next(request.args.get("next"))
    return render_template("login.html", login_url=next_path)


@bp.route("/deck/<deck_id>")
def deck_page(deck_id):
    """Every card in one deck, to search and edit (accounts only; the gate handles sign-in)."""
    if not ACCOUNTS_ENABLED:
        return redirect("/")
    user = current_user()
    ensure_user(user)
    if get_deck(user["id"], deck_id) is None:
        return redirect("/")
    return render_template("deck.html")


@bp.route("/not-invited")
def not_invited_page():
    user = current_user() if ACCOUNTS_ENABLED else None
    return render_template("not_invited.html", email=(user or {}).get("email", ""))


@bp.route("/logout")
def logout():
    # Delete Tango's login cookie and sign out of Cloudflare, so the next
    # sign-in asks for a new email code.
    response = redirect("/cdn-cgi/access/logout" if _cloudflare_sign_in_on() else "/login")
    response.delete_cookie(LOGIN_COOKIE)
    return response


def _safe_next(value):
    """Only allow going back to a page on this site after signing in."""
    value = str(value or "/")
    return value if value.startswith("/") and not value.startswith("//") else "/"


@bp.route("/api/me")
def api_me():
    """Who am I, and which decks do I have? Each page asks this first."""
    if not ACCOUNTS_ENABLED:
        return jsonify({"accounts": False})
    user = current_user()
    if user is None:
        return jsonify({"accounts": True, "signedIn": False}), 401
    if not is_allowed(user):
        return jsonify({"accounts": True, "signedIn": True, "allowed": False, "email": user["email"]}), 403
    row = ensure_user(user)
    return jsonify({
        "accounts": True,
        "signedIn": True,
        "allowed": True,
        "id": user["id"],
        "email": user["email"],
        "givenName": user.get("given_name", ""),
        # Home asks once what to call you (unless you already have a name).
        "askName": not row.get("name_asked") and not user.get("given_name"),
        "owner": is_owner(user),
        "decks": list_decks(user["id"], with_counts=True),
    })


@bp.route("/api/me/name", methods=["POST"])
@login_required
def api_me_name(user):
    """Save the name the splash greets you with ("" = no name, as after スキップ)."""
    name = _clean_name((request.get_json(silent=True) or {}).get("name"))
    with _lock:
        row = ensure_user(user)
        row["given_name"] = name
        row["name_asked"] = True   # don't ask on Home again
        store().upsert_many("users", [row])
    user["given_name"] = name
    return jsonify({"givenName": name})


@bp.route("/api/health/accounts")
def api_health_accounts():
    """Setup check: are accounts on, and can Tango reach its storage?"""
    report = {"accounts": ACCOUNTS_ENABLED, "owner_set": bool(OWNER_EMAIL), "signup_mode": SIGNUP_MODE,
              "allowed_emails": len(ALLOWED_EMAILS),
              "sign_in": _cloudflare_sign_in_on()}
    try:
        report["storage"] = store().check()
        report["storage_ok"] = True
    except Exception as exc:  # Show the kind of problem, not secrets.
        report["storage_ok"] = False
        report["storage_error"] = type(exc).__name__ + ": " + str(exc)[:300]
    return jsonify(report)


@bp.route("/api/health/whoami")
def api_health_whoami():
    """Setup check: who Cloudflare's sign-in says you are."""
    if not _cloudflare_sign_in_on():
        return jsonify({"sign_in": False})
    user = current_user()
    return jsonify({
        "sign_in": True,
        "token_sent": bool(request.headers.get("Cf-Access-Jwt-Assertion")),
        "signed_in": user is not None,
        "email": (user or {}).get("email", ""),
        "allowed": is_allowed(user),
    })


@bp.route("/api/decks", methods=["GET"])
@login_required
def api_decks(user):
    return jsonify(list_decks(user["id"], with_counts=True))


@bp.route("/api/decks", methods=["POST"])
@login_required
def api_create_deck(user):
    data = request.get_json(silent=True) or {}
    name = str(data.get("name") or "").strip()
    if not name:
        return jsonify({"error": t("deck.needName")}), 400
    words = data.get("words")
    clean = []
    if words is not None:
        clean, problems = validate_words(words)
        if problems:
            return jsonify({"error": t("json.problems"), "problems": problems[:50]}), 400
    try:
        row = create_deck(user["id"], name, data.get("color") or "sakura", bool(data.get("lineMode")))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    if clean:
        for item in clean:
            item.setdefault("added", today())
        write_deck_words(user["id"], row["RowKey"], clean)
    return jsonify(_deck_out(get_deck(user["id"], row["RowKey"]), len(clean))), 201


@bp.route("/api/decks/<deck_id>", methods=["PATCH"])
@login_required
def api_update_deck(user, deck_id):
    row, error = _deck_or_404(user, deck_id)
    if error:
        return error
    data = request.get_json(silent=True) or {}
    if "name" in data:
        name = str(data["name"]).strip()[:40]
        if not name:
            return jsonify({"error": t("deck.needName")}), 400
        row["name"] = name
    if "color" in data and data["color"] in DECK_COLORS:
        row["color"] = data["color"]
    if "lineMode" in data:
        row["lineMode"] = bool(data["lineMode"])
    store().upsert_many("decks", [row])
    return jsonify(_deck_out(row, int(row.get("count", 0))))


@bp.route("/api/decks/<deck_id>", methods=["DELETE"])
@login_required
def api_delete_deck(user, deck_id):
    row, error = _deck_or_404(user, deck_id)
    if error:
        return error
    delete_deck(user["id"], row["RowKey"])
    return jsonify({"deleted": row["RowKey"]})


@bp.route("/api/decks/<deck_id>/export")
@login_required
def api_export_deck(user, deck_id):
    row, error = _deck_or_404(user, deck_id)
    if error:
        return error
    body = json.dumps(list_words(user["id"], row["RowKey"]), ensure_ascii=False, indent=2) + "\n"
    filename = export_filename(row)
    return Response(
        body,
        mimetype="application/json",
        headers={"Content-Disposition": f"attachment; filename=\"deck.json\"; filename*=UTF-8''{quote(filename)}"},
    )


@bp.route("/api/decks/<deck_id>/import/preview", methods=["POST"])
@login_required
def api_import_preview(user, deck_id):
    row, error = _deck_or_404(user, deck_id)
    if error:
        return error
    data = request.get_json(silent=True) or {}
    clean, problems = validate_words(data.get("words"))
    if problems:
        return jsonify({"error": t("json.problems") + " " + t("json.nothingChanged"), "problems": problems[:50],
                        "more": max(0, len(problems) - 50)}), 400
    return jsonify(diff_words(list_words(user["id"], row["RowKey"]), clean))


@bp.route("/api/decks/<deck_id>/import/apply", methods=["POST"])
@login_required
def api_import_apply(user, deck_id):
    row, error = _deck_or_404(user, deck_id)
    if error:
        return error
    data = request.get_json(silent=True) or {}
    clean, problems = validate_words(data.get("words"))
    if problems:
        return jsonify({"error": t("json.problems"), "problems": problems[:50]}), 400
    remove = {normalize_word(word) for word in data.get("remove") or []}
    current = list_words(user["id"], row["RowKey"])
    # Keep a copy for 元に戻す before changing anything.
    store().blob_put(f"users/{user['id']}/undo/{row['RowKey']}.json",
                     json.dumps({"saved": int(time.time()), "words": current}, ensure_ascii=False).encode("utf-8"))
    incoming_keys = {normalize_word(item["word"]) for item in clean}
    kept = [item for item in current
            if normalize_word(item.get("word")) not in incoming_keys and normalize_word(item.get("word")) not in remove]
    # Cards that were already here keep their date; new ones are from today.
    before_by_key = {normalize_word(item.get("word")): item for item in current}
    for item in clean:
        before = before_by_key.get(normalize_word(item["word"]))
        if before is None:
            item.setdefault("added", today())
        elif before.get("added"):
            item["added"] = before["added"]
    final = clean + kept
    write_deck_words(user["id"], row["RowKey"], final)
    return jsonify({"count": len(final), "undo": True})


@bp.route("/api/decks/<deck_id>/import/undo", methods=["POST"])
@login_required
def api_import_undo(user, deck_id):
    row, error = _deck_or_404(user, deck_id)
    if error:
        return error
    name = f"users/{user['id']}/undo/{row['RowKey']}.json"
    raw, _ = store().blob_get(name)
    if raw is None:
        return jsonify({"error": t("import.nothingToUndo")}), 404
    words = json.loads(raw.decode("utf-8")).get("words", [])
    write_deck_words(user["id"], row["RowKey"], words)
    store().blob_delete(name)
    return jsonify({"count": len(words)})


# --------------------------------------------------------------------------- editing single words

WORD_FIELDS = ("word", "reading", "meaning", "example", "translation")


def _word_rows(user_id, deck_id):
    rows = store().query("words", _words_pk(user_id, deck_id))
    rows.sort(key=lambda row: int(row.get("pos", 0)))
    return rows


def _row_entry(row):
    try:
        return json.loads(row["data"])
    except (KeyError, ValueError):
        return None


def _recount(user_id, deck_id):
    _set_deck_count(user_id, deck_id, len(store().query("words", _words_pk(user_id, deck_id))))


def _clean_entry(data, base=None):
    """The edited card: the five fields from the form, any other keys kept from before."""
    entry = dict(base or {})
    for field in WORD_FIELDS:
        if field in data:
            value = str(data.get(field) or "").strip()
            if value:
                entry[field] = value[:2000]
            else:
                entry.pop(field, None)
    missing = [field for field in ("word", "reading", "meaning") if not entry.get(field)]
    return entry, missing


def _taken_elsewhere(user_id, word, skip=None):
    """Another card (in any deck) already uses this word. skip = (deck_id, word_id) of the card itself."""
    for deck in list_decks(user_id):
        row = store().get("words", _words_pk(user_id, deck["id"]), word_key(word))
        if row and (deck["id"], row["RowKey"]) != skip:
            return deck
    return None


@bp.route("/api/decks/<deck_id>/words", methods=["GET"])
@login_required
def api_deck_words(user, deck_id):
    row, error = _deck_or_404(user, deck_id)
    if error:
        return error
    words = []
    for word_row in _word_rows(user["id"], row["RowKey"]):
        entry = _row_entry(word_row)
        if entry:
            words.append(dict(entry, id=word_row["RowKey"]))
    return jsonify({"deck": _deck_out(row, len(words)), "words": words})


@bp.route("/api/decks/<deck_id>/words", methods=["POST"])
@login_required
def api_add_deck_word(user, deck_id):
    """Put a card back (undo a delete) or add one."""
    row, error = _deck_or_404(user, deck_id)
    if error:
        return error
    sent = (request.get_json(silent=True) or {}).get("entry") or {}
    entry, missing = _clean_entry(sent)
    if re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", str(sent.get("added", ""))):
        entry["added"] = sent["added"]
    if missing:
        return jsonify({"error": t("edit.required")}), 400
    # Only this deck: other decks may already share a word (older lists did).
    if store().get("words", _words_pk(user["id"], row["RowKey"]), word_key(entry["word"])):
        return jsonify({"error": t("edit.duplicate", word=entry["word"], deck=row.get("name", ""))}), 409
    add_word(user["id"], row["RowKey"], entry)
    return jsonify({"id": word_key(entry["word"]), "entry": entry}), 201


@bp.route("/api/decks/<deck_id>/words/<word_id>", methods=["PUT"])
@login_required
def api_update_deck_word(user, deck_id, word_id):
    row, error = _deck_or_404(user, deck_id)
    if error:
        return error
    pk = _words_pk(user["id"], row["RowKey"])
    old = store().get("words", pk, _safe_key(word_id))
    if old is None:
        return jsonify({"error": t("edit.notFound")}), 404
    before = _row_entry(old) or {}
    entry, missing = _clean_entry(request.get_json(silent=True) or {}, base=before)
    if missing:
        return jsonify({"error": t("edit.required")}), 400
    new_id = word_key(entry["word"])
    if new_id != old["RowKey"]:
        # A renamed card keeps the date of its old name.
        date = added_date(user, row["RowKey"], before)
        if date:
            entry["added"] = date
        other = _taken_elsewhere(user["id"], entry["word"], skip=(row["RowKey"], old["RowKey"]))
        if other:
            return jsonify({"error": t("edit.duplicate", word=entry["word"], deck=other["name"])}), 409
    store().upsert_many("words", [_word_entity(user["id"], row["RowKey"], entry, int(old.get("pos", 0)))])
    if new_id != old["RowKey"]:
        store().delete_many("words", pk, [old["RowKey"]])
    return jsonify({"id": new_id, "entry": entry, "before": before})


@bp.route("/api/decks/<deck_id>/words/<word_id>", methods=["DELETE"])
@login_required
def api_delete_deck_word(user, deck_id, word_id):
    row, error = _deck_or_404(user, deck_id)
    if error:
        return error
    pk = _words_pk(user["id"], row["RowKey"])
    old = store().get("words", pk, _safe_key(word_id))
    if old is None:
        return jsonify({"error": t("edit.notFound")}), 404
    store().delete_many("words", pk, [old["RowKey"]])
    _recount(user["id"], row["RowKey"])
    return jsonify({"entry": _row_entry(old)})


@bp.route("/api/decks/<deck_id>/words/<word_id>/move", methods=["POST"])
@login_required
def api_move_deck_word(user, deck_id, word_id):
    row, error = _deck_or_404(user, deck_id)
    if error:
        return error
    target_id = str((request.get_json(silent=True) or {}).get("to") or "")
    target = get_deck(user["id"], target_id)
    if target is None or target["RowKey"] == row["RowKey"]:
        return jsonify({"error": t("err.deckNotFound")}), 404
    pk = _words_pk(user["id"], row["RowKey"])
    old = store().get("words", pk, _safe_key(word_id))
    if old is None:
        return jsonify({"error": t("edit.notFound")}), 404
    entry = _row_entry(old)
    if store().get("words", _words_pk(user["id"], target["RowKey"]), old["RowKey"]):
        return jsonify({"error": t("edit.duplicate", word=entry["word"], deck=target.get("name", ""))}), 409
    keep_date(user, row["RowKey"], entry)
    add_word(user["id"], target["RowKey"], entry)
    store().delete_many("words", pk, [old["RowKey"]])
    _recount(user["id"], row["RowKey"])
    return jsonify({"entry": entry, "to": _deck_out(target)})


@bp.route("/api/recent")
@login_required
def api_recent(user):
    """Every word with a known date, from all decks, newest first (for 最近の単語)."""
    words = []
    for deck in list_decks(user["id"]):
        for entry in list_words(user["id"], deck["id"]):
            date = added_date(user, deck["id"], entry)
            if date:
                words.append(dict(entry, added=date, deck=deck["name"]))
    words.sort(key=lambda item: item["added"], reverse=True)
    return jsonify({"words": words})


# Progress (study log, settings, mascot) is one JSON file per person. The "etag" is
# its version: a save only goes through if nobody saved a newer one in between.

@bp.route("/api/progress", methods=["GET"])
@login_required
def api_get_progress(user):
    raw, etag = store().blob_get(f"users/{user['id']}/progress.json")
    if raw is None:
        return jsonify({"data": None, "etag": None})
    return jsonify({"data": json.loads(raw.decode("utf-8")), "etag": etag})


@bp.route("/api/progress", methods=["PUT"])
@login_required
def api_put_progress(user):
    data = request.get_json(silent=True) or {}
    payload = data.get("data")
    if not isinstance(payload, dict):
        return jsonify({"error": "data is required."}), 400
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if len(raw) > 8 * 1024 * 1024:
        return jsonify({"error": t("sync.tooBig")}), 413
    try:
        etag = store().blob_put(f"users/{user['id']}/progress.json", raw, data.get("etag") or "new")
    except ConflictError:
        return jsonify({"error": "conflict"}), 412
    return jsonify({"etag": etag})


@bp.route("/api/account", methods=["DELETE"])
@login_required
def api_delete_account(user):
    """Delete everything this person has. They must type 削除 (or DELETE) to confirm."""
    data = request.get_json(silent=True) or {}
    if data.get("confirm") not in ("削除", "DELETE"):
        return jsonify({"error": t("settings.confirmWrong")}), 400
    for deck in list_decks(user["id"]):
        delete_deck(user["id"], deck["id"])
    store().blob_delete(f"users/{user['id']}/progress.json")
    store().delete_many("users", "user", [user["id"]])
    import reminders   # here, because reminders.py itself needs this file first
    reminders.forget_user(user["id"])
    return jsonify({"deleted": True, "logout": "/logout"})


def init_app(app, legacy_reader):
    """Called once by app.py: add these routes and the sign-in check."""
    global _legacy_reader
    _legacy_reader = legacy_reader
    app.register_blueprint(bp)
    app.before_request(gate)
    app.after_request(remember_login)

    # Every page template can use accounts_enabled and given_name (for the splash greeting).
    @app.context_processor
    def accounts_context():
        given_name = ""
        if ACCOUNTS_ENABLED:
            user = current_user()
            if user and is_allowed(user):
                given_name = user.get("given_name", "")
        return {"accounts_enabled": ACCOUNTS_ENABLED, "given_name": given_name}
