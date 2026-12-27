"""Interface language: Japanese or English, picked from the device language.

The strings live in i18n/en.json and i18n/ja.json (same keys). Pages use {{ t("key") }}, scripts use
window.t("key"), and both read the same files. Any language other than Japanese gets English.
AI hints and explanations are not interface text: they stay in Japanese for everyone.
The one exception is the memory tip on the mistake card (覚え方), which follows the device language.
"""
import json
from pathlib import Path

from flask import g, has_request_context, request

LANGUAGES = ("en", "ja")
FALLBACK = "en"
_DIR = Path(__file__).resolve().parent / "i18n"
STRINGS = {lang: json.loads((_DIR / f"{lang}.json").read_text(encoding="utf-8")) for lang in LANGUAGES}


def current_lang():
    """ "ja" or "en", from the browser's language list."""
    if not has_request_context():
        return FALLBACK
    if "tango_lang" not in g:
        g.tango_lang = request.accept_languages.best_match(["ja", "en"], default=FALLBACK) or FALLBACK
    return g.tango_lang


def t(key, lang=None, **values):
    """The text for this key in the current language, e.g. t("deck.max", n=50).

    "1 word|{n} words": the part before | is used when n is 1, the part after otherwise.
    {n}, {word} and so on are replaced by the values given."""
    lang = lang or current_lang()
    text = STRINGS.get(lang, {}).get(key)
    if text is None:  # missing in this language: use English, or the key itself
        text = STRINGS[FALLBACK].get(key, key)
    if "|" in text and "n" in values:
        one, many = text.split("|", 1)
        text = one if str(values["n"]) == "1" else many
    for name, value in values.items():
        text = text.replace("{" + name + "}", str(value))
    return text


def init_app(app):
    """Let every page use t(), and give the page's scripts the same strings."""
    app.jinja_env.globals["t"] = t

    @app.context_processor
    def i18n_context():
        lang = current_lang()
        return {"lang": lang, "i18n_strings": STRINGS[lang]}

    # Tell caches that a page differs by language.
    @app.after_request
    def vary_on_language(response):
        if response.mimetype == "text/html":
            response.vary.add("Accept-Language")
        return response
