# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Settings of the app in a file of its own under /data (readable by root only) – no longer in the HA app configuration,
so that they do not exist twice (HA page “Configuration” and Fooodie → Settings).

On the first start with this file the previous values are taken over once: from the Supervisor (which knows the stored
options even when the schema in config.yaml is empty – including keys) and from /data/options.json.
"""
import contextlib
import glob
import http.client
import json
import os
import pathlib
import sqlite3
import threading
import time
import urllib.request
from typing import Any

import migrate
import runtime
from i18n import _

PATH = runtime.get("FOOODIE_SETTINGS", "/data/settings.json")
PEOPLE = ("voters", "read_only", "admins")
OLD = "/data/options.json"             # the app configuration as Home Assistant writes it
_lock = threading.Lock()
_state: dict[str, str | None] = {"problem": None}


class Damaged(ValueError):
    """The settings file cannot be read. Nothing is written over it."""

    def __str__(self):                 # only now: at the start the language is not known yet (it is a setting, too)
        return _("The settings file cannot be read, so nothing is saved. An admin can bring back the last good state "
                 "in the settings.")


def _may_write():
    """Only in the HA app (Supervisor) or with an explicitly set path – tests on the PC create nothing under /data."""
    return bool(runtime.get("SUPERVISOR_TOKEN") or runtime.get("FOOODIE_SETTINGS"))


def _from_supervisor():
    token = runtime.get("SUPERVISOR_TOKEN")
    if not token:
        return {}                      # not in HA (tests, local): nothing to take over
    try:
        req = urllib.request.Request("http://supervisor/addons/self/info", headers={"Authorization": "Bearer " + token})
        with urllib.request.urlopen(req, timeout=15) as r:
            return dict(json.loads(r.read())["data"].get("options") or {})
    except (OSError, ValueError, KeyError, http.client.HTTPException) as e:
        print("Supervisor options not readable: %s" % e, flush=True)
        return None                    # unknown – then do not persist anything, try again at the next start


def _write(data, path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".neu"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.flush()
        # on the disk before it takes the old one's place: no empty file after a power cut
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _load(path: str) -> dict[str, Any]:
    """The settings in this file. OSError/ValueError: there is one, but it cannot be read or holds no settings."""
    with open(path, encoding="utf-8") as f:
        try:
            d = json.load(f)
        except RecursionError as e:
            raise ValueError("nested too deeply") from e
    if not isinstance(d, dict):
        raise ValueError("no settings in it")
    try:
        d = migrate.settings_dict(d)
    except TypeError as e:
        raise ValueError("unexpected values") from e
    for key in (*PEOPLE, "notify"):    # who may do what is never guessed
        names = d.get(key) or []
        if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
            raise ValueError("%s is no list of names" % key)
    if not isinstance(d.get("only_listed_users") or False, bool) or not isinstance(d.get("defaults_version") or 0, int):
        raise ValueError("unexpected values")
    return d


def _last_path() -> str:
    return PATH + ".last"


def _last() -> dict[str, Any] | None:
    """The last good state (a copy beside the settings file) or None."""
    try:
        return _load(_last_path())
    except (OSError, ValueError):
        return None


def _keep(d: dict[str, Any]) -> None:
    """Remember this state as the last good one. Not possible: the older one goes, too – it could bring back rights
    that were taken away."""
    if not _may_write() or _last() == d:
        return
    try:
        _write(d, _last_path())
    except OSError as e:
        print("Copy of the settings not saved: %s" % e, flush=True)
        with contextlib.suppress(OSError):
            os.remove(_last_path())


def _planners(d: dict[str, Any]) -> list[str]:
    """Whoever may plan or decide – the names as they count later on (plan.voters: a blank one is nobody)."""
    return [n for n in (*(d.get("voters") or []), *(d.get("admins") or [])) if n.replace(",", " ").strip()]


# filled by the household only: a new installation has nothing in them
HOUSEHOLD = ("preferences", "suggestions", "plans", "polls", "courses", "home_days", "comments", "pantry", "stock", "min_stock",
             "api_keys")


def in_use(path: str) -> bool:
    """This database holds something of the household, or Fooodie was set up with it: no new installation. In doubt it
    is in use."""
    if not os.path.exists(path):
        return False
    try:
        with contextlib.closing(sqlite3.connect(pathlib.Path(path).absolute().as_uri() + "?mode=ro", uri=True)) as c:
            tables = {name for name, in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            return any(table in tables and c.execute(sql).fetchone() for table, sql in (
                ("recipes", "SELECT 1 FROM recipes WHERE status IS NOT 'activity' LIMIT 1"),
                ("remembered", "SELECT 1 FROM remembered WHERE who='_system' AND name='setup' AND value='true'"),
                *((table, "SELECT 1 FROM %s LIMIT 1" % table) for table in HOUSEHOLD)))
    except sqlite3.Error:
        return True


def _updating_path() -> str:
    """This file is there while an update from 0.7.0 or older still has to take its settings over (migrate.files)."""
    return PATH + ".updating"


def updating() -> bool:
    """The old settings of an update still wait for the Supervisor."""
    return os.path.exists(_updating_path())


def _updated() -> None:
    """The settings are stored: from now on nothing old is taken over any more."""
    with contextlib.suppress(OSError):
        os.remove(_updating_path())


def _look() -> dict[str, Any] | None:
    """The stored settings, or None: there are none yet (new install). Damaged: they are there, but cannot be read – or
    the file is gone, or nobody is in it any more, although its copy shows that there was somebody."""
    try:
        d = _load(PATH)
        if not _planners(d) and _planners(_last() or {}):
            raise ValueError("nobody in it")       # Fooodie itself never saves it like that
        return d
    except FileNotFoundError as e:
        if os.path.lexists(_last_path()):
            raise Damaged() from e
        return None
    except (OSError, ValueError) as e:
        if not _state["problem"]:      # said once, not each time it is tried again
            print("Settings file not readable: %s" % type(e).__name__, flush=True)
        raise Damaged() from e


def problem() -> str | None:
    """None: all is well. The settings file cannot be read: “copy” (the last good state applies) or “nothing” (there is
    none, so nobody's rights are known). Until it can be read again, nothing is saved."""
    return _state["problem"]


def _take_over(old: str) -> dict[str, Any]:
    """The first start: the settings from the Supervisor and options.json, stored as our own. Not where Fooodie is in
    use already and its settings are lost: people and rights in there are from long ago."""
    if in_use(runtime.get("FOOODIE_DB", "/data/fooodie.db")) and not updating():
        return {}
    d = _from_supervisor()
    answer = d is not None
    d = d or {}
    try:
        with open(old, encoding="utf-8") as f:
            for k, v in (json.load(f) or {}).items():
                d.setdefault(k, v)
    except (OSError, ValueError):
        pass
    d = migrate.settings_dict({k: v for k, v in d.items() if v is not None})
    if _may_write() and answer:
        try:
            _write(d, PATH)
            _updated()
            print("Settings moved into the app (%d values)" % len(d), flush=True)
        except OSError as e:
            print("Settings not saved: %s" % e, flush=True)
    return d


def read(old=OLD):
    """All stored settings (dict). The first time: take them over from Supervisor/options.json and store them.
    A damaged file is left as it is: the last good state applies, see problem()."""
    with _lock:
        try:
            d = _look()
        except Damaged:
            last = _last()
            _state["problem"] = "nothing" if last is None else "copy"
            return last or {}
        _state["problem"] = None
        if d is None:
            return _take_over(old)
        _updated()
        _keep(d)
        return d


def save(new):
    """Store changed values permanently. -> True if saved. Damaged: the file cannot be read, so it is not replaced."""
    with _lock:
        if not _may_write():
            return False
        if _state["problem"]:
            raise Damaged()
        try:
            d = _look()
        except Damaged:
            _state["problem"] = "nothing" if _last() is None else "copy"
            raise
        if d is None and updating():   # the Supervisor did not answer when this update began
            _take_over(OLD)
            d = _look()
            if d is None:              # nor now: not stored, or the next start would no longer ask it
                return False
        d = d or {}
        d.update(new)
        try:
            _write(d, PATH)
        except OSError:
            return False
        _updated()
        _keep(d)
        return True


def _set_aside(path: str) -> None:
    """Keep a damaged file under another name, unchanged. Older ones go: there may be keys in them."""
    aside = "%s.damaged-%s" % (PATH, time.strftime("%Y%m%d-%H%M%S"))
    os.replace(path, aside)
    os.chmod(aside, 0o600)
    for old in glob.glob(glob.escape(PATH) + ".damaged-*"):
        if os.path.basename(old) != os.path.basename(aside):
            with contextlib.suppress(OSError):
                os.remove(old)


def restore() -> None:
    """An admin takes the last good state back. The damaged file is kept beside it, unchanged."""
    with _lock:
        try:
            _look()
            return                     # it can be read again
        except Damaged:
            last = _last()
        if last is None:
            raise Damaged()
        if os.path.lexists(PATH):
            _set_aside(PATH)
        _write(last, PATH)


def anew() -> None:
    """An admin starts with empty settings, as neither the file nor its copy can be read. What is damaged is kept."""
    with _lock:
        try:
            _look()
            return                     # it can be read again
        except Damaged:
            if _last() is not None:    # nothing is given up that can be brought back
                raise
        new = PATH + ".new"
        _write({}, new)                # first: without room for it nothing is moved
        _set_aside(PATH if os.path.lexists(PATH) else _last_path())
        os.replace(new, PATH)
