# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Local AI (Ollama on the NAS) with consideration for other users, Gemini as a fallback."""
import json
import os
import pathlib
import re
import threading
import time
import urllib.request
from typing import Any, Callable, TypedDict
from i18n import _
import net
import runtime

def _env(name, default=""):
    """Settings are read on every call, so changes in the app's settings apply at once."""
    return (runtime.get(name) or default).strip()


CLAUDE_MODEL = "claude-haiku-5-5"
BUSY = runtime.get("OLLAMA_BUSY_FILE", "")
GEMINI_MODEL = runtime.get("GEMINI_MODEL", "gemini-2.5-flash")
_lock = threading.Lock()
LOCK_WAIT = 1800         # seconds a question waits for the one before: its own wait for the busy file (600) and the longest
                         # answer (net.SERVICE_DEADLINE × 300) – slow models keep all the time they have
def idle():
    """Nothing to show while waiting for the AI (the default of on__wait)."""


on__wait = idle          # replaced by an import job while it runs (progress “waiting for the AI”), then put back


def own_lock_cleanup():
    """At start: a busy file with our name was left behind by an interrupted run (e.g. an update in the middle of an import)."""
    try:
        if os.path.exists(BUSY) and pathlib.Path(BUSY).read_text().strip() == "fooodie":
            os.remove(BUSY)
            print("liegengebliebene KI-Sperre entfernt", flush=True)
    except OSError:
        pass


class BusyLock:
    """Waits while another program holds the shared Ollama busy file (optional), then sets it itself."""

    def __enter__(self):
        if not _lock.acquire(timeout=LOCK_WAIT):        # the next AI is asked instead
            raise RuntimeError(_("Too many requests at once – please try again in a moment."))
        self.own = False
        try:
            return self._wait()
        except BaseException:          # never left locked (every later AI call would wait for good – Gemini 3.1)
            self.__exit__()
            raise

    def _wait(self):
        end_date = time.time() + 600
        while True:
            while os.path.exists(BUSY) and time.time() < end_date:
                try:
                    if time.time() - os.path.getmtime(BUSY) > 900:   # left behind
                        break
                    if pathlib.Path(BUSY).read_text().strip() == "fooodie":   # our own – we hold _lock, so it was left behind
                        os.remove(BUSY)
                        break
                except OSError:
                    break
                on__wait()
                time.sleep(2)
            try:
                if os.path.isdir(os.path.dirname(BUSY)) and not os.path.exists(BUSY):
                    with open(BUSY, "x") as f:      # "x": never take over a file another program just made
                        self.own = True             # ours from here on: removed on exit even if the write fails
                        f.write("fooodie")
            except FileExistsError:                 # another program was faster: wait for it again
                if time.time() < end_date:
                    continue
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
    return json.loads(net.service(req, timeout).decode())


def ollama_json(prompt, timeout=300, images=None):
    """images: list of JPEG/PNG as base64 (gemma3 can read images)."""
    if not _env("OLLAMA_URL"):
        raise RuntimeError("no Ollama address set")
    data = {"model": _env("OLLAMA_MODEL", "gemma3:4b"), "prompt": prompt, "format": "json", "stream": False,
             "options": {"temperature": 0.1, "num_ctx": 8192}}
    if images:
        data["images"] = images
    with BusyLock():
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


# ---- Gemini via Home Assistant (integration “Google Generative AI”, ai_task) – no key of its own needed in the app.
# Free access: ask sparingly – gap between requests, daily limit, an hour's pause after “too many requests”.
def _ha_ai():
    return _env("AI_HA_ENTITY")


def configured():
    """Is any AI set up (an own provider or the AI from Home Assistant)? Without one the card hides its AI buttons."""
    import providers
    return bool(providers.items() or _ha_ai())
SUSPICIOUS = re.compile(r'[{}"\[\]<>`]|:\s*\S|ignore|instruction|anweisung|prompt', re.I)


def page_text(text, size):
    """Text of an imported web page for a prompt that covers several recipes (F24, F32): only if it looks like a title
    or an ingredient. Text with JSON, quotes or words that address the AI is left out, so one recipe cannot steer the
    answer for the others."""
    text = str(text or "")[:size]
    return "" if SUSPICIOUS.search(text) else text


GEMINI_GAP = 8            # seconds between two requests
GEMINI_PRO_DAY = 120          # at most this many requests per day (from this app)


class _GeminiUse(TypedDict):
    last_used: float
    day: str
    count: int
    pause_until: float
    sequence: int


_gemini: _GeminiUse = {"last_used": 0.0, "day": "", "count": 0, "pause_until": 0.0, "sequence": 0}
_gemini_lock = threading.Lock()


def gemini_free():
    """May the app ask Gemini right now? (daily limit, pause after an error)"""
    today = time.strftime("%Y-%m-%d")
    if _gemini["day"] != today:
        _gemini.update({"day": today, "count": 0})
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
        except ha.ERRORS as e:          # e.g. quota used up: an hour of rest
            if not ha.available():       # the integration was unloaded meanwhile: no pause for the one loaded next
                raise RuntimeError(_('Gemini via HA not available')) from e
            _gemini["sequence"] += 1
            short = _gemini["sequence"] <= 3 and any(w in str(e) for w in (
                "503", "UNAVAILABLE", "high demand", "overloaded", "timed out", "429", "RESOURCE_EXHAUSTED", "rate"))
            _gemini["pause_until"] = time.time() + (65 if short else 3600)     # minute limit/overloaded: 1 minute, otherwise 1 hour
            raise RuntimeError(_('Gemini via HA: %s') % e) from e
    _gemini["sequence"] = 0
    data = ((r or {}).get("service_response") or {}).get("data")
    return data if isinstance(data, dict) else _json_off(data)


class NoAnswer(RuntimeError):
    """No AI answered: none is set up, or none was reachable."""


class Unusable(RuntimeError):
    """An AI answered, but nothing can be done with it: the next one is asked."""


def label(source):
    """The name of an AI for people (source: as question_json gives it)."""
    import providers
    if source != "ha":
        return providers.KINDS[source][0].split(" (")[0] if source in providers.KINDS else str(source)
    return "Google Gemini (Home Assistant)" if re.search("google|gemini", _ha_ai(), re.I) else _('AI from Home Assistant')


def _ask(name, f, prompt, images, check):
    """The answer of one AI, looked at by check – what it cannot use counts as no answer (Unusable)."""
    try:
        answer = f(prompt, images=images) if images else f(prompt)
    except json.JSONDecodeError as e:
        raise Unusable("%s: %s" % (name, _('no JSON in the answer'))) from e
    if check:
        try:
            check(answer)
        except (Unusable, ValueError) as e:
            raise Unusable("%s: %s" % (name, e)) from e
    return answer


def has(key, kind=list):
    """A check for question_json: the answer is an object with this field of this kind."""
    def check(answer):
        if not isinstance(answer, dict) or not isinstance(answer.get(key), kind):
            raise Unusable(_('an answer of another form'))
    return check


def about(names):
    """A check for question_json: the answer is an object about at least one of these names (upper or lower case)."""
    asked = {str(n).strip().lower() for n in names}

    def check(answer):
        if not isinstance(answer, dict) or not asked & {str(k).strip().lower() for k in answer}:
            raise Unusable(_('an answer of another form'))
    return check


def question_json(prompt, images=None, urgent=False, check=None, change=None):
    """Ollama (local) first, then Gemini via HA, then Gemini with our own key. -> (answer, source).
    check(answer): raises Unusable or ValueError if nothing can be done with the answer – then the next AI gets the same
    prompt, each at most once. change(name): called before another AI tries it. Unusable if at least one answered, but none
    of use; NoAnswer if none answered.
    urgent: someone is waiting for the result (e.g. shopping list) – then Gemini via HA first while the quota lasts,
    because Ollama on the NAS CPU can take minutes. Images only go to Ollama or our own key."""
    import providers
    ways: list[tuple[str, Callable[..., Any]]] = [("%s" % x["kind"], (lambda p, images=None, x=x: providers.question(x, p, images))) for x in providers.items()]
    if not images and _ha_ai():
        # AI from Home Assistant: first if someone is waiting (fast), otherwise after our own providers
        ways = ([("ha", ha_gemini_json)] + ways) if (urgent and gemini_free()) or not ways else (ways + [("ha", ha_gemini_json)])
    rest = _gemini["pause_until"] - time.time()
    if urgent and not images and _ha_ai() and 0 < rest <= 90 and _gemini["count"] < GEMINI_PRO_DAY:
        time.sleep(rest)                  # only locked briefly: rather wait than use the slow local AI
        ways = [("ha", ha_gemini_json)] + [w for w in ways if w[0] != "ha"]
    if not ways:          # nothing that can answer this: say why and where, not an empty “not reachable – ”
        if images and _ha_ai():          # only the AI from Home Assistant, which gets no pictures
            raise NoAnswer(_('Photos and PDFs need an AI of your own that reads pictures – the AI from Home Assistant '
                             'cannot. Add one in the settings under “Planning & AI”.'))
        raise NoAnswer(_('No AI set up – choose one in the settings under “Planning & AI”.'))
    error: list[str] = []
    unusable = False
    for i, (name, f) in enumerate(ways):
        if i and change:
            change(label(name))
        try:
            return _ask(name, f, prompt, images, check), name
        except Unusable as e:           # it answered: not asked a second time
            unusable = True
            error.append(str(e))
            print(_('Unusable AI answer – %s') % e, flush=True)
        except providers.ERRORS as e:   # every failure means: next option
            error.append("%s: %s" % (name, e))
            rest = _gemini["pause_until"] - time.time()
            if urgent and f is ha_gemini_json and 0 < rest <= 90:      # briefly overloaded: wait once and try again
                time.sleep(rest)
                try:
                    return _ask(name, f, prompt, None, check), name
                except providers.ERRORS as e2:
                    unusable = unusable or isinstance(e2, Unusable)
                    error.append("%s: %s" % (name, e2))
    if unusable:
        raise Unusable(" | ".join(error))
    raise NoAnswer(_('AI not reachable – ') + " | ".join(error))


def gemini_key():
    import providers
    return next((a["key"] for a in providers.items() if a["kind"] == "gemini" and a.get("key")), "")


def google_left(question):
    """Google search via Gemini (“grounding with Google Search”). -> list of links (redirects from Google)."""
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
