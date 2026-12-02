"""Einstellungen der App an einer Stelle: Liste mit Typ, Standard und Beschriftung.

Die gleichen Schlüssel stehen in config.yaml (HA-Konfiguration der App). Admins können sie auch in „Fooodie“ ändern –
dann schreibt die App sie über den Supervisor zurück (bleibt nach Neustart) und übernimmt sie sofort (ohne Neustart).
"""
import json
import os
import urllib.request
from i18n import _

OPTIONEN = os.environ.get("ESSEN_OPTIONEN", "/data/options.json")
TAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]

# (Schlüssel, Typ, Standard, Gruppe, Beschriftung, Auswahl/Grenzen, Umgebungsvariable für den alten Code)
LISTE = [
    ("language", "wahl", "auto", "Language", 'Language', ["auto", "en", "de", "es", "fr", "nl", "it"], None),
    ("waehler", "personen", [], "People", 'May plan and vote', None, "WAEHLER"),
    ("nur_lesen", "personen", [], "People", 'May only view', None, "NUR_LESEN"),
    ("nur_eingetragene", "bool", False, "People", 'Everyone else sees “No access”', None, "NUR_EINGETRAGENE"),
    ("admins", "personen", [], "People", '📌 May decide (fix dishes without a vote, clear days)', None, "ADMINS"),
    ("tage", "zahl", 7, 'Planning', 'Days in the plan (default)', (1, 14), "ESSEN_TAGE"),
    ("max_fleisch_tage", "zahl", 7, 'Planning', 'At most this many meat days per week (AI plan)', (0, 7), None),
    ("fleisch_nicht_hintereinander", "bool", True, 'Planning', 'No meat twice in a row', None, None),
    ("beilage_nicht_hintereinander", "bool", True, 'Planning', 'Not the same side dish twice in a row', None, None),
    ("fisch_freitag", "bool", False, 'Planning', 'Fish on Fridays (if there are fish recipes)', None, None),
    ("veggie_tag", "wahl", "kein", 'Planning', 'Vegetarian day', ["kein"] + TAGE, None),
    ("wiederholen_nach_tagen", "zahl", 28, 'Planning', 'Same recipe again at the earliest after this many days (AI plan)', (0, 120), None),
    ("gleiche_art_abstand", "zahl", 7, 'Planning', 'Same kind of dish (burger, soup, curry …) again at the earliest after this many days', (0, 28), None),
    ("nur_hauptgerichte", "bool", True, 'Planning', 'AI plan only with main dishes (no cakes, desserts, sides)', None, None),
    ("werktags_aufwand", "wahl", "mittel", 'Planning', 'Mon–Fri at most this much effort (AI plan)', ["einfach", "mittel", "egal"], None),
    ("werktags_kosten", "wahl", "mittel", 'Planning', 'Mon–Fri at most this expensive (AI plan)', ["guenstig", "mittel", "egal"], None),
    ("rezepte_suchen", "bool", True, 'Import', 'No matching recipe: search the web and import the best-rated one', None, None),
    ("entscheidung", "wahl", "mehrheit", 'Voting', 'A dish is decided when …', ["mehrheit", "alle"], None),
    ("los_tage_vorher", "zahl", 1, 'Voting', 'Without a decision, draw lots this many days before', (0, 7), None),
    ("abstimmen_erinnern", "bool", True, 'Reminders', 'Remind about open votes', None, None),
    ("abstimmen_uhrzeit", "uhr", "18:00", 'Reminders', "… at", None, None),
    ("auftauen_erinnern", "bool", True, 'Reminders', 'Remind in the evening to thaw (meat/fish the next day)', None, None),
    ("auftauen_uhrzeit", "uhr", "19:00", 'Reminders', "… at", None, None),
    ("einkauf_pruefen", "bool", True, 'Reminders', "Notify when something for the next day hasn't been bought yet", None, None),
    ("einkauf_uhrzeit", "uhr", "17:00", 'Reminders', "… at", None, None),
    ("einkaufsliste", "todo", "todo.shopping_list", 'Shopping', 'Shopping list in Home Assistant (ingredients are added there)', None, "ESSEN_LISTE"),
    ("kein_einkauf_tage", "tage", ["So"], 'Shopping', 'Shopping is not possible on these days', None, None),
    ("benachrichtigen", "handys", [], 'Reminders', 'Phones for reminders (found in Home Assistant)', None, "ESSEN_HANDYS"),
    ("druck_skript", "text", "", 'Shopping', 'Script that prints the shopping list (optional), e.g. script.print_shopping_list', None, "ESSEN_DRUCK_SKRIPT"),
    ("tv_cast", "text", "", 'Planning', 'TV for the planning round (media player, optional)', None, "ESSEN_TV_CAST"),
    ("tv_einschalten", "text", "", 'Planning', 'Switch the TV on with (entity, optional)', None, "ESSEN_TV_EIN"),
    ("vorrat", "bool", False, 'Shopping', 'Show pantry (stock, scanning, minimum stock)', None, "ESSEN_VORRAT"),
    ("heimnetz_schreiben", "wahl", "nur_mit_schluessel", 'Storage & security', 'Changes from the home network (without HA)', ["alle", "nur_mit_schluessel"], None),
    ("nas_ordner", "speicherort", "", "Storage & security", 'Network storage (set up in HA: Settings → System → Storage → Add network storage, usage “Share”)', None, "ESSEN_NAS"),
    ("nas_modus", "wahl", "wenn_voll", "Storage & security", 'Move pictures there', ["nie", "wenn_voll", "immer"], "ESSEN_NAS_MODUS"),
    ("nas_ab_mb", "zahl", 1024, "Storage & security", '“when full” = less than this many MB free', (100, 100000), "ESSEN_NAS_AB_MB"),
    ("ki_ha", "ha_ki", "", "AI", 'AI from Home Assistant (uses the keys stored in HA – Fooodie never sees them)', None, "KI_HA_ENTITY"),
    ("ki_anbieter", "anbieter", [], "AI", 'More AI providers (asked in this order)', None, None),
    ("sprachassistent", "wahl", "aus", "Language", 'Voice assistant (Assist): “What\'s for dinner today?”, cooking step by step, shopping list',
     ["aus", "an"], None),
    ("ki_bilder", "wahl", "auto", 'AI', 'AI images for recipes without a photo', ["auto", "home_assistant", "anbieter", "eigener", "pollinations", "aus"], "KI_BILDER"),
    ("bild_server", "text", "", 'AI', 'Own image server (optional), e.g. http://192.168.1.20:7860', None, "BILD_SERVER"),
    ("bild_server_art", "wahl", "a1111", 'AI', 'Kind of image server', ["a1111", "fooocus", "openai"], "BILD_SERVER_ART"),
]
_werte = {}


def _umgebung(schluessel, wert):
    e = next((x[6] for x in LISTE if x[0] == schluessel), None)
    if not e:
        return
    if isinstance(wert, bool):
        os.environ[e] = "true" if wert else "false"
    elif isinstance(wert, list):
        os.environ[e] = ",".join(wert)
    else:
        os.environ[e] = str(wert)


def laden():
    """Beim Start: die Einstellungen der App lesen (eigene Datei; beim ersten Mal aus der HA-App-Konfiguration übernommen)."""
    import optionen
    _werte.clear()
    _werte.update(optionen.lesen(OPTIONEN))


def wert(schluessel):
    if schluessel in _werte and _werte[schluessel] not in (None, ""):
        return _werte[schluessel]
    return next(x[2] for x in LISTE if x[0] == schluessel)


def _handys():
    """notify services of the HA companion app (mobile_app_…) -> [[service, label]]"""
    import ha
    if not ha.verfuegbar():
        return []
    for d in ha._ruf("/services", timeout=10) or []:
        if d.get("domain") == "notify":
            return [[n, n.replace("mobile_app_", "").replace("_", " ").strip().title()]
                    for n in sorted(d.get("services") or {}) if n.startswith("mobile_app_")]
    return []


def _ha_ki():
    """AI task entities in HA (Google, OpenAI, Claude, Ollama … integrations) -> [[entity_id, name]]"""
    import ha
    if not ha.verfuegbar():
        return []
    return [[z["entity_id"], (z.get("attributes") or {}).get("friendly_name") or z["entity_id"]]
            for z in ha._ruf("/states", timeout=10) or [] if z.get("entity_id", "").startswith("ai_task.")]


def _speicherorte():
    """network storage mounted in HA with usage “Share” appears under /share/<name>"""
    try:
        return [["/share/%s/fooodie" % n, n] for n in sorted(os.listdir("/share"))
                if not n.startswith(".") and os.path.isdir(os.path.join("/share", n))]
    except OSError:
        return []


def _ollama_modelle():
    import urllib.request
    url = (os.environ.get("OLLAMA_URL") or wert("ollama_url") or "").rstrip("/")
    if not url:
        return []
    try:
        with urllib.request.urlopen(url + "/api/tags", timeout=4) as r:
            return [[m["name"], m["name"]] for m in json.loads(r.read().decode()).get("models") or []]
    except Exception:  # noqa: BLE001 – Ollama not reachable: free text
        return []


def _todo_listen():
    """To-do lists in HA (shopping list, Bring!, Todoist, Mealie …) -> [[entity_id, name]]"""
    import ha
    if not ha.verfuegbar():
        return []
    return [[z["entity_id"], (z.get("attributes") or {}).get("friendly_name") or z["entity_id"]]
            for z in ha._ruf("/states", timeout=10) or [] if z.get("entity_id", "").startswith("todo.")]


KATEGORIEN = ["People", "Planning", "Voting", "Reminders", "Shopping", "AI", "Import", "Language", "Storage & security"]

def _personen():
    import hauser
    return hauser.personen()


_QUELLEN = {"personen": _personen, "todo": _todo_listen, "handys": _handys, "ha_ki": _ha_ki, "speicherort": _speicherorte, "modell": _ollama_modelle}


def alle():
    felder, werte = [], {}
    for k, t, s, g, b, a, _env in LISTE:
        f = {"schluessel": k, "typ": t, "standard": s, "gruppe": _(g), "kategorie": g, "text": _(b),
             "auswahl": a if isinstance(a, list) else None, "grenzen": a if isinstance(a, tuple) else None}
        if t in _QUELLEN:
            try:
                f["auswahl"] = _QUELLEN[t]()
            except Exception:  # noqa: BLE001 – HA not reachable: no choices
                f["auswahl"] = []
        if t == "anbieter":                     # AI providers: keys never leave the app
            import anbieter
            f["arten"] = {k: list(v) for k, v in anbieter.ARTEN.items()}
            werte[k] = anbieter.fuer_browser()
            felder.append(f)
            continue
        if t == "geheim":                       # keys never leave the app – only whether one is stored
            f["gesetzt"] = bool(wert(k))
            werte[k] = ""
        else:
            werte[k] = wert(k)
        felder.append(f)
    return {"felder": felder, "werte": werte, "kategorien": [[k, _(k)] for k in KATEGORIEN]}


def _pruefen(k, v):
    eintrag = next((x for x in LISTE if x[0] == k), None)
    if not eintrag:
        raise ValueError(_('Unknown setting: %s') % k)
    _x, typ, _x, _x, text, a, _x = eintrag
    if typ == "anbieter":
        import anbieter
        return anbieter.zusammenfuehren(v, anbieter.liste())
    if typ == "bool":
        return bool(v)
    if typ == "zahl":
        n = int(v)
        if a and not a[0] <= n <= a[1]:
            raise ValueError(_("%s: allowed %d to %d") % (_(text), a[0], a[1]))
        return n
    if typ == "wahl":
        if v not in a:
            raise ValueError(_('%s: invalid') % _(text))
        return v
    if typ == "uhr":
        h, m = str(v).split(":")
        if not (0 <= int(h) < 24 and 0 <= int(m) < 60):
            raise ValueError(_('%s: time hh:mm') % _(text))
        return "%02d:%02d" % (int(h), int(m))
    if typ == "tage":
        return [t for t in TAGE if t in (v or [])]
    if typ in ("liste", "handys", "personen"):
        return [str(x).strip() for x in (v or []) if str(x).strip()]
    return str(v or "").strip()


def setzen(neu):
    """Admin-Änderung: prüfen, sofort übernehmen und in der Einstellungsdatei der App ablegen."""
    geprueft = {k: _pruefen(k, v) for k, v in (neu or {}).items()}
    if "waehler" in geprueft and not geprueft["waehler"]:
        raise ValueError(_('At least one person must be allowed to plan.'))
    if "admins" in geprueft and not geprueft["admins"]:
        raise ValueError(_('At least one admin must remain.'))
    import optionen
    gespeichert = optionen.speichern(geprueft)
    _werte.update(geprueft)
    for k, v in geprueft.items():
        _umgebung(k, v)
    return {"ok": True, "gespeichert": gespeichert, "werte": alle()["werte"]}


def _supervisor_speichern(geprueft):
    """Optionen dauerhaft in die App-Konfiguration schreiben (braucht hassio_api). Ohne Supervisor (Tests): nur im Speicher."""
    token = os.environ.get("SUPERVISOR_TOKEN")
    if not token:
        return False
    kopf = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    with urllib.request.urlopen(urllib.request.Request("http://supervisor/addons/self/info", headers=kopf), timeout=15) as r:
        optionen = json.loads(r.read())["data"]["options"]
    optionen.update(geprueft)
    req = urllib.request.Request("http://supervisor/addons/self/options", json.dumps({"options": optionen}).encode(), kopf, method="POST")
    with urllib.request.urlopen(req, timeout=15) as r:
        r.read()
    return True


laden()
