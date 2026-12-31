# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""A kitchen timer that rings is also announced through Home Assistant (setting “timer_announce”, off by default):

- on speakers: each at its own volume – the volume before is remembered and set back afterwards; voice, language and
  speed are those of the text-to-speech engine in Home Assistant (Fooodie only picks the engine),
- by an own script (gets the label),
- as a critical push to the phones of chosen people, at their own volume (also on iPhone/iPad in silent mode). People
  who may only view (a kiosk tablet) never get a push. A timer they set rings on the phones, too, but without the text
  they gave it: “Kitchen timer”, or the dish when it belongs to a step of a recipe.

Everything runs in threads of its own: a slow speaker never holds up the timers.
"""
import functools
import threading
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as Busy
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import db
import ha
import ingredients
import plan
import runtime
import i18n
import settings
import timers
from i18n import _

# announcements have workers of their own: a speaker that takes its time never holds up the timer checks
_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="fooodie-announce")
# speakers wait while they speak: each has a worker of its own, so pushes, scripts and other speakers never queue
# behind one (two timers on one speaker queue there, not in a shared pool)
_speaker_pools: dict[str, ThreadPoolExecutor] = {}
STARTING_AT_MOST = 10         # seconds a speaker may take to start the announcement
SPEAKING_AT_MOST = 30          # seconds to wait for a speaker to finish before its volume is set back
_WAIT = 0.5
# announcements one speaker has before it (spoken or waiting); a phone or script has room for all timers
WAITING_AT_MOST = 5
_waiting: dict[str, int] = {}
_ending = threading.Event()     # Fooodie is being stopped (ending)
_ended = [0.0]                  # … since when
_ends = [0]                     # how often it has ended in this process (a reload of the integration)


@dataclass(eq=False)            # each time it is noted is one of its own, also with the same volume
class _Loud:
    """A speaker at our volume: the one it had before, ours, and whether setting it back has failed."""
    before: float
    ours: float
    failed: bool = False


_loud: dict[str, _Loud] = {}
# seconds after ending() that Home Assistant has to take the volumes of the speakers still loud (at least one second).
# Later the speaker may stay loud: the app is killed 10 seconds after it was told to end
RESET_UNTIL = 9
RESET_AT_MOST = 8             # seconds for one try, always: one begun just before ending() is over before Fooodie is


def _pairs(values, low=1, high=100):
    """["media_player.kitchen=40", "Alex=80"] -> [(name, volume 0..1)] (a bad volume gives the middle)."""
    res = []
    for entry in values or []:
        name, _sep, level = str(entry).partition("=")
        name = name.strip()
        if not name:
            continue
        try:
            n = int(level)
        except ValueError:
            n = 50
        res.append((name, max(low, min(high, n)) / 100))
    return res


def text(timer):
    label = (timer.get("label") or "").strip() or _("Kitchen timer")
    return (_("%s – time is up (late: Fooodie was not running)") if timer.get("late") else _("%s – time is up")) % label


def _dish(timer):
    """The dish of a timer at a recipe step, counted as shown (long ones are split) – "" without one. For the critical push of a timer set by
    someone who may only view: their own words never reach the phones of the others."""
    r, step = db.recipe(timer.get("recipe_id")), timer.get("step")
    return r["title"] if r and step is not None and 0 <= step < len(ingredients.view_steps(r.get("steps"), db.step_keep(r))) else ""


def engine():
    """The text-to-speech engine: the one chosen, else the first one Home Assistant has."""
    chosen = settings.value("timer_tts")
    if chosen:
        return chosen
    for z in ha.call("/states", timeout=10) or []:
        if str(z.get("entity_id", "")).startswith("tts."):
            return z["entity_id"]
    return None


def _volume(z):
    v = (z.get("attributes") or {}).get("volume_level")
    return v if isinstance(v, (int, float)) else None


_PLAYING = ("playing", "buffering")
_speakers_lock = threading.Lock()
_speaker_locks: dict[str, threading.Lock] = {}


def _lock(entity):
    with _speakers_lock:
        return _speaker_locks.setdefault(entity, threading.Lock())


def _speaker_pool(entity):
    """The worker of one speaker (made the first time it is needed; a handful of speakers at most)."""
    with _speakers_lock:
        if entity not in _speaker_pools:
            _speaker_pools[entity] = ThreadPoolExecutor(max_workers=1, thread_name_prefix="fooodie-speaker")
        return _speaker_pools[entity]


def _enter(name):
    """A place in the queue of this speaker, person or script – False: it is full."""
    most = WAITING_AT_MOST if name.startswith("media_player.") else timers.MAX_RUNNING
    with _speakers_lock:
        if _waiting.get(name, 0) >= most:
            return False
        _waiting[name] = _waiting.get(name, 0) + 1
        return True


def _leave(name):
    with _speakers_lock:
        _waiting[name] -= 1


def _run_now() -> int:
    """Which run of Fooodie this is (a reload of the integration begins a new one in the same process) – 0 while it
    ends. The count is read first: ending() raises it last."""
    ends = _ends[0]
    return 0 if _ending.is_set() else ends + 1


def _begin(result):
    """The job is done by this worker – False when it was given up."""
    with _speakers_lock:
        result["begun"] = "given_up" not in result
        if result["begun"]:
            result["run"] = _run_now()
        return result["begun"]


def _failed(result: dict[str, Any]) -> None:
    """This announcement did not get through – and was that because Fooodie ended? It may run again already."""
    result["ending"] = not result["run"] or result["run"] != _run_now()
    result["ok"] = False


def _give_up(name, result):
    """The job could not be handed to a worker: its place is free again, and it is not done with some later timer (the pool
    may have it in its queue already) – False when a worker has begun with it all the same."""
    with _speakers_lock:
        if result.get("begun"):
            return False
        result["given_up"] = True
        _waiting[name] -= 1
        return True


def _answered(timer):
    """Someone stopped the timer while its announcement waited. Not known (database locked): announced."""
    with runtime.keep_going():
        return timers.answered(timer.get("id"))
    return False


def reachable(entity):
    """A speaker Home Assistant can play on right now – the media player of a phone or tablet only exists while its
    Home Assistant app is open (otherwise Home Assistant skips it without a word)."""
    z = ha.state(entity)
    return bool(z) and z.get("state") != "unavailable"


def _turned(ours, heard, now):
    """Did someone turn the speaker while it spoke (then theirs stays)? In doubt no – it must not stay loud: its volume has
    to differ from ours and from what it reported when it began (a speaker may round, or report late: one that did not
    report about ours by then says nothing)."""
    return heard is not None and now is not None and abs(heard - ours) < 0.101 and abs(now - ours) > 0.051 and abs(now - heard) > 0.02


def ending() -> None:
    """Fooodie begins to end: a speaker that speaks gets its volume back now, while Home Assistant still hears it, and
    one that waits is left alone."""
    if not _ending.is_set():
        _ended[0] = time.monotonic()
        _ending.set()
        _ends[0] += 1


is_ending = _ending.is_set


def _set_back(entity: str, until: float | None = None) -> bool:
    """The volume from before the announcement, once: speak() and stop() may both come for it, the second one waits for
    the first. False: it failed, and stays noted. The next try may come much later: not over a volume set since.
    until: stop() does not wait longer. A call is withdrawn then: Fooodie may run again already."""
    with _lock("volume of " + entity):
        noted = _loud.get(entity)
        if noted is None:
            return True
        with runtime.keep_going() as outcome:
            if not (noted.failed and _set_since(entity, noted)):
                now = time.monotonic()
                if until is None:
                    until = min(now + RESET_AT_MOST, _reset_end()) if _ending.is_set() else now + RESET_AT_MOST
                ha.call_service("media_player", "volume_set", {"entity_id": entity, "volume_level": noted.before},
                                within=max(0.0, until - now))
        noted.failed = outcome.error is not None
        # not the one that speak() has noted since: the speaker got louder only after that
        if outcome.error is None and _loud.get(entity) is noted:
            _loud.pop(entity, None)
        return outcome.error is None


def _quiet_again(entity: str) -> None:
    """speak() is done with a speaker. If its volume cannot be set back in time, there is one more try: from here, or by
    stop() while Fooodie ends. Not days later, over what somebody has set since."""
    done = _set_back(entity) or (not _ending.is_set() and _set_back(entity))
    if done or not _ending.is_set():
        _loud.pop(entity, None)


def _set_since(entity: str, noted: _Loud) -> bool:
    """Has somebody set another volume since? In doubt no – it must not stay loud: a speaker may round ours, and one
    that still reports the very volume from before may only be late."""
    now = None
    with runtime.keep_going():
        now = _volume(ha.state(entity) or {})
    return now is not None and abs(now - noted.ours) > 0.051 and abs(now - noted.before) > 0.001


def _reset_end() -> float:
    """When the last reset has to be over if Fooodie ends (a moment before stop() returns)."""
    return max(time.monotonic() + 1, _ended[0] + RESET_UNTIL) - 0.2


def stop(seconds: float) -> None:
    """Fooodie ends: waits for the announcements, but not longer than these seconds after ending(). A speaker still loud
    then (Home Assistant takes its time with the speech) gets its volume back from here."""
    ending()
    while any(_waiting.values()) and time.monotonic() < _ended[0] + seconds:
        time.sleep(0.05)
    end = _reset_end()
    resets = [threading.Thread(target=_set_back, args=(x, end), daemon=True) for x in list(_loud)]
    for t in resets:
        t.start()
    for t in resets:
        t.join(max(0.0, end + 0.2 - time.monotonic()))


def begin() -> None:
    """Fooodie starts, in the integration perhaps again: what the end before left noted is over –
    but a speaker that still speaks from then sets its volume back itself."""
    for entity in list(_loud):
        if not _lock(entity).locked():
            _loud.pop(entity, None)
    _ending.clear()


def _wait_for_the_end(entity: str, music: str | None, seen: list[float | None], sleep: Callable[[float], Any],
                      clock: Callable[[], float]) -> float | None:
    """Waits until the speaker has spoken; notes the volumes it reports -> the one when it began (None: not seen)."""
    def playing():
        z = ha.state(entity) or {}
        seen.append(_volume(z))
        content = (z.get("attributes") or {}).get("media_content_id")   # optional: only a new one counts as a start
        return z.get("state") in _PLAYING and (music is None or (content is not None and content != music))
    start = clock() + STARTING_AT_MOST                   # a speaker may take a while to start: the volume waits for it
    started, heard = False, None
    while clock() < start and not _ending.is_set():
        if playing():
            started, heard = True, seen[-1]
            break
        sleep(_WAIT)
    if not started:
        # no new content seen: a speaker that speaks over the music without saying so (an overlay) – waited for
        # while it plays, as for any speaker (louder music for a moment rather than an announcement cut short)
        music = None
    end = clock() + SPEAKING_AT_MOST
    # asked last of all, also when the time is up or Fooodie ends: somebody may have turned the volume meanwhile
    while playing() and clock() < end and not _ending.is_set():
        sleep(_WAIT)
    return heard


def speak(entity, volume, message, tts=None, sleep=_ending.wait, clock=time.monotonic):
    """One speaker: remember its volume, set ours, speak, wait until it is done, set the old volume back.
    Two timers at once on one speaker queue up: the second one would otherwise remember the raised volume."""
    with _lock(entity):
        run = _run_now()
        if not run:
            return False
        tts = tts or engine()                            # asked here, in this thread: never holds up the timers
        if not tts or not reachable(entity):            # nothing to speak with, or the speaker is away: left alone
            return False                                 # (“Try” reports it as not announced)
        was = ha.state(entity) or {}
        before = _volume(was)
        # music playing already: the announcement has started only once something else plays (most speakers then
        # resume the music – the announcement is over when that is back)
        music = (was.get("attributes") or {}).get("media_content_id") if was.get("state") in _PLAYING else None
        if before is not None:                           # a speaker that is off has no volume: it keeps its own
            _loud[entity] = _Loud(before, volume)        # (noted first: stop() sees it, or is seen here)
        if _ending.is_set():
            _loud.pop(entity, None)
            return False
        if before is not None:
            with runtime.keep_going():                   # one without volume control still speaks
                ha.call_service("media_player", "volume_set", {"entity_id": entity, "volume_level": volume})
            _loud[entity] = _Loud(before, volume)        # louder only now: a reset by stop() meanwhile came too early
            if _run_now() != run:                        # speaking may take longer than Fooodie has (or had) left
                _quiet_again(entity)
                return False
        seen: list[float | None] = [None]                # the volumes it reports
        heard = None                                     # … the one when it began to speak
        try:
            ha.call_service("tts", "speak", {"entity_id": tts, "media_player_entity_id": entity, "message": message})
            with runtime.keep_going():                   # it is heard, whatever goes wrong while waiting for its end
                heard = _wait_for_the_end(entity, music, seen, sleep, clock)
        finally:
            # (a volume that cannot be set back does not make the announcement unheard)
            if before is None or _turned(volume, heard, seen[-1]):
                _loud.pop(entity, None)
            else:
                _quiet_again(entity)
    return True


def push(name, volume, message, timer):
    """Critical push to the phones of one person (setting “notify”): sounds even in silent mode."""
    import api
    reached = False
    for service in api.phones().get(name, []):
        with runtime.keep_going() as outcome:            # one phone away: the person's other phones still ring
            ha.call_service("notify", service, {
                "title": _("⏰ Kitchen timer"), "message": api.notify_text(message),
                "data": {"url": api.open_path(), "clickAction": api.open_path(),
                         "tag": "fooodie-timer-%s" % timer.get("id"), "group": "fooodie",
                         "push": {"sound": {"name": "default", "critical": 1, "volume": volume}, "interruption-level": "critical"},
                         "ttl": 0, "priority": "high", "channel": "alarm_stream"}})
        reached = reached or outcome.error is None
    return reached                                       # no phone took it: “Try” reports it as not announced


def jobs(timer):
    """What to do for this timer -> [(name, function)] (empty when nothing is switched on or chosen).
    The announcement of the settings needs its switch; the people chosen for one timer (its “remind”) get their push
    in any case – whoever set the timer asked for it."""
    if not ha.available():
        return []
    message = text(timer)
    # “Try” names nobody: its text is Fooodie's own
    pushed_text = message if "who" not in timer or timer["who"] in timers.people() else text(dict(timer, label=_dish(timer)))
    todo: list[tuple[str, Callable[[], Any]]] = []
    import api
    phones = api.phones()                                # without a phone there is nobody to push to
    may = {w for w in set(plan.voters()) - set(plan.read_only()) if phones.get(w)}   # may plan now – a kiosk never
    volumes = dict(_pairs(settings.value("timer_push")))
    if settings.value("timer_announce"):
        todo += [(entity, functools.partial(speak, entity, v, message)) for entity, v in _pairs(settings.value("timer_speakers"))]
        script = settings.value("timer_script")
        if script:
            todo.append((script, lambda: ha.call_service("script", "turn_on", {
                "entity_id": script, "variables": {"label": timer.get("label") or "", "message": message, "late": bool(timer.get("late"))}})))
        todo += [(name, functools.partial(push, name, v, pushed_text, timer)) for name, v in volumes.items() if name in may]
    pushed = {name for name, _job in todo}
    todo += [(name, functools.partial(push, name, volumes.get(name, 0.8), pushed_text, timer))
             for name in timer.get("remind") or [] if name in may and name not in pushed]
    return todo


TRY_WAIT = 12                 # seconds “Try” waits for the announcements before it reports


def _over(timer: dict[str, Any], results: list[dict[str, Any]]) -> None:
    """Tells timers once whether this timer was announced: as soon as one announcement got through, or when all failed.
    One of them failed while Fooodie was ending? Then nobody was told because of that, and it rings again after the next
    start. Asked after every announcement and once all are handed out."""
    with _speakers_lock:
        heard = any(r.get("ok") for r in results)
        if not results or not (heard or all(r.get("ok") is False for r in results)):
            return
        heard = heard or not any(r["ending"] for r in results)
        results.clear()
    if timer.get("id"):
        (timers.told if heard else timers.untold)(timer["id"])


def rung(timer, start=None, skipped=None, failed=None, wait=TRY_WAIT):
    """timers.check calls this for each timer that rang: every announcement in a thread of its own. With `skipped`
    given (“Try”), a speaker Home Assistant cannot reach right now gets no job and is named there – the decision reported.
    Without it, speak() leaves such a speaker alone in its own thread: the timer loop never waits for Home Assistant.
    With `failed` given (“Try”), each announcement is waited for up to `wait` seconds in all: one that failed (an error,
    no text-to-speech engine, no phone took the push) is named there and not counted as announced; a speaker still busy
    (speaking) counts as announced, a script or push not done in time does not."""
    def pool(name):
        return _speaker_pool(name).submit if name.startswith("media_player.") else _POOL.submit
    done, running, todo, run_now = [], [], None, _run_now()
    try:
        todo = jobs(timer)
    finally:
        if todo is None:                                 # could not even be looked up (a locked database)
            unknown: dict[str, Any] = {"run": run_now}
            _failed(unknown)
            _over(timer, [unknown])
    results: list[dict[str, Any]] = [{"run": run_now} for _job in todo]
    for (name, job), result in zip(todo, list(results), strict=True):     # a list of its own: _over empties it
        # only “Try” (skipped given) asks Home Assistant here; a timer that rings leaves it to speak() in its own thread
        if skipped is not None and name.startswith("media_player.") and not reachable(name):
            skipped.append(name)
            continue
        if not _enter(name):                            # the cards still ring; only this one is not spoken
            print("Timer announcement left out, too many are waiting: %s" % name, flush=True)
            _failed(result)
            if failed is not None:
                failed.append(name)
            continue
        def run(name=name, job=job, result=result):
            if not _begin(result):
                return
            try:
                i18n.apply(None)                        # the background language (a reused worker may hold another)
                with runtime.keep_going() as outcome:   # one speaker that fails does not stop the others
                    got_through = _answered(timer) or job() is not False
                if outcome.error is None and got_through:
                    result["ok"] = True
                else:
                    _failed(result)
                _over(timer, results)
            finally:
                _leave(name)
        with runtime.keep_going() as handed:
            running.append((name, (start or pool(name))(run), result))
            done.append(name)
        if handed.error is not None:                     # no thread to be had: the others are still announced
            if _give_up(name, result):
                _failed(result)
            else:
                done.append(name)
            running.append((name, None, result))
    _over(timer, results)                                # one left out or not handed over has no worker to ask
    if failed is None:
        return done
    end = time.monotonic() + wait
    for name, future, result in running:
        if future is not None:
            try:
                future.result(timeout=max(0.0, end - time.monotonic()))
            except Busy:
                if name.startswith("media_player."):     # a speaker still speaking: it started
                    continue
                failed.append(name)                      # a script or push not done in time: not known to have arrived
                continue
        if result.get("ok") is False:
            failed.append(name)
    return [n for n in done if n not in failed]
