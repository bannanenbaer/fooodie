# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Meal plan: suggestions, voting, approving a plan made by hand, and an automatic plan with variety.

The rules: docs/how-it-works.md#meal-plan
"""
import datetime as dt
import random
import sqlite3
import time
from collections.abc import Callable
from typing import Any

import settings
import db as db
import i18n
import ingredients
from i18n import _
import runtime
import sides

VALUES = ("yes", "no", "must")
HOUSEHOLD = "Voice assistant"     # speaker without a known person: may suggest and swap, never votes
SIDES = {"kartoffel": 'Potatoes', "nudeln": 'Pasta', "reis": "Rice"}
_SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


class _DayNames:
    """DAY_NAME[i] – short weekday in the language of the request."""
    def __getitem__(self, i):
        return _(_SHORT[i])


DAY_NAME = _DayNames()


class Error(Exception):
    pass


class DayFull(Error):
    """The day has as many suggestions as it may have."""


class Unavailable(Exception):
    """Cannot be done right now (e.g. storage not readable) – the same request works later: HTTP 503."""


def voters():
    raw = runtime.get("FOOODIE_VOTERS", "")
    return [w.strip() for w in raw.split(",") if w.strip()]


def admins():
    """Admins (app setting “admins”) may fix dishes without a vote, clear days and approve plans for everyone."""
    raw = runtime.get("ADMINS", "")
    return [w.strip() for w in raw.split(",") if w.strip()]


def read_only():
    raw = runtime.get("FOOODIE_READ_ONLY", "")
    return [w.strip() for w in raw.split(",") if w.strip()]


def locked() -> str | None:
    """Nobody's rights are known: no settings that can be read, not even a copy, or nobody is entered. The
    sentence that says so, or None."""
    if settings.problem() == "nothing":
        return _("Fooodie is locked: its settings file cannot be read. Recipes and allergies are kept. It opens by "
                 "itself as soon as the file is repaired or a backup is restored.")
    if settings.nobody():
        return _("Fooodie is locked: nobody is entered. Recipes and allergies are kept. It opens as soon as a "
                 "Home Assistant administrator has entered the people, in “Fooodie” in the sidebar.")
    return None


def access(who):
    """full = plan and vote (voters), read = view only, none = “Fooodie” stays closed (only if only_listed_users is on)."""
    if locked():           # nobody's rights are known: closed until the settings are back
        return "none"
    if who in voters():
        return "full"
    if who in read_only() or runtime.get("FOOODIE_ONLY_LISTED_USERS", "false").lower() != "true":
        return "read"
    return "none"


_request = __import__("threading").local()
MAX_DAYS = 31          # nowhere are more days handled at once (plan, AI plan, vote, shopping) – protects against overload


def request_set(checked):
    """For the current HTTP request: verified person (sidebar/API key) or None (name only sent along)."""
    _request.active, _request.who = True, checked


def request_end():
    _request.active = False


def is_admin(who):
    """Admin – and for a request from outside really this person (not just a name sent along)."""
    if who not in admins():
        return False
    return not getattr(_request, "active", False) or getattr(_request, "who", None) == who


def check_admin(who):
    if who not in admins():
        raise Error(_('Only an admin may do that (app setting “admins”).'))
    if not is_admin(who):
        raise Error(_('Admin actions only work in the Fooodie sidebar (or with an API key) – there it is certain who you are.'))


SIDES_MAX = 5           # side dishes per day
SUGGESTIONS_MAX = 20    # suggestions per day: every plan view reads and checks them all


def days_limit(days, default=7):
    try:
        n = int(days if days not in (None, "") else default)
    except (TypeError, ValueError):
        raise Error(_('Days must be a number.')) from None
    return max(1, min(MAX_DAYS, n))


def check_who(who):
    if who not in voters():
        raise Error(_('“%s” may not vote or plan (view only).') % (who or "unknown"))


def today():
    return dt.date.today()


def iso(d):
    return d.isoformat()


def _date(s):
    return dt.date.fromisoformat(s)


def date_near(s):
    """For new entries: one year back to two years ahead (otherwise the list grows without sense)."""
    d = _date(str(s or ""))
    if not -366 <= (d - today()).days <= 731:
        raise Error(_('Date is too far away.'))
    return d


# ---------------------------------------------------------------- suggestions and votes
def suggest(date, recipe_id, who, source="manual", plan_id=None, note=None, ballot=True):
    if source not in ("ai", "mealie", "voice"):
        check_who(who)
    date = iso(date_near(date))
    if note is not None:
        note = str(note).strip()[:300] or None       # shown to everyone in plan, poll and TV
    # looked up, added and voted for as one (Codex 13); the language fixed first – never looked up under the lock
    with i18n.temporarily(i18n.language()), db.transaction():
        return _suggest_rows(date, recipe_id, who, source, plan_id, note, ballot)[0]


def _day_full():
    return _("At most %d suggestions per day – delete one first or ask an admin.") % SUGGESTIONS_MAX


def _suggest_rows(date, recipe_id, who, source, plan_id, note, ballot):
    """suggest() inside a transaction the caller holds -> (id, the suggestion that was there already or None)."""
    if not db.one("SELECT id FROM recipes WHERE id=? AND status<>'preview'", recipe_id):
        raise Error(_('Recipe %s does not exist.') % recipe_id)
    old = db.one("SELECT * FROM suggestions WHERE date=? AND recipe_id=?", date, recipe_id)
    if not old and _full(date):
        raise DayFull(_day_full())
    vid = old["id"] if old else db.run(
        "INSERT INTO suggestions (date, recipe_id, author, ts, source, plan_id, note) VALUES (?,?,?,?,?,?,?)",
        date, recipe_id, who, time.time(), source, plan_id, note)
    if ballot and who in voters():
        _vote_rows(vid, date, who, "yes")
    return vid, old


def _said_full(days):
    """The hint beside an AI plan: these days stay as they are."""
    if not days:
        return []
    names = ", ".join(DAY_NAME[_date(d).weekday()] for d in sorted(days))
    return [{"days": sorted(days), "text": "%s: %s" % (names, _day_full())}]


def _full(date):
    return db.one("SELECT COUNT(*) n FROM suggestions WHERE date=?", date)["n"] >= SUGGESTIONS_MAX


def vote(vid, who, value):
    check_who(who)
    if value not in (None, "", "away") and value not in VALUES:
        raise Error(_('Vote must be ja, nein or unbedingt.'))
    # looked up, the other yes dropped and this one stored as one: two votes of the same person at once (two devices)
    # leave one yes per day (Codex 13); the replacement after a no only once it is stored
    with i18n.temporarily(i18n.language()), db.transaction():
        v = db.one("SELECT * FROM suggestions WHERE id=?", vid)
        if not v:
            raise Error(_('Suggestion does not exist.'))
        _vote_rows(vid, v["date"], who, value)
    if value == "no":
        fallback(v["date"], who)


def _vote_rows(vid, date, who, value):
    """The votes of a vote, inside a transaction the caller holds."""
    if value in (None, "", "away"):
        db.run("DELETE FROM votes WHERE suggestion_id=? AND who=?", vid, who)
        return
    if value in ("yes", "must"):
        # Everybody is for only one dish per day – the other yes vote is dropped.
        db.run("""DELETE FROM votes WHERE who=? AND value IN ('yes','must') AND suggestion_id IN
                 (SELECT id FROM suggestions WHERE date=? AND id<>?)""", who, date, vid)
    db.run("INSERT OR REPLACE INTO votes (suggestion_id, who, value, ts) VALUES (?,?,?,?)", vid, who, value, time.time())


MAX_FALLBACK = 4      # at most this many AI suggestions per day on its own – after that the family decides by hand
_fallback_lock = __import__("threading").Lock()   # two 👎 at the same time (two people at once) -> only one replacement


def fallback(date, who):
    """If all suggestions of a day are rejected, the AI suggests another dish on its own (and learns from the rejection).
    -> plan info or None. Errors here must never disturb voting."""
    with runtime.keep_going():
        try:
            with _fallback_lock:
                if _date(date) < today() or day(date)["status"] != "rejected":
                    return None
                if db.one("SELECT COUNT(*) n FROM suggestions WHERE date=? AND source='ai'", date)["n"] >= MAX_FALLBACK:
                    return None
                return ai_plan(who, date, 1)
        except Error:          # e.g. no matching recipe – then the day stays “rejected”
            return None
    return None


def move(author, after, who):
    """Move dishes (with all suggestions and votes) from one day to another; if the target day is taken, they are swapped."""
    check_who(who)
    author, after = iso(date_near(author)), iso(date_near(after))     # only real, canonical dates (2027-W50-5 hides dishes)
    if author == after:
        return
    admin = is_admin(who)
    if not admin and (_date(after) < today() or _date(author) < today()):
        raise Error(_("Past days cannot be moved."))
    # as one: the fresh-things job in between would see a dish without its held rows – and an admin's fix in between is
    # seen; the language first, never looked up under the lock
    with i18n.temporarily(i18n.language()), db.transaction():
        if not admin and db.one("SELECT 1 FROM suggestions WHERE date IN (?,?) AND fixed IS NOT NULL AND fixed<>''", author, after):
            raise Error(_("A day fixed by an admin can only be moved by an admin."))
        a = [r["id"] for r in db.rows("SELECT id FROM suggestions WHERE date=?", author)]
        b = [r["id"] for r in db.rows("SELECT id FROM suggestions WHERE date=?", after)]
        if not a:
            raise Error(_('Nothing is planned on this day.'))
        for i in a:
            db.run("UPDATE suggestions SET date=? WHERE id=?", after, i)
        for i in b:
            db.run("UPDATE suggestions SET date=? WHERE id=?", author, i)
        # move days already put on the shopping list along, so nothing ends up on it twice
        # only the dishes' rows: the courses stay on their day, and so do theirs (Codex 9)
        ua = db.rows("SELECT * FROM shopped WHERE date=? AND recipe_id>0", author)
        ub = db.rows("SELECT * FROM shopped WHERE date=? AND recipe_id>0", after)
        db.run("DELETE FROM shopped WHERE date IN (?,?) AND recipe_id>0", author, after)
        for r in ua:
            db.run("INSERT OR REPLACE INTO shopped VALUES (?,?,?)", after, r["recipe_id"], r["ts"])
        for r in ub:
            db.run("INSERT OR REPLACE INTO shopped VALUES (?,?,?)", author, r["recipe_id"], r["ts"])
        # fresh things held back for a dish (shopping.py) go along with it; the menu's courses stay on their day
        # (read, deleted and written again like shopped: the same dish on both days must not collide on the key)
        fa = db.rows("SELECT * FROM fresh_later WHERE date=? AND recipe_id>0", author)
        fb = db.rows("SELECT * FROM fresh_later WHERE date=? AND recipe_id>0", after)
        db.run("DELETE FROM fresh_later WHERE date IN (?,?) AND recipe_id>0", author, after)
        for r, d in [(r, after) for r in fa] + [(r, author) for r in fb]:
            db.run("INSERT OR IGNORE INTO fresh_later VALUES (?,?,?,?,?,?)", d, r["recipe_id"], r["name"], r["title"],
                   r["ts"], r["lang"])
        # what was left out as at home goes along too (the reminder asks for it on the dish's day)
        la = db.rows("SELECT * FROM left_out WHERE date=? AND recipe_id>0", author)
        lb = db.rows("SELECT * FROM left_out WHERE date=? AND recipe_id>0", after)
        db.run("DELETE FROM left_out WHERE date IN (?,?) AND recipe_id>0", author, after)
        for r, d in [(r, after) for r in la] + [(r, author) for r in lb]:
            db.run("INSERT OR IGNORE INTO left_out VALUES (?,?,?)", d, r["recipe_id"], r["name"])


def fix(vid, who, fixed=True):
    """Admin: the dish is fixed for the day – no matter how people voted. fixed=False releases it again."""
    check_admin(who)
    with i18n.temporarily(i18n.language()), db.transaction():       # as one: not moved to another day in between
        v = db.one("SELECT * FROM suggestions WHERE id=?", vid)
        if not v:
            raise Error(_('Suggestion does not exist.'))
        db.run("UPDATE suggestions SET fixed=NULL WHERE date=?", v["date"])
        if fixed:
            db.run("UPDATE suggestions SET fixed=? WHERE id=?", who, vid)
    return day(v["date"])


def day_empty(date, who):
    """Admin: take everything of a day out of the plan (suggestions and votes)."""
    check_admin(who)
    _date(date)
    with runtime.keep_going():         # learning must never prevent deleting
        import learning
        learning.backup_before_delete(date, who)
    with db.transaction():           # as one: a job in between sees the day whole or empty
        gone = db.rows("SELECT id FROM suggestions WHERE date=?", date)
        for v in gone:
            db.run("DELETE FROM votes WHERE suggestion_id=?", v["id"])
        db.run("DELETE FROM suggestions WHERE date=?", date)
        # the dishes' shopping marks go with them; the courses stay – and their marks (Codex 9)
        db.run("DELETE FROM shopped WHERE date=? AND recipe_id>0", date)
        db.run("DELETE FROM fresh_later WHERE date=? AND recipe_id>0", date)
        db.run("DELETE FROM left_out WHERE date=? AND recipe_id>0", date)
        if gone:     # “everything at home” was for the dish now gone (a day of courses only keeps them and its mark)
            db.run("DELETE FROM home_days WHERE date=?", date)
    return day(date)


def for_all_approve(pid, who):
    """Admin: a plan made by hand counts as approved by everyone; its dishes are fixed (also against other suggestions)."""
    check_admin(who)
    # read and fixed as one: days swapped by someone else in between would lose a mark set a moment before
    with i18n.temporarily(i18n.language()), db.transaction():
        p = plan_info(pid)
        if not p:
            raise Error(_('Plan does not exist.'))
        for w in voters():
            db.run("INSERT OR IGNORE INTO approvals VALUES (?,?,?)", pid, w, time.time())
        for t in p["days"]:
            db.run("UPDATE suggestions SET fixed=NULL WHERE date=?", t["date"])
        for t in p["days"]:
            db.run("UPDATE suggestions SET fixed=? WHERE id=?", who, t["suggestion_id"])
    return plan_info(pid)


# ---------------------------------------------------------------- voting via notification (“swipe vote”)
def poll_create(who, start, days, only=None):
    """Send the plan for a period to the vote. -> (id, start, end_date, number of dishes)."""
    check_who(who)
    s = _date(start) if start else today()
    e = s + dt.timedelta(days=days_limit(days) - 1)
    if e < today():               # nobody would see a card, but the open vote would be gone
        raise Error(_('This period is over – there is nothing left to vote on.'))
    if (s - today()).days > MAX_DAYS:
        raise Error(_('Date is too far away.'))
    n = db.one("SELECT COUNT(*) n FROM suggestions WHERE date BETWEEN ? AND ?", iso(s), iso(e))["n"]
    if not n:
        raise Error(_('Nothing is planned in this period yet – add dishes first.'))
    # a new poll replaces the author's open ones (test polls apart): every GET /poll recomputes each open poll (F26)
    with db.transaction():          # replaced as one: a failed insert keeps the old poll, two at once leave one
        db.run("DELETE FROM polls WHERE author=? AND end_date>=? AND only IS ?", who, iso(today()), only)
        aid = db.run("INSERT INTO polls (author, start, end_date, ts, only) VALUES (?,?,?,?,?)",
                     who, iso(s), iso(e), time.time(), only)
    return {"id": aid, "start": iso(s), "end_date": iso(e), "dishes": n}


def open_cards(who):
    """All dishes of running polls (period not over) on which “who” has not said anything yet.
    Done as well: rejected ones, and the day's other dishes once “who” is in favour of one (what is suggested later
    is asked again)."""
    if who not in voters():
        return {"cards": []}
    since = db.rows("SELECT * FROM polls WHERE end_date >= ? AND (only IS NULL OR only=?) ORDER BY ts DESC", iso(today()), who)
    chosen = {r["date"]: r["ts"] for r in db.rows("""SELECT v.date, MAX(s.ts) ts FROM votes s
        JOIN suggestions v ON v.id=s.suggestion_id WHERE s.who=? AND s.value<>'no' GROUP BY v.date""", who)}
    cards, seen, author = [], set(), None
    for a in since:
        d = max(_date(a["start"]), today())
        until = min(_date(a["end_date"]), today() + dt.timedelta(days=MAX_DAYS))      # also limit old, too long entries
        while d <= until:
            t = day(iso(d))
            if t["status"] != "fixed":                       # fixed dishes need no vote
                for v in t["suggestions"]:
                    if v["id"] in seen or rejected(v) or v["ts"] <= chosen.get(v["date"], 0) or any(s["who"] == who for s in v["votes"]):
                        continue
                    seen.add(v["id"])
                    author = author or a["author"]
                    cards.append({"suggestion_id": v["id"], "date": v["date"], "recipe_id": v["recipe_id"], "title": v["title"],
                                   "image": v["image"], "minutes": v["minutes"], "author": v["author"], "source": v["source"], "note": v["note"],
                                   "for_it": v["for_it"], "against": v["against"], "other": len(t["suggestions"]) - 1})
            d += dt.timedelta(days=1)
    cards.sort(key=lambda k: (k["date"], k["suggestion_id"]))
    return {"cards": cards, "author": author}


def withdraw(vid, who):
    """Withdraw your own suggestion (only while nobody else is in favour)."""
    check_who(who)
    with db.transaction():          # read, check and delete as one: an admin's fix in between is seen
        v = db.one("SELECT * FROM suggestions WHERE id=?", vid)
        if not v or v["author"] != who:
            raise Error(_('Only your own suggestions can be withdrawn.'))
        if not is_admin(who):          # as in move(): what an admin fixed, and what is past, stays (F24)
            if v.get("fixed"):
                raise Error(_('The day was fixed by the admin – please ask an admin.'))
            if v["date"] < iso(today()):
                raise Error(_("Past days can no longer be changed."))
        if db.one("SELECT 1 FROM votes WHERE suggestion_id=? AND who<>? AND value<>'no'", vid, who):
            raise Error(_("Others are already in favour – please don't withdraw it any more."))
        # the shopping marks stay: its things are still on the list – suggested again, they are not bought twice
        db.run("DELETE FROM votes WHERE suggestion_id=?", vid)
        db.run("DELETE FROM suggestions WHERE id=?", vid)


def suggestion_delete(vid, who):
    """Delete a single suggestion (with its votes). Admins: any; everyone else: their own, as long as nobody else is in favour.
    A deleted AI suggestion counts for learning like “taken out of the plan”. -> the day afterwards."""
    v = db.one("SELECT * FROM suggestions WHERE id=?", vid)
    if not v:
        raise Error(_('Suggestion does not exist.'))
    if not is_admin(who):
        withdraw(vid, who)
        return day(v["date"])
    with runtime.keep_going():         # learning must never prevent deleting
        import learning
        learning.backup_suggestion(v, who)
    with db.transaction():
        db.run("DELETE FROM votes WHERE suggestion_id=?", vid)
        db.run("DELETE FROM suggestions WHERE id=?", vid)
        if not db.one("SELECT 1 FROM suggestions WHERE date=? AND recipe_id=?", v["date"], v["recipe_id"]):
            for table in ("shopped", "fresh_later", "left_out"):          # shopping may compute the dish again, as after day_empty
                db.run("DELETE FROM %s WHERE date=? AND recipe_id=?" % table, v["date"], v["recipe_id"])
    return day(v["date"])


COURSES = ("starter", "side", "dessert")
# without a photo; a ready side has its own
COURSE_EMOJI = {"starter": "🥗", "side": "🍽️", "dessert": "🍰"}


def courses(date):
    """Menu of a day: starter, sides, dessert (recipe or free text)."""
    # a course whose recipe is gone (older versions left such rows behind) is no course (scan 2026-12-19 F24)
    rows = db.rows("""SELECT g.*, r.title, r.image FROM courses g LEFT JOIN recipes r ON r.id=g.recipe_id
                      WHERE g.date=? AND (g.recipe_id IS NULL OR r.id IS NOT NULL) ORDER BY g.ts, g.id""", date)
    for g in rows:
        g["title"] = g["title"] or g["text"]
        ready = sides.find(g["text"]) if g["kind"] == "side" and g["text"] else None
        g["emoji"] = ready and ready["emoji"] or COURSE_EMOJI.get(g["kind"], "🍽️")
    return sorted(rows, key=lambda g: COURSES.index(g["kind"]) if g["kind"] in COURSES else 9)


def course_add(date, kind, who, recipe_id=None, text=None):
    check_who(who)
    if kind not in COURSES:
        raise Error(_("Course must be starter, side or dessert."))
    text = None if recipe_id else str(text or "").strip()[:80] or None
    if not recipe_id and not text:
        raise Error(_("Please choose a recipe or type something."))
    date = iso(date_near(date))      # one form of the date: "2027-W50-5" must not hide rows from courses(date)
    # check and insert as one: two sides at once cannot pass the limit (the language first: it may ask Home Assistant)
    with i18n.temporarily(i18n.language()), db.transaction():
        # a preview can still be discarded – a course must not point at it then (as suggest, scan 2026-12-19 F24);
        # checked inside: a recipe deleted for good at the same moment leaves no course behind
        if recipe_id and not db.one("SELECT 1 FROM recipes WHERE id=? AND status<>'preview'", int(recipe_id)):
            raise Error(_("Recipe %s does not exist.") % recipe_id)
        # a side whose recipe is gone is no side (as in courses()): it does not count against the limit either
        if kind == "side" and db.one("""SELECT COUNT(*) n FROM courses g LEFT JOIN recipes r ON r.id=g.recipe_id
                                         WHERE g.date=? AND g.kind='side' AND (g.recipe_id IS NULL OR r.id IS NOT NULL)""",
                                      date)["n"] >= SIDES_MAX:
            raise Error(_("At most %d side dishes per day.") % SIDES_MAX)     # every plan view loads them all (F13)
        if kind != "side":            # starter/dessert: one per day, replaced – with its shopping marks (Codex 6)
            for g in db.rows("SELECT id FROM courses WHERE date=? AND kind=?", date, kind):
                _course_forget(g["id"])
            db.run("DELETE FROM courses WHERE date=? AND kind=?", date, kind)
        gid = _course_id()
        _course_forget(gid)           # nothing left over under this key from older versions
        db.run("INSERT INTO courses (id, date, kind, recipe_id, text, who, ts) VALUES (?,?,?,?,?,?,?)",
               gid, date, kind, int(recipe_id) if recipe_id else None, text, who, time.time())
    return {"id": gid, "courses": courses(date)}


def course_remove(gid, who):
    check_who(who)
    with i18n.temporarily(i18n.language()), db.transaction():           # the course and its shopping marks as one (Codex 6)
        g = db.one("SELECT * FROM courses WHERE id=?", int(gid))
        if not g:
            raise Error(_("Does not exist any more."))
        db.run("DELETE FROM courses WHERE id=?", g["id"])
        _course_forget(g["id"])
    return {"courses": courses(g["date"])}


def _course_forget(gid):
    """The shopping marks of a course (key -id): taken over, held back, left out – gone with it, inside the caller's
    transaction. Its id is never given again (_course_id), so a new course inherits nothing."""
    db.run("DELETE FROM shopped WHERE recipe_id=?", -int(gid))
    db.run("DELETE FROM fresh_later WHERE recipe_id=?", -int(gid))
    db.run("DELETE FROM left_out WHERE recipe_id=?", -int(gid))


def _course_id():
    """A new course id, never one used before: SQLite gives the highest deleted one again (Codex 6). The last one given
    is remembered; inside the caller's transaction."""
    last = db.one("SELECT value FROM remembered WHERE who='_system' AND name='course_last_id'")
    top = db.one("SELECT MAX(id) m FROM courses")["m"] or 0
    gid = max(int(last["value"]) if last else 0, top) + 1
    db.run("INSERT OR REPLACE INTO remembered VALUES ('_system','course_last_id',?)", str(gid))
    return gid


def day(date):
    """All suggestions of a day with votes and decision – and whether it is marked “everything at home” (shopping.py)."""
    res = _day(date)
    # from today on, like shopping.home_dates(): a past mark counts for nothing
    res["at_home"] = bool(settings.value("home_days")) and str(date) >= today().isoformat() and \
        (db.one("SELECT what FROM home_days WHERE date=?", date) or {}).get("what") == meals_of(date, res)
    return res


def meals_of(date, t=None):
    """What is planned on a day, as one text: the dish and the courses (a “whole day at home” mark stands for these).
    t: the day as day() made it (saves working it out again). The dish and each course count with their id and time of
    adding: the same recipe suggested again after the day was emptied is another meal, and SQLite may give a new row
    the id of a removed one."""
    t = t or _day(date)
    v = next((v for v in t["suggestions"] if v["id"] == t["winner"]), None) if t["winner"] else None
    dish = "%s:%s@%r" % (v["recipe_id"], v["id"], v["ts"]) if v else ""
    return "%s|%s" % (dish, ",".join("%s@%r" % (g["id"], g["ts"]) for g in sorted(t["courses"], key=lambda g: g["id"])))


def rejected(suggestion):
    """More than half of those who vote are against it."""
    return len(suggestion["against"]) > len(voters()) / 2


def _day(date):
    W = voters()
    half = len(W) / 2
    vs = db.rows("""SELECT v.*, r.title, r.image, r.minutes, r.status = 'activity' AS activity,
                           (SELECT a.emoji FROM activities a WHERE a.recipe_id=r.id) AS emoji
                    FROM suggestions v JOIN recipes r ON r.id=v.recipe_id WHERE v.date=? ORDER BY v.ts, v.id""", date)
    voted = set()
    by: dict[int, list] = {v["id"]: [] for v in vs}         # the votes of all of the day's suggestions in one query
    if vs:
        for s in db.rows("SELECT suggestion_id, who, value FROM votes WHERE suggestion_id IN (%s) ORDER BY suggestion_id, ts"
                         % ",".join("?" * len(by)), *by):
            by[s.pop("suggestion_id")].append(s)
    for v in vs:
        st = [s for s in by[v["id"]] if s["who"] in W]
        v["votes"] = st
        v["for_it"] = [s["who"] for s in st if s["value"] in ("yes", "must")]
        v["against"] = [s["who"] for s in st if s["value"] == "no"]
        v["must"] = [s["who"] for s in st if s["value"] == "must"]
        voted |= {s["who"] for s in st}
    res = {"date": date, "suggestions": vs, "winner": None, "status": "empty",
           "missing": [w for w in W if w not in voted], "courses": courses(date)}
    fixed = next((v for v in vs if v.get("fixed")), None)
    if fixed:                                                   # fixed by an admin – the vote does not count
        res["winner"], res["status"], res["fixed_by"] = fixed["id"], "fixed", fixed["fixed"]
        return res
    cand = [v for v in vs if not rejected(v)]
    if not cand:
        if vs:
            res["status"] = "rejected"
        return res
    draw_from = today() + dt.timedelta(days=int(settings.value("draw_days_before")))
    if settings.value("decision") == "all":
        # Everybody has to be in favour – otherwise it stays open until lots are drawn shortly before
        agreed = [v for v in cand if len(v["for_it"]) == len(W) and not v["against"]]
        if agreed:
            res["winner"], res["status"] = agreed[0]["id"], "majority"
            return res
        if _date(date) > draw_from:
            res["winner"], res["status"] = cand[0]["id"], "pending"
            return res
    majority = [v for v in cand if len(v["for_it"]) > half]
    if majority:
        res["winner"], res["status"] = majority[0]["id"], "majority"
        return res
    if len(cand) == 1:
        res["winner"], res["status"] = cand[0]["id"], "listed"   # only suggestion (e.g. from the plan)
        return res
    most = max(len(v["for_it"]) for v in cand)
    top = [v for v in cand if len(v["for_it"]) == most]
    if len(top) == 1 and not res["missing"]:
        res["winner"], res["status"] = top[0]["id"], "most"
        return res
    if not res["missing"] or _date(date) <= draw_from:
        go = random.Random("%s|%s" % (date, ",".join(str(v["id"]) for v in top)))  # stays the same on reload
        res["winner"], res["status"] = go.choice(top)["id"], "drawn"
        res["draw_unter"] = [v["id"] for v in top]
        return res
    res["winner"], res["status"] = top[0]["id"], "pending"    # provisional, votes are still missing
    return res


def persons(date: str) -> int:
    """For how many people a day is shopped: the servings of its main dish – without one, everybody in Fooodie."""
    r = db.recipe(winner_recipe(date) or 0)
    if r and r["status"] != "activity":
        return r["servings"] or 4
    return len({*voters(), *read_only()}) or 1


def course_lines(g: dict[str, Any]) -> list[str]:
    """The ingredient lines of a course: those of its recipe, or its text – a ready side with its amount."""
    if g["recipe_id"]:
        return list((db.recipe(g["recipe_id"]) or {}).get("ingredients") or [])
    return [sides.to_buy(g["text"], persons(g["date"])) if g["kind"] == "side" else g["text"]]


def winner_recipe(date):
    t = day(date)
    if not t["winner"]:
        return None
    return next(v["recipe_id"] for v in t["suggestions"] if v["id"] == t["winner"])


# ---------------------------------------------------------------- classification and variety
_MEAT_WORD = __import__("re").compile(
    r"\brind|\bschwein|hähnchen|hühnchen|\bhuhn|hühner|suppenhuhn|\bpute|geflügel|chicken|beef|pork|"
    r"\bspeck|bacon|pancetta|schinken|prosciutto|serrano|\bwurst|würst|wurst\b|salami|salsiccia|chorizo|cabanossi|lyoner|"
    r"\bhack|\bmett\b|mettwurst|frikadell|kass?ler|kasseler|leberkäse|fleischkäse|kalb|\blamm|\bente\b|entenbrust|\bgans|"
    r"hirsch|\breh\b|rehkeule|rehrücken|wildschwein|wildfond|ochse|gulasch|corned|fleisch(?!tomate|los)")
_FISH_WORD = __import__("re").compile(
    r"fisch|hering|matjes|makrele|zander|dorade|muschel|calamar|scampi|garnele|krabbe|sardell|sardine|anchovi|"
    r"kabeljau|seelachs|lachs|forelle|scholle|pangasius|rotbarsch|surimi|shrimp")
_NONE_MEAT = __import__("re").compile(r"vegetarisch|veggie|vegan|fleischlos|ersatz|soja|tofu|seitan|ohne fleisch|pilzgulasch|gemüsegulasch")


def _meat_after_word(lines):
    """Fallback when the ingredient catalogue recognises nothing (“Kassler”, “Fischstäbchen”): by words in the ingredient lines."""
    res = []
    for z in lines:
        t = str(z or "").lower()
        if t.lstrip().startswith("##") or _NONE_MEAT.search(t):
            continue
        if _FISH_WORD.search(t):
            res.append("fish")
        elif _MEAT_WORD.search(t):
            res.append("meat")
    return res


def classification(recipe):
    """{'meat': 'meat'|'fish'|None, 'side': 'kartoffel'|'nudeln'|'reis'|None}"""
    kinds = []
    for z in recipe.get("ingredients") or []:
        fallback = bool(_NONE_MEAT.search(str(z or "").lower()))       # “vegetarisches Hack”, “Tofu-Würstchen”
        for t in ingredients.split(z):
            a = ingredients.kind_by(t["name"])
            if a and not (fallback and a in ("meat", "fish")):
                kinds.append(a)
    # title only if the recipe has no ingredients (“Pfannkuchen-Spaghetti” are not pasta)
    for word in ([] if recipe.get("ingredients") else (recipe.get("title") or "").replace("-", " ").split()):
        k = ingredients.catalog_search(word)
        a = ingredients.kind_by(k) if k else None
        if a:
            kinds.append(a)
    if "meat" not in kinds and "fish" not in kinds:
        kinds += _meat_after_word(recipe.get("ingredients") or [])
    meat = "meat" if "meat" in kinds else ("fish" if "fish" in kinds else None)
    side = next((a for a in ("kartoffel", "nudeln", "reis") if a in kinds), None)
    return {"meat": meat, "side": side}


DISH_KINDS = [   # (kind, words in the title) – the same kind not shortly after each other (“something different every day”)
    ("Burger/Sandwich", r"burger|hot.?dog|sloppy joe|sandwich|bagel|banh mi|wrap|döner|gyros(?!-auflauf)"),
    ("Paniertes", r"nugget|fried chicken|schnitzel|backfisch|paniert|cordon"),
    ("Suppe/Eintopf", r"suppe|eintopf|borschtsch|soljanka|stew|bigos|chili"),
    ("Curry", r"curry|tikka|masala|\bdal\b|korma"),
    ("Auflauf", r"auflauf|gratin|lasagne|cannelloni|moussaka"),
    ("Gulasch/Ragout", r"gulasch|ragout|geschnetzel|stroganoff|frikassee"),
    ("Pizza/Flammkuchen", r"pizza|flammkuchen"),
    ("Pfanne/Wok", r"pfanne|bratnudeln|\bwok|bratreis"),
    ("Braten", r"braten|roulade|keule|haxe"),
    ("Pfannkuchen", r"pfannkuchen|eierkuchen|crêpe|kaiserschmarrn|french.toast"),
    ("Salat", r"salat"),
    ("Hackbällchen", r"frikadell|klopse|bällchen|albondigas|köttbullar|hackbraten"),
]


def dish_kind(recipe):
    import re
    t = (recipe.get("title") or "").lower()
    return next((name for name, pattern in DISH_KINDS if re.search(pattern, t)), None)


def _conflict(a, b):
    """Reasons why two dishes do not fit directly after each other."""
    g = []
    if a and b:
        if a["meat"] == "meat" and b["meat"] == "meat" and settings.value("meat_not_in_a_row"):
            g.append(_("meat twice"))
        if a["side"] and a["side"] == b["side"] and settings.value("side_not_in_a_row"):
            g.append(_("%s twice") % _(SIDES[a["side"]]))
    return g


def variety(sequence):
    """sequence: [(date, recipe_dict|None)] in the order of the days -> hints."""
    hints = []

    def counts(r):        # leftovers, eating out and dishes without ingredients say nothing about meat or sides
        return bool(r) and r.get("status") != "activity" and bool(r.get("ingredients"))
    eo = [(d, classification(r) if counts(r) else None, r) for d, r in sorted(sequence, key=lambda x: str(x[0]))]
    for (d1, a, _r1), (d2, b, _r2) in zip(eo, eo[1:], strict=False):
        if (_date(d2) - _date(d1)).days != 1:
            continue
        for reason in _conflict(a, b):
            hints.append({"days": [d1, d2], "text": _('%s and %s: %s in a row') % (
                DAY_NAME[_date(d1).weekday()], DAY_NAME[_date(d2).weekday()], reason)})
    return sorted(hints, key=lambda h: str((h.get("days") or [""])[0]))


# ---------------------------------------------------------------- plans
def plan_info(pid):
    p = db.one("SELECT * FROM plans WHERE id=?", pid)
    if not p:
        return None
    W = voters()
    p["approvals"] = [f["who"] for f in db.rows("SELECT who FROM approvals WHERE plan_id=? ORDER BY ts", pid) if f["who"] in W]
    p["approved"] = p["kind"] == "ai" or len(p["approvals"]) > len(W) / 2
    p["missing"] = [w for w in W if w not in p["approvals"]] if p["kind"] == "manual" else []
    p["days"] = [{"date": v["date"], "recipe_id": v["recipe_id"], "suggestion_id": v["id"]} for v in
                 db.rows("SELECT * FROM suggestions WHERE plan_id=? ORDER BY date", pid)]
    return p


def manual_plan(who, mapping):
    """mapping: {date: recipe_id}. Creates a plan that the others have to approve."""
    check_who(who)
    if not mapping or not isinstance(mapping, dict):
        raise Error(_('The plan is empty.'))
    if len(mapping) > MAX_DAYS:
        raise Error(_('At most %d days at once.') % MAX_DAYS)
    for d in mapping:
        if not -1 <= (_date(d) - today()).days <= 90:
            raise Error(_('Only days from today (up to three months ahead).'))
    try:                              # every input read first: nothing is stored for a plan that cannot be made (Codex 14)
        chosen = {iso(date_near(d)): int(mapping[d]) for d in mapping}
    except (TypeError, ValueError) as e:
        raise Error(_('Recipe %s does not exist.') % ", ".join(str(v) for v in mapping.values())) from e
    if len(chosen) != len(mapping):  # the same day written twice ("2026-12-23" and "2026-W52-3"): one dish would vanish
        raise Error(_('Invalid date.'))
    days = sorted(chosen)
    with i18n.temporarily(i18n.language()), db.transaction():           # the plan, its suggestions, votes and approval as one: an error stores none of it
        pid = db.run("INSERT INTO plans (kind, author, start, end_date, ts) VALUES ('manual',?,?,?,?)",
                     who, days[0], days[-1], time.time())
        taken = 0
        for d in days:
            vid, old = _suggest_rows(d, chosen[d], who, "plan", pid, None, True)
            if old is None:
                taken += 1
            elif old["plan_id"] is None:  # suggested before without a plan: it is part of this one now (Codex 15)
                db.run("UPDATE suggestions SET plan_id=? WHERE id=?", pid, vid)
                taken += 1
            # in another plan already: stays there (that plan is not changed)
        if not taken:
            raise Error(_('These dishes are already part of another plan.'))
        db.run("INSERT OR REPLACE INTO approvals VALUES (?,?,?)", pid, who, time.time())
    info = plan_info(pid)
    info["hints"] = variety([(d, db.recipe(chosen[d])) for d in days])
    return info


def approve(pid, who):
    """Approve a plan as a whole: a yes vote for every plan day on which you are not yet in favour of anything else."""
    check_who(who)
    p = plan_info(pid)
    if not p:
        raise Error(_('Plan does not exist.'))
    for t in p["days"]:
        already = db.one("""SELECT 1 FROM votes s JOIN suggestions v ON v.id=s.suggestion_id
                           WHERE v.date=? AND s.who=? AND s.value IN ('yes','must')""", t["date"], who)
        owned = db.one("SELECT value FROM votes WHERE suggestion_id=? AND who=?", t["suggestion_id"], who)
        if not already and not (owned and owned["value"] == "no"):
            vote(t["suggestion_id"], who, "yes")
    db.run("INSERT OR REPLACE INTO approvals VALUES (?,?,?)", pid, who, time.time())
    return plan_info(pid)


def change(date, recipe_id, who, note=None, plan_id=None):
    """Suggest something else for a day (for a plan by hand or the AI plan). That is then voted on."""
    return suggest(date, recipe_id, who, source="change", plan_id=None, note=note)


def cooked():
    """recipe_id -> {last_used: date, times: count} from the decided past days (including today)."""
    res: dict[int, dict[str, Any]] = {}
    for r in db.rows("SELECT DISTINCT date FROM suggestions WHERE date<=? ORDER BY date", iso(today())):
        rid = winner_recipe(r["date"])
        if rid:
            e = res.setdefault(rid, {"last_used": None, "times": 0})
            e["last_used"], e["times"] = r["date"], e["times"] + 1
    return res


def _last_eaten(days=28):
    res = {}
    for i in range(1, days + 1):
        d = iso(today() - dt.timedelta(days=i))
        r = winner_recipe(d)
        if r and r not in res:
            res[r] = i
    return res


def _popular():
    p: dict[int, int] = {}
    for s in db.rows("""SELECT v.recipe_id, s.value FROM votes s JOIN suggestions v ON v.id=s.suggestion_id"""):
        p[s["recipe_id"]] = p.get(s["recipe_id"], 0) + {"yes": 1, "must": 2, "no": -1}[s["value"]]
    return p


# set by server.py: recipe_search.launch(who, start, days, needed) – search the web for missing recipes
SEARCH: Callable[[str, str, int, list[dict[str, Any]]], list[str]] | None = None


def wish_text(d):
    """Reasons (“Why?”) for the changes on a day. For AI suggestions only the wish taken over, not the title hint."""
    parts = []
    for v in db.rows("SELECT source, note FROM suggestions WHERE date=? AND note IS NOT NULL", d):
        if v["source"] == "ai":
            parts += [m.group(1) for m in __import__("re").finditer(r"Wunsch: ([^·]+)", v["note"])]
        elif v["source"] in ("change", "manual", "plan"):
            parts.append(v["note"])
    return " | ".join(parts)              # one note never negates the next (“mag ich nicht” + “vegetarisch”, also turned round)


def ai_day(who, date, reason=None, fixed=False, do_search=None):
    """“🤖 AI: something else”: another dish from the AI for one day – even if there is already something.
    reason (“No meat”, “too elaborate”) counts as a wish for this day and the AI learns from it.
    who = HOUSEHOLD: voice assistant without a known person – may swap, but does not vote."""
    if who != HOUSEHOLD:
        check_who(who)
    if fixed:
        check_admin(who)
    date = iso(date_near(date))
    if _date(date) < today() or (_date(date) - today()).days > 62:
        raise Error(_('The AI no longer suggests anything for past days.') if _date(date) < today() else _('Date is too far away.'))
    if day(date)["status"] == "fixed" and not is_admin(who):
        raise Error(_('The day was fixed by the admin – please ask an admin.'))
    with _fallback_lock:
        info = ai_plan(who, date, 1, do_search=do_search, replace={date}, reason=reason)
    # admin without “Fix right away”: now there is a vote. Only an admin un-fixes: an admin may have fixed the day
    # while the AI was thinking (F34)
    if info.get("days") and not fixed and is_admin(who):
        db.run("UPDATE suggestions SET fixed=NULL WHERE date=?", date)
    t = info["days"][0] if info.get("days") else None
    if t:
        if fixed:
            fix(t["suggestion_id"], who)
        elif who in voters():
            vote(t["suggestion_id"], who, "yes")     # like your own change suggestion: you are in favour yourself
    info["day"] = day(date)
    return info


def ai_plan(who, start=None, days=7, rnd=None, do_search=None, replace=None, reason=None):
    """Fills all days without a suggestion with varied dishes.

    Only main dishes (setting), Mon–Fri at most as elaborate/expensive as set. If nothing fits a day,
    it stays free and the web is searched for a well-rated recipe (afterwards the day fills itself).
    """
    days = days_limit(days)
    reason = str(reason or "").strip()[:300] or None      # as long as a note, wherever it comes from (app, voice)
    import classify
    if who != HOUSEHOLD:
        check_who(who)
    do_search = (settings.value("search_recipes") if do_search is None else do_search) and SEARCH
    rnd = rnd or random.Random()
    start = date_near(start) if start else today()
    if (start - today()).days > 62:
        raise Error(_('Date is too far away.'))
    data = [iso(start + dt.timedelta(days=i)) for i in range(days)]
    recipes = [db.recipe(r["id"]) for r in db.rows("SELECT id FROM recipes WHERE status IN ('ok','takeover','import_error')")]
    if not recipes:
        raise Error(_('No recipes yet.'))
    import preferences
    entries = allergy_entries()                   # allergies that cannot be read: nothing is planned (raises Error)
    W = voters()
    hits = {r["id"]: preferences.hits(r, entries) for r in recipes} if entries else {}
    recipes = [r for r in recipes if not (hits.get(r["id"]) or {}).get("allergy")]     # allergy: never in the plan
    egg = {r["id"]: classify.author(r) for r in recipes}
    if settings.value("only_main_dishes"):
        recipes = [r for r in recipes if egg[r["id"]]["kind"] == "main"]
    if not recipes and not do_search:
        raise Error(_('No matching recipe (allergies, main dishes only).'))
    max_effort = classify.LEVEL[settings.value("weekday_effort")]
    max_cost = classify.LEVEL[settings.value("weekday_cost")]
    stars = preferences.sections()
    eo = {r["id"]: classification(r) for r in recipes}
    repeat = int(settings.value("repeat_after_days"))
    last_used, popular = _last_eaten(max(28, repeat)), _popular()
    try:
        import pantry
        soon: dict[str, dict[str, Any]] = {}
        for b in pantry.soon_expiring(5):
            soon.setdefault(b["ingredient"], b)
    except sqlite3.Error:
        soon = {}
    # stock names as the pantry keeps them (German, brand-free): recipe lines read the same way
    uses: dict[Any, list[str]] = {}
    for r in recipes:                # each recipe read once (only when something expires soon)
        if not soon:
            uses[r["id"]] = []
            continue
        spice = pantry.spice_paprika(r["ingredients"])
        has = {n for x in r["ingredients"] for n in pantry.names(x, spice)}
        uses[r["id"]] = [z for z in soon if z in has]
    gap = int(settings.value("same_kind_gap"))
    fixed = {}
    edge = max(1, gap - 1)
    for d in [iso(start + dt.timedelta(days=i)) for i in range(-edge, days + edge)]:
        r = winner_recipe(d)
        if r:
            fixed[d] = r
    # free: without a suggestion – or all suggestions were rejected (then a replacement comes)
    replace = set(replace or ())
    empty = [d for d in data if d in replace or not db.one("SELECT 1 FROM suggestions WHERE date=?", d) or day(d)["status"] == "rejected"]
    full = [d for d in empty if _full(d)]
    empty = [d for d in empty if d not in full]
    left_out = _said_full(full)
    if full and not empty:
        raise Error(_day_full())
    if not empty:
        raise Error(_('All days already have suggestions.'))
    for d in empty:
        fixed.pop(d, None)          # chosen again – the previous dish does not count as neighbour/meat day
    already_there = {d: {v["recipe_id"]: v["title"] for v in db.rows(
        "SELECT v.recipe_id, r.title FROM suggestions v JOIN recipes r ON r.id=v.recipe_id WHERE v.date=?", d)} for d in empty}
    import learning
    # “Why?” for changes on this day (“No meat”, “too elaborate”) applies to the replacement on the same day
    wish = {d: learning.wish(wish_text(d) + " | " + (reason or "")) for d in empty}
    # distribute activities (leftovers, eating out …) first – not if “something else” is wanted for a day
    act_choice = {}
    if not replace:
        with runtime.keep_going():     # keep planning without activities
            import activities
            act_choice = activities.distribute([d for d in empty if not already_there[d]], winner_recipe, rnd)
        fixed.update(act_choice)
        empty = [d for d in empty if d not in act_choice]
    learned = {}
    with runtime.keep_going():         # plan without what was learned
        g = learning.learned({r["id"]: r for r in recipes})
        learned = {r["id"]: learning.points(r, g) for r in recipes}
    used = set(fixed.values())
    # Days already planned (past and future) within the repeat gap: not the same recipe shortly before/after
    # (before, only dishes already eaten counted – so e.g. a dish from Saturday came again the next Saturday)
    far = max(repeat, 7)
    planned: dict[int, list[dt.date]] = {}
    for i in range(-far, days + far):
        x = iso(start + dt.timedelta(days=i))
        if x in empty or x in act_choice:
            continue
        rid = winner_recipe(x)
        if rid:
            planned.setdefault(rid, []).append(_date(x))

    def gap_planned(d, rid):
        return min((abs((_date(d) - x).days) for x in planned.get(rid, ())), default=9999)
    choice: dict[str, int | None] = {}
    hints: list[dict[str, Any]] = []

    def class_of(rid):
        """Looked up once per plan: a planned side dish or activity is not among the recipes to choose from, and the
        search asks for it at every step."""
        if rid not in eo:
            eo[rid] = classification(db.recipe(rid))
        return eo[rid]

    def neighbour(d, delta):
        n = iso(_date(d) + dt.timedelta(days=delta))
        rid = choice.get(n) or fixed.get(n)
        if not rid:
            return None
        return class_of(rid)

    def points(r):
        p = rnd.random() * 2 + min(popular.get(r["id"], 0), 6) * 0.5 + 4 * len(uses.get(r["id"], []))
        if r["id"] in stars:
            p += (stars[r["id"]] - 3) * 1.2                       # well rated: more often, badly rated: less often
        p -= 2.5 * len([w for w in (hits.get(r["id"]) or {}).get("dislike", ()) if w in W])
        if r["id"] in last_used:
            p -= max(0, 6 - last_used[r["id"]] / 4)
        return p + learned.get(r["id"], 0)          # learned from rejections and changes

    row = {d: sorted(recipes, key=points, reverse=True) for d in empty}
    steps = [0]

    _kinds = {}

    def kind_by(rid):
        if rid not in _kinds:
            _kinds[rid] = dish_kind(db.recipe(rid, full=False) or {})
        return _kinds[rid]

    max_meat = int(settings.value("max_meat_days"))
    fish_fr = settings.value("fish_friday") and any(e["meat"] == "fish" for e in eo.values())
    veggie = settings.value("veggie_day")

    def meat_days(d):
        """Meat days in the week (Mon–Sun) of d, with what is already fixed or chosen."""
        mo = _date(d) - dt.timedelta(days=_date(d).weekday())
        n = 0
        for i in range(7):
            x = iso(mo + dt.timedelta(days=i))
            rid = choice.get(x) or fixed.get(x)
            if rid and class_of(rid)["meat"] == "meat":
                n += 1
        return n

    def fits(d, r, strict):
        if r["id"] in already_there[d]:
            return False                     # already suggested on this day (and rejected)
        w = wish[d]
        if (w["without_meat"] and eo[r["id"]]["meat"] == "meat") or (w["without_fish"] and eo[r["id"]]["meat"] == "fish") \
                or eo[r["id"]]["side"] in w["without_side"] or (w["simple"] and egg[r["id"]]["effort"] != "simple") \
                or (w["cheap"] and egg[r["id"]]["cost"] != "cheap"):
            return False                     # wish for exactly this day
        if r["id"] in used and len(recipes) > len(empty):
            return False
        if gap_planned(d, r["id"]) < 14:
            return False                     # never twice within two weeks – always applies (also Saturday → Saturday)
        e, wt = eo[r["id"]], _date(d).weekday()
        if wt < 5 and (classify.LEVEL[egg[r["id"]]["effort"]] > max_effort or classify.LEVEL[egg[r["id"]]["cost"]] > max_cost):
            return False                     # nothing elaborate/expensive on weekdays – always applies
        if not strict:
            return True
        if last_used.get(r["id"], 9999) + (_date(d) - today()).days < repeat:
            return False                     # eaten recently
        if gap_planned(d, r["id"]) < repeat:
            return False                     # already in the plan shortly before or after
        if veggie != "none" and settings.DAYS[wt] == veggie and e["meat"]:
            return False
        if fish_fr and wt == 4 and e["meat"] != "fish":
            return False
        if e["meat"] == "meat" and meat_days(d) >= max_meat:
            return False
        ga = kind_by(r["id"])
        if ga and gap > 1:
            for k in range(1, gap):
                for x in (iso(_date(d) - dt.timedelta(days=k)), iso(_date(d) + dt.timedelta(days=k))):
                    rid = choice.get(x) or fixed.get(x)
                    if rid and kind_by(rid) == ga:
                        return False
        return not _conflict(neighbour(d, -1), e) and not _conflict(e, neighbour(d, 1))

    def search(i, strict, skip=False):
        """Choose day by day, one step back at a dead end (limited, so that it stays fast).
        skip: if nothing fits on a day, it stays free (choice[d] = None)."""
        if i == len(empty):
            return True
        d = empty[i]
        for r in row[d]:
            steps[0] += 1
            if steps[0] > 20000:
                return False
            if fits(d, r, strict):
                choice[d] = r["id"]
                used.add(r["id"])
                if search(i + 1, strict, skip):
                    return True
                del choice[d]
                used.discard(r["id"])
        if skip:
            choice[d] = None
            return search(i + 1, strict, skip)
        return False

    def new_begin():
        choice.clear()
        used.clear()
        used.update(fixed.values())
        steps[0] = 0

    searched: list[str] = []
    if not search(0, True):
        new_begin()
        if do_search:       # rather fetch new recipes than take badly matching ones
            search(0, True, skip=True)
            free = [d for d in empty if not choice.get(d)]
            before = {d: meat_days(d) for d in free}
            needed = [{"date": d, "weekday": _date(d).weekday() < 5,
                       "vegetarian": (veggie != "none" and settings.DAYS[_date(d).weekday()] == veggie) or before[d] >= max_meat
                       or wish[d]["without_meat"], "replace": d in replace, "reason": reason,
                       "fish": bool(fish_fr and _date(d).weekday() == 4)} for d in free]
            searched = SEARCH(who, iso(start), days, needed) if needed and SEARCH is not None else []
            import recipe_search
            busy = [d for d in free if d in (searched or ()) or d in recipe_search.running]   # the search limits may say no
            rest = [d for d in free if d not in busy]
            if busy:
                hints = [{"days": busy, "text": _("Nothing suitable for %s – I'm searching the web for well-rated recipes and will add them in a few "
                                                  "minutes") % ", ".join(DAY_NAME[_date(d).weekday()] for d in busy)}]
            if rest:
                names = ", ".join(DAY_NAME[_date(d).weekday()] for d in rest)
                text = _("No matching recipe for %s – and no web search for now: enough of them are running, or were "
                         "made in the last 24 hours. Please try again later.") % names
                hints.append({"days": rest, "text": text})
        else:
            search(0, False, skip=True)
            hints = variety([(d, db.recipe(choice[d])) for d in empty if choice.get(d)])
            free = [d for d in empty if not choice.get(d)]
            if free:
                hints.append({"days": free, "text": _('No matching recipe for %s') % ", ".join(DAY_NAME[_date(d).weekday()] for d in free)})
            elif not hints:
                hints = [{"days": empty, "text": _('Not enough different recipes for full variety')}]
    empty = [d for d in empty if choice.get(d)]
    choice.update(act_choice)
    empty = sorted(set(empty) | set(act_choice))
    if not empty:
        return {"id": None, "days": [], "hints": left_out + hints, "searched": searched}
    pid = db.run("INSERT INTO plans (kind, author, start, end_date, ts) VALUES ('ai',?,?,?,?)", who, empty[0], empty[-1], time.time())
    for d in empty:
        parts = []
        if already_there[d]:
            parts.append(_('Instead of “%s”') % "“, „".join(list(already_there[d].values())[-2:]))
        if reason and reason.strip():
            parts.append("Wunsch: " + reason.strip()[:80].replace("·", ","))
        if uses.get(choice[d]):
            parts.append(_('uses ') + ", ".join(_('%s (expires %s)') % (ingredients.display(z if ingredients.entry(z) else None, z),
                                                                  _date(soon[z]["expiry"]).strftime("%d.%m.")) for z in uses[choice[d]]))
        try:
            suggest(d, choice[d], "AI", source="ai", plan_id=pid, ballot=False, note=" · ".join(parts) or None)
        except DayFull:                 # filled up by others while the plan was made
            full.append(d)
    left_out = _said_full(full)
    info = plan_info(pid)
    if not info["days"]:
        db.run("DELETE FROM plans WHERE id=?", pid)
        return {"id": None, "days": [], "hints": left_out + hints, "searched": searched}
    info["hints"] = sorted(left_out + hints, key=lambda h: str((h.get("days") or [""])[0]))       # by date, like in the week view
    info["searched"] = searched
    return info


def allergies_unlisted() -> list[str]:
    """Names with a stored allergy that are not entered in Fooodie (any more) – for the admin; never what it is."""
    listed = {*voters(), *read_only(), *admins()}
    return [r["who"] for r in db.rows("SELECT DISTINCT who FROM preferences WHERE kind IS NOT 'dislike' ORDER BY who")
            if r["who"] not in listed]


def allergy_entries():
    """The preferences for planning. Allergies stored but not readable here (key gone, storage or library missing, an
    entry changed, or the store not even readable whether any are there): Error – rather plan nothing than a dish
    someone must not eat (fail safe, Codex). Nothing stored, or only dislikes that cannot be read: planned as before."""
    import preferences
    try:
        return preferences.planning_entries()
    except (ImportError, OSError, ValueError, sqlite3.Error) as e:     # a locked/unreadable store too (Copilot)
        try:
            # IS NOT: a row whose kind is missing (damaged) counts as an allergy too – NULL <> 'dislike' is not true (Copilot)
            stored = bool(db.one("SELECT 1 FROM preferences WHERE kind IS NOT 'dislike' LIMIT 1"))
        except sqlite3.Error:          # not even that readable (locked, disk): could be there – rather nothing
            stored = True
        if stored:
            raise Error(_("Allergies cannot be read right now – nothing is planned. If this lasts, put the key file back, or "
                          "remove the entries shown as “not readable” under Allergies and enter them again.")) from e
        return []


def overview(start=None, days=7, who=None):
    days = days_limit(days)
    import recipe_search
    import preferences
    start = _date(start) if start else today()
    state = preferences.state()       # before the entries: one made meanwhile must not look as if it was checked here
    try:
        entries = allergy_entries()
        unknown = False
    except Error:                                 # allergies that cannot be read: a general hint (no names – Codex 1)
        entries, unknown = [], True
    stars = preferences.sections()
    checked: dict[int, bool] = {}                 # each recipe once, on however many days it stands

    def fits_not(rid):
        if rid not in checked:
            checked[rid] = bool(preferences.hits(db.recipe(rid), entries)["allergy"])
        return checked[rid]
    partly = {r["id"] for r in db.rows("SELECT id FROM recipes WHERE read_partly IS NOT NULL AND compared_at IS NULL")}
    res = []
    for i in range(days):
        d = iso(start + dt.timedelta(days=i))
        t = day(d)
        if t["winner"]:
            v = next(v for v in t["suggestions"] if v["id"] == t["winner"])
            t["recipe_id"] = v["recipe_id"]
        for v in t["suggestions"]:
            v["stars"] = stars.get(v["recipe_id"])
            if v["recipe_id"] in partly:
                v["read_partly"] = True
            if entries:      # only yes/no – the plan does not reveal who is affected
                v["fits_not"] = fits_not(v["recipe_id"])
        for c in t["courses"]:
            if c["recipe_id"] in partly:
                c["read_partly"] = True
        for c in t["courses"] if entries else ():        # a starter or a dessert, by its recipe or its name
            recipe = db.recipe(c["recipe_id"]) if c["recipe_id"] else {"ingredients": [sides.in_full(c["text"])]}
            c["fits_not"] = bool(preferences.hits(recipe, entries)["allergy"])
        if who and _date(d) <= today():
            t["my_stars"] = preferences.my_at(who, d)
        if (not t["suggestions"] or t["status"] == "rejected") and d in recipe_search.running:
            t["searches"] = True          # the AI is searching the web for a recipe for this day right now
        res.append(t)
    plan_ids = {v["plan_id"] for t in res for v in t["suggestions"] if v["plan_id"]}
    plans = [plan_info(p) for p in sorted(plan_ids)]
    sequence = [(t["date"], db.recipe(t["recipe_id"]) if t.get("recipe_id") else None) for t in res]
    hints = variety(sequence)
    if unknown:
        hints.insert(0, {"days": [], "kind": "allergy",       # shown open, in the small card too
                         "text": _("Allergies cannot be checked right now – the plan may hold a dish someone must not "
                                   "eat. If this lasts, put the key file back, or remove the entries shown as “not readable” "
                                   "under Allergies and enter them again.")})
    offset = dt.datetime.now().astimezone().utcoffset() or dt.timedelta()
    return {"days": res, "plans": plans, "hints": hints, "voters": voters(), "admins": admins(),
            "allergies": state, "utc_offset": int(offset.total_seconds() // 60)}    # a card knows what is today here
