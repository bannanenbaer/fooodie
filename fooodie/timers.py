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
MAX_PER_MINUTE = 30                 # one person starts no more in a minute (each one is announced when it rings)
MAX_SECONDS = 7 * 24 * 3600         # a week (marinating, curing)
LATE = 60                           # rung more than a minute after its end: it ran out while Fooodie was down
RING_AT_MOST = 12 * 3600            # a timer nobody answers is quiet after half a day
KEEP_ANSWERED = 24 * 3600           # answered timers are removed after a day
MAX_TIMES = 59                      # repeats after the first one (“daily for 60 days” at most)
_begun: dict[int, str] = {}         # timer -> the mark its start came with: a card whose answer was lost finds its own


def _may(who):
    """Everyone who may see the plan may set and answer a timer (a kiosk tablet too)."""
    if plan.access(who) == "none":                      # with “only listed users” off everyone sees the plan
        raise plan.Error(_('“%s” may not use timers.') % (who or "unknown"))


def people():
    """Who can be reminded by a push: everyone who may plan – never someone who may only view (a kiosk tablet)."""
    kiosk = set(plan.read_only())
    return [w for w in plan.voters() if w not in kiosk]


def _shown(r, now):
    rest = max(0.0, r["end_ts"] - now)
    return {"id": r["id"], "start": _begun.get(r["id"]), "label": r["label"] or "",
            "recipe_id": r["recipe_id"], "step": r["step"], "who": r["who"],
            "seconds": r["seconds"], "rest": round(rest, 1), "ringing": r["rang"] is not None or rest <= 0,
            "late": r["rang"] is not None and r["rang"] - r["end_ts"] > LATE,
            "every": r.get("every"), "times": r.get("times") or 0, "remind": [w for w in (r.get("remind") or "").split("\n") if w]}


def answered(tid):
    """Was this timer answered meanwhile (its announcement still waiting)? One that is not stored (“Try”) was not."""
    r = db.one("SELECT stopped FROM timers WHERE id=?", tid)
    return bool(r) and r["stopped"] is not None


def running(now=None):
    """Timers not answered yet (running or ringing), the next to end first."""
    now = time.time() if now is None else now
    return [_shown(r, now) for r in db.rows("SELECT * FROM timers WHERE stopped IS NULL ORDER BY end_ts, id")]


def _repeat(every, times):
    """Repeat every … seconds, this many more times (own timers: “every 30 minutes, 4 times”, “daily, 3 days”)."""
    if every in (None, ""):
        return None, 0
    try:
        every, times = float(every), int(times or 0)
    except (TypeError, ValueError, OverflowError):
        raise plan.Error(_('A timer needs a time in seconds.')) from None
    if not 60 <= every <= MAX_SECONDS:
        raise plan.Error(_('A timer repeats every 1 minute to 7 days.'))
    if not 0 <= times <= MAX_TIMES:
        raise plan.Error(_('A timer repeats at most %d times.') % MAX_TIMES)
    return every, times


def _remind(who, names):
    """Who gets a push when it rings: only people who may plan (a kiosk never) – and only someone who may plan may
    remind others (a kiosk tablet or a guest must not send pushes to the family's phones)."""
    if names in (None, "", []):
        return None
    if not isinstance(names, list):
        raise plan.Error(_('Only people who may plan can be reminded: %s') % str(names)[:40])
    if who not in people():
        raise plan.Error(_('Only people who may plan can remind others.'))
    names = [str(w).strip() for w in names if str(w).strip()]
    allowed = set(people())
    wrong = [w for w in names if w not in allowed]
    if wrong:
        raise plan.Error(_('Only people who may plan can be reminded: %s') % ", ".join(wrong)[:200])
    return "\n".join(dict.fromkeys(names)) or None


def start(who, seconds, label="", recipe_id=None, step=None, every=None, times=None, remind=None, mark=None):
    """A new timer -> it (the one already running for the same recipe step is returned instead of a second one).
    every/times: it comes back every … seconds, this many more times; remind: people who get a push when it rings.
    mark: any short text of the card, named in the lists as “start” (kept in memory only)."""
    _may(who)
    every, times = _repeat(every, times)
    remind = _remind(who, remind)
    try:
        seconds = float(seconds)
    except (TypeError, ValueError, OverflowError):
        raise plan.Error(_('A timer needs a time in seconds.')) from None
    if not 1 <= seconds <= MAX_SECONDS:                 # also refuses “inf” and “nan”
        raise plan.Error(_('A timer runs at least 1 second and at most a week.'))
    recipe_id, step = _number(recipe_id), _number(step)
    if every and (recipe_id is not None or step is not None):   # a step timer is one per step: it never repeats
        raise plan.Error(_('A timer of a recipe step does not repeat.'))
    now = time.time()
    with db.transaction():                              # one look and one insert: two taps at once give one timer
        if recipe_id is not None and step is not None:
            same = db.one("SELECT * FROM timers WHERE stopped IS NULL AND recipe_id=? AND step=?", recipe_id, step)
            if same:
                return {**_shown(same, now), "existing": True}      # the card: not begun by this start
        if db.one("SELECT COUNT(*) n FROM timers WHERE stopped IS NULL")["n"] >= MAX_RUNNING:
            raise plan.Error(_('Too many timers at once – answer some first.'))
        # started again and again, each would be spoken; the next times of a series do not count
        if db.one("SELECT COUNT(*) n FROM timers WHERE who=? AND series IS NULL AND created>?", who, now - 60)["n"] >= MAX_PER_MINUTE:
            raise plan.Error(_("Too many requests at once – please try again in a moment."))
        tid = db.run("INSERT INTO timers (label, recipe_id, step, who, seconds, end_ts, created, every, times, remind) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?)", str(label or "")[:120], recipe_id, step, who, seconds, now + seconds, now,
                     every, times if every else None, remind)
    if isinstance(mark, str) and mark:
        if len(_begun) >= MAX_RUNNING:                  # only timers that still run need theirs
            for old in set(_begun) - {t["id"] for t in running(now)}:
                _begun.pop(old, None)
        _begun[tid] = mark[:40]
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


def stop(who, tid, series=False, gone=None):
    """Answered (or cancelled): gone from every card. series: the whole repeating timer ends (its next times too).
    gone (a list): gets the ids this stop ended. -> the timers still open."""
    _may(who)
    tid, now = _number(tid), time.time()
    gone = [] if gone is None else gone
    if series:
        with db.transaction():
            r = db.one("SELECT id, series FROM timers WHERE id=?", tid)
            first = (r.get("series") or r["id"]) if r else tid
            gone += [x["id"] for x in db.rows("SELECT id FROM timers WHERE (id=? OR series=?) AND stopped IS NULL", first, first)]
            db.run("UPDATE timers SET stopped=? WHERE (id=? OR series=?) AND stopped IS NULL", now, first, first)
    else:
        with db.transaction():
            r = db.one("SELECT * FROM timers WHERE id=? AND stopped IS NULL", tid)
            # answered before a check saw it ring (also before it was due): its next time is stored all the same
            if r and r["rang"] is None and \
                    db.changed("UPDATE timers SET rang=? WHERE id=? AND rang IS NULL", now, tid):
                _next(r, now, quiet=r["end_ts"] <= now, gone=gone)
            if db.changed("UPDATE timers SET stopped=? WHERE id=? AND stopped IS NULL", now, tid):
                gone.append(tid)
    return running()


def check(now=None, rung=None):
    """Mark every timer whose end has passed as rung – each exactly once (the update itself decides, so two checks at
    the same moment cannot both report it). rung(timer) is called for each (announcements, see later steps).
    -> number of timers that rang now."""
    now = time.time() if now is None else now
    n = 0
    _settle()
    for due in db.rows("SELECT id FROM timers WHERE stopped IS NULL AND rang IS NULL AND end_ts<=?", now):
        tid, r = due["id"], None
        with db.transaction():          # rung and the next time of a series: both or none (tried again next round)
            if db.changed("UPDATE timers SET rang=? WHERE id=? AND rang IS NULL AND stopped IS NULL", now, tid):
                # not answered meanwhile, not taken by a check at the same moment
                # read in here: a timer put back meanwhile does not repeat
                r = db.one("SELECT * FROM timers WHERE id=?", tid)
                _next(r, now)
                if rung:
                    _to_tell(tid)
        if r:
            n += 1
            if rung:
                with runtime.keep_going():          # an announcement that fails never stops the other timers
                    if not rung(_shown(r, now)) and tid in _telling:       # nothing is still on its way
                        told(tid)
    # rung and never answered (nobody home): quiet after a while, so it does not ring on every card for days
    db.run("UPDATE timers SET stopped=? WHERE stopped IS NULL AND rang IS NOT NULL AND rang<?", now, now - RING_AT_MOST)
    db.run("DELETE FROM timers WHERE stopped IS NOT NULL AND stopped<?", now - KEEP_ANSWERED)
    return n


_UNTOLD = "timer_untold:"            # stored with a timer that rings until somebody was told: a crash forgets nobody
_telling: dict[int, bool] = {}       # announced by this process right now -> told, only the note is still to go


def _to_tell(tid: int) -> None:
    """In the transaction in which the timer rings: it is still to be announced."""
    _telling[tid] = False
    db.run("INSERT OR REPLACE INTO remembered VALUES ('_system', ?, '')", _UNTOLD + str(tid))


def told(tid: int) -> None:
    """Its announcement is over: it does not ring again after the next start."""
    if tid not in _telling:
        return
    _telling[tid] = True
    with runtime.keep_going():       # a locked database: the next check removes the note
        _settle()


def untold(tid: int) -> None:
    """Fooodie ended before anybody was told: the next check – after the start or the reload – rings it again (late)."""
    _telling.pop(tid, None)


def _settle() -> None:
    """The notes of the timers told of go; a timer with a note that nobody announces any more is open again. The next
    time of a repeating one is stored already, so it does not repeat from here."""
    if not db.one("SELECT 1 FROM remembered WHERE who='_system' AND name LIKE ?", _UNTOLD + "%"):
        return
    over = []
    with db.transaction():
        for note in db.rows("SELECT name FROM remembered WHERE who='_system' AND name LIKE ?", _UNTOLD + "%"):
            tid = int(note["name"].removeprefix(_UNTOLD))
            if _telling.get(tid) is False:
                continue
            if tid in _telling:
                over.append(tid)
            else:
                db.run("UPDATE timers SET rang=NULL, every=NULL, times=0 "
                       "WHERE id=? AND rang IS NOT NULL AND stopped IS NULL", tid)
            db.run("DELETE FROM remembered WHERE who='_system' AND name=?", note["name"])
    for tid in over:                 # not one opened again: it may ring already
        _telling.pop(tid, None)


def _next(r, now, quiet=True, gone=None):
    """A repeating timer that rang: an earlier time of it nobody answered goes quiet (one ringing per series, not a
    pile), and its next time is stored. Times missed while Fooodie was down are skipped, not rung late.
    gone (a list): gets the ids of the earlier times it made quiet."""
    series = r.get("series") or r["id"]
    if quiet:                           # not when a later time is dismissed early: the one ringing now keeps ringing
        if gone is not None:
            gone += [x["id"] for x in db.rows("SELECT id FROM timers WHERE (id=? OR series=?) AND id<>? AND rang IS NOT NULL "
                                               "AND stopped IS NULL", series, series, r["id"])]
        db.run("UPDATE timers SET stopped=? WHERE (id=? OR series=?) AND id<>? AND rang IS NOT NULL AND stopped IS NULL",
               now, series, series, r["id"])
    every, times = r.get("every"), r.get("times") or 0
    if not every or times <= 0:
        return
    k = max(1, int((now - r["end_ts"]) // every) + 1)   # the first time still ahead
    if k > times:
        return
    db.run("INSERT INTO timers (label, recipe_id, step, who, seconds, end_ts, created, every, times, remind, series) "
           "VALUES (?,?,?,?,?,?,?,?,?,?,?)", r["label"], r["recipe_id"], r["step"], r["who"], r["seconds"],
           r["end_ts"] + k * every, now, every, times - k, r.get("remind"), series)


def loop(rung=None, every=2.0, sleep=time.sleep, ended=lambda: False):
    """The app's thread: check() every two seconds, until the app ends – a timer that rings then is announced (late)
    after the next start, as nobody would speak it any more."""
    while not ended():
        with runtime.keep_going():      # one round that fails (a locked database …) is logged, the timers go on
            check(rung=rung)
        sleep(every)
