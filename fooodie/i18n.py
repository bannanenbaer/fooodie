"""Translations: the code is in English, German comes from de.json.

The language is chosen per request (header X-Language from the card, else Accept-Language), otherwise the app option
"language" (en/de, default en) – background jobs such as reminders use the option.
"""
import json
import os
import threading

_DE = {}
try:
    _DE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "de.json"), encoding="utf-8"))
except (OSError, ValueError):
    pass
_lokal = threading.local()


def standard():
    fest = os.environ.get("FOOODIE_LANGUAGE")
    if fest:
        return "de" if fest.lower().startswith("de") else "en"
    import einstellungen
    try:
        w = einstellungen.wert("language")
    except Exception:  # noqa: BLE001
        w = "en"
    w = str(w).lower()
    if w.startswith("de"):
        return "de"
    if w not in ("auto", "en", "") and _uebersetzt(w[:2]):
        return w[:2]                       # eine von der KI übersetzte Sprache
    return "en"     # auto/en -> English


def _uebersetzt(code):
    try:
        import uebersetzung
        return code in uebersetzung.vorhanden()
    except Exception:  # noqa: BLE001
        return False


def sprache():
    return getattr(_lokal, "sprache", None) or standard()


def setzen(s):
    """For the current request: 'de', 'en', a translated language or None (= app option)."""
    s = (s or "").strip().lower()[:3].rstrip("-_")
    if s.startswith("de"):
        _lokal.sprache = "de"
    elif s.startswith("en"):
        _lokal.sprache = "en"
    else:
        _lokal.sprache = s[:2] if s and _uebersetzt(s[:2]) else None


def _(text):
    s = sprache()
    if s == "de":
        return _DE.get(text, text)
    if s != "en":
        import uebersetzung
        return uebersetzung.texte(s).get(text, text)
    return text
