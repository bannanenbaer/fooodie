# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Reminders on the phone: open vote, thawing the evening before, preparing ahead (marinating days before),
things for the next day not bought yet.

Runs as its own thread and looks at the clock every minute. What was already sent on a day is in the table
“reminded” – so nothing comes twice after a restart.
"""
import datetime as dt
import time
from collections.abc import Callable, Iterator
from typing import Any

import settings
import plan
import db as db
import bought
import ha
import ingredients
import prep
from i18n import _
import runtime
import shopping

_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
PREP_RETRY_HOURS = 3      # preparing ahead: looked at every quarter of an hour this long after the thaw time
MORNING = range(7, 12)     # the hours in which a thaw reminder missed in the evening is made up for
# send(names, title, text, target) -> whom it reached
Send = Callable[[list[str], str, str, str], list[str] | None]
Texts = Callable[[], list[str]]
# the quarter of an hour last looked at (date, hour, minute // 15): none is skipped
_quarter: tuple[dt.date, int, int] | None = None
_thaw_on = False                     # was the thaw reminder on at the last look?


def _already(kind: str, date: str) -> bool:
    return bool(db.one("SELECT 1 FROM reminded WHERE kind=? AND date=?", kind, date))


def _made(kind: str, date: str) -> None:
    db.run("INSERT OR IGNORE INTO reminded VALUES (?,?)", kind, date)


def _time_reached(kind: str, now: dt.datetime) -> bool:
    """The reminder is on and its time today has come."""
    if not settings.value(kind + ("_remind" if kind != "shopping" else "_check")):
        return False
    h, m = (int(x) for x in settings.value(kind + "_time").split(":"))
    return (now.hour, now.minute) >= (h, m)


def _prep_round(now: dt.datetime) -> bool:
    """From the thaw time until PREP_RETRY_HOURS after it (not every quarter of an hour until midnight when nobody
    can be reached) – and never past midnight: what is due is counted from today, after midnight it would be the next
    day's preparations, before their own thaw time (and a phone at night)."""
    if not _time_reached("thaw", now):
        return False
    h, m = (int(x) for x in settings.value("thaw_time").split(":"))
    return now.hour * 60 + now.minute < h * 60 + m + PREP_RETRY_HOURS * 60


def _due(kind: str, now: dt.datetime) -> bool:
    """True exactly once a day, as soon as the set time is reached (and the reminder is on)."""
    return _time_reached(kind, now) and not _already(kind, now.date().isoformat())


# ---------------------------------------------------------------- the three checks (without sending – easy to test)
def open_poll() -> dict[str, int]:
    """{name: number of open cards}"""
    res = {}
    for w in plan.voters():
        n = len(plan.open_cards(w)["cards"])
        if n:
            res[w] = n
    return res


def thaw(tomorrow: dt.date) -> dict[str, Any] | None:
    """Is meat or fish due tomorrow? -> {title, ingredients:[…]} or None"""
    rid = plan.winner_recipe(tomorrow.isoformat())
    if not rid:
        return None
    r = db.recipe(rid)
    parts: list[str] = []
    for z in r["ingredients"]:
        for t in ingredients.split(z):
            if ingredients.kind_by(t["name"]) in ("meat", "fish") and t["display"] not in parts:
                parts.append(t["display"])
    return {"title": r["title"], "ingredients": parts} if parts else None


def to_to_check_days(today: dt.date) -> list[dt.date]:
    """Tomorrow – and as long as tomorrow is a day without shopping, also the day after (Sat: Sun and Mon)."""
    none = settings.value("no_shopping_days") or []
    days, d = [], today + dt.timedelta(days=1)
    while True:
        days.append(d)
        if settings.DAYS[d.weekday()] not in none or len(days) >= 7:
            break
        d += dt.timedelta(days=1)
    # If tomorrow itself is no shopping day, what comes after it must also be bought today (see the loop)
    return days


def _meals(today: dt.date, days: int) -> Iterator[tuple[dt.date, dict[str, Any], int]]:
    """(date, recipe, key in “shopped”) of the planned meals from tomorrow on, `days` days – leftovers, eating
    out …: none. With the recipes of the menu (a dessert that rests overnight; key: minus the course id, as in
    shopping.compute)."""
    for i in range(1, days + 1):
        d = today + dt.timedelta(days=i)
        found = [(plan.winner_recipe(d.isoformat()), None)]
        found += [(g["recipe_id"], -g["id"]) for g in plan.courses(d.isoformat()) if g["recipe_id"]]
        for rid, key in found:
            r = db.recipe(rid) if rid else None
            if not r or r["status"] == "activity":
                continue                 # nothing to buy or prepare (as in shopping.compute); deleted: nothing
            yield d, r, rid if key is None else key


def missing_shopping(today: dt.date, open_entries: list[str]) -> list[dict[str, Any]]:
    """-> list {date, title, kind: 'not_on_list'|'pending', ingredients:[…], prep: start date or None} for the days to
    check – and for a meal with a lead time (marinating 3 to 5 days) already when its preparation begins on one of
    them."""
    pantry = {r["name"]: r["staple"] for r in db.rows("SELECT name, staple FROM pantry")}
    open_names = {}
    for e in open_entries:
        for t in ingredients.split(e) if not ha.too_long(e) else ():       # (too long to be read: nobody's product)
            open_names[t["name"]] = e
    check = to_to_check_days(today)
    homes = shopping.home_dates()
    res = []
    for d, r, key in _meals(today, check[-1].toordinal() - today.toordinal() + prep.DAYS_MAX):
        if d.isoformat() in homes:       # everything at home for that day: nothing to buy
            continue
        lead = prep.lead(r["steps"], r["ingredients"])
        start = prep.start_days(d, lead)[0] if lead else d
        if not any(start <= c <= d for c in check):     # neither the meal nor its preparation falls on a day to check
            continue
        if key != r["id"] and not lead:
            continue                     # a course without a lead time: as before, only the main dish is checked
        needed = []
        for z in prep.to_buy(r["ingredients"]):           # nothing the recipe makes itself (“Sud der Marinade”)
            for t in ingredients.split(z):
                # always at home, or ticked off on the list / “I still have it” – and not used up by a meal before
                if not ingredients.staple(t["name"], pantry) and not bought.have(t["name"], d):
                    needed.append(t)
        if not db.one("SELECT 1 FROM shopped WHERE date=? AND recipe_id=?", d.isoformat(), key):
            if needed:
                pairs = sorted({(t["display"], t["name"]) for t in needed})       # names: for “I still have it”
                res.append({"date": d.isoformat(), "title": r["title"], "kind": "not_on_list",
                            "ingredients": [x for x, _n in pairs], "names": [n for _x, n in pairs],
                            "prep": start.isoformat() if lead else None})
            continue
        missing = sorted({open_names[t["name"]] for t in needed if t["name"] in open_names})
        # left off the list as at home, and used up since by an earlier meal: to buy after all
        gone = {r["name"] for r in db.rows("SELECT name FROM left_out WHERE date=? AND recipe_id=?", d.isoformat(), key)}
        missing += sorted({t["display"] for t in needed if t["name"] in gone and t["name"] not in open_names})
        if missing:
            res.append({"date": d.isoformat(), "title": r["title"], "kind": "pending", "ingredients": missing,
                        "prep": start.isoformat() if lead else None})
    return res


def prepare(today: dt.date) -> list[dict[str, Any]]:
    """Meals whose lead time begins or ends today -> list {date, title, what, min, max, kind: 'start'|'latest', key}.
    'start': the first day of it (or a later one, if it was planned late); 'latest': the last day it can still begin.
    Each comes once (key in the table “reminded”)."""
    res = []
    for d, r, _key in _meals(today - dt.timedelta(days=1), prep.DAYS_MAX + 1):
        lead = prep.lead(r["steps"], r["ingredients"])
        if not lead:
            continue
        first, latest = prep.start_days(d, lead)
        if not first <= today <= latest:
            continue
        kind = "latest" if today == latest and first != latest else "start"
        key = "prep %s %d %s" % (d.isoformat(), r["id"], kind)
        if kind == "start" and db.one("SELECT 1 FROM reminded WHERE kind=?", key):
            continue                     # already told on an earlier day of the window
        if kind == "latest" and _already(key, today.isoformat()):
            continue
        res.append({"date": d.isoformat(), "title": r["title"], "what": lead["what"], "min": lead["min"],
                    "max": lead["max"], "kind": kind, "key": key, "id": r["id"]})
    return res


def _day_text(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return "%s %d.%d." % (_(_DAYS[d.weekday()]), d.day, d.month)


# ---------------------------------------------------------------- sending
def check(now: dt.datetime, send: Send, open_list: Texts, ticked: Texts | None = None) -> None:
    """One round: send everything due. send(names, title, text, target); open_list() -> open texts of the shopping list,
    ticked() -> texts ticked off on it (lines ticked off since the last look count as bought)."""
    global _quarter, _thaw_on
    today = now.date()
    quarter = (today, now.hour, now.minute // 15)
    new_quarter, _quarter = quarter != _quarter, quarter     # check() + sleep(60) may miss the exact minute
    if ticked is not None:
        with runtime.keep_going():
            bought.watch(now, ticked, open_list)
    # each reminder on its own: one that fails (a broken recipe) neither stops the others nor is sent again every
    # minute – it counts as done for the day all the same, the error is in the log
    if _due("vote", now):
        with runtime.keep_going():
            for w, n in open_poll().items():
                text = (_('Your vote is still missing for 1 dish – tap and swipe.') if n == 1 else
                        _('Your vote is still missing for %d dishes – tap and swipe.') % n)
                send([w], _('🍽 Still to vote'), text, "vote")
        _made("vote", today.isoformat())
    thaw_due = _due("thaw", now)
    if thaw_due:
        reached: list[str] | None = []
        with runtime.keep_going():
            text = _("Tomorrow it's %s – take %s out of the freezer if frozen.")
            reached = _thaw_send(today + dt.timedelta(days=1), text, send)
        if reached == []:            # nobody reached, or it failed: made up for in the morning
            _made("thaw_missed", today.isoformat())
        _made("thaw", today.isoformat())
    was_on, _thaw_on = _thaw_on, bool(settings.value("thaw_remind"))
    if (new_quarter or not was_on) and _thaw_missed(now):               # (just switched on: at once)
        with runtime.keep_going():
            text = _("Today it's %s – take %s out of the freezer if frozen.")
            if _thaw_send(today, text, send, "thaw-today") != []:       # nobody reached: again in a quarter of an hour
                _made("thaw_morning", today.isoformat())
    # preparing ahead: at the thaw time and every quarter of an hour for three hours after it – a meal planned later
    # that evening whose preparation must begin today is still told; each meal only once (its own marker in prepare())
    if thaw_due or (new_quarter and _prep_round(now)):
        with runtime.keep_going():
            _prepare_send(today, send)
    if new_quarter:
        with runtime.keep_going():       # what an earlier write of the shopping list could not take off
            shopping.tidy()
        with runtime.keep_going():       # fresh things: onto the list when their day is near (off by default)
            shopping.fresh_send()
    if _due("shopping", now):
        entries = open_list()            # Home Assistant not reachable: tried again in a minute (nothing sent yet)
        with runtime.keep_going():
            _shopping_send(today, send, entries)
        _made("shopping", today.isoformat())


def _thaw_missed(now: dt.datetime) -> bool:
    """The reminder of yesterday evening reached nobody, or there was none (Fooodie was not running, or it is switched
    on only since): once, in the morning – not at night, and not when the meal may be over."""
    if not settings.value("thaw_remind") or now.hour not in MORNING or _already("thaw_morning", now.date().isoformat()):
        return False
    yesterday = (now.date() - dt.timedelta(days=1)).isoformat()
    return not _already("thaw", yesterday) or _already("thaw_missed", yesterday)


def _thaw_send(day: dt.date, text: str, send: Send, target: str = "plan") -> list[str] | None:
    """Tell what has to thaw for this day -> whom it reached (None: there is nothing to thaw)."""
    a = thaw(day)
    if not a:
        return None
    return send(plan.voters(), _("🧊 Remember to thaw"), text % (a["title"], ", ".join(a["ingredients"])), target)


def _prepare_send(today: dt.date, send: Send) -> None:
    what = {"marinate": _("marinate"), "soak": _("soak"), "rest": _("prepare")}
    for p in prepare(today):
        days = str(p["max"]) if p["min"] == p["max"] else "%d–%d" % (p["min"], p["max"])
        if p["kind"] == "latest":
            text = _("%s on %s: %s today at the latest.") % (p["title"], _day_text(p["date"]), what[p["what"]])
        elif p["max"] == 1:          # the day before: no “(1 days ahead)”
            text = _("%s on %s: %s today.") % (p["title"], _day_text(p["date"]), what[p["what"]])
        else:
            text = _("%s on %s: %s today (%s days ahead).") % (p["title"], _day_text(p["date"]), what[p["what"]], days)
        # a notification of its own per meal (one tag would replace the thawing and each other)
        reached = send(plan.voters(), _("⏳ Prepare ahead"), text, "prep-%s-%d" % (p["date"], p["id"]))
        if reached != []:            # nobody reached (no phone answered): again every quarter of an hour, for 3 hours
            _made(p["key"], today.isoformat())


def _shopping_send(today: dt.date, send: Send, open_entries: list[str]) -> None:
    missing = missing_shopping(today, open_entries)
    if missing:
        none = settings.value("no_shopping_days") or []
        tomorrow_to = settings.DAYS[(today + dt.timedelta(days=1)).weekday()] in none
        lines = []
        for f in missing:
            day = _(_DAYS[dt.date.fromisoformat(f["date"]).weekday()])
            if f.get("prep"):              # a lead time: what it needs is bought before it begins
                day += _(", prepared from %s") % _day_text(f["prep"])
            if f["kind"] == "not_on_list":
                lines.append(_('%s (%s): not on the shopping list yet') % (f["title"], day))
            else:
                lines.append(_('%s (%s): still open – %s') % (f["title"], day, ", ".join(f["ingredients"][:8])))
        title = _("🛒 Still to buy") + (_(' – no shopping possible tomorrow!') if tomorrow_to else "")
        send(plan.voters(), title, "\n".join(lines), "shopping")


def run(send: Send, open_list: Texts, ticked: Texts | None = None) -> None:
    while True:
        with runtime.keep_going():
            check(dt.datetime.now(), send, open_list, ticked)
        time.sleep(60)
