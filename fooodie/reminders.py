# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Reminders on the phone: open vote, thawing the evening before, things for the next day not bought yet.

Runs as its own thread and looks at the clock every minute. What was already sent on a day is in the table
“reminded” – so nothing comes twice after a restart.
"""
import datetime as dt
import time

import settings
import plan
import db as db
import ingredients
from i18n import _
import runtime

_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _already(kind, date):
    return db.one("SELECT 1 FROM reminded WHERE kind=? AND date=?", kind, date)


def _made(kind, date):
    db.run("INSERT OR IGNORE INTO reminded VALUES (?,?)", kind, date)


def _due(kind, now):
    """True exactly once a day, as soon as the set time is reached (and the reminder is on)."""
    if not settings.value(kind + ("_remind" if kind != "shopping" else "_check")):
        return False
    h, m = (int(x) for x in settings.value(kind + "_time").split(":"))
    today = now.date().isoformat()
    if (now.hour, now.minute) < (h, m) or _already(kind, today):
        return False
    return True


# ---------------------------------------------------------------- the three checks (without sending – easy to test)
def open_poll():
    """{name: number of open cards}"""
    res = {}
    for w in plan.voters():
        n = len(plan.open_cards(w)["cards"])
        if n:
            res[w] = n
    return res


def thaw(tomorrow):
    """Is meat or fish due tomorrow? -> {title, ingredients:[…]} or None"""
    rid = plan.winner_recipe(tomorrow.isoformat())
    if not rid:
        return None
    r = db.recipe(rid)
    parts = []
    for z in r["ingredients"]:
        for t in ingredients.split(z):
            if ingredients.kind_by(t["name"]) in ("meat", "fish") and t["display"] not in parts:
                parts.append(t["display"])
    return {"title": r["title"], "ingredients": parts} if parts else None


def to_to_check_days(today):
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


def missing_shopping(today, open_entries):
    """-> list {date, title, kind: 'not_on_list'|'pending', ingredients:[…]} for the days to check."""
    pantry = {r["name"]: r["staple"] for r in db.rows("SELECT name, staple FROM pantry")}
    open_names = {}
    for e in open_entries:
        for t in ingredients.split(e):
            open_names[t["name"]] = e
    res = []
    for d in to_to_check_days(today):
        rid = plan.winner_recipe(d.isoformat())
        if not rid or (db.one("SELECT status FROM recipes WHERE id=?", rid) or {}).get("status") == "activity":
            continue                     # leftovers, eating out …: nothing to buy (as in shopping.compute)
        r = db.recipe(rid)
        needed = []
        for z in r["ingredients"]:
            for t in ingredients.split(z):
                if not ingredients.staple(t["name"], pantry):
                    needed.append(t)
        if not db.one("SELECT 1 FROM shopped WHERE date=? AND recipe_id=?", d.isoformat(), rid):
            if needed:
                res.append({"date": d.isoformat(), "title": r["title"], "kind": "not_on_list",
                            "ingredients": sorted({t["display"] for t in needed})})
            continue
        missing = sorted({open_names[t["name"]] for t in needed if t["name"] in open_names})
        if missing:
            res.append({"date": d.isoformat(), "title": r["title"], "kind": "pending", "ingredients": missing})
    return res


# ---------------------------------------------------------------- sending
def check(now, send, open_list):
    """One round: send everything due. send(names, title, text, target); open_list() -> open texts of the shopping list."""
    today = now.date()
    if _due("vote", now):
        for w, n in open_poll().items():
            send([w], _('🍽 Still to vote'), (_('Your vote is still missing for 1 dish – tap and swipe.') if n == 1 else
                                                 _('Your vote is still missing for %d dishes – tap and swipe.') % n), "vote")
        _made("vote", today.isoformat())
    if _due("thaw", now):
        a = thaw(today + dt.timedelta(days=1))
        if a:
            send(plan.voters(), _("🧊 Remember to thaw"), _("Tomorrow it's %s – take %s out of the freezer if frozen.")
                   % (a["title"], ", ".join(a["ingredients"])), "plan")
        _made("thaw", today.isoformat())
    if _due("shopping", now):
        missing = missing_shopping(today, open_list())
        if missing:
            none = settings.value("no_shopping_days") or []
            tomorrow_to = settings.DAYS[(today + dt.timedelta(days=1)).weekday()] in none
            lines = []
            for f in missing:
                day = _(_DAYS[dt.date.fromisoformat(f["date"]).weekday()])
                if f["kind"] == "not_on_list":
                    lines.append(_('%s (%s): not on the shopping list yet') % (f["title"], day))
                else:
                    lines.append(_('%s (%s): still open – %s') % (f["title"], day, ", ".join(f["ingredients"][:8])))
            send(plan.voters(), _("🛒 Still to buy") + (_(' – no shopping possible tomorrow!') if tomorrow_to else ""), "\n".join(lines), "shopping")
        _made("shopping", today.isoformat())


def run(send, open_list):
    while True:
        with runtime.keep_going():
            check(dt.datetime.now(), send, open_list)
        time.sleep(60)
