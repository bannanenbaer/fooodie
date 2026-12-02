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

import shopping
import db as db
import pantry
import ingredients
from i18n import _

LOCK_S = 10
UNKNOWN = 'Unknown item (EAN %s)'
_last_used = {}
_lock = threading.Lock()


def _code(code):
    c = re.sub(r"\D", "", str(code or ""))
    if len(c) not in (8, 12, 13, 14):
        raise ValueError(_('Not a valid barcode: %s') % code)
    return c


def duplicate(code, now=None):
    """True, wenn derselbe Code eben erst gescannt wurde (merkt sich den Scan sonst)."""
    now = time.time() if now is None else now
    with _lock:
        old = _last_used.get(code)
        if old is not None and now - old < LOCK_S:
            return True
        _last_used[code] = now
        for k in [k for k, t in _last_used.items() if now - t > 300]:
            del _last_used[k]
        return False


def detect(code, look_up=None):
    """-> {ean, name, marke, zutat, text, bekannt}  (text = was auf die Einkaufsliste kommt)"""
    ean = _code(code)
    p = db.one("SELECT * FROM produkte WHERE ean=?", ean)
    if not p or not (p.get("name") or p.get("ingredient")):
        try:
            p = (look_up or pantry.product)(ean)
        except Exception:  # noqa: BLE001 – ohne Netz: unbekannt
            p = {"ean": ean, "name": "", "brand": "", "ingredient": "", "amount": 1, "unit": "stk", "shelf_life_days": None}
        # merken – auch Unbekanntes (leerer Name), damit es in der App zum Nachbenennen auftaucht
        db.run("INSERT OR REPLACE INTO produkte (ean, name, brand, ingredient, amount, unit, shelf_life_days, ts) VALUES (?,?,?,?,?,?,?,?)",
              ean, p.get("name") or "", p.get("brand") or "", p.get("ingredient") or "", p.get("amount") or 1,
              p.get("unit") or "stk", p.get("shelf_life_days"), time.time())
    name, ingredient = (p.get("name") or "").strip(), (p.get("ingredient") or "").strip().lower()
    if ingredient and ingredients.entry(ingredient):
        text = ingredients._display(ingredient, ingredient)
    elif name:
        text = name
    elif ingredient:
        text = ingredient[:1].upper() + ingredient[1:]
    else:
        text = _(UNKNOWN) % ean
    return {"ean": ean, "name": name, "brand": p.get("brand") or "", "ingredient": ingredient, "text": text,
            "known": bool(name or ingredient)}


def _names(texts):
    return {t["name"] for x in texts for t in ingredients.split(x)}


def already_on_it(pending, text):
    return bool(_names([text]) & _names(pending)) or any(text.lower() == o.lower() for o in pending)


def new_list(pending, text):
    """Offene Einträge + neuer Text -> {liste, schon_drauf}. Gleiches wird nicht doppelt eingetragen."""
    if already_on_it(pending, text):
        return {"items": None, "already_on_it": True}
    return {"items": shopping.compute(list(pending) + [text], days=0, remember=False)["items"], "already_on_it": False}


def off_pantry(ean, ingredient):
    """Eine Packung austragen (gleicher Strichcode, sonst gleiche Zutat). -> Name der Packung oder None."""
    rows = db.all("SELECT * FROM bestand WHERE ean=? ORDER BY COALESCE(expiry,'9999'), id", ean)
    if not rows and ingredient:
        rows = db.all("SELECT * FROM bestand WHERE ingredient=? ORDER BY COALESCE(expiry,'9999'), id", ingredient)
    if not rows:
        return None
    db.run("DELETE FROM bestand WHERE id=?", rows[0]["id"])
    return rows[0]["name"] or rows[0]["ingredient"]


def unknown():
    return db.all("SELECT ean, ts FROM produkte WHERE COALESCE(name,'')='' AND COALESCE(ingredient,'')='' ORDER BY ts DESC")


def set_name(ean, name):
    """Unbekannten Code nachbenennen. -> {alt, neu} (Texte auf der Einkaufsliste zum Austauschen)"""
    ean, name = _code(ean), str(name or "").strip()[:80]
    if len(name) < 2:
        raise ValueError("Bitte einen Namen angeben.")
    ingredient = pantry._ingredient_by(name)
    if db.one("SELECT 1 FROM produkte WHERE ean=?", ean):
        db.run("UPDATE produkte SET name=?, ingredient=?, ts=? WHERE ean=?", name, ingredient, time.time(), ean)
    else:
        db.run("INSERT INTO produkte (ean, name, brand, ingredient, amount, unit, shelf_life_days, ts) VALUES (?,?,?,?,?,?,?,?)",
              ean, name, "", ingredient, 1, "stk", None, time.time())
    return {"old": _(UNKNOWN) % ean, "new": detect(ean)["text"]}
