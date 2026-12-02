# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Translations: the code is in English, German comes from de.json.

The language is chosen per request (header X-Language from the card, else Accept-Language), otherwise the app option
"language" (en/de, default en) – background jobs such as reminders use the option.
"""
import json
import os
import threading
import runtime

_DE = {}
try:
    _DE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "de.json"), encoding="utf-8"))
except (OSError, ValueError):
    pass
_local = threading.local()


def default():
    fixed = runtime.get("FOOODIE_LANGUAGE")
    if fixed:
        return "de" if fixed.lower().startswith("de") else "en"
    import settings
    try:
        w = settings.value("language")
    except Exception:  # noqa: BLE001
        w = "en"
    w = str(w).lower()
    if w.startswith("de"):
        return "de"
    if w not in ("auto", "en", "") and _translated(w[:2]):
        return w[:2]                       # a language translated by the AI
    return "en"     # auto/en -> English


def _translated(code):
    try:
        import translation
        return code in translation.present()
    except Exception:  # noqa: BLE001
        return False


def language():
    return getattr(_local, "language", None) or default()


def apply(s):
    """For the current request: 'de', 'en', a translated language or None (= app option)."""
    s = (s or "").strip().lower()[:3].rstrip("-_")
    if s.startswith("de"):
        _local.language = "de"
    elif s.startswith("en"):
        _local.language = "en"
    else:
        _local.language = s[:2] if s and _translated(s[:2]) else None


def _(text):
    s = language()
    if s == "de":
        return _DE.get(text, text)
    if s != "en":
        import translation
        return translation.texts(s).get(text, text)
    return text
