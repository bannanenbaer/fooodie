"""Filter für die Rezeptauswahl – Admins legen sie in den Einstellungen an, ändern und löschen sie .

- Jeder Filter hat Name (mit Emoji), Beschreibung und optional eine Gruppe (aus einer Gruppe ist immer nur einer an).
- Die mitgelieferten Filter (Fleisch, Nudeln, Bis 30 Min. …) entscheiden per Regel – sofort und genau. Auf Wunsch lässt sich
  jede Regel durch die KI ersetzen.
- Eigene Filter („Kindergeburtstag“, „Herbstlich“, „Ofengericht“ …) ordnet die KI im Hintergrund zu: sie liest Titel und Zutaten
  und vergibt je Rezept „passt“/„passt nicht“. Ändert sich die Beschreibung, ordnet sie neu zu.
- Von Hand gesetzte Zuordnungen (Rezeptansicht) überschreibt die KI nicht.
"""
import datetime as dt
import threading
import time
import traceback

import ki
import speicher as db
from i18n import _

STATUS = ("ok", "uebernahme", "import_fehler", "ohne_quelle")
STANDARD = [   # (regel, name, beschreibung, gruppe, vorausgewählt)
    ("mittag", '🍽 Main dish', 'Main dish (no cake, dessert, dip or breakfast)', "", 1),
    ("veggie", "🥦 Vegetarian", 'Vegetarian: no meat and no fish', "Meat", 0),
    ("fleisch", "🍗 Meat", 'With meat (beef, pork, poultry, sausage …)', "Meat", 0),
    ("fisch", '🐟 Fish', 'With fish or seafood', "Meat", 0),
    ("schnell", "⏱ Up to 30 min", 'Ready in 30 minutes at most', "", 0),
    ("einfach", "👌 Easy", "Little effort, everyday", "", 0),
    ("guenstig", '💶 Cheap', 'Inexpensive ingredients', "", 0),
    ("nudeln", '🍝 Pasta', 'With pasta as side or base', "Side", 0),
    ("kartoffel", '🥔 Potatoes', 'With potatoes', "Side", 0),
    ("reis", "🍚 Rice", "With rice", "Side", 0),
    ("gut", "⭐ 4 stars and up", 'Rated at least 4 stars on average by the family', "", 0),
    ("lange", '🕰 Not for a while', 'Not eaten for over 4 weeks (or never)', "", 0),
]
REGELN = {r[0] for r in STANDARD}
_lauf = threading.Event()
_lock = threading.Lock()
arbeitet = [False]       # KI ordnet gerade zu (für die Anzeige in den Einstellungen)


def _tabellen():
    """Tabellen stehen in speicher.SCHEMA; hier nur beim ersten Mal die mitgelieferten Filter anlegen."""
    with _lock:
        if not db.eins("SELECT 1 FROM gemerkt WHERE wer='_system' AND name='filter_angelegt'"):
            for i, (regel, name, text, gruppe, vor) in enumerate(STANDARD):
                db.tu("INSERT INTO filter (name, beschreibung, regel, gruppe, reihenfolge, vorausgewaehlt, geaendert) VALUES (?,?,?,?,?,?,?)",
                      name, text, regel, gruppe, i, vor, time.time())
            db.tu("INSERT OR REPLACE INTO gemerkt VALUES ('_system','filter_angelegt','true')")


def alle():
    _tabellen()
    return db.alle("SELECT * FROM filter ORDER BY reihenfolge, id")


def liste():
    """Für Oberfläche und Einstellungen: Filter mit Stand der KI-Zuordnung."""
    fs = alle()
    gesamt = db.eins("SELECT COUNT(*) n FROM rezepte WHERE status IN (%s)" % ",".join("?" * len(STATUS)), *STATUS)["n"]
    for f in fs:
        if f["regel"]:          # built-in filters: name/description/group in the user's language
            f["name"], f["beschreibung"], f["gruppe"] = _(f["name"]), _(f["beschreibung"] or ""), _(f["gruppe"] or "")
        f["ki"] = not f["regel"]
        f["vorausgewaehlt"] = bool(f["vorausgewaehlt"])
        if f["ki"]:
            st = db.eins("""SELECT COUNT(*) n, SUM(t.passt) p FROM rezept_tags t JOIN rezepte r ON r.id=t.rezept_id
                            WHERE t.filter_id=? AND r.status IN (%s)""" % ",".join("?" * len(STATUS)), f["id"], *STATUS)
            f["zugeordnet"], f["passen"], f["gesamt"] = st["n"], st["p"] or 0, gesamt
    return {"filter": fs, "laeuft": arbeitet[0]}


class Fehler(Exception):
    pass


def speichern(d):
    """d: {id?, name, beschreibung, gruppe, vorausgewaehlt, ki} -> Filter-id. Neue Filter entscheidet immer die KI."""
    _tabellen()
    name = (d.get("name") or "").strip()[:40]
    text = (d.get("beschreibung") or "").strip()[:400]
    gruppe = (d.get("gruppe") or "").strip()[:30]
    if not name:
        raise Fehler(_('Please give the filter a name.'))
    fid = d.get("id")
    alt = db.eins("SELECT * FROM filter WHERE id=?", int(fid)) if fid else None
    if fid and not alt:
        raise Fehler(_('Filter does not exist.'))
    if db.eins("SELECT 1 FROM filter WHERE lower(name)=lower(?) AND id<>?", name, int(fid or 0)):
        raise Fehler(_('A filter “%s” already exists.') % name)
    regel = alt["regel"] if alt else None
    regel_alt = alt["regel_alt"] if alt else None
    if d.get("ki") is True and regel:
        regel_alt, regel = regel, None               # eingebaute Regel merken, falls man zurück will
    elif d.get("ki") is False and alt and not regel and regel_alt in REGELN:
        regel = regel_alt                            # zurück zur eingebauten Regel
    if not regel and not text:
        raise Fehler(_('Please describe which recipes should match – the AI goes by that.'))
    vor = 1 if d.get("vorausgewaehlt") else 0
    if alt:
        neu_zuordnen = not regel and (alt["regel"] or (alt["beschreibung"] or "") != text or alt["name"] != name)
        db.tu("UPDATE filter SET name=?, beschreibung=?, regel=?, regel_alt=?, gruppe=?, vorausgewaehlt=?, geaendert=? WHERE id=?",
              name, text, regel, regel_alt, gruppe, vor, max(time.time(), (alt.get("geaendert") or 0) + 0.001), alt["id"])   # always changes, even within one clock tick
        if neu_zuordnen:
            db.tu("DELETE FROM rezept_tags WHERE filter_id=? AND quelle<>'hand'", alt["id"])
        fid = alt["id"]
    else:
        n = db.eins("SELECT COALESCE(MAX(reihenfolge), -1) + 1 n FROM filter")["n"]
        fid = db.tu("INSERT INTO filter (name, beschreibung, regel, gruppe, reihenfolge, vorausgewaehlt, geaendert) VALUES (?,?,?,?,?,?,?)",
                    name, text, None, gruppe, n, vor, time.time())
    if not regel:
        anstossen()
    return fid


def loeschen(fid):
    _tabellen()
    if not db.eins("SELECT 1 FROM filter WHERE id=?", int(fid)):
        raise Fehler(_('Filter does not exist.'))
    db.tu("DELETE FROM rezept_tags WHERE filter_id=?", int(fid))
    db.tu("DELETE FROM filter WHERE id=?", int(fid))


def verschieben(fid, richtung):
    fs = alle()
    i = next((i for i, f in enumerate(fs) if f["id"] == int(fid)), None)
    if i is None:
        raise Fehler(_('Filter does not exist.'))
    j = i + (1 if int(richtung) > 0 else -1)
    if 0 <= j < len(fs):
        fs[i], fs[j] = fs[j], fs[i]
    for n, f in enumerate(fs):
        db.tu("UPDATE filter SET reihenfolge=? WHERE id=?", n, f["id"])


def zuordnung_setzen(rid, fid, passt):
    """Von Hand (Rezeptansicht): passt=True/False, None = wieder der KI überlassen."""
    _tabellen()
    f = db.eins("SELECT * FROM filter WHERE id=?", int(fid))
    if not f or not db.eins("SELECT 1 FROM rezepte WHERE id=?", int(rid)):
        raise Fehler(_('Recipe or filter does not exist.'))
    if f["regel"]:
        raise Fehler(_('This filter decides by rule – switch it to AI in the settings to correct it.'))
    if passt is None:
        db.tu("DELETE FROM rezept_tags WHERE rezept_id=? AND filter_id=?", int(rid), int(fid))
        anstossen()
    else:
        db.tu("INSERT OR REPLACE INTO rezept_tags VALUES (?,?,?,?,?)", int(rid), int(fid), 1 if passt else 0, "hand", time.time())


def tags_von(rid):
    return {t["filter_id"]: t for t in db.alle("SELECT * FROM rezept_tags WHERE rezept_id=?", int(rid))}


# ---------------------------------------------------------------- Welche Filter passen zu einem Rezept?
def _regel_passt(regel, r, heute):
    if regel == "mittag":
        return not r.get("art") or r["art"] == "haupt"
    if regel == "veggie":
        return not r.get("fleisch")
    if regel in ("fleisch", "fisch"):
        return r.get("fleisch") == regel
    if regel in ("nudeln", "kartoffel", "reis"):
        return r.get("beilage") == regel
    if regel == "schnell":
        return bool(r.get("minuten")) and r["minuten"] <= 30
    if regel == "einfach":
        return r.get("aufwand") == "einfach"
    if regel == "guenstig":
        return r.get("kosten") == "guenstig"
    if regel == "gut":
        return (r.get("sterne") or 0) >= 4
    if regel == "lange":
        return not r.get("zuletzt") or (heute - dt.date.fromisoformat(r["zuletzt"])).days > 28
    return False


def passende(rezepte):
    """rezepte: Liste aus der Rezeptliste (mit fleisch, beilage, art, aufwand, kosten, sterne, zuletzt) -> setzt r["f"] = [Filter-ids]."""
    fs = alle()
    tags = {}
    for t in db.alle("SELECT rezept_id, filter_id FROM rezept_tags WHERE passt=1"):
        tags.setdefault(t["rezept_id"], set()).add(t["filter_id"])
    heute = dt.date.today()
    for r in rezepte:
        r["f"] = [f["id"] for f in fs if (_regel_passt(f["regel"], r, heute) if f["regel"] else f["id"] in tags.get(r["id"], ()))]
    return rezepte


# ---------------------------------------------------------------- KI ordnet zu (Hintergrund)
PROMPT = 'You assign recipes to a filter of a family recipe app.\nFilter “%s”: %s\n\nCheck every recipe individually by title, preparation time and ingredients. Only take recipes that really match.\nAnswer only as JSON: {"passt": [ids of the matching recipes]} – if none match: {"passt": []}\n\nRecipes:\n%s'


def ki_zuordnen(f, rids):
    zeilen = []
    for rid in rids:
        r = db.rezept(rid)
        if r:
            zut = ", ".join(z[:40] for z in (r["zutaten"] or [])[:15] if not z.lstrip().startswith("##"))
            zeilen.append(_('- id %d: %s | %s min | ingredients: %s') % (rid, r["titel"], r.get("minuten") or "?", zut))
    antwort, _x = ki.frage_json(PROMPT % (f["name"], f["beschreibung"] or f["name"], "\n".join(zeilen)))
    passt = set()
    for x in (antwort or {}).get("passt") or []:
        try:
            passt.add(int(x.get("id") if isinstance(x, dict) else x))
        except (TypeError, ValueError):
            continue
    if not db.eins("SELECT 1 FROM filter WHERE id=? AND regel IS NULL AND geaendert=?", f["id"], f["geaendert"]):
        return 0           # während die KI dachte, wurde der Filter geändert oder gelöscht – Antwort verwerfen
    jetzt = time.time()
    for rid in rids:
        db.tu("""INSERT INTO rezept_tags VALUES (?,?,?,?,?) ON CONFLICT(rezept_id, filter_id) DO UPDATE SET
                 passt=excluded.passt, quelle=excluded.quelle, zeit=excluded.zeit WHERE rezept_tags.quelle<>'hand'""",
              rid, f["id"], 1 if rid in passt else 0, "ki", jetzt)
    return len(rids)


def offen(f):
    return [r["id"] for r in db.alle(
        """SELECT id FROM rezepte WHERE status IN (%s) AND id NOT IN (SELECT rezept_id FROM rezept_tags WHERE filter_id=?)
           ORDER BY id""" % ",".join("?" * len(STATUS)), *STATUS, f["id"])]


def einmal(stapel=12):
    """Ein Durchlauf über alle KI-Filter. -> Anzahl zugeordneter Rezepte."""
    n, fehler = 0, 0
    for f in [f for f in alle() if not f["regel"]]:
        rids = offen(f)
        for i in range(0, len(rids), stapel):
            try:
                n += ki_zuordnen(f, rids[i:i + stapel])
            except Exception:  # noqa: BLE001 – KI weg: später noch mal
                traceback.print_exc()
                fehler += 1
                if fehler >= 2:
                    return n
            time.sleep(1)
    return n


def anstossen():
    _lauf.set()


def hintergrund():
    """Eigener Faden: ordnet neue Rezepte und neue/geänderte Filter zu (alle 6 Std. oder wenn angestoßen)."""
    time.sleep(90)
    while True:
        _lauf.clear()
        arbeitet[0] = True
        try:
            einmal()
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        finally:
            arbeitet[0] = False
        _lauf.wait(6 * 3600)
