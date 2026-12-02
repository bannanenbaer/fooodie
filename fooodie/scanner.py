"""Strichcode-Scanner am Wand-Tablet: leere Packung scannen -> Produkt auf die Einkaufsliste, eine Packung aus dem Vorrat.

Ablauf (HA-Automation auf das Event kiosk_barcode_scanned -> POST /api/einkauf/barcode {code, quelle}):
1. Name finden: erst eigene Produkte (schon mal gescannt/eingebucht), dann Open Food Facts. Gefundenes wird gemerkt,
   damit es beim nächsten Mal ohne Internet geht.
2. Auf die Einkaufsliste: als Zutat aus dem Katalog („Milch“), sonst als Produktname. Steht es schon drauf, nichts doppelt.
   Unbekannter Code: „Unbekannter Artikel (EAN …)“ – in der App (Vorrat) nachbenennen.
3. Vorrat: eine Packung austragen (gleicher Strichcode, sonst gleiche Zutat), falls da.
Derselbe Code innerhalb weniger Sekunden zählt nur einmal (Kamera erkennt manchmal doppelt).
"""
import re
import threading
import time

import einkauf
import speicher as db
import vorrat
import zutaten
from i18n import _

SPERRE_S = 10
UNBEKANNT = 'Unknown item (EAN %s)'
_zuletzt = {}
_lock = threading.Lock()


def _code(code):
    c = re.sub(r"\D", "", str(code or ""))
    if len(c) not in (8, 12, 13, 14):
        raise ValueError(_('Not a valid barcode: %s') % code)
    return c


def doppelt(code, jetzt=None):
    """True, wenn derselbe Code eben erst gescannt wurde (merkt sich den Scan sonst)."""
    jetzt = time.time() if jetzt is None else jetzt
    with _lock:
        alt = _zuletzt.get(code)
        if alt is not None and jetzt - alt < SPERRE_S:
            return True
        _zuletzt[code] = jetzt
        for k in [k for k, t in _zuletzt.items() if jetzt - t > 300]:
            del _zuletzt[k]
        return False


def erkennen(code, nachschlagen=None):
    """-> {ean, name, marke, zutat, text, bekannt}  (text = was auf die Einkaufsliste kommt)"""
    ean = _code(code)
    p = db.eins("SELECT * FROM produkte WHERE ean=?", ean)
    if not p or not (p.get("name") or p.get("zutat")):
        try:
            p = (nachschlagen or vorrat.produkt)(ean)
        except Exception:  # noqa: BLE001 – ohne Netz: unbekannt
            p = {"ean": ean, "name": "", "marke": "", "zutat": "", "menge": 1, "einheit": "stk", "haltbar_tage": None}
        # merken – auch Unbekanntes (leerer Name), damit es in der App zum Nachbenennen auftaucht
        db.tu("INSERT OR REPLACE INTO produkte (ean, name, marke, zutat, menge, einheit, haltbar_tage, zeit) VALUES (?,?,?,?,?,?,?,?)",
              ean, p.get("name") or "", p.get("marke") or "", p.get("zutat") or "", p.get("menge") or 1,
              p.get("einheit") or "stk", p.get("haltbar_tage"), time.time())
    name, zutat = (p.get("name") or "").strip(), (p.get("zutat") or "").strip().lower()
    if zutat and zutaten.eintrag(zutat):
        text = zutaten._anzeige(zutat, zutat)
    elif name:
        text = name
    elif zutat:
        text = zutat[:1].upper() + zutat[1:]
    else:
        text = _(UNBEKANNT) % ean
    return {"ean": ean, "name": name, "marke": p.get("marke") or "", "zutat": zutat, "text": text,
            "bekannt": bool(name or zutat)}


def _namen(texte):
    return {t["name"] for x in texte for t in zutaten.zerlege(x)}


def schon_drauf(offen, text):
    return bool(_namen([text]) & _namen(offen)) or any(text.lower() == o.lower() for o in offen)


def neue_liste(offen, text):
    """Offene Einträge + neuer Text -> {liste, schon_drauf}. Gleiches wird nicht doppelt eingetragen."""
    if schon_drauf(offen, text):
        return {"liste": None, "schon_drauf": True}
    return {"liste": einkauf.berechnen(list(offen) + [text], tage=0, merken=False)["liste"], "schon_drauf": False}


def aus_vorrat(ean, zutat):
    """Eine Packung austragen (gleicher Strichcode, sonst gleiche Zutat). -> Name der Packung oder None."""
    rows = db.alle("SELECT * FROM bestand WHERE ean=? ORDER BY COALESCE(ablauf,'9999'), id", ean)
    if not rows and zutat:
        rows = db.alle("SELECT * FROM bestand WHERE zutat=? ORDER BY COALESCE(ablauf,'9999'), id", zutat)
    if not rows:
        return None
    db.tu("DELETE FROM bestand WHERE id=?", rows[0]["id"])
    return rows[0]["name"] or rows[0]["zutat"]


def unbekannte():
    return db.alle("SELECT ean, zeit FROM produkte WHERE COALESCE(name,'')='' AND COALESCE(zutat,'')='' ORDER BY zeit DESC")


def benennen(ean, name):
    """Unbekannten Code nachbenennen. -> {alt, neu} (Texte auf der Einkaufsliste zum Austauschen)"""
    ean, name = _code(ean), str(name or "").strip()[:80]
    if len(name) < 2:
        raise ValueError("Bitte einen Namen angeben.")
    zutat = vorrat._zutat_von(name)
    if db.eins("SELECT 1 FROM produkte WHERE ean=?", ean):
        db.tu("UPDATE produkte SET name=?, zutat=?, zeit=? WHERE ean=?", name, zutat, time.time(), ean)
    else:
        db.tu("INSERT INTO produkte (ean, name, marke, zutat, menge, einheit, haltbar_tage, zeit) VALUES (?,?,?,?,?,?,?,?)",
              ean, name, "", zutat, 1, "stk", None, time.time())
    return {"alt": _(UNBEKANNT) % ean, "neu": erkennen(ean)["text"]}
