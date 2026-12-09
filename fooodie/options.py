# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Settings of the app in a file of its own under /data (readable by root only) – no longer in the HA app configuration,
so that they do not exist twice (HA page “Configuration” and Fooodie → Settings).

On the first start with this file the previous values are taken over once: from the Supervisor (which knows the stored
options even when the schema in config.yaml is empty – including keys) and from /data/options.json.
"""
import http.client
import json
import os
import threading
import urllib.request

import migrate
import runtime

PATH = runtime.get("FOOODIE_SETTINGS", "/data/settings.json")
_lock = threading.Lock()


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


def _write(data):
    os.makedirs(os.path.dirname(PATH) or ".", exist_ok=True)
    tmp = PATH + ".neu"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, PATH)


def read(old="/data/options.json"):
    """All stored settings (dict). The first time: take them over from Supervisor/options.json and store them."""
    with _lock:
        try:
            with open(PATH, encoding="utf-8") as f:
                d = json.load(f)
            return migrate.settings_dict(d) if isinstance(d, dict) else {}
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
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
                _write(d)
                print("Settings moved into the app (%d values)" % len(d), flush=True)
            except OSError as e:
                print("Settings not saved: %s" % e, flush=True)
        return d


def save(new):
    """Store changed values permanently. -> True if saved."""
    with _lock:
        try:
            with open(PATH, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            d = {}
        d.update(new)
        if not _may_write():
            return False
        try:
            _write(d)
            return True
        except OSError:
            return False
