"""Einstellungen der App in einer eigenen Datei unter /data (nur root lesbar) – nicht mehr in der HA-App-Konfiguration,
damit es sie nicht doppelt gibt (HA-Seite „Konfiguration“ und Fooodie → Einstellungen).

Beim ersten Start mit dieser Datei werden die bisherigen Werte einmal übernommen: vom Supervisor (der kennt die gespeicherten
Optionen auch, wenn das Schema in config.yaml leer ist – samt Schlüsseln) und aus /data/options.json.
"""
import json
import os
import threading
import urllib.request

import migrate

PATH = os.environ.get("FOOODIE_SETTINGS", "/data/settings.json")
_lock = threading.Lock()


def _may_write():
    """Nur in der HA-App (Supervisor) oder mit ausdrücklich gesetztem Pfad – Tests auf dem PC legen nichts unter /data an."""
    return bool(os.environ.get("SUPERVISOR_TOKEN") or os.environ.get("FOOODIE_SETTINGS"))


def _from_supervisor():
    token = os.environ.get("SUPERVISOR_TOKEN")
    if not token:
        return {}                      # nicht in HA (Tests, lokal): nichts zu übernehmen
    try:
        req = urllib.request.Request("http://supervisor/addons/self/info", headers={"Authorization": "Bearer " + token})
        with urllib.request.urlopen(req, timeout=15) as r:
            return dict(json.loads(r.read())["data"].get("options") or {})
    except Exception as e:  # noqa: BLE001
        print("Supervisor options not readable: %s" % e, flush=True)
        return None                    # unbekannt – dann nichts festschreiben, beim nächsten Start nochmal


def _write(data):
    os.makedirs(os.path.dirname(PATH) or ".", exist_ok=True)
    tmp = PATH + ".neu"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, PATH)


def read(old="/data/options.json"):
    """Alle gespeicherten Einstellungen (dict). Beim ersten Mal: aus Supervisor/options.json übernehmen und ablegen."""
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
    """Geänderte Werte dauerhaft ablegen. -> True, wenn gespeichert."""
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
