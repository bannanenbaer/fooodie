# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Settings of the app in one place: list with type, default and label.

Admins change them in “Fooodie” → Settings; the app stores them in its own settings file (see options.py) and applies
them right away (without a restart).
"""
import json
import os
import threading
import time
import urllib.request
from typing import Any
from i18n import _
import runtime

OPTIONS = runtime.get("FOOODIE_OPTIONS", "/data/options.json")
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# (key, field type, default, group, label, choices/limits, environment variable for older code)
LIST: list[tuple[str, str, Any, str, str, Any, str | None]] = [
    ("language", "choice", "auto", "Language", 'Language', ["auto", "en", "de", "es", "fr", "nl", "it"], None),
    ("voters", "people", [], "People", 'May plan and vote', None, "FOOODIE_VOTERS"),
    ("read_only", "people", [], "People", 'May only view', None, "FOOODIE_READ_ONLY"),
    ("only_listed_users", "bool", False, "People", 'Only the people listed', None, "FOOODIE_ONLY_LISTED_USERS"),
    ("admins", "people", [], "People", '📌 May decide', None, "ADMINS"),
    ("days", "number", 7, 'Planning', 'Days in the plan', (1, 14), "FOOODIE_DAYS"),
    ("max_meat_days", "number", 7, 'Planning', 'Meat days per week at most', (0, 7), None),
    ("meat_not_in_a_row", "bool", True, 'Planning', 'No meat twice in a row', None, None),
    ("side_not_in_a_row", "bool", True, 'Planning', 'Not the same side dish twice in a row', None, None),
    ("fish_friday", "bool", False, 'Planning', 'Fish on Fridays', None, None),
    ("veggie_day", "choice", "none", 'Planning', 'Vegetarian day', ["none"] + DAYS, None),
    ("repeat_after_days", "number", 28, 'Planning', 'Same recipe again after', (0, 120), None),
    ("same_kind_gap", "number", 7, 'Planning', 'Same kind of dish again after', (0, 28), None),
    ("only_main_dishes", "bool", True, 'Planning', 'AI plan: main dishes only', None, None),
    ("weekday_effort", "choice", "medium", 'Planning', 'Mon–Fri effort at most', ["simple", "medium", "any"], None),
    ("weekday_cost", "choice", "medium", 'Planning', 'Mon–Fri cost at most', ["cheap", "medium", "any"], None),
    ("search_recipes", "bool", False, 'Import', 'Search the web when nothing fits', None, None),
    ("decision", "choice", "majority", 'Voting', 'A dish is decided when …', ["majority", "all"], None),
    ("draw_days_before", "number", 1, 'Voting', 'Draw lots without a decision', (0, 7), None),
    ("vote_remind", "bool", False, 'Reminders', 'Remind about open votes', None, None),
    ("vote_time", "clock", "18:00", 'Reminders', "… at", None, None),
    ("thaw_remind", "bool", False, 'Reminders', 'Thaw and prepare-ahead reminder', None, None),
    ("thaw_time", "clock", "19:00", 'Reminders', "… at", None, None),
    ("shopping_check", "bool", False, 'Reminders', 'Missing groceries reminder', None, None),
    ("shopping_time", "clock", "17:00", 'Reminders', "… at", None, None),
    ("shopping_list", "todo", "todo.shopping_list", 'Shopping', 'Shopping list in Home Assistant', None, "FOOODIE_LIST"),
    ("no_shopping_days", "days", ["Sun"], 'Shopping', 'No shopping on', None, None),
    # fresh things shortly before (shopping.py): off by default; the number of days only shows when it is switched on
    ("fresh_later", "bool", False, 'Shopping', 'Fresh things shortly before', None, None),
    ("fresh_days", "number", 2, 'Shopping', '… days before cooking or preparing', (1, 4), None),
    # a button per day: everything there, the day is done for the shopping list (shopping.py) – off by default
    ("home_days", "bool", False, 'Shopping', 'Whole day at home', None, None),
    ("notify", "phones", [], 'Reminders', 'Phones for reminders', None, "FOOODIE_PHONES"),
    # kitchen timers (announce.py): off by default; the details only show when it is switched on
    ("timer_announce", "bool", False, 'Reminders', 'Announce kitchen timers', None, None),
    ("timer_speakers", "speakers", [], 'Reminders', 'Speakers', ["media_player"], None),
    ("timer_push", "push_people", [], 'Reminders', 'Critical push to', None, None),
    ("timer_tts", "entity", "", 'Reminders', 'Text-to-speech engine', ["tts"], None),
    ("timer_script", "entity", "", 'Reminders', 'Own script when a timer rings', ["script"], None),
    ("print_script", "entity", "", 'Shopping', 'Print script', ["script"],
     "FOOODIE_PRINT_SCRIPT"),
    ("printer", "text", "", 'Shopping', 'Network printer', None,
     "FOOODIE_PRINTER"),
    ("tv_cast", "entity", "", 'Planning', 'TV for the planning round', ["media_player"], "FOOODIE_TV_CAST"),
    ("tv_switch_on", "entity", "", 'Planning', 'Switch the TV on with', ["script", "switch", "remote", "media_player"],
     "FOOODIE_TV_ON"),
    ("pantry", "bool", False, 'Shopping', 'Pantry', None, "FOOODIE_PANTRY"),
    # shopping at retailers (retailers.py): only through Home Assistant, only into the cart; offered in Germany only
    ("retailers", "retailers", [], 'Shopping', 'Shopping at retailers', None, None),
    ("retailer_todo", "todo", "", 'Shopping', 'To-do list for retailers', None, None),
    ("retailer_script", "entity", "", 'Shopping', 'Own script for retailers', ["script"], None),
    ("home_network_write", "choice", "only_with_key", 'Storage & security', 'Changes from the home network', ["all", "only_with_key"], None),
    ("nas_folder", "storage_place", "", "Storage & security", 'Network storage', None, "FOOODIE_NAS"),
    ("nas_mode", "choice", "if_full", "Storage & security", 'Move pictures there', ["never", "if_full", "always"], "FOOODIE_NAS_MODE"),
    ("nas_from_mb", "number", 1024, "Storage & security", '“When full” means less than', (100, 100000), "FOOODIE_NAS_FROM_MB"),
    ("ai_ha", "ha_ai", "", "AI", 'AI from Home Assistant', None, "AI_HA_ENTITY"),
    ("ai_providers", "providers", [], "AI", 'More AI providers', None, None),
    ("voice_assistant", "choice", "off", "Language", 'Voice assistant (Assist)',
     ["off", "on"], None),
    ("ai_images", "choice", "off", 'AI', 'AI images', ["auto", "home_assistant", "providers", "custom", "pollinations",
                                                                                    "off"], "AI_IMAGES"),
    ("image_server", "text", "", 'AI', 'Own image server', None, "IMAGE_SERVER"),
    ("image_server_kind", "choice", "a1111", 'AI', 'Kind of image server', ["a1111", "fooocus", "openai"], "IMAGE_SERVER_KIND"),
]
# a small note under a setting's short label (translated like the label)
NOTES = {
    "only_listed_users": 'Everyone else sees “No access”',
    "admins": 'Fix dishes without a vote, clear days',
    "max_meat_days": 'AI plan',
    "fish_friday": 'If there are fish recipes',
    "repeat_after_days": 'Days at the earliest (AI plan)',
    "same_kind_gap": 'Days at the earliest – burger, soup, curry …',
    "only_main_dishes": 'No cakes, desserts or sides',
    "weekday_effort": 'AI plan',
    "weekday_cost": 'AI plan',
    "search_recipes": 'Imports the best-rated matching recipe',
    "draw_days_before": 'This many days before',
    "thaw_remind": 'In the evening: thawing for the next day, marinating or soaking days ahead',
    "shopping_check": "When something for the next day hasn't been bought yet",
    "shopping_list": 'Ingredients are added there',
    "fresh_later": 'Meat, fish, bread, salad, fresh herbs and short-lived dairy come onto the list automatically shortly '
                   'before the day they are cooked or prepared',
    "home_days": 'A button per day: everything for it is at home, the day does not come onto the shopping list again',
    "notify": 'Found in Home Assistant',
    "timer_announce": 'Through Home Assistant when a timer rings',
    "timer_speakers": 'Volume for the announcement – the volume before is set back',
    "timer_push": 'Sounds even in silent mode; volume per person on iPhone/iPad',
    "timer_tts": 'Voice, language and speed are set in Home Assistant; empty: the first one',
    "timer_script": 'Gets label and message',
    "print_script": 'Prints the shopping list, e.g. script.print_shopping_list',
    "printer": 'For recipes and the shopping list – IP address, or “Find printer” in the setup',
    "tv_cast": 'A media player',
    "pantry": 'Stock, scanning, minimum stock',
    "retailers": 'Puts the shopping list into the cart – through Home Assistant only',
    "retailer_todo": 'e.g. Bring!',
    "retailer_script": 'Gets the item list',
    "home_network_write": 'Without Home Assistant',
    "nas_folder": 'Set up in HA: Settings → System → Storage → Add network storage, usage “Share”',
    "nas_from_mb": 'MB free',
    "ai_ha": 'Uses the keys stored in HA – Fooodie never sees them',
    "ai_providers": 'Asked in this order',
    "voice_assistant": "“What's for dinner today?”, cooking step by step, shopping list",
    "ai_images": 'For recipes without a photo',
    "image_server": 'e.g. http://imageserver.local:7860',
}
current: dict[str, Any] = {}
# shown only while this switch is on – or, as "key=value", while that setting has this value (the card hides them,
# settings stay as they are)
REQUIRES = {"timer_speakers": "timer_announce", "timer_push": "timer_announce", "timer_tts": "timer_announce",
            "timer_script": "timer_announce", "vote_time": "vote_remind", "thaw_time": "thaw_remind",
            "shopping_time": "shopping_check", "nas_mode": "nas_folder", "nas_from_mb": "nas_folder",
            "image_server": "ai_images=custom", "image_server_kind": "ai_images=custom", "tv_switch_on": "tv_cast",
            "retailer_todo": "retailers", "retailer_script": "retailers",
            "fresh_days": "fresh_later"}
# shown only with “Advanced” switched on (at the top of the settings)
ADVANCED = {"timer_tts", "timer_script", "repeat_after_days", "same_kind_gap", "only_main_dishes", "weekday_effort",
            "weekday_cost", "side_not_in_a_row", "tv_cast", "tv_switch_on", "print_script", "printer", "retailer_script",
            "home_network_write", "nas_folder", "nas_mode", "nas_from_mb"}
# Only the app has a network share (/share), a direct port and a Supervisor – the integration leaves these out
APP_ONLY = {"nas_folder", "nas_mode", "nas_from_mb", "home_network_write"}


def _set_env(key, value):
    e = next((x[6] for x in LIST if x[0] == key), None)
    if not e:
        return
    if isinstance(value, bool):
        runtime.put(e, "true" if value else "false")
    elif isinstance(value, list):
        runtime.put(e, ",".join(value))
    else:
        runtime.put(e, value)
    if e == "FOOODIE_NAS":                   # the NAS folder's real path is taken in now, not when first used (F18)
        import recipe_import
        recipe_import.trust_nas()            # a reload (export) keeps a path trusted before; only a save resolves anew


def _names(x):
    return {str(n).strip() for n in x if str(n).strip()} if isinstance(x, list) else set()


def in_both(voters, read_only):
    """People listed both in voters and in read_only: plan.access() gives them the voter rights, so “May only view”
    would have no effect for them – such a combination is refused when it is saved."""
    return sorted(_names(voters) & _names(read_only))


# Features new installs start with switched off (0.9.3.3): an install from before keeps what it had – the old default is
# stored for it once (defaults_version), so nothing changes for it without the admin.
DEFAULTS_VERSION = 2
_unsaved: dict[str, Any] = {}
OLD_DEFAULTS = {"search_recipes": True, "vote_remind": True, "thaw_remind": True, "shopping_check": True, "ai_images": "auto"}


def _defaults_migrate():
    """Once: an install from before (settings stored) gets the old defaults stored; a new one writes nothing at start –
    its mark goes along with the admin's first save (so a start never creates the settings file before the app took
    the old ones over from the Supervisor)."""
    if max(current.get("defaults_version") or 0, _unsaved.get("defaults_version") or 0) >= DEFAULTS_VERSION:
        return
    # nothing stored: a new install – an install in use always has its people stored (nobody can plan without them),
    # so this needs no look into the database (which may be locked or busy right at start)
    if not any(k != "defaults_version" for k in current):
        _unsaved["defaults_version"] = DEFAULTS_VERSION
        return
    # an old default only where nothing else decides: not stored, not waiting to be stored, not set in the app's
    # environment (AI_IMAGES=off)
    env = {x[0]: x[6] for x in LIST}
    keep = {k: v for k, v in OLD_DEFAULTS.items()
            if k not in current and k not in _unsaved and not (env.get(k) and runtime.get(env[k]))}
    new = {**keep, "defaults_version": DEFAULTS_VERSION}
    import options
    if not options.save(new):            # not stored (file not writable): it goes along with the next save of the admin,
        _unsaved.update({k: v for k, v in new.items() if k not in _unsaved})   # so a new install is never taken for an old one
    current.update(new)


def load():
    """At start: read the settings of the app (own file; the first time taken over from the HA app configuration)."""
    import options
    stored = options.read(OPTIONS)
    for key in set(current) - set(stored):       # never empty in between: a request meanwhile would see the defaults
        del current[key]
    current.update(stored)
    if not options.problem():                    # a damaged file is no new install
        _defaults_migrate()
    current.update({k: v for k, v in _unsaved.items() if k != "defaults_version"})   # what waits to be stored applies
    both = in_both(current.get("voters"), current.get("read_only"))
    if both:
        print(_("Settings: %s listed both in voters and in read_only – they keep the voter rights until they are removed "
                "from one of the two lists") % ", ".join(both), flush=True)


def export():
    """Integration: read the stored settings again and hand them to the core (runtime) – the app does this from
    options.json at start (server._options_load). A value that is gone goes back to its default."""
    before = dict(current)
    load()
    for k, v in current.items():
        if v not in (None, ""):
            _set_env(k, v)
    for k, v in before.items():
        if v not in (None, "") and current.get(k) in (None, ""):
            _set_env(k, next((x[2] for x in LIST if x[0] == k), ""))


_looked = {"ts": float("-inf")}
# what was wrong, until every setting of the file read again applies
_opening: dict[str, str | None] = {"problem": None}
LOOK_AGAIN = 10          # seconds until a damaged settings file is read once more (somebody may have repaired it)


def problem() -> str | None:
    """None or what is wrong with the settings file (options.problem). As soon as it can be read again, it applies."""
    if _wrong() and time.monotonic() - _looked["ts"] > LOOK_AGAIN and _apply_lock.acquire(blocking=False):
        try:                                       # (not while somebody saves or another request looks already)
            _looked["ts"] = time.monotonic()
            _open_again()
        finally:
            _apply_lock.release()
    return _wrong()


def _wrong() -> str | None:
    import options
    return options.problem() or _opening["problem"]          # in this order: the first goes before all values are set


def _open_again() -> None:
    """Read the file once more. Nobody gets in before the people and rights in it apply, too."""
    import options
    was = _opening["problem"] = _wrong()
    export()
    _opening["problem"] = None
    if was == "nothing" and not options.problem() and value("voice_assistant") == "on":
        import assist
        runtime.spawn(assist.setup, True, False)             # it was off, as its switch could not be read


def restore() -> None:
    """An admin brings back the last good state of a damaged settings file."""
    import options
    with _apply_lock:
        options.restore()
        _open_again()


def anew() -> None:
    """An admin starts with empty settings: neither the file nor its copy can be read."""
    import options
    with _apply_lock:
        options.anew()
        _open_again()


def nobody() -> bool:
    """Nobody is entered although Fooodie is in use: its settings are lost. A new installation is not meant."""
    import db
    import options
    return not any(_in_force(key) for key in options.PEOPLE) and options.in_use(db.PATH)


def close_again() -> bool:
    """Whether only the people entered may see Fooodie is lost, too: as soon as there are some, rather yes."""
    return "only_listed_users" not in current and nobody()


def value(key):
    if key in current and current[key] not in (None, ""):
        return current[key]
    return next(x[2] for x in LIST if x[0] == key)


# While the settings form is built, every list of Home Assistant is asked for once (speakers, TVs, scripts, AI, to-do
# lists all read /states): the form opens in a fraction of the time. Outside form() nothing is kept.
_form_cache = threading.local()


def _ha_get(path):
    import ha
    cache = getattr(_form_cache, "answers", None)
    if cache is None:
        return ha.call(path, timeout=10)
    if path not in cache:                      # a failure counts too: the next field does not wait for it again
        try:
            cache[path] = ha.call(path, timeout=10)
        except ha.ERRORS as e:
            cache[path] = e
    if isinstance(cache[path], Exception):
        raise cache[path]
    return cache[path]


def _phones():
    """notify services of the HA companion app (mobile_app_…) -> [[service, label]]"""
    import ha
    if not ha.available():
        return []
    for d in _ha_get("/services") or []:
        if d.get("domain") == "notify":
            return [[n, n.replace("mobile_app_", "").replace("_", " ").strip().title()]
                    for n in sorted(d.get("services") or {}) if n.startswith("mobile_app_")]
    return []


def _ha_ai():
    """AI task entities in HA (Google, OpenAI, Claude, Ollama … integrations) -> [[entity_id, name]]"""
    import ha
    if not ha.available():
        return []
    return [[z["entity_id"], (z.get("attributes") or {}).get("friendly_name") or z["entity_id"]]
            for z in _ha_get("/states") or [] if z.get("entity_id", "").startswith("ai_task.")]


def _storage_places():
    """network storage mounted in HA with usage “Share” appears under /share/<name>"""
    try:
        return [["/share/%s/fooodie" % n, n] for n in sorted(os.listdir("/share"))
                if not n.startswith(".") and os.path.isdir(os.path.join("/share", n))]
    except OSError:
        return []


def _ollama_models():
    import providers
    url = runtime.get("OLLAMA_URL") or value("ollama_url") or ""
    return [[m, m] for m in providers.models(url)] if url else []          # not reachable: none, so free text


def _todo_lists():
    """To-do lists in HA plus Einkaufsliste when its services are available."""
    import ha
    if not ha.available():
        return []
    lists = [[z["entity_id"], (z.get("attributes") or {}).get("friendly_name") or z["entity_id"]]
             for z in _ha_get("/states") or [] if z.get("entity_id", "").startswith("todo.")]
    try:
        services = {d.get("domain"): set((d.get("services") or {}).keys()) for d in _ha_get("/services") or []}
    except ha.ERRORS:                     # the to-do lists are still offered
        services = {}
    if {"get_items", "add_item", "check_item"} <= services.get("einkaufsliste", set()):
        lists.append(["einkaufsliste", "Einkaufsliste (HACS)"])
    return lists


def _entities(domains):
    """Entities of these domains in HA with their friendly names -> [[entity_id, name]] (for TV and print script)."""
    import ha
    if not ha.available():
        return []
    prefixes = tuple("%s." % d for d in domains)
    return sorted(([z["entity_id"], (z.get("attributes") or {}).get("friendly_name") or z["entity_id"]]
                   for z in _ha_get("/states") or [] if z.get("entity_id", "").startswith(prefixes)), key=lambda x: x[1].lower())


def _unreachable_players(chosen=()):
    """Media players Home Assistant cannot play on right now (switched off, their app or bridge away) – and chosen
    speakers it does not know at all (any more)."""
    import ha
    if not ha.available():
        return []
    try:
        states = {str(z.get("entity_id", "")): z.get("state") for z in _ha_get("/states") or []}
    except ha.ERRORS:
        return []
    away = [e for e, s in states.items() if e.startswith("media_player.") and s == "unavailable"]
    return away + [e for e in chosen if e.startswith("media_player.") and e not in states]


CATEGORIES = ["People", "Planning", "Voting", "Reminders", "Shopping", "AI", "Import", "Language", "Storage & security"]

def _people():
    import ha_users
    return ha_users.people()


SOURCES = {"people": _people, "todo": _todo_lists, "phones": _phones, "ha_ai": _ha_ai, "storage_place": _storage_places, "model": _ollama_models}


def form():
    _form_cache.answers = {}
    try:
        return _form()
    finally:
        _form_cache.answers = None


def _form():
    import ha
    import retailers

    fields, values = [], {}
    for k, t, s, g, b, a, _env in LIST:
        if k in APP_ONLY and runtime.integration():
            continue
        f = {"key": k, "field_type": t, "default": s, "group_name": _(g), "category": g, "text": _(b),
             "classify": a if isinstance(a, list) else None, "limits": a if isinstance(a, tuple) else None,
             "requires": REQUIRES.get(k), "advanced": k in ADVANCED, "note": _(NOTES[k]) if k in NOTES else ""}
        if k.startswith("retailer") and not retailers.offered():   # only where a retailer serves (for now Germany)
            continue
        if k == "retailers":                     # every retailer with its state (installed, signed in …)
            found = retailers.status({x: value(x) for x in ("retailers", "retailer_todo", "retailer_script")}, ask=_ha_get)
            f["classify"] = [[r["id"], r["name"]] for r in found]
            f["retailers"] = found
        if k == "shopping_list":
            f["info_url"] = ("https://my.home-assistant.io/redirect/hacs_repository/"
                             "?owner=misterm2310&repository=einkaufslisten-card&category=integration")
        if t in SOURCES:
            try:
                f["classify"] = SOURCES[t]()
            except ha.ERRORS:              # HA not reachable: no choices
                f["classify"] = []
        if k == "retailer_todo":                 # a real to-do list only (todo.add_item), not the Einkaufsliste integration
            own = retailers.own_list()           # and not the shopping list itself: its lines would come back onto it
            f["classify"] = [x for x in f["classify"] or [] if str(x[0]).startswith("todo.") and x[0] != own]
        if t == "speakers":                      # media players of HA, each with its volume
            try:
                f["classify"] = _entities(a)
            except ha.ERRORS:              # HA not reachable: none offered
                f["classify"] = []
            # what Home Assistant cannot play on right now (switched off, its app or bridge away): marked in the list
            chosen = value(k)
            f["away"] = _unreachable_players([str(x).split("=")[0] for x in chosen] if isinstance(chosen, list) else [])
        if t == "push_people":                   # who may plan – a kiosk (may only view) never gets a push
            f["classify"] = [[n, n] for n in _in_force("voters")]
            import api                     # the phones in force (also those only in the app's options)
            f["phones"] = sorted(api.phones())
        if t == "entity":                        # entity from HA (friendly names); free text stays possible
            f["domains"] = a
            try:
                f["classify"] = _entities(a)
            except ha.ERRORS:              # HA not reachable: free text only
                f["classify"] = []
        if t == "providers":                     # AI providers: keys never leave the app
            import providers
            f["kinds"] = {k: list(v) for k, v in providers.KINDS.items()}
            values[k] = providers.for_browser()
            fields.append(f)
            continue
        if t == "secret":                       # keys never leave the app – only whether one is stored
            f["is_set"] = bool(value(k))
            values[k] = ""
        elif k == "ai_images":                   # the value in force: AI_IMAGES of the app's environment wins over the stored one
            import image_ai
            values[k] = image_ai.away()
        else:
            values[k] = value(k)
        fields.append(f)
    used = {f["category"] for f in fields}             # no empty tab (the integration has no storage settings)
    return {"fields": fields, "values": values, "categories": [[k, _(k)] for k in CATEGORIES if k in used],
            "damaged": problem() is not None}


def _check(k, v):
    entry = next((x for x in LIST if x[0] == k and not (k in APP_ONLY and runtime.integration())), None)
    if not entry:
        raise ValueError(_('Unknown setting: %s') % k)
    field_type, text, a = entry[1], entry[4], entry[5]
    if field_type == "providers":
        import providers
        return providers.merge(v, providers.items())
    if field_type == "bool":
        return bool(v)
    if field_type == "number":
        n = int(v)
        if a and not a[0] <= n <= a[1]:
            raise ValueError(_("%s: allowed %d to %d") % (_(text), a[0], a[1]))
        return n
    if field_type == "choice":
        if v not in a:
            raise ValueError(_('%s: invalid') % _(text))
        return v
    if field_type == "clock":
        h, m = str(v).split(":")
        if not (0 <= int(h) < 24 and 0 <= int(m) < 60):
            raise ValueError(_('%s: time hh:mm') % _(text))
        return "%02d:%02d" % (int(h), int(m))
    if field_type == "days":
        return [t for t in DAYS if t in (v or [])]
    if field_type == "retailers":
        import retailers
        return retailers.check_choice(v)
    if k == "retailer_script":                # a script only – Fooodie calls nothing else for a retailer
        import retailers
        return retailers.check_script(v)
    if k == "retailer_todo":
        import retailers
        return retailers.check_todo(v)
    if field_type in ("speakers", "push_people"):     # ["name=volume"], the volume 1–100
        res = []
        for entry in v or []:
            name, _sep, level = str(entry).partition("=")
            if name.strip():
                try:
                    n = max(1, min(100, int(level)))
                except ValueError:
                    raise ValueError(_('%s: volume 1 to 100') % _(text)) from None
                res.append("%s=%d" % (name.strip(), n))
        return res
    if field_type in ("items", "phones", "people"):
        return [str(x).strip() for x in (v or []) if str(x).strip()]
    return str(v or "").strip()


_apply_lock = threading.Lock()


def apply(new):
    """Admin change: check, apply right away and store in the app's settings file. One change at a time: two admins
    saving at once could each pass the check against the other's old lists (Kim in “May plan” here, in “May only view”
    there) and both be stored."""
    import options
    if problem():
        raise options.Damaged()
    checked = {k: _check(k, v) for k, v in (new or {}).items()}
    if "voters" in checked and not checked["voters"]:
        raise ValueError(_('At least one person must be allowed to plan.'))
    if "admins" in checked and not checked["admins"]:
        raise ValueError(_('At least one admin must remain.'))
    with _apply_lock:
        if "voters" in checked or "read_only" in checked:
            pair = {k: checked[k] if k in checked else _in_force(k) for k in ("voters", "read_only")}
            both = in_both(pair["voters"], pair["read_only"])
            if both:
                raise ValueError(_('%s cannot both plan and only view – remove them from “May plan and vote” or from “May only view”.')
                                 % ", ".join(both))
            # both lists are stored together, as checked: a save that failed earlier (the file not writable) left the
            # other list in memory only – merged into the old file it could store a name in both
            checked = {**checked, **pair}
        if "retailer_todo" in checked or "shopping_list" in checked:   # as both will be after this save (under the lock)
            import retailers
            pair = {"retailer_todo": checked["retailer_todo"] if "retailer_todo" in checked else value("retailer_todo"),
                    "shopping_list": checked["shopping_list"] if "shopping_list" in checked else retailers.own_list()}
            retailers.check_destination(pair["retailer_todo"], pair["shopping_list"])
            # both are stored together, as checked: one held in memory only after a failed save must not meet the
            # other's old value in the file
            checked = {**checked, **pair}
        if any(key in checked for key in options.PEOPLE) and "only_listed_users" not in checked and close_again():
            checked["only_listed_users"] = True              # what applied before is not known: rather closed
        waited = options.updating()
        saved = options.save({**_unsaved, **checked})
        if saved:
            _unsaved.clear()
        else:                            # not stored either: the waiting migration values take the admin's choice
            _unsaved.update({k: v for k, v in checked.items() if k in _unsaved})
        current.update(checked)
        # only_listed_users first: nobody else gets in between it and the people
        for k, v in sorted(checked.items(), key=lambda item: item[0] != "only_listed_users"):
            _set_env(k, v)
        if waited and saved:                 # with this save the old settings came, too
            export()
        if "nas_folder" in checked:          # the admin saved it (perhaps the same path, after moving the share)
            import recipe_import
            recipe_import.trust_nas(again=True)
    return {"ok": True, "saved": saved, "values": form()["values"]}


def _in_force(key):
    """A people list as the app uses it right now: its environment variable (set from the stored settings or, without
    a stored value, from the app's configuration) – not the empty default of a setting never stored."""
    env = next(x[6] for x in LIST if x[0] == key)
    return [w.strip() for w in str(runtime.get(env, "") or "").split(",") if w.strip()]


def _supervisor_save(checked):
    """Write options permanently into the app configuration (needs hassio_api). Without Supervisor (tests): only in memory."""
    token = runtime.get("SUPERVISOR_TOKEN")
    if not token:
        return False
    header = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    with urllib.request.urlopen(urllib.request.Request("http://supervisor/addons/self/info", headers=header), timeout=15) as r:
        options = json.loads(r.read())["data"]["options"]
    options.update(checked)
    req = urllib.request.Request("http://supervisor/addons/self/options", json.dumps({"options": options}).encode(), header, method="POST")
    with urllib.request.urlopen(req, timeout=15) as r:
        r.read()
    return True


def _start() -> None:
    """The app hands its settings over before this (server._options_load). It could not read them then: they are all set
    again with the first look, even if the file can be read by now."""
    import options
    _opening["problem"] = options.problem()
    load()


_start()
