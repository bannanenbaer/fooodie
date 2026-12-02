"""Lokale KI (Ollama auf dem NAS) mit Rücksicht auf andere Nutzer, Gemini als Ausweichlösung."""
import json
import os
import threading
import time
import urllib.request
from i18n import _

def _env(name, standard=""):
    """Settings are read on every call, so changes in the app's settings apply at once."""
    return (os.environ.get(name) or standard).strip()


CLAUDE_MODELL = "claude-haiku-5-5"
BUSY = os.environ.get("OLLAMA_BUSY_FILE", "")
GEMINI_MODELL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
_lock = threading.Lock()
beim_warten = lambda: None  # noqa: E731 – setzt essen.py (Fortschrittsanzeige „wartet auf die KI“)


def eigene_sperre_aufraeumen():
    """Beim Start: eine Busy-Datei mit unserem Namen ist von einem abgebrochenen Lauf liegengeblieben (z. B. Update mitten im Import)."""
    try:
        if os.path.exists(BUSY) and open(BUSY).read().strip() == "fooodie":
            os.remove(BUSY)
            print("liegengebliebene KI-Sperre entfernt", flush=True)
    except OSError:
        pass


class _Sperre:
    """Waits while another program holds the shared Ollama busy file (optional), then sets it itself."""

    def __enter__(self):
        _lock.acquire()
        self.eigen = False
        ende = time.time() + 600
        while os.path.exists(BUSY) and time.time() < ende:
            try:
                if time.time() - os.path.getmtime(BUSY) > 900:   # liegengeblieben
                    break
                if open(BUSY).read().strip() == "fooodie":   # unsere eigene – wir halten _lock, also liegengeblieben
                    os.remove(BUSY)
                    break
            except OSError:
                break
            beim_warten()
            time.sleep(2)
        try:
            if os.path.isdir(os.path.dirname(BUSY)) and not os.path.exists(BUSY):
                open(BUSY, "w").write("fooodie")
                self.eigen = True
        except OSError:
            pass
        return self

    def __exit__(self, *a):
        if self.eigen:
            try:
                os.remove(BUSY)
            except OSError:
                pass
        _lock.release()


def _post(url, daten, kopf=None, timeout=300):
    req = urllib.request.Request(url, json.dumps(daten).encode(), {"Content-Type": "application/json", **(kopf or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def ollama_json(prompt, timeout=300, bilder=None):
    """bilder: Liste von JPEG/PNG als base64 (gemma3 kann Bilder lesen)."""
    if not _env("OLLAMA_URL"):
        raise RuntimeError("no Ollama address set")
    daten = {"model": _env("OLLAMA_MODEL", "gemma3:4b"), "prompt": prompt, "format": "json", "stream": False,
             "options": {"temperature": 0.1, "num_ctx": 8192}}
    if bilder:
        daten["images"] = bilder
    with _Sperre():
        r = _post(_env("OLLAMA_URL").rstrip("/") + "/api/generate", daten, timeout=timeout)
    return json.loads(r.get("response") or "{}")


def gemini_json(prompt, bilder=None):
    if not _env("GEMINI_KEY"):
        raise RuntimeError(_('no GEMINI_KEY set'))
    url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % GEMINI_MODELL
    teile = [{"text": prompt}] + [{"inline_data": {"mime_type": "image/jpeg", "data": b}} for b in bilder or []]
    r = _post(url, {"contents": [{"parts": teile}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1}},
              {"x-goog-api-key": _env("GEMINI_KEY")}, timeout=180)
    return json.loads(r["candidates"][0]["content"]["parts"][0]["text"])


def claude_json(prompt, bilder=None):
    """Anthropic Claude (own API key). Answers are asked for as JSON."""
    if not _env("CLAUDE_KEY"):
        raise RuntimeError("no Claude key set")
    inhalt = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b}} for b in bilder or []]
    inhalt.append({"type": "text", "text": prompt + "\n\nAnswer with the JSON object only."})
    r = _post("https://api.anthropic.com/v1/messages", {"model": CLAUDE_MODELL, "max_tokens": 4096, "temperature": 0.1,
                                                        "messages": [{"role": "user", "content": inhalt}]},
              {"x-api-key": _env("CLAUDE_KEY"), "anthropic-version": "2023-06-01"}, timeout=180)
    return _json_aus("".join(t.get("text", "") for t in r.get("content") or [] if t.get("type") == "text"))


# ---- Gemini über Home Assistant (Integration „Google Generative AI“, ai_task) – kein eigener Schlüssel in der App nötig.
# Kostenloser Zugang: sparsam abfragen – Abstand zwischen Anfragen, Tageslimit, nach „zu viele Anfragen“ eine Stunde Pause.
def _ha_ki():
    return _env("KI_HA_ENTITY")
GEMINI_ABSTAND = 8            # Sekunden zwischen zwei Anfragen
GEMINI_PRO_TAG = 120          # höchstens so viele Anfragen am Tag (von dieser App)
_gemini = {"zuletzt": 0.0, "tag": "", "anzahl": 0, "pause_bis": 0.0}
_gemini_lock = threading.Lock()


def gemini_frei():
    """Darf die App gerade Gemini fragen? (Tageslimit, Pause nach Fehler)"""
    heute = time.strftime("%Y-%m-%d")
    if _gemini["tag"] != heute:
        _gemini.update(tag=heute, anzahl=0)
    return time.time() >= _gemini["pause_bis"] and _gemini["anzahl"] < GEMINI_PRO_TAG


def _json_aus(text):
    t = (text or "").strip()
    if t.startswith("```"):
        t = t.strip("`")
        t = t[t.find("{"):] if "{" in t else t
    a, b = t.find("{"), t.rfind("}")
    return json.loads(t[a:b + 1] if a >= 0 and b > a else t)


def ha_gemini_json(prompt):
    import ha
    if not ha.verfuegbar() or not _ha_ki():
        raise RuntimeError(_('Gemini via HA not available'))
    with _gemini_lock:
        if not gemini_frei():
            raise RuntimeError(_('Gemini: daily limit reached or paused'))
        warten = _gemini["zuletzt"] + GEMINI_ABSTAND - time.time()
        if warten > 0:
            time.sleep(warten)
        _gemini["zuletzt"] = time.time()
        _gemini["anzahl"] += 1
        try:
            r = ha.dienst("ai_task", "generate_data", {"task_name": "fooodie", "entity_id": _ha_ki(),
                                                        "instructions": prompt}, antwort=True)
        except Exception as e:  # noqa: BLE001 – z. B. Kontingent erschöpft: eine Stunde Ruhe
            _gemini["folge"] = _gemini.get("folge", 0) + 1
            kurz = _gemini["folge"] <= 3 and any(w in str(e) for w in (
                "503", "UNAVAILABLE", "high demand", "overloaded", "timed out", "429", "RESOURCE_EXHAUSTED", "rate"))
            _gemini["pause_bis"] = time.time() + (65 if kurz else 3600)     # Minutengrenze/überlastet: 1 Minute, sonst 1 Stunde
            raise RuntimeError(_('Gemini via HA: %s') % e)
    _gemini["folge"] = 0
    daten = ((r or {}).get("service_response") or {}).get("data")
    return daten if isinstance(daten, dict) else _json_aus(daten)


def frage_json(prompt, bilder=None, eilig=False):
    """Erst Ollama (lokal), dann Gemini über HA, dann Gemini mit eigenem Schlüssel. -> (antwort, quelle).
    eilig: jemand wartet auf das Ergebnis (z. B. Einkaufsliste) – dann zuerst Gemini über HA, solange das Kontingent reicht,
    weil Ollama auf der NAS-CPU Minuten brauchen kann. Bilder gehen nur an Ollama bzw. den eigenen Schlüssel."""
    import anbieter
    wege = [("%s" % x["art"], (lambda p, bilder=None, x=x: anbieter.frage(x, p, bilder))) for x in anbieter.liste()]
    if not bilder and _ha_ki():
        # KI aus Home Assistant: wenn jemand wartet zuerst (schnell), sonst nach den eigenen Anbietern
        wege = ([("ha", ha_gemini_json)] + wege) if (eilig and gemini_frei()) or not wege else (wege + [("ha", ha_gemini_json)])
    rest = _gemini["pause_bis"] - time.time()
    if eilig and not bilder and _ha_ki() and 0 < rest <= 90 and _gemini["anzahl"] < GEMINI_PRO_TAG:
        time.sleep(rest)                  # nur kurz gesperrt: lieber warten als die langsame lokale KI
        wege = [("ha", ha_gemini_json)] + [w for w in wege if w[0] != "ha"]
    fehler = []
    for name, f in wege:
        try:
            return (f(prompt, bilder=bilder) if bilder else f(prompt)), name
        except Exception as e:  # noqa: BLE001 – jede Störung heißt: nächste Möglichkeit
            fehler.append("%s: %s" % (name, e))
            rest = _gemini["pause_bis"] - time.time()
            if eilig and f is ha_gemini_json and 0 < rest <= 90:      # kurz überlastet: einmal warten und nochmal
                time.sleep(rest)
                try:
                    return f(prompt), name
                except Exception as e2:  # noqa: BLE001
                    fehler.append("%s: %s" % (name, e2))
    raise RuntimeError(_('AI not reachable – ') + " | ".join(fehler))


def gemini_schluessel():
    import anbieter
    return next((a["schluessel"] for a in anbieter.liste() if a["art"] == "gemini" and a.get("schluessel")), "")


def google_links(frage):
    """Google-Suche über Gemini („Grounding mit Google Search“). -> Liste von Links (Weiterleitungen von Google)."""
    if not gemini_schluessel():
        raise RuntimeError(_('no GEMINI_KEY set'))
    url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % GEMINI_MODELL
    r = _post(url, {"contents": [{"parts": [{"text": frage}]}], "tools": [{"google_search": {}}]},
              {"x-goog-api-key": gemini_schluessel()}, timeout=120)
    links = []
    for c in r.get("candidates") or []:
        for ch in (c.get("groundingMetadata") or {}).get("groundingChunks") or []:
            u = (ch.get("web") or {}).get("uri")
            if u and u not in links:
                links.append(u)
    return links
