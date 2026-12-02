"""Lokale KI (Ollama auf dem NAS) mit Rücksicht auf andere Nutzer, Gemini als Ausweichlösung."""
import json
import os
import threading
import time
import urllib.request
from i18n import _

def _env(name, default=""):
    """Settings are read on every call, so changes in the app's settings apply at once."""
    return (os.environ.get(name) or default).strip()


CLAUDE_MODEL = "claude-haiku-5-5"
BUSY = os.environ.get("OLLAMA_BUSY_FILE", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
_lock = threading.Lock()
on__wait = lambda: None  # noqa: E731 – setzt essen.py (Fortschrittsanzeige „wartet auf die KI“)


def own_lock_cleanup():
    """Beim Start: eine Busy-Datei mit unserem Namen ist von einem abgebrochenen Lauf liegengeblieben (z. B. Update mitten im Import)."""
    try:
        if os.path.exists(BUSY) and open(BUSY).read().strip() == "fooodie":
            os.remove(BUSY)
            print("liegengebliebene KI-Sperre entfernt", flush=True)
    except OSError:
        pass


class _Lock:
    """Waits while another program holds the shared Ollama busy file (optional), then sets it itself."""

    def __enter__(self):
        _lock.acquire()
        self.own = False
        end_date = time.time() + 600
        while os.path.exists(BUSY) and time.time() < end_date:
            try:
                if time.time() - os.path.getmtime(BUSY) > 900:   # liegengeblieben
                    break
                if open(BUSY).read().strip() == "fooodie":   # unsere eigene – wir halten _lock, also liegengeblieben
                    os.remove(BUSY)
                    break
            except OSError:
                break
            on__wait()
            time.sleep(2)
        try:
            if os.path.isdir(os.path.dirname(BUSY)) and not os.path.exists(BUSY):
                open(BUSY, "w").write("fooodie")
                self.own = True
        except OSError:
            pass
        return self

    def __exit__(self, *a):
        if self.own:
            try:
                os.remove(BUSY)
            except OSError:
                pass
        _lock.release()


def _post(url, data, header=None, timeout=300):
    req = urllib.request.Request(url, json.dumps(data).encode(), {"Content-Type": "application/json", **(header or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def ollama_json(prompt, timeout=300, images=None):
    """bilder: Liste von JPEG/PNG als base64 (gemma3 kann Bilder lesen)."""
    if not _env("OLLAMA_URL"):
        raise RuntimeError("no Ollama address set")
    data = {"model": _env("OLLAMA_MODEL", "gemma3:4b"), "prompt": prompt, "format": "json", "stream": False,
             "options": {"temperature": 0.1, "num_ctx": 8192}}
    if images:
        data["images"] = images
    with _Lock():
        r = _post(_env("OLLAMA_URL").rstrip("/") + "/api/generate", data, timeout=timeout)
    return json.loads(r.get("response") or "{}")


def gemini_json(prompt, images=None):
    if not _env("GEMINI_KEY"):
        raise RuntimeError(_('no GEMINI_KEY set'))
    url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % GEMINI_MODEL
    parts = [{"text": prompt}] + [{"inline_data": {"mime_type": "image/jpeg", "data": b}} for b in images or []]
    r = _post(url, {"contents": [{"parts": parts}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1}},
              {"x-goog-api-key": _env("GEMINI_KEY")}, timeout=180)
    return json.loads(r["candidates"][0]["content"]["parts"][0]["text"])


def claude_json(prompt, images=None):
    """Anthropic Claude (own API key). Answers are asked for as JSON."""
    if not _env("CLAUDE_KEY"):
        raise RuntimeError("no Claude key set")
    content = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b}} for b in images or []]
    content.append({"type": "text", "text": prompt + "\n\nAnswer with the JSON object only."})
    r = _post("https://api.anthropic.com/v1/messages", {"model": CLAUDE_MODEL, "max_tokens": 4096, "temperature": 0.1,
                                                        "messages": [{"role": "user", "content": content}]},
              {"x-api-key": _env("CLAUDE_KEY"), "anthropic-version": "2023-06-01"}, timeout=180)
    return _json_off("".join(t.get("text", "") for t in r.get("content") or [] if t.get("type") == "text"))


# ---- Gemini über Home Assistant (Integration „Google Generative AI“, ai_task) – kein eigener Schlüssel in der App nötig.
# Kostenloser Zugang: sparsam abfragen – Abstand zwischen Anfragen, Tageslimit, nach „zu viele Anfragen“ eine Stunde Pause.
def _ha_ai():
    return _env("AI_HA_ENTITY")
GEMINI_GAP = 8            # Sekunden zwischen zwei Anfragen
GEMINI_PRO_DAY = 120          # höchstens so viele Anfragen am Tag (von dieser App)
_gemini = {"last_used": 0.0, "day": "", "count": 0, "pause_until": 0.0}
_gemini_lock = threading.Lock()


def gemini_free():
    """Darf die App gerade Gemini fragen? (Tageslimit, Pause nach Fehler)"""
    today = time.strftime("%Y-%m-%d")
    if _gemini["day"] != today:
        _gemini.update(day=today, count=0)
    return time.time() >= _gemini["pause_until"] and _gemini["count"] < GEMINI_PRO_DAY


def _json_off(text):
    t = (text or "").strip()
    if t.startswith("```"):
        t = t.strip("`")
        t = t[t.find("{"):] if "{" in t else t
    a, b = t.find("{"), t.rfind("}")
    return json.loads(t[a:b + 1] if a >= 0 and b > a else t)


def ha_gemini_json(prompt):
    import ha
    if not ha.available() or not _ha_ai():
        raise RuntimeError(_('Gemini via HA not available'))
    with _gemini_lock:
        if not gemini_free():
            raise RuntimeError(_('Gemini: daily limit reached or paused'))
        wait = _gemini["last_used"] + GEMINI_GAP - time.time()
        if wait > 0:
            time.sleep(wait)
        _gemini["last_used"] = time.time()
        _gemini["count"] += 1
        try:
            r = ha.call_service("ai_task", "generate_data", {"task_name": "fooodie", "entity_id": _ha_ai(),
                                                        "instructions": prompt}, answer=True)
        except Exception as e:  # noqa: BLE001 – z. B. Kontingent erschöpft: eine Stunde Ruhe
            _gemini["sequence"] = _gemini.get("sequence", 0) + 1
            short = _gemini["sequence"] <= 3 and any(w in str(e) for w in (
                "503", "UNAVAILABLE", "high demand", "overloaded", "timed out", "429", "RESOURCE_EXHAUSTED", "rate"))
            _gemini["pause_until"] = time.time() + (65 if short else 3600)     # Minutengrenze/überlastet: 1 Minute, sonst 1 Stunde
            raise RuntimeError(_('Gemini via HA: %s') % e)
    _gemini["sequence"] = 0
    data = ((r or {}).get("service_response") or {}).get("data")
    return data if isinstance(data, dict) else _json_off(data)


def question_json(prompt, images=None, urgent=False):
    """Erst Ollama (lokal), dann Gemini über HA, dann Gemini mit eigenem Schlüssel. -> (antwort, quelle).
    eilig: jemand wartet auf das Ergebnis (z. B. Einkaufsliste) – dann zuerst Gemini über HA, solange das Kontingent reicht,
    weil Ollama auf der NAS-CPU Minuten brauchen kann. Bilder gehen nur an Ollama bzw. den eigenen Schlüssel."""
    import providers
    ways = [("%s" % x["kind"], (lambda p, images=None, x=x: providers.question(x, p, images))) for x in providers.items()]
    if not images and _ha_ai():
        # KI aus Home Assistant: wenn jemand wartet zuerst (schnell), sonst nach den eigenen Anbietern
        ways = ([("ha", ha_gemini_json)] + ways) if (urgent and gemini_free()) or not ways else (ways + [("ha", ha_gemini_json)])
    rest = _gemini["pause_until"] - time.time()
    if urgent and not images and _ha_ai() and 0 < rest <= 90 and _gemini["count"] < GEMINI_PRO_DAY:
        time.sleep(rest)                  # nur kurz gesperrt: lieber warten als die langsame lokale KI
        ways = [("ha", ha_gemini_json)] + [w for w in ways if w[0] != "ha"]
    error = []
    for name, f in ways:
        try:
            return (f(prompt, images=images) if images else f(prompt)), name
        except Exception as e:  # noqa: BLE001 – jede Störung heißt: nächste Möglichkeit
            error.append("%s: %s" % (name, e))
            rest = _gemini["pause_until"] - time.time()
            if urgent and f is ha_gemini_json and 0 < rest <= 90:      # kurz überlastet: einmal warten und nochmal
                time.sleep(rest)
                try:
                    return f(prompt), name
                except Exception as e2:  # noqa: BLE001
                    error.append("%s: %s" % (name, e2))
    raise RuntimeError(_('AI not reachable – ') + " | ".join(error))


def gemini_key():
    import providers
    return next((a["key"] for a in providers.items() if a["kind"] == "gemini" and a.get("key")), "")


def google_left(question):
    """Google-Suche über Gemini („Grounding mit Google Search“). -> Liste von Links (Weiterleitungen von Google)."""
    if not gemini_key():
        raise RuntimeError(_('no GEMINI_KEY set'))
    url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % GEMINI_MODEL
    r = _post(url, {"contents": [{"parts": [{"text": question}]}], "tools": [{"google_search": {}}]},
              {"x-goog-api-key": gemini_key()}, timeout=120)
    left = []
    for c in r.get("candidates") or []:
        for ch in (c.get("groundingMetadata") or {}).get("groundingChunks") or []:
            u = (ch.get("web") or {}).get("uri")
            if u and u not in left:
                left.append(u)
    return left
