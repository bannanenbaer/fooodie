# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Where the shared Fooodie core gets its settings and runs work in the background.

The app (its own container) keeps everything in environment variables and starts plain threads – that is the default.
The Home Assistant integration runs inside the HA process: there the core must neither write into the process
environment of Home Assistant nor start threads of its own. It calls use() once before it imports the other modules:
settings then live in a dict of their own, and background work goes to the integration's bounded worker pool.
"""
import contextlib
import functools
import os
import threading
import traceback

_store = os.environ          # app: the process environment (tests set variables there, too)
_spawn = None                # None: a daemon thread per job (app)


def use(store=None, spawn=None):
    """Integration: settings in `store` (dict) instead of os.environ, background work through `spawn(fn, *args)`."""
    global _store, _spawn
    if store is not None:
        _store = store
    _spawn = spawn


def get(name, default=None):
    v = _store.get(name)
    return default if v is None else v


def put(name, value):
    _store[name] = str(value)


def integration():
    """True inside the Home Assistant integration (no import browser, no OCR programs, no Supervisor)."""
    return get("FOOODIE_VARIANT") == "integration"


def spawn(target, *args):
    """Run target(*args) in the background: a daemon thread in the app, the worker pool in the integration."""
    if _spawn is not None:
        return _spawn(target, *args)
    t = threading.Thread(target=target, args=args, daemon=True)
    t.start()
    return t


def spawn_or(undo, target, *args):
    """spawn(target, *args) for a job whose start left a mark such as “running”: undo() takes it back if no worker ever
    runs the job – Home Assistant stopping (False), the start failing, or a reload dropping it while it waits.
    The job speaks the language of whoever starts it: the worker itself has the one of the job before."""
    import i18n
    language = i18n.language()

    @functools.wraps(target)
    def run(*a):
        with i18n.temporarily(language):
            return target(*a)
    try:
        job = spawn(run, *args)
    except BaseException:
        undo()
        raise
    if job is None:
        undo()
        return False
    if hasattr(job, "add_done_callback"):        # the integration's worker pool (the app's thread always runs)
        job.add_done_callback(lambda f: undo() if f.cancelled() else None)
    return True


class Outcome:
    """What keep_going() caught: error is None when the block ran through."""

    error: Exception | None = None


@contextlib.contextmanager
def keep_going(log=None):
    """For work that must go on whatever fails (background loops, optional extras): the error is written to the log
    with its traceback and the code after the with block runs on. The only place that catches every exception.
    log(traceback_text) replaces the default output on stderr (the integration writes to Home Assistant's log).
    `with keep_going() as outcome:` – outcome.error is the exception afterwards, e.g. to show its text."""
    outcome = Outcome()
    try:
        yield outcome
    except Exception as e:
        outcome.error = e
        if log is None:
            traceback.print_exc()
        else:
            log(traceback.format_exc())


class Slots:
    """At most `most` at the same time, and of them at most `each` for one person or address – one alone never holds them
    all. Whoever comes beyond that is turned away, not queued. acquire(who) -> bool; release(who) with the same who.
    who None: counted for everybody together only."""

    def __init__(self, most, each):
        self.most, self.each = most, each
        self._held: dict[str | None, int] = {}
        self._lock = threading.Lock()

    def acquire(self, who=None):
        with self._lock:
            held = self._held.get(who, 0)
            if sum(self._held.values()) >= self.most or (who is not None and held >= self.each):
                return False
            self._held[who] = held + 1
            return True

    def release(self, who=None):
        with self._lock:
            self._held[who] -= 1
            if not self._held[who]:
                del self._held[who]
