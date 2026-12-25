# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Activities instead of cooking: leftovers, eating out … – changeable and extendable in the settings.

Every activity has a placeholder recipe (status 'activity') so that it can be in the plan, voted on and fixed like a
dish. These recipes do not appear in the recipe list, in the AI pool or on the shopping list.
The AI plan distributes the activities by their frequency over the allowed weekdays (see distribute()).
"""
import datetime as dt
import re
import threading
from typing import TypedDict

import db as db
import i18n
from i18n import _

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
# frequency per week -> label (0 = the AI never suggests it on its own, but you can enter it yourself)
FREQUENCY = {0: "never (only add yourself)", 0.25: "about once a month", 0.5: "every 2 weeks", 1: "once a week",
               2: "twice a week", 3: "3 times a week"}
class _Default(TypedDict):
    name: str
    name_de: str
    emoji: str
    frequency: float
    weekdays: list[str]
    pattern: str


DEFAULT: list[_Default] = [
    {"name": "Leftovers", "name_de": "Reste", "emoji": "🍲", "frequency": 1, "weekdays": ["Mon", "Tue", "Wed", "Thu", "Fri"],
         "pattern": r"(reste|reste ?essen|resteessen|reste-essen|resteverwertung|leftovers?|leftover day)"},
    {"name": "Eating out", "name_de": "Essen gehen", "emoji": "🍽️", "frequency": 0.25, "weekdays": ["Fri", "Sat", "Sun"],
         "pattern": r"(essen gehen|auswärts( essen)?|restaurant|eating out|eat out|dining out)"},
]
_BRAND = ("_system", "activities_created")
_lock = threading.Lock()


def _placeholder(name, rid=None):
    """Create or rename the placeholder recipe (it stays when the activity is deleted: old plans keep showing it)."""
    if rid:
        db.run("UPDATE recipes SET title=?, status='activity', kind='activity', classification='manual' WHERE id=?", name, rid)
        return rid
    rid = db.save_recipe({"title": name, "status": "activity", "origin": "activity"})
    db.run("UPDATE recipes SET kind='activity', classification='manual' WHERE id=?", rid)
    return rid


def setup():
    """Once: create the default activities. If recipes like “Reste” already exist, they are taken over (picture and plan stay)."""
    with _lock:
        if db.one("SELECT 1 FROM remembered WHERE who=? AND name=?", *_BRAND):
            return
        german = i18n.default() == "de"
        for i, s in enumerate(DEFAULT):
            name = s["name_de"] if german else s["name"]
            old = [r for r in db.rows("SELECT id, title FROM recipes WHERE status IN ('ok','takeover','import_error','without_source') ORDER BY id")
                   if re.fullmatch(s["pattern"], r["title"].strip().lower())]
            rid = None
            if old:
                # keep the one planned most often, the others point to it (nothing is deleted)
                old.sort(key=lambda r: -db.one("SELECT COUNT(*) n FROM suggestions WHERE recipe_id=?", r["id"])["n"])
                rid = old[0]["id"]
                for r in old[1:]:
                    db.run("UPDATE suggestions SET recipe_id=? WHERE recipe_id=?", rid, r["id"])
                    db.run("UPDATE courses SET recipe_id=? WHERE recipe_id=?", rid, r["id"])
                    db.run("UPDATE recipes SET status='activity', kind='activity', classification='manual' WHERE id=?", r["id"])
                _placeholder(name, rid)
            else:
                rid = _placeholder(name)
            db.run("INSERT INTO activities (name, emoji, recipe_id, frequency, weekdays, position) VALUES (?,?,?,?,?,?)",
                  name, s["emoji"], rid, s["frequency"],
                  ",".join(s["weekdays"]), i)
        db.run("INSERT OR REPLACE INTO remembered VALUES (?,?,?)", *_BRAND, "true")


def items(prepare=True):
    """The activities in their order. prepare=False: setup() already done – inside a db.transaction, where taking
    _lock after db's lock would deadlock against a caller that takes them the other way round."""
    if prepare:
        setup()
    res = []
    for a in db.rows("""SELECT a.*, r.image FROM activities a LEFT JOIN recipes r ON r.id=a.recipe_id
                        ORDER BY a.position, a.id"""):
        a["weekdays"] = [t for t in (a["weekdays"] or "").split(",") if t in DAYS]
        a["frequency"] = float(a["frequency"] or 0)
        res.append(a)
    return res


def recipe_ids():
    """All placeholder recipes (also those of deleted activities)."""
    return {r["id"] for r in db.rows("SELECT id FROM recipes WHERE status='activity'")}


def _frequency(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        raise ValueError(_("Invalid frequency.")) from None
    return min(FREQUENCY, key=lambda h: abs(h - x))


def revision():
    """The list as it is now, in one short text: a save made from an older one would overwrite another admin's edit."""
    import hashlib
    rows = db.rows("SELECT id, name, emoji, frequency, weekdays, position FROM activities ORDER BY id")
    return hashlib.sha256(repr([tuple(r.values()) for r in rows]).encode()).hexdigest()[:16]


def save(entries, rev=None):
    """Save the whole list (order as given). Missing activities are taken off the list;
    their placeholder stays so that old days in the plan are still shown correctly. rev: the revision the editor read –
    changed meanwhile (another admin): nothing is saved, the list as it is now comes back with “conflict” (without
    one – an older card – saved as before)."""
    if not isinstance(entries, list) or len(entries) > 20:
        raise ValueError(_("At most 20 activities."))
    setup()
    with db.transaction():          # the revision compared, the list written and read back as one
        if rev is not None and rev != revision():      # first: an older list gets the one of now, whatever is in it
            return dict(_listing(), conflict=True)
        _write(_checked(entries))
        return _listing()


def listing():
    """The list with its revision, read as one (a save in between cannot pair an old list with a new revision)."""
    setup()                         # before the transaction: _lock first, then db's (as every other caller)
    with db.transaction():
        return _listing()


def _listing():
    return {"activities": items(prepare=False), "frequency": frequency_names(), "revision": revision()}


def _checked(entries):
    """Every entry checked before anything is written: a list with an invalid entry changes nothing."""
    names = set()
    clean = []
    for e in entries:
        if not isinstance(e, dict):
            raise ValueError(_("Invalid activity."))
        name = re.sub(r"\s+", " ", str(e.get("name") or "")).strip()[:60]
        if not name:
            raise ValueError(_("Every activity needs a name."))
        if name.lower() in names:
            raise ValueError(_("“%s” appears twice.") % name)
        names.add(name.lower())
        wd, aid = e.get("weekdays"), e.get("id")
        wd = [] if wd is None else wd  # only a missing list means "every day"; false, 0, "" or {} are refused below
        if not isinstance(wd, list) or (aid is not None and (isinstance(aid, bool) or not isinstance(aid, int))):
            raise ValueError(_("Invalid activity."))
        days = [t for t in DAYS if t in wd] or list(DAYS)
        clean.append((aid, name, str(e.get("emoji") or "").strip()[:8], days, _frequency(e.get("frequency", 0))))
    return clean


def _write(clean):
    present = {a["id"]: a for a in db.rows("SELECT * FROM activities")}
    keep = set()
    for i, (aid, name, emoji, days, h) in enumerate(clean):
        if aid in present:
            a = present[aid]
            rid = _placeholder(name, a["recipe_id"] if db.one("SELECT 1 FROM recipes WHERE id=?", a["recipe_id"]) else None)
            db.run("UPDATE activities SET name=?, emoji=?, recipe_id=?, frequency=?, weekdays=?, position=? WHERE id=?",
                  name, emoji, rid, h, ",".join(days), i, aid)
            keep.add(aid)
        else:
            # placeholder with the same name of an activity deleted earlier: reuse it (picture, old plans)
            old = db.one("SELECT id FROM recipes WHERE status='activity' AND lower(title)=lower(?) AND id NOT IN "
                          "(SELECT recipe_id FROM activities WHERE recipe_id IS NOT NULL)", name)
            rid = _placeholder(name, old["id"] if old else None)
            keep.add(db.run("INSERT INTO activities (name, emoji, recipe_id, frequency, weekdays, position) VALUES (?,?,?,?,?,?)",
                               name, emoji, rid, h, ",".join(days), i))
    for aid in present:
        if aid not in keep:
            db.run("DELETE FROM activities WHERE id=?", aid)


def frequency_names():
    return {k: _(v) for k, v in FREQUENCY.items()}


def distribute(days, taken, rnd):
    """Put activities for the AI plan on free days.

    days: free days (ISO) that are planned anew. taken(iso) -> recipe id of the day (for all other days).
    Rules: only allowed weekdays; never two activities directly after each other; from once a week on at most that often in
    the calendar week (Mon–Sun, already planned ones count); rarer than weekly: a gap of at least 14 or 28 days.
    -> {iso: recipe_id}"""
    planned_items = items()
    ids = recipe_ids()
    free = set(days)
    choice: dict[str, int] = {}
    cache = {}

    def r_on(d):
        k = d.isoformat()
        if k in choice:
            return choice[k]
        if k in free:
            return None
        if k not in cache:
            cache[k] = taken(k)
        return cache[k]

    for a in sorted((a for a in planned_items if a["frequency"] > 0 and a["recipe_id"]), key=lambda a: -a["frequency"]):
        cand = [d for d in days if d not in choice and DAYS[dt.date.fromisoformat(d).weekday()] in a["weekdays"]]
        rnd.shuffle(cand)
        for k in cand:
            d = dt.date.fromisoformat(k)
            if any(r_on(d + dt.timedelta(days=x)) in ids for x in (-1, 1)):
                continue
            if a["frequency"] >= 1:
                mo = d - dt.timedelta(days=d.weekday())
                if sum(1 for i in range(7) if r_on(mo + dt.timedelta(days=i)) == a["recipe_id"]) >= a["frequency"]:
                    continue
            else:
                gap = round(7 / a["frequency"])
                if any(r_on(d + dt.timedelta(days=s * i)) == a["recipe_id"] for i in range(1, gap) for s in (-1, 1)):
                    continue
            choice[k] = a["recipe_id"]
    return choice
