# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Translations: the code is in English, German comes from de.json.

The language is chosen per request (header X-Language from the card, else Accept-Language), otherwise the app option
"language" (en/de, default en) – background jobs such as reminders use the option.
"""
import json
import os
import pathlib
import contextlib
import threading
from typing import TypedDict
import runtime

_DE = {}
try:
    _DE = json.loads(pathlib.Path(os.path.dirname(os.path.abspath(__file__)), "de.json").read_text(encoding="utf-8"))
except (OSError, ValueError):
    pass
_local = threading.local()


class _LanguageCache(TypedDict):
    ts: float
    value: str | None


_ha_language_cache: _LanguageCache = {"ts": 0, "value": None}


def _ha_language():
    """Home Assistant language for background messages when Fooodie's setting is automatic."""
    import time
    if time.time() - _ha_language_cache["ts"] > 300:
        import ha
        try:
            config = ha.call("/config", timeout=10) if ha.available() else {}
            _ha_language_cache["value"] = str((config or {}).get("language") or "").split("-")[0].lower()[:2]
        except ha.ERRORS:
            _ha_language_cache["value"] = None
        _ha_language_cache["ts"] = time.time()
    code = _ha_language_cache["value"]
    return code if code in ("de", "en") or code and _translated(code) else None


def ha_language_forget():
    """Ask Home Assistant again next time (the integration was loaded again)."""
    _ha_language_cache["ts"] = 0


def default():
    fixed = runtime.get("FOOODIE_LANGUAGE")
    if fixed and fixed.lower() != "auto":
        return "de" if fixed.lower().startswith("de") else "en"
    import settings
    w = "en"
    with runtime.keep_going():
        w = settings.value("language")
    w = str(w).lower()
    if w.startswith("de"):
        return "de"
    if w not in ("auto", "en", "") and _translated(w[:2]):
        return w[:2]                       # a language translated by the AI
    if w == "auto":
        return _ha_language() or "en"
    return "en"


def _translated(code):
    found = False
    with runtime.keep_going():
        import translation
        found = code in translation.present()
    return found


def language():
    return getattr(_local, "language", None) or default()


@contextlib.contextmanager
def temporarily(code):
    """Work in another language for a moment (e.g. pantry names always in German); the request's language is back after."""
    before = getattr(_local, "language", None)
    _local.language = code
    try:
        yield
    finally:
        _local.language = before


def apply(s):
    """For the current request: 'de', 'en', a translated language or None (= app option)."""
    s = (s or "").strip().lower()[:3].rstrip("-_")
    if s.startswith("de"):
        _local.language = "de"
    elif s.startswith("en"):
        _local.language = "en"
    else:
        _local.language = s[:2] if s and _translated(s[:2]) else None


def apply_local(s):
    """Like apply, but an unknown or missing language is English, never the app option – that may ask Home Assistant
    for its language, which an answer meant to ask nothing (the switched-off voice assistant) must not."""
    apply(s)
    if _local.language is None:
        _local.language = "en"


def _(text):
    s = language()
    if s == "de":
        return _DE.get(text, text)
    if s != "en":
        import translation
        return translation.texts(s).get(text, text)
    return text
