# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fooodie: Home Assistant app for recipes, a meal plan with voting and the shopping list.

Runs as a Home Assistant app (port 8098, Ingress sidebar “Fooodie”). Dashboard cards talk to it through rest_command,
the sidebar directly (there the logged-in HA user comes from the Supervisor). Endpoints: see README.md.
"""
import base64
import datetime as dt
import glob
import secrets
import shutil
import json
import os

import keys
import migrate


def _options_load(path="/data/options.json"):
    """Settings of the app as environment variables (before the other modules are imported)."""
    import options
    o = options.read(path)
    if not o:
        return
    pairs = {"FOOODIE_PHONES": ",".join(o.get("notify") or []), "FOOODIE_VOTERS": ",".join(o.get("voters") or []),
             "ADMINS": ",".join(o.get("admins") or []), "OLLAMA_URL": o.get("ollama_url"), "OLLAMA_MODEL": o.get("ollama_model"),
             "GEMINI_KEY": o.get("gemini_key"), "CLAUDE_KEY": o.get("claude_key"), "AI_HA_ENTITY": o.get("ai_ha"),
             "FOOODIE_LIST": o.get("shopping_list"), "FOOODIE_DAYS": str(o.get("days") or 7),
             "FOOODIE_TV_CAST": o.get("tv_cast"), "FOOODIE_TV_ON": o.get("tv_switch_on"),
             "FOOODIE_NAS": o.get("nas_folder"), "FOOODIE_NAS_MODE": o.get("nas_mode"),
             "FOOODIE_NAS_FROM_MB": str(o.get("nas_from_mb") or ""), "FOOODIE_READ_ONLY": ",".join(o.get("read_only") or []),
                 "FOOODIE_ONLY_LISTED_USERS": "true" if o.get("only_listed_users") else "false",
             "FOOODIE_PANTRY": "true" if o.get("pantry") else "false", "FOOODIE_PRINT_SCRIPT": o.get("print_script"), "AI_IMAGES": o.get("ai_images"),
             "IMAGE_SERVER": o.get("image_server"), "IMAGE_SERVER_KIND": o.get("image_server_kind")}
    for k, v in pairs.items():
        if v:
            os.environ[k] = str(v)
    if os.path.isdir("/homeassistant"):
        os.environ.setdefault("OLLAMA_BUSY_FILE", "/homeassistant/.ollama_busy")   # = /config/.ollama_busy in HA


migrate.files()          # data of 0.7.0 and earlier (German file names) – before anything reads /data
_options_load()
migrate.nas(os.environ.get("FOOODIE_NAS"))
import queue
import re
import threading
import time
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import activities
import classify
import image_ai
import ha_users
import translation
import i18n
import shopping
import settings
import reminders
import filters
import ha
import ai
import learning
import mealie
import net
import plan
import preferences
import pantry
import ingredients
import recipe_import
import recipe_translate
import assist
import recipe_search
import scanner
import db as db
from i18n import _

PORT = int(os.environ.get("PORT", "8098"))
POLL_PATH = "/essen-abstimmen/abstimmen"   # hidden dashboard with the large meal card: tapping a notification stays inside the HA app
# (a link to the “Fooodie” sidebar opens the iPhone app in the browser – tested 18.11.2026)
MAX_REQUEST = 200 * 1024 * 1024      # 8 photos/PDFs of 20 MB each as base64 fit, no more
REMEMBERABLE = ("language", "sorting", "view", "cook_images", "cook_landscape", "servings", "days", "filter_recipes",
                "welcome")   # what /remember may store per person
HERE = os.path.dirname(os.path.abspath(__file__))
SUPERVISOR = "172.30.32.2"       # Ingress requests come from here, with the logged-in HA user in the header
HA_CORE = "172.30.32.1"          # HA itself (rest_command of dashboard cards, automations) – other apps in the 172.30.x network are not
# Without a confirmed person only what HA allows every user anyway: fill/sort the shopping list, barcode scan (automations)
SYSTEM = {"/shopping/fill", "/shopping/barcode", "/assist"}
# Admin areas check for themselves (sidebar + admin)
ADMIN_PATH = re.compile(r"^/(?:settings|setup|ai/|language/|activities|mealie|key|duplicates|filter|reminders/test|learning|db)")
FREE = {"/device", "/remember", "/preferences", "/preferences/away"}      # every confirmed person, not only those who vote
# “Listed users only”: without a confirmed device only what is shown around the house anyway (plan, vote, pictures)
OPEN_GET = re.compile(r"^/(?:api/)?(?:status|me|plan|shopping/descriptions|poll|round|activities|languages|language/[a-z]{2,3}|image64/[\d_s]+)?$")
_LARGE = threading.BoundedSemaphore(2)          # large uploads: at most two in memory at the same time
_ha_names_cache = {"ts": 0.0, "names": (), "origins": ()}


def _ha_names():
    """Names under which HA can be reached (internal/external address from HA) – for the host check on the direct port."""
    if time.time() - _ha_names_cache["ts"] > 600:
        _ha_names_cache["ts"] = time.time()
        try:
            c = (ha._call("/config", timeout=10) or {}) if ha.available() else {}
            urls = [urllib.parse.urlparse(c.get(k) or "") for k in ("internal_url", "external_url")]
            _ha_names_cache["names"] = tuple(u.hostname or "" for u in urls)
            _ha_names_cache["origins"] = tuple("%s://%s" % (u.scheme, u.netloc.lower()) for u in urls
                                               if u.scheme in ("http", "https") and u.hostname)
        except Exception:  # noqa: BLE001
            pass
    return _ha_names_cache["names"] + tuple(x.strip() for x in os.environ.get("FOOODIE_HOSTS", "").split(",") if x.strip())


LOCAL_NAMES = ("localhost", "127.0.0.1", "[::1]", "homeassistant", "homeassistant.local")


def _allowed_origins():
    """Origins of our own HA frontend that may read the app's answers (CORS): the addresses HA reports, its usual local
    names and FOOODIE_HOSTS – each as http/https with and without the HA port 8123."""
    _ha_names()
    hosts = [h for h in _ha_names() if h] + list(LOCAL_NAMES)
    res = set(_ha_names_cache["origins"])
    for h in hosts:
        h = h.lower()
        for scheme in ("http", "https"):
            res.update(("%s://%s" % (scheme, h), "%s://%s:8123" % (scheme, h)))
    return res


def _uploads_size():
    n = 0
    for root, _o, files in os.walk(UPLOADS):
        for f in files:
            try:
                n += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return n
_imports = queue.Queue()
_import_language = {}           # import job id -> language of the request that started it
_state = {}       # import job -> (percent, text) while it runs


def _items():
    """Entity of the HA to-do list the app fills (app option shopping_list); empty = shopping list switched off."""
    return (os.environ.get("FOOODIE_LIST") or "").strip() or None


def shopping_fill(only_sort=False, days=None, start=None, classify=None, days_choice=None, new=False):
    if not ha.available():
        raise plan.Error(_('Only possible in the HA app (no access to Home Assistant).'))
    if not _items():
        raise plan.Error(_('No shopping list set (app option shopping_list).'))
    days = 0 if only_sort else int(days or os.environ.get("FOOODIE_DAYS", "7"))
    entity = _items()
    compute = shopping.new_compute if new and not only_sort else shopping.compute
    new = ha.shopping_list_new(entity, lambda pending: compute(pending, start=start, days=days, classify=classify, days_choice=days_choice))
    return {"ok": True, "entries": len(new["items"]), "days": new["days"], "left_out": new["left_out"]}


_previews = {}       # job -> {progress, step, done, result, error} (in memory only, the last 20)


def preview_start(start, days, days_choice):
    if sum(1 for x in _previews.values() if not x["done"]) >= 3:
        raise plan.Error(_('Calculations are already running – please wait a moment.'))
    jid = secrets.token_hex(6)
    j = _previews[jid] = {"progress": 2, "step": _('Starting …'), "done": False, "result": None, "error": None}
    for old in list(_previews)[:-20]:
        _previews.pop(old, None)

    language = i18n.language()

    def go():
        i18n.apply(language)        # threads do not inherit the language of the request
        try:
            j["result"] = shopping.compute([], start=start, days=days, remember=False, days_choice=days_choice,
                                              progress=lambda p, t: j.update(progress=p, step=t))
            j.update(progress=100, step=_('Done'))
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            j.update(error=str(e) or _('Calculation failed'), progress=100, step=_('Error'))
        j["done"] = True
    threading.Thread(target=go, daemon=True).start()
    return jid


def shopping_tick_off(ingredient, name=None):
    """After scanning: tick off the matching open entry on the HA shopping list. -> text or None."""
    if not ha.available():
        return None
    try:
        if not _items():
            return None
        return ha.shopping_tick_off(_items(), ingredient, name)
    except Exception:  # noqa: BLE001 – checking in works anyway
        traceback.print_exc()
        return None


def min_check():
    """If something falls below its minimum stock, it goes on the shopping list (only when switched on)."""
    if not pantry.low():
        return False
    try:
        shopping_fill(only_sort=True)
        return True
    except Exception:  # noqa: BLE001 – not switched on or HA not reachable
        return False


# ---------------------------------------------------------------- barcode scanner (wall tablet)
def barcode_scan(code, source=""):
    """Empty package scanned: onto the shopping list, one package out of the pantry. -> result with “message”."""
    try:
        ean = scanner._code(code)
    except ValueError as e:
        raise plan.Error(str(e)) from e
    if scanner.duplicate(ean):
        return {"ean": ean, "duplicate": True, "message": ""}
    info = scanner.detect(ean)
    info["pantry"] = scanner.off_pantry(ean, info["ingredient"])
    info["on_list"], info["already_on_it"] = False, False
    if ha.available():
        if _items():
            entity = _items()
            if scanner.already_on_it(_open_shopping_list(), info["text"]):
                info["already_on_it"] = True
            else:
                # Add it right away (instant feedback on the tablet); sorting it into its shop section
                # (asks the AI for new items – takes a while) runs in the background afterwards.
                ha.call_service("todo", "add_item", {"entity_id": entity, "item": info["text"]})
                info["on_list"] = True
                threading.Thread(target=_resort, daemon=True).start()
    parts = [_('%s is already on the shopping list') % info["text"] if info["already_on_it"] else
             _('%s added to the shopping list') % info["text"] if info["on_list"] else info["text"]]
    if info["pantry"]:
        parts.append(_('1× taken out of the pantry'))
    if not info["known"]:
        parts.append(_('please name it in the app under Pantry'))
    info["message"] = " · ".join(parts)
    print("Scan (%s): %s -> %s" % (source or "?", ean, info["message"]), flush=True)
    return info


def _resort():
    try:
        shopping_fill(only_sort=True)
    except Exception:  # noqa: BLE001 – otherwise the “resort” automation sorts after a minute
        traceback.print_exc()


def barcode_name(ean, name):
    try:
        t = scanner.set_name(ean, name)
    except ValueError as e:
        raise plan.Error(str(e)) from e
    if ha.available():
        try:
            entity = _items()
            if t["old"] in _open_shopping_list():
                ha.shopping_list_new(entity, lambda pending: {"items": scanner.new_list([o for o in pending if o != t["old"]], t["new"])["items"]
                                                            or [o for o in pending if o != t["old"]]})
        except Exception:  # noqa: BLE001 – the name is remembered anyway
            traceback.print_exc()
    return {"ok": True, "text": t["new"], "unknown": scanner.unknown()}


# ---------------------------------------------------------------- planning round on the TV
# The state lives in sensor.fooodie_round; the TV view (dashboard “Meals TV”, via Cast) reacts to it immediately.
ROUND_SENSOR = "sensor.fooodie_round"
TV_DASHBOARD, TV_VIEW = os.environ.get("FOOODIE_TV_DASHBOARD", "meals-tv"), os.environ.get("FOOODIE_TV_VIEW", "planning")
_round = {"active": False, "start": None, "days": 7, "date": None, "recipe_id": None, "who": None, "state": 0}


def round_send():
    _round["state"] += 1
    if not ha.available():
        return
    try:
        ha._call("/states/" + ROUND_SENSOR, {"state": "active" if _round["active"] else "off",
                                            "attributes": dict(_round, friendly_name="Fooodie Planungsrunde",
                                                               icon="mdi:television-play")})
    except Exception:  # noqa: BLE001 – then the TV just shows nothing new
        traceback.print_exc()


def round_start(who, start=None, days=None):
    plan.check_who(who)
    if not ha.available():
        raise plan.Error(_('Only possible in the HA app.'))
    cast = os.environ.get("FOOODIE_TV_CAST")
    if not cast:
        raise plan.Error(_('No TV set up (app setting tv_cast).'))
    _round.update(active=True, start=start, days=int(days or os.environ.get("FOOODIE_DAYS", "7")), date=None, recipe_id=None, who=who)
    round_send()
    uom = os.environ.get("FOOODIE_TV_ON")
    if uom:
        try:
            ha.call_service("media_player", "turn_on", {"entity_id": uom})
            time.sleep(4)
        except Exception:  # noqa: BLE001 – maybe already on
            pass
    try:
        ha.call_service("cast", "show_lovelace_view", {"entity_id": cast, "dashboard_path": TV_DASHBOARD, "view_path": TV_VIEW})
    except Exception as e:  # noqa: BLE001
        raise plan.Error(_('TV could not be started: %s') % e) from e
    return dict(_round)


def round_focus(d):
    if not _round["active"]:
        return dict(_round)
    for k in ("date", "recipe_id", "start", "days"):
        if k in d:
            _round[k] = d[k]
    round_send()
    return dict(_round)


def round_end(who):
    plan.check_who(who)
    _round.update(active=False, date=None, recipe_id=None)
    round_send()
    cast = os.environ.get("FOOODIE_TV_CAST")
    if cast and ha.available():
        try:
            ha.call_service("media_player", "turn_off", {"entity_id": cast})   # only ends casting, does not switch the TV off
        except Exception:  # noqa: BLE001
            pass
    return dict(_round)


# ---------------------------------------------------------------- import in the background (one after the other)
UPLOADS = os.path.join(os.path.dirname(os.environ.get("FOOODIE_DB", "/data/fooodie.db")), "uploads")
MAX_FILE = 20 * 1024 * 1024


def files_save(files):
    """[{name, data(base64)}] -> paths under /data/uploads (photos/PDFs for the import)."""
    if not isinstance(files, list) or not files:
        return []
    if _uploads_size() > 300 * 1024 * 1024:
        raise plan.Error(_("Many uploaded files are already waiting for import – please try again a bit later."))
    if len(files) > 8:
        raise plan.Error(_('At most 8 photos/PDFs at once.'))
    folder = os.path.join(UPLOADS, "%d_%d" % (time.time(), threading.get_ident()))
    os.makedirs(folder, exist_ok=True)
    paths = []
    for i, d in enumerate(files):
        raw = base64.b64decode((d.get("data") or "").split(",")[-1])
        if not raw or len(raw) > MAX_FILE:
            raise plan.Error(_('File empty or too large (max. 20 MB).'))
        ending = ".pdf" if raw[:5] == b"%PDF-" else ".jpg"
        path = os.path.join(folder, "%02d%s" % (i, ending))
        open(path, "wb").write(raw)
        paths.append(path)
    return paths


def import_trigger(url, who, auto=False, text=None, files=None):
    url = (url or "").strip() or None
    text = (text or "").strip() or None
    if text and text.startswith("@@FILES@@"):          # internal marker for uploaded files – never from outside
        raise plan.Error(_('Invalid recipe text.'))
    paths = files_save(files)
    if paths:
        text = "@@FILES@@" + json.dumps(paths)
    if not text and not (url and re.match(r"^https?://", url)):
        raise plan.Error(_('Please give a link (https://…) or paste the recipe text.'))
    if url and not re.match(r"^https?://", url):
        url = None
    jid = db.run("INSERT INTO imports (url, who, status, ts, auto, text) VALUES (?,?,?,?,?,?)",
                url, who, "waiting", time.time(), 1 if auto else 0, text)
    _import_language[jid] = i18n.language()     # the worker thread shows the progress in the language of the request
    _imports.put(jid)
    return jid


# Batch import (e.g. from the HA script “Import recipes”): several links, taken over directly, message at the end
_batch = {}      # batch_id -> {"jobs": [...], "already": [...], "error": [...]}


def batch_import(urls, who, report=True):
    plan.check_who(who)
    urls = [u.strip() for u in (urls if isinstance(urls, list) else str(urls or "").split()) if str(u).strip()]
    if not urls:
        raise plan.Error(_("No links given."))
    s = {"jobs": [], "already": [], "error": [], "report": report}
    for u in urls:
        if not re.match(r"^https?://", u):
            s["error"].append(_('%s (not a link)') % u)
            continue
        old = db.one("SELECT title FROM recipes WHERE source=?", u)
        if old:
            s["already"].append(old["title"])
            continue
        s["jobs"].append(import_trigger(u, who, auto=True))
    sid = "%d" % (time.time() * 1000)
    _batch[sid] = s
    if not s["jobs"]:
        _batch_report(sid)
    return {"batch": sid, "imports": len(s["jobs"]), "jobs": list(s["jobs"]), "already_there": s["already"], "error": s["error"]}


def _batch_report(sid):
    s = _batch.pop(sid, None)
    if not s or not s.get("report", True) or not ha.available():
        return
    ok, error = [], [net.md_text(f, 300) for f in s["error"]]
    for jid in s["jobs"]:
        j = db.one("SELECT * FROM imports WHERE id=?", jid)
        if j and j["status"] == "done" and j["recipe_id"]:
            r = db.one("SELECT title FROM recipes WHERE id=?", j["recipe_id"])
            ok.append(net.md_text(r["title"] if r else j["url"]))
        elif j:
            error.append("%s – %s" % (net.md_text(j["url"], 200), net.md_text(j["error"] or _('Error'), 160)))
    lines = ["- %s" % n for n in ok]
    if s["already"]:
        lines += ["", _('**Already there (skipped):**')] + ["- %s" % net.md_text(n, 200) for n in s["already"]]
    if error:
        lines += ["", _('**Failed:**')] + ["- %s" % f for f in error]
    try:
        ha.call_service("persistent_notification", "create", {
            "notification_id": "fooodie_import",
            "title": _('Fooodie: %d recipes imported%s') % (len(ok), (_(', %d errors') % len(error)) if error else ""),
            "message": "\n".join(lines) or _("Nothing new.")})
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def _search_report(title, text):
    if not ha.available():
        return
    try:
        ha.call_service("persistent_notification", "create", {"notification_id": "fooodie_search", "title": title, "message": text})
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def _batch_check(jid):
    for sid, s in list(_batch.items()):
        if jid in s["jobs"]:
            done = all((db.one("SELECT status FROM imports WHERE id=?", j) or {}).get("status") in ("done", "error") for j in s["jobs"])
            if done:
                _batch_report(sid)


def pdf_images_catch_up():
    """Once at start: recipes from PDFs without a picture get the largest photo of the PDF (did not exist before 1.6.2)."""
    import read
    try:
        for j in db.all("SELECT recipe_id, text FROM imports WHERE status='done' AND recipe_id IS NOT NULL AND text LIKE '@@FILES@@%'"):
            r = db.one("SELECT id, image FROM recipes WHERE id=?", j["recipe_id"])
            if not r or r["image"]:
                continue
            for p in json.loads(j["text"][len("@@FILES@@"):]):
                if os.path.exists(p) and read.is_pdf(p):
                    b = read.pdf_image(p)
                    if b:
                        recipe_import.image_save(r["id"], open(b, "rb").read())
                        db.run("UPDATE recipes SET image=1 WHERE id=?", r["id"])
                        print(_('Picture from PDF added for recipe %d') % r["id"], flush=True)
                        break
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def _phones():
    """Setting “notify”: ["Alex Example=mobile_app_alex_phone", …] -> {name: [notify services]}"""
    res = {}
    for entry in (os.environ.get("FOOODIE_PHONES") or "").split(","):
        if "=" in entry:
            name, call_service = (x.strip() for x in entry.split("=", 1))
            if name and call_service:
                res.setdefault(name, []).append(call_service.replace("notify.", ""))
    return res


def message(names, title, text, target="vote"):
    """Phone notification to the given people (setting notify). Tapping opens the voting dashboard
    (dashboard links stay inside the HA app, links to the sidebar do not). -> list of people reached."""
    if not ha.available():
        return []
    phones, reached = _phones(), []
    for name in names:
        for call_service in phones.get(name, []):
            try:
                ha.call_service("notify", call_service, {"title": title, "message": text,
                                             "data": {"url": POLL_PATH, "clickAction": POLL_PATH, "group": "fooodie",
                                                      "tag": "fooodie-" + target}})
                reached.append(name)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
    return sorted(set(reached))


def _setup_done():
    r = db.one("SELECT value FROM remembered WHERE who='_system' AND name='setup'")
    if r:
        return json.loads(r["value"])
    # installations from before the setup existed: already in use = done
    return bool(db.one("SELECT 1 FROM recipes LIMIT 1") or os.environ.get("FOOODIE_VOTERS"))


_ha_language_cache = {"ts": 0, "value": None}


def _ha_language():
    """Language of Home Assistant (Settings → System → General)."""
    if time.time() - _ha_language_cache["ts"] > 300:
        try:
            _ha_language_cache["value"] = (ha._call("/config", timeout=10) or {}).get("language") if ha.available() else None
        except Exception:  # noqa: BLE001
            _ha_language_cache["value"] = None
        _ha_language_cache["ts"] = time.time()
    return _ha_language_cache["value"]


def _open_shopping_list():
    entity = _items()
    if not entity:                 # shopping list switched off (option shopping_list empty)
        return []
    r = ha.call_service("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, answer=True)
    return [e["summary"] for e in (r.get("service_response") or {}).get(entity, {}).get("items", [])]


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
                try:
                    ha.call_service("notify", call_service, {
                        "title": _('🍽 Meal plan to vote on'),
                        "message": _('%s sent the plan for %s (%d dishes). Tap and swipe: 👍 right, 👎 left.')
                                   % (who.split(" ")[0], period, a["dishes"]),
                        "data": {"url": POLL_PATH, "clickAction": POLL_PATH, "group": "fooodie",
                                 "tag": "fooodie-poll", "push": {"interruption-level": "active"}}})
                    sent.append(name)
                except Exception:  # noqa: BLE001 – one phone not reachable: the others anyway
                    traceback.print_exc()
    a["notified"] = sorted(set(sent))
    return a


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
    lines = lambda x: [str(z).strip() for z in (x or []) if str(z).strip()]  # noqa: E731
    ingredients, steps = lines(d.get("ingredients")), lines(d.get("steps"))
    if not ingredients:
        raise plan.Error(_('Please enter at least one ingredient.'))
    source = str(d.get("source") or "").strip() or None
    rid = db.save_recipe(dict(title=title, ingredients=ingredients, steps=steps, source=source, status="ok",
                                   origin="self", image=0, **numbers))
    return db.recipe(rid)


def nas_care():
    """Hourly: (1) if space on the VM runs low, move pictures to the NAS; (2) once a day a backup of the
    database to the NAS (the last 7 are kept). The database itself stays on the VM – SQLite on a network share
    can break when the connection drops."""
    import shutil
    import sqlite3
    while True:
        try:
            nas = (os.environ.get("FOOODIE_NAS") or "").strip()
            if nas and os.path.isdir(nas):
                if recipe_import.nas_needed() and os.path.isdir(recipe_import.IMAGES):
                    target = recipe_import.write_folder()
                    n = 0
                    for f in sorted(glob.glob(os.path.join(recipe_import.IMAGES, "*.jpg")), key=os.path.getmtime):
                        shutil.move(f, os.path.join(target, os.path.basename(f)))
                        n += 1
                    if n:
                        print(_('Storage low: %d images moved to the NAS (%s)') % (n, target), flush=True)
                backup_dir = os.path.join(nas, "backup")
                os.makedirs(backup_dir, exist_ok=True)
                today = os.path.join(backup_dir, "fooodie-%s.db" % dt.date.today().isoformat())
                if not os.path.exists(today):
                    source = sqlite3.connect(db.PATH)
                    target_db = sqlite3.connect(today + ".neu")
                    with target_db:
                        source.backup(target_db)
                    target_db.close()
                    source.close()
                    os.replace(today + ".neu", today)
                    for old in sorted(glob.glob(os.path.join(backup_dir, "fooodie-*.db")))[:-7]:
                        os.remove(old)
                    print(_('Database backup to the NAS: %s') % today, flush=True)
        except Exception:  # noqa: BLE001 – NAS gone right now: try again next hour
            traceback.print_exc()
        time.sleep(3600)


def db_state():
    """For admins in the help: how full, where the pictures are."""
    def size(d):
        return sum(os.path.getsize(f) for f in glob.glob(os.path.join(d, "*.jpg"))) // (1024 * 1024) if d and os.path.isdir(d) else 0
    nas = recipe_import.nas_images()
    backup_dir = os.path.join(os.environ.get("FOOODIE_NAS") or "", "backup")
    last = sorted(glob.glob(os.path.join(backup_dir, "fooodie-*.db")))
    return {"free_mb": recipe_import.free_mb(os.path.dirname(recipe_import.IMAGES) or "/"),
            "db_mb": round(os.path.getsize(db.PATH) / 1048576, 1) if os.path.exists(db.PATH) else 0,
            "images_vm_mb": size(recipe_import.IMAGES), "images_nas_mb": size(nas),
            "nas": bool(nas), "nas_folder": os.environ.get("FOOODIE_NAS") or None, "nas_active": recipe_import.nas_needed(),
            "mode": os.environ.get("FOOODIE_NAS_MODE", "if_full"), "from_mb": int(os.environ.get("FOOODIE_NAS_FROM_MB") or 1024),
                "last_backup": os.path.basename(last[-1]) if last else None}


LOCKED = ("rewe.de", "edeka.de")     # bot protection: automatic fetches are pointless


def _small_step_images_new():
    """Once (1.17.2): recipes whose step pictures are only thumbnails (narrower than 400 px) are fetched again –
    now the largest version on the page is taken."""
    brand = os.path.join(recipe_import.IMAGES, ".schrittbilder_large")
    if os.path.exists(brand):
        return
    try:
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = 40_000_000
        new = set()
        for d in [x for x in (recipe_import.IMAGES, recipe_import.nas_images()) if x]:
            for pf in glob.glob(os.path.join(d, "*_s*.jpg")):
                m = re.match(r"^(\d+)_s\d+\.jpg$", os.path.basename(pf))
                if m and int(m.group(1)) not in new:
                    with Image.open(pf) as in_:
                        if in_.size[0] < 400:
                            new.add(int(m.group(1)))
        for rid in new:
            db.run("UPDATE recipes SET step_images=NULL WHERE id=?", rid)
        if new:
            print(_('Step pictures are fetched again in a larger size for %d recipes') % len(new), flush=True)
        os.makedirs(recipe_import.IMAGES, exist_ok=True)
        open(brand, "w").write("1")
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def step_images_catch_up():
    """In the background, once per recipe: fetch step pictures from the source. Imports come first (same browser lock,
    and between two recipes it waits as long as imports are queued)."""
    _small_step_images_new()
    time.sleep(60)
    while True:
        try:
            r = db.one("""SELECT id, source, steps FROM recipes WHERE step_images IS NULL AND status='ok'
                           AND source LIKE 'http%' ORDER BY id""")
            if not r:
                time.sleep(3600)
                continue
            if any(g in r["source"] for g in LOCKED) or not json.loads(r["steps"] or "[]"):
                db.run("UPDATE recipes SET step_images='[]' WHERE id=?", r["id"])
                continue
            while not _imports.empty() or db.one("SELECT 1 FROM imports WHERE status IN ('waiting','running')"):
                time.sleep(15)
            steps = json.loads(r["steps"])
            try:
                images = recipe_import.step_images_by_page(r["source"], steps)
            except Exception as e:  # noqa: BLE001 – page gone/blocked: remember as done
                print(_('Step pictures for recipe %d not fetched: %s') % (r["id"], str(e)[:120]), flush=True)
                images = []
            items = recipe_import.step_images_save(r["id"], images) if any(images) else []
            db.run("UPDATE recipes SET step_images=? WHERE id=?", json.dumps(items), r["id"])
            if any(items):
                print(_('Step pictures for recipe %d: %d') % (r["id"], sum(1 for x in items if x)), flush=True)
            time.sleep(5)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            time.sleep(300)


def groups_catch_up():
    """In the background, once per recipe: fetch the subheadings of the ingredients (“For the rösti”) from the source.
    Imports come first; only changed if the ingredients clearly match the page.
    groups_checked: NULL = open, 1 = fetched with 1.17.0, 2 = fetched (spelling as in the page text, not CSS uppercase)."""
    # 1.17.0 took over headings in CSS uppercase (“HEFETEIG”): fetch these once more
    for r in db.all("SELECT id, ingredients FROM recipes WHERE groups_checked=1"):
        ingr = json.loads(r["ingredients"] or "[]")
        header = [re.sub(r"[^A-Za-zÄÖÜäöüß]", "", z.lstrip("# ")) for z in ingr if ingredients.is_heading(z)]
        if header and all(k.isupper() for k in header):
            db.run("UPDATE recipes SET ingredients=?, groups_checked=NULL WHERE id=? AND ingredients=?",
                  json.dumps([z for z in ingr if not ingredients.is_heading(z)], ensure_ascii=False), r["id"], r["ingredients"])
    time.sleep(120)
    while True:
        try:
            r = db.one("""SELECT id, source, ingredients FROM recipes WHERE groups_checked IS NULL AND status='ok'
                           AND source LIKE 'http%' ORDER BY id""")
            if not r:
                time.sleep(3600)
                continue
            ingr = json.loads(r["ingredients"] or "[]")
            if any(g in r["source"] for g in LOCKED) or len(ingr) < 4 or any(ingredients.is_heading(z) for z in ingr):
                db.run("UPDATE recipes SET groups_checked=2 WHERE id=?", r["id"])
                continue
            while not _imports.empty() or db.one("SELECT 1 FROM imports WHERE status IN ('waiting','running')"):
                time.sleep(15)
            try:
                new = recipe_import.groups_by_page(r["source"], ingr)
            except Exception as e:  # noqa: BLE001 – page gone/blocked: remember as done
                print(_('Headings for recipe %d not fetched: %s') % (r["id"], str(e)[:120]), flush=True)
                new = ingr
            # only insert if nothing changed since reading (e.g. being edited right now)
            if new != ingr:
                db.run("UPDATE recipes SET ingredients=?, groups_checked=2 WHERE id=? AND ingredients=?",
                      json.dumps(new, ensure_ascii=False), r["id"], r["ingredients"])
                print(_('Headings for recipe %d: %d') % (r["id"], sum(1 for z in new if ingredients.is_heading(z))), flush=True)
            db.run("UPDATE recipes SET groups_checked=2 WHERE id=?", r["id"])
            time.sleep(5)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            time.sleep(300)


def _uploads_cleanup():
    """Delete uploaded photos/PDFs as soon as their import is done – the recipe picture is saved by then (F25)."""
    try:
        for j in db.all("SELECT id, text FROM imports WHERE status IN ('done','error') AND text LIKE '@@FILES@@%'"):
            try:
                paths = json.loads(j["text"][len("@@FILES@@"):])
            except ValueError:
                paths = []
            for o in {os.path.dirname(str(x)) for x in paths if str(x).startswith(UPLOADS + os.sep)}:
                shutil.rmtree(o, ignore_errors=True)
            db.run("UPDATE imports SET text='@@FILES_GONE@@' WHERE id=?", j["id"])
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def _import_worker():
    while True:
        _uploads_cleanup()
        try:
            jid = _imports.get(timeout=30)
        except queue.Empty:      # jobs that are only in the database
            j = db.one("SELECT id FROM imports WHERE status='waiting' ORDER BY id")
            if not j:
                continue
            jid = j["id"]
        j = db.one("SELECT * FROM imports WHERE id=?", jid)
        if not j or j["status"] not in ("waiting", "running"):
            continue
        i18n.apply(_import_language.pop(jid, None))      # None (e.g. after a restart) = app option
        db.run("UPDATE imports SET status='running' WHERE id=?", jid)
        _state[jid] = (2, _('Starting …'))
        recipe_import.report = lambda percent, text, jid=jid: _state.__setitem__(jid, (percent, text))
        ai.on__wait = lambda jid=jid: _state.__setitem__(jid, (_state.get(jid, (50, ""))[0], _('Waiting for the AI (currently busy) …')))
        try:
            t = j.get("text") or ""
            if t.startswith("@@FILES@@"):
                r = recipe_import.off_files(json.loads(t[len("@@FILES@@"):]), j["url"])
            elif t:
                r = recipe_import.off_pasted(t, j["url"])
            else:
                r = recipe_import.import_recipe(j["url"])
            _state[jid] = (95, _('Saving …'))
            target = db.one("SELECT id FROM recipes WHERE mealie_slug IS NOT NULL AND source=? AND status<>'ok'", j["url"]) if j["auto"] else None
            data = dict(r, status="ok" if j["auto"] else "preview", origin="import")
            if target:      # taking over from Mealie: replace the preliminary entry with the fresh data
                old = db.recipe(target["id"])
                data["mealie_slug"] = old["mealie_slug"]
                data["image"] = bool(r["image"]) or bool(old["image"])
                rid = db.save_recipe(data, target["id"])
            else:
                data["image"] = bool(r["image"])
                rid = db.save_recipe(data)
            if r["image"]:
                try:
                    recipe_import.image_save(rid, r["image"])
                except Exception:  # noqa: BLE001
                    db.run("UPDATE recipes SET image=0 WHERE id=?", rid)
            if r.get("step_images") is not None:     # step pictures (also remember “none”, then they are not fetched later)
                db.run("UPDATE recipes SET step_images=? WHERE id=?",
                      json.dumps(recipe_import.step_images_save(rid, r["step_images"])), rid)
            if not (db.one("SELECT classification FROM recipes WHERE id=?", rid) or {}).get("classification"):
                classify.save(rid, classify.estimate(db.recipe(rid)), "rule")     # the AI refines it later
                classify.trigger()
                filters.trigger()
            db.run("UPDATE imports SET status='done', recipe_id=? WHERE id=?", rid, jid)
            _state.pop(jid, None)
            _batch_check(jid)
        except Exception as e:  # noqa: BLE001
            if isinstance(e, recipe_import.Locked) or (type(e) is RuntimeError and len(str(e)) < 300):
                print("Import %s: %s" % (j.get("url") or "Text/Datei", e), flush=True)      # expected: short, without traceback
            else:
                traceback.print_exc()
            db.run("UPDATE imports SET status='error', error=? WHERE id=?", str(e)[:500], jid)
            _state.pop(jid, None)
            _batch_check(jid)
            if j["auto"]:
                db.run("UPDATE recipes SET status='import_error', hint=? WHERE source=? AND mealie_slug IS NOT NULL AND status<>'ok'",
                      _('Re-import failed: %s') % str(e)[:200], j["url"])


# ---------------------------------------------------------------- recipes
def recipe_short(r):
    return {k: r[k] for k in ("id", "title", "source", "image", "servings", "minutes", "status", "hint") if k in r}


_filter_cache = {}       # recipe_id -> (ingredients JSON, features) – classifying takes time and only changes with the ingredients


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


def recipes(search="", status="ok"):
    st = [s for s in (status or "ok").split(",") if s]
    sql = ("SELECT id, title, source, image, servings, minutes, status, hint, created, kind, effort, cost, ingredients, steps "
           "FROM recipes WHERE status IN (%s)" % ",".join("?" * len(st)))
    res = db.all(sql + " ORDER BY title COLLATE NOCASE", *st)
    cooked = plan.cooked()
    stars = preferences.sections()
    for r in res:
        r["stars"] = stars.get(r["id"])
        g = cooked.get(r["id"])
        r["last_used"], r["times"] = (g["last_used"], g["times"]) if g else (None, 0)
        try:
            r.update(_filter_features(r))
        except Exception:  # noqa: BLE001 – filters are only a help
            traceback.print_exc()
        r.pop("ingredients", None)
        r.pop("steps", None)
    try:
        filters.matching(res)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    if search:
        s = search.lower()
        res = [r for r in res if s in r["title"].lower()]
    return res


def _image_path(rid, small, step=None):
    if step is not None:
        return recipe_import.image_find("%d_s%d.jpg" % (int(rid), int(step)))
    return recipe_import.image_find("%d%s.jpg" % (int(rid), "_small" if small else ""))


# ---------------------------------------------------------------- HTTP
# actions on behalf of a person: only if it is certain who that is (sidebar, API key or confirmed device)
PERSONAL = {"/vote", "/rating", "/suggestion", "/suggestion/away", "/plan/ai_day", "/plan/ai", "/plan/manual", "/plan/move",
               "/poll", "/course", "/course/away"}


class Handler(BaseHTTPRequestHandler):
    timeout = 120                 # do not keep hanging connections open forever (F24)
    server_version = "fooodie/1"

    def log_message(self, fmt, *a):
        if os.environ.get("FOOODIE_LOG"):
            super().log_message(fmt, *a)

    def _header(self, code, field_type, length):
        self.send_response(code)
        self.send_header("Content-Type", field_type)
        self.send_header("Content-Length", str(length))
        origin = self._cors_origin()      # only our own HA frontend, no foreign web page (F26)
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "max-age=86400" if field_type.startswith("image/") else "no-cache")
        self.end_headers()

    def _cors_origin(self):
        """Value for Access-Control-Allow-Origin: an entry of our own allowed list – never the value from the request."""
        o = (self.headers.get("Origin") or "").strip().lower().rstrip("/")
        if not o:
            return None
        try:
            oh = (urllib.parse.urlparse(o).hostname or "").lower()
            hh = (self.headers.get("Host") or "").lower()
            hh = hh[1:].split("]")[0] if hh.startswith("[") else hh.rsplit(":", 1)[0]
        except ValueError:
            return None
        if not oh or oh != hh:
            return None
        return next((a for a in sorted(_allowed_origins()) if a == o), None)

    def _json(self, o, code=200):
        b = json.dumps(o, ensure_ascii=False).encode()
        self._header(code, "application/json; charset=utf-8", len(b))
        self.wfile.write(b)

    def do_OPTIONS(self):
        self._header(204, "text/plain", 0)

    def do_GET(self):
        self._go("GET")

    def do_POST(self):
        self._go("POST")

    def _go(self, method):
        u = urllib.parse.urlparse(self.path)
        u = u._replace(path=migrate.legacy_path(u.path))          # scripts/automations written for 0.7.0
        q = migrate.legacy_fields({k: v[-1] for k, v in urllib.parse.parse_qs(u.query).items()})
        i18n.apply(self.headers.get("X-Language") or q.get("lang") or (self.headers.get("Accept-Language") or "")[:2])
        data = {}
        ip = self.client_address[0]
        if ip not in (SUPERVISOR, HA_CORE) and not net.host_local(self.headers.get("Host")) \
                and not net.host_local(self.headers.get("Host"), _ha_names()):
            return self._json({"error": _("Unknown server name.")}, 403)
        if method == "POST":
            # check first, then read (F24): from the home network without a key do not even accept it; large bodies only for uploads
            internal0 = ip in (SUPERVISOR, HA_CORE)
            if not internal0 and not self.headers.get("X-Api-Key") and not self.headers.get("Authorization") \
                    and not (self.client_address[0] == "127.0.0.1" and os.environ.get("FOOODIE_LOCAL_TEST")) \
                    and settings.value("home_network_write") == "only_with_key":
                return self._json({"error": _("Changes from the home network need an API key (setting home_network_write).")}, 403)
            raw0 = self.headers.get("X-Api-Key") or ("" if internal0 else re.sub(r"^Bearer\s+", "", self.headers.get("Authorization") or ""))
            if not internal0 and not raw0:          # without a key: JSON only and only from our own page (no foreign web page)
                if not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
                    return self._json({"error": _("JSON only.")}, 415)
                if self.headers.get("Origin") and not self._cors_origin():
                    return self._json({"error": _("Foreign origin.")}, 403)
            if raw0 and not db.one("SELECT 1 FROM api_keys WHERE hash=?", keys.key_hash(raw0)):
                return self._json({"error": _("Invalid API key.")}, 401)
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return self._json({"error": _("Invalid length.")}, 400)
            safe_header = bool(raw0) or (ip == SUPERVISOR and bool(self.headers.get("X-Remote-User-Display-Name")))
            limit = 4 * 1024 * 1024
            if re.search(r"/(?:import|recipe/\d+/image)$", u.path.rstrip("/")):      # large uploads only with a known person in the header
                limit = MAX_REQUEST if safe_header else 25 * 1024 * 1024 if ip == HA_CORE else limit
            if n > limit or n < 0:
                return self._json({"error": _('Request too large.')}, 413)
            if n:
                large = n > 4 * 1024 * 1024
                if large and not _LARGE.acquire(blocking=False):
                    return self._json({"error": _("Two large uploads are already running – please try again in a moment.")}, 503)
                try:
                    data = json.loads(self.rfile.read(n).decode() or "{}")
                except ValueError:
                    return self._json({"error": _('Not valid JSON.')}, 400)
                finally:
                    if large:
                        _LARGE.release()
            if isinstance(data, str):          # rest_command sometimes sends JSON as text
                data = json.loads(data or "{}")
            data = migrate.legacy_fields(data)
        self._ingress_who = None
        self._ingress_id = None
        self._safe_who = None
        self._read = False
        if self.client_address[0] == SUPERVISOR and self.headers.get("X-Remote-User-Display-Name"):
            self._ingress_who = self.headers.get("X-Remote-User-Display-Name")
            self._ingress_id = self.headers.get("X-Remote-User-Id")
            data["who"] = self._ingress_who          # in the sidebar only the real HA user counts
        # API keys (for shortcuts, scripts …): “X-Api-Key: …” or “Authorization: Bearer …” – act as the stored person
        # Careful: the sidebar (Supervisor) and HA itself send their own “Authorization” – that is not an
        # API key of the app. “Bearer” therefore only counts from outside the HA-internal network (172.30.x).
        internal = ip in (SUPERVISOR, HA_CORE)
        raw = self.headers.get("X-Api-Key") or ("" if internal else re.sub(r"^Bearer\s+", "", self.headers.get("Authorization") or ""))
        if raw and not (internal and not self.headers.get("X-Api-Key")):
            k = db.one("SELECT * FROM api_keys WHERE hash=?", keys.key_hash(raw))
            if not k:
                return self._json({"error": _('Invalid API key.')}, 401)
            if method == "POST" and k["permission"] not in ("full", "person"):
                return self._json({"error": _('This API key may only read.')}, 403)
            db.run("UPDATE api_keys SET last_used=? WHERE id=?", time.time(), k["id"])
            data["who"] = k["who"] if k["permission"] in ("full", "person") else ""
            self._read = k["permission"] == "read"
            q["who"] = data["who"]
            self._safe_who = data["who"] or None
        if method == "POST" and not raw and not internal and not (self.client_address[0] == "127.0.0.1" and os.environ.get("FOOODIE_LOCAL_TEST")) \
                and settings.value("home_network_write") == "only_with_key":
            return self._json({"error": _('Changes from the home network only with an API key (setting home_network_write).')}, 403)
        pk = q.pop("key", None) or (data.get("key") if isinstance(data, dict) else None)   # device (card), also when reading
        if pk and not self._safe_who and not self._ingress_who:
            k = db.one("SELECT * FROM api_keys WHERE hash=? AND permission='person'",
                        keys.key_hash(pk))
            if k:
                db.run("UPDATE api_keys SET last_used=? WHERE id=?", time.time(), k["id"])
                data["who"] = q["who"] = self._safe_who = k["who"]
        if isinstance(data, dict):
            data.pop("key", None)
        self._safe_who = self._safe_who or self._ingress_who
        plan.request_set(self._safe_who)
        try:
            path = u.path.rstrip("/")
            # Sidebar “Fooodie”: whoever may neither plan nor read (setting only_listed_users) only gets the page
            # itself (which then shows “No access”) – all data stays closed
            if self._ingress_who is not None and plan.access(self._ingress_who) == "none" \
                    and path not in ("", "/index.html", "/card.js", "/api/status", "/status", "/api/me", "/me"):
                return self._json({"error": _('No access to Fooodie – please ask an admin.')}, 403)
            # “Listed users only” also applies to dashboard cards and scripts: without a confirmed device only the plan & co. (F16)
            if self._ingress_who is None and not self._read and plan.access(None) == "none" \
                    and path not in ("", "/index.html", "/card.js") and not re.match(r"^/(?:api/)?image/", path):
                if (self._safe_who and plan.access(self._safe_who) == "none") or \
                        (not self._safe_who and method == "GET" and not OPEN_GET.match(path)):
                    return self._json({"error": _("This device is not confirmed yet: open “Fooodie” in the sidebar once – then this works here too.")}, 403)
            if method == "GET" and path in ("", "/index.html", "/card.js"):  # Seitenleiste
                file, field_type = ("card.js", "application/javascript; charset=utf-8") if path == "/card.js" else ("panel.html", "text/html; charset=utf-8")
                b = open(os.path.join(HERE, file), "rb").read()
                self._header(200, field_type, len(b))
                return self.wfile.write(b)
            m = re.match(r"^/(?:api/)?image/(\d+)(?:(_small)|_s(\d+))?\.jpg$", path)
            if m:
                p = _image_path(m.group(1), m.group(2), m.group(3))
                if not os.path.exists(p):
                    return self._json({"error": _('no picture')}, 404)
                b = open(p, "rb").read()
                self._header(200, "image/jpeg", len(b))
                return self.wfile.write(b)
            res = self._api(method, path.replace("/api", "", 1) if path.startswith("/api") else path, q, data or {})
            if res is None:
                return self._json({"error": _('Does not exist: %s') % path}, 404)
            if method == "POST" and _round["active"] and not path.endswith("/round") and res is not None:
                round_send()      # votes, suggestions, plans: the TV reloads
            return self._json(res)
        except plan.Error as e:
            return self._json({"error": str(e)}, 400)
        except KeyError as e:          # a required field is missing in the request (e.g. script/shortcut) – no crash, but a hint
            traceback.print_exc()
            return self._json({"error": _('Missing: %s') % e}, 400)
        except (ValueError, TypeError) as e:
            traceback.print_exc()
            return self._json({"error": _('Invalid value: %s') % e}, 400)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            return self._json({"error": _('Internal error: %s') % e}, 500)
        finally:
            plan.request_end()

    def _may_configure(self):
        """Changing settings: only HA administrators in the sidebar. If HA does not tell, the app's admin list counts."""
        if not self._ingress_who:
            return False
        a = ha_users.is_ha_admin(self._ingress_id, self._ingress_who)
        if a is None:
            return self._ingress_who in plan.admins() or not plan.admins()
        return a

    def _configure_check(self):
        if not self._ingress_who:
            raise plan.Error(_('Settings can only be changed in the Fooodie sidebar.'))
        if not self._may_configure():
            raise plan.Error(_("Only Home Assistant administrators may change Fooodie's settings."))

    def _api(self, method, p, q, d):
        safe = getattr(self, "_safe_who", None)
        named = d.get("who") or q.get("who")
        who = safe or named
        if method == "POST" and p != "/device" and p not in SYSTEM and not ADMIN_PATH.match(p):
            if not safe or (named and named != safe):
                raise plan.Error(_("This device is not confirmed yet: open “Fooodie” in the sidebar once – then this works here too."))
            d["who"] = who = safe
            if p not in FREE:
                plan.check_who(safe)
        elif method == "POST" and p in SYSTEM and not safe:
            d["who"] = who = ""            # only sent along: does not count
        if p == "/device" and method == "POST":
            # Sidebar: HA says via Ingress who it is. Dashboard card: it sends a one-time nonce through rest_command;
            # Home Assistant itself records who made that service call (see ha_users.caller) – no login token is sent.
            d.pop("ha_token", None)                       # cards before 0.8.2 sent their login token: ignored, never used
            nonce = d.pop("nonce", None)
            person = self._ingress_who or (ha_users.caller(nonce) if nonce and self.client_address[0] == HA_CORE else None)
            if not person:
                raise plan.Error(_("This device could not be confirmed – open “Fooodie” once in the sidebar."))
            if plan.access(person) == "none":
                raise plan.Error(_("No access to Fooodie – please ask an admin."))
            old = str(d.get("old") or "").strip()
            if old and db.one("SELECT 1 FROM api_keys WHERE hash=? AND permission='person' AND who=?",
                               keys.key_hash(old), person):
                return {"key": old, "who": person}             # still valid
            raw = "fp_" + secrets.token_urlsafe(32)
            db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES (?,?,?,?,?)",
                  _("Device (dashboard)"), keys.key_hash(raw), person, "person", time.time())
            for old in db.all("SELECT id FROM api_keys WHERE permission='person' AND who=? ORDER BY created DESC", person)[20:]:
                db.run("DELETE FROM api_keys WHERE id=?", old["id"])
                keys.forget()
            return {"key": raw, "who": person}
        if p == "/assist" and method == "POST":
            # HA voice assistant (automation “Fooodie – voice assistant” via rest_command.fooodie_post): only from HA itself
            if self.client_address[0] not in (HA_CORE, "127.0.0.1"):
                raise plan.Error(_("Only for the Home Assistant voice assistant."))
            return assist.answer(d, lambda date: shopping_fill(start=date, days=1, days_choice=[date]))
        if p == "/assist/setup" and method == "POST":
            plan.check_admin(self._ingress_who or "")
            try:
                return assist.setup(settings.value("voice_assistant") == "on")
            except assist.Error as e:
                raise plan.Error(str(e)) from e
            except Exception as e:  # noqa: BLE001
                raise plan.Error(_("Home Assistant did not accept the automation: %s") % e) from e
        if p == "/assist/state":
            return assist.state()
        if p == "/me":
            return {"who": self._ingress_who}
        if p == "/about":
            return ha.versions()
        if p in ("", "/status"):
            return {"ok": True, "language": settings.value("language"), "voters": plan.voters(),
                    "access": plan.access(self._ingress_who) if self._ingress_who else None, "days": int(os.environ.get("FOOODIE_DAYS", "7")),
                    "round": dict(_round), "tv": bool(os.environ.get("FOOODIE_TV_CAST")), "pantry": os.environ.get("FOOODIE_PANTRY") == "true",
                        "recipes": db.one("SELECT COUNT(*) n FROM recipes WHERE status='ok'")["n"],
                    "without_source": db.one("SELECT COUNT(*) n FROM recipes WHERE status IN ('without_source','import_error')")["n"],
                    "preview": db.one("SELECT COUNT(*) n FROM recipes WHERE status='preview'")["n"], "ai_images": image_ai.away() != "off",
                    "configure": self._may_configure(), "setup": self._may_configure() and not _setup_done(),
                    "languages": translation.present()}
        if p == "/plan":
            return plan.overview(d.get("start") or q.get("start"), plan.days_limit(d.get("days") or q.get("days")), who)
        if p == "/recipes":
            return {"recipes": recipes(d.get("search") or q.get("search", ""), d.get("status") or q.get("status", "ok,uebernahme,import_fehler,ohne_quelle"))}
        # ---- managing API keys: admins only, and only from the sidebar (the HA user is known for sure there)
        if p.startswith("/key"):
            if not self._ingress_who:
                raise plan.Error(_('API keys can only be managed in the Fooodie sidebar.'))
            self._configure_check()          # API keys: HA administrators only (F18)
            if p == "/key" and method == "POST":
                name = str(d.get("name") or "").strip()[:60]
                permission = "full" if d.get("permission") == "full" else "read"
                as_person = self._ingress_who          # a key only acts as the person who creates it
                if not name:
                    raise plan.Error(_('Please give the key a name (what is it for?).'))
                if permission == "full":
                    plan.check_who(as_person)
                raw = "fe_" + secrets.token_urlsafe(32)
                db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES (?,?,?,?,?)",
                      name, keys.key_hash(raw), as_person if permission == "full" else "", permission, time.time())
                return {"key": raw, "name": name, "permission": permission, "as_person": as_person if permission == "full" else None}
            if p == "/key/away" and method == "POST":
                db.run("DELETE FROM api_keys WHERE id=?", int(d.get("id") or 0))
                keys.forget()
                return {"ok": True}
            return {"key": db.all("SELECT id, name, who, permission, created, last_used FROM api_keys ORDER BY created DESC")}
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
                if name not in REMEMBERABLE:
                    raise plan.Error(_('Unknown setting.'))
                db.run("INSERT OR REPLACE INTO remembered VALUES (?,?,?)", who, name, json.dumps(d.get("value"))[:4000])
                return {"ok": True}
            return {r["name"]: json.loads(r["value"]) for r in db.all("SELECT name, value FROM remembered WHERE who=?", who)}
        if p == "/activities":
            # leftovers, eating out …: everyone may read, only admins in the sidebar may change
            if method == "POST":
                self._configure_check()
                try:
                    return activities.save(d.get("activities"))
                except ValueError as e:
                    raise plan.Error(str(e)) from e
            return {"activities": activities.items(), "frequency": activities.frequency_names()}
        if p == "/setup":
            # first start: guided setup (people, AI, shopping list, recipes, storage) – HA admins only
            self._configure_check()
            if method == "POST":
                db.run("INSERT OR REPLACE INTO remembered VALUES ('_system', 'setup', ?)", json.dumps(bool(d.get("done", True))))
            return {"done": _setup_done(), "people": ha_users.people(), "me": self._ingress_who,
                    "admins_ha": ha_users.admins()}
        if p == "/ai/models":
            # models of an Ollama server for the provider list (address typed in by an admin)
            self._configure_check()
            url = str(q.get("url") or d.get("url") or "")
            if not re.match(r"^https?://", url):
                raise plan.Error(_("Please enter an address starting with http:// or https://"))
            import providers
            return {"models": providers.models(url)}
        if p == "/ai/test" and method == "POST":
            self._configure_check()
            try:
                answer, source = ai.question_json('Answer ONLY with the JSON object {"ok": true}.', urgent=True)
            except Exception as e:  # noqa: BLE001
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
            self._configure_check()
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
            except ValueError as e:
                raise plan.Error(str(e)) from e
            return None
        if p == "/course" and method == "POST":
            # menu: starter, side, dessert for the day's dish (recipe or free text)
            return plan.course_add(d.get("date"), d.get("kind"), who, d.get("recipe_id"), d.get("text"))
        if p == "/course/away" and method == "POST":
            return plan.course_remove(d.get("id"), who)
        if p == "/recipes/classification" and method == "POST":
            # correct kind (main dish/cake …), effort, cost by hand – the AI then leaves it alone
            plan.check_who(who)
            try:
                return classify.by_manual(int(d.get("id") or 0), {k: d.get(k) for k in ("kind", "effort", "cost")})
            except ValueError as e:
                raise plan.Error(str(e)) from e
        if p == "/rating" and method == "POST":
            plan.check_who(who)
            try:
                return preferences.rate(int(d["recipe_id"]), who, str(d.get("date") or dt.date.today().isoformat()), d.get("stars") or 0)
            except ValueError as e:
                raise plan.Error(str(e)) from e
        if p.startswith("/preferences"):
            if not self._safe_who:
                raise plan.Error(_("Allergies and preferences only in the Fooodie sidebar (that's where we know for sure who you are)."))
            try:
                if p == "/preferences" and method == "POST":
                    preferences.enter(self._safe_who, d.get("kind"), d.get("value"))
                elif p == "/preferences/away" and method == "POST":
                    preferences.delete(self._safe_who, d.get("id"))
            except ValueError as e:
                raise plan.Error(str(e)) from e
            return {"owned": preferences.owned(self._safe_who)}
        if p.startswith("/duplicates"):
            plan.check_admin(self._ingress_who or "")
            if p == "/duplicates/together" and method == "POST":
                keep, away = int(d["keep"]), int(d["away"])
                try:
                    r = preferences.merge(keep, away)
                except ValueError as e:
                    raise plan.Error(str(e)) from e
                for name in [f for d_ in (recipe_import.IMAGES, recipe_import.nas_images()) if d_
                             for f in glob.glob(os.path.join(d_, "%d.jpg" % away)) + glob.glob(os.path.join(d_, "%d_*.jpg" % away))]:
                    try:
                        if r["image_accept"]:
                            os.replace(name, name.replace(os.sep + "%d" % away, os.sep + "%d" % keep, 1))
                        else:
                            os.remove(name)
                    except OSError:
                        pass
                if r["image_accept"]:
                    db.run("UPDATE recipes SET image=? WHERE id=?", int(time.time()) % 100000, keep)
                return {"ok": True, "duplicates": preferences.duplicates()}
            return {"duplicates": preferences.duplicates()}
        if p == "/mealie":
            # switch from Mealie: admins in the sidebar only (the Mealie address is in the home network)
            self._configure_check()
            if method == "POST":
                try:
                    return mealie.launch(d.get("url"), d.get("token"), self._ingress_who)
                except ValueError as e:
                    raise plan.Error(str(e)) from e
            return dict(mealie.state, ha_integration=bool(mealie.ha_integration()))
        if p == "/settings":
            self._configure_check()
            if method == "POST":
                try:
                    res = settings.apply(d.get("values") or {})
                    if "voice_assistant" in (d.get("values") or {}):
                        # voice assistant on/off: create or remove the automation in HA right away
                        try:
                            res["voice_assistant"] = assist.setup(settings.value("voice_assistant") == "on")
                        except Exception as e:  # noqa: BLE001
                            res["voice_assistant"] = {"message": _("Home Assistant did not accept the automation: %s") % e}
                    return res
                except (ValueError, KeyError) as e:
                    raise plan.Error(str(e)) from e
                except Exception as e:  # noqa: BLE001 – Supervisor not reachable
                    raise plan.Error(_('Could not save the settings: %s') % e) from e
            return settings.all()
        if p == "/reminders/test" and method == "POST":
            plan.check_admin(self._ingress_who or "")
            today = dt.date.today()
            return {"pending": reminders.open_poll(), "thaw": reminders.thaw(today + dt.timedelta(days=1)),
                    "shopping": reminders.missing_shopping(today, _open_shopping_list() if ha.available() else []),
                    "days": [x.isoformat() for x in reminders.to_to_check_days(today)]}
        if p == "/db":
            plan.check_admin(self._safe_who or "")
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
                r["classification"] = plan.classification(r)
                try:
                    r["filter_tags"] = {str(k): v["fits"] for k, v in filters.tags_by(r["id"]).items()}
                    r["filter_manual"] = [str(k) for k, v in filters.tags_by(r["id"]).items() if v["source"] == "manual"]
                except Exception:  # noqa: BLE001
                    traceback.print_exc()
                r["step_ingredients"] = ingredients.step_mapping(r["ingredients"], r["steps"])
                r["comments"] = db.all("SELECT id, who, text, step, ts FROM comments WHERE recipe_id=? ORDER BY ts", rid)
                return r
            if act == "comment" and method == "POST":
                plan.check_who(who)
                text = (d.get("text") or "").strip()
                if not text:
                    raise plan.Error(_('The note is empty.'))
                step = d.get("step")
                ai_id = db.run("INSERT INTO comments (recipe_id, who, text, step, ts) VALUES (?,?,?,?,?)",
                            rid, who, text[:2000], int(step) if step is not None else None, time.time())
                return {"id": ai_id}
            if act == "comment_away" and method == "POST":
                plan.check_who(who)
                k = db.one("SELECT * FROM comments WHERE id=? AND recipe_id=?", int(d.get("id") or 0), rid)
                if not k or k["who"] != who:
                    raise plan.Error(_('Only your own notes can be deleted.'))
                db.run("DELETE FROM comments WHERE id=?", k["id"])
                return {"ok": True}
            if method != "POST":      # actions change something – never via GET (prefetching, link previews, fooodie_get …)
                raise plan.Error(_('Only via POST.'))
            plan.check_who(who)
            if act == "accept":
                for k in ("title", "ingredients", "steps", "servings"):
                    if k in d:
                        r[k] = d[k]
                r["status"] = "ok"
                r["hint"] = None
                db.save_recipe(r, rid)
                return recipe_short(db.recipe(rid))
            if act in ("discard", "delete"):
                if act == "discard" and r["status"] != "preview":
                    raise plan.Error(_('Only freshly imported recipes (preview) can be discarded.'))
                if act == "delete":
                    # delete for good: admins only; not while it is in the plan today or later
                    plan.check_admin(who)
                    planned = db.one("SELECT date FROM suggestions WHERE recipe_id=? AND date>=? ORDER BY date LIMIT 1", rid, str(plan.today()))
                    if planned:
                        raise plan.Error(_('Still in the plan (%s) – replace it there first, then delete.') % planned["date"])
                    for t in ("ratings", "comments", "shopped"):
                        db.run("DELETE FROM %s WHERE recipe_id=?" % t, rid)
                db.run("DELETE FROM recipes WHERE id=?", rid)
                folder = [d for d in (recipe_import.IMAGES, recipe_import.nas_images()) if d]
                for pf in [os.path.join(d, "%d%s.jpg" % (rid, e)) for d in folder for e in ("", "_small")] + \
                        [f for d in folder for f in glob.glob(os.path.join(d, "%d_s*.jpg" % rid))]:
                    try:
                        os.remove(pf)
                    except OSError:
                        pass
                return {"ok": True}
            if act == "edit" and method == "POST":
                # correct a recipe afterwards – the status (e.g. preview) stays as it is
                if "title" in d and not str(d["title"]).strip():
                    raise plan.Error(_('The title must not be empty.'))
                for k in ("title", "source"):
                    if k in d:
                        r[k] = (str(d[k] or "").strip() or None) if k == "source" else str(d[k]).strip()
                for k in ("servings", "minutes"):
                    if k in d:
                        try:
                            r[k] = int(d[k]) if d[k] not in (None, "") else None
                        except (TypeError, ValueError):
                            raise plan.Error(_('%s must be a number.') % k.capitalize()) from None
                for k in ("ingredients", "steps"):
                    if k in d:
                        r[k] = [str(x).strip() for x in (d[k] or []) if str(x).strip()]
                db.save_recipe(dict(r, image=r.get("image")), rid)
                if r.get("image", 0) > 1:      # keep the picture version
                    db.run("UPDATE recipes SET image=? WHERE id=?", r["image"], rid)
                return db.recipe(rid)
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
                try:
                    recipe_import.image_save(rid, raw)
                except Exception:  # noqa: BLE001
                    raise plan.Error(_('That is not an image the app can read (JPEG, PNG, WebP …).')) from None
                version = int(time.time())
                db.run("UPDATE recipes SET image=? WHERE id=?", version, rid)
                return {"image": version}
            if act == "ai_image" and method == "POST":
                # ✨ AI picture on request (mainly for recipes written by hand)
                plan.check_who(who)
                try:
                    raw, whence = image_ai.generate(r)
                    recipe_import.image_save(rid, raw)
                except image_ai.Error as e:
                    raise plan.Error(str(e)) from e
                except Exception:  # noqa: BLE001
                    traceback.print_exc()
                    raise plan.Error(_("The AI image could not be saved.")) from None
                version = int(time.time())
                db.run("UPDATE recipes SET image=? WHERE id=?", version, rid)
                return {"image": version, "away": whence}
            if act == "translate":
                # only translate and return – it is saved in the editor
                try:
                    return recipe_translate.translate(r, d.get("target"))
                except recipe_translate.Error as e:
                    raise plan.Error(str(e)) from e
            if act == "new_import" and r.get("source"):
                return {"job": import_trigger(r["source"], who)}
            return None
        m = re.match(r"^/image64/(\d+)(?:_s(\d+))?$", p)
        if m:
            pf = _image_path(m.group(1), m.group(2) is None, m.group(2))
            if not os.path.exists(pf):
                return {"image": None}
            return {"image": "data:image/jpeg;base64," + base64.b64encode(open(pf, "rb").read()).decode()}
        if p == "/import/batch" and method == "POST":
            return batch_import(d.get("urls"), who, report=d.get("report", True) is not False)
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
            items = db.all("SELECT id, url, who, status, recipe_id, error, ts, auto FROM imports ORDER BY id DESC LIMIT 20")
            for j in items:
                j["progress"], j["step"] = _state.get(j["id"], (100, "") if j["status"] in ("done", "error") else (0, _('Waiting …')))
            return {"imports": items, "running": [j["id"] for j in items if j["status"] not in ("done", "error")]}
        m = re.match(r"^/import/(\d+)$", p)
        if m:
            j = db.one("SELECT * FROM imports WHERE id=?", int(m.group(1)))
            if j:
                j.pop("text", None)
                j["progress"], j["step"] = _state.get(j["id"], (100, "") if j["status"] in ("done", "error") else (0, _('Waiting …')))
            if j and j["recipe_id"]:
                j["recipe"] = db.recipe(j["recipe_id"])
            return j or {"status": "unknown"}
        if p == "/suggestion" and method == "POST":
            if d.get("change"):
                return {"id": plan.change(d["date"], int(d["recipe_id"]), who, d.get("note"))}
            return {"id": plan.suggest(d["date"], int(d["recipe_id"]), who)}
        if p == "/plan/move" and method == "POST":
            plan.move(d.get("author"), d.get("after"), who)
            return {"ok": True}
        if p == "/poll":
            if method == "POST":
                return poll_send(who, d.get("start"), d.get("days"), test=bool(d.get("test")))
            return plan.open_cards(who)
        if p == "/suggestion/fixed" and method == "POST":
            return plan.fix(int(d["id"]), who, d.get("fixed", True) is not False)
        if p == "/day/empty" and method == "POST":
            return plan.day_empty(d.get("date"), who)
        if p == "/plan/for_all" and method == "POST":
            return plan.for_all_approve(int(d["plan_id"]), who)
        if p == "/suggestion/delete" and method == "POST":
            if not d.get("id"):
                raise plan.Error(_('Please give the suggestion.'))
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
            return plan.ai_plan(who, d.get("start"), plan.days_limit(d.get("days")))
        if p == "/plan/ai_day" and method == "POST":
            if not d.get("date"):
                raise plan.Error(_('Please give a day.'))
            return plan.ai_day(who, d["date"], (d.get("reason") or "").strip() or None, fixed=bool(d.get("fixed")))
        if p == "/filter":
            if method == "GET":
                return filters.items()
            if not self._ingress_who:
                raise plan.Error(_('Filters can only be changed in the Fooodie sidebar.'))
            plan.check_admin(self._ingress_who)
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
            plan.check_admin(self._ingress_who or "")
            try:
                filters.mapping_set(int(d["recipe_id"]), int(d["filter_id"]), d.get("fits"))
            except (filters.Error, KeyError, ValueError, TypeError) as e:
                raise plan.Error(str(e) if isinstance(e, filters.Error) else _('Give a recipe and a filter.')) from e
            return {"ok": True, "tags": {str(k): v["fits"] for k, v in filters.tags_by(int(d["recipe_id"])).items()}}
        if p == "/learning":
            plan.check_admin(self._safe_who or "")
            return learning.overview()
        if p == "/plan/approve" and method == "POST":
            return plan.approve(int(d["plan_id"]), who)
        if p == "/shopping/fill" and method == "POST":
            tw = d.get("days_choice")
            if tw is not None and not isinstance(tw, list):
                raise plan.Error(_('tage_wahl must be a list of days.'))
            return shopping_fill(bool(d.get("only_sort")), d.get("days"), d.get("start"), d.get("classify"), tw,
                                   new=bool(d.get("new")))
        if p == "/print" and method == "POST":
            plan.check_who(who)
            script = (os.environ.get("FOOODIE_PRINT_SCRIPT") or "").strip()
            if not script:
                raise plan.Error(_('No print script set (app option print_script).'))
            ha.call_service("script", script.replace("script.", "", 1))
            return {"ok": True}
        if p == "/round":
            if method == "POST":
                action = d.get("action")
                if action == "start":
                    return round_start(who, d.get("start"), d.get("days"))
                if action == "end":
                    return round_end(who)
                return round_focus(d)
            return dict(_round)
        # ---- barcode scanner on the wall tablet
        if p == "/shopping/barcode" and method == "POST":
            return barcode_scan(d.get("code") or d.get("value"), d.get("source") or d.get("scanner") or "")
        if p == "/products/unknown":
            if method == "POST":
                plan.check_who(who)
                return barcode_name(d.get("ean"), d.get("name"))
            return {"unknown": scanner.unknown()}
        # ---- pantry
        m = re.match(r"^/product/(\d+)$", p)
        if m:
            return pantry.product(m.group(1))
        if p == "/stock":
            if method == "POST":
                plan.check_who(who)
                res = pantry.check_in(d, who)
                res["struck"] = shopping_tick_off(res["ingredient"], d.get("name"))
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
        if p == "/shopping/descriptions":
            return shopping.for_remembered()       # for the print script: entry -> “for …”
        if p == "/shopping/preview" and method == "POST":
            # preview in the background with progress (the AI classification can take a while) -> {job}
            tw = d.get("days_choice")
            if tw is not None and not isinstance(tw, list):
                raise plan.Error(_('tage_wahl must be a list of days.'))
            return {"job": preview_start(d.get("start"), plan.days_limit(d.get("days")), tw)}
        m = re.match(r"^/shopping/preview/(\w+)$", p)
        if m:
            j = _previews.get(m.group(1))
            if not j:
                raise plan.Error(_('This calculation no longer exists – please tap “Next” again.'))
            return j
        if p == "/shopping" and method == "POST":
            tw = d.get("days_choice")
            if tw is not None and not isinstance(tw, list):
                raise plan.Error(_('tage_wahl must be a list of days.'))
            if d.get("only_days"):
                return shopping.compute([], d.get("start"), plan.days_limit(d.get("days")),
                                         remember=False, only_days=True)
            return shopping.compute([str(x)[:200] for x in (d.get("present") or [])[:500]], d.get("start"), plan.days_limit(d.get("days")),
                                     remember=not d.get("test_run"), days_choice=tw)
        if p == "/pantry":
            if method == "POST":
                plan.check_who(who)
                if d.get("all"):
                    shopping.is_all(d["name"])
                elif "staple" in d:
                    shopping.pantry_set(d["name"], bool(d["staple"]))
            return {"pantry": shopping.pantry_list()}
        return None


def _assist_refresh():
    """Write the voice assistant automation again on every start (the one of 0.7.0 still used German field names)."""
    try:
        assist.setup(True, ai=False)
        print("Voice assistant automation updated", flush=True)
    except Exception:  # noqa: BLE001 – HA not ready yet: stays as it is until the next start or switch
        traceback.print_exc()


def main():
    # The import browser runs as pwuser: it must not be able to read the database, settings and keys under /data
    if os.name == "posix" and os.geteuid() == 0 and os.path.isdir("/data"):
        try:
            os.chmod("/data", 0o700)
        except OSError:
            pass
    db.con()
    pantry.setup()
    # interrupted in the middle of an import (e.g. crash on a huge picture): do not try again
    db.run("UPDATE imports SET status='error', error='Interrupted (app restarted)' WHERE status='running'")
    for j in db.all("SELECT id FROM imports WHERE status='waiting' ORDER BY id"):
        _imports.put(j["id"])            # continue after a restart
    ai.own_lock_cleanup()
    threading.Thread(target=pdf_images_catch_up, daemon=True).start()
    threading.Thread(target=step_images_catch_up, daemon=True).start()
    threading.Thread(target=groups_catch_up, daemon=True).start()
    threading.Thread(target=nas_care, daemon=True).start()
    if ha.available():
        threading.Thread(target=reminders.run, args=(lambda n, t, x, z: message(n, t, x, z), _open_shopping_list), daemon=True).start()
    threading.Thread(target=_import_worker, daemon=True).start()
    ha_users.start_watching()          # device confirmation of dashboard cards (call_service events)
    if ha.available() and settings.value("voice_assistant") == "on":
        threading.Thread(target=_assist_refresh, daemon=True).start()
    classify.rules_catch_up()
    classify.recheck()
    threading.Thread(target=classify.background, daemon=True).start()
    threading.Thread(target=filters.background, daemon=True).start()
    recipe_search.import_recipe = lambda url, who: import_trigger(url, who, auto=True)
    recipe_search.report = _search_report
    plan.SEARCH = recipe_search.launch
    print(_('fooodie running on port %d') % PORT, flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()  # noqa: S104 – inside the app container; Supervisor/HA reach it on the internal network


if __name__ == "__main__":
    main()
