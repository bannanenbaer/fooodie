# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fooodie in further languages: the AI configured in the app translates all interface texts from English.

Files under /data/languages/:
  <code>.json       translated by the AI   {english: translation}
  <code>.hand.json  changed by hand        (wins over the AI and survives a new AI run)
  _js.json          texts of the card (sent by the card, the server cannot read them itself)
Shipped with the app: languages/<code>.json (works without any AI; fills gaps of an AI run, hand edits go on top).
Placeholders ({0}, %s, %d, %(name)s) must survive, otherwise the English text is kept.
"""
import json
import os
import re
import threading
import time
from typing import Any, TypedDict
import runtime
from i18n import _

FOLDER = runtime.get("FOOODIE_LANGUAGES", "/data/languages")
WITH = runtime.get("FOOODIE_LANGUAGES_APP", os.path.join(os.path.dirname(os.path.abspath(__file__)), "languages"))
PACKAGE = 25
NAMES = {"fr": "French", "es": "Spanish", "it": "Italian", "nl": "Dutch", "pl": "Polish", "pt": "Portuguese", "sv": "Swedish",
         "there": "Danish", "nb": "Norwegian (Bokmål)", "no": "Norwegian", "fi": "Finnish", "cs": "Czech", "sk": "Slovak",
         "hu": "Hungarian", "tr": "Turkish", "el": "Greek", "ro": "Romanian", "hr": "Croatian", "sl": "Slovenian",
         "uk": "Ukrainian", "ru": "Russian", "bg": "Bulgarian", "lt": "Lithuanian", "lv": "Latvian", "et": "Estonian",
         "ca": "Catalan", "is": "Icelandic", "yes": "Japanese", "zh": "Chinese (simplified)", "ko": "Korean", "he": "Hebrew",
         "ar": "Arabic", "hi": "Hindi", "id": "Indonesian", "vi": "Vietnamese", "th": "Thai", "de": "German", "en": "English"}
# key terms: translated once first and then given to every package – so “plan” is called the same everywhere
TERMS = ["plan", "week", "vote", "voting", "suggestion", "recipe", "recipes", "shopping list", "pantry", "ingredients", "steps",
            "servings", "AI", "AI plan", "settings", "sidebar", "admin", "device", "dish", "starter", "side dish", "dessert",
            "activity", "leftovers", "eating out", "rating", "import", "preview", "bookmarklet", "network storage", "API key"]
SALUTATION = ("Address the user informally and ALWAYS the same way: the informal singular (French “tu”, Spanish “tú”, Italian “tu”, "
          "Dutch “je”, Portuguese “tu/você” as usual in the country, Polish “ty”) – never the formal form (no “vous”, “usted”, “Lei”, “u”). "
          "Short button texts use the infinitive or imperative in the same informal form.")
_SPACE = re.compile(r"\{\d+\}|%\(\w+\)[sd]|%[sd]")
# markup must never come from a translation (AI or by hand) – real HTML tags only, “<port>”-style placeholders may be translated
_TAG = re.compile(r"</?(?:"
                  r"a|b|i|u|s|em|strong|small|big|br|hr|span|div|p|code|pre|ul|ol|li|img|script|style|iframe|frame|svg|"
                  r"math|object|embed|form|input|button|textarea|select|option|link|meta|base|body|head|html|title|"
                  r"table|tr|td|th|h[1-6]|video|audio|source|details|summary|template|label|font|center|marquee|"
                  r"noscript|xmp|plaintext|!--|!doctype"
                  r")(?=[\s/>])[^<>]*>?"
                  r"|<[a-z][\w-]*[\s/][^<>]*=[^<>]*>?", re.I)      # any element with attributes (onclick=…) counts as markup too


# Markdown links and pictures and web addresses: these texts also go into Home Assistant's notifications
_LINK = re.compile(r"\]\s*[(\[:]|!\[|://|www\.|javascript:", re.I)


def _same_markup(en, tr):
    tr = str(tr or "")
    return _TAG.findall(en) == _TAG.findall(tr) and not set(_links(tr)) - set(_links(en))


def _links(text):
    return [re.sub(r"\s", "", x.lower()) for x in _LINK.findall(text)]


# every conversion the % operator knows, with flags, width and precision
_CONVERSION = re.compile(r"%(?:\(\w+\))?[#0\- +]*(?:\*|\d+)?(?:\.(?:\*|\d+)?)?[hlL]?[a-zA-Z%]")


def _same_placeholders(en, tr):
    """The same placeholders – and in a text that is filled in with %, the same conversions: unnamed ones in the same
    order (each gets its value by its place), named ones in any."""
    if sorted(_SPACE.findall(en)) != sorted(_SPACE.findall(tr)):
        return False
    a, b = _CONVERSION.findall(en), _CONVERSION.findall(tr)
    if not any(x in ("%s", "%d") or x.startswith("%(") or "." in x for x in a):     # “3.5 %”: a percent sign, never filled in
        return True
    if tr.count("%") != sum(2 if x == "%%" else 1 for x in b):          # a stray % would break the formatting
        return False
    named = "%(" in en
    return (sorted(a) == sorted(b)) if named else a == b


def _usable(en, tr):
    """May this text stand in for the English one? Checked when it comes from the AI or by hand, and again when read."""
    return _same_markup(en, tr) and _same_placeholders(en, str(tr or ""))


_lock = threading.Lock()
_files = threading.RLock()              # one writer at a time: jobs of two languages share _js.json, two people edit one language
_state: dict[str, dict[str, Any]] = {}  # code -> {running, done, total, error}
_cache: dict[str, tuple[float, dict[str, str]]] = {}  # code -> (mtime, dict)


def valid(code):
    return bool(re.fullmatch(r"[a-z]{2,3}", str(code or "")))


def name(code):
    return NAMES.get(code, code)


def safe_path(folder, code, suffix):
    """<folder>/<code><suffix> for a language code – checked so that the path can never leave the folder."""
    if not valid(code) or suffix not in SUFFIXES:
        raise ValueError("invalid language code")
    base = os.path.realpath(folder)
    path = os.path.realpath(os.path.join(base, code + suffix))
    if not path.startswith(base + os.sep):
        raise ValueError("invalid language code")
    return path


SUFFIXES = (".json", ".hand.json", ".glossary.json", ".left.json", "_assist.json")


def _path(code, kind=""):
    return safe_path(FOLDER, code, kind + ".json")


def _load(path):
    """The stored texts – {} if there are none; OSError if they are there but cannot be read (then never write over them)."""
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except (FileNotFoundError, ValueError):
        return {}
    return {str(k): str(v) for k, v in d.items()} if isinstance(d, dict) else {}


def _read(path):
    try:
        return _load(path)
    except OSError:
        return {}


def _write(path, d):
    os.makedirs(FOLDER, exist_ok=True)
    tmp = path + ".neu"
    with _files:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=0, sort_keys=True)
        os.replace(tmp, path)


def _codes(folder):
    try:
        return {n[:-5] for n in os.listdir(folder) if re.fullmatch(r"[a-z]{2,3}\.json", n)}
    except OSError:
        return set()


def present():
    """Languages with a translation (except en/de, which are built in): shipped ones and those translated by the AI."""
    return sorted(_codes(FOLDER) | _codes(WITH))


def bundled(code):
    """The translation shipped with the app (e.g. Spanish) – {english: text}."""
    return _read(safe_path(WITH, code, ".json")) if valid(code) else {}


def texts(code):
    """Translation (AI + by hand) – for the card and for _()."""
    if not valid(code) or code in ("en", "de"):
        return {}
    try:
        stamp = max(os.path.getmtime(p) for p in (_path(code), _path(code, ".hand"), safe_path(WITH, code, ".json"))
                      if os.path.exists(p))
    except ValueError:
        return {}
    old = _cache.get(code)
    if old and old[0] == stamp:
        return old[1]
    d = _read(_path(code))
    d.update(bundled(code))          # the shipped (checked) translation comes before an AI run
    d.update({k: v for k, v in _read(_path(code, ".hand")).items() if v})
    d = {k: edge(k, v) for k, v in d.items() if v and _usable(k, v)}
    _cache[code] = (stamp, d)
    return d


CARD = runtime.get("FOOODIE_CARD", os.path.join(os.path.dirname(os.path.abspath(__file__)), "card.js"))


class _CardTexts(TypedDict):
    ts: float | None
    texts: set[str]


_card: _CardTexts = {"ts": None, "texts": set()}


def cards_texts(path=None):
    """The texts of the card (keys of FOOODIE_DE in card.js) – read by the server itself so that nothing gets outdated."""
    path = path or CARD
    try:
        ts = os.path.getmtime(path)
    except OSError:
        return set()
    if path == CARD and _card["ts"] == ts:
        return _card["texts"]
    with open(path, encoding="utf-8") as f:
        js = f.read()
    a = js.find("const FOOODIE_DE = {")
    parts = [js[a:js.find("\n};", a)]] if a >= 0 else []
    parts += re.findall(r"^Object\.assign\(FOOODIE_DE, (\{.*\})\);$", js, re.M)
    pair = re.compile(r'"((?:[^"\\]|\\.)*)"\s*:\s*"(?:[^"\\]|\\.)*"')
    texts = {json.loads('"%s"' % k) for t in parts for k in pair.findall(t)}
    texts = {t for t in texts if t.strip()}
    if path == CARD:
        _card.update({"ts": ts, "texts": texts})
    return texts


def sources(js_texts=None):
    """All English texts: those of the server (keys of de.json) and those of the card (from card.js; otherwise the ones
    last sent by the card)."""
    from i18n import _DE
    if js_texts:
        _write(os.path.join(FOLDER, "_js.json"), {str(t)[:2000]: "" for t in js_texts if isinstance(t, str) and t.strip()})
    js = cards_texts() or set(_read(os.path.join(FOLDER, "_js.json")))
    return sorted(set(_DE) | js)


def edge(en, t):
    """Spaces and line breaks at the beginning and end as in the original (texts are joined together)."""
    return en[:len(en) - len(en.lstrip())] + t.strip() + en[len(en.rstrip()):]


def _fits(en, tr):
    return isinstance(tr, str) and tr.strip() and _usable(en, tr)


# ---------------------------------------------------------------- check: does the translation fit?
# formal address (the app uses the informal one): a hit is a hint, not an error
FORMAL = {"fr": r"\b(?:vous|votre|vos)\b", "es": r"\b(?:usted|ustedes|su receta)\b", "it": r"(?<=\w )\b(?:Lei|Suo|Sua|Suoi|Sue)\b",
           "nl": r"\b(?:u|uw)\b", "pt": r"\b(?:o senhor|a senhora|vocês)\b", "pl": r"\b(?:Pan|Pani|Państwo)\b",
           "cs": r"\b(?:Vy|Vás|Vám|Váš)\b", "sv": r"\bNi\b", "there": r"\bDe\b(?= )", "nb": r"\bDem\b", "ru": r"\b(?:Вы|Вас|Вам|Ваш)\b",
           "uk": r"\b(?:Ви|Вас|Вам|Ваш)\b", "tr": r"\b(?:Siz|Sizin)\b", "el": r"\bΕσείς\b"}
# languages with their own script: without a single character of that script the text is not translated
FONT = {"yes": "[\u3040-\u30ff\u4e00-\u9fff]", "zh": "[\u4e00-\u9fff]", "ko": "[\uac00-\ud7af]", "ru": "[\u0400-\u04ff]",
           "uk": "[\u0400-\u04ff]", "bg": "[\u0400-\u04ff]", "sr": "[\u0400-\u04ffa-z]", "el": "[\u0370-\u03ff]",
           "he": "[\u0590-\u05ff]", "ar": "[\u0600-\u06ff]", "fa": "[\u0600-\u06ff]", "ur": "[\u0600-\u06ff]",
           "hi": "[\u0900-\u097f]", "bn": "[\u0980-\u09ff]", "ta": "[\u0b80-\u0bff]", "te": "[\u0c00-\u0c7f]", "th": "[\u0e00-\u0e7f]",
           "ka": "[\u10a0-\u10ff]", "hy": "[\u0530-\u058f]"}
_EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u23F0-\u23FF]")
# proper names may stay the same (products, dishes)
NAMES_RE = re.compile(r"Home Assistant|Fooodie|Google Gemini|Gemini|Google|Anthropic|Claude|OpenAI|OpenRouter|Ollama|Mealie|"
                      r"Pollinations|Open Food Facts|Chili sin carne|LM Studio|LocalAI|Bring!|Todoist|\bHA\b|\bAPI\b|\bvia\b")
HARD = ("empty", "placeholder", "font", "markup")          # such a thing is not taken over at all
REASONS = ("empty", "placeholder", "font", "markup", "untranslated", "salutation", "emoji", "breaks", "length")


def technical(en):
    """Instructions to the AI, HTML, bookmarklet code: deliberately stay (almost) English."""
    return bool(re.search(r"javascript:|<!doctype|Answer ONLY|answer only as|^fooodie[ /]|\{\"", en))


def verify(code, en, text):
    """Reasons why a translation does not fit (empty = fits)."""
    if not _same_markup(en, text):
        return ["markup"]
    if technical(en):
        return []
    t = str(text or "")
    if not t.strip():
        return ["empty"]
    g = []
    if not _same_placeholders(en, t):
        g.append("placeholder")
    if code in FONT and re.search(r"[A-Za-z]{3}", en) and not re.search(FONT[code], t):
        g.append("font")
    elif t.strip() == en.strip() and len(re.findall(r"[A-Za-z]{2,}", NAMES_RE.sub(" ", en))) >= 3:
        g.append("untranslated")
    if code in FORMAL and re.search(FORMAL[code], t):
        g.append("salutation")
    if set(_EMOJI.findall(en)) - set(_EMOJI.findall(t)):
        g.append("emoji")
    if en.count("\n") != t.count("\n"):
        g.append("breaks")
    if len(t) > 2.5 * len(en) + 20:
        g.append("length")
    return g


def check(code):
    """Check all texts of a language -> [{en, text, reasons, manual, with}] (only those with a hint)."""
    t = texts(code)
    manual, with_ = _read(_path(code, ".hand")), bundled(code)
    if valid(code) and code not in ("en", "de"):      # also the stored texts texts() leaves out (wrong markup)
        raw = _read(_path(code))
        raw.update(with_)
        raw.update({k: v for k, v in manual.items() if v})
        t = {**{k: v for k, v in raw.items() if v}, **t}
    res = []
    for en in sources():
        if en not in t:
            continue
        g = verify(code, en, t[en])
        if g:
            res.append({"en": en, "text": t[en], "reasons": g, "manual": en in manual, "with_": en in with_ and en not in manual})
    return res


def state(code):
    s = dict(_state.get(code) or {})
    q = sources()
    done = len([t for t in q if t in texts(code)])
    s.update(total=len(q), done=done, name=name(code))
    s.setdefault("running", False)
    renewed = s.pop("renewed", None)
    if s["running"] and renewed is not None:
        s["done"] = renewed
    if not s["running"]:
        s["hints"] = len(check(code))
    return s


class NotStarted(RuntimeError):
    """No worker took the job (Home Assistant is stopping)."""


def launch(code, js_texts=None, question=None, new=False, only_hints=False):
    """Start the translation in the background (only what is missing; new=True: everything except texts changed by hand).
    ask(prompt) -> (dict, source) – default: ai.question_json."""
    if not valid(code) or code in ("en", "de"):
        raise ValueError("Unknown language code.")
    with _lock:
        if (_state.get(code) or {}).get("running"):
            return state(code)
        mine = _state[code] = {"running": True, "error": None, "start": time.time()}
    # a start that gets no worker must not leave it “running” for good (Codex 23); mine: the state of this start – a later
    # one has its own, which a late cancel of this one must not end
    busy = _("Too many requests at once – please try again in a moment.")
    if not runtime.spawn_or(lambda: mine.update(running=False, error=busy), _job, mine, code, js_texts, question, new, only_hints):
        raise NotStarted("the translation could not be started – Home Assistant is stopping")
    return state(code)


def _job(mine, code, js_texts, question, new, only_hints):
    """In the worker: the files are changed only once the job really runs – a start that never gets a worker keeps them."""
    texts = None
    try:
        texts = _prepare(code, js_texts, new, only_hints)
    except (RuntimeError, OSError, ValueError) as e:
        mine["error"] = str(e)[:300]
    finally:
        if texts is None:
            mine["running"] = False
    if texts is not None:
        _run(code, texts, question, only_hints, anew=new or only_hints)


def _prepare(code, js_texts, new, only_hints):
    """The texts to translate (new: all again, only_hints: those with a hint) – what is stored stays in use until its
    new translation is there: without an AI, or when a run breaks off, nothing is lost."""
    with_ = bundled(code)             # shipped texts come before the AI's: translating them would change nothing
    texts = [t for t in sources(js_texts) if t not in with_]
    if new:
        # the old version goes into the backup, text by text
        for p in (_path(code), _path(code, ".glossary")):
            if os.path.exists(p):
                _write(p + ".alt", {**_load(p + ".alt"), **_load(p)})
    if only_hints:                  # translate again only the texts with a hint (not those changed by hand)
        texts = [h["en"] for h in check(code) if not h["manual"] and not h["with_"]]
    return texts


def _passes(code: str, en: str, tr: str) -> bool:
    """A translation that can be taken over: no hard defect."""
    return bool(_fits(en, tr)) and not set(verify(code, en, tr)) & set(HARD)


def _run(code, texts, question, retry=False, anew=False):
    """anew: also the texts that have a translation (retry: with the hint that they failed a check)."""
    if question is None:
        import ai

        def ask(p, wanted):
            faulty = []                    # translations, but each with a defect: only if no AI has a better one

            def usable(a):                 # {"error": "busy"} is an object, too, but no translation
                a = a if isinstance(a, dict) else {}
                there = [en for en in wanted if isinstance(a.get(en), str) and a[en].strip()]
                if not any(_passes(code, en, a[en]) for en in there):
                    if there:
                        faulty.append(a)
                    raise ai.Unusable(_("an answer of another form"))
            try:
                return ai.question_json(p, urgent=True, check=usable)      # AI in HA first (faster than a small local model)
            except ai.Unusable:            # from none of the AIs: once more with a hint, or these texts stay missing
                return (faulty[0] if faulty else None), ""
    else:
        def ask(p, wanted):
            return question(p)
    try:
        d = _load(_path(code))
        pending = [t for t in texts if anew or not (d.get(t) and _usable(t, d[t]))]   # rejected: translate again
        left: dict[str, str] = {}
        if anew and not retry:                    # “everything again” broke off last time: first what it did not reach
            left = _read(_path(code, ".left"))
            pending.sort(key=lambda t: t not in left)
        terms = _read(_path(code, ".glossary"))
        if pending and (not terms or (anew and not retry)):       # started over: new terms, the old ones if none come
            try:
                answer, _source = ask("Translate these terms of “Fooodie”, a family meal-planning app, from English into %s. "
                                     "Pick the most natural everyday word for a family app and keep it short.\n"
                                     "Answer ONLY as a JSON object {\"English term\": \"translation\"}.\nTerms:\n%s"
                                     % (name(code), json.dumps(TERMS, ensure_ascii=False)), TERMS)
            except RuntimeError:          # it also works without a glossary
                answer = None
            if isinstance(answer, dict):
                terms = {k: str(v).strip() for k, v in answer.items() if k in TERMS and isinstance(v, str) and v.strip()} or terms
                _write(_path(code, ".glossary"), terms)
        glossary = "; ".join("%s = %s" % (k, v) for k, v in sorted(terms.items()))
        packages = [(pending[i:i + PACKAGE], retry) for i in range(0, len(pending), PACKAGE)]
        n = 0
        fresh: set[str] = set()
        asked: set[str] = set()
        if anew and not retry:
            _state[code]["renewed"] = 0           # the progress shown: the old texts are all still there
        while packages:
            package, again = packages.pop(0)
            n += 1
            prompt = ("Translate these user-interface texts of “Fooodie”, a family meal-planning app for Home Assistant, from English "
                      "into %s. Use the informal, friendly tone of a family app and short words that fit on buttons. Keep emoji, "
                      "punctuation, line breaks and placeholders such as {0}, %%s, %%d exactly. Do not translate the name Fooodie or "
                      "Home Assistant.\n%s\nUse these terms consistently: %s.\n%sAnswer ONLY as a JSON object {\"English text\": \"translation\"} "
                      "with exactly the texts given.\nTexts:\n%s" % (
                          name(code), SALUTATION, glossary or "-",
                          "These texts were translated before but failed a check (formal address, left in English, wrong script, "
                          "placeholders or emoji missing, far too long) – translate them carefully.\n" if again else "",
                          json.dumps(package, ensure_ascii=False, indent=0)))
            answer, _source = ask(prompt, package)
            asked.update(package)
            bad = []
            if isinstance(answer, dict):
                for en in package:
                    t = answer.get(en)
                    if isinstance(t, str) and _passes(code, en, t):
                        d[en] = t.strip()
                        fresh.add(en)
                    else:
                        bad.append(en)
            if bad and not again:          # what fails the check goes back to the AI once with a hint
                packages.append((bad, True))
            _write(_path(code), d)
            _state[code]["done_packages"] = n
            if "renewed" in _state[code]:
                _state[code]["renewed"] = len(fresh)
                # broken off once more before those were through: they stay the first ones (one asked for that got no
                # usable answer is through as well: it would hold up the others for good)
                behind = [t for t in pending if t not in asked]
                _write(_path(code, ".left"), dict.fromkeys([t for t in behind if t in left] or behind, ""))
        rest = [t for t in pending if t not in fresh] if anew else []       # no usable answer for them: no success
        kept = sum(1 for t in rest if d.get(t))
        if rest:
            _state[code]["error"] = " · ".join(filter(None, [
                _("%d texts kept their old translation") % kept if kept else "",
                _("%d texts are still missing") % (len(rest) - kept) if len(rest) > kept else ""]))
    # what was translated so far stays: “missing texts” continues there, “everything again” with what it did not reach
    except (RuntimeError, OSError, ValueError) as e:
        _state[code]["error"] = str(e)[:300]
    finally:
        _state[code]["running"] = False


def edit(code, changes):
    """Changed by hand: {english: text} (empty = the AI translation again)."""
    if not valid(code) or code in ("en", "de") or not isinstance(changes, dict):
        raise ValueError("Invalid change.")
    with _files:                        # read, changed and written as one – not at all if the file cannot be read
        manual = _load(_path(code, ".hand"))
        for en, new in list(changes.items())[:2000]:
            new = str(new or "").strip()[:2000]
            if not new:
                manual.pop(en, None)
            elif _fits(en, new):
                manual[en] = new
            else:
                raise ValueError("Placeholders such as {0} or %s must stay in the text, and nothing like a link, HTML or "
                                 "another percent sign may be added: " + en[:80])
        _write(_path(code, ".hand"), manual)
        if not os.path.exists(_path(code)):
            _write(_path(code), {})
    _cache.pop(code, None)
    return items(code)


def items(code):
    """For editing: all texts with translation and whether changed by hand."""
    ai_d, manual, with_ = _read(_path(code)), _read(_path(code, ".hand")), bundled(code)
    return {"code": code, "name": name(code), "state": state(code), "bundled": bool(with_),
            "texts": [{"en": t, "text": manual.get(t) or with_.get(t) or ai_d.get(t) or "", "manual": t in manual} for t in sources()]}
