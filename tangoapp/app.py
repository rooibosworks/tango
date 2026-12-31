"""Tango's web server (Flask).

It sends the pages to the phone and answers the pages' questions ("/api/...").
The sections below, in order:

  1. Settings
  2. Files the browser asks for by name (favicon, service worker)
  3. Session counter            (only when accounts are off)
  4. Decks from GitHub or files (only when accounts are off)
  5. Accounts and pages
  6. Vocabulary: load, check, save
  7. Background AI jobs         (AI is slow, so pages ask "done yet?" every second)
  8. AI: new cards, alternatives, example sentences, explanations
  9. Jisho and search
 10. ニュース (NHK headlines)
 11. Health check

With accounts on (ACCOUNTS_ENABLED=true, as on the Mac), decks and progress belong
to each person and live in accounts.py. With accounts off, Tango is the original
one-person app: decks come from GitHub or local JSON files.
"""
import base64
import email.utils
import hashlib
import json
import os
import re
import subprocess
import threading
import time
import uuid
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree

import requests
from flask import Flask, jsonify, redirect, render_template, request, send_from_directory

import accounts
import i18n
import reminders
from cloudflare_ai import THINKING_SECONDS, AiProblem, run_ai
from i18n import current_lang, t

app = Flask(__name__)
app.json.ensure_ascii = False  # send Japanese as Japanese, not as \u codes


# =========================================================================== 1. Settings

BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "db.json"
VISITS_FILE = BASE_DIR / "visits.json"

# Decks on GitHub (accounts off). Each deck is one JSON file in the repository.
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_REPOSITORY = os.getenv("GITHUB_REPOSITORY")
GITHUB_BRANCH = os.getenv("GITHUB_BRANCH", "main")
GITHUB_CONFIGURED = bool(GITHUB_TOKEN and GITHUB_REPOSITORY)
DECK_FILES = {
    "main": os.getenv("GITHUB_DB_PATH", "db.json"),  # My vocabulary: the only deck you can add to
    "common": os.getenv("GITHUB_COMMON_DB_PATH", "common.json"),
    "school": os.getenv("GITHUB_SCHOOL_DB_PATH", "school.json"),
    "stations": os.getenv("GITHUB_STATIONS_DB_PATH", "stations.json"),
}
DECK_NAMES = {"main": "My vocabulary", "common": "Common", "school": "School", "stations": "駅名"}

JISHO_API_URL = "https://jisho.org/api/v1/search/words"

# Locks stop two requests from changing the same thing at the same moment.
visits_lock = threading.Lock()
vocabulary_lock = threading.Lock()


# =========================================================================== 2. Files asked for by name

@app.route("/favicon.ico")
def favicon():
    return send_from_directory(app.static_folder, "favicon.ico", mimetype="image/vnd.microsoft.icon")


def _build_number():
    """A short fingerprint of this deploy's app files. It goes into sw.js, so every
    deploy makes phones download the new version of the app in the background."""
    digest = hashlib.sha256()
    for path in sorted(BASE_DIR.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts or path.name in ("visits.json", "db.json"):
            continue
        if path.suffix not in (".py", ".html", ".js", ".css", ".json", ".png", ".ico"):
            continue
        digest.update(str(path.relative_to(BASE_DIR)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


BUILD_NUMBER = _build_number()


@app.route("/sw.js")
def service_worker():
    """The service worker keeps the app on the phone. It must come from the site's
    root ("/sw.js", not "/static/sw.js") so it covers every page."""
    source = (Path(app.static_folder) / "sw.js").read_text(encoding="utf-8")
    response = app.response_class(source.replace("__TANGO_BUILD__", BUILD_NUMBER), mimetype="text/javascript")
    response.headers["Cache-Control"] = "no-cache"
    response.headers["Service-Worker-Allowed"] = "/"
    return response


# =========================================================================== 3. Session counter (accounts off)
# Counts finished study sessions for everyone together, in visits.json next to app.py.

def _read_local_visits():
    try:
        return int(json.loads(VISITS_FILE.read_text(encoding="utf-8")).get("count", 0))
    except FileNotFoundError:
        return 0
    except (OSError, ValueError, TypeError, AttributeError):  # damaged file
        app.logger.exception("Could not read local visits.json")
        return 0


def read_visit_count():
    """The number of finished sessions so far."""
    with visits_lock:
        return _read_local_visits()


def increment_visit_count():
    """Add one finished session and return the new total."""
    with visits_lock:
        count = _read_local_visits() + 1
        try:
            VISITS_FILE.write_text(json.dumps({"count": count}, indent=2), encoding="utf-8")
        except OSError:
            app.logger.exception("Could not update local visits.json")
        return count


# =========================================================================== 4. Decks from GitHub or files (accounts off)

def github_headers():
    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def github_file_url(path):
    repo = (GITHUB_REPOSITORY or "").strip().strip("/")
    return f"https://api.github.com/repos/{repo}/contents/{quote(path.strip('/'), safe='/')}"


def read_vocabulary(deck="main"):
    """All words in one deck, read from GitHub (or from a local file when GitHub isn't set up)."""
    if deck not in DECK_FILES:
        raise ValueError("Unknown vocabulary deck.")
    path = DECK_FILES[deck]

    if not GITHUB_CONFIGURED:
        local_file = DB_FILE if deck == "main" else BASE_DIR / path
        if not local_file.exists():
            if deck != "main":
                raise FileNotFoundError(f"{deck.title()} deck JSON file was not found: {path}")
            return []  # no words yet
        data = json.loads(local_file.read_text(encoding="utf-8"))
    else:
        response = requests.get(github_file_url(path), headers=github_headers(),
                                params={"ref": GITHUB_BRANCH}, timeout=20)
        response.raise_for_status()
        # GitHub sends the file's text encoded as base64.
        data = json.loads(base64.b64decode(response.json()["content"]).decode("utf-8"))

    if not isinstance(data, list):
        raise ValueError("Vocabulary database must be a JSON array.")
    return data


def save_vocabulary(vocabulary):
    """Save My vocabulary: to GitHub as a new commit, or to db.json locally."""
    content = json.dumps(vocabulary, ensure_ascii=False, indent=2) + "\n"
    if not GITHUB_CONFIGURED:
        DB_FILE.write_text(content, encoding="utf-8")
        return "local"

    url = github_file_url(DECK_FILES["main"])
    # GitHub needs the current file's "sha" (its version) to accept a change.
    current = requests.get(url, headers=github_headers(), params={"ref": GITHUB_BRANCH}, timeout=20)
    current.raise_for_status()
    payload = {
        "message": "Add vocabulary entry",
        "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
        "branch": GITHUB_BRANCH,
        "sha": current.json()["sha"],
    }
    saved = requests.put(url, headers=github_headers(), json=payload, timeout=30)
    saved.raise_for_status()
    return "github"


def find_word_in_all_decks(word, main_vocabulary=None):
    """Look the word up in every deck. Returns (deck ID, entry) for the first
    match, or (None, None). A deck that can't be read is skipped, except My vocabulary."""
    target = accounts.normalize_word(word)
    if not target:
        return None, None
    for deck in DECK_FILES:
        if deck == "main" and main_vocabulary is not None:
            vocabulary = main_vocabulary
        else:
            try:
                vocabulary = read_vocabulary(deck)
            except (requests.RequestException, ValueError, OSError, KeyError):
                if deck == "main":
                    raise
                app.logger.warning("Skipped the %s deck in the duplicate check", deck, exc_info=True)
                continue
        for item in vocabulary:
            if isinstance(item, dict) and accounts.normalize_word(item.get("word")) == target:
                return deck, item
    return None, None


# =========================================================================== 5. Accounts and pages

i18n.init_app(app)
accounts.init_app(app, legacy_reader=read_vocabulary)
if accounts.ACCOUNTS_ENABLED:
    reminders.init_app(app)


def signed_in_user():
    """With accounts on: the signed-in, allowed person (decks set up). Otherwise None."""
    if not accounts.ACCOUNTS_ENABLED:
        return None
    user = accounts.current_user()
    if user is None or not accounts.is_allowed(user):
        return None
    accounts.ensure_user(user)
    return user


def my_vocabulary():
    """The words in "My vocabulary", used by 検索 and ニュース.
    With accounts on: the signed-in person's own deck (their first deck if they deleted it).
    Without accounts: the db.json file."""
    user = signed_in_user()
    if user is None:
        return read_vocabulary("main")
    decks = accounts.list_decks(user["id"])
    if not decks:
        return []
    deck_ids = [deck["id"] for deck in decks]
    home_deck = "main" if "main" in deck_ids else deck_ids[0]
    return accounts.list_words(user["id"], home_deck)


@app.route("/")
def index():
    visit_count = None if accounts.ACCOUNTS_ENABLED else read_visit_count()
    return render_template("index.html", visit_count=visit_count)


@app.route("/stats")
def stats_page():
    visit_count = None
    if not accounts.ACCOUNTS_ENABLED:
        try:
            visit_count = read_visit_count()
        except Exception:
            app.logger.exception("Could not read the session counter for /stats")
    return render_template("stats.html", visit_count=visit_count)


@app.route("/mascot")
def mascot_page():
    return render_template("mascot.html")


@app.route("/recent")
def recent_page():
    return render_template("recent.html")


@app.route("/settings")
def settings_page():
    return render_template("settings.html")


@app.route("/add-vocabulary")
def add_vocabulary_page():
    return render_template("add_vocabulary.html")


@app.route("/vocabulary-search")
@app.route("/jisho-search")  # the older address, so old bookmarks still work
def vocabulary_search_page():
    return render_template("vocabulary_search.html", initial_word=request.args.get("word", ""))




@app.route("/api/study-session/complete", methods=["POST"])
def complete_study_session():
    if accounts.ACCOUNTS_ENABLED:
        # A shared counter would mix everyone's sessions; each person's count is in their own log.
        return jsonify({"count": None})
    try:
        return jsonify({"count": increment_visit_count()})
    except Exception:
        app.logger.exception("Could not record completed study session")
        return jsonify({"error": "Could not record completed study session."}), 500


# =========================================================================== 6. Vocabulary: load, check, save

@app.route("/api/vocabulary", methods=["GET"])
def api_vocabulary():
    """All words in one deck (?deck=main)."""
    user = signed_in_user()
    if user is not None:
        deck_id = (request.args.get("deck") or "main").strip()
        if accounts.get_deck(user["id"], deck_id) is None:
            return jsonify({"error": t("err.deckNotFound")}), 404
        try:
            return jsonify(accounts.list_words(user["id"], deck_id))
        except Exception as exc:
            app.logger.exception("Could not read deck %s", deck_id)
            return jsonify({"error": f"Could not load the deck: {exc}"}), 502

    deck = (request.args.get("deck") or "main").strip().lower()
    if deck not in DECK_FILES:
        return jsonify({"error": "Unknown vocabulary deck."}), 400
    try:
        return jsonify(read_vocabulary(deck))
    except (requests.RequestException, ValueError, OSError, KeyError) as exc:
        app.logger.exception("Could not read %s vocabulary deck", deck)
        return jsonify({"error": f"Could not load the {deck} vocabulary deck: {exc}"}), 502


def already_there_message(deck_name, existing, word):
    """'食べる is already in My vocabulary (たべる：to eat)'."""
    details = "：".join(part for part in (existing.get("reading", ""), existing.get("meaning", "")) if part)
    message = t("add.existsIn", word=existing.get("word", word), deck=deck_name)
    return message + (f" ({details})" if details else "")


@app.route("/api/vocabulary/exists", methods=["GET"])
def api_vocabulary_exists():
    """Tell the add page whether a word is already in any deck."""
    word = (request.args.get("word") or "").strip()
    if not word:
        return jsonify({"error": "word is required."}), 400

    user = signed_in_user()
    if user is not None:
        deck, existing = accounts.find_word_in_decks(user["id"], word)
        deck_id = deck["id"] if deck else None
        deck_name = deck["name"] if deck else None
    else:
        try:
            deck_id, existing = find_word_in_all_decks(word)
        except (requests.RequestException, ValueError, OSError, KeyError) as exc:
            app.logger.exception("Could not check for an existing word")
            return jsonify({"error": f"Could not check the vocabulary database: {exc}"}), 502
        deck_name = DECK_NAMES.get(deck_id)

    return jsonify({
        "exists": existing is not None,
        "deck": deck_id,
        "deck_name": deck_name,
        "entry": existing,
        "message": already_there_message(deck_name, existing, word) if existing else None,
    })


@app.route("/api/vocabulary/save", methods=["POST"])
def save_vocabulary_entry():
    """Add one new card, unless the word is already in a deck."""
    data = request.get_json(silent=True) or {}
    entry = {field: str(data.get(field, "")).strip() for field in ("word", "reading", "meaning", "example", "translation")}
    # The example sentence is optional; these three are not.
    if not (entry["word"] and entry["reading"] and entry["meaning"]):
        return jsonify({"error": "Please fill in all fields before saving."}), 400

    user = signed_in_user()
    if user is not None:
        deck_id = str(data.get("deck") or "main").strip()
        if accounts.get_deck(user["id"], deck_id) is None:
            return jsonify({"error": t("err.saveDeckNotFound")}), 404
        try:
            with vocabulary_lock:
                deck, existing = accounts.find_word_in_decks(user["id"], entry["word"])
                if existing is not None:
                    return jsonify({
                        "error": already_there_message(deck["name"], existing, entry["word"]),
                        "deck": deck["id"],
                        "existing": existing,
                    }), 409
                entry["added"] = accounts.today()
                accounts.add_word(user["id"], deck_id, entry)
            return jsonify({"success": True, "destination": "account", "deck": deck_id, "entry": entry})
        except Exception as exc:
            app.logger.exception("Could not save vocabulary to the account")
            return jsonify({"error": f"Could not save vocabulary: {exc}"}), 502

    try:
        with vocabulary_lock:
            vocabulary = read_vocabulary()
            deck, existing = find_word_in_all_decks(entry["word"], vocabulary)
            if existing is not None:
                return jsonify({
                    "error": already_there_message(DECK_NAMES[deck], existing, entry["word"]),
                    "deck": deck,
                    "existing": existing,
                }), 409
            vocabulary.append(entry)
            # Keep the file in order: by reading, then by word.
            vocabulary.sort(key=lambda item: (str(item.get("reading", "")), str(item.get("word", ""))))
            destination = save_vocabulary(vocabulary)
        return jsonify({"success": True, "destination": destination, "entry": entry})
    except requests.RequestException as exc:
        app.logger.exception("Could not save vocabulary to GitHub")
        return jsonify({"error": f"Could not save vocabulary: {exc}"}), 502
    except (OSError, ValueError, KeyError) as exc:
        app.logger.exception("Could not save vocabulary")
        return jsonify({"error": f"Could not save vocabulary: {exc}"}), 500


# =========================================================================== 7. Background AI jobs
# An AI answer takes several seconds. So the page asks the server to start a "job",
# gets back a job ID, and then asks every second how it is going. Each job moves
# through stages: accepted → inference → response_received → completed (or failed).
# Jobs only live in memory and are forgotten 15 minutes after they finish.

jobs = {}
jobs_lock = threading.Lock()


def start_job(work, *args):
    """Run work(job_id, *args) in the background and return the new job's ID."""
    job_id = uuid.uuid4().hex
    now = time.time()
    with jobs_lock:
        for old_id, job in list(jobs.items()):
            if job.get("finished_at", now) < now - 15 * 60:
                del jobs[old_id]
        # The job runs after the request is over, so it keeps the page's language.
        jobs[job_id] = {"status": "running", "stage": "accepted", "created_at": now, "lang": current_lang()}
    threading.Thread(target=work, args=(job_id, *args), daemon=True).start()
    return job_id


def update_job(job_id, **changes):
    with jobs_lock:
        if job_id in jobs:
            jobs[job_id].update(changes)


def finish_job(job_id, **result):
    """Mark the job done, with what the page needs (result, explanation...)."""
    update_job(job_id, status="completed", stage="completed", finished_at=time.time(), **result)


def fail_job(job_id, error, **extra):
    update_job(job_id, status="failed", stage="failed", error=error, finished_at=time.time(), **extra)


def job_lang(job_id):
    """The language of the page that started this job."""
    with jobs_lock:
        return jobs.get(job_id, {}).get("lang")


def show_progress(job_id, with_thinking=True):
    """A function that puts the AI's progress in the job, for the page to show:
    what it's thinking, and whether it has started writing the answer."""
    def on_progress(thinking, writing):
        update_job(job_id, writing=writing)
        if with_thinking:
            update_job(job_id, thinking=thinking[-1500:])
    return on_progress


def word_tip(word):
    """Which tip could help when the AI gets stuck on what was typed? (a key in the language files)"""
    if re.search(r"[A-Za-z]", word):
        return "ai.tip.letters"      # romaji or English
    if re.search(r"[\s、。，．!?！？「」]", word) or len(word) > 12:
        return "ai.tip.oneWord"      # a sentence, or several words
    if re.fullmatch(r"[ぁ-ゖァ-ヺー]+", word):
        return "ai.tip.kanji"        # only kana: many words can sound the same
    if len(word) == 1:
        return "ai.tip.single"       # one kanji can be many words
    return "ai.tip.spelling"


def failure_text(exc, lang, typed=""):
    """What went wrong, in plain words. typed: what the learner typed, when a tip could help."""
    if not isinstance(exc, AiProblem):
        # A ValueError means the AI did answer, but not in the form Tango asked for.
        return t("ai.why.unreadable" if isinstance(exc, ValueError) else "ai.why.other", lang=lang)
    text = t(f"ai.why.{exc.reason}", lang=lang, n=THINKING_SECONDS)
    if exc.reason in ("cloudflare", "model") and exc.detail:
        text += f" ({exc.detail})"
    if typed and exc.reason in ("too_long", "empty"):
        text += " " + t(word_tip(typed), lang=lang)
    return text


def job_status(job_id):
    """What the page sees when it asks how a job is going."""
    with jobs_lock:
        job = dict(jobs.get(job_id) or {})
    if not job:
        return jsonify({"error": "AI request not found or expired."}), 404
    job["elapsed_seconds"] = round(time.time() - job.pop("created_at"), 1)
    job.pop("finished_at", None)
    job.pop("lang", None)
    job["thinking_limit"] = THINKING_SECONDS
    return jsonify(job)


# =========================================================================== 8. AI: cards, alternatives, examples, explanations

def extract_ai_json(ai_result):
    """Pull the JSON object out of the AI's answer. Returns (object, raw text)."""
    try:
        raw_output = ai_result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("The AI response did not contain message content.") from exc

    # Remove ```json fences, and any chatty text around the { ... }.
    cleaned = raw_output.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    if not cleaned.startswith("{"):
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start >= 0 and end > start:
            cleaned = cleaned[start:end + 1]

    try:
        entry = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError("The AI response was not valid JSON. Check the Raw AI output.") from exc
    if not isinstance(entry, dict):
        raise ValueError("The AI response must be a JSON object.")
    return entry, raw_output


def clean_alternatives(items):
    """At most three AI-suggested words, each with word, reading and meaning."""
    if not isinstance(items, list):
        return []
    alternatives = []
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        word = str(item.get("word", "")).strip()
        if not word or word in seen:
            continue
        seen.add(word)
        alternatives.append({
            "word": word[:100],
            "reading": str(item.get("reading", "")).strip()[:100],
            "meaning": str(item.get("meaning", "")).strip()[:300],
        })
        if len(alternatives) == 3:
            break
    return alternatives


def make_card(word, on_response=None, on_progress=None):
    """Ask the AI for a new card. If it can't tell which word was meant, it
    returns up to three alternatives instead (matched = False).
    on_response is called the moment the AI answers (to update the progress steps)."""
    messages = [
        {"role": "system", "content": (
            "You make Japanese vocabulary flashcards for a learner. Answer with one JSON object and nothing else.\n"
            "1. If the input is a real Japanese word or expression, or has one obvious typo: return matched (true), "
            "word (standard spelling), reading (complete, in hiragana), meaning (concise, in English), example (one "
            "natural Japanese sentence using the word), translation (of the example, in English) and alternatives "
            "(an empty list).\n"
            "2. Otherwise: return matched (false) and alternatives, a list of up to three real Japanese words the "
            "learner may have meant, most likely first, each with word, reading and meaning. The list may be empty.\n"
            "Decide quickly. If a word has several meanings or readings, take the most common one and go on; don't "
            "compare rare ones. If you still can't tell what the word is after a short look, use 2. Never invent a word."
        )},
        {"role": "user", "content": f"Create a vocabulary entry for this Japanese input: {word}"},
    ]
    ai_result = run_ai(messages, on_progress)
    if on_response:
        on_response()
    entry, raw_output = extract_ai_json(ai_result)
    alternatives = clean_alternatives(entry.get("alternatives", []))

    # The AI may write false as false, "false", "no" or "0".
    matched = str(entry.get("matched", True)).strip().lower() not in ("false", "no", "0")
    if not matched:
        return {"matched": False, "alternatives": alternatives, "raw_output": raw_output}

    card = {
        "word": str(entry.get("word", word)).strip() or word,
        "reading": str(entry.get("reading", "")).strip(),
        "meaning": str(entry.get("meaning", "")).strip(),
        "example": str(entry.get("example", "")).strip(),
        "translation": str(entry.get("translation", "")).strip(),
    }
    # Never show a half-empty card as if the AI were sure.
    if not (card["word"] and card["reading"] and card["meaning"]):
        return {"matched": False, "alternatives": alternatives, "raw_output": raw_output}
    return {"matched": True, "entry": card, "raw_output": raw_output}


def suggest_words(word, on_response=None, on_progress=None):
    """Ask the AI for up to three words the learner probably meant."""
    messages = [
        {"role": "system", "content": (
            "A learner typed a Japanese word that may be misspelled, half remembered or in the wrong script. "
            "Answer with one JSON object and nothing else: alternatives, a list of up to three real, standard "
            "Japanese words they may have meant, most likely first, each with word, reading and meaning (in "
            "English). Look at similar spellings and sounds. Take the first good ideas and don't compare rare "
            "words. Don't repeat the input. If nothing fits, return an empty list."
        )},
        {"role": "user", "content": f"Suggest up to three likely intended Japanese words for this input: {word}"},
    ]
    ai_result = run_ai(messages, on_progress)
    if on_response:
        on_response()
    entry, raw_output = extract_ai_json(ai_result)
    return {"alternatives": clean_alternatives(entry.get("alternatives", [])), "raw_output": raw_output}


def make_example(word, reading, meaning, on_response=None, hint=False, mask=False, on_progress=None):
    """Ask the AI for one example sentence and its English translation.

    hint: the sentence is a quiz hint, so it must not give the reading away.
    mask: also return the sentence with the word blanked out as ＿＿ (for modes
    where the word itself is the answer)."""
    rules = ""
    fields = "example and translation"
    if hint:
        rules += (
            " The example is a study hint: write the word in the same script as supplied "
            "(keep kanji as kanji), never add furigana, readings or romaji, and do not define the word."
        )
    if mask:
        fields = "example, masked and translation"
        rules += (
            " Also return masked: the identical example sentence with the supplied word, "
            "including any conjugated ending that belongs to it, replaced by ＿＿."
        )
    messages = [
        {"role": "system", "content": (
            "You are a Japanese language tutor. Create one natural Japanese example sentence "
            "that uses the supplied word naturally, plus a concise accurate English translation."
            + rules +
            f" Return exactly one JSON object with string fields {fields}. "
            "No Markdown or additional text."
        )},
        {"role": "user", "content": (
            f"Word: {word}\nReading: {reading}\nMeaning: {meaning}\n"
            "Create a natural example sentence and its English translation."
        )},
    ]
    ai_result = run_ai(messages, on_progress)
    if on_response:
        on_response()
    entry, raw_output = extract_ai_json(ai_result)
    result = {
        "example": str(entry.get("example", "")).strip(),
        "translation": str(entry.get("translation", "")).strip(),
        "raw_output": raw_output,
    }
    if mask:
        result["masked"] = blank_out_word(str(entry.get("masked", "")).strip(), result["example"], word)
    if not result["example"] or not result["translation"]:
        raise ValueError("The AI response did not include both example and translation.")
    return result


def make_memory_tip(word, reading, meaning, lang, on_response=None, on_progress=None):
    """Ask the AI for a way to remember a word: its parts, and a short picture or story.

    lang: "ja" or "en", the language of the page (the tip follows it)."""
    language = "simple, friendly Japanese (at most 70 characters)" if lang == "ja" else "simple, friendly English (at most 35 words)"
    messages = [
        {"role": "system", "content": (
            "You help an English-speaking learner remember a Japanese word they keep getting wrong. "
            f"Write story in {language}: one vivid picture or tiny story that links the parts of the word "
            "to its meaning, and to its reading when that comes naturally. "
            "Also return parts: the kanji of the word in order (at most 4), each with text (exactly as in the word) "
            f"and meaning (one to three words in {'Japanese' if lang == 'ja' else 'English'}). "
            "Use an empty list for words without kanji, and link the sound of the word instead. "
            "The meanings of the parts must be real. Never present an invented story as the word's true origin. "
            "Return exactly one JSON object with parts and story. No Markdown or additional text."
        )},
        {"role": "user", "content": f"Word: {word}\nReading: {reading}\nMeaning: {meaning}\nHow can I remember it?"},
    ]
    ai_result = run_ai(messages, on_progress)
    if on_response:
        on_response()
    entry, _ = extract_ai_json(ai_result)
    story = str(entry.get("story", "")).strip()
    if not story:
        raise ValueError("The AI response did not include a story.")
    # Keep only parts that really are in the word and have a meaning.
    parts = []
    for part in entry.get("parts") or []:
        if not isinstance(part, dict):
            continue
        text, part_meaning = str(part.get("text", "")).strip(), str(part.get("meaning", "")).strip()
        if text and part_meaning and text in word:
            parts.append({"text": text, "meaning": part_meaning})
    return {"parts": parts[:4], "story": story}


def blank_out_word(masked, example, word):
    """The example with the word replaced by ＿＿. Uses the AI's version when it
    did it right; otherwise does it here. Returns "" if the word can't be found."""
    if masked and "＿" in masked and not (word and word in masked):
        return masked
    masked = example.replace(word, "＿＿") if word else ""
    # A verb or adjective may be conjugated (食べる → 食べた): blank the part
    # before the hiragana ending instead, plus whatever ending follows it.
    stem = re.sub(r"[ぁ-ゖ]+$", "", word or "")
    if "＿" not in masked and stem and stem != word:
        masked = re.sub(re.escape(stem) + r"[ぁ-ゖ]*", "＿＿", example)
    return masked if "＿" in masked else ""


def run_card_job(job_id, operation, data):
    """Background work for the add page, the search page and quiz hints."""
    update_job(job_id, stage="inference")

    def ai_answered():
        update_job(job_id, stage="response_received")

    # A quiz hint's thinking could give the answer away, so that one stays hidden.
    progress = show_progress(job_id, with_thinking=operation not in ("hint-example", "memory-tip"))

    try:
        if operation == "generate":
            result = make_card(data["word"], ai_answered, on_progress=progress)
        elif operation == "suggest":
            result = suggest_words(data["word"], ai_answered, on_progress=progress)
        elif operation == "enrich-example":
            result = make_example(data["word"], data["reading"], data["meaning"], ai_answered, on_progress=progress)
        elif operation == "hint-example":
            result = make_example(data["word"], data["reading"], data["meaning"], ai_answered,
                                  hint=True, mask=data["mask"], on_progress=progress)
        elif operation == "memory-tip":
            result = make_memory_tip(data["word"], data["reading"], data["meaning"], data["lang"], ai_answered, on_progress=progress)
        else:
            raise ValueError("Unsupported AI operation.")
        finish_job(job_id, result=result)
    except Exception as exc:
        app.logger.exception("Add Vocabulary AI operation failed: %s", operation)
        with jobs_lock:
            stage = jobs.get(job_id, {}).get("stage", "inference")
        fail_job(
            job_id,
            # Only a new word is typed by hand; for the others the word is already right.
            failure_text(exc, job_lang(job_id), data["word"] if operation in ("generate", "suggest") else ""),
            # Which progress step went wrong (the page marks it with ✕).
            failed_at_stage=stage if stage not in ("accepted", "failed", "completed") else "inference",
            # The AI's answer couldn't be read: maybe it didn't know the word,
            # so the page may offer to look for alternatives.
            suggest_available=operation == "generate" and isinstance(exc, ValueError),
        )


def word_fields(data, fields=("word", "reading", "meaning")):
    """The given fields from the page's request, trimmed and kept short."""
    return {field: str(data.get(field, "")).strip()[:1500] for field in fields}


@app.route("/api/vocabulary/generate/start", methods=["POST"])
def start_generate_vocabulary():
    word = word_fields(request.get_json(silent=True) or {}, ["word"])["word"]
    if not word:
        return jsonify({"error": "Enter a Japanese word first."}), 400
    job_id = start_job(run_card_job, "generate", {"word": word})
    return jsonify({"job_id": job_id, "status_url": f"/api/vocabulary/ai-jobs/{job_id}"}), 202


@app.route("/api/vocabulary/suggest/start", methods=["POST"])
def start_vocabulary_suggestions():
    word = word_fields(request.get_json(silent=True) or {}, ["word"])["word"]
    if not word:
        return jsonify({"error": "Enter a Japanese word to find alternatives."}), 400
    job_id = start_job(run_card_job, "suggest", {"word": word})
    return jsonify({"job_id": job_id, "status_url": f"/api/vocabulary/ai-jobs/{job_id}"}), 202


@app.route("/api/vocabulary/enrich-example/start", methods=["POST"])
def start_enrich_vocabulary_example():
    data = word_fields(request.get_json(silent=True) or {})
    if not data["word"]:
        return jsonify({"error": "A word is required."}), 400
    job_id = start_job(run_card_job, "enrich-example", data)
    return jsonify({"job_id": job_id, "status_url": f"/api/vocabulary/ai-jobs/{job_id}"}), 202


@app.route("/api/vocabulary/enrich-example", methods=["POST"])
def enrich_vocabulary_example():
    """The same, but waits for the answer (the deck page's ✦ button uses this)."""
    data = word_fields(request.get_json(silent=True) or {})
    if not data["word"]:
        return jsonify({"error": "A word is required."}), 400
    try:
        return jsonify(make_example(data["word"], data["reading"], data["meaning"]))
    except Exception as exc:
        app.logger.exception("Example generation failed")
        return jsonify({"error": failure_text(exc, current_lang())}), 502


@app.route("/api/vocabulary/hint/start", methods=["POST"])
def start_vocabulary_hint():
    """An example sentence as a hint, only when the learner asks for one in a lesson."""
    raw = request.get_json(silent=True) or {}
    data = word_fields(raw)
    if not data["word"]:
        return jsonify({"error": "A word is required."}), 400
    data["mask"] = bool(raw.get("mask"))
    job_id = start_job(run_card_job, "hint-example", data)
    return jsonify({"job_id": job_id, "status_url": f"/api/vocabulary/ai-jobs/{job_id}"}), 202


@app.route("/api/vocabulary/memory-tip/start", methods=["POST"])
def start_memory_tip():
    """A way to remember a word, when the learner asks for one on the mistake card."""
    data = word_fields(request.get_json(silent=True) or {})
    if not data["word"]:
        return jsonify({"error": "A word is required."}), 400
    data["lang"] = current_lang()
    job_id = start_job(run_card_job, "memory-tip", data)
    return jsonify({"job_id": job_id, "status_url": f"/api/vocabulary/ai-jobs/{job_id}"}), 202


@app.route("/api/vocabulary/ai-jobs/<job_id>", methods=["GET"])
def add_vocabulary_ai_status(job_id):
    return job_status(job_id)


def run_explain_job(job_id, data):
    """Background work for 解説 (the AI tutor's explanation of a word in a lesson)."""
    update_job(job_id, stage="inference")
    messages = [
        {"role": "system", "content": (
            "You are a friendly Japanese tutor explaining vocabulary to an English-speaking learner. "
            "Explain the expression mainly in natural, friendly Japanese. Explain meaning and nuance, "
            "break down parts only when linguistically appropriate, give 2-3 natural Japanese example "
            "sentences with concise English translations, and compare a similar expression when useful. "
            "Use short headings and bullets. Do not invent etymology. Use the supplied dictionary meaning "
            "as the starting point. Keep it focused. Return plain text only; no JSON or code fences."
        )},
        {"role": "user", "content": (
            f"Word: {data['word']}\nReading: {data['reading']}\nMeaning: {data['meaning']}\n"
            f"Example: {data['example']}\nTranslation: {data['translation']}\n\n"
            "Explain this word in a helpful tutor style."
        )},
    ]
    try:
        result = run_ai(messages, show_progress(job_id))
        update_job(job_id, stage="response_received")
        explanation = str(result["choices"][0]["message"]["content"]).strip()
        if not explanation:
            raise ValueError("The AI returned an empty explanation.")
        finish_job(job_id, explanation=explanation)
    except Exception as exc:
        app.logger.exception("Vocabulary explanation failed for %s", data["word"])
        fail_job(job_id, failure_text(exc, job_lang(job_id)))


@app.route("/api/vocabulary/explain", methods=["POST"])
def start_vocabulary_explanation():
    data = word_fields(request.get_json(silent=True) or {},
                       ["word", "reading", "meaning", "example", "translation"])
    if not data["word"]:
        return jsonify({"error": "A word is required."}), 400
    job_id = start_job(run_explain_job, data)
    return jsonify({"job_id": job_id, "status_url": f"/api/vocabulary/explain/{job_id}"}), 202


@app.route("/api/vocabulary/explain/<job_id>", methods=["GET"])
def vocabulary_explanation_status(job_id):
    return job_status(job_id)


# =========================================================================== 9. Jisho and search

def lookup_jisho(word):
    """Look a word up on jisho.org. Returns a list of simple results."""
    response = requests.get(
        JISHO_API_URL,
        params={"keyword": word},
        headers={"User-Agent": "TangoJapaneseVocabularyApp/1.0"},
        timeout=15,
    )
    response.raise_for_status()

    results = []
    for item in response.json().get("data", []):
        spellings, readings = [], []
        exact_spellings, exact_readings = [], []  # forms that match the search exactly
        for form in item.get("japanese", []):
            spelling = form.get("word")
            reading = form.get("reading")
            if spelling and spelling not in spellings:
                spellings.append(spelling)
            if reading and reading not in readings:
                readings.append(reading)
            if word in (spelling, reading):
                if spelling and spelling not in exact_spellings:
                    exact_spellings.append(spelling)
                if reading and reading not in exact_readings:
                    exact_readings.append(reading)

        definitions, parts_of_speech = [], []
        for sense in item.get("senses", []):
            for definition in sense.get("english_definitions", []):
                if definition and definition not in definitions:
                    definitions.append(definition)
            for part in sense.get("parts_of_speech", []):
                if part not in parts_of_speech:
                    parts_of_speech.append(part)

        if not readings and not definitions:
            continue  # nothing useful in this result

        slug = item.get("slug")
        results.append({
            "word": "、".join(spellings),
            "reading": "、".join(readings),
            "exact_match": bool(exact_readings),
            "exact_word": "、".join(exact_spellings) if exact_spellings else (spellings[0] if spellings else word),
            "exact_reading": "、".join(exact_readings),
            "meaning": "; ".join(definitions),
            "parts_of_speech": parts_of_speech,
            "is_common": bool(item.get("is_common")),
            "url": f"https://jisho.org/word/{quote(slug, safe='')}" if slug
                   else "https://jisho.org/search/" + quote(word, safe=""),
        })
    return results


@app.route("/api/vocabulary/jisho", methods=["POST"])
def jisho_vocabulary():
    """Jisho lookup for the add page. Changes nothing."""
    word = str((request.get_json(silent=True) or {}).get("word", "")).strip()
    if not word:
        return jsonify({"error": "Enter a Japanese word to search Jisho."}), 400
    try:
        return jsonify({"word": word, "results": lookup_jisho(word)})
    except requests.Timeout:
        return jsonify({"error": "Jisho took too long to respond. Please try again."}), 504
    except (requests.RequestException, ValueError) as exc:
        app.logger.exception("Jisho lookup failed")
        return jsonify({"error": f"Could not look up this word on Jisho: {exc}"}), 502


def search_rank(item, query):
    """Lower number = better match: exact word, exact reading, then partial matches."""
    japanese = str(item.get("word", "")).strip().casefold()
    reading = str(item.get("reading", "")).strip().casefold()
    meaning = str(item.get("meaning", "")).strip().casefold()
    if japanese == query:
        return 0
    if reading == query:
        return 1
    if query in japanese:
        return 2
    if query in reading:
        return 3
    if meaning == query:
        return 4
    return 5


@app.route("/api/vocabulary/search", methods=["POST"])
def search_vocabulary_database_first():
    """The 検索 page: look in My vocabulary first, then on Jisho.
    The AI is only asked when the learner taps the AI button."""
    word = str((request.get_json(silent=True) or {}).get("word", "")).strip()
    if not word:
        return jsonify({"error": t("search.enterWord")}), 400

    try:
        vocabulary = my_vocabulary()
    except Exception as exc:
        app.logger.exception("Could not check My vocabulary")
        return jsonify({"error": t("search.dbFailed"), "detail": str(exc)}), 502

    query = word.casefold()  # casefold = lower case, for any language
    matches = []
    for item in vocabulary:
        if not isinstance(item, dict):
            continue
        if any(query in str(item.get(field, "")).casefold() for field in ("word", "reading", "meaning")):
            matches.append(item)
    if matches:
        matches.sort(key=lambda item: (search_rank(item, query), str(item.get("word", ""))))
        return jsonify({"source": "database", "results": matches})

    try:
        results = lookup_jisho(word)
    except requests.Timeout:
        return jsonify({"source": "jisho_error", "error": t("search.jishoTimeout"), "ai_fallback_available": True})
    except (requests.RequestException, ValueError) as exc:
        app.logger.exception("Jisho failed during vocabulary search")
        return jsonify({"source": "jisho_error", "error": t("search.jishoError", detail=exc), "ai_fallback_available": True})
    if not results:
        return jsonify({"source": "not_found", "results": [], "ai_fallback_available": True})
    return jsonify({"source": "jisho", "word": word, "results": results})


# =========================================================================== 10. ニュース (NHK headlines)
# Headlines and their first paragraph come from NHK's public RSS feeds. Nothing is saved.

# The categories on the ニュース tab, in order: key -> NHK feed number.
NEWS_FEEDS = {"main": 0, "society": 1, "science": 3, "economy": 5, "world": 6, "sports": 7}
NEWS_FEED_URL = "https://news.web.nhk/n-data/conf/na/rss/cat{number}.xml"
NEWS_CACHE_SECONDS = 10 * 60   # ask NHK again after 10 minutes at most
news_cache = {}                 # category -> (time fetched, list of headlines)
news_lock = threading.Lock()


def fetch_news(category):
    """The headlines of one category, newest list from NHK (or the copy from the last 10 minutes)."""
    with news_lock:
        saved = news_cache.get(category)
        if saved and time.time() - saved[0] < NEWS_CACHE_SECONDS:
            return saved[1]
    response = requests.get(NEWS_FEED_URL.format(number=NEWS_FEEDS[category]),
                            headers={"User-Agent": "TangoJapaneseVocabularyApp/1.0"}, timeout=15)
    response.raise_for_status()
    root = ElementTree.fromstring(response.content)
    headlines = []
    for item in root.findall("channel/item"):
        # pubDate looks like "Thu, 24 Dec 2026 20:07:56 +0900"; the app shows it as 20:07.
        try:
            published = email.utils.parsedate_to_datetime(item.findtext("pubDate") or "")
            time_text = published.strftime("%H:%M")
        except (TypeError, ValueError):
            time_text = ""
        link = (item.findtext("link") or "").strip()   # only https:// links are passed on
        headlines.append({
            "title": (item.findtext("title") or "").strip(),
            # The first paragraph of the article; NHK cuts it off with "…".
            "summary": " ".join((item.findtext("description") or "").split()),
            "link": link if link.startswith("https://") else "",
            "time": time_text,
        })
    with news_lock:
        news_cache[category] = (time.time(), headlines)
    return headlines


def words_in_text(text, my_words):
    """Which of my words appear in a piece of text (words of 2 or more characters only)."""
    found = []
    for item in my_words:
        # A card's word can list spellings: "冷え込み、冷込み".
        for spelling in re.split("[、・,/]", str(item.get("word", ""))):
            spelling = spelling.strip()
            if len(spelling) >= 2 and spelling in text and spelling not in found:
                found.append(spelling)
    return found


@app.route("/news")
def news_page():
    return render_template("news.html")


@app.route("/reading")
def old_reading_page():
    """読解 was replaced by ニュース (2026-12-24): old bookmarks land there."""
    return redirect("/news")


@app.route("/api/news")
def api_news():
    """Headlines of one category, each with the words from my deck that appear in it."""
    category = request.args.get("category", "main")
    if category not in NEWS_FEEDS:
        return jsonify({"error": t("news.badCategory")}), 400
    try:
        headlines = fetch_news(category)
    except (requests.RequestException, ElementTree.ParseError):
        app.logger.exception("NHK news feed failed")
        return jsonify({"error": t("news.failed")}), 502
    try:
        my_words = my_vocabulary()
    except Exception:
        app.logger.exception("Could not read my words for ニュース")
        my_words = []   # the news still shows, just without your words marked
    items = [dict(item, mine=words_in_text(item["title"] + item["summary"], my_words)) for item in headlines]
    return jsonify({"category": category, "items": items})


# =========================================================================== 11. Health check

def _running_commit():
    """The Git commit this Tango was started from ("" if Git can't say)."""
    try:
        result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=BASE_DIR, capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip()


# Asked once, at the start: the files can already be newer than the Tango that's running.
RUNNING_COMMIT = _running_commit()


@app.route("/api/health")
def api_health():
    """Says that Tango is running, and which version. The Mac's updater, the alert
    ping and GitHub's health check (.github/workflows/health-check.yml) look at it."""
    return jsonify({"status": "ok", "commit": RUNNING_COMMIT})


if __name__ == "__main__":
    app.run(debug=True)
