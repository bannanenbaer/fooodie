# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fooodie inside Home Assistant: loads the shared core, runs its API calls and background jobs off the event loop.

- The core is plain blocking Python (SQLite, Pillow, urllib). Each API request runs in Home Assistant's executor,
  long work (imports, AI, translations, searches) in a small worker pool of our own (WORKERS threads, no endless loops).
- Background jobs are timers (async_track_time_interval); a job that is still running is not started a second time.
- async_load() only imports the core (in the executor). Database migrations and clean-up follow in the background
  (async_prepare); API calls wait for that briefly.
"""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import importlib
import json
import logging
import os
import threading
import time
from types import SimpleNamespace
from typing import Any

import voluptuous as vol

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_time_interval

from .bridge import Bridge, BridgeError, Stopped
from .const import (
    AI_ROUND_EVERY,
    AI_TRIGGER_CHECK,
    DATA_FOLDER,
    IMPORT_EVERY,
    REMINDERS_EVERY,
    STEP_IMAGES_EVERY,
    TIMERS_EVERY,
    STEP_IMAGES_PER_ROUND,
    WORKERS,
)

_LOGGER = logging.getLogger(__name__)
HERE = os.path.dirname(os.path.abspath(__file__))
VOICE_WORKERS = 2                # spoken questions answered at once (a pool of their own)
API_WORKERS = 6                  # API requests answered at once (Fooodie's own threads, not Home Assistant's)
_PREPARING = threading.Lock()    # one preparation at a time, also across a reload (the core's modules are the same)
PREPARE_WAIT = 60                # seconds a preparation waits for the one before
PREPARE_RETRY = (30, 60, 120, 300, 600, 900)   # seconds before the next try of a failed start; then once more and give up
STOPPING = "Fooodie is stopping – try again in a moment."      # these are translated like the core's texts, see said()
STARTING = "Fooodie is still starting – try again in a moment."
FAILED = "Fooodie could not start – it tries again by itself; see the Home Assistant log."
GIVEN_UP = "Fooodie could not start – reload the integration; see the Home Assistant log."
API_QUEUE = 24                   # requests running or waiting; more: 503
CORE_MODULES = ("runtime", "api", "ai", "assist", "classify", "db", "filters", "ha", "i18n", "pantry", "plan", "recipe_search",
                "reminders", "settings", "timers", "announce")



def _core_runtime() -> Any:
    """The bundled core's runtime module (imported when the integration starts)."""
    return importlib.import_module(".core.runtime", __package__)

class Fooodie:
    """One Fooodie per Home Assistant (single config entry)."""

    def __init__(self, hass: HomeAssistant, version: str) -> None:
        self.hass = hass
        self.version = version
        self.folder = hass.config.path(DATA_FOLDER)
        self.www = os.path.join(HERE, "www")
        self.core: Any = None
        self.ready = asyncio.Event()
        self.settled = asyncio.Event()            # the wait for the start is over: ready, failed or stopping
        self.start_error: str | None = None     # the last failed preparation (it is tried again – PREPARE_RETRY)
        self.start_given_up = False               # the last try failed too: only loading the integration again helps
        self.stopping = False                     # unloading: requests are turned away at once (Gemini 3.2)
        self.pool: ThreadPoolExecutor | None = None
        self.timer_pool: ThreadPoolExecutor | None = None      # kitchen timers: never behind an import or the AI
        # the voice assistant: an answer never waits behind minutes of imports or AI rounds in the small pool (Assist
        # times out after a few seconds – Gemini 3.3)
        self.voice_pool: ThreadPoolExecutor | None = None
        # API requests in a pool of their own: a request that waits (a lock, the AI) never holds Home Assistant's shared
        # executor threads (F10); more than API_QUEUE waiting: 503
        self.api_pool: ThreadPoolExecutor | None = None
        self.api_open = 0
        self._open_lock = threading.Lock()     # api_open: counted up here, down by the worker that ends the job
        self.timings: dict[str, float] = {}
        self._unsubs: list[CALLBACK_TYPE] = []
        self._running: set[str] = set()
        self.voice: Any = None          # set by __init__: voice.Voice

    # ------------------------------------------------------------------ loading
    def store(self) -> dict[str, str]:
        """Where the core keeps its data: /config/fooodie – never the process environment of Home Assistant."""
        f = self.folder
        return {"FOOODIE_VARIANT": "integration", "FOOODIE_DB": os.path.join(f, "fooodie.db"),
                "FOOODIE_IMAGES": os.path.join(f, "images"), "FOOODIE_SETTINGS": os.path.join(f, "settings.json"),
                "FOOODIE_OPTIONS": os.path.join(f, "options.json"), "FOOODIE_LANGUAGES": os.path.join(f, "languages"),
                "FOOODIE_PREFERENCES_KEY": os.path.join(f, "preferences.key"), "FOOODIE_KEY_PEPPER": os.path.join(f, "key_pepper"),
                "FOOODIE_CARD": os.path.join(self.www, "card.js"),
                "OLLAMA_BUSY_FILE": self.hass.config.path(".ollama_busy")}     # the same file as the app's (shared NAS AI)

    async def async_load(self) -> None:
        start = time.perf_counter()
        self.pool = ThreadPoolExecutor(WORKERS, thread_name_prefix="fooodie")
        self.timer_pool = ThreadPoolExecutor(1, thread_name_prefix="fooodie-timers")
        self.voice_pool = ThreadPoolExecutor(VOICE_WORKERS, thread_name_prefix="fooodie-voice")
        self.api_pool = ThreadPoolExecutor(API_WORKERS, thread_name_prefix="fooodie-api")
        self.core = await self.hass.async_add_executor_job(self._load)
        self.timings["load_ms"] = round((time.perf_counter() - start) * 1000, 1)

    def _load(self) -> SimpleNamespace:
        """Executor: import the core (file access) with its settings in a dict of its own."""
        os.makedirs(self.folder, exist_ok=True)
        runtime = _core_runtime()
        runtime.use(self.store(), self.spawn)
        mods = SimpleNamespace(**{m: importlib.import_module(".core." + m, __package__) for m in CORE_MODULES})
        mods.settings.export()             # the stored settings into this run's store
        mods.ha.bridge = Bridge(self.hass, self.version, self._voice_set)
        # what a call through the bridge raises besides network errors: a failing service (also invalid service data)
        # and a path the integration does not answer
        mods.ha.ERRORS = (*mods.ha.ERRORS, HomeAssistantError, vol.Invalid, BridgeError)
        # a job that outlived the last unloading may have stored “language not known” for five minutes
        mods.i18n.ha_language_forget()
        mods.api.ha_language_forget()
        mods.announce.begin()
        return mods

    # ------------------------------------------------------------------ background work
    def spawn(self, target: Any, *args: Any) -> Any:
        """runtime.spawn of the core: into the worker pool (bounded), never a thread of its own."""
        pool = self.pool
        if pool is None:
            return None
        try:
            return pool.submit(self._safe, target, *args)
        except RuntimeError:            # async_stop shut it down just now: no worker, like without a pool
            return None

    @staticmethod
    def _safe(target: Any, *args: Any) -> Any:
        """A failing job must not end the worker: it is logged and the result is None."""
        runtime = _core_runtime()
        name = getattr(target, "__name__", target)
        result = None
        with runtime.keep_going(lambda tb: _LOGGER.error("Fooodie job %s failed:\n%s", name, tb)):
            result = target(*args)
        return result

    @callback
    def job(self, name: str, target: Any, *args: Any, pool: ThreadPoolExecutor | None = None) -> asyncio.Future | None:
        """Run target in the pool unless the same job is still running (no pile-up of slow rounds)."""
        pool = pool or self.pool
        if name in self._running or pool is None or self.pool is None or not self.ready.is_set():
            return None
        self._running.add(name)
        fut = self.hass.loop.run_in_executor(pool, self._safe, target, *args)
        fut.add_done_callback(lambda _f: self._running.discard(name))
        return fut

    async def async_prepare(self) -> None:
        """After setup, in the background: migrations, clean-up, hooks, then the timers. A failure (the database
        locked or on a share not there yet, a migration that cannot finish) is tried again after a while, longer each
        time (Codex 18) – meanwhile the API says so at once instead of waiting; the timers start once, after success.
        Unloading the integration cancels the waiting."""
        start = time.perf_counter()
        waits = iter(PREPARE_RETRY)
        while not self.stopping:            # Home Assistant cancels this only once the unloading is done
            try:
                await self.hass.async_add_executor_job(self._prepare_alone)
                break
            except Exception as e:          # any failure: logged with its traceback, tried again
                wait = next(waits, None)
                self.start_error = str(e) or e.__class__.__name__
                self.start_given_up = wait is None
                self.settled.set()
                _LOGGER.exception("Fooodie could not start – %s", "giving up" if wait is None else "trying again in %d s" % wait)
                if wait is None:
                    return
                await asyncio.sleep(wait)
        if self.stopping:                    # unloaded meanwhile: no timers any more, nobody would end them
            return
        self.start_error = None
        self.timings["prepare_ms"] = round((time.perf_counter() - start) * 1000, 1)
        self.ready.set()
        self.settled.set()
        h = self.hass
        self._unsubs += [
            async_track_time_interval(h, self._tick_imports, IMPORT_EVERY, name="fooodie imports", cancel_on_shutdown=True),
            async_track_time_interval(h, self._tick_reminders, REMINDERS_EVERY, name="fooodie reminders", cancel_on_shutdown=True),
            async_track_time_interval(h, self._tick_step_images, STEP_IMAGES_EVERY, name="fooodie step pictures",
                                      cancel_on_shutdown=True),
            async_track_time_interval(h, self._tick_ai, AI_TRIGGER_CHECK, name="fooodie AI trigger", cancel_on_shutdown=True),
            async_track_time_interval(h, self._tick_ai_round, AI_ROUND_EVERY, name="fooodie AI round", cancel_on_shutdown=True),
            async_track_time_interval(h, self._tick_timers, TIMERS_EVERY, name="fooodie timers", cancel_on_shutdown=True),
        ]
        self._tick_timers()                # a timer that ran out while Home Assistant was down rings right away
        self._tick_imports()               # imports that were waiting before a restart

    def _prepare_alone(self) -> None:
        """Executor: a preparation still running for the Fooodie unloaded just now ends first (a thread cannot be
        cancelled) – otherwise it would mark an import the new one has just begun as interrupted."""
        if not _PREPARING.acquire(timeout=PREPARE_WAIT):       # it hangs (a share that no longer answers): said, tried again
            raise TimeoutError("the preparation before a reload is still running")
        try:
            if not self.stopping:
                self._prepare()
        finally:
            _PREPARING.release()

    def _prepare(self) -> None:
        c = self.core
        c.db.con()                          # opens the database and runs its migrations
        c.pantry.setup()
        c.db.run("UPDATE imports SET status='error', error='Interrupted (Home Assistant restarted)' WHERE status='running'")
        c.ai.own_lock_cleanup()
        c.classify.rules_catch_up()
        c.classify.recheck()
        c.recipe_search.import_recipe = lambda url, who: c.api.import_trigger(url, who, auto=True)
        c.recipe_search.report = c.api.search_report        # the core's own hook
        c.plan.SEARCH = c.recipe_search.launch
        if c.settings.value("voice_assistant") == "on":
            # if it fails, the voice assistant stays off until switched again
            with _core_runtime().keep_going(lambda tb: _LOGGER.warning("Fooodie voice assistant not set up:\n%s", tb)):
                c.assist.setup(True, ai=False)

    @callback
    def _tick_imports(self, _now: dt.datetime | None = None) -> None:
        self.job("imports", self._imports_round)

    def _imports_round(self) -> None:
        while self.core.api.import_next():
            pass

    @callback
    def _tick_timers(self, _now: dt.datetime | None = None) -> None:
        self.job("timers", self._timers_round, pool=self.timer_pool)

    def _timers_round(self) -> None:
        self.core.i18n.apply(None)         # a reused worker thread may still hold a browser's language
        self.core.timers.check(rung=self.core.announce.rung)      # a timer that rings is announced (if switched on)

    @callback
    def _tick_reminders(self, _now: dt.datetime | None = None) -> None:
        self.job("reminders", self._reminders_round, dt.datetime.now())

    def _reminders_round(self, now: dt.datetime) -> None:
        # Worker threads are reused; a previous API request may have left its browser language here.
        self.core.i18n.apply(None)
        self.core.reminders.check(now, self.core.api.message, self.core.api.open_shopping_list,
                                  self.core.api.ticked_shopping_list)

    @callback
    def _tick_step_images(self, _now: dt.datetime | None = None) -> None:
        self.job("step_images", self._step_images_round)

    def _step_images_round(self) -> None:
        for _n in range(STEP_IMAGES_PER_ROUND):
            if self.core.api.step_images_once(wait=False) in (3600, 15):      # nothing to do or imports first
                return

    @callback
    def _tick_ai(self, _now: dt.datetime | None = None) -> None:
        if self.core.classify.wake.is_set() or self.core.filters.wake.is_set():  # the core's trigger events
            self.job("ai", self._ai_round, False)

    @callback
    def _tick_ai_round(self, _now: dt.datetime | None = None) -> None:
        self.job("ai", self._ai_round, True)
        self.job("old copy", self.core.db.old_copy_away)

    def _ai_round(self, every: bool) -> None:
        c = self.core
        if every or c.classify.wake.is_set():
            c.classify.wake.clear()
            c.classify.once()
        if every or c.filters.wake.is_set():
            c.filters.wake.clear()
            c.filters.works[0] = True
            try:
                c.filters.once()
            finally:
                c.filters.works[0] = False

    async def async_api(self, user: Any, method: str, path: str, q: dict[str, str], data: dict[str, Any],
                        language: str) -> tuple[int, Any, str]:
        """One API request in the executor -> (status, body, kind): kind "json" or "image" (bytes), "file" (a path)."""
        if not self.ready.is_set() and not self._refusal():
            try:
                await asyncio.wait_for(self.settled.wait(), 20)
            except TimeoutError:
                return await self._unavailable(STARTING, language)
        refusal = self._refusal()                           # also when it failed or stopped while this request waited
        if refusal:
            return await self._unavailable(refusal, language, self._reason(user))
        pool = self.api_pool
        with self._open_lock:
            room = pool is not None and self.api_open < API_QUEUE
            if room:
                self.api_open += 1
        if pool is None or not room:
            return await self._unavailable("Too many requests at once – please try again in a moment.", language)
        job = pool.submit(self._api, user, method, path, q, data, language)
        # its place is free when the job ends (or is cancelled before it began) – not when the request that waited for it
        # goes away: a job already running keeps its worker, and the queue must keep counting it (F10)
        job.add_done_callback(self._api_free)
        try:
            code, body, kind = await asyncio.wrap_future(job)
        except asyncio.CancelledError:
            task = asyncio.current_task()
            if task is None or task.cancelling():            # the request went away
                raise
            # the job was dropped while it waited for a worker: Fooodie is being unloaded
            return await self._unavailable(STOPPING, language)
        if method == "POST" and code == 200 and (path.startswith("/import") or path.endswith("/new_import")):
            self._tick_imports()            # start the import right away instead of on the next timer round
        return code, body, kind

    async def _unavailable(self, message: str, language: str, reason: str = "") -> tuple[int, Any, str]:
        """The answer when no request is taken, in the language of the person; a reason stays as it is."""
        said = await self.hass.async_add_executor_job(self.said, message, language)
        return 503, json.dumps({"error": said + reason}).encode(), "json"

    def _reason(self, user: Any) -> str:
        """Why the start failed: it may name paths of the server, so for administrators only."""
        if not self.start_error or self.stopping or not getattr(user, "is_admin", False):
            return ""
        return " (%s)" % self.start_error[:200]

    def _refusal(self) -> str | None:
        """Why no request is taken now: being unloaded, or the start failed (said at once, no wait)."""
        if self.stopping:                                    # the pools are being shut down: not one more job
            return STOPPING
        if self.ready.is_set() or not self.start_error:
            return None
        return GIVEN_UP if self.start_given_up else FAILED

    def _api_free(self, _job: Any) -> None:
        with self._open_lock:
            self.api_open -= 1

    def _api(self, user: Any, method: str, path: str, q: dict[str, str], data: dict[str, Any],
             language: str) -> tuple[int, Any, str]:
        c = self.core
        c.i18n.apply(language)
        caller = c.api.Caller(user.name or "", user.id, admin=bool(user.is_admin))
        code, res = c.api.handle(caller, method, path, q, data)
        if isinstance(res, tuple) and res[0] == "file":
            return code, os.path.join(self.www, res[1]), "file"
        if isinstance(res, tuple) and res[0] == "image":
            try:          # read here without following a link (the share is writable by other apps)
                return code, c.api.recipe_import.read_picture(res[1]), "image"
            except OSError:
                return 404, json.dumps({"error": "not found"}).encode(), "json"
        return code, json.dumps(res, ensure_ascii=False).encode(), "json"

    def may_plan(self, name: str | None) -> bool:
        """Executor: may this Home Assistant user plan in Fooodie (large uploads, F9)?"""
        return bool(name) and self.core is not None and self.core.plan.access(name) == "full"

    def locked(self, language: str) -> str | None:
        """Executor: why Fooodie answers nothing at all just now (nobody's rights are known), or None."""
        if self.core is None:
            return None
        self.core.i18n.apply(language)
        locked: str | None = self.core.plan.locked()
        return locked

    def said(self, message: str, language: str) -> str:
        """Executor: a text of Fooodie in this language (English while Fooodie is not running)."""
        if self.core is None:
            return message
        self.core.i18n.apply(language)
        translated: str = self.core.i18n._(message)
        return translated

    def assist_answer(self, d: dict[str, Any], user_id: str | None) -> str:
        """Voice assistant (worker thread): answer a recognised sentence. Who speaks comes from the conversation."""
        c = self.core
        if not user_id:
            speaker = ("household", None)        # voice satellite: the household
        else:
            name = next((u["name"] for u in c.ha.bridge.users() if u["id"] == user_id), None)
            access = c.plan.access(name) if name else "none"
            speaker = ("person" if access == "full" else "read" if access == "read" else "no", name)
        return c.api.assist_answer(d, speaker)["answer"]

    def _voice_set(self, triggers: dict | None) -> None:
        # a preparation or request still running while unloading must not register the sentences again
        if self.voice is not None and not (self.stopping and triggers):
            self.voice.set(triggers)

    async def async_quiet(self, _event: object = None) -> None:
        """Home Assistant itself stops, without unloading the integration: no speaker stays loud."""
        if self.core is not None:
            await self.hass.async_add_executor_job(self.core.announce.stop, 5)

    async def async_stop(self) -> None:
        self.stopping = True
        if self.core is not None:
            self.core.announce.ending()        # the speakers get their volume back while the rest of the work ends
        self.settled.set()                     # requests waiting for the start are answered now
        for u in self._unsubs:
            u()
        self._unsubs.clear()
        if self.voice is not None:
            self.voice.set(None)
        if self.pool is not None:
            pool, self.pool = self.pool, None
            await self.hass.async_add_executor_job(_shutdown, pool)
        if self.timer_pool is not None:
            pool, self.timer_pool = self.timer_pool, None
            await self.hass.async_add_executor_job(_shutdown, pool)
        if self.voice_pool is not None:
            pool, self.voice_pool = self.voice_pool, None
            await self.hass.async_add_executor_job(_shutdown, pool)
        if self.api_pool is not None:
            pool, self.api_pool = self.api_pool, None
            await self.hass.async_add_executor_job(_shutdown, pool)
        await self.async_quiet()                 # needs the bridge
        if self.core is not None:
            self.core.ha.bridge = Stopped()      # a job that outlived the shutdown fails as the core expects


def _shutdown(pool: ThreadPoolExecutor, timeout: float = 10) -> None:
    """Executor: drop waiting jobs, give running ones a moment to finish (a slow AI answer is not waited for)."""
    pool.shutdown(wait=False, cancel_futures=True)
    end = time.monotonic() + timeout
    for t in list(getattr(pool, "_threads", ())):
        t.join(max(0.0, end - time.monotonic()))
