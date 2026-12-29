# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The Fooodie API, independent of how a request arrives.

The app (server.py, own HTTP server behind Ingress) and the Home Assistant integration (aiohttp views inside Home
Assistant) both check who is asking in their own way, describe that person as a Caller and then call handle(). Everything
else – routing, access rules, the import queue, the background jobs – exists only once, here.
"""
import base64
import collections
import contextlib
import datetime as dt
import glob
import http.client
import io
import json
import os
import queue
import re
import secrets
import shutil
import sqlite3
import tempfile
import threading
import time
import traceback
import urllib.parse
from collections.abc import Callable
from typing import Any, TypedDict

import activities
import sides
import ai
import assist
import bought
import brands
import classify
import db as db
import filters
import ha
import ha_users
import i18n
import image_ai
import ingredients
import learning
import mealie
import net
import news
import options
import pantry
import pathlib
import plan
import prep
import printer
import preferences
import read
import recipe_import
import recipe_text
import recipe_print
import recipe_translate
import reminders
import runtime
import scanner
import settings
import announce
import timers
import shopping
import translation
from i18n import _

POLL_PATH = "/essen-abstimmen/abstimmen"   # hidden dashboard with the large meal card: tapping a notification stays inside the HA app
# (a link to the “Fooodie” sidebar opens the iPhone app in the browser – tested 18.11.2026)
def _days_choice(d):
    """The dishes and days chosen for the list, as the request names them (None: all)."""
    tw = d.get("days_choice")
    if tw is not None and not isinstance(tw, list):
        raise plan.Error(_('tage_wahl must be a list of days.'))
    if tw is not None and len(tw) > DAYS_CHOICE_MAX:
        raise plan.Error(_('At most %d dishes or days can be chosen at once.') % DAYS_CHOICE_MAX)
    return tw


DAYS_CHOICE_MAX = 400    # dishes and courses chosen for one shopping list (7 days × a few each – far above)
REMEMBER_MAX = 4000        # characters of one remembered setting (JSON); the card keeps its servings below it
REMEMBERABLE = ("language", "sorting", "view", "cook_images", "cook_landscape", "servings", "days", "filter_recipes",
                "welcome", "news_seen", "design", "sett_advanced")   # what /remember may store per person
# Without a confirmed person only what HA allows every user anyway: fill/sort the shopping list, barcode scan (automations)
_FILL_LOCK = shopping.FILL_LOCK          # shared with the job that adds the fresh things later
_FILL_LAST: list[Any] = [0, None, None]           # time, request, answer of the last shopping list fill
FILL_REPEAT = 10
COMMENTS_MAX = 200     # notes per recipe
RATING_AHEAD = 14      # a rating for a planned day ahead (cooked early) – not for any day in years (F15)
FILL_WAIT = 5
_AI_PLANS = runtime.Slots(2, 1)          # AI plans worked out at the same time, one per person

SYSTEM = {"/shopping/fill", "/shopping/barcode", "/assist"}
# Admin areas check for themselves (sidebar + admin)
ADMIN_PATH = re.compile(r"^/(?:settings|setup|printer/|ai/|language/|activities|sides|mealie|key|duplicates|filter"
                        r"|reminders/test|timers/announce|learning|db)")
FREE = {"/device", "/remember", "/preferences", "/preferences/away", "/assist/cooking", "/timers"}  # every confirmed person, not only voters
TIMER_STOP = re.compile(r"^/timers/\d+/stop$")
# “Listed users only”: without a confirmed device only what is shown around the house anyway (plan, vote, pictures)
OPEN_GET = re.compile(r"^/(?:api/)?(?:status|me|plan|shopping/descriptions|poll|round|activities|languages|language/[a-z]{2,3}|image64/[\d_s]+)?$")
SETUP = ("/settings", "/settings/restore", "/setup")       # entering the people and their rights
# answered although Fooodie is locked or this person is shut out: its texts, and whether this person may enter people
TOLD_ALL = re.compile(r"^/(?:languages|language/[a-z]{2,3}|settings/anew)$")
PAGES = {"": ("panel.html", "text/html; charset=utf-8"), "/index.html": ("panel.html", "text/html; charset=utf-8"),
         "/card.js": ("card.js", "application/javascript; charset=utf-8")}


class Caller:
    """Who is asking, as the transport has verified it.

    sidebar_who/sidebar_id: the logged-in Home Assistant user (app: Ingress header, integration: HA login).
    safe_who: the person the request may act for (sidebar user, API key or confirmed device) – None if unknown.
    read: a read-only API key. from_ha: Home Assistant itself (voice assistant automation).
    admin: True/False when Home Assistant says whether sidebar_id is an administrator, None if unknown (then the app's
    admin list decides). variant: "app" or "integration" (for the UI: what is not available).
    api_key: safe_who comes from a full or shopping API key (an automation), not from a person in the sidebar or on a
    confirmed device.
    """

    def __init__(self, sidebar_who=None, sidebar_id=None, safe_who=None, read=False, from_ha=False, admin=None, api_key=False):
        self.sidebar_who, self.sidebar_id = sidebar_who, sidebar_id
        self.safe_who = safe_who or sidebar_who
        self.read, self.from_ha, self.admin, self.api_key = read, from_ha, admin, api_key
        self.voice_changed = False      # a checked voice run changed something (assist_answer)


def _placeholder(c, r):
    """Only admins change the placeholder recipe of an activity (leftovers, eating out), as the activities themselves."""
    if r and r["status"] == "activity" and not may_configure(c):
        raise plan.Error(_("Only Home Assistant administrators may change Fooodie's settings."))


def may_configure(c):
    """Changing settings: only HA administrators in the sidebar. If HA does not tell, the app's admin list counts."""
    if not c.sidebar_who:
        return False
    a = c.admin if c.admin is not None else ha_users.is_ha_admin(c.sidebar_id, c.sidebar_who)
    if a is None:                 # HA cannot say right now: only the app's admins – nobody while that list is empty (F302)
        return c.sidebar_who in plan.admins()
    return a


def _admin_for_sure(c: Caller) -> bool:
    """Home Assistant itself says that this person is an administrator. Never the app's own list: that was lost."""
    if not c.sidebar_who or not c.sidebar_id:
        return False
    return (ha_users.is_ha_admin(c.sidebar_id) if c.admin is None else c.admin) is True


def configure_check(c):
    if not c.sidebar_who:
        raise plan.Error(_('Settings can only be changed in the Fooodie sidebar.'))
    if not may_configure(c):
        raise plan.Error(_("Only Home Assistant administrators may change Fooodie's settings."))


def handle(c, method, path, q, d, own=None):
    """One API request -> (HTTP status, answer). The answer is a dict/list for JSON, or ("file", name, content type) for the
    page itself and ("image", path) for a recipe picture – the transport sends those.
    own(c, method, path, q, d): routes only this transport has (answer or None)."""
    plan.request_set(c.safe_who)
    answer = None
    try:
        with runtime.keep_going() as outcome:      # anything unforeseen: in the log with its traceback
            answer = _answer(c, method, path, q, d, own)
    finally:
        plan.request_end()
    if outcome.error is not None:
        return 500, {"error": _('Internal error: %s') % outcome.error}
    return answer


def _open_while_locked(c: Caller, method: str, path: str) -> bool:
    """What still answers while Fooodie is locked (plan.locked): the page, its texts and, for somebody who is an
    administrator for sure, the way out: new settings if none can be read, else entering the people."""
    p = path.removeprefix("/api")
    if path in PAGES or method == "GET" and TOLD_ALL.match(p):
        return True
    way_out = ("/settings/anew",) if settings.problem() == "nothing" else SETUP
    return p in way_out and _admin_for_sure(c)


def shut_out(c: Caller, path: str) -> bool:
    """Whoever may neither plan nor read (setting only_listed_users) gets nothing in the sidebar. An administrator for
    sure still reaches the people: they may have entered others and not themselves."""
    return c.sidebar_who is not None and plan.access(c.sidebar_who) == "none" \
        and not (path.rstrip("/").removeprefix("/api") in SETUP and _admin_for_sure(c))


def _refused(c: Caller, method: str, path: str, d: dict[str, Any]) -> tuple[int, dict[str, Any]] | None:
    """The answer for whoever may not ask this at all, or None."""
    locked = plan.locked()
    if locked:
        if method == "POST" and path in ("/assist", "/api/assist"):    # the voice assistant only speaks an “answer”
            i18n.apply_local(d.get("language"))
            return 200, {"answer": plan.locked()}
        return None if _open_while_locked(c, method, path) else (503, {"code": "locked", "error": locked})
    # Sidebar “Fooodie”: whoever may neither plan nor read (setting only_listed_users) only gets the page
    # itself (which then shows “No access”) – all data stays closed
    if shut_out(c, path) and path not in ("", "/index.html", "/card.js", "/api/status", "/status", "/api/me", "/me") \
            and not (method == "GET" and TOLD_ALL.match(path.removeprefix("/api"))):
        return 403, {"error": _('No access to Fooodie – please ask an admin.'), "code": "no_access"}
    # “Listed users only” also applies to dashboard cards and scripts: without a confirmed device only the plan & co.
    if c.sidebar_who is None and not c.read and plan.access(None) == "none" \
            and path not in PAGES and not re.match(r"^/(?:api/)?image/", path):
        if (c.safe_who and plan.access(c.safe_who) == "none") or \
                (not c.safe_who and method == "GET" and not OPEN_GET.match(path)):
            return 403, {"error": _("This device is not confirmed yet: open “Fooodie” in the sidebar once – "
                                    "then this works here too.")}
    return None


def _answer(c, method, path, q, d, own):
    try:
        path = path.rstrip("/")
        refused = _refused(c, method, path, d or {})
        if refused:
            return refused
        if method == "GET" and path in PAGES:  # sidebar
            return 200, ("file",) + PAGES[path]
        m = re.match(r"^/(?:api/)?image/(\d+)(?:(_small)|_s(\d+))?\.jpg$", path)
        if m:
            for _look in range(2):       # once more: it may just be moving from the local folder to the share
                p = _image_path(m.group(1), m.group(2), m.group(3))
                if os.path.exists(p):
                    return 200, ("image", p)
            return 404, {"error": _('no picture')}
        res = route(c, method, path.replace("/api", "", 1) if path.startswith("/api") else path, q, d or {}, own)
        if res is None:
            return 404, {"error": _('Does not exist: %s') % path}
        voice = path in ("/assist", "/api/assist")
        if method == "POST" and _round["active"] and not path.endswith("/round") \
                and (getattr(c, "voice_changed", False) if voice else c.safe_who):
            # votes, suggestions, plans of a known person: the TV reloads (F201: not for anyone unverified; a voice
            # request only when its checked run changed something – never a refusal or a switched-off assistant)
            round_send()
        return 200, res
    except plan.Unavailable as e:
        return 503, {"error": str(e)}
    except plan.Error as e:
        return 400, {"error": str(e)}
    except KeyError as e:          # a required field is missing in the request (e.g. script/shortcut) – no crash, but a hint
        traceback.print_exc()
        return 400, {"error": _('Missing: %s') % e}
    except (ValueError, TypeError) as e:
        traceback.print_exc()
        return 400, {"error": _('Invalid value: %s') % e}


def _uploads_size():
    n = 0
    for root, _o, files in os.walk(UPLOADS):
        for f in files:
            try:
                n += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return n
import_queue: queue.Queue[int] = queue.Queue()
_import_language: dict[int, str] = {}           # import job id -> language of the request that started it
_state: dict[int, tuple[int, str]] = {}       # import job -> (percent, text) while it runs


def _items():
    """Entity of the HA to-do list the app fills (app option shopping_list); empty = shopping list switched off."""
    return (runtime.get("FOOODIE_LIST") or "").strip() or None


def shopping_fill(only_sort=False, days=None, start=None, classify=None, days_choice=None, new=False):
    if not ha.available():
        raise plan.Error(_('Only possible in the HA app (no access to Home Assistant).'))
    if not _items():
        raise plan.Error(_('No shopping list set (app option shopping_list).'))
    days = 0 if only_sort else int(days or runtime.get("FOOODIE_DAYS", "7"))
    entity = _items()

    def compute(pending):
        if only_sort:                 # (the shared Einkaufsliste only gets entries added: one for two would be more)
            return shopping.resort(pending, merge=entity != ha.EINKAUFSLISTE)
        return (shopping.new_compute if new else shopping.compute)(pending, start=start, days=days, classify=classify, days_choice=days_choice)
    rel = shopping.Release()              # fresh things held back for a meal near now: their rows go once they are on it
    with shopping.deferred():             # taken over only once the whole list is written (Codex 3)
        new = ha.shopping_list_new(entity, lambda pending: (lambda r: rel.take(r, r.get("release", [])))(
            compute(pending)), written=rel.written, fill=not only_sort, sorting=only_sort)
        rel.finish()
    return {"ok": True, "entries": len(new["items"]), "days": new["days"], "left_out": new["left_out"]}


_previews: dict[str, dict[str, Any]] = {}       # job -> {progress, step, done, result, error} (in memory only, the last 20)
_previews_lock = threading.Lock()


def preview_start(start, days, days_choice):
    jid = secrets.token_hex(6)
    with _previews_lock:              # counted and entered as one: starts at the same moment do not pass the limit together
        if sum(1 for x in _previews.values() if not x["done"]) >= 3:
            raise plan.Error(_('Calculations are already running – please wait a moment.'))
        j = _previews[jid] = {"progress": 2, "step": _('Starting …'), "done": False, "result": None, "error": None}
        for old in list(_previews)[:-20]:
            _previews.pop(old, None)

    def go():                       # in the language of the request (spawn_or)
        error = _('Calculation failed')
        with runtime.keep_going() as outcome:
            try:
                j["result"] = shopping.compute([], start=start, days=days, remember=False, days_choice=days_choice,
                                                  progress=lambda p, t: j.update(progress=p, step=t))
                j.update(progress=100, step=_('Done'))
                error = None
            except (plan.Error, ValueError) as e:      # e.g. no valid start date
                traceback.print_exc()
                error = str(e) or error
        if outcome.error is not None:
            error = str(outcome.error) or error
        if error:
            j.update(error=error, progress=100, step=_('Error'))
        j["done"] = True
    never = {"error": _("Too many requests at once – please try again in a moment."), "step": _('Error')}
    runtime.spawn_or(lambda: j.update(never, progress=100, done=True), go)      # no worker: not “running” for ever
    return jid


def shopping_tick_off(ingredient, name=None):
    """After scanning: tick off the matching open entry on the HA shopping list. -> text or None."""
    if not ha.available():
        return None
    ticked = None
    with runtime.keep_going():          # checking in works anyway
        if _items():
            ticked = ha.shopping_tick_off(_items(), ingredient, name)
    return ticked


@contextlib.contextmanager
def _plan_lock(only_read=False):
    """For moving, emptying or deleting dishes and courses: not while the shopping list is written (its notes of the days would land
    under the old day) – waits a little, then says so. Notes of a written list that could not be stored so far are stored
    first; only_read (the list on paper, in a cart) does without."""
    with _list_lock(error=lambda _text: plan.Unavailable(_("The shopping list is being written right now – please try "
                                                          "again in a moment."))):
        if not only_read:
            shopping.catch_up()
        yield


def _notes_stored():
    """Before a list is computed for someone: not while one is written (its days would be offered once more, and their
    ingredients added twice), and with what a written one could not store so far (shopping.catch_up)."""
    with _plan_lock():
        pass


@contextlib.contextmanager
def _list_lock(error=plan.Unavailable, wait=True):
    """One change of the Home Assistant list at a time – the fill route, the fresh-things job (shopping.fresh_send) and
    the smaller writers below share _FILL_LOCK, so two never read the same open entries and add them twice (adding,
    renaming or ticking off one entry rewrites nothing and goes without). A request waits a little (FILL_WAIT, it holds
    a shared thread), busy longer: error; wait=False (background work): until the list is free."""
    if not _FILL_LOCK.acquire(timeout=FILL_WAIT if wait else -1):
        raise error(_("Too many requests at once – please try again in a moment."))
    try:
        yield
    finally:
        _FILL_LOCK.release()


def min_check():
    """If something falls below its minimum stock, it goes on the shopping list (only when switched on)."""
    if not pantry.low():
        return False
    filled = False
    with runtime.keep_going():          # HA not reachable
        try:
            with _list_lock():
                shopping_fill(only_sort=True)
            filled = True
        except plan.Error:              # not switched on
            pass
        except plan.Unavailable:        # the list busy for longer: the next fill adds what is below its minimum
            pass
    return filled


# ---------------------------------------------------------------- barcode scanner (wall tablet)
def barcode_scan(code, source="", turn=None):
    """Empty package scanned: onto the shopping list, one package out of the pantry. -> result with “message”.
    turn: see pantry.product; none free for a while (Open Food Facts hangs): as without network, the package is not lost."""
    try:
        ean = scanner.valid_code(code)
    except ValueError as e:
        raise plan.Error(str(e)) from e
    if scanner.duplicate(ean):
        return {"ean": ean, "duplicate": True, "message": ""}

    def look_up(code):
        try:
            return pantry.product(code, turn=turn)
        except plan.Unavailable as e:
            raise OSError(str(e)) from e
    info = scanner.detect(ean, look_up)
    info["pantry"] = scanner.off_pantry(ean, info["ingredient"])
    info["on_list"], info["already_on_it"] = False, False
    if ha.available():
        if _items():
            entity, pending = _items(), open_shopping_list()
            unnamed = scanner.unnamed_on(pending, ean)
            if info["known"] and unnamed:
                # on the list since a scan that could not look it up: that entry gets the name, no second one is added
                # (in the language of the scan: the whole list is written anew)
                _scanned_names[ean] = unnamed
                runtime.spawn_or(lambda: None, _scanned_rename)
                info["already_on_it"] = True
            elif unnamed or scanner.already_on_it(pending, info["text"]):
                info["already_on_it"] = True
            else:
                # Add it right away (instant feedback on the tablet); sorting it into its shop section
                # (asks the AI for new items – takes a while) runs in the background afterwards.
                ha.add_shopping_item(entity, info["text"])
                info["on_list"] = True
                runtime.spawn(_resort)
    parts = [_('%s is already on the shopping list') % info["text"] if info["already_on_it"] else
             _('%s added to the shopping list') % info["text"] if info["on_list"] else info["text"]]
    if info["pantry"]:
        parts.append(_('1× taken out of the pantry'))
    if not info["known"]:
        parts.append(_('please name it in the app under Pantry'))
    info["message"] = " · ".join(parts)
    def plain(t, n):
        return re.sub(r"[\x00-\x1f\x7f]", " ", str(t or ""))[:n]       # no forged log lines
    print("Scan (%s): %s -> %s" % (plain(source, 40) or "?", ean, plain(info["message"], 200)), flush=True)
    return info


# one sort waiting for the list at a time (the integration's pool has 3 workers): it reads the list once it gets it,
# so a scan meanwhile is sorted along
_RESORT_QUEUED = threading.Lock()


def _resort():
    if not _RESORT_QUEUED.acquire(blocking=False):
        return
    with runtime.keep_going(), _list_lock(wait=False):    # otherwise the “resort” automation sorts after a minute
        _RESORT_QUEUED.release()                          # from here on a new scan queues the next sort
        _scanned_names_put()                              # those that failed before
        shopping_fill(only_sort=True)


def _list_rename(old: str, new: str) -> str | None:
    """An open entry gets another name (old “”: it is added), or goes when the new one is on the list already. The
    caller holds the list.
    -> the entry as it is now; “”: it was on the list already; None: the old one is not open any more."""
    entity, on_it = _items(), open_shopping_list()
    if old and old not in on_it:
        return None
    if entity == ha.EINKAUFSLISTE:
        there = scanner.already_on_it([o for o in on_it if o != old], new)
        ha.shopping_rename(entity, old, new, there)
        return "" if there else new
    entry: str | None = None

    def make(pending):
        nonlocal entry
        if old and old not in pending:     # ticked off or renamed while the list was busy: nothing comes back
            entry = None
            return {"items": pending}
        rest = [o for o in pending if o != old]
        items = scanner.new_list(rest, new)["items"]
        entry = next((o for o in items or [] if scanner.already_on_it([o], new)), "")
        return {"items": items or rest}
    ha.shopping_list_new(entity, make)
    return entry


# entries on the list whose product has got a name since: barcode -> entry. The name is read when it is put on the
# list, so one given by hand meanwhile counts more than the one a scan had found
_scanned_names: dict[str, str] = {}
_RENAME_QUEUED = threading.Lock()        # as _RESORT_QUEUED: one job waits for the list, for all of them


def _scanned_rename() -> None:
    """In the background, as rewriting the list takes a while. A busy list is waited for: the tablet has already said
    that the product is on it, and the empty package may be gone."""
    if not _RENAME_QUEUED.acquire(blocking=False):
        return
    with runtime.keep_going(), _list_lock(wait=False):
        _RENAME_QUEUED.release()                          # from here on a new scan queues the next job
        _scanned_names_put()


def _scanned_names_put() -> None:
    """The found names go on the list, whose lock the caller holds. One that fails does not keep the others from their
    name, and waits for the next one that is put: the product has a name now, so nothing else would ask for it."""
    for ean, entry in list(_scanned_names.items()):
        with runtime.keep_going():
            _scanned_name_put(entry, ean)


def _scanned_name_put(entry: str | None, ean: str) -> None:
    """The entry gets the name of its product, once more when that was named differently while the list was written."""
    while entry is not None:
        name = scanner.text_of(ean)
        now = _list_rename(entry, name) if name else None
        _scanned_names.pop(ean, None)
        entry = now if scanner.text_of(ean) != name else None
        if entry is not None:
            _scanned_names[ean] = entry                   # kept should this fail


def barcode_name(ean, name):
    try:
        ean = scanner.valid_code(ean)
        text = scanner.set_name(ean, name)
    except ValueError as e:
        raise plan.Error(str(e)) from e
    busy = None
    if ha.available():
        with runtime.keep_going():          # the name is remembered anyway
            try:
                if entry := scanner.unnamed_on(open_shopping_list(), ean):
                    _scanned_names[ean] = entry           # kept should this fail
                    with _list_lock():
                        _scanned_name_put(entry, ean)
            except plan.Unavailable as e:
                busy = e
    if busy:
        raise busy                          # the name is kept – the list entry not renamed yet: “try again in a moment”
    return {"ok": True, "text": text, "unknown": scanner.unknown()}


# ---------------------------------------------------------------- planning round on the TV
# The state lives in sensor.fooodie_round; the TV view (dashboard “Meals TV”, via Cast) reacts to it immediately.
ROUND_SENSOR = "sensor.fooodie_round"
TV_DASHBOARD, TV_VIEW = runtime.get("FOOODIE_TV_DASHBOARD", "meals-tv"), runtime.get("FOOODIE_TV_VIEW", "planning")
_round: dict[str, Any] = {"active": False, "start": None, "days": 7, "date": None, "recipe_id": None, "who": None, "state": 0}


def round_send():
    _round["state"] += 1
    if not ha.available():
        return
    with runtime.keep_going():          # then the TV just shows nothing new
        ha.call("/states/" + ROUND_SENSOR, {"state": "active" if _round["active"] else "off",
                                            "attributes": dict(_round, friendly_name="Fooodie Planungsrunde",
                                                               icon="mdi:television-play")})


def round_start(who, start=None, days=None):
    plan.check_who(who)
    if not ha.available():
        raise plan.Error(_('Only possible in the HA app.'))
    cast = runtime.get("FOOODIE_TV_CAST")
    if not cast:
        raise plan.Error(_('No TV set up (app setting tv_cast).'))
    _round.update(active=True, start=_round_date(start), days=plan.days_limit(days or runtime.get("FOOODIE_DAYS", "7")),
                  date=None, recipe_id=None, who=who)
    round_send()
    uom = runtime.get("FOOODIE_TV_ON")
    if uom:
        with runtime.keep_going():          # maybe already on
            ha.call_service("media_player", "turn_on", {"entity_id": uom})
            time.sleep(4)
    with runtime.keep_going() as outcome:
        ha.call_service("cast", "show_lovelace_view", {"entity_id": cast, "dashboard_path": TV_DASHBOARD, "view_path": TV_VIEW})
    if outcome.error is not None:
        raise plan.Error(_('TV could not be started: %s') % outcome.error)
    return dict(_round)


def _round_date(x):
    """A date of the planning round: an ISO date near today, or None. Nothing else reaches HA and every card (F17)."""
    if x in (None, ""):
        return None
    try:
        return plan.iso(plan.date_near(x))
    except (TypeError, ValueError):
        raise plan.Error(_("Invalid date.")) from None


def round_focus(d):
    if not _round["active"]:
        return dict(_round)
    new = {}
    for k in ("date", "start"):
        if k in d:
            new[k] = _round_date(d[k])
    if "recipe_id" in d:
        try:
            new["recipe_id"] = int(d["recipe_id"]) if d["recipe_id"] not in (None, "") else None
        except (TypeError, ValueError, OverflowError):
            raise plan.Error(_('Recipe does not exist.')) from None
    if "days" in d:
        new["days"] = plan.days_limit(d["days"])
    _round.update(new)                    # all checked first: nothing half taken over
    round_send()
    return dict(_round)


def round_end(who):
    plan.check_who(who)
    _round.update(active=False, date=None, recipe_id=None, start=None, days=None)
    round_send()
    cast = runtime.get("FOOODIE_TV_CAST")
    if cast and ha.available():
        with runtime.keep_going():
            ha.call_service("media_player", "turn_off", {"entity_id": cast})   # only ends casting, does not switch the TV off
    return dict(_round)


# ---------------------------------------------------------------- import in the background (one after the other)
UPLOADS = os.path.join(os.path.dirname(runtime.get("FOOODIE_DB", "/data/fooodie.db")), "uploads")
MAX_FILE = 20 * 1024 * 1024


def _decoded(d):
    """One uploaded file's bytes, or b"" if it is empty, broken or larger than MAX_FILE."""
    try:
        raw = base64.b64decode(str(d.get("data") or "").split(",")[-1]) if isinstance(d, dict) else b""
    except ValueError:
        return b""
    return raw if len(raw) <= MAX_FILE else b""


def files_save(files):
    """[{name, data(base64)}] -> paths under /data/uploads (photos/PDFs for the import)."""
    if not isinstance(files, list) or not files:
        return []
    if _uploads_size() > 300 * 1024 * 1024:
        raise plan.Error(_("Many uploaded files are already waiting for import – please try again a bit later."))
    if len(files) > 8:
        raise plan.Error(_('At most 8 photos/PDFs at once.'))
    # every file is checked before anything is written, and a write that fails takes its folder along: files of a
    # rejected upload no longer stay behind for good and fill the 300 MB that blocks all imports (F10). Only one
    # decoded file is held at a time (decoding twice costs a little time, keeping eight would cost memory)
    for d in files:
        if not _decoded(d):
            raise plan.Error(_('File empty or too large (max. 20 MB).'))
    os.makedirs(UPLOADS, exist_ok=True)
    folder = tempfile.mkdtemp(prefix="%d_" % time.time(), dir=UPLOADS)     # a folder of its own: cleanup takes only it
    paths = []
    try:
        for i, d in enumerate(files):
            raw = _decoded(d)
            ending = ".pdf" if raw[:5] == b"%PDF-" else ".jpg"
            path = os.path.join(folder, "%02d%s" % (i, ending))
            pathlib.Path(path).write_bytes(raw)
            paths.append(path)
    except OSError:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    return paths


MARKER = "@@FILES@@"
DRAFT = "@@DRAFT@@"             # a text nothing could read, as the form for own recipes starts with it (JSON)
# an address to import: no control characters (it is written to the log), nothing the database cannot store, not endless
_LINK = re.compile(r"https?://[^\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]{1,8000}\Z")
MARKER_SQL = "substr(text, 1, 9) = '@@FILES@@'"      # SQLite LIKE ignores case – compare exactly


def upload_paths(text):
    """File list behind the internal marker -> only real files in a folder directly below UPLOADS (never ../ or links out)."""
    if not isinstance(text, str) or not text.startswith(MARKER):
        return []
    try:
        paths = json.loads(text[len(MARKER):])
    except ValueError:
        return []
    if not isinstance(paths, list):
        return []
    root = os.path.realpath(UPLOADS)
    bases = {os.path.normpath(UPLOADS), root}      # /config may itself be a link: then the stored path is unresolved
    res = []
    for x in paths:
        if not isinstance(x, str):
            continue
        real = os.path.realpath(x)
        for base in bases:
            try:
                rel = os.path.relpath(os.path.normpath(x), base)
            except ValueError:                     # Windows: another drive
                continue
            # exactly folder/file below the uploads, and no link inside that part (resolved == literal)
            if not rel.startswith("..") and rel.count(os.sep) == 1 and real == os.path.join(root, rel):
                res.append(real)
                break
    return res


def import_trigger(url, who, auto=False, text=None, files=None):
    url = (url or "").strip() or None
    # half an emoji (cut while copying) goes first: the database cannot store it, and a marker could hide behind it
    text = re.sub("[\ud800-\udfff]", "", text or "").strip() or None
    if text and text.lower().startswith(("@@files", "@@draft")):   # internal markers – never from outside
        raise plan.Error(_('Invalid recipe text.'))
    if text:
        most = recipe_text.DATA_LIMIT if recipe_text.is_data(text) else recipe_text.TEXT_LIMIT
        if len(text) > most:
            raise plan.Error(str(read.too_much_text(most)))
        if files:                            # one of them would be left out without a word
            raise plan.Error(_('Please give either a text or photos/PDFs, not both at once.'))
    paths = files_save(files)
    try:
        if paths:
            text = MARKER + json.dumps(paths)
        if not text and not (url and _LINK.match(url)):
            raise plan.Error(_('Please give a link (https://…) or paste the recipe text.'))
        if url and not _LINK.match(url):
            url = None
        jid = db.run("INSERT INTO imports (url, who, status, ts, auto, text) VALUES (?,?,?,?,?,?)",
                    url, who, "waiting", time.time(), 1 if auto else 0, text)
    except BaseException:                    # nobody would ever delete files that no import knows
        if paths:
            shutil.rmtree(os.path.dirname(paths[0]), ignore_errors=True)
        raise
    _import_language[jid] = i18n.language()     # the worker thread shows the progress in the language of the request
    import_queue.put(jid)
    return jid


# Batch import: from the HA script “Import recipes” several links taken over directly, message at the end;
# from the card (review) they wait as previews and are reviewed one by one like a single link
_batch: dict[str, dict[str, Any]] = {}      # batch_id -> {"jobs": [...], "already": [...], "error": [...]}


# links per batch: more blocked the import queue for everyone for days (scan 2026-12-19 F32). A limit per request: a
# household member who sends list after list does so on purpose; this stops the one runaway list
BATCH_MAX = 100
BATCH_ERRORS = 20                        # entries that are no link, listed one by one (the rest as a count)


def batch_import(urls, who, report=True, review=False):
    plan.check_who(who)
    urls = [u.strip() for u in (urls if isinstance(urls, list) else str(urls or "").split()) if str(u).strip()]
    urls = list(dict.fromkeys(urls))          # the same link only once (scan 2026-12-19 F32)
    if not urls:
        raise plan.Error(_("No links given."))
    # links count, other words only from ten times as many on: a text with a few links and many words still imports
    if sum(1 for u in urls if re.match(r"^https?://", u)) > BATCH_MAX:
        raise plan.Error(_('At most %d entries per list.') % BATCH_MAX)
    if len(urls) > 10 * BATCH_MAX:
        raise plan.Error(_('At most %d entries per list.') % (10 * BATCH_MAX))
    s = {"jobs": [], "already": [], "error": [], "report": report}
    for u in urls:
        if not _LINK.match(u):
            s["error"].append(_('%s (not a link)') % net.shortened(u, 200))
            continue
        old = db.one("SELECT title FROM recipes WHERE source=?", u)
        if old:
            s["already"].append(old["title"])
            continue
        s["jobs"].append(import_trigger(u, who, auto=not review))
    s["error_count"] = len(s["error"])      # all of them: the list below may be shortened
    if len(s["error"]) > BATCH_ERRORS:       # a pasted text of many words: a short list, not one line per word
        s["error"][BATCH_ERRORS:] = ["… (+%d)" % (len(s["error"]) - BATCH_ERRORS)]
    sid = secrets.token_hex(6)        # not the time: two batches in the same millisecond would share it
    _batch[sid] = s
    _batch_finished(sid)              # a job may have ended before the batch was known (Codex 24) – or there is none
    return {"batch": sid, "imports": len(s["jobs"]), "jobs": list(s["jobs"]), "already_there": s["already"], "error": s["error"],
            "error_count": s["error_count"]}


def _batch_report(sid):
    s = _batch.pop(sid, None)
    if not s or not s.get("report", True) or not ha.available():
        return
    ok, error = [], [net.md_text(f, 300) for f in s["error"]]
    failed = s.get("error_count", len(error))
    for jid in s["jobs"]:
        j = db.one("SELECT * FROM imports WHERE id=?", jid)
        if j and j["status"] == "done" and j["recipe_id"]:
            r = db.one("SELECT title FROM recipes WHERE id=?", j["recipe_id"])
            ok.append(net.md_text(r["title"] if r else j["url"]))
        elif j:
            # the address as it is (to copy), but as code: never a link (scan 2026-12-19 F21)
            error.append("%s – %s" % (net.md_code(j["url"], 200), net.md_text(j["error"] or _('Error'), 160)))
            failed += 1
    lines = ["- %s" % n for n in ok]
    if s["already"]:
        lines += ["", _('**Already there (skipped):**')] + ["- %s" % net.md_text(n, 200) for n in s["already"]]
    if error:
        lines += ["", _('**Failed:**')] + ["- %s" % f for f in error]
    with runtime.keep_going():
        ha.call_service("persistent_notification", "create", {
            "notification_id": "fooodie_import",
            "title": _('Fooodie: %d recipes imported%s') % (len(ok), (_(', %d errors') % failed) if failed else ""),
            "message": "\n".join(lines) or _("Nothing new.")})


def search_report(title, text):
    if not ha.available():
        return
    with runtime.keep_going():
        ha.call_service("persistent_notification", "create", {"notification_id": "fooodie_search", "title": _notify_text(title), "message": _notify_text(text)})


def _batch_check(jid):
    for sid, s in list(_batch.items()):
        if jid in s["jobs"]:
            _batch_finished(sid)


def _batch_finished(sid):
    """All jobs of the batch ended: report it – once (_batch_report takes the batch out; two at once: one gets it)."""
    s = _batch.get(sid)
    if s is not None and all((db.one("SELECT status FROM imports WHERE id=?", j) or {}).get("status") in ("done", "error")
                             for j in s["jobs"]):
        _batch_report(sid)


def _phones():
    """Setting “notify”: ["Alex Example=mobile_app_alex_phone", …] -> {name: [notify services]}"""
    res: dict[str, list[str]] = {}
    for entry in (runtime.get("FOOODIE_PHONES") or "").split(","):
        if "=" in entry:
            name, call_service = (x.strip() for x in entry.split("=", 1))
            if name and call_service:
                res.setdefault(name, []).append(call_service.replace("notify.", ""))
    return res


def phones():
    """{name: [notify services]} of the setting “notify” (for the timer push, announce.py)."""
    return _phones()


def notify_text(t):
    return _notify_text(t)


def _notify_text(t):
    """HA renders notify texts as a template: recipe titles from the web must never contain {{ }} / {% %} (or HTML)."""
    return str(t or "").translate({ord("{"): "(", ord("}"): ")", ord("<"): "‹", ord(">"): "›"})[:1000]


def message(names, title, text, target="vote"):
    """Phone notification to the given people (setting notify). Tapping opens the voting dashboard
    (dashboard links stay inside the HA app, links to the sidebar do not). -> list of people reached."""
    if not ha.available():
        return []
    phones, reached = _phones(), []
    title, text = _notify_text(title), _notify_text(text)
    for name in names:
        for call_service in phones.get(name, []):
            with runtime.keep_going():
                # the shopping reminder opens what is still missing (“I still have it”), the others the voting cards
                path = POLL_PATH + "?fooodie=missing" if target == "shopping" else POLL_PATH
                ha.call_service("notify", call_service, {"title": title, "message": text,
                                             "data": {"url": path, "clickAction": path, "group": "fooodie",
                                                      "tag": "fooodie-" + target}})
                reached.append(name)
    return sorted(set(reached))


def _setup_done():
    if settings.problem():           # a damaged settings file is no new install
        return True
    r = db.one("SELECT value FROM remembered WHERE who='_system' AND name='setup'")
    if r:
        return json.loads(r["value"])
    # installations from before the setup existed: already in use = done
    return bool(db.one("SELECT 1 FROM recipes LIMIT 1") or runtime.get("FOOODIE_VOTERS"))


class _HaLanguage(TypedDict):
    ts: float
    value: str | None


_ha_language_cache: _HaLanguage = {"ts": 0, "value": None}


def _ha_language():
    """Language of Home Assistant (Settings → System → General)."""
    if time.time() - _ha_language_cache["ts"] > 300:
        _ha_language_cache["value"] = None
        with runtime.keep_going():
            _ha_language_cache["value"] = (ha.call("/config", timeout=10) or {}).get("language") if ha.available() else None
        _ha_language_cache["ts"] = time.time()
    return _ha_language_cache["value"]


def ha_language_forget():
    """Ask Home Assistant again next time (the integration was loaded again)."""
    _ha_language_cache["ts"] = 0


CLASSIFY_MAX = 2000      # names and boxes chosen in the preview of one shopping list
CLASSIFY_TEXT = 10_000   # characters of one of them (it names every meal it stands for)


def _classify(d):
    """What was chosen in the preview, as the request names it (None: no preview); before the list is locked."""
    chosen = d.get("classify")
    if chosen is not None and not (isinstance(chosen, list) and len(chosen) <= CLASSIFY_MAX
                                   and all(isinstance(t, str) and len(t) <= CLASSIFY_TEXT for t in chosen)):
        raise plan.Error(_('Invalid value: %s') % "classify")
    return chosen


def _printer_error(e):
    """printer.Error -> a message people understand (German/English …), the technical detail in brackets."""
    text = {"off": _("The printer does not answer – is it switched on and in the home network?"),
            "format": _("The printer takes no format Fooodie can send (PDF, PWG raster or AirPrint)."),
            "refused": _("The printer refused the print job."),
            "unclear": _("The printer's answer broke off – the page may be printing. Please look at the printer before "
                         "printing again."),
            "address": _("The printer address is not valid or not in the home network.")}.get(getattr(e, "kind", ""))
    return plan.Error((text + " (%s)" % e) if text else _("Printing failed: %s") % e)


def _print(address, title, items, who=None):
    """Print the list on the network printer (setting printer) -> {"ok", "way", "printer"}."""
    try:
        return {"ok": True, "way": printer.print_list(address, title, items, turn=lambda make: _rendered(make, who)),
                "printer": address}
    except printer.Error as e:
        raise _printer_error(e) from e


# printers found by the last search (the address a person picks must be one of them) – searching takes a few seconds
class _Printers(TypedDict):
    ts: float
    printers: list[dict[str, Any]]


_FOUND: _Printers = {"ts": 0.0, "printers": []}
_FIND_LOCK = threading.Lock()
FIND_AGAIN = 60
FIND_WAIT = 30


def _find_printers():
    # never wait for ever on a search that hangs: then the last result (F27)
    if not _FIND_LOCK.acquire(timeout=FIND_WAIT):
        return list(_FOUND["printers"])
    try:
        if time.time() - _FOUND["ts"] > FIND_AGAIN:
            _FOUND["printers"] = printer.find(ha.host_addresses())
            _FOUND["ts"] = time.time()
        return list(_FOUND["printers"])
    finally:
        _FIND_LOCK.release()


_RENDER = runtime.Slots(2, 1)
_LOOK_UPS = runtime.Slots(2, 1)         # products looked up at Open Food Facts for the pantry


def _asking(c):
    """Whose slot a request takes: the person's; all keys without a person share one."""
    return c.safe_who or c.sidebar_id or ""


def _in_turn(slots, make, who, wait=0):
    """make() in a slot of its own; more at once, or a second one of the same person, are turned away – after `wait` seconds
    at most (each holds a shared thread meanwhile)."""
    end = time.monotonic() + wait
    while not slots.acquire(who):
        if time.monotonic() >= end:
            raise plan.Unavailable(_("Too many requests at once – please try again in a moment."))
        time.sleep(0.05)
    try:
        return make()
    finally:
        slots.release(who)


def _rendered(make, who=None):
    """A sheet as PDF or raster pages – at most two at a time, one per person: whoever may only view cannot keep the
    others from printing."""
    return _in_turn(_RENDER, make, who)


def _settings_back(do: Callable[[], None]) -> None:
    """Bring the settings back or start with new ones; what does not work is told to the admin."""
    try:
        do()
    except ValueError as e:
        raise plan.Error(str(e)) from e
    except OSError as e:
        raise plan.Error(_('Could not save the settings: %s') % e) from e


def _way_out(c: Caller) -> str | None:
    """What this person can do while Fooodie is locked or shut for them: “anew” (new settings), “people” (enter them)
    or None."""
    if plan.access(c.sidebar_who) != "none" or not _admin_for_sure(c):
        return None
    return "anew" if settings.problem() == "nothing" else "people"


def _printer_keep(address: str) -> None:
    """Remember this printer. The settings cannot be saved right now (damaged file): it prints all the same."""
    with contextlib.suppress(options.Damaged):
        settings.apply({"printer": address})


def _printer_for(d, admin=False):
    """Which printer prints (recipe and shopping list alike) -> (address, None) or (None, answer for the card).
    The printer of the settings; none set: an administrator's print searches the home network – exactly one found:
    take it and keep it; several: the card shows them (d["printer"] = the picked one, kept); none: a hint with the way
    to the settings. Someone who may only plan neither searches the home network nor changes the setting (F12)."""
    picked = str(d.get("printer") or "").strip()
    saved = (runtime.get("FOOODIE_PRINTER") or "").strip()
    if picked and admin:
        if picked not in [x["address"] for x in _FOUND["printers"]]:
            raise plan.Error(_("Please search for printers again."))
        _printer_keep(picked)
        return picked, None
    if saved:
        return saved, None
    if not admin:
        return None, {"failed": True, "no_printer": True,
                      "error": _("No printer set yet – a Home Assistant administrator chooses one under ⚙ Settings → Shopping → "
                                 "More settings.")}
    found = _find_printers()
    # (one of an earlier search, as this one hangs: shown, but not kept for good unasked)
    if len(found) == 1 and time.time() - _FOUND["ts"] <= FIND_AGAIN:
        _printer_keep(found[0]["address"])
        return found[0]["address"], None
    if not found:
        return None, {"failed": True, "no_printer": True, "error": _("No printer found")}
    return None, {"choose": found}


SHEET_PICTURE = 3 * 1024 * 1024       # bytes: a picture of a sheet as it is stored – the app's own are well below
SHEET_PIXELS = 12_000_000             # … and in pixels
SHEET_PICTURES = 60 * 1024 * 1024     # … and of all pictures of one sheet


def _sheet_picture(raw):
    """A picture as a print sheet takes it: as it is, made smaller when it is large, None when it cannot be. Opened like
    any other picture from outside (read.open_picture): the sheet draws only the formats that are allowed there."""
    try:
        with read.open_picture(raw) as in_:
            large = in_.width * in_.height > SHEET_PIXELS
    except (ValueError, OSError) as e:   # too large to be opened at all, or no picture: the sheet shows none there
        print("print sheet: a picture is left out:", type(e).__name__, flush=True)
        return None
    if not large and len(raw) <= SHEET_PICTURE:
        return raw
    with runtime.keep_going():
        return recipe_import.picture_jpeg(raw)
    return None


def _sheet_pictures(paths):
    """The pictures of a print sheet (None: no picture). Files on the share may be anything: one too large in bytes or
    pixels is made smaller or left out, and past SHEET_PICTURES the sheet goes on without the rest."""
    left, res, dropped = SHEET_PICTURES, [], 0
    for path in paths:
        raw = _picture(path) if path and not dropped else None
        raw = _sheet_picture(raw) if raw else None
        if dropped and path or len(raw or b"") > left:    # (the first one that does not fit ends it)
            raw, dropped = None, dropped + 1
        left -= len(raw or b"")
        res.append(raw)
    if dropped:
        print("print sheet: the pictures are too large together, the last %d are left out" % dropped, flush=True)
    return res


def _recipe_document(rid, servings, who=None):
    """Recipe -> (sheet, printer.Document); the PDF is made once, only when needed. who: see _rendered."""
    r = db.recipe(rid)
    if not r:
        raise plan.Error(_('Recipe does not exist.'))

    def sheet():                          # in a slot, too: its pictures are read and made smaller here
        image, *step_images = _sheet_pictures([_image_path(rid, False) if r.get("image") else None] + [
            _image_path(rid, False, i) if v else None for i, v in enumerate(r.get("step_images") or [])])
        r["allergy"] = preferences.marks_or_unknown(r)
        return recipe_print.sheet(r, servings, image, step_images)
    s = _rendered(sheet, who)
    made = {}

    def pdf():
        if "pdf" not in made:
            made["pdf"] = _rendered(lambda: recipe_print.pdf(s, i18n.language()), who)
        return made["pdf"]
    return s, printer.Document(pdf, lambda dpi: recipe_print.pages(s, dpi), turn=lambda make: _rendered(make, who))


def _pdf_name(title):
    name = re.sub(r"[^\w äöüÄÖÜß-]+", "", title).strip()[:80] or "Fooodie"
    return name + ".pdf"


def open_shopping_entries():
    """The open lines of the shopping list with a key each: [(key, text)]. The key is the line's text (case and spaces
    ignored), not the entry's id: filling or sorting the list writes its entries anew with new ids, and an unchanged
    line must not go into the cart again. A line ticked off is forgotten at the next press or when bought.watch sees it,
    so bought again it is new.
    The same line twice counts twice (numbered)."""
    import retailers
    entity = _items()
    if not entity:
        return []
    if entity == ha.EINKAUFSLISTE:
        r = ha.call_service(ha.EINKAUFSLISTE, "get_items", {"status": "open"}, answer=True)
        r = (r.get("service_response") or r) if isinstance(r, dict) else None
        lines = r.get("items") if isinstance(r, dict) else None
        lines = [ha.external_label(i) for i in lines if isinstance(i, dict)] if isinstance(lines, list) else None
    else:
        r = ha.call_service("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, answer=True)
        found = (r.get("service_response") or {}).get(entity) if isinstance(r, dict) else None
        lines = found.get("items") if isinstance(found, dict) else None
        lines = ha.counted(entity, lines) if isinstance(lines, list) else None
    if lines is None:
        # no list in the answer is not an empty list: the sent marks must not be forgotten (they would be sent again)
        raise ValueError("shopping list: no items in the answer")
    seen: dict[str, int] = {}                  # the same line twice: “milch”, “milch” + line break + “2” (a text never holds a line break) – both go
    out = []
    for text in (t.strip() for t in lines):
        if text:
            key = retailers.line_key(text)
            seen[key] = seen.get(key, 0) + 1
            out.append((key if seen[key] == 1 else f"{key}\n{seen[key]}", text))
    return out


def open_shopping_list():
    entity = _items()
    if not entity:                 # shopping list switched off (option shopping_list empty)
        return []
    if entity == ha.EINKAUFSLISTE:
        return [ha.external_label(item) for item in ha.external_items() if ha.external_label(item)]
    r = ha.call_service("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, answer=True)
    return ha.counted(entity, (r.get("service_response") or {}).get(entity, {}).get("items", []))


def ticked_shopping_list():
    """Texts ticked off on the HA to-do list (it keeps them until it is cleared). The Einkaufsliste integration and no
    list: none – nothing is learned from them."""
    entity = _items()
    if not entity or entity == ha.EINKAUFSLISTE or not ha.available():
        return []
    r = ha.call_service("todo", "get_items", {"entity_id": entity, "status": "completed"}, answer=True)
    found = (r.get("service_response") or {}).get(entity) if isinstance(r, dict) else None
    if not isinstance(found, dict) or not isinstance(found.get("items"), list):
        # no list in the answer is not an empty list: the watch keeps what it knew (else every old tick would be new)
        raise ValueError("shopping list: no ticked items in the answer")
    return [str(e.get("summary") or "") for e in found["items"] if isinstance(e, dict)]


def poll_send(who, start, days, test=False):
    """Send the plan for voting: everyone else gets a phone notification; tapping opens “Fooodie” with the swipe cards."""
    a = plan.poll_create(who, start, days, only=who if test else None)   # test: only you see and get it
    s, e = dt.date.fromisoformat(a["start"]), dt.date.fromisoformat(a["end_date"])
    period = "%d.%d.–%d.%d." % (s.day, s.month, e.day, e.month)
    phones, sent = _phones(), []
    if ha.available():
        for name in plan.voters():
            if (name == who) != bool(test):
                continue
            for call_service in phones.get(name, []):
                with runtime.keep_going():          # one phone not reachable: the others anyway
                    ha.call_service("notify", call_service, {
                        "title": _('🍽 Meal plan to vote on'),
                        "message": _notify_text(_('%s sent the plan for %s (%d dishes). Tap and swipe: 👍 right, 👎 left.')
                                                 % (who.split(" ")[0], period, a["dishes"])),
                        "data": {"url": POLL_PATH, "clickAction": POLL_PATH, "group": "fooodie",
                                 "tag": "fooodie-poll", "push": {"interruption-level": "active"}}})
                    sent.append(name)
    a["notified"] = sorted(set(sent))
    return a


def _stored_source(rid):
    row = db.one("SELECT source FROM recipes WHERE id=?", rid)
    return row["source"] if row else None


def _typed(kind: str, lines: list[Any] | None) -> list[str]:
    """The ingredients or steps (kind) entered by hand. What a recipe cannot keep is refused: cut off without a word, it
    could be the allergen."""
    if kind == "ingredients":
        most, longest = ingredients.LINES_MAX, ingredients.LINE_MAX
        many = _("A recipe can have at most %d ingredients.")
        long = _("This ingredient is too long, at most %d characters fit: %s")
    else:
        most, longest = ingredients.STEPS_MAX, ingredients.STEP_MAX
        many = _("A recipe can have at most %d steps.")
        long = _("This step is too long, at most %d characters fit: %s")
    typed = [str(z).strip() for z in lines or [] if str(z).strip()]
    if len(typed) > most:
        raise plan.Error(many % most)
    for line in typed:
        if (ingredients.kept_length(line) if kind == "ingredients" else len(line)) > longest:
            raise plan.Error(long % (longest, line[:60] + " …"))
    return typed


def _lists_stored(rid: int, sent: dict[str, Any]) -> dict[str, list[Any]]:
    """The ingredients and steps of a recipe that were not sent along: as stored, not as shown (the plain word for a
    brand name can make a line too long to keep)."""
    stored = db.one("SELECT ingredients, steps FROM recipes WHERE id=?", rid) or {}
    return {k: json.loads(stored.get(k) or "[]") for k in ("ingredients", "steps") if k not in sent}


def _recipe_to_save(rid: int, d: dict[str, Any]) -> dict[str, Any]:
    """Inside the transaction that saves d: the recipe as it is stored now. ingredients_seen: the list the person began
    with – if another one is stored by now, theirs does not replace it unseen (the same one, sent twice, may)."""
    now = db.recipe(rid)
    if not now:                             # deleted or discarded meanwhile (another tap or device)
        raise plan.Error(_('Recipe does not exist.'))
    seen = d.get("ingredients_seen")
    if "ingredients" in d and seen is not None \
            and now["ingredients"] not in (seen, db.ingredients_saved(d["ingredients"])):
        raise plan.Error(_("The ingredients were changed in the meantime – your entries are not saved yet."))
    return now


def _comparison_check(rid: int, d: dict[str, Any], before: list[str]) -> None:
    """After saving, in the same transaction: ingredients that replaced a list nobody has seen (an older card does not
    say which one it began with) or was not wanted (compared: false) were not compared with the original."""
    unseen = "ingredients" in d and (d.get("ingredients_seen") is None or d.get("compared") is False)
    if unseen and db.recipe(rid)["ingredients"] != before:
        db.run("UPDATE recipes SET compared_by=NULL, compared_at=NULL WHERE id=?", rid)


def recipe_new(d):
    """Recipe written by hand (family recipe, from memory …) – accepted right away."""
    title = str(d.get("title") or "").strip()
    if not title:
        raise plan.Error("Bitte einen Titel eingeben.")
    numbers = {}
    for k in ("servings", "minutes"):
        try:
            numbers[k] = int(d[k]) if d.get(k) not in (None, "") else None
        except (TypeError, ValueError):
            raise plan.Error(_('%s must be a number.') % k.capitalize()) from None
    lines, steps = _typed("ingredients", d.get("ingredients")), _typed("steps", d.get("steps"))
    if not lines:
        raise plan.Error(_('Please enter at least one ingredient.'))
    source = db.source_stored(d.get("source"))
    rid = db.save_recipe(dict(title=title, ingredients=lines, steps=steps, source=source, status="ok",
                                   origin="self", image=0, **numbers))
    return db.recipe(rid)


_remember_lock = threading.Lock()
_remember_seen: collections.OrderedDict[tuple[str, str, str], int] = collections.OrderedDict()   # the last saves of open pages


def _remember(who, name, value, page, no):
    """Store a setting of the view. page, no: the page that saves and its running number – a save that was held up on its way
    and arrives after a later one of the same page changes nothing (without them, an older card: stored as it comes)."""
    with _remember_lock:
        if isinstance(page, str) and 0 < len(page) <= 40 and isinstance(no, int) and not isinstance(no, bool):
            key = (who, name, page)
            if no < _remember_seen.get(key, no):
                return {"ok": True, "older": True}
            _remember_seen[key] = no
            _remember_seen.move_to_end(key)
            while len(_remember_seen) > 500:
                _remember_seen.popitem(last=False)
        db.run("INSERT OR REPLACE INTO remembered VALUES (?,?,?)", who, name, value)
        return {"ok": True}


def db_state():
    """For admins in the help: how full, where the pictures are."""
    def size(d):
        return sum(os.path.getsize(f) for f in glob.glob(os.path.join(d, "*.jpg"))) // (1024 * 1024) if d and os.path.isdir(d) else 0
    nas = recipe_import.nas_images()
    backup_dir = os.path.join(runtime.get("FOOODIE_NAS") or "", "backup")
    last = sorted(glob.glob(os.path.join(backup_dir, "fooodie-*.db")))
    return {"free_mb": recipe_import.free_mb(os.path.dirname(recipe_import.IMAGES) or "/"),
            "db_mb": round(os.path.getsize(db.PATH) / 1048576, 1) if os.path.exists(db.PATH) else 0,
            "images_vm_mb": size(recipe_import.IMAGES), "images_nas_mb": size(nas),
            "nas": bool(nas), "nas_folder": runtime.get("FOOODIE_NAS") or None, "nas_active": recipe_import.nas_needed(),
            "mode": runtime.get("FOOODIE_NAS_MODE", "if_full"), "from_mb": int(runtime.get("FOOODIE_NAS_FROM_MB") or 1024),
                "last_backup": os.path.basename(last[-1]) if last else None}


LOCKED = ("rewe.de", "edeka.de")     # bot protection: automatic fetches are pointless


def _small_step_images_new():
    """Once (1.17.2): recipes whose step pictures are only thumbnails (narrower than 400 px) are fetched again –
    now the largest version on the page is taken."""
    brand = os.path.join(recipe_import.IMAGES, ".schrittbilder_large")
    if os.path.exists(brand):
        return
    with runtime.keep_going():
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = 40_000_000
        new = set()
        for d in [x for x in (recipe_import.IMAGES, recipe_import.nas_images()) if x]:
            for pf in glob.glob(os.path.join(d, "*_s*.jpg")):
                m = re.match(r"^(\d+)_s\d+\.jpg$", os.path.basename(pf))
                if m and int(m.group(1)) not in new:
                    raw = _picture(pf)             # never through a link planted on the share
                    if raw is None:
                        continue
                    with Image.open(io.BytesIO(raw), formats=("JPEG",)) as in_:
                        if in_.size[0] < 400:
                            new.add(int(m.group(1)))
        for rid in new:
            db.run("UPDATE recipes SET step_images=NULL WHERE id=?", rid)
        if new:
            print(_('Step pictures are fetched again in a larger size for %d recipes') % len(new), flush=True)
        # the local folder may be set to one on the share, too: made and opened without following a link (Copilot on #204)
        recipe_import.make_folder(recipe_import.IMAGES)
        folder = recipe_import.target_folder(recipe_import.IMAGES)
        try:
            recipe_import.write_safely(brand, b"1", folder=folder)
        finally:
            if folder is not None:
                os.close(folder)


def _steps_in_order(before, now):
    """The most steps that are still there in the same order -> for each of `now` its number before, or None. Of two equally
    long ways the one with more whole texts: with "Mix.\\nBake." and "Mix." both, a "Mix." alone is the second one."""
    def goes(i, j):                      # this one with that one, and what follows
        return way[i + 1][j + 1][0] + 1, way[i + 1][j + 1][1] + (before[i] == now[j])
    same = [[now_text in (text, text.split("\n")[0].strip()) for now_text in now] for text in before]
    way = [[(0, 0)] * (len(now) + 1) for _b in range(len(before) + 1)]           # (steps found, of these with the whole text)
    for i in reversed(range(len(before))):
        for j in reversed(range(len(now))):
            way[i][j] = max(way[i + 1][j], way[i][j + 1], goes(i, j) if same[i][j] else (0, 0))
    origin: list[int | None] = [None] * len(now)
    i = j = 0
    while i < len(before) and j < len(now):
        if same[i][j] and way[i][j] == goes(i, j):
            origin[j], i, j = i, i + 1, j + 1
        elif way[i][j] == way[i + 1][j]:  # (this first: of two equal steps the next one, not the last)
            i += 1
        else:
            j += 1
    return origin


def _step_origins(before, now):
    """The steps of a recipe were edited -> for each of them the number it had before, None: a new one. Told by its text (of
    a step in several lines the first will do: the card's editor makes steps of its lines) – first those still in order,
    then the moved ones –, else by its place: reworded between the same neighbours, or in a list of the same length."""
    left: dict[str, list[int]] = {}
    for text in (lambda t: t, lambda t: t.split("\n")[0].strip()):
        for i, t in enumerate(before):
            if i not in left.setdefault(text(t), []):
                left[text(t)].append(i)
    origin = _steps_in_order(before, now)
    for n, t in enumerate(now):
        if origin[n] is None:
            origin[n] = next((i for i in left.get(t, []) if i not in origin), None)
    start = 0
    while start < len(now):
        end = start
        while end < len(now) and origin[end] is None:
            end += 1
        first = (origin[start - 1] or 0) + 1 if start else 0
        last = origin[end] if end < len(now) else len(before)
        between = [i for i in range(first, last or 0) if i not in origin]
        if len(between) == end - start:
            origin[start:end] = between
        start = end + 1
    if len(before) == len(now):
        origin = [i if o is None and i not in origin else o for i, o in enumerate(origin)]
    return origin


def _step_images_follow(rid, before, now, versions):
    """Each step picture goes along with its step (they are kept by the step's number); the picture of a step that is gone
    goes. versions: recipes.step_images as before. -> (the new list, the files to write with their bytes as stored, whether
    they must lie on the VM). Unavailable while the picture of a step that stays cannot be read: it is not gone.
    Inside recipe_import.PICTURES, and before the database is written: nobody waits for the share."""
    has = [o if o is not None and o < len(versions) and versions[o] else None for o in _step_origins(before, now)]
    if all(o is None or o == i for i, o in enumerate(has)):            # none moved
        return [versions[o] if o is not None else None for o in has], [], False
    name = ("%d_s%%d.jpg" % rid).__mod__
    data: dict[int, bytes | None] = {}
    for i in (i for i, v in enumerate(versions) if v):
        data[i] = None
        try:
            data[i] = recipe_import.picture_data(name(i))
        except OSError as e:
            if i in has:                  # (one whose step is gone is not needed)
                raise plan.Unavailable(_("The step pictures cannot be read right now (%s) – nothing was changed, please try again later.")
                                       % e) from e
    lost = [o for o in has if o is not None and data[o] is None]
    nas = bool((runtime.get("FOOODIE_NAS") or "").strip())
    if lost and nas:                      # perhaps just the place of a share that is away, whatever lies in it (as in pictures_take)
        raise plan.Unavailable(_("The picture of step %d was not found – nothing was changed. Is the network folder connected? If the picture "
                                 "is gone for good, remove that step, save, and add it again.") % (lost[0] + 1))
    moved = [(i, data[o]) for i, o in enumerate(has) if o is not None and data[o]]
    v = max(int(time.time()) % 100000, 1 + max(x or 0 for x in versions))        # a new address, also within one second
    follows = [v if any(i == at for at, _d in moved) else None for i in range(len(now))]
    # the share may still have an old one under the number of one that could not be read: the VM is looked at first
    return follows, [(name(i), d) for i, d in moved], nas and None in data.values()


def _imports_busy():
    return not import_queue.empty() or db.one("SELECT 1 FROM imports WHERE status IN ('waiting','running')")


def step_images_once(wait=True):
    """Step pictures for one recipe from its source. -> seconds until the next one (None: go on right away).
    Imports come first: wait=True waits while they run (app thread), wait=False returns 15 instead (integration timer)."""
    r = db.one("""SELECT id, source, steps FROM recipes WHERE step_images IS NULL AND status='ok'
                   AND source LIKE 'http%' ORDER BY id""")
    if not r:
        return 3600
    if any(g in r["source"] for g in LOCKED) or not json.loads(r["steps"] or "[]"):
        db.run("UPDATE recipes SET step_images='[]' WHERE id=?", r["id"])
        return None
    while _imports_busy():
        if not wait:
            return 15
        time.sleep(15)
    steps = json.loads(r["steps"])
    images = []
    with runtime.keep_going():          # anything else: in the log, remembered as done all the same
        try:
            images = recipe_import.step_images_by_page(r["source"], steps)
        except RuntimeError as e:       # page gone/blocked: remember as done
            print(_('Step pictures for recipe %d not fetched: %s') % (r["id"], str(e)[:120]), flush=True)
    images = recipe_import.step_images_small(images)
    with recipe_import.PICTURES:            # deleted or merged while the page loaded: no files for nobody
        still = db.one("SELECT steps FROM recipes WHERE id=?", r["id"])
        if still and still["steps"] != r["steps"]:       # edited meanwhile: these pictures belong to other steps – once more
            return 5
        items = recipe_import.step_images_save(r["id"], images) if still and any(images) else []
        db.run("UPDATE recipes SET step_images=? WHERE id=?", json.dumps(items), r["id"])
    if any(items):
        print(_('Step pictures for recipe %d: %d') % (r["id"], sum(1 for x in items if x)), flush=True)
    return 5


def step_images_catch_up():
    """App thread: in the background, once per recipe, fetch step pictures from the source (see step_images_once)."""
    _small_step_images_new()
    time.sleep(60)
    while True:
        done = False
        with runtime.keep_going():
            n = step_images_once()
            if n:
                time.sleep(n)
            done = True
        if not done:
            time.sleep(300)


HEADINGS_SITE_GAP = 60             # seconds between two pages of the same web site
HEADINGS_TRIES = 3                 # a page that cannot be reached: once a day at most, then never again
_DAY = 24 * 3600


def _headings_only_upper(ingr):
    header = [re.sub(r"[^A-Za-zÄÖÜäöüß]", "", z.lstrip("# ")) for z in ingr if ingredients.is_heading(z)]
    return bool(header) and all(k.isupper() for k in header)


def _headings_next(seen):
    """The next recipe whose headings are still to be fetched and whose web site may be asked again -> (row, seconds to
    wait if there is none right now). seen: {site: last asked}. A page that was away is not asked again for a day, a restart
    included (groups_tried)."""
    now, today, wait = time.monotonic(), time.time(), 3600.0
    rows = db.rows("""SELECT id, source, ingredients, groups_checked, groups_tried FROM recipes
                      WHERE (groups_checked IS NULL OR groups_checked<=1) AND status='ok' AND source LIKE 'http%' ORDER BY id""")
    # by page: several recipes can come from one, and one it was given up for speaks for all
    given_up = {r["source"] for r in rows if (r["groups_checked"] or 0) <= -HEADINGS_TRIES}
    rows = [r for r in rows if r["source"] not in given_up]
    tried: dict[str, float] = {}
    for r in rows:
        tried[r["source"]] = max(tried.get(r["source"], 0), r["groups_tried"] or 0)
    for r in rows:
        site = classify.site_of(r["source"])
        away = max(0, min(_DAY, tried[r["source"]] + _DAY - today))
        due = max(now + away, seen.get(site, now - HEADINGS_SITE_GAP) + HEADINGS_SITE_GAP)
        if due <= now:
            return dict(r, site=site), 0
        wait = min(wait, due - now)
    return None, max(1, wait)


def groups_catch_up():
    """In the background, once per recipe: fetch the subheadings of the ingredients (“For the rösti”) from the source. No AI.
    Only headings are added: every line of the recipe stays as it is stored (groups_insert(same=True) – a line somebody
    changed, added or moved by hand: nothing is added at all), title, steps, amounts and pictures are never written. The
    list as it was stays in ingredients_before (headings_undo). Slowly: one page at a time, a pause per web site.
    Imports come first. Needs the import browser (app only).
    groups_checked: NULL = open, 1 = fetched with 1.17.0, 2 = fetched (spelling as in the page text, not CSS uppercase),
    3 = fetched with list lines behind a box (“▢ 250 ml Rotwein”, WP Recipe Maker) read too, or changed by hand,
    -1, -2, -3 = the page was asked for so many times without an answer (noted before each try, so a restart in the middle
    counts; at -3 it is left alone)."""
    # 1.17.0 took over headings in CSS uppercase (“HEFETEIG”): they stay at 1 and are fetched once more – replaced only by
    # what the page gives, never just removed
    for r in db.rows("SELECT id, ingredients FROM recipes WHERE groups_checked=1"):
        ingr = json.loads(r["ingredients"] or "[]")
        if any(ingredients.is_heading(z) for z in ingr) and not _headings_only_upper(ingr):
            db.run("UPDATE recipes SET groups_checked=3 WHERE id=?", r["id"])
    # lines behind a box were not read before 0.9.3.4: a recipe left without headings is fetched once more
    db.run("""UPDATE recipes SET groups_checked=NULL WHERE groups_checked IN (1, 2) AND ingredients NOT LIKE ?""",
           '%"' + ingredients.ABOUT + '%')
    seen: dict[str, float] = {}
    refused: dict[str, set[str]] = {}         # site -> its pages that wanted no automatic visit, since one was read
    time.sleep(120)
    while True:
        done = False
        with runtime.keep_going():
            r, wait = _headings_next(seen)
            if not r:
                time.sleep(wait)
                continue
            ingr = json.loads(r["ingredients"] or "[]")
            again = r["groups_checked"] in (1, -1, -2) and _headings_only_upper(ingr)          # (-1, -2: its page was away since)
            plain = [z for z in ingr if not ingredients.is_heading(z)] if again else ingr
            if any(g in r["source"] for g in LOCKED) or len(plain) < 4 or any(ingredients.is_heading(z) for z in plain):
                db.run("UPDATE recipes SET groups_checked=3 WHERE id=?", r["id"])
                continue
            while _imports_busy():
                time.sleep(15)
            failed = min(r["groups_checked"] or 0, 0) - 1
            db.run("UPDATE recipes SET groups_checked=?, groups_tried=? WHERE id=? AND groups_checked IS ?",
                   failed, time.time(), r["id"], r["groups_checked"])
            # the pause holds for every recipe of this page: this one may be saved by hand meanwhile and count no more
            db.run("UPDATE recipes SET groups_tried=? WHERE source=?", time.time(), r["source"])
            asked_in_vain = locked = False
            new = plain
            seen[r["site"]] = time.monotonic()
            # anything unforeseen: in the log; tried again like a page that was not reached
            with runtime.keep_going() as outcome:
                try:
                    new = recipe_import.groups_by_page(r["source"], plain)
                    refused.pop(r["site"], None)
                except recipe_import.Locked:         # the page wants no automatic visits: not asked again
                    asked_in_vain, failed = True, -HEADINGS_TRIES
                    # (one page alone may be behind a paywall, or came too soon after another; the second speaks for the site)
                    pages = refused.setdefault(r["site"], set())
                    pages.add(r["source"])
                    locked = len(pages) > 1
                except (RuntimeError, OSError, ValueError, http.client.HTTPException):    # not there right now
                    asked_in_vain = True
            seen[r["site"]] = time.monotonic()       # the pause begins when the page is done
            if asked_in_vain or outcome.error is not None:
                # for every recipe of this page: it is not asked for once more for the next one (saved by hand: its mark stays)
                db.run("""UPDATE recipes SET groups_checked=?, groups_tried=? WHERE source=? AND (groups_checked IS NULL OR groups_checked<=1)""",
                       failed if failed > -HEADINGS_TRIES else 3, time.time(), r["source"])
                if locked:                       # nor any other page of a site that wants no such visits
                    for other in db.rows("SELECT id, source FROM recipes WHERE (groups_checked IS NULL OR groups_checked<=1) AND source LIKE 'http%'"):
                        if classify.site_of(other["source"]) == r["site"]:
                            db.run("UPDATE recipes SET groups_checked=3 WHERE id=?", other["id"])
                time.sleep(5)
                done = True
                continue
            new = [str(z)[:ingredients.LINE_MAX] for z in new]     # a heading of the page as long as a line may be (F8)
            if len(new) > ingredients.LINES_MAX:      # too many with the headings: no line of the recipe may go
                new = plain
            if any(ingredients.is_heading(z) for z in new):
                # only if nothing changed since reading (e.g. being edited right now); the old list is kept with it
                db.run("""UPDATE recipes SET ingredients=?, ingredients_before=ingredients, groups_checked=3
                          WHERE id=? AND ingredients=? AND groups_checked IS ?""",
                      json.dumps(new, ensure_ascii=False), r["id"], r["ingredients"], failed)
                print(_('Headings for recipe %d: %d') % (r["id"], sum(1 for z in new if ingredients.is_heading(z))), flush=True)
            # (saved by hand while the page was loading: that mark stays)
            db.run("UPDATE recipes SET groups_checked=3 WHERE id=? AND groups_checked=?", r["id"], failed)
            db.run("UPDATE recipes SET groups_tried=NULL WHERE source=?", r["source"])
            time.sleep(5)
            done = True
        if not done:
            time.sleep(300)


TEXT_KEPT = 7 * 86400          # seconds the pasted text of a failed import stays


def _orphans_remove():
    """Upload folders that no import names (their import was never stored): gone after an hour – they count for the
    300 MB that block all uploads. An upload just being stored has no import yet, hence the hour."""
    if not os.path.isdir(UPLOADS):
        return
    old = [e for e in os.scandir(UPLOADS) if e.is_dir(follow_symlinks=False) and e.stat().st_mtime < time.time() - 3600]
    if old:
        named = " ".join(j["text"] for j in db.rows("SELECT text FROM imports WHERE " + MARKER_SQL))
        for e in old:
            if e.name not in named:
                shutil.rmtree(e.path, ignore_errors=True)


def _uploads_cleanup():
    """Delete uploaded photos/PDFs as soon as their import is done – the recipe picture is saved by then (F25)."""
    with runtime.keep_going():
        for j in db.rows("SELECT id, text FROM imports WHERE status IN ('done','error') AND " + MARKER_SQL):
            with runtime.keep_going():          # one broken row must not stop the others
                for o in {os.path.dirname(x) for x in upload_paths(j["text"])}:
                    shutil.rmtree(o, ignore_errors=True)
            db.run("UPDATE imports SET text='@@FILES_GONE@@' WHERE id=?", j["id"])
        # pasted text: nobody reads it once the recipe is there; after an error the form for own recipes starts with it
        db.run("UPDATE imports SET text=NULL WHERE text IS NOT NULL AND substr(text, 1, 7)<>'@@FILES' AND "
               "(status='done' OR status='error' AND ts<?)", time.time() - TEXT_KEPT)
        _orphans_remove()


def import_worker():
    """App thread: imports one after the other (queue from import_trigger, plus jobs only in the database)."""
    while True:
        _uploads_cleanup()
        try:
            jid = import_queue.get(timeout=30)
        except queue.Empty:      # jobs that are only in the database
            j = db.one("SELECT id FROM imports WHERE status='waiting' ORDER BY id")
            if not j:
                continue
            jid = j["id"]
        import_run(jid)


def import_next():
    """Integration timer: clean up, then run the oldest waiting import. -> True if there was one."""
    _uploads_cleanup()
    while not _imports_stopping:                 # (stopping: every one would stay waiting, and be asked for again)
        try:
            jid = import_queue.get_nowait()
        except queue.Empty:
            j = db.one("SELECT id FROM imports WHERE status='waiting' ORDER BY id")
            if not j:
                return False
            jid = j["id"]
        if import_run(jid):
            return True
    return False


_IMPORT_HOOKS = (recipe_import.report, ai.on__wait)      # while no import runs
_HOOKS_LOCK = threading.Lock()          # both hooks change as one: an import may outlive a reload beside a newer one
_imports = threading.Condition()        # guards the two below
_imports_running = 0
_imports_stopping = False


def imports_stop():
    """The app is being stopped: no import begins any more. Those waiting go on after the next start."""
    global _imports_stopping
    with _imports:
        _imports_stopping = True


def imports_wait(seconds):
    """Give running imports a moment to finish -> whether none runs any more."""
    with _imports:
        return _imports.wait_for(lambda: not _imports_running, seconds)


def import_run(jid):
    """Run one import job. -> False if it is not (or no longer) waiting, or the app is being stopped."""
    global _imports_running
    with _imports:
        if _imports_stopping:
            return False
        _imports_running += 1
    try:
        return _import_run(jid)
    finally:
        with _imports:
            _imports_running -= 1
            _imports.notify_all()


def _import_run(jid):
    j = db.one("SELECT * FROM imports WHERE id=?", jid)
    if not j or j["status"] not in ("waiting", "running"):
        return False
    i18n.apply(_import_language.pop(jid, None))      # None (e.g. after a restart) = app option
    db.run("UPDATE imports SET status='running' WHERE id=?", jid)
    _state[jid] = (2, _('Starting …'))

    def progress(percent, text):
        _state[jid] = (percent, text)

    owner = threading.get_ident()

    def waiting():
        if threading.get_ident() == owner:       # only this job's wait – not another thread waiting for the AI meanwhile
            _state[jid] = (_state.get(jid, (50, ""))[0], _('Waiting for the AI (currently busy) …'))
    # this job's progress only while it runs: put back afterwards, so a later AI call (classification, the plan) does
    # not write into a job long done (Gemini 3.1)
    with _HOOKS_LOCK:
        recipe_import.report, ai.on__wait = progress, waiting
    error = _('Error')
    with runtime.keep_going() as outcome:      # something unforeseen: in the log with its traceback
        try:
            _import_job(jid, j)
            error = None
        except (RuntimeError, OSError, ValueError, http.client.HTTPException) as e:   # blocked, not found, no recipe, AI or network gone
            if isinstance(e, (recipe_import.Locked, recipe_import.AiEnough)) or (type(e) in (RuntimeError, ai.NoAnswer) and len(str(e)) < 300):
                print("Import %s: %s" % (j.get("url") or "Text/Datei", e), flush=True)      # expected: short, without traceback
            else:
                traceback.print_exc()
            error = str(e)
        finally:
            with _HOOKS_LOCK:
                if recipe_import.report is progress:       # not the hooks of an import that began meanwhile (after a reload)
                    recipe_import.report, ai.on__wait = _IMPORT_HOOKS
    if outcome.error is not None:
        error = str(outcome.error) or error
    if error is not None:
        db.run("UPDATE imports SET status='error', error=? WHERE id=?", error[:500], jid)
        _state.pop(jid, None)
        _batch_check(jid)
        if j["auto"]:
            db.run("UPDATE recipes SET status='import_error', hint=? WHERE source=? AND mealie_slug IS NOT NULL AND status<>'ok'",
                  _('Re-import failed: %s') % error[:200], j["url"])
    return True


def _import_draft(jid):
    """A pasted text nothing could read: the form for own recipes starts with it. Worked out once – it takes seconds
    for a long text – and kept instead of the text. None: files, recipe data or no text."""
    t = (db.one("SELECT substr(text, 1, ?) t FROM imports WHERE id=?", recipe_text.DATA_LIMIT, jid) or {}).get("t") or ""
    if t.startswith(DRAFT):
        try:
            return json.loads(t[len(DRAFT):])
        except ValueError:                   # not readable (cut, damaged): the import is still shown, without a draft
            return None
    if not t or t.startswith("@@FILES") or recipe_text.is_data(t):
        return None
    draft = recipe_text.draft(t)
    db.run("UPDATE imports SET text=? WHERE id=? AND status='error'", DRAFT + json.dumps(draft, ensure_ascii=False), jid)
    return draft


def _import_job(jid, j):
    def preliminary():       # the entry taken over from Mealie that this import replaces
        return db.one("SELECT id, image FROM recipes WHERE mealie_slug IS NOT NULL AND source=? AND status<>'ok'",
                      j["url"]) if j["auto"] else None
    before = preliminary() or {}
    t = j.get("text") or ""
    if t.startswith(MARKER):
        r = recipe_import.off_files(upload_paths(t), j["url"])
    elif t:
        r = recipe_import.off_pasted(t, j["url"])
    else:
        r = recipe_import.import_recipe(j["url"])
    _state[jid] = (95, _('Saving …'))
    step_images = r.get("step_images")
    if step_images is not None:          # made small before the lock: nobody else waits for it when saving
        step_images = recipe_import.step_images_small(step_images)
    target = preliminary()               # (only now: one accepted by hand meanwhile is not replaced)
    # pasted text, a photo or a PDF: its address (if any) is what the text or the bookmarklet says, not a page Fooodie
    # loaded itself – the AI never asks about it together with other recipes (F20)
    data = dict(r, status="ok" if j["auto"] else "preview", origin="pasted" if t else "import")
    data.pop("image", None)              # noted once its files are there
    data["title"] = recipe_import.title_clean(data.get("title"))       # “… | Chefkoch” – new imports only (0.9.2)
    if isinstance(data.get("ingredients"), list):                        # “3 EL rote” + “vegane …” – new imports only
        # only as many lines as a recipe keeps (db.save_recipe) go through the brand rules (scan 2026-12-19 F11)
        lines = [z for z in ingredients.lines_join(data["ingredients"]) if z is not None and str(z).strip()]
        steps = [z for z in data.get("steps") or [] if z is not None and str(z).strip()]
        longest = max((len(str(z).strip()) for z in data["ingredients"]), default=0)          # (cut in lines already)
        shortened = db.too_long(lines, steps) or longest > ingredients.LINE_MAX
        lines = lines[:ingredients.LINES_MAX]
        # brand names out (“Backin” -> “Backpulver”), in the recipe's own language – new imports only
        language = brands.language_of(lines)                          # unsure: product brands stay as they are
        lines = [brands.plain(z, language) for z in lines]
        keep = brands.kept(lines)
        steps = [brands.plain(z, language, prose=True, keep=keep) if isinstance(z, str) else z
                 for z in steps[:ingredients.STEPS_MAX]]
        data.update(ingredients=lines, steps=steps)
        if shortened or db.too_long(lines, steps):          # (other words can make a line longer)
            data["not_read"] = [*(data.get("not_read") or []), "length"]
    with recipe_import.PICTURES:         # “has a picture” and its files as one: merged in between, it would be lost
        old = db.recipe(target["id"]) if target else None        # (deleted or merged meanwhile: a new recipe)
        if old:         # taking over from Mealie: replace the preliminary entry with the fresh data
            data["mealie_slug"] = old["mealie_slug"]
            rid = db.save_recipe(data, old["id"])
        else:
            rid = db.save_recipe(data)
        now = (old or {}).get("image") or 0
        away = old and db.one("SELECT picture_removed p FROM recipes WHERE id=?", rid)["p"]       # deleted by hand: stays away
        if r["image"] and not away and (not old or now == (before.get("image") or 0)):      # one uploaded while the page loaded stays
            with runtime.keep_going():       # (else an earlier picture is still there)
                recipe_import.image_save(rid, r["image"])
                db.run("UPDATE recipes SET image=? WHERE id=?", now + 1, rid)
        if step_images is not None:              # step pictures (also remember “none”, then they are not fetched later)
            db.run("UPDATE recipes SET step_images=? WHERE id=?",
                  json.dumps(recipe_import.step_images_save(rid, step_images)), rid)
    if not (db.one("SELECT classification FROM recipes WHERE id=?", rid) or {}).get("classification"):
        classify.save(rid, classify.estimate(db.recipe(rid)), "rule")     # the AI refines it later
        classify.trigger()
        filters.trigger()
    db.run("UPDATE imports SET status='done', recipe_id=? WHERE id=?", rid, jid)
    _state.pop(jid, None)
    _batch_check(jid)


def _duplicates():
    pairs, whole = preferences.duplicate_search()
    return {"duplicates": pairs} if whole else {"duplicates": pairs, "stopped": True}       # the page says so (F48)


def status_bare(res):
    """The status for someone without access, or without any key: only what the page and the card need to start – no names,
    no round, no counts."""
    return dict(res, voters=[], round={"active": False, "who": None}, recipes=0, without_source=0, preview=0, timers=0, ai=False)


def recipe_short(r):
    # r is a raw recipe row OR a db.recipe() dict (which already carries source_text); in both cases source_text ends up
    # right because setdefault reads short["source"] while it is still the raw value, before source_web reduces it.
    short = {k: r[k] for k in ("id", "title", "source", "source_text", "image", "servings", "minutes", "status", "hint") if k in r}
    if "source" in short:
        short.setdefault("source_text", db.source_stored(short["source"]))   # the raw text, so a non-web source still shows
        short["source"] = db.source_web(short["source"])                     # the link value only (None for a text source)
    return short


# recipe_id -> (ingredients JSON, features) – classifying takes time and only changes with the ingredients
_filter_cache: dict[int, tuple[tuple[object, ...], dict[str, Any]]] = {}


def _filter_features(r):
    """For the filters when adding dishes: meat/fish/vegetarian, side, kind of dish and ingredient names to search for."""
    raw = r.get("ingredients") or "[]"
    key = (raw, r.get("title"), r.get("kind"), r.get("effort"), r.get("cost"), r.get("minutes"), len(r.get("steps") or ""))
    old = _filter_cache.get(r["id"])
    if old and old[0] == key:
        return old[1]
    full = dict(r, ingredients=json.loads(raw), steps=json.loads(r.get("steps") or "[]"))
    e = plan.classification(full)
    names = []
    for z in full["ingredients"]:
        if z and not re.match(r"^\s*##", z):
            names += [z] + [t["name"] for t in ingredients.split(z) if t.get("name")]   # original line + base name (“Champignon”)
    m = {"meat": e["meat"], "side": e["side"], "dish_kind": plan.dish_kind(full),
         "zt": " ".join(dict.fromkeys(n.lower() for n in names))}
    if not r.get("effort") or not r.get("cost") or not r.get("kind"):
        m.update({k: v for k, v in classify.estimate(full).items() if not r.get(k)})
    _filter_cache[r["id"]] = (key, m)
    return m


# the recipes shown on the recipes page: every recipe one can cook from (not previews, not activities) – the status
# values as they are since migrate.py renamed them (Gemini 1.3: the old German ones hid every recipe without a source)
RECIPE_LIST = ",".join(filters.STATUS)


def recipes(search="", status="ok"):
    st = [s for s in (status or "ok").split(",") if s]
    sql = ("SELECT id, title, source, image, servings, minutes, status, hint, created, kind, effort, cost, ingredients, steps "
           "FROM recipes WHERE status IN (%s)" % ",".join("?" * len(st)))
    res = db.rows(sql + " ORDER BY title COLLATE NOCASE", *st)
    cooked = plan.cooked()
    stars = preferences.sections()
    for r in res:
        r["source_text"] = db.source_stored(r["source"])     # kept so a text source (“Omas Kochbuch”) is not shown as “no source”
        r["source"] = db.source_web(r["source"])
        r["stars"] = stars.get(r["id"])
        g = cooked.get(r["id"])
        r["last_used"], r["times"] = (g["last_used"], g["times"]) if g else (None, 0)
        with runtime.keep_going():          # filters are only a help
            r.update(_filter_features(r))
        r.pop("ingredients", None)
        r.pop("steps", None)
    with runtime.keep_going():
        filters.matching(res)
    if search:
        s = search.lower()
        res = [r for r in res if s in r["title"].lower()]
    return res


def _picture(path):
    """A stored picture's bytes, or None. Read with O_NOFOLLOW and a size limit (read_regular): a link swapped in on the
    network share after image_find's check is refused, never followed to /data or /dev/zero (F2)."""
    try:
        return recipe_import.read_picture(path)
    except OSError:
        return None


def _picture_set(rid, raw, asked=None):
    """A recipe's new picture: the files and its version as one -> version. Not for a recipe that is gone meanwhile
    (merged into another, deleted while the AI painted): its files would stay behind for nobody. asked: the version when
    a picture that takes its time was asked for (painted, loaded from a link) – it never replaces one set since (Copilot)."""
    with recipe_import.PICTURES:
        now = _picture_as_asked(rid, asked)
        recipe_import.image_save(rid, raw)
        version = max(int(time.time()), now + 1)        # (two within a second: two versions)
        db.run("UPDATE recipes SET image=?, picture_removed=NULL WHERE id=?", version, rid)
    return version


def _picture_as_asked(rid, asked):
    """The version of a recipe's picture now (0: none) – an error if it is not the one the person saw (asked; None: any)."""
    now = db.one("SELECT image FROM recipes WHERE id=?", rid)
    if not now:
        raise plan.Error(_("Recipe %s does not exist.") % rid)
    if asked is not None and (now["image"] or 0) != asked:
        raise plan.Error(_("The recipe got another picture in the meantime – that one stays."))
    return now["image"] or 0


def _picture_away(rid, asked=None):
    """Take a recipe's picture away (its step pictures stay) – for good: neither a later start nor Mealie adds one again."""
    with recipe_import.PICTURES:
        _picture_as_asked(rid, asked)
        db.run("UPDATE recipes SET image=0, picture_removed=1 WHERE id=?", rid)
        recipe_import.pictures_remove(rid, steps=False)


def _image_path(rid, small, step=None):
    if step is not None:
        return recipe_import.image_find("%d_s%d.jpg" % (int(rid), int(step)))
    return recipe_import.image_find("%d%s.jpg" % (int(rid), "_small" if small else ""))


# ---------------------------------------------------------------- HTTP
# actions on behalf of a person: only if it is certain who that is (sidebar, API key or confirmed device)
PERSONAL = {"/vote", "/rating", "/suggestion", "/suggestion/away", "/plan/ai_day", "/plan/ai", "/plan/manual", "/plan/move",
               "/poll", "/course", "/course/away", "/shopping/home"}


def assist_answer(d, speaker=None, c=None):
    """Voice assistant: answer one recognised sentence (“put the ingredients for Friday on the shopping list” fills it).
    c: the caller – marked voice_changed when a checked run changed something (only then the TV view reloads, F201)."""
    changed: list[str] = []
    def fill(date):
        with _list_lock(plan.Error):            # spoken: “please try again in a moment”
            return shopping_fill(start=date, days=1, days_choice=[date])
    res = assist.answer(d, fill, speaker, changed)
    if c is not None and changed:
        c.voice_changed = True
    return res


def _lead_shown(r):
    """Lead time of a recipe (marinating 3 to 5 days …) and, for its next planned day within two weeks, from when and
    until when it has to begin -> {min, max, what, step, date, start, latest} or None."""
    lead = prep.lead(r.get("steps"), r.get("ingredients"))
    if not lead or not r.get("id"):
        return lead
    today = plan.today()
    for i in range(prep.DAYS_MAX + 1):
        d = today + dt.timedelta(days=i)
        # the main dish of the day, or a course of its menu (a dessert that rests overnight)
        if r["id"] in [plan.winner_recipe(d.isoformat())] + [g["recipe_id"] for g in plan.courses(d.isoformat())]:
            first, latest = prep.start_days(d, lead)
            if latest >= today:            # still to be done (a meal whose preparation is past: no date)
                return {**lead, "date": d.isoformat(), "start": max(first, today).isoformat(), "latest": latest.isoformat()}
    return lead


def _recipe_shown(r, who):
    """A recipe as the card shows it: classification, filters, steps as shown with their ingredients, notes, rating.
    who: only a verified person (Caller.safe_who) – their own stars, never those of a name sent along (F40).
    The edit answer is the same, so a saved recipe looks as it does when opened again."""
    r["classification"] = plan.classification(r)
    with runtime.keep_going():
        r["filter_tags"] = {str(k): v["fits"] for k, v in filters.tags_by(r["id"]).items()}
        r["filter_manual"] = [str(k) for k, v in filters.tags_by(r["id"]).items() if v["source"] == "manual"]
    r["step_ingredients"] = ingredients.step_mapping(r["ingredients"], r["steps"], r["title"])
    r["lead"] = _lead_shown(r)
    r["comments"] = db.rows("SELECT id, who, text, step, ts FROM comments WHERE recipe_id=? ORDER BY ts", r["id"])
    r["rating"] = preferences.rating(r["id"], who)
    # a stored step with a picture or a note stays a step of its own (also a “Tipp:” one): both stay reachable
    keep = db.step_keep(r)
    # long steps are shown split; the stored steps and the editor stay as they are
    r.update(ingredients.view_fields(r["steps"], keep))
    split = len(r["view_steps"]) != len(r["steps"]) or bool(r["view_info"]) or any(r["view_tips"])
    r["view_ingredients"] = (ingredients.step_mapping(r["ingredients"], ingredients.mapped_view(r["steps"], keep), r["title"])
                             if split else r["step_ingredients"])
    # “Marinade from step 2” – a tip is read with its step (two sauces, one of them in a tip: no wrong reference)
    r["view_components"] = ingredients.step_components(r["ingredients"], [" ".join([t, *tp]) for t, tp in
                                                                           zip(r["view_steps"], r["view_tips"], strict=True)])
    r["allergy"] = preferences.marks_or_unknown(r)
    r["compared"] = db.compared(r["id"]) if who else None           # a name: only for people Fooodie knows
    return r


def route(c, method, p, q, d, own=None):
    safe = c.safe_who
    named = d.get("who") or q.get("who")
    who = safe or named
    if method == "POST" and p != "/device" and p not in SYSTEM and not ADMIN_PATH.match(p):
        if not safe or (named and named != safe):
            raise plan.Error(_("This device is not confirmed yet: open “Fooodie” in the sidebar once – then this works here too."))
        d["who"] = who = safe
        if p not in FREE and not TIMER_STOP.match(p):   # timers.py checks who may itself (a kiosk tablet too)
            plan.check_who(safe)
    elif method == "POST" and p in SYSTEM and not safe:
        # filling the list and scanning change family data: an automation sends an API key (header X-Api-Key) – the HA
        # address alone proves nothing, other apps in the host network share it (F21). The voice assistant proves its run.
        if p != "/assist":
            raise plan.Error(_("Only with an API key (header X-Api-Key) or from a confirmed device."))
        d["who"] = who = ""            # only sent along: does not count
    elif method == "POST" and p in SYSTEM and p != "/assist" and not c.api_key:
        # a person (sidebar or confirmed device) fills the list or takes from the pantry like any other change: only
        # who may plan, not who may only view (F21, F29). Automations keep their API key.
        plan.check_who(safe)
    if own:
        res = own(c, method, p, q, d)
        if res is not None:
            return res
    if p == "/assist" and method == "POST":
        # HA voice assistant (automation “Fooodie – voice assistant” via rest_command.fooodie_post): only from HA itself
        if not c.from_ha:
            raise plan.Error(_("Only for the Home Assistant voice assistant."))
        if settings.value("voice_assistant") != "on":
            # switched off (the default): no run of its automation can be real – answered at once, before anything of
            # it is looked up in Home Assistant (its body is already read), as a request that is no real run is answered
            i18n.apply_local(d.get("language"))      # the sentence's language, never a look-up of Home Assistant's
            return {"answer": _("Fooodie only answers its voice assistant – and only people who may use Fooodie.")}
        return assist_answer(d, c=c)
    if p == "/assist/cooking" and method == "POST":    # confirmed device: checked above for every POST
        return assist.ui_cooking(safe, d)
    if p == "/assist/cooking":                         # what was said meanwhile: only to somebody known, not to a key
        if not safe or c.api_key:
            raise plan.Error(_("This device is not confirmed yet: open “Fooodie” in the sidebar once – "
                               "then this works here too."))
        return {"on": settings.value("voice_assistant") == "on", **assist.heard(safe, q.get("since"))}
    if p == "/assist/setup" and method == "POST":
        plan.check_admin(c.sidebar_who or "")
        try:
            return assist.setup(settings.value("voice_assistant") == "on")
        except assist.Error as e:
            raise plan.Error(str(e)) from e
        except (OSError, ValueError, RuntimeError) as e:     # REST call of the app; integration: event loop gone
            raise plan.Error(_("Home Assistant did not accept the automation: %s") % e) from e
    if p == "/assist/state":
        return assist.state()
    if p == "/me":
        return {"who": c.sidebar_who}
    if p == "/about":
        return ha.versions()
    if p == "/news":
        # what's new in this version, in the person's language – shown to admins once after an update
        configure_check(c)
        return news.latest(i18n.language())
    if p in ("", "/status"):
        res = {"ok": True, "language": settings.value("language"), "voters": plan.voters(),
                "access": plan.access(c.sidebar_who) if c.sidebar_who else None, "days": int(runtime.get("FOOODIE_DAYS", "7")),
                "round": dict(_round), "tv": bool(runtime.get("FOOODIE_TV_CAST")), "pantry": runtime.get("FOOODIE_PANTRY") == "true",
                "home_days": bool(settings.value("home_days")),
                    "recipes": db.one("SELECT COUNT(*) n FROM recipes WHERE status='ok'")["n"],
                "without_source": db.one("SELECT COUNT(*) n FROM recipes WHERE status IN ('without_source','import_error')")["n"],
                "preview": db.one("SELECT COUNT(*) n FROM recipes WHERE status='preview'")["n"], "ai_images": image_ai.away() != "off",
                "timers": len(timers.running()), "ai": ai.configured(),
                "settings_damaged": bool(settings.problem()) and may_configure(c),
                "configure": may_configure(c), "setup": may_configure(c) and not _setup_done(),
                "languages": translation.present(), "variant": "integration" if runtime.integration() else "app"}
        return status_bare(res) if res["access"] == "none" else res
    if p == "/plan":
        # own stars only for a verified person (sidebar, API key, confirmed device) – never for a name sent along (F40)
        return plan.overview(d.get("start") or q.get("start"), plan.days_limit(d.get("days") or q.get("days")), safe)
    if p == "/recipes":
        return {"recipes": recipes(d.get("search") or q.get("search", ""), d.get("status") or q.get("status", RECIPE_LIST))}
    # ---- ratings, preferences (allergies, dislikes), duplicate recipes
    if p == "/remember":
        # view settings per person (sorting, view, cooking mode …) – apply on all devices and addresses
        if not safe:                 # only your own (confirmed), never those of another person
            return {}
        if method == "POST":
            name = str(d.get("name") or "")
            w = d.get("value")
            if name == "language" and not (w in (None, "") or isinstance(w, str) and re.match(r"^[a-z]{2,3}$", w)):
                raise plan.Error(_("Unknown language."))
            if name not in REMEMBERABLE or name == "design" and w not in ("ha", "own"):
                raise plan.Error(_('Unknown setting.'))
            value = json.dumps(d.get("value"))
            if len(value) > REMEMBER_MAX:  # stored whole or not at all: a cut-off value made every setting unreadable (Codex 16)
                raise plan.Error(_("Too much to remember – this setting was not saved."))
            return _remember(who, name, value, d.get("page"), d.get("no"))
        res = {}
        for r in db.rows("SELECT name, value FROM remembered WHERE who=?", who):
            try:
                res[r["name"]] = json.loads(r["value"])
            except ValueError:         # cut off by an older version: left out, the other settings stay readable
                continue
        return res
    if p == "/activities":
        # leftovers, eating out …: everyone may read, only admins in the sidebar may change
        if method == "POST":
            configure_check(c)
            try:
                return activities.save(d.get("activities"), d.get("revision"))
            except ValueError as e:
                raise plan.Error(str(e)) from e
        return activities.listing()
    if p == "/sides":
        if method == "POST":
            configure_check(c)
            try:
                return sides.save(d.get("sides"), d.get("revision"))
            except ValueError as e:
                raise plan.Error(str(e)) from e
        return sides.listing()
    if p == "/setup":
        # first start: guided setup (people, AI, shopping list, recipes, storage) – HA admins only
        configure_check(c)
        if method == "POST":
            db.run("INSERT OR REPLACE INTO remembered VALUES ('_system', 'setup', ?)", json.dumps(bool(d.get("done", True))))
        return {"done": _setup_done(), "people": ha_users.people(), "me": c.sidebar_who,
                "admins_ha": ha_users.admins(), "nobody": settings.nobody(),
                "close_again": settings.close_again(), "allergies_unlisted": plan.allergies_unlisted()}
    if p == "/ai/models":
        # models of an Ollama server for the provider list (address typed in by an admin)
        configure_check(c)
        url = str(q.get("url") or d.get("url") or "")
        if not re.match(r"^https?://", url):
            raise plan.Error(_("Please enter an address starting with http:// or https://"))
        import providers
        return {"models": providers.models(url)}
    if p == "/ai/test" and method == "POST":
        configure_check(c)
        try:
            answer, source = ai.question_json('Answer ONLY with the JSON object {"ok": true}.', urgent=True)
        except RuntimeError as e:          # no AI reachable
            return {"ok": False, "error": str(e)[:300]}
        return {"ok": bool(isinstance(answer, dict) and answer.get("ok")), "source": source}
    if p == "/languages":
        return {"present": translation.present(), "ha": _ha_language(), "names": translation.NAMES,
                "bundled": [c for c in translation.present() if translation.bundled(c)]}
    m = re.match(r"^/language/([a-z]{2,3})(?:/(\w+))?$", p)
    if m:
        code, act = m.group(1), m.group(2)
        if not act:
            return {"code": code, "texts": translation.texts(code)}
        configure_check(c)
        try:
            if act == "translate" and method == "POST":
                return translation.launch(code, d.get("texts"), new=bool(d.get("new")), only_hints=bool(d.get("only_hints")))
            if act == "change" and method == "POST":
                return translation.edit(code, d.get("changes"))
            if act == "items":
                return translation.items(code)
            if act == "state":
                return translation.state(code)
            if act == "check":
                return {"hints": translation.check(code)}
        except translation.NotStarted:         # “busy”, not an error of the app
            raise plan.Unavailable(_("Too many requests at once – please try again in a moment.")) from None
        except ValueError as e:
            raise plan.Error(str(e)) from e
        return None
    if p == "/course" and method == "POST":
        # menu: starter, side, dessert for the day's dish (recipe or free text)
        with _plan_lock():
            return plan.course_add(d.get("date"), d.get("kind"), who, d.get("recipe_id"), d.get("text"))
    if p == "/course/away" and method == "POST":
        with _plan_lock():
            return plan.course_remove(d.get("id"), who)
    if p == "/recipes/classification" and method == "POST":
        # correct kind (main dish/cake …), effort, cost by hand – the AI then leaves it alone
        plan.check_who(who)
        try:
            rid = int(d.get("id") or 0)
            _placeholder(c, db.one("SELECT status FROM recipes WHERE id=?", rid))
            return classify.by_manual(rid, {k: d.get(k) for k in ("kind", "effort", "cost")})
        except ValueError as e:
            raise plan.Error(str(e)) from e
    if p == "/rating" and method == "POST":
        plan.check_who(who)
        try:
            # a real day (one form, so one row per person, dish and day) of a recipe that exists: not any text (F15);
            # no lower bound: an old rating can still be changed or taken back
            day = dt.date.fromisoformat(str(d.get("date") or dt.date.today().isoformat()))
            if (day - plan.today()).days > RATING_AHEAD:
                raise plan.Error(_('Date is too far away.'))
            rid = int(d["recipe_id"])
            with db.transaction():      # check and rating as one: a recipe deleted meanwhile leaves no rating behind
                if not db.one("SELECT 1 FROM recipes WHERE id=?", rid):
                    raise plan.Error(_('Recipe does not exist.'))
                return preferences.rate(rid, who, plan.iso(day), d.get("stars") or 0)
        except ValueError as e:
            raise plan.Error(str(e)) from e
    if p.startswith("/preferences"):
        if not c.safe_who:
            raise plan.Error(_("Allergies and preferences only in the Fooodie sidebar (that's where we know for sure who you are)."))
        try:
            if p == "/preferences" and method == "POST":
                preferences.enter(c.safe_who, d.get("kind"), d.get("value"))
            elif p == "/preferences/away" and method == "POST":
                preferences.delete(c.safe_who, d.get("id"), unreadable=d.get("unreadable") is True)
        except ValueError as e:
            raise plan.Error(str(e)) from e
        except OSError as e:           # key or an old entry not readable right now: nothing saved, nothing twice
            raise plan.Unavailable(_("Allergies cannot be saved right now (storage not readable) – please try again in a moment.")) from e
        return preferences.listing(c.safe_who)
    if p.startswith("/duplicates"):
        plan.check_admin(c.sidebar_who or "")
        if p == "/duplicates/together" and method == "POST":
            keep, away = int(d["keep"]), int(d["away"])
            with recipe_import.PICTURES:       # deciding, copying and the new version as one: no upload, move or delete in between
                a, b = db.recipe(keep), db.recipe(away)
                try:
                    taken = bool(a and b and keep != away and b["image"] and not a["image"]) and recipe_import.pictures_take(away, keep)
                except recipe_import.PictureMissing as e:
                    raise plan.Unavailable(_("The picture of the other recipe was not found – nothing was merged. Is the network folder "
                                             "connected? If the picture is gone for good, give that recipe a new one first.")) from e
                except OSError as e:           # nothing merged yet: it can be tried again (Copilot)
                    raise plan.Unavailable(_("The picture cannot be taken over right now (storage not readable) – nothing was merged, "
                                             "please try again in a moment.")) from e
                try:
                    # not while a list is written: its notes would point at the deleted recipe, the meal be added again (CodeRabbit
                    # on #202). Locked here only: copying on a slow share must not hold up the list. Nothing that holds the
                    # list lock may want PICTURES (always in this order)
                    with i18n.temporarily(i18n.language()), _plan_lock(), db.transaction():
                        preferences.merge(keep, away)
                        if taken:
                            db.run("UPDATE recipes SET image=?, picture_removed=NULL WHERE id=?", int(time.time()) % 100000, keep)
                except BaseException as e:
                    if taken:
                        recipe_import.pictures_remove(keep, steps=False)
                    if isinstance(e, ValueError):
                        raise plan.Error(str(e)) from e
                    raise
                recipe_import.pictures_remove(away)
            return {"ok": True, **_duplicates()}
        return _duplicates()
    if p == "/mealie":
        # switch from Mealie: admins in the sidebar only (the Mealie address is in the home network)
        configure_check(c)
        if method == "POST":
            try:
                return mealie.launch(d.get("url"), d.get("token"), c.sidebar_who)
            except ValueError as e:
                raise plan.Error(str(e)) from e
        return dict(mealie.state, ha_integration=bool(mealie.ha_integration()))
    if p == "/settings":
        configure_check(c)
        if method == "POST":
            try:
                res = settings.apply(d.get("values") or {})
                if any(key in (d.get("values") or {}) for key in options.PEOPLE):
                    res["allergies_unlisted"] = plan.allergies_unlisted()
                if "voice_assistant" in (d.get("values") or {}):
                    # voice assistant on/off: create or remove the automation in HA right away
                    try:
                        res["voice_assistant"] = assist.setup(settings.value("voice_assistant") == "on")
                    except (OSError, ValueError, RuntimeError) as e:     # REST call of the app; integration: event loop gone
                        res["voice_assistant"] = {"message": _("Home Assistant did not accept the automation: %s") % e}
                return res
            except (ValueError, KeyError) as e:
                raise plan.Error(str(e)) from e
            except OSError as e:          # Supervisor not reachable
                raise plan.Error(_('Could not save the settings: %s') % e) from e
        return {**settings.form(), "allergies_unlisted": plan.allergies_unlisted()}
    if p == "/settings/restore" and method == "POST":
        configure_check(c)
        _settings_back(settings.restore)
        return settings.form()
    if p == "/settings/anew":
        if method == "POST":
            if not _admin_for_sure(c):
                raise plan.Error(_("Only Home Assistant administrators may change Fooodie's settings."))
            _settings_back(settings.anew)
        return {"next": _way_out(c)}
    if p == "/reminders/test" and method == "POST":
        plan.check_admin(c.sidebar_who or "")
        today = dt.date.today()
        return {"pending": reminders.open_poll(), "thaw": reminders.thaw(today + dt.timedelta(days=1)),
                "shopping": reminders.missing_shopping(today, open_shopping_list() if ha.available() else []),
                "days": [x.isoformat() for x in reminders.to_to_check_days(today)]}
    if p == "/db":
        plan.check_admin(c.safe_who or "")
        return db_state()
    if p == "/recipe/new" and method == "POST":
        plan.check_who(who)
        return recipe_new(d)
    m = re.match(r"^/recipe/(\d+)(?:/(\w+))?$", p)
    if m:
        rid, act = int(m.group(1)), m.group(2)
        r = db.recipe(rid)
        if not r:
            raise plan.Error(_('Recipe does not exist.'))
        if not act:
            return _recipe_shown(r, safe)
        if act == "pdf" and method == "GET":         # “Save as PDF”: the sheet of the print button as a file (base64 in JSON)
            s, doc = _recipe_document(rid, q.get("servings"), _asking(c))
            return {"name": _pdf_name(s["title"]), "pdf": base64.b64encode(doc.pdf()).decode()}
        if act == "print" and method == "POST":      # print on the network printer (the HA app on iPhone/iPad cannot print a page)
            plan.check_who(who)
            address, answer = _printer_for(d, may_configure(c))
            if answer:
                return answer
            s, doc = _recipe_document(rid, d.get("servings"), _asking(c))
            try:
                return {"ok": True, "way": printer.send(address, doc), "printer": address}
            except printer.Error as e:
                raise _printer_error(e) from e
        if act == "comment" and method == "POST":
            plan.check_who(who)
            text = (d.get("text") or "").strip()
            if not text:
                raise plan.Error(_('The note is empty.'))
            step = d.get("step")
            step = int(step) if step is not None else None
            with db.transaction():                  # count and insert as one: two notes at once cannot pass the limit
                if db.one("SELECT COUNT(*) n FROM comments WHERE recipe_id=?", rid)["n"] >= COMMENTS_MAX:
                    raise plan.Error(_("At most %d notes per recipe.") % COMMENTS_MAX)     # every view loads them all (F35)
                ai_id = db.run("INSERT INTO comments (recipe_id, who, text, step, ts) VALUES (?,?,?,?,?)",
                               rid, who, text[:2000], step, time.time())
            return {"id": ai_id}
        if act == "comment_away" and method == "POST":
            plan.check_who(who)
            k = db.one("SELECT * FROM comments WHERE id=? AND recipe_id=?", int(d.get("id") or 0), rid)
            if not k or (k["who"] != who and not plan.is_admin(who)):       # admins clean up any note (F35)
                raise plan.Error(_('Only your own notes can be deleted.'))
            db.run("DELETE FROM comments WHERE id=?", k["id"])
            return {"ok": True}
        if method != "POST":      # actions change something – never via GET (prefetching, link previews, fooodie_get …)
            raise plan.Error(_('Only via POST.'))
        plan.check_who(who)
        if act != "translate":
            _placeholder(c, r)
        if act == "accept":
            with db.transaction():             # read and saved as one: nothing saved elsewhere meanwhile is lost
                r = _recipe_to_save(rid, d)
                before = r["ingredients"]
                r.update({k: _typed(k, d[k]) if k in ("ingredients", "steps") else d[k]
                          for k in ("title", "ingredients", "steps", "servings") if k in d})
                r.update(_lists_stored(rid, d))
                r.update(status="ok", hint=None, source=_stored_source(rid))      # the source stays exactly as it is
                r.pop("image", None)           # nor is the picture saved back
                db.save_recipe(r, rid)
                _comparison_check(rid, d, before)
                return recipe_short(db.recipe(rid))
        if act in ("discard", "delete"):
            with recipe_import.PICTURES:      # recipe and files as one: not while it is merged or gets a picture (Copilot)
                if act == "discard":
                    # check and delete in one statement: a recipe accepted a moment ago (another tap or device) is not lost
                    with db.transaction():  # and nothing of it left behind: a reused id never inherits it (scan 2026-12-19 F24)
                        if not db.changed("DELETE FROM recipes WHERE id=? AND status='preview'", rid):
                            raise plan.Error(_('Only freshly imported recipes (preview) can be discarded.'))
                        for t in ("ratings", "comments", "shopped", "courses"):
                            db.run("DELETE FROM %s WHERE recipe_id=?" % t, rid)
                else:
                    # delete for good: admins only; not while it is in the plan today or later
                    plan.check_admin(who)
                    with db.transaction():   # check and delete as one: a course added meanwhile is never deleted with it
                        planned = db.one("SELECT date FROM suggestions WHERE recipe_id=? AND date>=? UNION SELECT date FROM "
                                         "courses WHERE recipe_id=? AND date>=? ORDER BY date LIMIT 1",
                                         rid, str(plan.today()), rid, str(plan.today()))
                        if planned:          # a course of a menu, too (scan 2026-12-19 F24)
                            raise plan.Error(_('Still in the plan (%s) – replace it there first, then delete.') % planned["date"])
                        for t in ("ratings", "comments", "shopped", "courses"):
                            db.run("DELETE FROM %s WHERE recipe_id=?" % t, rid)
                        db.run("DELETE FROM recipes WHERE id=?", rid)
                recipe_import.pictures_remove(rid)
            return {"ok": True}
        if act == "compared":                 # compared with the original: the ingredients are complete
            if not db.compared_now(rid, who, d.get("ingredients")):        # only the list this person has seen
                raise plan.Error(_("The recipe was changed in the meantime – please compare it again."))
            fresh = db.recipe(rid)
            if not fresh:                       # deleted in this moment
                raise plan.Error(_('Recipe does not exist.'))
            return _recipe_shown(fresh, safe)
        if act == "headings_undo":            # the ingredients as they were before the headings were fetched
            if not db.headings_undo(rid):
                raise plan.Error(_('The ingredients were changed since – nothing to undo.'))
            return _recipe_shown(db.recipe(rid), safe)
        if act == "edit" and method == "POST":
            # correct a recipe afterwards – the status (e.g. preview) stays as it is
            if "title" in d and not str(d["title"]).strip():
                raise plan.Error(_('The title must not be empty.'))
            shown = list(r["ingredients"])
            if "title" in d:
                r["title"] = str(d["title"]).strip()
            r["source"] = db.source_stored(d["source"]) if "source" in d else _stored_source(rid)   # as typed, or keep; refuse nothing
            for k in ("servings", "minutes"):
                if k in d:
                    try:
                        r[k] = int(d[k]) if d[k] not in (None, "") else None
                    except (TypeError, ValueError):
                        raise plan.Error(_('%s must be a number.') % k.capitalize()) from None
            for k in ("ingredients", "steps"):
                if k in d:
                    r[k] = _typed(k, d[k])
            r.pop("image", None)               # not saved back: a picture may have been set since it was read
            with recipe_import.PICTURES:
                before = db.recipe(rid) or r       # (read again: edited by someone else meanwhile, its pictures moved)
                images = before.get("step_images") or []
                versions, files, here = images, [], False
                if "steps" in d and any(images):
                    versions, files, here = _step_images_follow(
                        rid, before["steps"],
                        db.text_list(r["steps"], ingredients.STEPS_MAX, ingredients.STEP_MAX), images)
                # as one: an undo in between would take the headings just written away; not saved, whatever it was: the
                # pictures as before, too
                with recipe_import.stored_with(files, here) if files else contextlib.nullcontext(), db.transaction():
                    replaced = _recipe_to_save(rid, d)["ingredients"]
                    r.update(_lists_stored(rid, d))
                    db.save_recipe(r, rid)
                    _comparison_check(rid, d, replaced)
                    if versions != images:
                        db.run("UPDATE recipes SET step_images=? WHERE id=?", json.dumps(versions), rid)
                    if "ingredients" in d:   # written by hand: headings are never fetched for it (again)
                        db.run("UPDATE recipes SET groups_checked=3 WHERE id=?", rid)
                    saved = db.recipe(rid)
                    if saved["ingredients"] != shown:  # lines or headings of their own: an undo would take those away
                        db.run("UPDATE recipes SET ingredients_before=NULL WHERE id=?", rid)
                        saved["headings_undo"] = False
            try:
                return _recipe_shown(saved, safe)
            except sqlite3.Error:            # saved already: the plain recipe, not an error that invites a second save
                # marked: without its notes and the rest of the view – the card must not keep it as the full recipe
                return dict(saved, view_incomplete=True, allergy={"unknown": True, "read_partly": saved["read_partly"]})
        if act == "image" and method == "POST":
            # set a picture afterwards: uploaded file (base64) or picture link. “image” becomes the version number,
            # so that browsers load the new picture instead of the old one from their cache.
            if d.get("data"):
                raw = base64.b64decode(str(d["data"]).split(",")[-1])
            elif d.get("url"):
                if not re.match(r"^https?://", d["url"].strip()):
                    raise plan.Error(_('Please give an image link (https://…).'))
                raw = recipe_import.image_load(d["url"].strip())
                if not raw:
                    raise plan.Error(_('The image link could not be loaded (the site probably blocks it). Save the image in your browser and '
                                       'upload it as a file.'))
            else:
                raise plan.Error(_('No image given.'))
            if len(raw) > MAX_FILE:
                raise plan.Error(_('Image too large (max. 20 MB).'))
            saved = False
            with runtime.keep_going() as outcome:
                # a proposal of the AI says which picture it was made for: one set since stays
                version = _picture_set(rid, raw, d.get("asked") if d.get("data") else r["image"] or 0)
                saved = True
            if isinstance(outcome.error, (plan.Error, sqlite3.Error)):      # not the picture's fault
                raise outcome.error
            # the system's own error has a number; those of the picture library about a broken picture have none
            if isinstance(outcome.error, OSError) and outcome.error.errno is not None:
                raise plan.Unavailable(_('The picture could not be stored (storage full or not reachable) – please try again later.')) \
                    from outcome.error
            if not saved:
                raise plan.Error(_('That is not an image the app can read (JPEG, PNG, WebP …).'))
            return {"image": version}
        if act == "image_remove" and method == "POST":
            _picture_away(rid, d.get("asked"))
            return {"image": 0}
        if act == "ai_image" and method == "POST":
            # ✨ AI picture on request (mainly for recipes written by hand). preview: only shown, nothing is stored – the
            # picture there stays until this one is taken over (sent back as a picture of one's own)
            plan.check_who(who)
            asked = _picture_as_asked(rid, d.get("asked"))       # before painting: a picture may cost something
            failure, saved = None, False
            with runtime.keep_going() as outcome:
                try:
                    raw, whence = image_ai.generate(r, d.get("wish"))
                    if d.get("preview"):
                        proposal = "data:image/jpeg;base64," + base64.b64encode(recipe_import.picture_jpeg(raw)).decode()
                    else:
                        version = _picture_set(rid, raw, asked)
                    saved = True
                except image_ai.Error as e:
                    failure = e
            if failure:
                raise plan.Error(str(failure)) from failure
            if isinstance(outcome.error, (plan.Error, sqlite3.Error)):      # not the picture's fault
                raise outcome.error
            if not saved:
                raise plan.Error(_("The AI image could not be saved."))
            return {"preview": proposal, "away": whence} if d.get("preview") else {"image": version, "away": whence}
        if act == "translate":
            # only translate and return – it is saved in the editor
            try:
                return recipe_translate.translate(r, d.get("target"))
            except recipe_translate.Error as e:
                raise plan.Error(str(e)) from e
        if act == "new_import":
            if not r.get("source"):      # r["source"] is the web value only; a text source cannot be re-imported
                raise plan.Error(_('This recipe has no web address to import from again.'))
            return {"job": import_trigger(r["source"], who)}
        return None
    m = re.match(r"^/image64/(\d+)(?:_s(\d+))?$", p)
    if m:
        b = _picture(_image_path(m.group(1), m.group(2) is None, m.group(2)))
        return {"image": "data:image/jpeg;base64," + base64.b64encode(b).decode() if b is not None else None}
    if p == "/import/batch" and method == "POST":
        return batch_import(d.get("urls"), who, report=d.get("report", True) is not False, review=d.get("review") is True)
    if p == "/import" and method == "POST":
        plan.check_who(who)
        u = (d.get("url") or "").strip()
        if u and not (d.get("text") or "").strip() and not d.get("files") and not d.get("anyway"):
            old = db.one("SELECT id, title FROM recipes WHERE source=? AND status NOT IN ('import_error','preview')",
                         u)      # same link already there: do not create it twice
            if old:
                return {"already_there": old}
        return {"job": import_trigger(d.get("url"), who, text=d.get("text"), files=d.get("files"))}
    if p == "/import" and method == "GET":
        # overview of the last imports (also running ones) – for troubleshooting without a job number
        plan.check_admin(c.safe_who or "")          # a diagnostic, like /db: admins only (sidebar or API key)
        items = db.rows("SELECT id, url, who, status, recipe_id, error, ts, auto FROM imports ORDER BY id DESC LIMIT 20")
        for j in items:
            j["progress"], j["step"] = _state.get(j["id"], (100, "") if j["status"] in ("done", "error") else (0, _('Waiting …')))
        return {"imports": items, "running": [j["id"] for j in items if j["status"] not in ("done", "error")]}
    m = re.match(r"^/import/(\d+)$", p)
    if m:
        j = db.one("SELECT id, url, who, status, recipe_id, error, ts, auto FROM imports WHERE id=?", int(m.group(1)))
        if j and not (c.safe_who and j["who"] == c.safe_who) and not plan.is_admin(c.safe_who or ""):
            j = None                                # someone else's import (job numbers count up): as if there were none
        if j:
            draft = _import_draft(j["id"]) if j["status"] == "error" else None
            if draft:
                j["draft"] = draft
            j["progress"], j["step"] = _state.get(j["id"], (100, "") if j["status"] in ("done", "error") else (0, _('Waiting …')))
        if j and j["recipe_id"]:
            recipe = db.recipe(j["recipe_id"])
            j["recipe"] = recipe and _recipe_shown(recipe, safe)      # the preview has the allergy marks, too
        return j or {"status": "unknown"}
    if p == "/suggestion" and method == "POST":
        if d.get("change"):
            return {"id": plan.change(d["date"], int(d["recipe_id"]), who, d.get("note"))}
        return {"id": plan.suggest(d["date"], int(d["recipe_id"]), who)}
    if p == "/plan/move" and method == "POST":
        with _plan_lock():             # not while a list is written: its notes of the days would be stored under the old day
            plan.move(d.get("author"), d.get("after"), who)
        return {"ok": True}
    if p == "/poll":
        if method == "POST":
            return poll_send(who, d.get("start"), d.get("days"), test=bool(d.get("test")))
        return plan.open_cards(who)
    if p == "/suggestion/fixed" and method == "POST":
        return plan.fix(int(d["id"]), who, d.get("fixed", True) is not False)
    if p == "/day/empty" and method == "POST":
        with _plan_lock():
            return plan.day_empty(d.get("date"), who)
    if p == "/plan/for_all" and method == "POST":
        with _plan_lock():             # as for moving: not while days change places
            return plan.for_all_approve(int(d["plan_id"]), who)
    if p == "/suggestion/delete" and method == "POST":
        if not d.get("id"):
            raise plan.Error(_('Please give the suggestion.'))
        with _plan_lock():
            return plan.suggestion_delete(int(d["id"]), who)
    if p == "/suggestion/away" and method == "POST":
        plan.withdraw(int(d["id"]), who)
        return {"ok": True}
    if p == "/vote" and method == "POST":
        plan.vote(int(d["suggestion_id"]), who, d.get("value"))
        return {"ok": True, "day": plan.day(db.one("SELECT date FROM suggestions WHERE id=?", int(d["suggestion_id"]))["date"])}
    if p == "/plan/manual" and method == "POST":
        return plan.manual_plan(who, d.get("days") or {})
    if p == "/plan/ai" and method == "POST":
        # (each one reads and compares all recipes)
        return _in_turn(_AI_PLANS, lambda: plan.ai_plan(who, d.get("start"), plan.days_limit(d.get("days"))), _asking(c), FILL_WAIT)
    if p == "/plan/ai_day" and method == "POST":
        if not d.get("date"):
            raise plan.Error(_('Please give a day.'))
        return _in_turn(_AI_PLANS, lambda: plan.ai_day(who, d["date"], (d.get("reason") or "").strip() or None, fixed=bool(d.get("fixed"))),
                        _asking(c), FILL_WAIT)
    if p == "/filter":
        if method == "GET":
            return filters.items()
        if not c.sidebar_who:
            raise plan.Error(_('Filters can only be changed in the Fooodie sidebar.'))
        plan.check_admin(c.sidebar_who)
        try:
            if d.get("delete"):
                filters.delete(d["delete"])
            elif d.get("move"):
                filters.move(d["move"], d.get("direction", 1))
            else:
                filters.save(d)
        except (filters.Error, ValueError, TypeError) as e:
            raise plan.Error(str(e)) from e
        return filters.items()
    if p == "/filter/mapping" and method == "POST":
        plan.check_admin(c.sidebar_who or "")
        try:
            filters.mapping_set(int(d["recipe_id"]), int(d["filter_id"]), d.get("fits"))
        except (filters.Error, KeyError, ValueError, TypeError) as e:
            raise plan.Error(str(e) if isinstance(e, filters.Error) else _('Give a recipe and a filter.')) from e
        return {"ok": True, "tags": {str(k): v["fits"] for k, v in filters.tags_by(int(d["recipe_id"])).items()}}
    if p == "/learning":
        plan.check_admin(c.safe_who or "")
        return learning.overview()
    if p == "/plan/approve" and method == "POST":
        return plan.approve(int(d["plan_id"]), who)
    if p == "/shopping/fill" and method == "POST":
        tw, chosen = _days_choice(d), _classify(d)
        # impatient taps (or a script started twice): one fill at a time, the same request within FILL_REPEAT
        # seconds gets the answer of the first instead of filling again
        sig = json.dumps([bool(d.get("only_sort")), d.get("days"), d.get("start"), chosen, tw, bool(d.get("new"))],
                         sort_keys=True, default=str)
        # wait a little for a fill that runs, never for ever: in the integration a waiting request holds one of Home
        # Assistant's shared threads (F29)
        with _list_lock():
            t, last_sig, last = _FILL_LAST
            if last_sig == sig and time.time() - t < FILL_REPEAT:
                return last
            res = shopping_fill(bool(d.get("only_sort")), d.get("days"), d.get("start"), chosen, tw,
                                new=bool(d.get("new")))
            _FILL_LAST[:] = [time.time(), sig, res]
            return res
    if p == "/printer/find" and method == "POST":
        configure_check(c)          # the server connects into the home network: Home Assistant administrators only (F33)
        if not _FIND_LOCK.acquire(blocking=False):         # one search at a time
            raise plan.Unavailable(_("Too many requests at once – please try again in a moment."))
        try:
            return {"printers": printer.find(ha.host_addresses())}
        finally:
            _FIND_LOCK.release()
    if p == "/printer/test" and method == "POST":
        configure_check(c)
        address = str(d.get("address") or "").strip() or (runtime.get("FOOODIE_PRINTER") or "").strip()
        if not address:
            raise plan.Error(_("No printer set."))
        return _print(address, _("Fooodie test page"), [(_("The printer works."), _("Printed by Fooodie"))])
    if p == "/print" and method == "POST":
        plan.check_who(who)
        script = (runtime.get("FOOODIE_PRINT_SCRIPT") or "").strip()
        if script and not (runtime.get("FOOODIE_PRINTER") or "").strip() and not d.get("printer"):
            ha.call_service("script", script.replace("script.", "", 1))       # the own print script of the setup
            return {"ok": True}
        with _plan_lock(only_read=True):        # not while a list is written: old and new entries stand next to each other (CodeRabbit)
            items = open_shopping_list()
        if not items:                                # no blank sheet: say which list was empty
            return {"failed": True, "empty": True,
                    "error": _("The shopping list %s is empty – nothing printed.") % (_items() or "–")}
        address, answer = _printer_for(d, may_configure(c))      # the same printer choice as for recipes
        if answer:
            return answer
        notes = shopping.for_remembered()
        return _print(address, _("Shopping list"), [(t, notes.get(t) or "") for t in items], _asking(c))
    # ---- kitchen timers (cooking mode and every card; they run on the server, see timers.py)
    if p == "/timers":
        if method == "POST":
            return {"timer": timers.start(who, d.get("seconds"), d.get("label"), d.get("recipe_id"), d.get("step"),
                                          d.get("every"), d.get("times"), d.get("remind")),
                    "timers": timers.running()}
        return {"timers": timers.running(), "people": timers.people()}
    if p == "/timers/announce" and method == "POST":   # settings: “Try the announcement” – whoever may change settings
        configure_check(c)
        # a speaker Home Assistant cannot reach now (a phone's or tablet's player while its app is closed) is named
        unreachable: list[str] = []
        failed: list[str] = []                         # tried, but it did not get through (the log has why)
        done = announce.rung({"id": 0, "label": _("Test"), "late": False}, skipped=unreachable, failed=failed)
        if not done and not unreachable and not failed:
            raise plan.Error(_('Nothing to announce: switch it on and choose speakers, a script or people.'))
        return {"announced": done, "unreachable": unreachable, "not_through": failed}   # not “failed”: the rest_command transport reads that as an API error
    m = re.match(r"^/timers/(\d+)/stop$", p)
    if m and method == "POST":
        gone: list[int] = []
        return {"timers": timers.stop(who, m.group(1), bool(d.get("series")), gone), "stopped": gone}
    if p == "/round":
        if method == "POST":
            action = d.get("action")
            if action == "start":
                return round_start(who, d.get("start"), d.get("days"))
            if action == "end":
                return round_end(who)
            return round_focus(d)
        return dict(_round)
    # ---- pantry (scanning included: the setting reads “stock, scanning, minimum stock”)
    # Switched off (setting “pantry”, the default): its routes do not exist – before anything is looked up (Open Food
    # Facts) or parsed, as in the voice assistant (pantry_question). GET /stock stays: the card asks it once before it
    # knows the setting.
    if runtime.get("FOOODIE_PANTRY") != "true" and (p.startswith(("/product/", "/recipes_with/")) or p == "/products/unknown"
                                                     or (method == "POST" and p in ("/stock", "/stock/out", "/min", "/cooked", "/shopping/barcode"))):
        return None
    # ---- barcode scanner on the wall tablet
    if p == "/shopping/barcode" and method == "POST":
        return barcode_scan(d.get("code") or d.get("value"), d.get("source") or d.get("scanner") or "",
                            lambda ask: _in_turn(_LOOK_UPS, ask, _asking(c), FILL_WAIT))        # (two packages in a row: the second waits)
    if p == "/products/unknown":
        if method == "POST":
            plan.check_who(who)
            return barcode_name(d.get("ean"), d.get("name"))
        return {"unknown": scanner.unknown()}
    m = re.match(r"^/product/(\d+)$", p)
    if m:
        return pantry.product(m.group(1), turn=lambda ask: _in_turn(_LOOK_UPS, ask, _asking(c)))
    if p == "/stock":
        if method == "POST":
            plan.check_who(who)
            res = pantry.check_in(d, who)
            res["struck"] = shopping_tick_off(res["ingredient"], d.get("name"))
            if res["struck"]:
                bought.forget(res["struck"])         # in the pantry already: the list watch must not add it again
            # ticked off earlier (a row from the list watch): one package, one row
            bought.scanned(res["ingredient"], struck=res["struck"])
            return res
        return dict(pantry.overview(), unknown=scanner.unknown())
    if p == "/stock/out" and method == "POST":
        z = pantry.use_up(who, d.get("id"), d.get("ean"), d.get("ingredient"), d.get("amount"))
        return {"ingredient": z, "refilled": min_check()}
    if p == "/min" and method == "POST":
        pantry.min_set(d.get("ingredient"), d.get("amount"), d.get("unit"), who)
        return {"ok": True, "refilled": min_check()}
    if p == "/cooked" and method == "POST":
        res = pantry.cooked(d["date"], who)
        res["refilled"] = min_check()
        return res
    m = re.match(r"^/recipes_with/(.+)$", p)
    if m:
        return {"recipes": pantry.recipes_for(urllib.parse.unquote(m.group(1)).lower())}
    if p == "/retailers":                       # shopping at retailers: which ones are on and ready (retailers.py)
        import retailers
        if not retailers.offered() or q.get("only") == "offered":     # the help only asks whether: no HA calls beyond the country
            return {"offered": retailers.offered(), "retailers": []}
        found = retailers.status({x: settings.value(x) for x in ("retailers", "retailer_todo", "retailer_script")}, only_enabled=True)
        try:
            entries = open_shopping_entries() if found else []
        except ha.ERRORS:
            entries = []
        values = {x: settings.value(x) for x in ("retailers", "retailer_todo", "retailer_script")}
        for r in found:                         # “im Warenkorb bei …”: the open lines already sent there
            done = retailers.sent_items(retailers.marker(r["id"], values))
            r["sent"] = [text for key, text in entries if key in done]          # one per entry: two “Milch” are two
        return {"offered": True, "retailers": found}
    if p == "/retailers/send" and method == "POST":
        # into a retailer's cart: only a person allowed to plan (checked above for every POST) – no automation's key,
        # no voice satellite; the lines come from the shopping list in HA, never from the request
        import retailers

        def entries_now():        # not while a list is written: the old entries stand next to the new ones, both would be sent
            with _plan_lock(only_read=True):
                return open_shopping_entries()
        if c.api_key or not c.safe_who or (c.from_ha and not c.sidebar_who):
            raise plan.Error(_("Only a person who may plan can send the shopping list to a retailer."))
        try:                                     # the list is read inside the send's lock, the newest one
            return retailers.send(str(d.get("retailer") or ""), entries_now, again=d.get("again") is True)
        except retailers.Error as e:
            raise plan.Error(str(e)) from None
    if p == "/shopping/descriptions":
        return shopping.for_remembered()       # for the print script: entry -> “for …”
    if p == "/shopping/missing":
        # what the shopping reminder would name now, to mark “I still have it” (the notification opens it)
        with runtime.keep_going():
            return {"missing": reminders.missing_shopping(plan.today(), open_shopping_list() if ha.available() else [])}
        return {"missing": reminders.missing_shopping(plan.today(), [])}       # the list not reachable: without it
    if p == "/bought" and method == "POST":
        # “I still have it”: the ingredients count as at home (lasting ones 60 days, fresh ones until Sunday)
        plan.check_who(who)
        names = d.get("names")
        if not isinstance(names, list) or not names or len(names) > 50:
            raise plan.Error(_('Please name what you still have.'))
        return {"names": [n for x in names for n in bought.note(str(x)[:80], plan.today(), kept=True)]}
    if p == "/shopping/preview" and method == "POST":
        # preview in the background with progress (the AI classification can take a while) -> {job}
        tw = _days_choice(d)
        _notes_stored()
        return {"job": preview_start(d.get("start"), plan.days_limit(d.get("days")), tw)}
    m = re.match(r"^/shopping/preview/(\w+)$", p)
    if m:
        j = _previews.get(m.group(1))
        if not j:
            raise plan.Error(_('This calculation no longer exists – please tap “Next” again.'))
        return j
    if p == "/shopping/home" and method == "POST":
        return shopping.home(d.get("date"), d.get("home") is True, who)
    if p == "/shopping" and method == "POST":
        tw = _days_choice(d)
        _notes_stored()
        if d.get("only_days"):
            days = plan.days_limit(d.get("days"))
            res = shopping.compute([], d.get("start"), days, remember=False, only_days=True)
            # again: may the list be worked out anew? The shared Einkaufsliste only gets entries added
            replaces = _items() not in (None, ha.EINKAUFSLISTE)
            return dict(res, again=replaces and shopping.on_the_list(d.get("start"), days))
        res = shopping.compute([str(x)[:200] for x in (d.get("present") or [])[:500]], d.get("start"), plan.days_limit(d.get("days")),
                               remember=not d.get("test_run"), days_choice=tw)
        shopping.released(res)              # the caller writes the list itself: what was held back is in it now
        return res
    if p == "/pantry":
        if method == "POST":
            plan.check_who(who)
            if d.get("all"):
                shopping.is_all(d["name"])
            elif "staple" in d:
                shopping.pantry_set(d["name"], bool(d["staple"]))
        return {"pantry": shopping.pantry_list()}
    return None
