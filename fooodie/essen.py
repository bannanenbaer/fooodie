"""Fooodie: HA-App für Rezepte, Mittagsplan mit Abstimmung und Einkaufsliste.

Läuft als HA-App (Port 8098, Ingress-Seitenleiste „Fooodie“). Die Dashboard-Karte spricht über rest_command mit ihr,
die Seitenleiste direkt (dort kommt der angemeldete HA-Benutzer vom Supervisor). Endpunkte: siehe README.md.
"""
import base64
import datetime as dt
import glob
import hashlib
import secrets
import shutil
import json
import os


def _optionen_laden(pfad="/data/options.json"):
    """Einstellungen aus der HA-App-Oberfläche als Umgebungsvariablen (vor dem Import der anderen Module)."""
    import optionen
    o = optionen.lesen(pfad)
    if not o:
        return
    paare = {"ESSEN_HANDYS": ",".join(o.get("benachrichtigen") or []), "WAEHLER": ",".join(o.get("waehler") or []), "ADMINS": ",".join(o.get("admins") or []), "OLLAMA_URL": o.get("ollama_url"), "OLLAMA_MODEL": o.get("ollama_modell"),
             "GEMINI_KEY": o.get("gemini_key"), "CLAUDE_KEY": o.get("claude_key"), "KI_HA_ENTITY": o.get("ki_ha"),
             "ESSEN_LISTE": o.get("einkaufsliste"), "ESSEN_TAGE": str(o.get("tage") or 7),
             "ESSEN_TV_CAST": o.get("tv_cast"), "ESSEN_TV_EIN": o.get("tv_einschalten"),
             "ESSEN_NAS": o.get("nas_ordner"), "ESSEN_NAS_MODUS": o.get("nas_modus"),
             "ESSEN_NAS_AB_MB": str(o.get("nas_ab_mb") or ""), "NUR_LESEN": ",".join(o.get("nur_lesen") or []), "NUR_EINGETRAGENE": "true" if o.get("nur_eingetragene") else "false",
             "ESSEN_VORRAT": "true" if o.get("vorrat") else "false", "ESSEN_DRUCK_SKRIPT": o.get("druck_skript"), "KI_BILDER": o.get("ki_bilder"),
             "BILD_SERVER": o.get("bild_server"), "BILD_SERVER_ART": o.get("bild_server_art")}
    for k, v in paare.items():
        if v:
            os.environ[k] = str(v)
    if os.path.isdir("/homeassistant"):
        os.environ.setdefault("OLLAMA_BUSY_FILE", "/homeassistant/.ollama_busy")   # = /config/.ollama_busy in HA


_optionen_laden()
import queue
import re
import threading
import time
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import aktivitaeten
import auswahl
import bildki
import hauser
import uebersetzung
import i18n
import einkauf
import einstellungen
import erinnerung
import filterliste
import ha
import ki
import lernen
import mealie
import netz
import plan
import vorlieben
import vorrat
import zutaten
import rezeptimport
import rezept_uebersetzen
import assist
import rezeptsuche
import scanner
import speicher as db
from i18n import _

PORT = int(os.environ.get("PORT", "8098"))
ABSTIMM_PFAD = "/essen-abstimmen/abstimmen"   # verstecktes Dashboard mit der großen Essen-Karte: bleibt beim Antippen in der HA-App
# (ein Link auf die Seitenleiste „Fooodie“ öffnet die iPhone-App im Browser – getestet 18.11.2026)
MAX_ANFRAGE = 200 * 1024 * 1024      # 8 Fotos/PDFs à 20 MB als base64 passen hinein, mehr nicht
MERKBAR = ("sprache", "sortierung", "ansicht", "kochbilder", "kochquer", "portionen", "tage", "filter_rezepte")   # was /merken pro Person speichern darf
HIER = os.path.dirname(os.path.abspath(__file__))
SUPERVISOR = "172.30.32.2"       # Ingress-Anfragen kommen von hier, mit dem angemeldeten HA-Benutzer im Kopf
HA_KERN = "172.30.32.1"          # HA selbst (rest_command der Dashboard-Karten, Automationen) – andere Apps im Netz 172.30.x nicht
# Ohne bestätigte Person nur, was HA ohnehin jedem Benutzer erlaubt: die Einkaufsliste füllen/sortieren, Strichcode-Scan (Automationen)
SYSTEM = {"/einkauf/fuellen", "/einkauf/barcode", "/assist"}
# Admin-Bereiche prüfen selbst (Seitenleiste + Admin)
ADMIN_PFAD = re.compile(r"^/(?:einstellungen|einrichtung|ki/|sprache/|aktivitaeten|mealie|schluessel|doppelte|filter|erinnerung/test|lernen|speicher)")
FREI = {"/geraet", "/merken", "/vorlieben", "/vorlieben/weg"}      # jede bestätigte Person, nicht nur wer abstimmt
# „Nur Eingetragene“: ohne bestätigtes Gerät nur das, was ohnehin im Haus angezeigt wird (Plan, Abstimmung, Bilder)
OFFEN_GET = re.compile(r"^/(?:api/)?(?:status|ich|plan|einkauf/beschreibungen|abstimmung|runde|aktivitaeten|sprachen|sprache/[a-z]{2,3}|bild64/[\d_s]+)?$")
_GROSS = threading.BoundedSemaphore(2)          # große Uploads: höchstens zwei gleichzeitig im Speicher
_ha_namen_cache = {"zeit": 0.0, "namen": ()}


def _ha_namen():
    """Namen, unter denen HA erreichbar ist (interne/externe Adresse aus HA) – für die Host-Prüfung am direkten Port."""
    if time.time() - _ha_namen_cache["zeit"] > 600:
        _ha_namen_cache["zeit"] = time.time()
        try:
            c = (ha._ruf("/config", timeout=10) or {}) if ha.verfuegbar() else {}
            _ha_namen_cache["namen"] = tuple(urllib.parse.urlparse(c.get(k) or "").hostname or "" for k in ("internal_url", "external_url"))
        except Exception:  # noqa: BLE001
            pass
    return _ha_namen_cache["namen"] + tuple(x.strip() for x in os.environ.get("FOOODIE_HOSTS", "").split(",") if x.strip())


def _uploads_groesse():
    n = 0
    for wurzel, _o, dateien in os.walk(UPLOADS):
        for f in dateien:
            try:
                n += os.path.getsize(os.path.join(wurzel, f))
            except OSError:
                pass
    return n
_importe = queue.Queue()
_stand = {}       # Import-Auftrag -> (prozent, text) solange er läuft


def _liste():
    """Entity of the HA to-do list the app fills (app option einkaufsliste); empty = shopping list switched off."""
    return (os.environ.get("ESSEN_LISTE") or "").strip() or None


def einkauf_fuellen(nur_sortieren=False, tage=None, start=None, auswahl=None, tage_wahl=None, neu=False):
    if not ha.verfuegbar():
        raise plan.Fehler(_('Only possible in the HA app (no access to Home Assistant).'))
    if not _liste():
        raise plan.Fehler(_('No shopping list set (app option einkaufsliste).'))
    tage = 0 if nur_sortieren else int(tage or os.environ.get("ESSEN_TAGE", "7"))
    entity = _liste()
    rechne = einkauf.neu_berechnen if neu and not nur_sortieren else einkauf.berechnen
    neu = ha.einkaufsliste_neu(entity, lambda offen: rechne(offen, start=start, tage=tage, auswahl=auswahl, tage_wahl=tage_wahl))
    return {"ok": True, "eintraege": len(neu["liste"]), "tage": neu["tage"], "weggelassen": neu["weggelassen"]}


_vorschauen = {}       # Job -> {fortschritt, schritt, fertig, ergebnis, fehler} (nur im Speicher, die letzten 20)


def vorschau_starten(start, tage, tage_wahl):
    if sum(1 for x in _vorschauen.values() if not x["fertig"]) >= 3:
        raise plan.Fehler(_('Calculations are already running – please wait a moment.'))
    jid = secrets.token_hex(6)
    j = _vorschauen[jid] = {"fortschritt": 2, "schritt": _('Starting …'), "fertig": False, "ergebnis": None, "fehler": None}
    for alt in list(_vorschauen)[:-20]:
        _vorschauen.pop(alt, None)

    def los():
        try:
            j["ergebnis"] = einkauf.berechnen([], start=start, tage=tage, merken=False, tage_wahl=tage_wahl,
                                              fortschritt=lambda p, t: j.update(fortschritt=p, schritt=t))
            j.update(fortschritt=100, schritt=_('Done'))
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            j.update(fehler=str(e) or _('Calculation failed'), fortschritt=100, schritt=_('Error'))
        j["fertig"] = True
    threading.Thread(target=los, daemon=True).start()
    return jid


def einkauf_abhaken(zutat, name=None):
    """Nach dem Einscannen: passenden offenen Eintrag auf der HA-Einkaufsliste abhaken. -> Text oder None."""
    if not ha.verfuegbar():
        return None
    try:
        if not _liste():
            return None
        return ha.einkauf_abhaken(_liste(), zutat, name)
    except Exception:  # noqa: BLE001 – Einbuchen klappt trotzdem
        traceback.print_exc()
        return None


def mindest_pruefen():
    """Fällt etwas unter den Mindestbestand, kommt es auf die Einkaufsliste (nur wenn umgeschaltet)."""
    if not vorrat.knapp():
        return False
    try:
        einkauf_fuellen(nur_sortieren=True)
        return True
    except Exception:  # noqa: BLE001 – nicht umgeschaltet oder HA nicht erreichbar
        return False


# ---------------------------------------------------------------- Strichcode-Scanner (Wand-Tablet)
def barcode_scan(code, quelle=""):
    """Leere Packung gescannt: auf die Einkaufsliste, eine Packung aus dem Vorrat. -> Ergebnis mit „meldung“."""
    try:
        ean = scanner._code(code)
    except ValueError as e:
        raise plan.Fehler(str(e))
    if scanner.doppelt(ean):
        return {"ean": ean, "doppelt": True, "meldung": ""}
    info = scanner.erkennen(ean)
    info["vorrat"] = scanner.aus_vorrat(ean, info["zutat"])
    info["auf_liste"], info["schon_drauf"] = False, False
    if ha.verfuegbar():
        if _liste():
            entity = _liste()
            if scanner.schon_drauf(_offene_einkaufsliste(), info["text"]):
                info["schon_drauf"] = True
            else:
                # Sofort eintragen (Rückmeldung am Tablet ohne Warten), das Einsortieren in die Abteilung
                # (fragt bei Neuem die KI – dauert) läuft danach im Hintergrund.
                ha.dienst("todo", "add_item", {"entity_id": entity, "item": info["text"]})
                info["auf_liste"] = True
                threading.Thread(target=_nachsortieren, daemon=True).start()
    teile = [_('%s is already on the shopping list') % info["text"] if info["schon_drauf"] else
             _('%s added to the shopping list') % info["text"] if info["auf_liste"] else info["text"]]
    if info["vorrat"]:
        teile.append(_('1× taken out of the pantry'))
    if not info["bekannt"]:
        teile.append(_('please name it in the app under Pantry'))
    info["meldung"] = " · ".join(teile)
    print("Scan (%s): %s -> %s" % (quelle or "?", ean, info["meldung"]), flush=True)
    return info


def _nachsortieren():
    try:
        einkauf_fuellen(nur_sortieren=True)
    except Exception:  # noqa: BLE001 – sortiert sonst die Automation „Nachsortieren“ nach einer Minute
        traceback.print_exc()


def barcode_benennen(ean, name):
    try:
        t = scanner.benennen(ean, name)
    except ValueError as e:
        raise plan.Fehler(str(e))
    if ha.verfuegbar():
        try:
            entity = _liste()
            if t["alt"] in _offene_einkaufsliste():
                ha.einkaufsliste_neu(entity, lambda offen: {"liste": scanner.neue_liste([o for o in offen if o != t["alt"]], t["neu"])["liste"]
                                                            or [o for o in offen if o != t["alt"]]})
        except Exception:  # noqa: BLE001 – Name ist trotzdem gemerkt
            traceback.print_exc()
    return {"ok": True, "text": t["neu"], "unbekannt": scanner.unbekannte()}


# ---------------------------------------------------------------- Planungsrunde am Fernseher
# Der Stand liegt in sensor.familien_essen_runde; die Fernseh-Ansicht (Dashboard „Essen TV“, per Cast) reagiert darauf sofort.
RUNDE_SENSOR = "sensor.fooodie_round"
TV_DASHBOARD, TV_ANSICHT = os.environ.get("ESSEN_TV_DASHBOARD", "meals-tv"), os.environ.get("ESSEN_TV_ANSICHT", "planning")
_runde = {"aktiv": False, "start": None, "tage": 7, "datum": None, "rezept_id": None, "wer": None, "stand": 0}


def runde_senden():
    _runde["stand"] += 1
    if not ha.verfuegbar():
        return
    try:
        ha._ruf("/states/" + RUNDE_SENSOR, {"state": "aktiv" if _runde["aktiv"] else "aus",
                                            "attributes": dict(_runde, friendly_name="Fooodie Planungsrunde",
                                                               icon="mdi:television-play")})
    except Exception:  # noqa: BLE001 – Fernseher zeigt dann eben nichts Neues
        traceback.print_exc()


def runde_start(wer, start=None, tage=None):
    plan.pruefe_wer(wer)
    if not ha.verfuegbar():
        raise plan.Fehler(_('Only possible in the HA app.'))
    cast = os.environ.get("ESSEN_TV_CAST")
    if not cast:
        raise plan.Fehler(_('No TV set up (app setting tv_cast).'))
    _runde.update(aktiv=True, start=start, tage=int(tage or os.environ.get("ESSEN_TAGE", "7")), datum=None, rezept_id=None, wer=wer)
    runde_senden()
    ein = os.environ.get("ESSEN_TV_EIN")
    if ein:
        try:
            ha.dienst("media_player", "turn_on", {"entity_id": ein})
            time.sleep(4)
        except Exception:  # noqa: BLE001 – vielleicht schon an
            pass
    try:
        ha.dienst("cast", "show_lovelace_view", {"entity_id": cast, "dashboard_path": TV_DASHBOARD, "view_path": TV_ANSICHT})
    except Exception as e:  # noqa: BLE001
        raise plan.Fehler(_('TV could not be started: %s') % e)
    return dict(_runde)


def runde_fokus(d):
    if not _runde["aktiv"]:
        return dict(_runde)
    for k in ("datum", "rezept_id", "start", "tage"):
        if k in d:
            _runde[k] = d[k]
    runde_senden()
    return dict(_runde)


def runde_ende(wer):
    plan.pruefe_wer(wer)
    _runde.update(aktiv=False, datum=None, rezept_id=None)
    runde_senden()
    cast = os.environ.get("ESSEN_TV_CAST")
    if cast and ha.verfuegbar():
        try:
            ha.dienst("media_player", "turn_off", {"entity_id": cast})   # beendet nur das Casting, nicht den Fernseher
        except Exception:  # noqa: BLE001
            pass
    return dict(_runde)


# ---------------------------------------------------------------- Import im Hintergrund (einer nach dem anderen)
UPLOADS = os.path.join(os.path.dirname(os.environ.get("ESSEN_DB", "/data/essen.db")), "uploads")
MAX_DATEI = 20 * 1024 * 1024


def dateien_speichern(dateien):
    """[{name, daten(base64)}] -> Pfade unter /data/uploads (Fotos/PDFs für den Import)."""
    if not isinstance(dateien, list) or not dateien:
        return []
    if _uploads_groesse() > 300 * 1024 * 1024:
        raise plan.Fehler(_("Many uploaded files are already waiting for import – please try again a bit later."))
    if len(dateien) > 8:
        raise plan.Fehler(_('At most 8 photos/PDFs at once.'))
    ordner = os.path.join(UPLOADS, "%d_%d" % (time.time(), threading.get_ident()))
    os.makedirs(ordner, exist_ok=True)
    pfade = []
    for i, d in enumerate(dateien):
        roh = base64.b64decode((d.get("daten") or "").split(",")[-1])
        if not roh or len(roh) > MAX_DATEI:
            raise plan.Fehler(_('File empty or too large (max. 20 MB).'))
        endung = ".pdf" if roh[:5] == b"%PDF-" else ".jpg"
        pfad = os.path.join(ordner, "%02d%s" % (i, endung))
        open(pfad, "wb").write(roh)
        pfade.append(pfad)
    return pfade


def import_anstossen(url, wer, auto=False, text=None, dateien=None):
    url = (url or "").strip() or None
    text = (text or "").strip() or None
    if text and text.startswith("@@DATEIEN@@"):          # interner Marker für hochgeladene Dateien – nicht von außen
        raise plan.Fehler(_('Invalid recipe text.'))
    pfade = dateien_speichern(dateien)
    if pfade:
        text = "@@DATEIEN@@" + json.dumps(pfade)
    if not text and not (url and re.match(r"^https?://", url)):
        raise plan.Fehler(_('Please give a link (https://…) or paste the recipe text.'))
    if url and not re.match(r"^https?://", url):
        url = None
    jid = db.tu("INSERT INTO importe (url, wer, status, zeit, auto, text) VALUES (?,?,?,?,?,?)",
                url, wer, "wartet", time.time(), 1 if auto else 0, text)
    _importe.put(jid)
    return jid


# Sammel-Import (z. B. vom HA-Skript „Rezepte importieren“): mehrere Links, direkt übernommen, Meldung am Ende
_sammel = {}      # sammel_id -> {"jobs": [...], "schon": [...], "fehler": [...]}


def sammel_import(urls, wer, melden=True):
    plan.pruefe_wer(wer)
    urls = [u.strip() for u in (urls if isinstance(urls, list) else str(urls or "").split()) if str(u).strip()]
    if not urls:
        raise plan.Fehler("Keine Links angegeben.")
    s = {"jobs": [], "schon": [], "fehler": [], "melden": melden}
    for u in urls:
        if not re.match(r"^https?://", u):
            s["fehler"].append(_('%s (not a link)') % u)
            continue
        alt = db.eins("SELECT titel FROM rezepte WHERE quelle=?", u)
        if alt:
            s["schon"].append(alt["titel"])
            continue
        s["jobs"].append(import_anstossen(u, wer, auto=True))
    sid = "%d" % (time.time() * 1000)
    _sammel[sid] = s
    if not s["jobs"]:
        _sammel_melden(sid)
    return {"sammel": sid, "importe": len(s["jobs"]), "jobs": list(s["jobs"]), "schon_da": s["schon"], "fehler": s["fehler"]}


def _sammel_melden(sid):
    s = _sammel.pop(sid, None)
    if not s or not s.get("melden", True) or not ha.verfuegbar():
        return
    ok, fehler = [], [netz.md_text(f, 300) for f in s["fehler"]]
    for jid in s["jobs"]:
        j = db.eins("SELECT * FROM importe WHERE id=?", jid)
        if j and j["status"] == "fertig" and j["rezept_id"]:
            r = db.eins("SELECT titel FROM rezepte WHERE id=?", j["rezept_id"])
            ok.append(netz.md_text(r["titel"] if r else j["url"]))
        elif j:
            fehler.append("%s – %s" % (netz.md_text(j["url"], 200), netz.md_text(j["fehler"] or _('Error'), 160)))
    zeilen = ["- %s" % n for n in ok]
    if s["schon"]:
        zeilen += ["", _('**Already there (skipped):**')] + ["- %s" % netz.md_text(n, 200) for n in s["schon"]]
    if fehler:
        zeilen += ["", _('**Failed:**')] + ["- %s" % f for f in fehler]
    try:
        ha.dienst("persistent_notification", "create", {
            "notification_id": "fooodie_import",
            "title": _('Fooodie: %d recipes imported%s') % (len(ok), (_(', %d errors') % len(fehler)) if fehler else ""),
            "message": "\n".join(zeilen) or "Nichts Neues."})
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def _suche_melden(titel, text):
    if not ha.verfuegbar():
        return
    try:
        ha.dienst("persistent_notification", "create", {"notification_id": "fooodie_search", "title": titel, "message": text})
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def _sammel_pruefen(jid):
    for sid, s in list(_sammel.items()):
        if jid in s["jobs"]:
            fertig = all((db.eins("SELECT status FROM importe WHERE id=?", j) or {}).get("status") in ("fertig", "fehler") for j in s["jobs"])
            if fertig:
                _sammel_melden(sid)


def pdf_bilder_nachholen():
    """Einmal beim Start: Rezepte aus PDFs ohne Bild bekommen das größte Foto aus dem PDF (gab es vor 1.6.2 nicht)."""
    import lesen
    try:
        for j in db.alle("SELECT rezept_id, text FROM importe WHERE status='fertig' AND rezept_id IS NOT NULL AND text LIKE '@@DATEIEN@@%'"):
            r = db.eins("SELECT id, bild FROM rezepte WHERE id=?", j["rezept_id"])
            if not r or r["bild"]:
                continue
            for p in json.loads(j["text"][len("@@DATEIEN@@"):]):
                if os.path.exists(p) and lesen.ist_pdf(p):
                    b = lesen.pdf_bild(p)
                    if b:
                        rezeptimport.bild_speichern(r["id"], open(b, "rb").read())
                        db.tu("UPDATE rezepte SET bild=1 WHERE id=?", r["id"])
                        print(_('Picture from PDF added for recipe %d') % r["id"], flush=True)
                        break
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def _handys():
    """Einstellung „benachrichtigen“: ["Alex Example=mobile_app_alex_phone", …] -> {Name: [notify-Dienste]}"""
    erg = {}
    for eintrag in (os.environ.get("ESSEN_HANDYS") or "").split(","):
        if "=" in eintrag:
            name, dienst = (x.strip() for x in eintrag.split("=", 1))
            if name and dienst:
                erg.setdefault(name, []).append(dienst.replace("notify.", ""))
    return erg


def nachricht(namen, titel, text, ziel="abstimmen"):
    """Handy-Nachricht an die genannten Personen (Einstellung benachrichtigen). Antippen öffnet das Abstimm-Dashboard
    (Dashboard-Links bleiben in der HA-App, Links auf die Seitenleiste nicht). -> Liste der Erreichten."""
    if not ha.verfuegbar():
        return []
    handys, erreicht = _handys(), []
    for name in namen:
        for dienst in handys.get(name, []):
            try:
                ha.dienst("notify", dienst, {"title": titel, "message": text,
                                             "data": {"url": ABSTIMM_PFAD, "clickAction": ABSTIMM_PFAD, "group": "familien-essen",
                                                      "tag": "essen-" + ziel}})
                erreicht.append(name)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
    return sorted(set(erreicht))


def _einrichtung_fertig():
    r = db.eins("SELECT wert FROM gemerkt WHERE wer='_system' AND name='einrichtung'")
    if r:
        return json.loads(r["wert"])
    # installations from before the setup existed: already in use = done
    return bool(db.eins("SELECT 1 FROM rezepte LIMIT 1") or os.environ.get("WAEHLER"))


_ha_sprache_cache = {"zeit": 0, "wert": None}


def _ha_sprache():
    """Language of Home Assistant (Settings → System → General)."""
    if time.time() - _ha_sprache_cache["zeit"] > 300:
        try:
            _ha_sprache_cache["wert"] = (ha._ruf("/config", timeout=10) or {}).get("language") if ha.verfuegbar() else None
        except Exception:  # noqa: BLE001
            _ha_sprache_cache["wert"] = None
        _ha_sprache_cache["zeit"] = time.time()
    return _ha_sprache_cache["wert"]


def _offene_einkaufsliste():
    entity = _liste()
    if not entity:                 # shopping list switched off (option einkaufsliste empty)
        return []
    r = ha.dienst("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, antwort=True)
    return [e["summary"] for e in (r.get("service_response") or {}).get(entity, {}).get("items", [])]


def abstimmung_senden(wer, start, tage, test=False):
    """Plan zur Abstimmung schicken: alle anderen bekommen eine Nachricht aufs Handy; Antippen öffnet „Fooodie“ mit den Wisch-Karten."""
    a = plan.abstimmung_anlegen(wer, start, tage, nur=wer if test else None)   # Test: nur man selbst sieht und bekommt sie
    s, e = dt.date.fromisoformat(a["start"]), dt.date.fromisoformat(a["ende"])
    zeitraum = "%d.%d.–%d.%d." % (s.day, s.month, e.day, e.month)
    handys, gesendet = _handys(), []
    if ha.verfuegbar():
        for name in plan.waehler():
            if (name == wer) != bool(test):
                continue
            for dienst in handys.get(name, []):
                try:
                    ha.dienst("notify", dienst, {
                        "title": _('🍽 Meal plan to vote on'),
                        "message": _('%s sent the plan for %s (%d dishes). Tap and swipe: 👍 right, 👎 left.')
                                   % (wer.split(" ")[0], zeitraum, a["gerichte"]),
                        "data": {"url": ABSTIMM_PFAD, "clickAction": ABSTIMM_PFAD, "group": "familien-essen",
                                 "tag": "essen-abstimmung", "push": {"interruption-level": "active"}}})
                    gesendet.append(name)
                except Exception:  # noqa: BLE001 – ein Handy nicht erreichbar: die anderen trotzdem
                    traceback.print_exc()
    a["benachrichtigt"] = sorted(set(gesendet))
    return a


def rezept_neu(d):
    """Selbst geschriebenes Rezept (Familienrezept, aus dem Kopf …) – gleich übernommen."""
    titel = str(d.get("titel") or "").strip()
    if not titel:
        raise plan.Fehler("Bitte einen Titel eingeben.")
    zahlen = {}
    for k in ("portionen", "minuten"):
        try:
            zahlen[k] = int(d[k]) if d.get(k) not in (None, "") else None
        except (TypeError, ValueError):
            raise plan.Fehler(_('%s must be a number.') % k.capitalize())
    zeilen = lambda x: [str(z).strip() for z in (x or []) if str(z).strip()]  # noqa: E731
    zutaten, schritte = zeilen(d.get("zutaten")), zeilen(d.get("schritte"))
    if not zutaten:
        raise plan.Fehler(_('Please enter at least one ingredient.'))
    quelle = str(d.get("quelle") or "").strip() or None
    rid = db.rezept_speichern(dict(titel=titel, zutaten=zutaten, schritte=schritte, quelle=quelle, status="ok",
                                   herkunft="selbst", bild=0, **zahlen))
    return db.rezept(rid)


def nas_pflege():
    """Stündlich: (1) ist der Platz auf der VM knapp, Bilder aufs NAS verschieben; (2) einmal am Tag eine Sicherung der
    Datenbank aufs NAS (die letzten 7 bleiben). Die Datenbank selbst bleibt auf der VM – SQLite auf einer Netzfreigabe
    kann bei Aussetzern kaputtgehen."""
    import shutil
    import sqlite3
    while True:
        try:
            nas = (os.environ.get("ESSEN_NAS") or "").strip()
            if nas and os.path.isdir(nas):
                if rezeptimport.nas_noetig() and os.path.isdir(rezeptimport.BILDER):
                    ziel = rezeptimport.schreib_ordner()
                    n = 0
                    for f in sorted(glob.glob(os.path.join(rezeptimport.BILDER, "*.jpg")), key=os.path.getmtime):
                        shutil.move(f, os.path.join(ziel, os.path.basename(f)))
                        n += 1
                    if n:
                        print(_('Storage low: %d images moved to the NAS (%s)') % (n, ziel), flush=True)
                sich = os.path.join(nas, "sicherung")
                os.makedirs(sich, exist_ok=True)
                heute = os.path.join(sich, "essen-%s.db" % dt.date.today().isoformat())
                if not os.path.exists(heute):
                    quelle = sqlite3.connect(db.PFAD)
                    ziel_db = sqlite3.connect(heute + ".neu")
                    with ziel_db:
                        quelle.backup(ziel_db)
                    ziel_db.close(); quelle.close()
                    os.replace(heute + ".neu", heute)
                    for alt in sorted(glob.glob(os.path.join(sich, "essen-*.db")))[:-7]:
                        os.remove(alt)
                    print(_('Database backup to the NAS: %s') % heute, flush=True)
        except Exception:  # noqa: BLE001 – NAS gerade weg: nächste Stunde wieder
            traceback.print_exc()
        time.sleep(3600)


def speicher_stand():
    """Für Admins in der Hilfe: wie voll, wo liegen die Bilder."""
    def groesse(d):
        return sum(os.path.getsize(f) for f in glob.glob(os.path.join(d, "*.jpg"))) // (1024 * 1024) if d and os.path.isdir(d) else 0
    nas = rezeptimport.nas_bilder()
    sich = os.path.join(os.environ.get("ESSEN_NAS") or "", "sicherung")
    letzte = sorted(glob.glob(os.path.join(sich, "essen-*.db")))
    return {"frei_mb": rezeptimport.frei_mb(os.path.dirname(rezeptimport.BILDER) or "/"),
            "db_mb": round(os.path.getsize(db.PFAD) / 1048576, 1) if os.path.exists(db.PFAD) else 0,
            "bilder_vm_mb": groesse(rezeptimport.BILDER), "bilder_nas_mb": groesse(nas),
            "nas": bool(nas), "nas_ordner": os.environ.get("ESSEN_NAS") or None, "nas_aktiv": rezeptimport.nas_noetig(),
            "modus": os.environ.get("ESSEN_NAS_MODUS", "wenn_voll"), "ab_mb": int(os.environ.get("ESSEN_NAS_AB_MB") or 1024), "letzte_sicherung": os.path.basename(letzte[-1]) if letzte else None}


GESPERRT = ("rewe.de", "edeka.de")     # Bot-Schutz: automatische Abrufe zwecklos


def _kleine_schrittbilder_neu():
    """Einmalig (1.17.2): Rezepte, deren Schrittbilder nur Vorschaubilder sind (schmaler als 400 px), neu holen lassen –
    jetzt wird die größte Fassung der Seite genommen."""
    marke = os.path.join(rezeptimport.BILDER, ".schrittbilder_gross")
    if os.path.exists(marke):
        return
    try:
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = 40_000_000
        neu = set()
        for d in [x for x in (rezeptimport.BILDER, rezeptimport.nas_bilder()) if x]:
            for pf in glob.glob(os.path.join(d, "*_s*.jpg")):
                m = re.match(r"^(\d+)_s\d+\.jpg$", os.path.basename(pf))
                if m and int(m.group(1)) not in neu:
                    with Image.open(pf) as im:
                        if im.size[0] < 400:
                            neu.add(int(m.group(1)))
        for rid in neu:
            db.tu("UPDATE rezepte SET schritt_bilder=NULL WHERE id=?", rid)
        if neu:
            print(_('Step pictures are fetched again in a larger size for %d recipes') % len(neu), flush=True)
        os.makedirs(rezeptimport.BILDER, exist_ok=True)
        open(marke, "w").write("1")
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def schritt_bilder_nachholen():
    """Im Hintergrund, einmal je Rezept: Schrittbilder von der Quelle holen. Importe haben Vorrang (gleiche Browser-Sperre,
    und zwischen zwei Rezepten wird gewartet, solange Importe in der Warteschlange sind)."""
    _kleine_schrittbilder_neu()
    time.sleep(60)
    while True:
        try:
            r = db.eins("""SELECT id, quelle, schritte FROM rezepte WHERE schritt_bilder IS NULL AND status='ok'
                           AND quelle LIKE 'http%' ORDER BY id""")
            if not r:
                time.sleep(3600)
                continue
            if any(g in r["quelle"] for g in GESPERRT) or not json.loads(r["schritte"] or "[]"):
                db.tu("UPDATE rezepte SET schritt_bilder='[]' WHERE id=?", r["id"])
                continue
            while not _importe.empty() or db.eins("SELECT 1 FROM importe WHERE status IN ('wartet','laeuft')"):
                time.sleep(15)
            schritte = json.loads(r["schritte"])
            try:
                bilder = rezeptimport.schritt_bilder_von_seite(r["quelle"], schritte)
            except Exception as e:  # noqa: BLE001 – Seite weg/gesperrt: als erledigt merken
                print(_('Step pictures for recipe %d not fetched: %s') % (r["id"], str(e)[:120]), flush=True)
                bilder = []
            liste = rezeptimport.schritt_bilder_speichern(r["id"], bilder) if any(bilder) else []
            db.tu("UPDATE rezepte SET schritt_bilder=? WHERE id=?", json.dumps(liste), r["id"])
            if any(liste):
                print(_('Step pictures for recipe %d: %d') % (r["id"], sum(1 for x in liste if x)), flush=True)
            time.sleep(5)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            time.sleep(300)


def gruppen_nachholen():
    """Im Hintergrund, einmal je Rezept: Zwischenüberschriften der Zutaten („Für die Rösti“) von der Quelle holen.
    Importe haben Vorrang; geändert wird nur, wenn die Zutaten eindeutig zur Seite passen.
    gruppen_geprueft: NULL = offen, 1 = mit 1.17.0 geholt, 2 = geholt (Schreibweise wie im Seitentext, nicht CSS-Großschrift)."""
    # 1.17.0 hat Überschriften in CSS-Großschrift übernommen („HEFETEIG“): diese einmal neu holen
    for r in db.alle("SELECT id, zutaten FROM rezepte WHERE gruppen_geprueft=1"):
        zut = json.loads(r["zutaten"] or "[]")
        kopf = [re.sub(r"[^A-Za-zÄÖÜäöüß]", "", z.lstrip("# ")) for z in zut if zutaten.ist_ueberschrift(z)]
        if kopf and all(k.isupper() for k in kopf):
            db.tu("UPDATE rezepte SET zutaten=?, gruppen_geprueft=NULL WHERE id=? AND zutaten=?",
                  json.dumps([z for z in zut if not zutaten.ist_ueberschrift(z)], ensure_ascii=False), r["id"], r["zutaten"])
    time.sleep(120)
    while True:
        try:
            r = db.eins("""SELECT id, quelle, zutaten FROM rezepte WHERE gruppen_geprueft IS NULL AND status='ok'
                           AND quelle LIKE 'http%' ORDER BY id""")
            if not r:
                time.sleep(3600)
                continue
            zut = json.loads(r["zutaten"] or "[]")
            if any(g in r["quelle"] for g in GESPERRT) or len(zut) < 4 or any(zutaten.ist_ueberschrift(z) for z in zut):
                db.tu("UPDATE rezepte SET gruppen_geprueft=2 WHERE id=?", r["id"])
                continue
            while not _importe.empty() or db.eins("SELECT 1 FROM importe WHERE status IN ('wartet','laeuft')"):
                time.sleep(15)
            try:
                neu = rezeptimport.gruppen_von_seite(r["quelle"], zut)
            except Exception as e:  # noqa: BLE001 – Seite weg/gesperrt: als erledigt merken
                print(_('Headings for recipe %d not fetched: %s') % (r["id"], str(e)[:120]), flush=True)
                neu = zut
            # nur einsetzen, wenn sich seit dem Lesen nichts geändert hat (z. B. gerade bearbeitet)
            if neu != zut:
                db.tu("UPDATE rezepte SET zutaten=?, gruppen_geprueft=2 WHERE id=? AND zutaten=?",
                      json.dumps(neu, ensure_ascii=False), r["id"], r["zutaten"])
                print(_('Headings for recipe %d: %d') % (r["id"], sum(1 for z in neu if zutaten.ist_ueberschrift(z))), flush=True)
            db.tu("UPDATE rezepte SET gruppen_geprueft=2 WHERE id=?", r["id"])
            time.sleep(5)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            time.sleep(300)


def _uploads_aufraeumen():
    """Hochgeladene Fotos/PDFs löschen, sobald ihr Import fertig ist – das Rezeptbild ist dann schon gespeichert (F25)."""
    try:
        for j in db.alle("SELECT id, text FROM importe WHERE status IN ('fertig','fehler') AND text LIKE '@@DATEIEN@@%'"):
            try:
                pfade = json.loads(j["text"][len("@@DATEIEN@@"):])
            except ValueError:
                pfade = []
            for o in {os.path.dirname(str(x)) for x in pfade if str(x).startswith(UPLOADS + os.sep)}:
                shutil.rmtree(o, ignore_errors=True)
            db.tu("UPDATE importe SET text='@@DATEIEN_WEG@@' WHERE id=?", j["id"])
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def _import_arbeiter():
    while True:
        _uploads_aufraeumen()
        try:
            jid = _importe.get(timeout=30)
        except queue.Empty:      # Aufträge, die nur in der Datenbank stehen
            j = db.eins("SELECT id FROM importe WHERE status='wartet' ORDER BY id")
            if not j:
                continue
            jid = j["id"]
        j = db.eins("SELECT * FROM importe WHERE id=?", jid)
        if not j or j["status"] not in ("wartet", "laeuft"):
            continue
        db.tu("UPDATE importe SET status='laeuft' WHERE id=?", jid)
        _stand[jid] = (2, _('Starting …'))
        rezeptimport.melde = lambda prozent, text, jid=jid: _stand.__setitem__(jid, (prozent, text))
        ki.beim_warten = lambda jid=jid: _stand.__setitem__(jid, (_stand.get(jid, (50, ""))[0], _('Waiting for the AI (currently busy) …')))
        try:
            t = j.get("text") or ""
            if t.startswith("@@DATEIEN@@"):
                r = rezeptimport.aus_dateien(json.loads(t[len("@@DATEIEN@@"):]), j["url"])
            elif t:
                r = rezeptimport.aus_eingefuegtem(t, j["url"])
            else:
                r = rezeptimport.importieren(j["url"])
            _stand[jid] = (95, _('Saving …'))
            ziel = db.eins("SELECT id FROM rezepte WHERE mealie_slug IS NOT NULL AND quelle=? AND status<>'ok'", j["url"]) if j["auto"] else None
            daten = dict(r, status="ok" if j["auto"] else "vorschau", herkunft="import")
            if ziel:      # Mealie-Übernahme: vorläufigen Eintrag mit den frischen Daten ersetzen
                alt = db.rezept(ziel["id"])
                daten["mealie_slug"] = alt["mealie_slug"]
                daten["bild"] = bool(r["bild"]) or bool(alt["bild"])
                rid = db.rezept_speichern(daten, ziel["id"])
            else:
                daten["bild"] = bool(r["bild"])
                rid = db.rezept_speichern(daten)
            if r["bild"]:
                try:
                    rezeptimport.bild_speichern(rid, r["bild"])
                except Exception:  # noqa: BLE001
                    db.tu("UPDATE rezepte SET bild=0 WHERE id=?", rid)
            if r.get("schritt_bilder") is not None:     # Schrittbilder (auch „keine“ merken, dann wird nicht nachgeholt)
                db.tu("UPDATE rezepte SET schritt_bilder=? WHERE id=?",
                      json.dumps(rezeptimport.schritt_bilder_speichern(rid, r["schritt_bilder"])), rid)
            if not (db.eins("SELECT einstufung FROM rezepte WHERE id=?", rid) or {}).get("einstufung"):
                auswahl.speichern(rid, auswahl.schaetzen(db.rezept(rid)), "regel")     # KI verfeinert später
                auswahl.anstossen()
                filterliste.anstossen()
            db.tu("UPDATE importe SET status='fertig', rezept_id=? WHERE id=?", rid, jid)
            _stand.pop(jid, None)
            _sammel_pruefen(jid)
        except Exception as e:  # noqa: BLE001
            if isinstance(e, rezeptimport.Gesperrt) or (type(e) is RuntimeError and len(str(e)) < 300):
                print("Import %s: %s" % (j.get("url") or "Text/Datei", e), flush=True)      # erwartbar: kurz, ohne Traceback
            else:
                traceback.print_exc()
            db.tu("UPDATE importe SET status='fehler', fehler=? WHERE id=?", str(e)[:500], jid)
            _stand.pop(jid, None)
            _sammel_pruefen(jid)
            if j["auto"]:
                db.tu("UPDATE rezepte SET status='import_fehler', hinweis=? WHERE quelle=? AND mealie_slug IS NOT NULL AND status<>'ok'",
                      _('Re-import failed: %s') % str(e)[:200], j["url"])


# ---------------------------------------------------------------- Rezepte
def rezept_kurz(r):
    return {k: r[k] for k in ("id", "titel", "quelle", "bild", "portionen", "minuten", "status", "hinweis") if k in r}


_filter_cache = {}       # rezept_id -> (zutaten-JSON, Merkmale) – Einordnung kostet Zeit, ändert sich nur mit den Zutaten


def _filter_merkmale(r):
    """Für die Filter beim Hinzufügen: Fleisch/Fisch/vegetarisch, Beilage, Gerichtsart und Zutaten-Namen zum Suchen."""
    roh = r.get("zutaten") or "[]"
    schluessel = (roh, r.get("titel"), r.get("art"), r.get("aufwand"), r.get("kosten"), r.get("minuten"), len(r.get("schritte") or ""))
    alt = _filter_cache.get(r["id"])
    if alt and alt[0] == schluessel:
        return alt[1]
    voll = dict(r, zutaten=json.loads(roh), schritte=json.loads(r.get("schritte") or "[]"))
    e = plan.einordnung(voll)
    namen = []
    for z in voll["zutaten"]:
        if z and not re.match(r"^\s*##", z):
            namen += [z] + [t["name"] for t in zutaten.zerlege(z) if t.get("name")]   # Originalzeile + Grundname („Champignon“)
    m = {"fleisch": e["fleisch"], "beilage": e["beilage"], "gerichtsart": plan.gerichtsart(voll),
         "zt": " ".join(dict.fromkeys(n.lower() for n in namen))}
    if not r.get("aufwand") or not r.get("kosten") or not r.get("art"):
        m.update({k: v for k, v in auswahl.schaetzen(voll).items() if not r.get(k)})
    _filter_cache[r["id"]] = (schluessel, m)
    return m


def rezepte(suche="", status="ok"):
    st = [s for s in (status or "ok").split(",") if s]
    sql = "SELECT id, titel, quelle, bild, portionen, minuten, status, hinweis, erstellt, art, aufwand, kosten, zutaten, schritte FROM rezepte WHERE status IN (%s)" % ",".join("?" * len(st))
    erg = db.alle(sql + " ORDER BY titel COLLATE NOCASE", *st)
    gekocht = plan.gekocht()
    sterne = vorlieben.schnitte()
    for r in erg:
        r["sterne"] = sterne.get(r["id"])
        g = gekocht.get(r["id"])
        r["zuletzt"], r["mal"] = (g["zuletzt"], g["mal"]) if g else (None, 0)
        try:
            r.update(_filter_merkmale(r))
        except Exception:  # noqa: BLE001 – Filter sind nur Hilfe
            traceback.print_exc()
        r.pop("zutaten", None)
        r.pop("schritte", None)
    try:
        filterliste.passende(erg)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    if suche:
        s = suche.lower()
        erg = [r for r in erg if s in r["titel"].lower()]
    return erg


def _bild_pfad(rid, klein, schritt=None):
    if schritt is not None:
        return rezeptimport.bild_finden("%d_s%d.jpg" % (int(rid), int(schritt)))
    return rezeptimport.bild_finden("%d%s.jpg" % (int(rid), "_klein" if klein else ""))


# ---------------------------------------------------------------- HTTP
# Aktionen im Namen einer Person: nur, wenn sicher ist, wer das ist (Seitenleiste, API-Schlüssel oder bestätigtes Gerät)
PERSOENLICH = {"/stimme", "/bewertung", "/vorschlag", "/vorschlag/weg", "/plan/ki_tag", "/plan/ki", "/plan/hand", "/plan/verschieben",
               "/abstimmung", "/gang", "/gang/weg"}


class Handler(BaseHTTPRequestHandler):
    timeout = 120                 # hängende Verbindungen nicht ewig offen halten (F24)
    server_version = "familie-essen/1"

    def log_message(self, fmt, *a):
        if os.environ.get("ESSEN_LOG"):
            super().log_message(fmt, *a)

    def _kopf(self, code, typ, laenge):
        self.send_response(code)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(laenge))
        herkunft = self._cors_herkunft()      # nur die eigene HA-Oberfläche, keine fremde Webseite (F26)
        if herkunft:
            self.send_header("Access-Control-Allow-Origin", herkunft)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "max-age=86400" if typ.startswith("image/") else "no-cache")
        self.end_headers()

    def _cors_herkunft(self):
        o = self.headers.get("Origin") or ""
        if not o:
            return None
        try:
            oh = (urllib.parse.urlparse(o).hostname or "").lower()
            hh = (self.headers.get("Host") or "").lower()
            hh = hh[1:].split("]")[0] if hh.startswith("[") else hh.rsplit(":", 1)[0]
        except ValueError:
            return None
        return o if oh and oh == hh else None

    def _json(self, o, code=200):
        b = json.dumps(o, ensure_ascii=False).encode()
        self._kopf(code, "application/json; charset=utf-8", len(b))
        self.wfile.write(b)

    def do_OPTIONS(self):
        self._kopf(204, "text/plain", 0)

    def do_GET(self):
        self._los("GET")

    def do_POST(self):
        self._los("POST")

    def _los(self, methode):
        u = urllib.parse.urlparse(self.path)
        q = {k: v[-1] for k, v in urllib.parse.parse_qs(u.query).items()}
        i18n.setzen(self.headers.get("X-Language") or q.get("lang") or (self.headers.get("Accept-Language") or "")[:2])
        daten = {}
        ip = self.client_address[0]
        if ip not in (SUPERVISOR, HA_KERN) and not netz.host_lokal(self.headers.get("Host")) \
                and not netz.host_lokal(self.headers.get("Host"), _ha_namen()):
            return self._json({"fehler": _("Unknown server name.")}, 403)
        if methode == "POST":
            # erst prüfen, dann lesen (F24): aus dem Heimnetz ohne Schlüssel gar nicht erst annehmen; große Körper nur für Uploads
            intern0 = ip in (SUPERVISOR, HA_KERN)
            if not intern0 and not self.headers.get("X-Api-Key") and not self.headers.get("Authorization") \
                    and not (self.client_address[0] == "127.0.0.1" and os.environ.get("ESSEN_LOKAL_TEST")) \
                    and einstellungen.wert("heimnetz_schreiben") == "nur_mit_schluessel":
                return self._json({"fehler": _("Changes from the home network need an API key (setting heimnetz_schreiben).")}, 403)
            roh0 = self.headers.get("X-Api-Key") or ("" if intern0 else re.sub(r"^Bearer\s+", "", self.headers.get("Authorization") or ""))
            if not intern0 and not roh0:          # ohne Schlüssel: nur JSON und nur von der eigenen Seite (keine fremde Webseite)
                if not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
                    return self._json({"fehler": _("JSON only.")}, 415)
                if self.headers.get("Origin") and not self._cors_herkunft():
                    return self._json({"fehler": _("Foreign origin.")}, 403)
            if roh0 and not db.eins("SELECT 1 FROM api_schluessel WHERE hash=?", hashlib.sha256(roh0.strip().encode()).hexdigest()):
                return self._json({"fehler": _("Invalid API key.")}, 401)
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return self._json({"fehler": _("Invalid length.")}, 400)
            sicher_kopf = bool(roh0) or (ip == SUPERVISOR and bool(self.headers.get("X-Remote-User-Display-Name")))
            grenze = 4 * 1024 * 1024
            if re.search(r"/(?:import|rezept/\d+/bild)$", u.path.rstrip("/")):      # große Uploads nur mit bekannter Person im Kopf
                grenze = MAX_ANFRAGE if sicher_kopf else 25 * 1024 * 1024 if ip == HA_KERN else grenze
            if n > grenze or n < 0:
                return self._json({"fehler": _('Request too large.')}, 413)
            if n:
                gross = n > 4 * 1024 * 1024
                if gross and not _GROSS.acquire(blocking=False):
                    return self._json({"fehler": _("Two large uploads are already running – please try again in a moment.")}, 503)
                try:
                    daten = json.loads(self.rfile.read(n).decode() or "{}")
                except ValueError:
                    return self._json({"fehler": _('Not valid JSON.')}, 400)
                finally:
                    if gross:
                        _GROSS.release()
            if isinstance(daten, str):          # rest_command schickt manchmal JSON als Text
                daten = json.loads(daten or "{}")
        self._ingress_wer = None
        self._ingress_id = None
        self._sicher_wer = None
        self._lese = False
        if self.client_address[0] == SUPERVISOR and self.headers.get("X-Remote-User-Display-Name"):
            self._ingress_wer = self.headers.get("X-Remote-User-Display-Name")
            self._ingress_id = self.headers.get("X-Remote-User-Id")
            daten["wer"] = self._ingress_wer          # in der Seitenleiste zählt nur der echte HA-Benutzer
        # API-Schlüssel (für Kurzbefehle, Skripte …): „X-Api-Key: …“ oder „Authorization: Bearer …“ – handelt als die hinterlegte Person
        # Achtung: Über die Seitenleiste (Supervisor) und von HA selbst kommt eine eigene „Authorization“ mit – die ist kein
        # API-Schlüssel der App. „Bearer“ zählt deshalb nur von außerhalb des HA-internen Netzes (172.30.x).
        intern = ip in (SUPERVISOR, HA_KERN)
        roh = self.headers.get("X-Api-Key") or ("" if intern else re.sub(r"^Bearer\s+", "", self.headers.get("Authorization") or ""))
        if roh and not (intern and not self.headers.get("X-Api-Key")):
            k = db.eins("SELECT * FROM api_schluessel WHERE hash=?", hashlib.sha256(roh.strip().encode()).hexdigest())
            if not k:
                return self._json({"fehler": _('Invalid API key.')}, 401)
            if methode == "POST" and k["recht"] not in ("voll", "person"):
                return self._json({"fehler": _('This API key may only read.')}, 403)
            db.tu("UPDATE api_schluessel SET zuletzt=? WHERE id=?", time.time(), k["id"])
            daten["wer"] = k["wer"] if k["recht"] in ("voll", "person") else ""
            self._lese = k["recht"] == "lesen"
            q["wer"] = daten["wer"]
            self._sicher_wer = daten["wer"] or None
        if methode == "POST" and not roh and not intern and not (self.client_address[0] == "127.0.0.1" and os.environ.get("ESSEN_LOKAL_TEST")) \
                and einstellungen.wert("heimnetz_schreiben") == "nur_mit_schluessel":
            return self._json({"fehler": _('Changes from the home network only with an API key (setting heimnetz_schreiben).')}, 403)
        pk = q.pop("schluessel", None) or (daten.get("schluessel") if isinstance(daten, dict) else None)   # Gerät (Karte), auch beim Lesen
        if pk and not self._sicher_wer and not self._ingress_wer:
            k = db.eins("SELECT * FROM api_schluessel WHERE hash=? AND recht='person'",
                        hashlib.sha256(str(pk).strip().encode()).hexdigest())
            if k:
                db.tu("UPDATE api_schluessel SET zuletzt=? WHERE id=?", time.time(), k["id"])
                daten["wer"] = q["wer"] = self._sicher_wer = k["wer"]
        if isinstance(daten, dict):
            daten.pop("schluessel", None)
        self._sicher_wer = self._sicher_wer or self._ingress_wer
        plan.anfrage_setzen(self._sicher_wer)
        try:
            pfad = u.path.rstrip("/")
            # Seitenleiste „Fooodie“: wer weder planen noch lesen darf (Einstellung nur_eingetragene), bekommt nur die Seite
            # selbst (zeigt dann „Kein Zugriff“) – alle Daten bleiben zu
            if self._ingress_wer is not None and plan.zugriff(self._ingress_wer) == "kein" \
                    and pfad not in ("", "/index.html", "/karte.js", "/api/status", "/status", "/api/ich", "/ich"):
                return self._json({"fehler": _('No access to Fooodie – please ask an admin.')}, 403)
            # „Nur Eingetragene“ gilt auch für Dashboard-Karten und Skripte: ohne bestätigtes Gerät nur Plan & Co. (F16)
            if self._ingress_wer is None and not self._lese and plan.zugriff(None) == "kein" \
                    and pfad not in ("", "/index.html", "/karte.js") and not re.match(r"^/(?:api/)?bild/", pfad):
                if (self._sicher_wer and plan.zugriff(self._sicher_wer) == "kein") or \
                        (not self._sicher_wer and methode == "GET" and not OFFEN_GET.match(pfad)):
                    return self._json({"fehler": _("This device is not confirmed yet: open “Fooodie” in the sidebar once – then this works here too.")}, 403)
            if methode == "GET" and pfad in ("", "/index.html", "/karte.js"):  # Seitenleiste
                datei, typ = ("karte.js", "application/javascript; charset=utf-8") if pfad == "/karte.js" else ("seite.html", "text/html; charset=utf-8")
                b = open(os.path.join(HIER, datei), "rb").read()
                self._kopf(200, typ, len(b))
                return self.wfile.write(b)
            m = re.match(r"^/(?:api/)?bild/(\d+)(?:(_klein)|_s(\d+))?\.jpg$", pfad)
            if m:
                p = _bild_pfad(m.group(1), m.group(2), m.group(3))
                if not os.path.exists(p):
                    return self._json({"fehler": _('no picture')}, 404)
                b = open(p, "rb").read()
                self._kopf(200, "image/jpeg", len(b))
                return self.wfile.write(b)
            erg = self._api(methode, pfad.replace("/api", "", 1) if pfad.startswith("/api") else pfad, q, daten or {})
            if erg is None:
                return self._json({"fehler": _('Does not exist: %s') % pfad}, 404)
            if methode == "POST" and _runde["aktiv"] and not pfad.endswith("/runde") and erg is not None:
                runde_senden()      # Stimmen, Vorschläge, Pläne: Fernseher lädt neu
            return self._json(erg)
        except plan.Fehler as e:
            return self._json({"fehler": str(e)}, 400)
        except KeyError as e:          # Pflichtangabe fehlt in der Anfrage (z. B. Skript/Kurzbefehl) – kein Absturz, sondern Hinweis
            traceback.print_exc()
            return self._json({"fehler": _('Missing: %s') % e}, 400)
        except (ValueError, TypeError) as e:
            traceback.print_exc()
            return self._json({"fehler": _('Invalid value: %s') % e}, 400)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            return self._json({"fehler": _('Internal error: %s') % e}, 500)
        finally:
            plan.anfrage_ende()

    def _darf_einstellen(self):
        """Einstellungen ändern: nur HA-Administratoren in der Seitenleiste. Verrät HA das nicht, zählt die Admin-Liste der App."""
        if not self._ingress_wer:
            return False
        a = hauser.ist_ha_admin(self._ingress_id, self._ingress_wer)
        if a is None:
            return self._ingress_wer in plan.admins() or not plan.admins()
        return a

    def _einstellen_pruefen(self):
        if not self._ingress_wer:
            raise plan.Fehler(_('Settings can only be changed in the Fooodie sidebar.'))
        if not self._darf_einstellen():
            raise plan.Fehler(_("Only Home Assistant administrators may change Fooodie's settings."))

    def _api(self, methode, p, q, d):
        sicher = getattr(self, "_sicher_wer", None)
        genannt = d.get("wer") or q.get("wer")
        wer = sicher or genannt
        if methode == "POST" and p != "/geraet" and p not in SYSTEM and not ADMIN_PFAD.match(p):
            if not sicher or (genannt and genannt != sicher):
                raise plan.Fehler(_("This device is not confirmed yet: open “Fooodie” in the sidebar once – then this works here too."))
            d["wer"] = wer = sicher
            if p not in FREI:
                plan.pruefe_wer(sicher)
        elif methode == "POST" and p in SYSTEM and not sicher:
            d["wer"] = wer = ""            # nur mitgeschickt: zählt nicht
        if p == "/geraet" and methode == "POST":
            # Seitenleiste: HA sagt per Ingress, wer es ist. Dashboard-Karte: sie schickt das Token ihrer HA-Anmeldung,
            # HA selbst sagt dazu, wem es gehört (wird nicht gespeichert).
            token = d.pop("ha_token", None)
            person = self._ingress_wer or (hauser.wer_aus_token(token) if token else None)
            if not person:
                raise plan.Fehler(_("This device could not be confirmed – open “Fooodie” once in the sidebar."))
            if plan.zugriff(person) == "kein":
                raise plan.Fehler(_("No access to Fooodie – please ask an admin."))
            alt = str(d.get("alt") or "").strip()
            if alt and db.eins("SELECT 1 FROM api_schluessel WHERE hash=? AND recht='person' AND wer=?",
                               hashlib.sha256(alt.encode()).hexdigest(), person):
                return {"schluessel": alt, "wer": person}             # gilt noch
            roh = "fp_" + secrets.token_urlsafe(32)
            db.tu("INSERT INTO api_schluessel (name, hash, wer, recht, erstellt) VALUES (?,?,?,?,?)",
                  _("Device (dashboard)"), hashlib.sha256(roh.encode()).hexdigest(), person, "person", time.time())
            for alt in db.alle("SELECT id FROM api_schluessel WHERE recht='person' AND wer=? ORDER BY erstellt DESC", person)[20:]:
                db.tu("DELETE FROM api_schluessel WHERE id=?", alt["id"])
            return {"schluessel": roh, "wer": person}
        if p == "/assist" and methode == "POST":
            # HA-Sprachassistent (Automation „Fooodie – voice assistant“ über rest_command.fooodie_post): nur von HA selbst
            if self.client_address[0] not in (HA_KERN, "127.0.0.1"):
                raise plan.Fehler(_("Only for the Home Assistant voice assistant."))
            return assist.antworten(d, lambda datum: einkauf_fuellen(start=datum, tage=1, tage_wahl=[datum]))
        if p == "/assist/einrichten" and methode == "POST":
            plan.pruefe_admin(self._ingress_wer or "")
            try:
                return assist.einrichten(einstellungen.wert("sprachassistent") == "an")
            except assist.Fehler as e:
                raise plan.Fehler(str(e))
            except Exception as e:  # noqa: BLE001
                raise plan.Fehler(_("Home Assistant did not accept the automation: %s") % e)
        if p == "/assist/stand":
            return assist.stand()
        if p == "/ich":
            return {"wer": self._ingress_wer}
        if p in ("", "/status"):
            return {"ok": True, "sprache": einstellungen.wert("language"), "waehler": plan.waehler(), "zugriff": plan.zugriff(self._ingress_wer) if self._ingress_wer else None, "tage": int(os.environ.get("ESSEN_TAGE", "7")),
                    "runde": dict(_runde), "tv": bool(os.environ.get("ESSEN_TV_CAST")), "vorrat": os.environ.get("ESSEN_VORRAT") == "true", "rezepte": db.eins("SELECT COUNT(*) n FROM rezepte WHERE status='ok'")["n"],
                    "ohne_quelle": db.eins("SELECT COUNT(*) n FROM rezepte WHERE status IN ('ohne_quelle','import_fehler')")["n"],
                    "vorschau": db.eins("SELECT COUNT(*) n FROM rezepte WHERE status='vorschau'")["n"], "ki_bilder": bildki.weg() != "aus",
                    "einstellen": self._darf_einstellen(), "einrichtung": self._darf_einstellen() and not _einrichtung_fertig(),
                    "sprachen": uebersetzung.vorhanden()}
        if p == "/plan":
            return plan.uebersicht(d.get("start") or q.get("start"), plan.tage_begrenzen(d.get("tage") or q.get("tage")), wer)
        if p == "/rezepte":
            return {"rezepte": rezepte(d.get("suche") or q.get("suche", ""), d.get("status") or q.get("status", "ok,uebernahme,import_fehler,ohne_quelle"))}
        # ---- API-Schlüssel verwalten: nur Admins, und nur aus der Seitenleiste (dort ist der HA-Benutzer sicher bekannt)
        if p.startswith("/schluessel"):
            if not self._ingress_wer:
                raise plan.Fehler(_('API keys can only be managed in the Fooodie sidebar.'))
            self._einstellen_pruefen()          # API-Schlüssel: nur HA-Administratoren (F18)
            if p == "/schluessel" and methode == "POST":
                name = str(d.get("name") or "").strip()[:60]
                recht = "voll" if d.get("recht") == "voll" else "lesen"
                als = self._ingress_wer          # ein Schlüssel handelt nur als die Person, die ihn anlegt
                if not name:
                    raise plan.Fehler(_('Please give the key a name (what is it for?).'))
                if recht == "voll":
                    plan.pruefe_wer(als)
                roh = "fe_" + secrets.token_urlsafe(32)
                db.tu("INSERT INTO api_schluessel (name, hash, wer, recht, erstellt) VALUES (?,?,?,?,?)",
                      name, hashlib.sha256(roh.encode()).hexdigest(), als if recht == "voll" else "", recht, time.time())
                return {"schluessel": roh, "name": name, "recht": recht, "als": als if recht == "voll" else None}
            if p == "/schluessel/weg" and methode == "POST":
                db.tu("DELETE FROM api_schluessel WHERE id=?", int(d.get("id") or 0))
                return {"ok": True}
            return {"schluessel": db.alle("SELECT id, name, wer, recht, erstellt, zuletzt FROM api_schluessel ORDER BY erstellt DESC")}
        # ---- Bewertungen, Vorlieben (Allergien, mag nicht), doppelte Rezepte
        if p == "/merken":
            # Ansichts-Einstellungen pro Person (Sortierung, Ansicht, Kochmodus …) – gelten auf allen Geräten und Adressen
            if not sicher:                 # nur die eigenen (bestätigt), nie die einer anderen Person
                return {}
            if methode == "POST":
                name = str(d.get("name") or "")
                w = d.get("wert")
                if name == "sprache" and not (w in (None, "") or isinstance(w, str) and re.match(r"^[a-z]{2,3}$", w)):
                    raise plan.Fehler(_("Unknown language."))
                if name not in MERKBAR:
                    raise plan.Fehler(_('Unknown setting.'))
                db.tu("INSERT OR REPLACE INTO gemerkt VALUES (?,?,?)", wer, name, json.dumps(d.get("wert"))[:4000])
                return {"ok": True}
            return {r["name"]: json.loads(r["wert"]) for r in db.alle("SELECT name, wert FROM gemerkt WHERE wer=?", wer)}
        if p == "/aktivitaeten":
            # Reste, Essen gehen …: lesen darf jeder, ändern nur Admins in der Seitenleiste
            if methode == "POST":
                self._einstellen_pruefen()
                try:
                    return aktivitaeten.speichern(d.get("aktivitaeten"))
                except ValueError as e:
                    raise plan.Fehler(str(e))
            return {"aktivitaeten": aktivitaeten.liste(), "haeufigkeit": aktivitaeten.haeufigkeit_namen()}
        if p == "/einrichtung":
            # first start: guided setup (people, AI, shopping list, recipes, storage) – HA admins only
            self._einstellen_pruefen()
            if methode == "POST":
                db.tu("INSERT OR REPLACE INTO gemerkt VALUES ('_system', 'einrichtung', ?)", json.dumps(bool(d.get("fertig", True))))
            return {"fertig": _einrichtung_fertig(), "personen": hauser.personen(), "ich": self._ingress_wer,
                    "admins_ha": hauser.admins()}
        if p == "/ki/modelle":
            # models of an Ollama server for the provider list (address typed in by an admin)
            self._einstellen_pruefen()
            url = str(q.get("url") or d.get("url") or "")
            if not re.match(r"^https?://", url):
                raise plan.Fehler(_("Please enter an address starting with http:// or https://"))
            import anbieter
            return {"modelle": anbieter.modelle(url)}
        if p == "/ki/test" and methode == "POST":
            self._einstellen_pruefen()
            try:
                antwort, quelle = ki.frage_json('Answer ONLY with the JSON object {"ok": true}.', eilig=True)
            except Exception as e:  # noqa: BLE001
                return {"ok": False, "fehler": str(e)[:300]}
            return {"ok": bool(isinstance(antwort, dict) and antwort.get("ok")), "quelle": quelle}
        if p == "/sprachen":
            return {"vorhanden": uebersetzung.vorhanden(), "ha": _ha_sprache(), "namen": uebersetzung.NAMEN,
                    "mitgeliefert": [c for c in uebersetzung.vorhanden() if uebersetzung.mitgeliefert(c)]}
        m = re.match(r"^/sprache/([a-z]{2,3})(?:/(\w+))?$", p)
        if m:
            code, akt = m.group(1), m.group(2)
            if not akt:
                return {"code": code, "texte": uebersetzung.texte(code)}
            self._einstellen_pruefen()
            try:
                if akt == "uebersetzen" and methode == "POST":
                    return uebersetzung.starten(code, d.get("texte"), neu=bool(d.get("neu")), nur_hinweise=bool(d.get("nur_hinweise")))
                if akt == "aendern" and methode == "POST":
                    return uebersetzung.bearbeiten(code, d.get("aenderungen"))
                if akt == "liste":
                    return uebersetzung.liste(code)
                if akt == "stand":
                    return uebersetzung.stand(code)
                if akt == "pruefung":
                    return {"hinweise": uebersetzung.pruefung(code)}
            except ValueError as e:
                raise plan.Fehler(str(e))
            return None
        if p == "/gang" and methode == "POST":
            # menu: starter, side, dessert for the day's dish (recipe or free text)
            return plan.gang_hinzufuegen(d.get("datum"), d.get("art"), wer, d.get("rezept_id"), d.get("text"))
        if p == "/gang/weg" and methode == "POST":
            return plan.gang_entfernen(d.get("id"), wer)
        if p == "/rezepte/einstufung" and methode == "POST":
            # Art (Mittagsgericht/Kuchen …), Aufwand, Kosten von Hand korrigieren – die KI ändert das dann nicht mehr
            plan.pruefe_wer(wer)
            try:
                return auswahl.von_hand(int(d.get("id") or 0), {k: d.get(k) for k in ("art", "aufwand", "kosten")})
            except ValueError as e:
                raise plan.Fehler(str(e))
        if p == "/bewertung" and methode == "POST":
            plan.pruefe_wer(wer)
            try:
                return vorlieben.bewerten(int(d["rezept_id"]), wer, str(d.get("datum") or dt.date.today().isoformat()), d.get("sterne") or 0)
            except ValueError as e:
                raise plan.Fehler(str(e))
        if p.startswith("/vorlieben"):
            if not self._sicher_wer:
                raise plan.Fehler(_("Allergies and preferences only in the Fooodie sidebar (that's where we know for sure who you are)."))
            try:
                if p == "/vorlieben" and methode == "POST":
                    vorlieben.eintragen(self._sicher_wer, d.get("art"), d.get("wert"))
                elif p == "/vorlieben/weg" and methode == "POST":
                    vorlieben.loeschen(self._sicher_wer, d.get("id"))
            except ValueError as e:
                raise plan.Fehler(str(e))
            return {"eigene": vorlieben.eigene(self._sicher_wer)}
        if p.startswith("/doppelte"):
            plan.pruefe_admin(self._ingress_wer or "")
            if p == "/doppelte/zusammen" and methode == "POST":
                behalten, weg = int(d["behalten"]), int(d["weg"])
                try:
                    r = vorlieben.zusammenfuehren(behalten, weg)
                except ValueError as e:
                    raise plan.Fehler(str(e))
                for name in [f for d_ in (rezeptimport.BILDER, rezeptimport.nas_bilder()) if d_
                             for f in glob.glob(os.path.join(d_, "%d.jpg" % weg)) + glob.glob(os.path.join(d_, "%d_*.jpg" % weg))]:
                    try:
                        if r["bild_uebernehmen"]:
                            os.replace(name, name.replace(os.sep + "%d" % weg, os.sep + "%d" % behalten, 1))
                        else:
                            os.remove(name)
                    except OSError:
                        pass
                if r["bild_uebernehmen"]:
                    db.tu("UPDATE rezepte SET bild=? WHERE id=?", int(time.time()) % 100000, behalten)
                return {"ok": True, "doppelte": vorlieben.doppelte()}
            return {"doppelte": vorlieben.doppelte()}
        if p == "/mealie":
            # switch from Mealie: admins in the sidebar only (the Mealie address is in the home network)
            self._einstellen_pruefen()
            if methode == "POST":
                try:
                    return mealie.starten(d.get("url"), d.get("token"), self._ingress_wer)
                except ValueError as e:
                    raise plan.Fehler(str(e))
            return dict(mealie.stand, ha_integration=bool(mealie.ha_integration()))
        if p == "/einstellungen":
            self._einstellen_pruefen()
            if methode == "POST":
                try:
                    erg = einstellungen.setzen(d.get("werte") or {})
                    if "sprachassistent" in (d.get("werte") or {}):
                        # Sprachassistent an/aus: Automation in HA gleich anlegen bzw. entfernen
                        try:
                            erg["sprachassistent"] = assist.einrichten(einstellungen.wert("sprachassistent") == "an")
                        except Exception as e:  # noqa: BLE001
                            erg["sprachassistent"] = {"meldung": _("Home Assistant did not accept the automation: %s") % e}
                    return erg
                except (ValueError, KeyError) as e:
                    raise plan.Fehler(str(e))
                except Exception as e:  # noqa: BLE001 – Supervisor nicht erreichbar
                    raise plan.Fehler(_('Could not save the settings: %s') % e)
            return einstellungen.alle()
        if p == "/erinnerung/test" and methode == "POST":
            plan.pruefe_admin(self._ingress_wer or "")
            heute = dt.date.today()
            return {"offen": erinnerung.offene_abstimmung(), "auftauen": erinnerung.auftauen(heute + dt.timedelta(days=1)),
                    "einkauf": erinnerung.fehlender_einkauf(heute, _offene_einkaufsliste() if ha.verfuegbar() else []),
                    "tage": [x.isoformat() for x in erinnerung.zu_pruefende_tage(heute)]}
        if p == "/speicher":
            plan.pruefe_admin(self._sicher_wer or "")
            return speicher_stand()
        if p == "/rezept/neu" and methode == "POST":
            plan.pruefe_wer(wer)
            return rezept_neu(d)
        m = re.match(r"^/rezept/(\d+)(?:/(\w+))?$", p)
        if m:
            rid, akt = int(m.group(1)), m.group(2)
            r = db.rezept(rid)
            if not r:
                raise plan.Fehler(_('Recipe does not exist.'))
            if not akt:
                r["einordnung"] = plan.einordnung(r)
                try:
                    r["filter_tags"] = {str(k): v["passt"] for k, v in filterliste.tags_von(r["id"]).items()}
                    r["filter_hand"] = [str(k) for k, v in filterliste.tags_von(r["id"]).items() if v["quelle"] == "hand"]
                except Exception:  # noqa: BLE001
                    traceback.print_exc()
                r["schritt_zutaten"] = zutaten.schritt_zuordnung(r["zutaten"], r["schritte"])
                r["kommentare"] = db.alle("SELECT id, wer, text, schritt, zeit FROM kommentare WHERE rezept_id=? ORDER BY zeit", rid)
                return r
            if akt == "kommentar" and methode == "POST":
                plan.pruefe_wer(wer)
                text = (d.get("text") or "").strip()
                if not text:
                    raise plan.Fehler(_('The note is empty.'))
                schritt = d.get("schritt")
                kid = db.tu("INSERT INTO kommentare (rezept_id, wer, text, schritt, zeit) VALUES (?,?,?,?,?)",
                            rid, wer, text[:2000], int(schritt) if schritt is not None else None, time.time())
                return {"id": kid}
            if akt == "kommentar_weg" and methode == "POST":
                plan.pruefe_wer(wer)
                k = db.eins("SELECT * FROM kommentare WHERE id=? AND rezept_id=?", int(d.get("id") or 0), rid)
                if not k or k["wer"] != wer:
                    raise plan.Fehler(_('Only your own notes can be deleted.'))
                db.tu("DELETE FROM kommentare WHERE id=?", k["id"])
                return {"ok": True}
            if methode != "POST":      # Aktionen ändern etwas – nie per GET (Vorabladen, Link-Vorschau, essen_get …)
                raise plan.Fehler(_('Only via POST.'))
            plan.pruefe_wer(wer)
            if akt == "uebernehmen":
                for k in ("titel", "zutaten", "schritte", "portionen"):
                    if k in d:
                        r[k] = d[k]
                r["status"] = "ok"
                r["hinweis"] = None
                db.rezept_speichern(r, rid)
                return rezept_kurz(db.rezept(rid))
            if akt in ("verwerfen", "loeschen"):
                if akt == "verwerfen" and r["status"] != "vorschau":
                    raise plan.Fehler(_('Only freshly imported recipes (preview) can be discarded.'))
                if akt == "loeschen":
                    # Endgültig löschen: nur Admins; nicht, solange es heute oder später im Plan steht
                    plan.pruefe_admin(wer)
                    geplant = db.eins("SELECT datum FROM vorschlaege WHERE rezept_id=? AND datum>=? ORDER BY datum LIMIT 1", rid, str(plan.heute()))
                    if geplant:
                        raise plan.Fehler(_('Still in the plan (%s) – replace it there first, then delete.') % geplant["datum"])
                    for t in ("bewertungen", "kommentare", "uebernommen"):
                        db.tu("DELETE FROM %s WHERE rezept_id=?" % t, rid)
                db.tu("DELETE FROM rezepte WHERE id=?", rid)
                ordner = [d for d in (rezeptimport.BILDER, rezeptimport.nas_bilder()) if d]
                for pf in [os.path.join(d, "%d%s.jpg" % (rid, e)) for d in ordner for e in ("", "_klein")] + \
                        [f for d in ordner for f in glob.glob(os.path.join(d, "%d_s*.jpg" % rid))]:
                    try:
                        os.remove(pf)
                    except OSError:
                        pass
                return {"ok": True}
            if akt == "bearbeiten" and methode == "POST":
                # Rezept nachträglich korrigieren – Status (z. B. Vorschau) bleibt, wie er ist
                if "titel" in d and not str(d["titel"]).strip():
                    raise plan.Fehler(_('The title must not be empty.'))
                for k in ("titel", "quelle"):
                    if k in d:
                        r[k] = (str(d[k] or "").strip() or None) if k == "quelle" else str(d[k]).strip()
                for k in ("portionen", "minuten"):
                    if k in d:
                        try:
                            r[k] = int(d[k]) if d[k] not in (None, "") else None
                        except (TypeError, ValueError):
                            raise plan.Fehler(_('%s must be a number.') % k.capitalize())
                for k in ("zutaten", "schritte"):
                    if k in d:
                        r[k] = [str(x).strip() for x in (d[k] or []) if str(x).strip()]
                db.rezept_speichern(dict(r, bild=r.get("bild")), rid)
                if r.get("bild", 0) > 1:      # Bildversion behalten
                    db.tu("UPDATE rezepte SET bild=? WHERE id=?", r["bild"], rid)
                return db.rezept(rid)
            if akt == "bild" and methode == "POST":
                # Bild nachträglich setzen: hochgeladene Datei (base64) oder Bild-Link. „bild“ wird zur Versionsnummer,
                # damit Browser das neue Bild laden statt des alten aus dem Zwischenspeicher.
                if d.get("daten"):
                    roh = base64.b64decode(str(d["daten"]).split(",")[-1])
                elif d.get("url"):
                    if not re.match(r"^https?://", d["url"].strip()):
                        raise plan.Fehler(_('Please give an image link (https://…).'))
                    roh = rezeptimport.bild_laden(d["url"].strip())
                    if not roh:
                        raise plan.Fehler(_('The image link could not be loaded (the site probably blocks it). Save the image in your browser and upload it as a file.'))
                else:
                    raise plan.Fehler(_('No image given.'))
                if len(roh) > MAX_DATEI:
                    raise plan.Fehler(_('Image too large (max. 20 MB).'))
                try:
                    rezeptimport.bild_speichern(rid, roh)
                except Exception:  # noqa: BLE001
                    raise plan.Fehler(_('That is not an image the app can read (JPEG, PNG, WebP …).'))
                version = int(time.time())
                db.tu("UPDATE rezepte SET bild=? WHERE id=?", version, rid)
                return {"bild": version}
            if akt == "ki_bild" and methode == "POST":
                # ✨ KI-Bild per Klick (vor allem für selbst geschriebene Rezepte)
                plan.pruefe_wer(wer)
                try:
                    roh, woher = bildki.erzeugen(r)
                    rezeptimport.bild_speichern(rid, roh)
                except bildki.Fehler as e:
                    raise plan.Fehler(str(e))
                except Exception:  # noqa: BLE001
                    traceback.print_exc()
                    raise plan.Fehler(_("The AI image could not be saved."))
                version = int(time.time())
                db.tu("UPDATE rezepte SET bild=? WHERE id=?", version, rid)
                return {"bild": version, "weg": woher}
            if akt == "uebersetzen":
                # nur übersetzen und zurückgeben – gespeichert wird erst im Editor
                try:
                    return rezept_uebersetzen.uebersetzen(r, d.get("ziel"))
                except rezept_uebersetzen.Fehler as e:
                    raise plan.Fehler(str(e))
            if akt == "neu_importieren" and r.get("quelle"):
                return {"job": import_anstossen(r["quelle"], wer)}
            return None
        m = re.match(r"^/bild64/(\d+)(?:_s(\d+))?$", p)
        if m:
            pf = _bild_pfad(m.group(1), m.group(2) is None, m.group(2))
            if not os.path.exists(pf):
                return {"bild": None}
            return {"bild": "data:image/jpeg;base64," + base64.b64encode(open(pf, "rb").read()).decode()}
        if p == "/import/sammel" and methode == "POST":
            return sammel_import(d.get("urls"), wer, melden=d.get("melden", True) is not False)
        if p == "/import" and methode == "POST":
            plan.pruefe_wer(wer)
            u = (d.get("url") or "").strip()
            if u and not (d.get("text") or "").strip() and not d.get("dateien") and not d.get("trotzdem"):
                alt = db.eins("SELECT id, titel FROM rezepte WHERE quelle=? AND status NOT IN ('import_fehler','vorschau')", u)      # gleicher Link schon da: nicht doppelt anlegen
                if alt:
                    return {"schon_da": alt}
            return {"job": import_anstossen(d.get("url"), wer, text=d.get("text"), dateien=d.get("dateien"))}
        if p == "/import" and methode == "GET":
            # Übersicht der letzten Importe (auch laufende) – für Fehlersuche ohne Job-Nummer
            liste = db.alle("SELECT id, url, wer, status, rezept_id, fehler, zeit, auto FROM importe ORDER BY id DESC LIMIT 20")
            for j in liste:
                j["fortschritt"], j["schritt"] = _stand.get(j["id"], (100, "") if j["status"] in ("fertig", "fehler") else (0, _('Waiting …')))
            return {"importe": liste, "laufend": [j["id"] for j in liste if j["status"] not in ("fertig", "fehler")]}
        m = re.match(r"^/import/(\d+)$", p)
        if m:
            j = db.eins("SELECT * FROM importe WHERE id=?", int(m.group(1)))
            if j:
                j.pop("text", None)
                j["fortschritt"], j["schritt"] = _stand.get(j["id"], (100, "") if j["status"] in ("fertig", "fehler") else (0, _('Waiting …')))
            if j and j["rezept_id"]:
                j["rezept"] = db.rezept(j["rezept_id"])
            return j or {"status": "unbekannt"}
        if p == "/vorschlag" and methode == "POST":
            if d.get("aenderung"):
                return {"id": plan.aenderung(d["datum"], int(d["rezept_id"]), wer, d.get("notiz"))}
            return {"id": plan.vorschlagen(d["datum"], int(d["rezept_id"]), wer)}
        if p == "/plan/verschieben" and methode == "POST":
            plan.verschieben(d.get("von"), d.get("nach"), wer)
            return {"ok": True}
        if p == "/abstimmung":
            if methode == "POST":
                return abstimmung_senden(wer, d.get("start"), d.get("tage"), test=bool(d.get("test")))
            return plan.offene_karten(wer)
        if p == "/vorschlag/fest" and methode == "POST":
            return plan.festlegen(int(d["id"]), wer, d.get("fest", True) is not False)
        if p == "/tag/leeren" and methode == "POST":
            return plan.tag_leeren(d.get("datum"), wer)
        if p == "/plan/fuer_alle" and methode == "POST":
            return plan.fuer_alle_genehmigen(int(d["plan_id"]), wer)
        if p == "/vorschlag/loeschen" and methode == "POST":
            if not d.get("id"):
                raise plan.Fehler(_('Please give the suggestion.'))
            return plan.vorschlag_loeschen(int(d["id"]), wer)
        if p == "/vorschlag/weg" and methode == "POST":
            plan.zuruecknehmen(int(d["id"]), wer)
            return {"ok": True}
        if p == "/stimme" and methode == "POST":
            plan.abstimmen(int(d["vorschlag_id"]), wer, d.get("wert"))
            return {"ok": True, "tag": plan.tag(db.eins("SELECT datum FROM vorschlaege WHERE id=?", int(d["vorschlag_id"]))["datum"])}
        if p == "/plan/hand" and methode == "POST":
            return plan.hand_plan(wer, d.get("tage") or {})
        if p == "/plan/ki" and methode == "POST":
            return plan.ki_plan(wer, d.get("start"), plan.tage_begrenzen(d.get("tage")))
        if p == "/plan/ki_tag" and methode == "POST":
            if not d.get("datum"):
                raise plan.Fehler(_('Please give a day.'))
            return plan.ki_tag(wer, d["datum"], (d.get("grund") or "").strip() or None, fest=bool(d.get("fest")))
        if p == "/filter":
            if methode == "GET":
                return filterliste.liste()
            if not self._ingress_wer:
                raise plan.Fehler(_('Filters can only be changed in the Fooodie sidebar.'))
            plan.pruefe_admin(self._ingress_wer)
            try:
                if d.get("loeschen"):
                    filterliste.loeschen(d["loeschen"])
                elif d.get("verschieben"):
                    filterliste.verschieben(d["verschieben"], d.get("richtung", 1))
                else:
                    filterliste.speichern(d)
            except (filterliste.Fehler, ValueError, TypeError) as e:
                raise plan.Fehler(str(e))
            return filterliste.liste()
        if p == "/filter/zuordnung" and methode == "POST":
            plan.pruefe_admin(self._ingress_wer or "")
            try:
                filterliste.zuordnung_setzen(int(d["rezept_id"]), int(d["filter_id"]), d.get("passt"))
            except (filterliste.Fehler, KeyError, ValueError, TypeError) as e:
                raise plan.Fehler(str(e) if isinstance(e, filterliste.Fehler) else _('Give a recipe and a filter.'))
            return {"ok": True, "tags": {str(k): v["passt"] for k, v in filterliste.tags_von(int(d["rezept_id"])).items()}}
        if p == "/lernen":
            plan.pruefe_admin(self._sicher_wer or "")
            return lernen.uebersicht()
        if p == "/plan/genehmigen" and methode == "POST":
            return plan.genehmigen(int(d["plan_id"]), wer)
        if p == "/einkauf/fuellen" and methode == "POST":
            tw = d.get("tage_wahl")
            if tw is not None and not isinstance(tw, list):
                raise plan.Fehler(_('tage_wahl must be a list of days.'))
            return einkauf_fuellen(bool(d.get("nur_sortieren")), d.get("tage"), d.get("start"), d.get("auswahl"), tw,
                                   neu=bool(d.get("neu")))
        if p == "/drucken" and methode == "POST":
            plan.pruefe_wer(wer)
            skript = (os.environ.get("ESSEN_DRUCK_SKRIPT") or "").strip()
            if not skript:
                raise plan.Fehler(_('No print script set (app option druck_skript).'))
            ha.dienst("script", skript.replace("script.", "", 1))
            return {"ok": True}
        if p == "/runde":
            if methode == "POST":
                aktion = d.get("aktion")
                if aktion == "start":
                    return runde_start(wer, d.get("start"), d.get("tage"))
                if aktion == "ende":
                    return runde_ende(wer)
                return runde_fokus(d)
            return dict(_runde)
        # ---- Strichcode-Scanner am Wand-Tablet
        if p == "/einkauf/barcode" and methode == "POST":
            return barcode_scan(d.get("code") or d.get("value"), d.get("quelle") or d.get("scanner") or "")
        if p == "/produkte/unbekannt":
            if methode == "POST":
                plan.pruefe_wer(wer)
                return barcode_benennen(d.get("ean"), d.get("name"))
            return {"unbekannt": scanner.unbekannte()}
        # ---- Vorrat
        m = re.match(r"^/produkt/(\d+)$", p)
        if m:
            return vorrat.produkt(m.group(1))
        if p == "/bestand":
            if methode == "POST":
                plan.pruefe_wer(wer)
                erg = vorrat.einbuchen(d, wer)
                erg["gestrichen"] = einkauf_abhaken(erg["zutat"], d.get("name"))
                return erg
            return dict(vorrat.uebersicht(), unbekannt=scanner.unbekannte())
        if p == "/bestand/raus" and methode == "POST":
            z = vorrat.verbrauchen(wer, d.get("id"), d.get("ean"), d.get("zutat"), d.get("menge"))
            return {"zutat": z, "nachgefuellt": mindest_pruefen()}
        if p == "/mindest" and methode == "POST":
            vorrat.mindest_setzen(d.get("zutat"), d.get("menge"), d.get("einheit"), wer)
            return {"ok": True, "nachgefuellt": mindest_pruefen()}
        if p == "/gekocht" and methode == "POST":
            erg = vorrat.gekocht(d["datum"], wer)
            erg["nachgefuellt"] = mindest_pruefen()
            return erg
        m = re.match(r"^/rezepte_mit/(.+)$", p)
        if m:
            return {"rezepte": vorrat.rezepte_fuer(urllib.parse.unquote(m.group(1)).lower())}
        if p == "/einkauf/beschreibungen":
            return einkauf.fuer_gemerkt()       # für das Druckskript: Eintrag -> „für …“
        if p == "/einkauf/vorschau" and methode == "POST":
            # Vorschau im Hintergrund mit Fortschritt (die KI-Einordnung kann dauern) -> {job}
            tw = d.get("tage_wahl")
            if tw is not None and not isinstance(tw, list):
                raise plan.Fehler(_('tage_wahl must be a list of days.'))
            return {"job": vorschau_starten(d.get("start"), plan.tage_begrenzen(d.get("tage")), tw)}
        m = re.match(r"^/einkauf/vorschau/(\w+)$", p)
        if m:
            j = _vorschauen.get(m.group(1))
            if not j:
                raise plan.Fehler(_('This calculation no longer exists – please tap “Next” again.'))
            return j
        if p == "/einkauf" and methode == "POST":
            tw = d.get("tage_wahl")
            if tw is not None and not isinstance(tw, list):
                raise plan.Fehler(_('tage_wahl must be a list of days.'))
            if d.get("nur_tage"):
                return einkauf.berechnen([], d.get("start"), plan.tage_begrenzen(d.get("tage")),
                                         merken=False, nur_tage=True)
            return einkauf.berechnen([str(x)[:200] for x in (d.get("vorhanden") or [])[:500]], d.get("start"), plan.tage_begrenzen(d.get("tage")),
                                     merken=not d.get("testlauf"), tage_wahl=tw)
        if p == "/vorrat":
            if methode == "POST":
                plan.pruefe_wer(wer)
                if d.get("alle"):
                    einkauf.ist_alle(d["name"])
                elif "ist_vorrat" in d:
                    einkauf.vorrat_setzen(d["name"], bool(d["ist_vorrat"]))
            return {"vorrat": einkauf.vorrat_liste()}
        return None


def main():
    # Der Import-Browser läuft als pwuser: er soll Datenbank, Einstellungen und Schlüssel unter /data nicht lesen können
    if os.name == "posix" and os.geteuid() == 0 and os.path.isdir("/data"):
        try:
            os.chmod("/data", 0o700)
        except OSError:
            pass
    db.con()
    vorrat.einrichten()
    # mitten im Import abgebrochen (z. B. Absturz an einem riesigen Bild): nicht noch einmal versuchen
    db.tu("UPDATE importe SET status='fehler', fehler='Abgebrochen (Neustart der App)' WHERE status='laeuft'")
    for j in db.alle("SELECT id FROM importe WHERE status='wartet' ORDER BY id"):
        _importe.put(j["id"])            # nach Neustart weitermachen
    ki.eigene_sperre_aufraeumen()
    threading.Thread(target=pdf_bilder_nachholen, daemon=True).start()
    threading.Thread(target=schritt_bilder_nachholen, daemon=True).start()
    threading.Thread(target=gruppen_nachholen, daemon=True).start()
    threading.Thread(target=nas_pflege, daemon=True).start()
    if ha.verfuegbar():
        threading.Thread(target=erinnerung.laufen, args=(lambda n, t, x, z: nachricht(n, t, x, z), _offene_einkaufsliste), daemon=True).start()
    threading.Thread(target=_import_arbeiter, daemon=True).start()
    auswahl.regeln_nachholen()
    auswahl.nachpruefen()
    threading.Thread(target=auswahl.hintergrund, daemon=True).start()
    threading.Thread(target=filterliste.hintergrund, daemon=True).start()
    rezeptsuche.importieren = lambda url, wer: import_anstossen(url, wer, auto=True)
    rezeptsuche.melden = _suche_melden
    plan.SUCHE = rezeptsuche.starten
    print(_('fooodie running on port %d') % PORT, flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
