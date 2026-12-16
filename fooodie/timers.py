# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Kitchen timers on the server: they keep running when cooking mode closes, on every device, and through a restart
or a crash of the app or Home Assistant.

Each timer is stored with its END time (not its rest), so after a restart it simply goes on. check() runs every few
seconds (app: a thread, integration: a Home Assistant interval): a timer whose end has passed is marked as rung –
exactly once, also when it ran out while Fooodie was down (then it is reported as late). A rung timer stays until
someone answers it (stop); cards ring and show it red until then.
"""
import time

import db as db
import plan
import runtime
from i18n import _

MAX_RUNNING = 30                    # more open timers than any kitchen needs: a runaway client cannot fill the table
MAX_SECONDS = 7 * 24 * 3600         # a week (marinating, curing)
LATE = 60                           # rung more than a minute after its end: it ran out while Fooodie was down
RING_AT_MOST = 12 * 3600            # a timer nobody answers is quiet after half a day
KEEP_ANSWERED = 24 * 3600           # answered timers are removed after a day


def _may(who):
    """Everyone who may see the plan may set and answer a timer (a kiosk tablet too)."""
    if plan.access(who) == "none":                      # with “only listed users” off everyone sees the plan
        raise plan.Error(_('“%s” may not use timers.') % (who or "unknown"))


def _shown(r, now):
    rest = max(0.0, r["end_ts"] - now)
    return {"id": r["id"], "label": r["label"] or "", "recipe_id": r["recipe_id"], "step": r["step"], "who": r["who"],
            "seconds": r["seconds"], "rest": round(rest, 1), "ringing": r["rang"] is not None or rest <= 0,
            "late": r["rang"] is not None and r["rang"] - r["end_ts"] > LATE}


def running(now=None):
    """Timers not answered yet (running or ringing), the next to end first."""
    now = time.time() if now is None else now
    return [_shown(r, now) for r in db.rows("SELECT * FROM timers WHERE stopped IS NULL ORDER BY end_ts, id")]


def start(who, seconds, label="", recipe_id=None, step=None):
    """A new timer -> it (the one already running for the same recipe step is returned instead of a second one)."""
    _may(who)
    try:
        seconds = float(seconds)
    except (TypeError, ValueError, OverflowError):
        raise plan.Error(_('A timer needs a time in seconds.')) from None
    if not 1 <= seconds <= MAX_SECONDS:                 # also refuses “inf” and “nan”
        raise plan.Error(_('A timer runs at least 1 second and at most a week.'))
    recipe_id, step = _number(recipe_id), _number(step)
    now = time.time()
    with db.transaction():                              # one look and one insert: two taps at once give one timer
        if recipe_id is not None and step is not None:
            same = db.one("SELECT * FROM timers WHERE stopped IS NULL AND recipe_id=? AND step=?", recipe_id, step)
            if same:
                return _shown(same, now)
        if db.one("SELECT COUNT(*) n FROM timers WHERE stopped IS NULL")["n"] >= MAX_RUNNING:
            raise plan.Error(_('Too many timers at once – answer some first.'))
        tid = db.run("INSERT INTO timers (label, recipe_id, step, who, seconds, end_ts, created) VALUES (?,?,?,?,?,?,?)",
                     str(label or "")[:120], recipe_id, step, who, seconds, now + seconds, now)
    return _shown(db.one("SELECT * FROM timers WHERE id=?", tid), now)


def _number(x):
    """A recipe, step or timer number from a request (None when absent)."""
    if x in (None, ""):
        return None
    try:
        n = int(x)
    except (TypeError, ValueError, OverflowError):
        raise plan.Error(_('“%s” is not a valid number.') % str(x)[:20]) from None
    if not 0 <= n < 2 ** 62:                            # what the database holds
        raise plan.Error(_('“%s” is not a valid number.') % str(x)[:20])
    return n


def stop(who, tid):
    """Answered (or cancelled): gone from every card. -> the timers still open."""
    _may(who)
    db.run("UPDATE timers SET stopped=? WHERE id=? AND stopped IS NULL", time.time(), _number(tid))
    return running()


def check(now=None, rung=None):
    """Mark every timer whose end has passed as rung – each exactly once (the update itself decides, so two checks at
    the same moment cannot both report it). rung(timer) is called for each (announcements, see later steps).
    -> number of timers that rang now."""
    now = time.time() if now is None else now
    n = 0
    for r in db.rows("SELECT * FROM timers WHERE stopped IS NULL AND rang IS NULL AND end_ts<=?", now):
        if db.changed("UPDATE timers SET rang=? WHERE id=? AND rang IS NULL AND stopped IS NULL", now, r["id"]):   # not answered meanwhile
            n += 1
            if rung:
                with runtime.keep_going():          # an announcement that fails never stops the other timers
                    rung(_shown(dict(r, rang=now), now))
    # rung and never answered (nobody home): quiet after a while, so it does not ring on every card for days
    db.run("UPDATE timers SET stopped=? WHERE stopped IS NULL AND rang IS NOT NULL AND rang<?", now, now - RING_AT_MOST)
    db.run("DELETE FROM timers WHERE stopped IS NOT NULL AND stopped<?", now - KEEP_ANSWERED)
    return n


def loop(rung=None, every=2.0, sleep=time.sleep):
    """The app's thread: check() every two seconds, for good."""
    while True:
        with runtime.keep_going():      # one round that fails (a locked database …) is logged, the timers go on
            check(rung=rung)
        sleep(every)
