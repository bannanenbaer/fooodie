# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fooodie on the HA voice assistant (Assist): “What's for dinner today?”, cooking by voice, shopping list, plan, voting.

The app creates the automation “Fooodie – voice assistant” in HA itself (setting “voice_assistant”), with sentence triggers in all
built-in languages and – written and checked by the AI – in the AI-translated ones. HA recognises the sentence and sends intent,
slots, language and the run id via rest_command.fooodie_post to /assist; HA reads the answer aloud.

Who is speaking: a speaker does not know the person – it counts as the household (may suggest, swap, fill the shopping list).
The person only counts if HA records it in the trace of this automation; a user id sent along could be forged.
"""
import collections
import datetime as dt
import difflib
import io
import json
import os
import re
import secrets
import threading
import time
import unicodedata
from typing import Any

import assist_sentences as S
import i18n
import plan
import db as db
from i18n import _
import runtime

AUTOMATION = "fooodie_voice_assistant"
HOUSEHOLD = plan.HOUSEHOLD
COOK_APPLIES = 6 * 3600
ON_ITS_WAY = 180               # seconds a request of a card may take (card.js _fetchApi)
OWN_SESSIONS = 50              # voice sessions one person, or the household, can have at a time
# open cooking pages by _ui_key, voice sessions by (device, who started it: None for the household). Several
# people can speak to the same device, so the device alone does not say whose session it is
_cook: dict[str | tuple[str, str | None], dict[str, Any]] = {}
_closed: dict[tuple[str, str], float] = {}      # cooking modes closed a moment ago (_ui_key, session), and when
_lock = threading.Lock()
# what was said about an open cooking page, for cards that ask (heard): Home Assistant lets only administrators follow
# an app's own events. Each person has a list of their own (None: the household), so nobody pushes out what others
# have not heard yet.
# Each entry: its number, what the card is told, when it was said (time.monotonic: the clock may be set back).
_said: dict[str | None, collections.deque[tuple[int, dict[str, Any], float]]] = {}
_run = secrets.token_hex(8)        # this start of the app: the numbers begin anew with each (see _place)
_state = {"running": False, "message": "", "languages": []}


class Error(Exception):
    pass


# ---------------------------------------------------------------- languages (built in + AI)
def _ai_file(code):
    import translation
    return translation.safe_path(translation.FOLDER, code, "_assist.json")


def _ai_read(code):
    try:
        with io.open(_ai_file(code), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def sentences(code):
    return S.SENTENCES.get(code) or _ai_read(code).get("sentences") or {}


def days(code):
    return S.DAYS.get(code) or _ai_read(code).get("days") or S.DAYS["en"]


def _flat(s):
    s = unicodedata.normalize("NFKD", str(s or "").lower().replace("ß", "ss"))
    return " ".join(re.sub(r"[^a-z0-9' -]+", " ", "".join(c for c in s if not unicodedata.combining(c))).split())


def date_off(text, code=None, today=None):
    """“today”, “morgen”, “mañana”, “le vendredi”, “next Monday” … -> date (None = not recognised)."""
    today = today or plan.today()
    t = _flat(text)
    if not t:
        return today
    row = [code] if code else []
    row += [c for c in list(S.DAYS) if c != code]
    def word(w):
        return bool(w) and re.search(r"(^|\s)%s(\s|$)" % re.escape(w), t)       # whole word
    def stem(w):
        return bool(w) and re.search(r"(^|\s)%s" % re.escape(w), t)            # beginning of a word (“nächst”, “próxim”)
    for c in row:
        w = [_flat(x) for x in days(c)[:5]]
        days_w = [_flat(x) for x in days(c)[5]]
        if word(w[2]):
            return today + dt.timedelta(days=2)
        if word(w[0]):
            return today
        if word(w[1]):
            return today + dt.timedelta(days=1)
        if word(w[3]):
            return today - dt.timedelta(days=1)
        for i, n in enumerate(days_w):
            if word(n):
                since = (i - today.weekday()) % 7
                if stem(w[4]) and since == 0:
                    since = 7
                return today + dt.timedelta(days=since)
    return None


def _day_text(d, after_prep=False):
    """“today”, “tomorrow”, “on Saturday” – after a preposition (“for …”) without “on”: “for Saturday”."""
    diff = (d - plan.today()).days
    if diff == 0:
        return _("today")
    if diff == 1:
        return _("tomorrow")
    if diff == 2:
        return _("the day after tomorrow")
    if diff == -1:
        return _("yesterday")
    name = _weekday(d)
    return name if after_prep else _("on %s") % name


def _weekday(d):
    code = i18n.language()
    name = days(code)[5][d.weekday()]
    return name[:1].upper() + name[1:] if code in ("en", "de") else name      # only EN/DE write weekdays with a capital letter


def _large(s):
    return s[:1].upper() + s[1:]


def _speakable(title):
    return re.sub(r"\s*/\s*", ", ", str(title or "")).strip(" ,")


def _enumerate(parts):
    parts = [x for x in parts if x]
    if len(parts) <= 1:
        return "".join(parts)
    return ", ".join(parts[:-1]) + _(" and ") + parts[-1]


def recipe_find(text):
    t = _flat(str(text or "")[:SLOT_MAX])
    if not t:
        return None
    words = set(t.split())
    best, points = None, 0.0
    # ORDER BY id: on equal points the oldest recipe wins, whatever order an index would give
    for r in db.rows("SELECT id, title FROM recipes WHERE status IN ('ok','takeover','import_error') ORDER BY id"):
        n = _flat(r["title"])
        p = max(difflib.SequenceMatcher(None, t, n).ratio(),
                len(words & set(n.split())) / max(1, len(words)) * 0.9 + (0.1 if t in n else 0))
        if p > points:
            best, points = r, p
    return db.recipe(best["id"]) if best and points >= 0.55 else None


def _dish_at(d):
    rid = plan.winner_recipe(d.isoformat())
    return db.recipe(rid) if rid else None


def _recipe_off(dish, day, code):
    if dish and date_off(dish, code) is None:
        r = recipe_find(dish)
        if not r:
            raise Error(_("I couldn't find a recipe called “%s”.") % dish)
        return r
    d = date_off(day or dish or "", code)
    r = _dish_at(d) if d else None
    if not r:
        raise Error(_("Nothing is planned for %s.") % _day_text(d, True) if d else _("Which dish do you mean?"))
    return r


# ---------------------------------------------------------------- answers
def server(day, code):
    d = date_off(day, code)
    if d is None:
        raise Error(_("Which day do you mean?"))
    t = plan.day(d.isoformat())
    when = _day_text(d)
    if not t["winner"]:
        if t["suggestions"]:
            return _("Nothing is decided for %s yet. Suggested: %s.") % (_day_text(d, True), _enumerate([_speakable(v["title"]) for v in t["suggestions"]]))
        return _("Nothing is planned for %s yet.") % _day_text(d, True)
    title = _speakable(next(v["title"] for v in t["suggestions"] if v["id"] == t["winner"]))
    if t["status"] == "pending":
        sentence = _("%s, %s is in the lead – not decided yet.") % (_large(when), title)
    elif d < plan.today():
        sentence = _("%s you had %s.") % (_large(when), title)
    else:
        sentence = _("%s there is %s.") % (_large(when), title)
    extra = [_speakable(g["title"]) for g in t.get("courses") or [] if g.get("title")]
    if extra:
        sentence += " " + _("With it: %s.") % _enumerate(extra)
    return sentence


def week():
    h = plan.today()
    parts = []
    for i in range(7):
        d = h + dt.timedelta(days=i)
        r = _dish_at(d)
        when = _large(_day_text(d)) if i < 2 else _large(_weekday(d))
        parts.append("%s: %s" % (when, _speakable(r["title"]) if r else _("nothing yet")))
    return ". ".join(parts) + "."


UNITS = [("EL", "tablespoons"), ("TL", "teaspoons"), ("tbsp", "tablespoons"), ("tsp", "teaspoons"), ("g", "grams"), ("kg", "kilos"),
             ("ml", "millilitres"), ("l", "litres")]


def _after_number(unit):
    return lambda m: m.group(1) + " " + unit


def _ingredient_speak(z):
    z = str(z).strip()
    if z.startswith("##"):
        return None
    old = None
    while old != z:                                   # nobody likes to read out notes in brackets (“(Note 1)”, “(, minced)”)
        old, z = z, re.sub(r"\s*\([^()]*\)", "", z)
    z = " ".join(z.replace(" ,", ",").split()).strip(" ,")
    if not z:
        return None
    for a, b in UNITS:
        z = re.sub(r"(\d)\s*%s\b" % re.escape(a), _after_number(_(b)), z)
    return z


def ingredients(dish, day, code):
    r = _recipe_off(dish, day, code)
    from ingredients import with_lone_headings
    lines = with_lone_headings(r.get("ingredients"))
    z = [x for x in map(_ingredient_speak, lines) if x]
    partly = " " + _partly_read() if r.get("read_partly") else ""
    if not z:
        return _("No ingredients are saved for %s.") % _speakable(r["title"]) + partly
    if r.get("servings"):
        return _("For %s (%s servings) you need: %s.") % (_speakable(r["title"]), r["servings"], _enumerate(z)) + partly
    return _("For %s you need: %s.") % (_speakable(r["title"]), _enumerate(z)) + partly


def _partly_read() -> str:
    return _("⚠ The ingredients were not read completely – please compare them with the original.").lstrip("⚠ ")


def _as_shown(r):
    """The recipe with its steps as the card shows them (long steps split) – voice and cooking page count alike."""
    if not r:
        return r
    import ingredients
    r = dict(r, stored=r)
    # trivia and tips are no steps of their own, but read with their step; the same steps as the card (db.step_keep)
    r["steps"] = ingredients.mapped_view(r.get("steps"), db.step_keep(r))
    return r


_MINUTES = re.compile(r"(?<!\d)(\d{1,4})(?:\s*(?:-|–|to|bis|a|à)\s*(\d{1,4}))?\s*(?:min|Min)")


def _step_sentence(r, i):
    s = r["steps"][i]
    sentence = _("Step %d of %d: %s") % (i + 1, len(r["steps"]), s)
    # at most 4 digits each and a separator between them: linear on any step text (a run of 20,000 digits once
    # took the cubic path of “(\d+)\s*(\d+)?” and froze the process, F1)
    m = _MINUTES.search(s)
    if m:
        sentence += " " + _("Say “set a timer for %s minutes” if I should count along.") % (m.group(2) or m.group(1))
    return sentence


def _allergy_speak(line: str) -> str | None:
    """An ingredient line somebody must not eat, read out with its brackets: “muesli (with peanuts)” is about them."""
    return _ingredient_speak(re.sub(r"[\s,]*[()][\s,]*", ", ", line.lstrip("# ")))


def _allergy_words(recipe: dict[str, Any], step: int, sessions: list[dict[str, Any]],
                   listener: str | tuple[str]) -> tuple[str, str]:
    """What the voice says about allergies in the family, never whose, before and after a step (of a recipe from
    _as_shown): before it what concerns the whole dish, once (told) in these cooking sessions to each listener – a
    person, or a speaker (its device) that knows nobody: what one said is not heard in another room. "" for nothing."""
    import ingredients
    import preferences
    marks = preferences.marks_or_unknown(recipe["stored"])
    marked, steps = marks.get("ingredients") or [], set(marks.get("steps") or [])
    if marks.get("info"):
        steps.add(len(recipe["steps"]) - 1)        # the lines below the steps are read out with the last one
    used = ingredients.step_mapping(recipe["ingredients"], recipe["steps"], recipe["title"])

    def words(lines: list[int], among: set[int], general: str) -> list[str]:
        """The marked lines by name, and the general sentence when a step is marked that none of them is used in. The
        names never pass for all of it: a step can name more than the list (“the parmesan and some peanuts”)."""
        names = [name for name in (_allergy_speak(str(recipe["ingredients"][i])) for i in lines) if name]
        unnamed = len(names) < len(lines) or any(not set(used[i]) & set(lines) for i in among)
        said = [_("Attention, allergy: %s, and maybe something else.") % _enumerate(names)] if names else []
        return said + ([general] if unnamed else [])
    before = words(marked, steps, _("Attention, this dish is not suitable for everyone because of an allergy."))
    if marks.get("more"):
        before = [_("Attention, this dish is not suitable for everyone because of an allergy.")]
    if marks.get("read_partly"):
        before.append(_partly_read())
    unchecked = _("⚠ Allergies cannot be fully checked right now – please check the ingredients yourself.").lstrip("⚠ ")
    if marks.get("unknown"):
        before.append(unchecked)
    # what could not be checked, or not in full, is said once it can be: it is another sentence then
    with _lock:        # looked up and noted as one: two requests at once do not both say it
        heard = {said for session in sessions for who, said in session.get("told", ()) if who == listener}
        before = [said for said in before if said not in heard]
        for session in sessions:
            told = session.setdefault("told", set())
            told.update((listener, said) for said in before)
            if not marks.get("unknown"):
                told.discard((listener, unchecked))     # checked again in full: if it fails anew, that is said anew
    after = words(sorted(set(used[step]) & set(marked)), {step} & steps, _("Attention, allergy in this step."))
    return " ".join(before), " ".join(after)


def _last_said() -> int:
    return max((said[-1][0] for said in _said.values()), default=0)


def _place(number: int) -> str:
    """How far a card has heard, as it is told and sends it back (heard): a number of before a restart is not taken for
    one of now."""
    return f"{_run}-{number}"


def _said_to(who: str | None) -> list[tuple[int, dict[str, Any], float]]:
    """What a person may hear, oldest first: their own and what the household said. Called with _lock held."""
    said = [entry for person in {None, who or None} for entry in _said.get(person, ())]
    return sorted(said, key=lambda entry: entry[0])


def _event_data(action: str, recipe_id: int, step_index: int, who: str | None) -> dict[str, Any]:
    data = {"action": action, "recipe_id": int(recipe_id), "step": int(step_index)}
    return {**data, "who": who} if who else data


def _keep_said(action: str, recipe_id: int, step_index: int, who: str | None = None) -> None:
    """Keep a spoken step for the cards that ask (heard). Called with _lock held, together with the change of the
    sessions: a tap on the page right after it is the later one."""
    entry = _last_said() + 1, _event_data(action, recipe_id, step_index, who), time.monotonic()
    _said.setdefault(who or None, collections.deque(maxlen=50)).append(entry)


def _cooking_event(action, recipe_id, step_index, who=None):
    """Best-effort event for a visible cooking page."""
    with runtime.keep_going():            # visual sync must not break voice answers
        import ha
        if ha.available():
            ha.fire_event("fooodie_cooking_step", _event_data(action, recipe_id, step_index, who))


def heard(who: str, since: str | None) -> dict[str, Any]:
    """What was said about cooking pages after “since”, a _place (empty: since the page told Fooodie its step) – for
    this confirmed person: their own and what the household said, nobody else's. What was said before the page was
    turned by hand is over (“paged” of ui_cooking)."""
    run, _dash, place = (since or "").partition("-")
    after = int(place) if run == _run else 0           # of before a restart: all that was said since then
    with _lock:
        said = _said_to(who)
        page = _cook.get(_ui_key(who)) or {"recipe_id": None, "paged": _last_said()}
    if not since:
        after = page["paged"]
    # started again since: the end before it closes no page that asks only now
    started = {data["recipe_id"]: number for number, data, _at in said if data["action"] == "start"}
    events = [data for number, data, _at in said if number > after and number >= started.get(data["recipe_id"], 0)
              and (number > page["paged"] or data["recipe_id"] != page["recipe_id"])]
    return {"last": _place(said[-1][0] if said else 0), "events": events, "now": time.monotonic()}


def _ui_key(who):
    return "ui:" + (str(who) if who else "household")


def _voice_sessions(recipe_id: int, who: str | None, household: bool) -> list[tuple[Any, dict[str, Any]]]:
    """The voice sessions of a recipe that go along with a step of “who”: their own, and the household's if it is the
    household that speaks, or somebody who may do more than view. A session past its hours is not woken up."""
    now = time.time()
    whose = {who or None, None} if household else {who}
    return [(key, value) for key, value in _cook.items()
            if not value.get("ui") and value["recipe_id"] == recipe_id and value["who"] in whose
            and now - value["ts"] <= COOK_APPLIES]


CLOCK_AHEAD = 0.5      # seconds a card may take a tap for later than it was (hearClock in card.js)


def _keep_closed(key: str, session: str, at: float) -> None:
    """Remember that this cooking mode was closed – as long as a step of it can still be on its way."""
    now = time.monotonic()
    if session:
        _closed[key, session] = at
    for old in [k for k, then in _closed.items() if now - then >= ON_ITS_WAY] + list(_closed)[:-200]:
        _closed.pop(old, None)


def ui_cooking(who, data):
    """Register, update, or close the cooking page shown to a confirmed person."""
    action = str(data.get("action") or "")
    try:
        recipe_id = int(data.get("recipe_id"))
        step_index = int(data.get("step", 0))
        ago = float(data.get("ago") or 0)
        at = data.get("at") and float(data["at"])     # when the step was tapped, by this clock (“now” of the answers)
    except (TypeError, ValueError):
        raise Error(_("Invalid cooking page.")) from None
    r = _as_shown(db.recipe(recipe_id))
    if not r or not r.get("steps") or not 0 <= step_index <= len(r["steps"]):
        raise Error(_("Invalid cooking page."))
    key = _ui_key(who)
    session = str(data.get("session") or "")[:40]     # one cooking mode of a card, also after its page was loaded anew
    with _lock:
        now = time.monotonic()
        if at and at > now + 2:                       # by the clock of before a restart
            at = None
        if action == "close":
            _keep_closed(key, session, now - max(0.0, ago))
            current = _cook.get(key)
            # a close can come late (tried again after a lost connection): it ends nothing that was opened or turned
            # after it. A few seconds to spare: a step sent just before the close may have been slow
            later = current and current["ts"] > time.time() - max(0.0, ago) + 5
            # another cooking mode has opened the recipe since, however shortly after
            later = later or current and session and current.get("session") and current["session"] != session
            if current and not later and current.get("ui") and current.get("recipe_id") == recipe_id:
                _cook.pop(key, None)
            return {"ok": True}
        if action not in ("open", "step"):
            raise Error(_("Invalid cooking page action."))
        said = _said_to(who)
        heard_to, last = _last_said(), said[-1][0] if said else 0
        # told late (a slow request, or the answer to the first one was lost): what was said after the tap counts, and
        # the card hears it. A card that does not know this clock yet, or knows the one of before a restart, says how
        # long ago it was
        tapped = min(now, at) if at else now - ago
        closed = _closed.get((key, session))
        if closed is not None and now - closed < ON_ITS_WAY and (not at or at < closed + CLOCK_AHEAD):
            return {"ok": True, "last": _place(last), "now": now}          # a step slower than the close after it
        later = [entry for entry in said if entry[1]["recipe_id"] == recipe_id and entry[2] > tapped]
        if later:
            heard_to = last = later[0][0] - 1
            step_index = later[-1][1]["step"]
            if later[-1][1]["action"] == "end":
                return {"ok": True, "last": _place(last), "now": now}
        before = _cook.get(key) or {}
        _cook[key] = {"recipe_id": recipe_id, "step": step_index, "ts": time.time(), "ui": True, "who": who,
                      "paged": heard_to, "told": set(), "session": session}
        if action == "step" and before.get("recipe_id") == recipe_id and time.time() - before["ts"] <= COOK_APPLIES:
            # what the voice has said about allergies (_allergy_words) is not said again
            _cook[key]["told"] = before["told"]     # the same set: a check under way still writes to it
        for _voice_key, voice in _voice_sessions(recipe_id, who, plan.access(who) == "full"):
            voice.update(step=step_index, ts=time.time())
        return {"ok": True, "last": _place(last), "now": now}          # from here on the card asks (heard)


def _page_of(person: str | None, now: float) -> dict[str, Any] | None:
    """The open cooking page a voice drives: the person's own, or the only one there is if nobody is known."""
    active = [v for v in _cook.values() if v.get("ui") and now - v["ts"] <= COOK_APPLIES and person in (None, v["who"])]
    return active[0] if len(active) == 1 else None


def _pages(recipe_id: int, who: str | None, now: float) -> list[dict[str, Any]]:
    """The open pages of a recipe that turn with a step of “who”: their own, for the household all."""
    return [v for v in _cook.values() if v.get("ui") and v["recipe_id"] == recipe_id and now - v["ts"] <= COOK_APPLIES
            and who in (None, v["who"])]


def cook(device, dish, day, code, person=None):
    r = _as_shown(_recipe_off(dish, day, code))
    if not r.get("steps"):
        return _("No steps are saved for %s.") % _speakable(r["title"])
    with _lock:
        now = time.time()
        for k in [k for k, v in _cook.items() if now - v["ts"] > COOK_APPLIES]:
            _cook.pop(k, None)                     # old sessions of devices that never came back
        # a household has a few speakers, not thousands; only one's own oldest session makes room, never another's
        key = (device, person)
        own = [k for k, v in _cook.items() if not v.get("ui") and v["who"] == person and k != key]
        for k in sorted(own, key=lambda k: _cook[k]["ts"])[:-(OWN_SESSIONS - 1)]:
            _cook.pop(k)
        session = _cook[key] = {"recipe_id": r["id"], "step": 0, "ts": now, "who": person}
        # open already: starts anew, too, or “next” would go on where it was
        for page in _pages(r["id"], person, now):
            page.update(step=0, ts=now)
        _keep_said("start", r["id"], 0, person)
    _cooking_event("start", r["id"], 0, person)
    start = _("Let's cook %s. Say “next step”, “step back” or “repeat the step”.") % _speakable(r["title"])
    before, after = _allergy_words(r, 0, [session], person or (device,))
    said = (start, before, _step_sentence(r, 0), after)
    return " ".join(sentence for sentence in said if sentence)


def _session_now(device: str, person: str | None, only_own: bool, now: float) -> tuple[Any, Any, Any, Any]:
    """-> (session of this speaker, of the page, the one that counts, its recipe as shown). Called with _lock held."""
    while True:
        voice = None
        for key in ((device, person),) if only_own else ((device, person), (device, None)):
            if key in _cook and now - _cook[key]["ts"] > COOK_APPLIES:
                _cook.pop(key)
            voice = voice or _cook.get(key)
        ui = _page_of(person, now)
        session = ui if ui and (not voice or ui["recipe_id"] == voice["recipe_id"]) else voice or ui
        if not session:
            raise Error(_("Nothing is being cooked right now. Say for example: let's cook lasagne."))
        recipe = _as_shown(db.recipe(session["recipe_id"]))
        if recipe:
            return voice, ui, session, recipe
        # deleted meanwhile: nobody cooks it any more, but perhaps another dish on the screen
        for gone in [key for key, value in _cook.items() if value["recipe_id"] == session["recipe_id"]]:
            _cook.pop(gone)


def step(device, how, person=None, only_own=False):
    """A person who is known drives nothing another person started, neither their page nor their voice session. What the
    household started on a speaker everyone goes on with, except who may only view (only_own)."""
    with _lock:
        now = time.time()
        voice, ui, k, r = _session_now(device, person, only_own, now)
        n = len(r.get("steps") or [])
        read_out = None                            # the step to be read out
        who = k["who"] or person
        along = _voice_sessions(r["id"], who, not only_own)

        def close() -> None:
            pages = _pages(r["id"], who, now)
            for key in [key for key, value in _cook.items() if value is k or value is voice or value in pages]:
                _cook.pop(key)
            for key, _session in along:
                _cook.pop(key, None)
        if how == "end":
            close()
            event = ("end", r["id"], n, who)
            answer = _("Enjoy your meal!")
        else:
            now_at = min(k["step"], max(n - 1, 0))     # the recipe may have become shorter meanwhile
            new = now_at + {"next": 1, "back": -1}.get(how, 0)
            if new >= n:
                close()
                event = ("step", r["id"], n, who)
                answer = _("That was the last step. Enjoy your meal!")
            else:
                k.update(step=max(0, new), ts=now)
                if voice is not None:              # the speaker spoken to always keeps up with the page that led
                    voice.update(step=k["step"], ts=now)
                for session in [*(value for _key, value in along), *_pages(r["id"], who, now)]:
                    session.update(step=k["step"], ts=now)
                event = ("step", r["id"], k["step"], who)
                answer = _step_sentence(r, k["step"])
                read_out = k["step"]
        _keep_said(*event)
    _cooking_event(*event)
    if read_out is not None:                   # outside the lock: the check of a long recipe takes its time
        before, after = _allergy_words(r, read_out, [k, voice or {}], person or (device,))
        answer = " ".join(sentence for sentence in (before, answer, after) if sentence)
    return answer


def pantry_question(ingredient):
    import pantry
    import ingredients as Z
    if runtime.get("FOOODIE_PANTRY") != "true":
        return _("The pantry is switched off in Fooodie.")
    t = _flat(ingredient)
    if not t:
        raise Error(_("Which ingredient do you mean?"))
    parts = Z.split(ingredient)
    name = parts[0]["name"] if parts and parts[0].get("known") else None
    groups = pantry.overview()["pantry"]
    found = [g for g in groups if g["ingredient"] == name or _flat(g["display"]) == t] \
        or [g for g in groups if t in _flat(g["display"])]                   # “Spinat” is no “Rahmspinat” if both are there
    if not found:
        return _("I couldn't find %s in the pantry.") % ingredient.strip()
    g = found[0]
    if not g["packages"]:
        return _("%s is not in the pantry right now.") % g["display"]
    s = g.get("total") or {}
    sentence = _("Yes, there is %s.") % g["display"]
    if s.get("amount"):
        sentence = _("Yes, there is %s – about %s %s.") % (g["display"], ("%g" % s["amount"]), s.get("unit") or "")
    return sentence + (" " + _("It's running low.") if g.get("low") else "")


def shopping(day, code, fill):
    d = date_off(day, code)
    if d is None:
        raise Error(_("For which day?"))
    r = _dish_at(d)
    if not r:
        return _("Nothing is planned for %s yet – there's nothing to put on the list.") % _day_text(d, True)
    import shopping
    if d.isoformat() in shopping.home_dates():        # marked “everything at home”: the list leaves the day out
        return _("Everything for %s (%s) is marked as at home – nothing to put on the list.") % (_speakable(r["title"]), _day_text(d))
    res = fill(d.isoformat())
    return _("The ingredients for %s (%s) are on the shopping list – %d items now.") % (_speakable(r["title"]), _day_text(d), res.get("entries", 0))


def plan_days(person, dish, day, code):
    d = date_off(day, code)
    if d is None:
        raise Error(_("For which day should I plan it?"))
    if d < plan.today():
        raise Error(_("That day is already over."))
    r = recipe_find(dish)
    if not r:
        raise Error(_("I couldn't find a recipe called “%s”.") % dish)
    if person:
        plan.suggest(d.isoformat(), r["id"], person)
    else:
        plan.suggest(d.isoformat(), r["id"], HOUSEHOLD, source="voice", ballot=False)
    t = plan.day(d.isoformat())
    if t["winner"] and next(v["recipe_id"] for v in t["suggestions"] if v["id"] == t["winner"]) == r["id"]:
        return _("%s is planned for %s.") % (_speakable(r["title"]), _day_text(d, True))
    return _("%s is suggested for %s – now everyone can vote.") % (_speakable(r["title"]), _day_text(d, True))


def swap(person, day, code):
    d = date_off(day, code)
    if d is None:
        raise Error(_("Which day should I swap?"))
    info = plan.ai_day(person or HOUSEHOLD, d.isoformat())
    new = (db.recipe(info["days"][0]["recipe_id"]) or {}).get("title") if info.get("days") else None
    if not new:                          # nothing changed: answered as a hint (the TV view does not reload)
        raise Error(_("I couldn't find anything else that fits for %s right now.") % _day_text(d, True))
    return _("New suggestion for %s: %s.") % (_day_text(d, True), _speakable(new))


def ballot(person, dish, day, value, code):
    if not person:
        raise Error(_("Voting by voice only works in the Home Assistant app – there I know who you are."))
    d = date_off(day, code) if day else None
    r = recipe_find(dish) if dish else None
    if d:
        vs = db.rows("SELECT v.id, v.date, r.title, v.recipe_id FROM suggestions v JOIN recipes r ON r.id=v.recipe_id WHERE v.date=?", d.isoformat())
    else:
        vs = db.rows("SELECT v.id, v.date, r.title, v.recipe_id FROM suggestions v JOIN recipes r ON r.id=v.recipe_id WHERE v.date>=? ORDER BY v.date",
                     plan.today().isoformat())
    if r:
        vs = [v for v in vs if v["recipe_id"] == r["id"]]
    elif dish:
        vs = [v for v in vs if _flat(dish) in _flat(v["title"])]
    if not vs:
        raise Error(_("There's no suggestion to vote on for that."))
    if len(vs) > 1 and not r:
        raise Error(_("There are several suggestions: %s. Which one do you mean?") % _enumerate([_speakable(v["title"]) for v in vs[:4]]))
    v = vs[0]
    plan.vote(v["id"], person, value)
    opinion = {"yes": _("You're for it"), "no": _("You're against it"), "must": _("You really want it")}[value]
    return _("Noted. %s: %s %s.") % (opinion, _speakable(v["title"]), _day_text(dt.date.fromisoformat(v["date"])))


def _said_in(run, d):
    """Does the request carry exactly what was said in that run? Intent and slots come from HA's own trace; a
    request that borrows a run id for another intent, day or dish is refused (F4, F16, F23, F30)."""
    if str(d.get("intent") or "").strip() != str(run.get("intent") or ""):
        return False
    slots = run.get("slots") or {}
    return all(str(d.get(k) or "").strip() == str(slots.get(k) or "").strip() for k in ("day", "dish", "ingredient"))


def who_speaks(d):
    """-> ("household", None) speaker | ("person", name) may plan | ("read", name) query only | ("no", None) no access
    or no real run of the voice automation (e.g. rest_command called by hand). The speaker (device) is the one of the
    run, whatever the request says: a run is never used on another one's cooking session."""
    run = None
    with runtime.keep_going():
        import ha_users
        run = ha_users.run(AUTOMATION, d.get("run"))
    if run is None or not _said_in(run, d):
        return "no", None
    d["device"] = run.get("device", d.get("device"))
    if not run.get("user_id"):
        return "household", None
    import ha_users
    name = next((u.get("name") for u in ha_users.user() or [] if u.get("id") == run["user_id"]), None)
    access = plan.access(name) if name else "none"
    return ("person" if access == "full" else "read" if access == "read" else "no"), name


PLANNING = ("plan_days", "swap", "vote_for", "vote_against", "must")     # changes the TV planning view shows


def _planning_state():
    """What the TV planning view shows of the plan: the suggestions and the votes (without their times)."""
    return (frozenset((r["id"], r["date"], r["recipe_id"]) for r in db.rows("SELECT id, date, recipe_id FROM suggestions")),
            frozenset((r["suggestion_id"], r["who"], r["value"]) for r in db.rows("SELECT suggestion_id, who, value FROM votes")))
CHANGE = ("shopping", "plan_days", "swap", "vote_for", "vote_against", "must")
SLOT_MAX = 200                 # longest dish, day or ingredient a sentence may carry – a recipe title is at most 200


_PREPOSITIONS = {"on", "am", "for", "für", "el", "le", "il", "op", "voor", "per", "pour", "para", "the"}


def _day_from_dish(dish, code):
    """“lasagne on Friday” -> (“Friday”, “lasagne”); without a day word at the end -> ("", dish)."""
    words = dish.split()
    for n in range(min(3, len(words) - 1), 0, -1):
        end_date = " ".join(words[-n:])
        if date_off(end_date, code) is not None:
            rest = words[:-n]
            if len(rest) > 1 and rest[-1].lower() in _PREPOSITIONS:
                rest = rest[:-1]
            return end_date, " ".join(rest)
    return "", dish


def answer(d, fill, speaker=None, changed=None):
    """d = {intent, day, dish, ingredient, device, language, run} -> {"answer": sentence in the language of the conversation}
    speaker: (kind, name) as who_speaks() gives it – the integration knows it from the conversation itself.
    changed: a list that gets the intent when a checked speaker's change was carried out (the TV planning view reloads
    only then, F201)."""
    code = str(d.get("language") or "").lower()[:2]
    if code:
        i18n.apply(code)
    a = str(d.get("intent") or "").strip()
    # spoken slots are short: capped like recipe titles (200), so no request makes the fuzzy search slow (F3)
    # (the dish gets room for a day at its end first, “… on Friday”, and is cut to SLOT_MAX once that is taken off)
    day, dish = str(d.get("day") or "").strip()[:SLOT_MAX], str(d.get("dish") or "").strip()[:SLOT_MAX + 60]
    try:
        if a not in S.INTENTS:
            raise Error(_("Fooodie can't do that yet."))
        locked = plan.locked()                   # the integration asks here directly, not through the API
        if locked:
            raise Error(locked)
        kind, name = speaker or who_speaks(d)
        if kind == "no":
            raise Error(_("Fooodie only answers its voice assistant – and only people who may use Fooodie."))
        device = str(d.get("device") or "-")[:80]
        # the sentence is taken apart only after the voice run is checked (F202): an unverified request parses nothing
        if dish and not day:                     # “I vote for lasagne on Friday” -> dish + day
            day, dish = _day_from_dish(dish, code)
        dish = dish[:SLOT_MAX]
        if kind == "read" and a in CHANGE:
            raise Error(_("You can only look things up in Fooodie, not change them."))
        person = name if kind == "person" else None
        own = name if kind in ("person", "read") else None        # cooking pages: only one's own, never another's (F33)
        before = _planning_state() if changed is not None and a in PLANNING else None
        if a == "meal":
            s = server(day, code)
        elif a == "week":
            s = week()
        elif a == "ingredients":
            s = ingredients(dish, day, code)
        elif a == "cook":
            s = cook(device, dish, day, code, own)
        elif a in ("next", "back", "retry", "end"):
            s = step(device, a, own, only_own=kind == "read")
        elif a == "shopping":
            s = shopping(day, code, fill)
        elif a == "pantry":
            s = pantry_question(str(d.get("ingredient") or "")[:SLOT_MAX] or dish)
        elif a == "plan_days":
            s = plan_days(person, dish, day, code)
        elif a == "swap":
            s = swap(person, day, code)
        else:
            s = ballot(person, dish, day, {"vote_for": "yes", "vote_against": "no"}.get(a, a), code)
        if before is not None and _planning_state() != before:
            changed.append(a)            # suggestions or votes really changed (planning a suggested dish again does not)
    except (Error, plan.Error, plan.Unavailable) as e:      # “… please try again in a moment” is said, too
        s = str(e)
    return {"answer": s}


# ---------------------------------------------------------------- creating the automation in HA
def triggers(codes):
    """Per intent the sentences of all these languages -> {intent: [sentences]} (only intents that have sentences)."""
    res = {}
    for a in S.INTENTS:
        commands = []
        for c in codes:
            for x in map(S.plain, sentences(c).get(a) or []):      # stored by an older version: not yet plain
                if x not in commands and not S.check_sentence(x):
                    commands.append(x)
        if commands:
            res[a] = commands
    return res


def automation(codes):
    """Configuration of the automation: per intent one sentence trigger with the sentences of all languages."""
    trigger = [{"trigger": "conversation", "id": a, "command": commands} for a, commands in triggers(codes).items()]
    body = {
        "intent": "{{ trigger.id }}",
        "day": "{{ trigger.slots.day | default('') }}",
        "dish": "{{ trigger.slots.dish | default('') }}",
        "ingredient": "{{ trigger.slots.ingredient | default('') }}",
        "language": "{{ trigger.user_input.language if trigger.user_input is defined and trigger.user_input else '' }}",
        "device": "{{ trigger.satellite_id or trigger.device_id or '' }}",
        "run": "{{ context.id }}"}
    return {
        "alias": "Fooodie – voice assistant",
        "description": "Created by the Fooodie app (Settings → Language → Voice assistant). Changes here are overwritten – "
                       "switch it off in Fooodie instead.",
        "mode": "parallel", "max": 5,
        "triggers": trigger,
        "actions": [
            # path/data: variables of the rest_command YAML; pfad/daten: their names up to 0.7.0 (old YAML keeps working)
            {"action": "rest_command.fooodie_post", "continue_on_error": True, "response_variable": "answer",
             "data": {"path": "assist", "data": body, "pfad": "assist", "daten": body}},
            {"set_conversation_response": "{{ answer.content.answer if answer is defined and answer.content is mapping and "
                                          "answer.content.answer is defined else 'Fooodie is not answering right now.' }}"},
        ],
    }


def languages():
    """All languages Fooodie knows: built-in sentences + AI-translated ones (with or without finished sentences)."""
    import translation
    return sorted(set(S.SENTENCES) | set(translation.present()))


def _ai_generate(code, question=None):
    """Create sentences and day words for an AI language; only what passed the check is saved."""
    import ai
    import translation

    def check(a):
        try:
            _sentences(a)
        except Error as e:
            raise ai.Unusable(str(e)) from e
    question = question or (lambda p: ai.question_json(p, check=check)[0])
    prompt = ("Translate these voice commands for the Home Assistant voice assistant from English into %s. They use Home Assistant's "
              "sentence template syntax: [optional words], (alternative|words), {slot}. Keep the syntax and keep every {slot} name exactly "
              "({day} = a day, {dish} = a dish, {ingredient} = an ingredient); never put two {slots} directly next to each other; "
              "lower case, no punctuation at the end; add natural variants a native speaker would say. Also give the words for "
              "today, tomorrow, the day after tomorrow, yesterday, the word for \"next\" (as in next Monday, only its stem) and the weekdays "
              "starting with Monday, all lower case.\nAnswer ONLY as JSON {\"sentences\": {key: [sentences]}, \"days\": [today, tomorrow, "
              "day_after_tomorrow, yesterday, next, [monday … sunday]]}.\n%s"
              % (translation.name(code), json.dumps(S.SENTENCES["en"], ensure_ascii=False)))
    a = question(prompt)
    good = _sentences(a)
    os.makedirs(os.path.dirname(_ai_file(code)), exist_ok=True)
    with io.open(_ai_file(code), "w", encoding="utf-8") as f:
        json.dump({"sentences": good, "days": a["days"], "ts": time.time()}, f, ensure_ascii=False, indent=0)
    return good


def _sentences(a):
    """The sentences of an AI's answer that passed the check; Error if there are too few or no day words."""
    if not isinstance(a, dict) or not S.check_days(a.get("days")):
        raise Error("AI answer unusable (day words)")
    good = {}
    given = a.get("sentences")
    given = given if isinstance(given, dict) else {}
    for k in S.INTENTS:
        templates = S.SENTENCES["en"][k]
        items = [S.plain(x) for x in given.get(k) or [] if isinstance(x, str)]
        items = [x for x in items if any(not S.check_sentence(x, v) for v in templates)]       # the slots of one template
        if items:
            good[k] = items[:8]
    if len(good) < len(S.INTENTS) * 2 // 3:
        raise Error("AI answer unusable (too few sentences)")
    return good


def _rest_command_there():
    import ha
    try:
        for d in ha.call("/services") or []:
            if d.get("domain") == "rest_command":
                return "fooodie_post" in (d.get("services") or {})
    except (OSError, ValueError):
        return None
    return False


def _lacks(code):
    """No sentences yet, or a command stored by an older version of which none passes the check any more?"""
    stored, usable = sentences(code), triggers([code])
    return not stored or any(commands and a not in usable for a, commands in stored.items())


def setup(on=True, ai=True):
    """Create/update the automation in HA (on) or remove it. AI languages that lack sentences are caught up in the
    background."""
    import ha
    if not ha.available():
        raise Error(_("Only possible in the Home Assistant app."))
    if not on and ha.bridge is not None:
        ha.bridge.voice(None)
        _state.update(message=_("Voice assistant switched off."), languages=[])
        return dict(_state)
    if not on:
        try:
            req = __import__("urllib.request").request.Request(ha.URL + "/config/automation/config/" + AUTOMATION,
                                                                headers={"Authorization": "Bearer " + ha.token()}, method="DELETE")
            __import__("urllib.request").request.urlopen(req, timeout=30).close()
        except OSError:                   # does not exist anyway
            pass
        _state.update(message=_("Voice assistant switched off."), languages=[])
        return dict(_state)
    codes = [c for c in languages() if sentences(c)]
    if ha.bridge is not None:          # integration: sentence triggers inside Home Assistant – no automation, no rest_command
        ha.bridge.voice(triggers(codes))
        there = True
    else:
        ha.call("/config/automation/config/" + AUTOMATION, automation(codes))
        there = _rest_command_there()
    _state.update(languages=codes, message=_("Voice assistant ready in: %s.") % ", ".join(c.upper() for c in codes) +
                  ("" if there is not False else " " + _("Missing in Home Assistant: rest_command.fooodie_post (see the README).")))
    missing = [c for c in languages() if _lacks(c)]
    if ai and missing and not _state["running"]:
        def go():
            _state["running"] = True
            try:
                for c in missing:
                    try:
                        _ai_generate(c)
                    except (Error, RuntimeError, OSError, ValueError, AttributeError) as e:  # AttributeError: AI answer of another shape
                        print("Voice assistant: no sentences for %s: %s" % (c, e), flush=True)
                setup(True, ai=False)
            finally:
                _state["running"] = False
        runtime.spawn(go)
    return dict(_state)


def state():
    return dict(_state)
