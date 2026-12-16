# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""A kitchen timer that rings is also announced through Home Assistant (setting “timer_announce”, off by default):

- on speakers: each at its own volume – the volume before is remembered and set back afterwards; voice, language and
  speed are those of the text-to-speech engine in Home Assistant (Fooodie only picks the engine),
- by an own script (gets the label),
- as a critical push to the phones of chosen people, at their own volume (also on iPhone/iPad in silent mode). People
  who may only view (a kiosk tablet) never get a push.

Everything runs in threads of its own: a slow speaker never holds up the timers.
"""
import functools
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from collections.abc import Callable
from typing import Any

import ha
import plan
import runtime
import i18n
import settings
from i18n import _

# announcements have workers of their own: a speaker that takes its time never holds up the timer checks
_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="fooodie-announce")
# speakers wait while they speak: they have workers of their own, so pushes and scripts never queue behind them
_SPEAKERS = ThreadPoolExecutor(max_workers=4, thread_name_prefix="fooodie-speakers")
STARTING_AT_MOST = 10         # seconds a speaker may take to start the announcement
SPEAKING_AT_MOST = 30          # seconds to wait for a speaker to finish before its volume is set back
_WAIT = 0.5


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


def engine():
    """The text-to-speech engine: the one chosen, else the first one Home Assistant has."""
    chosen = settings.value("timer_tts")
    if chosen:
        return chosen
    for z in ha.call("/states", timeout=10) or []:
        if str(z.get("entity_id", "")).startswith("tts."):
            return z["entity_id"]
    return None


def _volume(entity):
    z = ha.state(entity) or {}
    v = (z.get("attributes") or {}).get("volume_level")
    return v if isinstance(v, (int, float)) else None


_speakers_lock = threading.Lock()
_speaker_locks: dict[str, threading.Lock] = {}


def _lock(entity):
    with _speakers_lock:
        return _speaker_locks.setdefault(entity, threading.Lock())


def reachable(entity):
    """A speaker Home Assistant can play on right now – the media player of a phone or tablet only exists while its
    Home Assistant app is open (otherwise Home Assistant skips it without a word)."""
    z = ha.state(entity)
    return bool(z) and z.get("state") != "unavailable"


def speak(entity, volume, message, tts=None, sleep=time.sleep, clock=time.monotonic):
    """One speaker: remember its volume, set ours, speak, wait until it is done, set the old volume back.
    Two timers at once on one speaker queue up: the second one would otherwise remember the raised volume."""
    with _lock(entity):
        tts = tts or engine()                            # asked here, in this thread: never holds up the timers
        if not tts or not reachable(entity):            # nothing to speak with, or the speaker is away: left alone
            return
        before = _volume(entity)
        if before is not None:                           # a speaker that is off has no volume: it keeps its own
            with runtime.keep_going():                   # one without volume control still speaks
                ha.call_service("media_player", "volume_set", {"entity_id": entity, "volume_level": volume})
        try:
            ha.call_service("tts", "speak", {"entity_id": tts, "media_player_entity_id": entity, "message": message})
            def playing():
                return (ha.state(entity) or {}).get("state") in ("playing", "buffering")
            start = clock() + STARTING_AT_MOST           # a speaker may take a while to start: the volume waits for it
            while clock() < start and not playing():
                sleep(_WAIT)
            end = clock() + SPEAKING_AT_MOST
            while clock() < end and playing():
                sleep(_WAIT)
        finally:
            if before is not None:
                ha.call_service("media_player", "volume_set", {"entity_id": entity, "volume_level": before})


def push(name, volume, message, timer):
    """Critical push to the phones of one person (setting “notify”): sounds even in silent mode."""
    import api
    for service in api.phones().get(name, []):
        with runtime.keep_going():                       # one phone away: the person's other phones still ring
            ha.call_service("notify", service, {
                "title": _("⏰ Kitchen timer"), "message": api.notify_text(message),
                "data": {"tag": "fooodie-timer-%s" % timer.get("id"), "group": "fooodie",
                         "push": {"sound": {"name": "default", "critical": 1, "volume": volume}, "interruption-level": "critical"},
                         "ttl": 0, "priority": "high", "channel": "alarm_stream"}})


def jobs(timer):
    """What to do for this timer -> [(name, function)] (empty when nothing is switched on or chosen).
    The announcement of the settings needs its switch; the people chosen for one timer (its “remind”) get their push
    in any case – whoever set the timer asked for it."""
    if not ha.available():
        return []
    message = text(timer)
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
        todo += [(name, functools.partial(push, name, v, message, timer)) for name, v in volumes.items() if name in may]
    pushed = {name for name, _job in todo}
    todo += [(name, functools.partial(push, name, volumes.get(name, 0.8), message, timer))
             for name in timer.get("remind") or [] if name in may and name not in pushed]
    return todo


def rung(timer, start=None, skipped=None):
    """timers.check calls this for each timer that rang: every announcement in a thread of its own. With `skipped`
    given (“Try”), a speaker Home Assistant cannot reach right now gets no job and is named there – the decision reported.
    Without it, speak() leaves such a speaker alone in its own thread: the timer loop never waits for Home Assistant."""
    pools = {True: _SPEAKERS.submit, False: _POOL.submit}
    done = []
    for name, job in jobs(timer):
        # only “Try” (skipped given) asks Home Assistant here; a timer that rings leaves it to speak() in its own thread
        if skipped is not None and name.startswith("media_player.") and not reachable(name):
            skipped.append(name)
            continue
        def run(job=job):
            i18n.apply(None)                            # the background language (a reused worker may hold another)
            with runtime.keep_going():                  # one speaker that fails does not stop the others
                job()
        (start or pools[name.startswith("media_player.")])(run)
        done.append(name)
    return done
