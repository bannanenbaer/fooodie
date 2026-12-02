"""SQLite-Datenbank des Dienstes (eine Datei unter /data)."""
import json
import os
import sqlite3
import threading
import time

PFAD = os.environ.get("ESSEN_DB", "/data/essen.db")
_lock = threading.RLock()
_con = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS rezepte (
  id INTEGER PRIMARY KEY, titel TEXT NOT NULL, quelle TEXT, bild INTEGER DEFAULT 0, portionen INTEGER,
  minuten INTEGER, zutaten TEXT DEFAULT '[]', schritte TEXT DEFAULT '[]',
  status TEXT DEFAULT 'ok',            -- ok | vorschau | ohne_quelle | import_fehler
  herkunft TEXT, hinweis TEXT, erstellt REAL, mealie_slug TEXT
);
CREATE TABLE IF NOT EXISTS bewertungen (rezept_id INTEGER, wer TEXT, datum TEXT, sterne INTEGER, zeit REAL,
                                        PRIMARY KEY (rezept_id, wer, datum));
CREATE TABLE IF NOT EXISTS vorlieben (id INTEGER PRIMARY KEY, wer TEXT, art TEXT, wert TEXT, zeit REAL);   -- wert verschlüsselt
CREATE TABLE IF NOT EXISTS erinnert (art TEXT, datum TEXT, PRIMARY KEY (art, datum));
CREATE TABLE IF NOT EXISTS gaenge (id INTEGER PRIMARY KEY, datum TEXT NOT NULL, art TEXT NOT NULL, rezept_id INTEGER,
                                   text TEXT, wer TEXT, zeit REAL);   -- menu: starter, side, dessert for the day's dish
CREATE TABLE IF NOT EXISTS aktivitaeten (id INTEGER PRIMARY KEY, name TEXT NOT NULL, emoji TEXT, rezept_id INTEGER,
                                         haeufigkeit REAL DEFAULT 0, wochentage TEXT, reihenfolge INTEGER);   -- Reste, Essen gehen …
CREATE TABLE IF NOT EXISTS zutat_zeile (roh TEXT, sprache TEXT, neu TEXT, zeit REAL, PRIMARY KEY (roh, sprache));
CREATE TABLE IF NOT EXISTS gemerkt (wer TEXT, name TEXT, wert TEXT, PRIMARY KEY (wer, name));
CREATE TABLE IF NOT EXISTS api_schluessel (
  id INTEGER PRIMARY KEY, name TEXT, hash TEXT UNIQUE, wer TEXT, recht TEXT, erstellt REAL, zuletzt REAL
);
CREATE TABLE IF NOT EXISTS abstimmungen (
  id INTEGER PRIMARY KEY, von TEXT, start TEXT, ende TEXT, zeit REAL
);
CREATE TABLE IF NOT EXISTS plaene (
  id INTEGER PRIMARY KEY, art TEXT, von TEXT, start TEXT, ende TEXT, zeit REAL
);
CREATE TABLE IF NOT EXISTS vorschlaege (
  id INTEGER PRIMARY KEY, datum TEXT NOT NULL, rezept_id INTEGER NOT NULL, von TEXT, zeit REAL,
  quelle TEXT,                         -- hand | ki | plan | aenderung | mealie
  plan_id INTEGER, notiz TEXT
);
CREATE TABLE IF NOT EXISTS stimmen (
  vorschlag_id INTEGER, wer TEXT, wert TEXT, zeit REAL, PRIMARY KEY (vorschlag_id, wer)
);
CREATE TABLE IF NOT EXISTS freigaben (
  plan_id INTEGER, wer TEXT, zeit REAL, PRIMARY KEY (plan_id, wer)
);
CREATE TABLE IF NOT EXISTS vorrat (name TEXT PRIMARY KEY, ist_vorrat INTEGER, alle INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS abteilung_gemerkt (name TEXT PRIMARY KEY, abteilung TEXT);
CREATE TABLE IF NOT EXISTS uebernommen (datum TEXT, rezept_id INTEGER, zeit REAL, PRIMARY KEY (datum, rezept_id));
CREATE TABLE IF NOT EXISTS kommentare (
  id INTEGER PRIMARY KEY, rezept_id INTEGER NOT NULL, wer TEXT, text TEXT NOT NULL, schritt INTEGER, zeit REAL
);
CREATE TABLE IF NOT EXISTS lern_log (id INTEGER PRIMARY KEY, zeit REAL, datum TEXT, rezept_id INTEGER, art TEXT, wer TEXT, grund TEXT);
CREATE TABLE IF NOT EXISTS filter (id INTEGER PRIMARY KEY, name TEXT NOT NULL, beschreibung TEXT, regel TEXT, gruppe TEXT,
                                   reihenfolge INTEGER, vorausgewaehlt INTEGER DEFAULT 0, geaendert REAL, regel_alt TEXT);
CREATE TABLE IF NOT EXISTS rezept_tags (rezept_id INTEGER, filter_id INTEGER, passt INTEGER, quelle TEXT, zeit REAL,
                                        PRIMARY KEY (rezept_id, filter_id));
CREATE TABLE IF NOT EXISTS importe (
  id INTEGER PRIMARY KEY, url TEXT, wer TEXT, status TEXT, rezept_id INTEGER, fehler TEXT, zeit REAL, auto INTEGER DEFAULT 0,
  text TEXT
);
"""


def con():
    global _con
    if _con is None:
        os.makedirs(os.path.dirname(PFAD) or ".", exist_ok=True)
        _con = sqlite3.connect(PFAD, check_same_thread=False, isolation_level=None)
        _con.row_factory = sqlite3.Row
        _con.execute("PRAGMA journal_mode=WAL")
        _con.executescript(SCHEMA)
        _nachruesten(_con)
    return _con


def _nachruesten(c):
    """Spalten, die nach Version 1.0.0 dazugekommen sind."""
    spalten = {r[1] for r in c.execute("PRAGMA table_info(importe)")}
    if "text" not in spalten:
        c.execute("ALTER TABLE importe ADD COLUMN text TEXT")
    if "fest" not in {r[1] for r in c.execute("PRAGMA table_info(vorschlaege)")}:      # 1.8.0: vom Admin festgelegt
        c.execute("ALTER TABLE vorschlaege ADD COLUMN fest TEXT")
    if "schritt_bilder" not in {r[1] for r in c.execute("PRAGMA table_info(rezepte)")}:   # 1.10.0: Bilder je Schritt
        c.execute("ALTER TABLE rezepte ADD COLUMN schritt_bilder TEXT")   # NULL = noch nicht nachgesehen, "[]" = keine
    if "nur" not in {r[1] for r in c.execute("PRAGMA table_info(abstimmungen)")}:     # 1.9.1: Test nur für eine Person
        c.execute("ALTER TABLE abstimmungen ADD COLUMN nur TEXT")
    spalten = {r[1] for r in c.execute("PRAGMA table_info(rezepte)")}
    for s in ("art", "aufwand", "kosten", "einstufung"):        # 1.16.0: Einstufung für den KI-Plan
        if s not in spalten:
            c.execute("ALTER TABLE rezepte ADD COLUMN %s TEXT" % s)   # einstufung: regel | ki | hand | suche
    if "gruppen_geprueft" not in spalten:                       # 1.17.0: Zwischenüberschriften von der Quelle nachgeholt
        c.execute("ALTER TABLE rezepte ADD COLUMN gruppen_geprueft INTEGER")


def neu_verbinden(pfad):
    """Für Tests: andere Datei (oder ':memory:') benutzen."""
    global _con, PFAD
    with _lock:
        if _con:
            _con.close()
        _con, PFAD = None, pfad
        if pfad == ":memory:":
            _con = sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None)
            _con.row_factory = sqlite3.Row
            _con.executescript(SCHEMA)
            _nachruesten(_con)


def alle(sql, *a):
    with _lock:
        return [dict(r) for r in con().execute(sql, a).fetchall()]


def eins(sql, *a):
    r = alle(sql, *a)
    return r[0] if r else None


def tu(sql, *a):
    with _lock:
        return con().execute(sql, a).lastrowid


def rezept(rid, voll=True):
    r = eins("SELECT * FROM rezepte WHERE id=?", rid)
    if r:
        r["zutaten"] = json.loads(r["zutaten"] or "[]")
        r["schritte"] = json.loads(r["schritte"] or "[]")
        r["schritt_bilder"] = json.loads(r["schritt_bilder"]) if r.get("schritt_bilder") else []
        if not voll:
            r.pop("schritte")
    return r


def _textliste(x, anzahl, laenge):
    """Liste von Texten erzwingen und begrenzen (schützt vor riesigen oder kaputten Rezepten)."""
    if not isinstance(x, (list, tuple)):
        return []
    return [str(t)[:laenge] for t in x if t is not None and str(t).strip()][:anzahl]


def _zahl(x):
    try:
        return int(float(x)) if x not in (None, "") else None
    except (TypeError, ValueError):
        return None


def rezept_speichern(d, rid=None):
    import zutaten as _z      # Überschriften einheitlich („Für die Soße:“ -> „## Für die Soße“)
    felder = dict(titel=str(d.get("titel") or "Ohne Titel")[:200], quelle=(str(d["quelle"])[:1000] if d.get("quelle") else None),
                  portionen=_zahl(d.get("portionen")), minuten=_zahl(d.get("minuten")),
                  zutaten=json.dumps(_z.gruppen_normal(_textliste(d.get("zutaten"), 200, 300)), ensure_ascii=False),
                  schritte=json.dumps(_textliste(d.get("schritte"), 150, 4000), ensure_ascii=False), status=d.get("status", "ok"),
                  herkunft=d.get("herkunft"), hinweis=d.get("hinweis"), mealie_slug=d.get("mealie_slug"))
    if "bild" in d:
        felder["bild"] = (d["bild"] if isinstance(d["bild"], int) and d["bild"] > 1 else 1) if d["bild"] else 0
    if rid:
        tu("UPDATE rezepte SET " + ",".join(k + "=?" for k in felder) + " WHERE id=?", *felder.values(), rid)
        return rid
    felder["erstellt"] = time.time()
    return tu("INSERT INTO rezepte (" + ",".join(felder) + ") VALUES (" + ",".join("?" * len(felder)) + ")",
              *felder.values())
