"""The daily reminder: a notification at the time you picked in 設定.

How it works:
  1. In 設定 you pick a time. The phone (or Mac) gives Tango an address at Apple, Google,
     Mozilla or Microsoft where notifications for this device can be sent. Tango keeps it in tango.db.
  2. One small timer in the server looks every minute whose time it is. If you haven't
     studied yet today, it sends a short message to that address.
  3. static/sw.js on the device shows it, and puts today's number of cards on the app's icon.

The message is locked with the device's own key, so Apple and the others can't read it.
"""

import base64
import hashlib
import json
import logging
import os
import struct
import threading
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

import jwt
import requests
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from flask import Blueprint, jsonify, request

import accounts
from i18n import STRINGS

bp = Blueprint("reminders", __name__)
log = logging.getLogger("tango.reminders")

TABLE = "reminders"           # one row per device in tango.db
KEY_FILE = "app/push-key.pem"  # Tango's own key, made once, also in tango.db
LATE_MINUTES = 180            # the Mac was asleep: still send up to 3 hours late, then skip the day
# Notifications are only ever sent to these companies' servers.
PUSH_HOSTS = ("push.apple.com", "fcm.googleapis.com", "push.services.mozilla.com", "notify.windows.com")


# --------------------------------------------------------------------------- small helpers

def to_text(data):
    """Bytes as the short text used on the web (base64url, without = at the end)."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def to_bytes(text):
    """The other way round."""
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def public_bytes(key):
    """The public half of a key, as 65 bytes."""
    return key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)


def is_push_address(address):
    """Is this really an address of one of the notification services?"""
    parts = urlsplit(str(address))
    host = parts.hostname or ""
    return parts.scheme == "https" and any(host == known or host.endswith("." + known) for known in PUSH_HOSTS)


_key = None


def tango_key():
    """Tango's own key: it proves to Apple and the others that a message comes from Tango."""
    global _key
    if _key is None:
        saved, _ = accounts.store().blob_get(KEY_FILE)
        if saved is None:
            new_key = ec.generate_private_key(ec.SECP256R1())
            pem = new_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
            try:
                accounts.store().blob_put(KEY_FILE, pem, "new")
            except accounts.ConflictError:
                pass  # another request made the key at the same moment; use that one
            saved, _ = accounts.store().blob_get(KEY_FILE)
        _key = serialization.load_pem_private_key(saved, password=None)
    return _key


# --------------------------------------------------------------------------- sending one message

def derive(secret, salt, info, length):
    """Make a new key out of a shared secret (the standard "HKDF" recipe)."""
    return HKDF(algorithm=hashes.SHA256(), length=length, salt=salt, info=info).derive(secret)


def lock_message(text, device_key, device_secret, one_time_key=None, salt=None):
    """Lock a message so only this device can read it (the web standard RFC 8291)."""
    one_time_key = one_time_key or ec.generate_private_key(ec.SECP256R1())
    salt = salt or os.urandom(16)
    ours = public_bytes(one_time_key)
    theirs = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), device_key)
    shared = one_time_key.exchange(ec.ECDH(), theirs)
    secret = derive(shared, device_secret, b"WebPush: info\0" + device_key + ours, 32)
    key = derive(secret, salt, b"Content-Encoding: aes128gcm\0", 16)
    nonce = derive(secret, salt, b"Content-Encoding: nonce\0", 12)
    locked = AESGCM(key).encrypt(nonce, text + b"\x02", None)
    return salt + struct.pack("!IB", 4096, len(ours)) + ours + locked


def send(row):
    """Send today's reminder to one device. Returns the answer's status code."""
    words = STRINGS.get(row["lang"], STRINGS["en"])
    # This shape is also understood by newer iPhones without any script ("declarative web push").
    # mutable: static/sw.js may swap in a better text, with today's number of cards.
    message = {"web_push": 8030, "mutable": True, "notification": {
        "title": words["reminder.title"], "body": words["reminder.body"], "lang": row["lang"], "navigate": row["site"] + "/"}}
    address = urlsplit(row["endpoint"])
    pass_card = jwt.encode({"aud": f"{address.scheme}://{address.netloc}", "exp": int(time.time()) + 12 * 3600, "sub": row["site"]},
                           tango_key(), algorithm="ES256")
    answer = requests.post(
        row["endpoint"],
        data=lock_message(json.dumps(message, ensure_ascii=False).encode("utf-8"), to_bytes(row["p256dh"]), to_bytes(row["auth"])),
        headers={"Authorization": f"vapid t={pass_card}, k={to_text(public_bytes(tango_key()))}",
                 "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream",
                 "TTL": str(LATE_MINUTES * 60), "Urgency": "normal"},
        timeout=20, allow_redirects=False)
    return answer.status_code


# --------------------------------------------------------------------------- the timer

def studied_today(user_id, midnight):
    """Has this person answered a card since midnight (on any device)?"""
    raw, _ = accounts.store().blob_get(f"users/{user_id}/progress.json")
    answers = ((json.loads(raw).get("log") or {}).get("answers") or []) if raw else []
    return any(answer[0] >= midnight.timestamp() * 1000 for answer in answers[-50:])


def is_due(row, now):
    """Is it this device's time, and has today's reminder not been handled yet?"""
    here = now.astimezone(timezone(timedelta(minutes=row["offset"])))   # the clock where the device is
    late = here.hour * 60 + here.minute - row["minute"]
    return 0 <= late < LATE_MINUTES and row.get("sent") != here.date().isoformat()


def send_due(now=None):
    """Look at every device once and send the reminders whose time it is."""
    now = now or datetime.now(timezone.utc)
    for row in accounts.store().query(TABLE, "all"):
        if not is_due(row, now):
            continue
        here = now.astimezone(timezone(timedelta(minutes=row["offset"])))
        midnight = here.replace(hour=0, minute=0, second=0, microsecond=0)
        # Note the day first: if something goes wrong, there's no second try every minute.
        row["sent"] = here.date().isoformat()
        accounts.store().upsert_many(TABLE, [row])
        if studied_today(row["user"], midnight):
            continue
        try:
            status = send(row)
        except requests.RequestException as error:
            log.warning("Reminder not sent: %s", type(error).__name__)
            continue
        if status in (404, 410):   # Tango was removed from that device, or notifications were turned off
            accounts.store().delete_many(TABLE, "all", [row["RowKey"]])
        elif status >= 300:
            log.warning("Reminder not accepted: %s", status)


def timer():
    """Runs all the time in the background: one look every minute."""
    while True:
        time.sleep(60)
        try:
            send_due()
        except Exception:  # never let one bad minute stop the timer
            log.exception("The reminder timer had a problem")


# --------------------------------------------------------------------------- what 設定 asks for

def row_name(endpoint):
    """The name of a device's row: a fingerprint of its address."""
    return hashlib.sha256(endpoint.encode("utf-8")).hexdigest()


@bp.route("/api/reminder/key")
@accounts.login_required
def api_reminder_key(user):
    """The public half of Tango's key; the device needs it to accept Tango's messages."""
    return jsonify({"key": to_text(public_bytes(tango_key()))})


@bp.route("/api/reminder", methods=["PUT"])
@accounts.login_required
def api_save_reminder(user):
    """Turn the reminder on for this device, or change its time."""
    data = request.get_json(silent=True) or {}
    try:
        endpoint = str(data["endpoint"])
        device_key, secret = str(data["p256dh"]), str(data["auth"])
        minute, offset = int(data["minute"]), int(data["offset"])
        # Try the key now, so a broken one is refused here and not every morning.
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), to_bytes(device_key))
        fits = len(endpoint) < 2000 and len(to_bytes(secret)) == 16 and 0 <= minute < 1440 and -840 <= offset <= 840
    except (KeyError, TypeError, ValueError):
        fits = False
    if not fits or not is_push_address(endpoint):
        return jsonify({"error": "bad reminder"}), 400
    name = row_name(endpoint)
    before = accounts.store().get(TABLE, "all", name) or {}
    row = {"PartitionKey": "all", "RowKey": name, "user": user["id"], "endpoint": endpoint, "p256dh": device_key, "auth": secret,
           "minute": minute, "offset": offset, "lang": "ja" if data.get("lang") == "ja" else "en", "site": "https://" + request.host}
    # Same time as before: remember that today's reminder has already gone out.
    if before.get("minute") == minute and before.get("sent"):
        row["sent"] = before["sent"]
    accounts.store().upsert_many(TABLE, [row])
    return jsonify({"saved": True})


@bp.route("/api/reminder", methods=["DELETE"])
@accounts.login_required
def api_delete_reminder(user):
    """Turn the reminder off for this device."""
    data = request.get_json(silent=True) or {}
    name = row_name(str(data.get("endpoint", "")))
    row = accounts.store().get(TABLE, "all", name)
    if row and row["user"] == user["id"]:
        accounts.store().delete_many(TABLE, "all", [name])
    return jsonify({"deleted": True})


def forget_user(user_id):
    """Their account was deleted: forget all their devices."""
    rows = [row["RowKey"] for row in accounts.store().query(TABLE, "all") if row["user"] == user_id]
    accounts.store().delete_many(TABLE, "all", rows)


def init_app(app):
    """Called once by app.py: add these addresses and start the timer."""
    app.register_blueprint(bp)
    threading.Thread(target=timer, name="reminders", daemon=True).start()
