"""Vorratsregal: Produkte per Strichcode einbuchen (mit Ablaufdatum), verbrauchen, Mindestbestand, bald ablaufend.

Mengen im Bestand stehen in Grundeinheiten (g, ml oder stk), zugeordnet einer Zutat aus dem Katalog
(„Weihenstephan H-Milch 3,5 %“ -> milch), damit Rezepte, Einkaufsliste und Plan damit rechnen können.
Produktdaten kommen von Open Food Facts (nur der Strichcode wird abgefragt) und werden gemerkt.
"""
import datetime as dt
import json
import re
import time
import urllib.request

import plan
import speicher as db
import zutaten
from i18n import _

SCHEMA = """
CREATE TABLE IF NOT EXISTS produkte (
  ean TEXT PRIMARY KEY, name TEXT, marke TEXT, zutat TEXT, menge REAL, einheit TEXT, haltbar_tage INTEGER, zeit REAL
);
CREATE TABLE IF NOT EXISTS bestand (
  id INTEGER PRIMARY KEY, zutat TEXT NOT NULL, ean TEXT, name TEXT, menge REAL, einheit TEXT, ablauf TEXT, zeit REAL, wer TEXT
);
CREATE TABLE IF NOT EXISTS mindest (zutat TEXT PRIMARY KEY, menge REAL, einheit TEXT);
CREATE TABLE IF NOT EXISTS gekocht (datum TEXT PRIMARY KEY, rezept_id INTEGER, zeit REAL);
"""
HALTBAR = {"Obst & Gemüse": 6, "Brot & Backwaren": 4, "Kühlregal": 10, "Fleisch & Fisch": 3, "Nudeln, Reis & Konserven": 365,
           "Backen & Gewürze": 365, "Getränke": 180, "Tiefkühl": 180, "Drogerie & Haushalt": 730, "Sonstiges": 30}
BALD_TAGE = 3
OFF = "https://world.openfoodfacts.org/api/v2/product/%s.json?fields=product_name,product_name_de,brands,quantity,product_quantity,product_quantity_unit,categories_tags"


def einrichten():
    db.con().executescript(SCHEMA)


def _heute():
    return plan.heute()


def _zutat_von(text):
    t = zutaten.zerlege(text)
    return t[0]["name"] if t and t[0]["bekannt"] else (zutaten.katalog_suche(text) or (text or "").strip().lower())


def _menge_aus(text):
    """„500 g“, „1,5 l“, „6 x 0,33 l“ -> (menge, einheit) in g/ml/stk."""
    t = (text or "").lower().replace(",", ".")[:60]            # Open Food Facts liefert mal sehr lange Angaben
    m = re.search(r"(\d+)\s*x\s*(\d+(?:\.\d+)?)\s*(kg|g|ml|cl|l)\b", t)
    faktor = 1
    if m:
        faktor, t = float(m.group(1)), "%s %s" % (m.group(2), m.group(3))
    m = re.search(r"(\d+(?:\.\d+)?)\s*(kg|g|ml|cl|l)\b", t)
    if not m:
        return 1.0, "stk"
    zahl, e = float(m.group(1)) * faktor, m.group(2)
    return {"kg": (zahl * 1000, "g"), "g": (zahl, "g"), "l": (zahl * 1000, "ml"), "cl": (zahl * 10, "ml"), "ml": (zahl, "ml")}[e]


def produkt(ean):
    """Bekanntes Produkt oder Vorschlag aus Open Food Facts. -> dict mit name, zutat, menge, einheit, haltbar_tage."""
    ean = re.sub(r"\D", "", str(ean or ""))
    if len(ean) < 8:
        raise plan.Fehler(_('Not a valid barcode.'))
    p = db.eins("SELECT * FROM produkte WHERE ean=?", ean)
    if p:
        p["bekannt"] = True
        return p
    name, marke, menge, einheit, quelle = "", "", 1.0, "stk", None
    try:
        req = urllib.request.Request(OFF % ean, headers={"User-Agent": _('fooodie/1.3 (Home Assistant app)')})
        with urllib.request.urlopen(req, timeout=12) as r:
            d = json.loads(r.read().decode())
        if d.get("status") == 1:
            pr = d.get("product") or {}
            name = (pr.get("product_name_de") or pr.get("product_name") or "").strip()
            marke = (pr.get("brands") or "").split(",")[0].strip()
            if pr.get("product_quantity") and pr.get("product_quantity_unit") in ("g", "ml"):
                menge, einheit = float(pr["product_quantity"]), pr["product_quantity_unit"]
            else:
                menge, einheit = _menge_aus(pr.get("quantity"))
            quelle = "openfoodfacts"
    except Exception:  # noqa: BLE001 – ohne Netz: von Hand eingeben
        pass
    zutat = _zutat_von(name) if name else ""
    abt = zutaten.abteilung(zutat) or "Sonstiges"
    return {"ean": ean, "name": name, "marke": marke, "zutat": zutat, "menge": menge, "einheit": einheit,
            "haltbar_tage": HALTBAR.get(abt, 30), "bekannt": False, "quelle": quelle}


def einbuchen(d, wer):
    """d: ean?, name, zutat, menge, einheit, ablauf (YYYY-MM-DD), anzahl. Merkt Produkt und Haltbarkeit."""
    plan.pruefe_wer(wer)
    name = str(d.get("name") or "").strip()[:120]
    zutat = (str(d.get("zutat") or "").strip().lower() or _zutat_von(name))[:80]
    if not zutat:
        raise plan.Fehler(_('Please say what it is.'))
    menge, einheit = _menge_pruefen(d.get("menge") or 1), d.get("einheit") or "stk"
    if einheit not in ("g", "ml", "stk"):
        raise plan.Fehler(_('Unit must be g, ml or stk.'))
    ablauf = d.get("ablauf") or None
    if ablauf:
        dt.date.fromisoformat(ablauf)
    anzahl = max(1, min(int(d.get("anzahl") or 1), 24))
    ean = re.sub(r"\D", "", str(d.get("ean") or "")) or None
    for _x in range(anzahl):
        db.tu("INSERT INTO bestand (zutat, ean, name, menge, einheit, ablauf, zeit, wer) VALUES (?,?,?,?,?,?,?,?)",
              zutat, ean, name or zutat, menge, einheit, ablauf, time.time(), wer)
    if ean:
        haltbar = (dt.date.fromisoformat(ablauf) - _heute()).days if ablauf else None
        alt = db.eins("SELECT haltbar_tage FROM produkte WHERE ean=?", ean)
        db.tu("INSERT OR REPLACE INTO produkte (ean, name, marke, zutat, menge, einheit, haltbar_tage, zeit) VALUES (?,?,?,?,?,?,?,?)",
              ean[:20], name, str(d.get("marke") or "")[:80], zutat, menge, einheit,
              haltbar if haltbar and haltbar > 0 else (alt or {}).get("haltbar_tage"), time.time())
    return {"zutat": zutat, "anzahl": anzahl}


def verbrauchen(wer, id=None, ean=None, zutat=None, menge=None):
    """Eine Packung (älteste zuerst) oder eine Teilmenge austragen. -> betroffene Zutat."""
    plan.pruefe_wer(wer)
    if id:
        rows = db.alle("SELECT * FROM bestand WHERE id=?", int(id))
    elif ean:
        rows = db.alle("SELECT * FROM bestand WHERE ean=? ORDER BY COALESCE(ablauf,'9999'), id", re.sub(r"\D", "", str(ean)))
    else:
        rows = db.alle("SELECT * FROM bestand WHERE zutat=? ORDER BY COALESCE(ablauf,'9999'), id", (zutat or "").lower())
    if not rows:
        raise plan.Fehler(_('None of it is in the pantry.'))
    r = rows[0]
    if menge and float(menge) < r["menge"]:
        db.tu("UPDATE bestand SET menge=? WHERE id=?", r["menge"] - float(menge), r["id"])
    else:
        db.tu("DELETE FROM bestand WHERE id=?", r["id"])
    return r["zutat"]


def abziehen(zutat_liste):
    """Rezeptzutaten (Texte) vom Bestand abziehen, älteste Packung zuerst. Nur passende Einheiten."""
    abgezogen = []
    for text in zutat_liste:
        for z in zutaten.zerlege(text):
            dim, wert = zutaten._in_basis(z)
            if dim is None or wert is None:
                continue
            einheit = "stk" if dim.startswith("stk") else dim
            rest = wert
            for r in db.alle("SELECT * FROM bestand WHERE zutat=? AND einheit=? ORDER BY COALESCE(ablauf,'9999'), id", z["name"], einheit):
                if rest <= 0:
                    break
                nimm = min(rest, r["menge"])
                if nimm >= r["menge"] - 1e-6:
                    db.tu("DELETE FROM bestand WHERE id=?", r["id"])
                else:
                    db.tu("UPDATE bestand SET menge=? WHERE id=?", r["menge"] - nimm, r["id"])
                rest -= nimm
            if rest < wert:
                abgezogen.append(z["anzeige"])
    return abgezogen


def gekocht(datum, wer):
    plan.pruefe_wer(wer)
    if db.eins("SELECT 1 FROM gekocht WHERE datum=?", datum):
        raise plan.Fehler(_('This day is already marked as cooked.'))
    rid = plan.gewinner_rezept(datum)
    if not rid:
        raise plan.Fehler(_('No dish is fixed for this day.'))
    r = db.rezept(rid)
    weg = abziehen(r["zutaten"])
    db.tu("INSERT INTO gekocht VALUES (?,?,?)", datum, rid, time.time())
    return {"abgezogen": weg}


def summen():
    """zutat -> {menge, einheit} (nur gleiche Einheit wird addiert, sonst die häufigste)."""
    s = {}
    for r in db.alle("SELECT zutat, einheit, SUM(menge) m FROM bestand GROUP BY zutat, einheit"):
        if r["zutat"] not in s or r["m"] > s[r["zutat"]]["menge"]:
            s[r["zutat"]] = {"menge": r["m"], "einheit": r["einheit"]}
    return s


def knapp():
    """Zutaten unter Mindestbestand -> [{zutat, fehlt, einheit}]."""
    s = summen()
    erg = []
    for m in db.alle("SELECT * FROM mindest"):
        hat = s.get(m["zutat"], {}).get("menge", 0) if s.get(m["zutat"], {}).get("einheit", m["einheit"]) == m["einheit"] else 0
        if hat < m["menge"]:
            erg.append({"zutat": m["zutat"], "fehlt": m["menge"] - hat, "einheit": m["einheit"]})
    return erg


def bald_ablaufend(tage=BALD_TAGE):
    grenze = (_heute() + dt.timedelta(days=tage)).isoformat()
    return db.alle("SELECT * FROM bestand WHERE ablauf IS NOT NULL AND ablauf<=? ORDER BY ablauf", grenze)


def mindest_setzen(zutat, menge, einheit, wer):
    plan.pruefe_wer(wer)
    zutat = str(zutat or "").lower().strip()[:80]
    if einheit not in (None, "", "g", "ml", "stk"):
        raise plan.Fehler(_('Unit must be g, ml or stk.'))
    if not menge or _menge_pruefen(menge) <= 0:
        db.tu("DELETE FROM mindest WHERE zutat=?", zutat)
    else:
        db.tu("INSERT OR REPLACE INTO mindest VALUES (?,?,?)", zutat, _menge_pruefen(menge), einheit or "stk")


def _menge_pruefen(x):
    """Endliche Zahl zwischen 0 und 1 000 000 (keine „inf“, kein „nan“)."""
    import math
    try:
        m = float(x)
    except (TypeError, ValueError):
        raise plan.Fehler(_('Quantity must be a number.'))
    if not math.isfinite(m) or m < 0 or m > 1_000_000:
        raise plan.Fehler(_('Quantity must be between 0 and 1,000,000.'))
    return m


def uebersicht():
    heute = _heute()
    m = {r["zutat"]: r for r in db.alle("SELECT * FROM mindest")}
    s = summen()
    gruppen = {}
    for r in db.alle("SELECT * FROM bestand ORDER BY zutat, COALESCE(ablauf,'9999'), id"):
        g = gruppen.setdefault(r["zutat"], {"zutat": r["zutat"], "anzeige": zutaten._anzeige(r["zutat"] if zutaten.eintrag(r["zutat"]) else None, r["zutat"]),
                                            "packungen": [], "abteilung": zutaten.abteilung(r["zutat"]) or "Sonstiges"})
        if r["ablauf"]:
            r["tage"] = (dt.date.fromisoformat(r["ablauf"]) - heute).days
        g["packungen"].append(r)
    for z, mm in m.items():
        gruppen.setdefault(z, {"zutat": z, "anzeige": zutaten._anzeige(z if zutaten.eintrag(z) else None, z), "packungen": [],
                               "abteilung": zutaten.abteilung(z) or "Sonstiges"})
    reihe = {a: i for i, a in enumerate(zutaten.ABTEILUNGEN)}
    liste = []
    for g in gruppen.values():
        g["summe"] = s.get(g["zutat"])
        g["mindest"] = m.get(g["zutat"])
        g["knapp"] = bool(g["mindest"]) and (not g["summe"] or (g["summe"]["einheit"] == g["mindest"]["einheit"] and g["summe"]["menge"] < g["mindest"]["menge"]))
        tage = [p["tage"] for p in g["packungen"] if p.get("tage") is not None]
        g["frueheste"] = min(tage) if tage else None
        liste.append(g)
    liste.sort(key=lambda g: (reihe.get(g["abteilung"], 99), g["anzeige"].lower()))
    return {"vorrat": liste, "bald": [dict(r, tage=(dt.date.fromisoformat(r["ablauf"]) - heute).days) for r in bald_ablaufend()],
            "knapp": knapp(), "gekocht": [r["datum"] for r in db.alle("SELECT datum FROM gekocht WHERE datum>=?", (heute - dt.timedelta(days=7)).isoformat())]}


def rezepte_fuer(zutat):
    """Eigene Rezepte, die diese Zutat verwenden (für „läuft bald ab“)."""
    erg = []
    for r in db.alle("SELECT id, titel, bild, zutaten FROM rezepte WHERE status IN ('ok','ohne_quelle','uebernahme','import_fehler')"):
        if any(t["name"] == zutat for z in json.loads(r["zutaten"] or "[]") for t in zutaten.zerlege(z)):
            erg.append({"id": r["id"], "titel": r["titel"], "bild": r["bild"]})
    return erg
