# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""One-time move of data written by Fooodie 0.7.0 and earlier to the English names used since 0.8.0.

Up to 0.7.0 tables, columns, stored values, setting names and files under /data had German names. Every step here
only acts when the old name is still there and the new one is not, so it is safe to run on every start. The database
is copied before anything in it is changed (``<database>.before-0.8.0``); nothing is deleted.
"""
import json
import os
import re
import shutil
import sqlite3
import runtime

BACKUP_SUFFIX = ".before-0.8.0"

# old table -> (new table, {old column: new column})
TABLES = {
    "rezepte": ("recipes", {"titel": "title", "quelle": "source", "bild": "image", "portionen": "servings", "minuten": "minutes",
                            "zutaten": "ingredients", "schritte": "steps", "herkunft": "origin", "hinweis": "hint",
                            "erstellt": "created", "schritt_bilder": "step_images", "art": "kind", "aufwand": "effort",
                            "kosten": "cost", "einstufung": "classification", "gruppen_geprueft": "groups_checked"}),
    "bewertungen": ("ratings", {"rezept_id": "recipe_id", "wer": "who", "datum": "date", "sterne": "stars", "zeit": "ts"}),
    "vorlieben": ("preferences", {"wer": "who", "art": "kind", "wert": "value", "zeit": "ts"}),
    "erinnert": ("reminded", {"art": "kind", "datum": "date"}),
    "gaenge": ("courses", {"datum": "date", "art": "kind", "rezept_id": "recipe_id", "wer": "who", "zeit": "ts"}),
    "aktivitaeten": ("activities", {"rezept_id": "recipe_id", "haeufigkeit": "frequency", "wochentage": "weekdays",
                                    "reihenfolge": "position"}),
    "zutat_zeile": ("ingredient_line_cache", {"roh": "raw", "sprache": "language", "neu": "new", "zeit": "ts"}),
    "gemerkt": ("remembered", {"wer": "who", "wert": "value"}),
    "api_schluessel": ("api_keys", {"wer": "who", "recht": "permission", "erstellt": "created", "zuletzt": "last_used"}),
    "abstimmungen": ("polls", {"von": "author", "ende": "end_date", "zeit": "ts", "nur": "only"}),
    "plaene": ("plans", {"art": "kind", "von": "author", "ende": "end_date", "zeit": "ts"}),
    "vorschlaege": ("suggestions", {"datum": "date", "rezept_id": "recipe_id", "von": "author", "zeit": "ts", "quelle": "source",
                                    "notiz": "note", "fest": "fixed"}),
    "stimmen": ("votes", {"vorschlag_id": "suggestion_id", "wer": "who", "wert": "value", "zeit": "ts"}),
    "freigaben": ("approvals", {"wer": "who", "zeit": "ts"}),
    "vorrat": ("pantry", {"ist_vorrat": "staple", "alle": "used_up"}),
    "abteilung_gemerkt": ("section_memory", {"abteilung": "section"}),
    "uebernommen": ("shopped", {"datum": "date", "rezept_id": "recipe_id", "zeit": "ts"}),
    "kommentare": ("comments", {"rezept_id": "recipe_id", "wer": "who", "schritt": "step", "zeit": "ts"}),
    "lern_log": ("learn_log", {"zeit": "ts", "datum": "date", "rezept_id": "recipe_id", "art": "kind", "wer": "who", "grund": "reason"}),
    "filter": ("filter", {"beschreibung": "description", "regel": "rule", "gruppe": "group_name", "reihenfolge": "position",
                          "vorausgewaehlt": "preselected", "geaendert": "changed", "regel_alt": "rule_old"}),
    "rezept_tags": ("recipe_tags", {"rezept_id": "recipe_id", "passt": "fits", "quelle": "source", "zeit": "ts"}),
    "produkte": ("products", {"marke": "brand", "zutat": "ingredient", "menge": "amount", "einheit": "unit",
                              "haltbar_tage": "shelf_life_days", "zeit": "ts"}),
    "bestand": ("stock", {"zutat": "ingredient", "menge": "amount", "einheit": "unit", "ablauf": "expiry", "zeit": "ts",
                          "wer": "who"}),
    "mindest": ("min_stock", {"zutat": "ingredient", "menge": "amount", "einheit": "unit"}),
    "gekocht": ("cooked", {"datum": "date", "rezept_id": "recipe_id", "zeit": "ts"}),
    "importe": ("imports", {"wer": "who", "rezept_id": "recipe_id", "fehler": "error", "zeit": "ts"}),
}

DAYS = {"Mo": "Mon", "Di": "Tue", "Mi": "Wed", "Do": "Thu", "Fr": "Fri", "Sa": "Sat", "So": "Sun"}

# rules of the built-in filters
FILTER_RULES = {"mittag": "main_dish", "fleisch": "meat", "fisch": "fish", "schnell": "fast", "einfach": "simple",
                "guenstig": "cheap", "gut": "good", "lange": "long"}

# stored values (new table, new column) -> {old value: new value}
VALUES = {
    ("recipes", "status"): {"vorschau": "preview", "ohne_quelle": "without_source", "import_fehler": "import_error",
                            "aktivitaet": "activity", "uebernahme": "takeover"},
    ("recipes", "origin"): {"aktivitaet": "activity", "selbst": "self"},
    ("recipes", "kind"): {"haupt": "main", "suess": "sweet", "beilage": "side", "fruehstueck": "breakfast", "sonstiges": "other",
                          "aktivitaet": "activity"},
    ("recipes", "effort"): {"einfach": "simple", "mittel": "medium", "aufwendig": "elaborate"},
    ("recipes", "cost"): {"guenstig": "cheap", "mittel": "medium", "teuer": "expensive"},
    ("recipes", "classification"): {"regel": "rule", "ki": "ai", "hand": "manual", "suche": "search"},
    ("suggestions", "source"): {"hand": "manual", "ki": "ai", "aenderung": "change", "sprache": "voice", "suche": "search"},
    ("suggestions", "author"): {"KI": "AI"},
    ("votes", "value"): {"ja": "yes", "nein": "no", "unbedingt": "must"},
    ("preferences", "kind"): {"allergie": "allergy", "mag_nicht": "dislike"},
    ("courses", "kind"): {"vorspeise": "starter", "beilage": "side", "nachtisch": "dessert"},
    ("reminded", "kind"): {"abstimmen": "vote", "auftauen": "thaw", "einkauf": "shopping"},
    ("plans", "kind"): {"hand": "manual", "ki": "ai"},
    ("learn_log", "kind"): {"abgelehnt": "rejected", "abgelehnt_hand": "rejected_manual", "ersetzt": "replaced",
                            "entfernt": "removed", "gewaehlt": "chosen", "angenommen": "accepted", "grund": "reason"},
    ("filter", "rule"): FILTER_RULES,
    ("filter", "rule_old"): FILTER_RULES,
    ("recipe_tags", "source"): {"ki": "ai", "hand": "manual", "regel": "rule"},
    ("imports", "status"): {"wartet": "waiting", "laeuft": "running", "fertig": "done", "fehler": "error"},
    ("api_keys", "permission"): {"voll": "full", "lesen": "read"},
    ("remembered", "name"): {"sprache": "language", "sortierung": "sorting", "ansicht": "view", "kochbilder": "cook_images",
                             "kochquer": "cook_landscape", "portionen": "servings", "tage": "days",
                             "filter_rezepte": "filter_recipes", "einkauf_fuer": "shopping_for", "einrichtung": "setup",
                             "filter_angelegt": "filter_created", "aktivitaeten_angelegt": "activities_created"},
}

# settings: old name -> new name, and per new name {old value: new value}
SETTING_KEYS = {
    "waehler": "voters", "nur_lesen": "read_only", "nur_eingetragene": "only_listed_users", "tage": "days",
    "max_fleisch_tage": "max_meat_days", "fleisch_nicht_hintereinander": "meat_not_in_a_row",
    "beilage_nicht_hintereinander": "side_not_in_a_row", "fisch_freitag": "fish_friday", "veggie_tag": "veggie_day",
    "wiederholen_nach_tagen": "repeat_after_days", "gleiche_art_abstand": "same_kind_gap", "nur_hauptgerichte": "only_main_dishes",
    "werktags_aufwand": "weekday_effort", "werktags_kosten": "weekday_cost", "rezepte_suchen": "search_recipes",
    "entscheidung": "decision", "los_tage_vorher": "draw_days_before", "abstimmen_erinnern": "vote_remind",
    "abstimmen_uhrzeit": "vote_time", "auftauen_erinnern": "thaw_remind", "auftauen_uhrzeit": "thaw_time",
    "einkauf_pruefen": "shopping_check", "einkauf_uhrzeit": "shopping_time", "einkaufsliste": "shopping_list",
    "kein_einkauf_tage": "no_shopping_days", "benachrichtigen": "notify", "druck_skript": "print_script",
    "tv_einschalten": "tv_switch_on", "vorrat": "pantry", "heimnetz_schreiben": "home_network_write", "nas_ordner": "nas_folder",
    "nas_modus": "nas_mode", "nas_ab_mb": "nas_from_mb", "ki_ha": "ai_ha", "ki_anbieter": "ai_providers",
    "sprachassistent": "voice_assistant", "ki_bilder": "ai_images", "bild_server": "image_server",
    "bild_server_art": "image_server_kind", "ollama_modell": "ollama_model",
}
SETTING_VALUES = {
    "veggie_day": dict({"kein": "none"}, **DAYS),
    "weekday_effort": {"einfach": "simple", "mittel": "medium", "egal": "any"},
    "weekday_cost": {"guenstig": "cheap", "mittel": "medium", "egal": "any"},
    "decision": {"mehrheit": "majority", "alle": "all"},
    "home_network_write": {"alle": "all", "nur_mit_schluessel": "only_with_key"},
    "nas_mode": {"nie": "never", "wenn_voll": "if_full", "immer": "always"},
    "voice_assistant": {"aus": "off", "an": "on"},
    "ai_images": {"anbieter": "providers", "eigener": "custom", "aus": "off"},
}
PROVIDER_FIELDS = {"art": "kind", "modell": "model", "schluessel": "key"}
PROVIDER_KINDS = {"kompatibel": "compatible"}

# voice assistant (files <code>_assist.json written by the AI): intents and slot names
INTENTS = {"essen": "meal", "woche": "week", "zutaten": "ingredients", "kochen": "cook", "weiter": "next", "zurueck": "back",
           "nochmal": "retry", "ende": "end", "einkauf": "shopping", "vorrat": "pantry", "planen": "plan_days", "tauschen": "swap",
           "unbedingt": "must", "dafuer": "vote_for", "dagegen": "vote_against"}
SLOTS = {"tag": "day", "gericht": "dish", "zutat": "ingredient"}


def _log(text):
    print("Migration: " + text, flush=True)


def _tables(con):
    return {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _columns(con, table):
    return [r[1] for r in con.execute('PRAGMA table_info("%s")' % table)]


def needs_database(con):
    """True if the database still has a table or column with a German name."""
    tables = _tables(con)
    if any(old in tables and old != new for old, (new, _c) in TABLES.items()):
        return True
    return "filter" in tables and "regel" in _columns(con, "filter")


def database(con, path=None):
    """Rename old tables/columns and translate stored values. Copies the database file first."""
    if not needs_database(con):
        return False
    if path and path != ":memory:" and os.path.exists(path) and not os.path.exists(path + BACKUP_SUFFIX):
        backup = sqlite3.connect(path + BACKUP_SUFFIX)
        with backup:
            con.backup(backup)
        backup.close()
        _log("database copied to %s" % (path + BACKUP_SUFFIX))
    con.execute("BEGIN")
    try:
        tables = _tables(con)
        for old, (new, columns) in TABLES.items():
            if old not in tables:
                continue
            if old != new:
                if new in tables:
                    if con.execute('SELECT COUNT(*) FROM "%s"' % new).fetchone()[0]:
                        _log("both %s and %s exist and %s is not empty – left unchanged" % (old, new, new))
                        continue
                    con.execute('DROP TABLE "%s"' % new)
                con.execute('ALTER TABLE "%s" RENAME TO "%s"' % (old, new))
            present = _columns(con, new)
            for a, b in columns.items():
                if a in present and b not in present:
                    con.execute('ALTER TABLE "%s" RENAME COLUMN "%s" TO "%s"' % (new, a, b))
        tables = _tables(con)
        for (table, column), mapping in VALUES.items():
            if table in tables and column in _columns(con, table):
                for a, b in mapping.items():
                    con.execute('UPDATE "%s" SET "%s"=? WHERE "%s"=?' % (table, column, column), (b, a))
        if "imports" in tables:
            con.execute("UPDATE imports SET text='@@FILES@@' || substr(text, 12) WHERE text LIKE '@@DATEIEN@@%'")
            con.execute("UPDATE imports SET text='@@FILES_GONE@@' WHERE text='@@DATEIEN_WEG@@'")
        if "activities" in tables:
            for rid, days in con.execute("SELECT id, weekdays FROM activities").fetchall():
                if days:
                    con.execute("UPDATE activities SET weekdays=? WHERE id=?",
                                (",".join(DAYS.get(d, d) for d in days.split(",")), rid))
        if "remembered" in tables:
            view = {"woche": "week", "liste": "list", "kalender": "calendar"}
            for who, name, value in con.execute("SELECT who, name, value FROM remembered WHERE name='view'").fetchall():
                try:
                    v = json.loads(value)
                except (TypeError, ValueError):
                    continue
                if v in view:
                    con.execute("UPDATE remembered SET value=? WHERE who=? AND name=?", (json.dumps(view[v]), who, name))
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    _log("database tables and values renamed")
    return True


def old_key_hashes(con):
    """API and device keys of 0.7.0 were stored as SHA-256 (64 hex characters); since 0.8.0 they are PBKDF2 hashes with
    a pepper (keys.py). The old hashes cannot be converted without the keys: device keys are removed (the card gets a new
    one through the Home Assistant login), API keys stay visible but invalid until an admin creates them again."""
    if "api_keys" not in _tables(con):
        return 0
    rows = con.execute("SELECT id, name, permission FROM api_keys WHERE length(hash) = 64").fetchall()
    for rid, name, permission in rows:
        if permission == "person":
            con.execute("DELETE FROM api_keys WHERE id=?", (rid,))
        else:
            con.execute("UPDATE api_keys SET hash=?, name=? WHERE id=?",
                        ("invalid-%d" % rid, ("⚠ %s – invalid since 0.8.0, please create again" % (name or "?"))[:200], rid))
    if rows:
        _log("%d old API/device keys invalidated (they have to be created again)" % len(rows))
    return len(rows)


def settings_dict(d):
    """Settings as stored by 0.7.0 (German names/values) -> current names. Already current entries stay as they are."""
    if not isinstance(d, dict):
        return d
    res = {}
    for k, v in d.items():
        new = SETTING_KEYS.get(k, k)
        if new != k and new in d:
            continue                      # the current name wins
        if new in SETTING_VALUES and isinstance(v, str):
            v = SETTING_VALUES[new].get(v, v)
        if new == "no_shopping_days" and isinstance(v, list):
            v = [DAYS.get(x, x) for x in v]
        if new == "ai_providers" and isinstance(v, list):
            v = [{PROVIDER_FIELDS.get(a, a): (PROVIDER_KINDS.get(b, b) if PROVIDER_FIELDS.get(a, a) == "kind" else b)
                  for a, b in p.items()} if isinstance(p, dict) else p for p in v]
        res[new] = v
    return res


# ---------------------------------------------------------------- voice assistant sentences
def assist_dict(d):
    """<code>_assist.json of 0.7.0 ({"saetze": {intent: [...]}, "tage": [...]}) -> current format."""
    if not isinstance(d, dict) or "saetze" not in d:
        return d
    slot = re.compile(r"\{(%s)\}" % "|".join(SLOTS))
    sentences = {INTENTS.get(k, k): [slot.sub(lambda m: "{%s}" % SLOTS[m.group(1)], s) for s in v] if isinstance(v, list) else v
                 for k, v in (d.get("saetze") or {}).items()}
    res = {("ts" if k == "zeit" else k): v for k, v in d.items() if k not in ("saetze", "tage")}
    res.update(sentences=sentences, days=d.get("tage"))
    return res


def _move(old, new):
    if os.path.exists(old) and not os.path.exists(new):
        os.rename(old, new)
        _log("%s -> %s" % (old, new))
        return True
    return False


def _thumbnails(folder):
    """Small pictures were called <id>_klein.jpg."""
    try:
        names = os.listdir(folder)
    except OSError:
        return
    for n in names:
        if n.endswith("_klein.jpg"):
            _move(os.path.join(folder, n), os.path.join(folder, n[:-len("_klein.jpg")] + "_small.jpg"))


def _rewrite_json(path, convert):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        new = convert(d)
    except (OSError, ValueError, TypeError, RecursionError):       # whoever reads it says so
        return
    if new != d:
        tmp = path + ".new"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(new, f, ensure_ascii=False, indent=1, sort_keys=True)
        _replace(tmp, path)
        _log("%s converted" % path)


def _replace(tmp, path, tries=5):
    """os.replace – on Windows a just written file can be held open for a moment (virus scanner): then try again."""
    import time
    for i in range(tries):
        try:
            return os.replace(tmp, path)
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.1 * (i + 1))


def files(data=None):
    """Old file and folder names under /data. Only inside the Home Assistant app (or for an explicitly given folder)."""
    if data is None:
        if not runtime.get("SUPERVISOR_TOKEN"):
            return                     # tests and development on a PC: never touch a local /data
        data = "/data"
    if not os.path.isdir(data):
        return
    def j(*p):
        return os.path.join(data, *p)

    updating = j("settings.json.updating")         # until options.read has stored the settings
    if os.path.exists(j("essen.db")) and not os.path.exists(j("fooodie.db")):
        with open(updating, "w", encoding="utf-8"):
            pass
        for e in ("-wal", "-shm"):
            _move(j("essen.db" + e), j("fooodie.db" + e))
        _move(j("essen.db"), j("fooodie.db"))
    # (only with this update: later the people and rights in there are from long ago)
    if os.path.exists(j("einstellungen.json")) and (os.path.exists(updating) or not os.path.exists(j("fooodie.db"))) \
            and not any(map(os.path.lexists, (j("settings.json"), j("settings.json.last")))):
        # in full before it has its name: cut off half way, the next start does it again
        new = j("settings.json.new")
        shutil.copy2(j("einstellungen.json"), new)
        os.chmod(new, 0o600)
        with open(new, "rb+") as f:
            os.fsync(f.fileno())
        _replace(new, j("settings.json"))
        _log("einstellungen.json copied to settings.json")
        _rewrite_json(j("settings.json"), settings_dict)
    _move(j("vorlieben.key"), j("preferences.key"))
    _move(j("bilder"), j("images"))
    _thumbnails(j("images"))
    _move(j("sprachen"), j("languages"))
    try:
        names = os.listdir(j("languages"))
    except OSError:
        names = []
    for n in names:
        if n.endswith(".begriffe.json"):
            _move(j("languages", n), j("languages", n[:-len(".begriffe.json")] + ".glossary.json"))
        elif n.endswith("_assist.json"):
            _rewrite_json(j("languages", n), assist_dict)


def nas(folder):
    """Old folder names on the network storage (pictures and database backups)."""
    if not folder or not os.path.isdir(folder):
        return
    _rename_on_nas(folder, ".", lambda n: {"bilder": "images", "sicherung": "backup"}.get(n))
    _rename_on_nas(folder, "images", lambda n: n[:-len("_klein.jpg")] + "_small.jpg" if n.endswith("_klein.jpg") else None)
    _rename_on_nas(folder, "backup", lambda n: "fooodie-" + n[len("essen-"):] if n.startswith("essen-") and n.endswith(".db") else None)


def _rename_on_nas(nas_folder, child, new_name):
    """Rename what lies in a folder on the share, in that folder opened once without following a link: other apps can
    write there, too. new_name(name) -> the new name or None. A share that fails does not keep the app from starting –
    the next start tries again."""
    import recipe_import            # (not at the top: it reads settings that are not there yet when this module loads)
    where, fd = os.path.join(nas_folder, child), None
    try:
        fd = recipe_import.open_nas(child, nas_folder, readable=True)
        names = set(os.listdir(where if fd is None else fd))
        for old in sorted(names):
            new = new_name(old)
            if new and new not in names:           # (a link at the new name counts, too)
                if fd is None:
                    os.replace(os.path.join(where, old), os.path.join(where, new))
                else:
                    os.replace(old, new, src_dir_fd=fd, dst_dir_fd=fd)
                _log("%s -> %s" % (os.path.join(where, old), new))
    except FileNotFoundError:
        pass                                       # no such folder: nothing old in it
    except OSError as e:
        _log("%s: old names not changed (%s)" % (where, e))
    finally:
        if fd is not None:
            os.close(fd)


# ---------------------------------------------------------------- requests from outside the app
# Scripts, shortcuts and Home Assistant automations written for 0.7.0 may still use the old paths and field names
# (e.g. the barcode scanner automation: POST /api/einkauf/barcode {"code": …, "quelle": …}).
LEGACY_PATHS = {"/karte.js": "/card.js", "/einkauf/barcode": "/shopping/barcode", "/einkauf/fuellen": "/shopping/fill", "/import/sammel": "/import/batch",
                "/rezepte": "/recipes", "/vorschlag": "/suggestion", "/stimme": "/vote", "/abstimmung": "/poll",
                # an own dashboard card of that time sends votes here: every one of them ended in 404
                "/ballot": "/vote"}
LEGACY_FIELDS = {"wer": "who", "quelle": "source", "tage": "days", "datum": "date", "rezept_id": "recipe_id",
                 "vorschlag_id": "suggestion_id", "wert": "value", "schluessel": "key", "absicht": "intent", "tag": "day",
                 "gericht": "dish", "zutat": "ingredient", "geraet": "device", "sprache": "language", "lauf": "run"}


def legacy_path(path):
    """Old API path -> current one (with or without /api in front)."""
    prefix = "/api" if path.startswith("/api/") else ""
    p = path[len(prefix):].rstrip("/")
    if p.startswith("/bild64/"):                     # pictures of 0.7.0 (/bild64/140, /bild64/140_s2) on old dashboards
        return prefix + "/image64/" + p[len("/bild64/"):]
    return prefix + LEGACY_PATHS[p] if p in LEGACY_PATHS else path


def legacy_fields(d):
    """Old field names in a request (JSON body or query, always an object) -> current ones; a current name always wins."""
    for old, new in LEGACY_FIELDS.items():
        if old in d and new not in d:
            d[new] = d.pop(old)
    return d
