"""Bewertungen (⭐ nach dem Essen) und Vorlieben pro Person: Allergien/Unverträglichkeiten und „mag ich nicht“.

Gesundheitsdaten (Allergien) werden verschlüsselt gespeichert (Fernet = AES mit Prüfsumme). Der Schlüssel liegt nur auf der VM
(/data/vorlieben.key), nicht in der Datenbank – die NAS-Sicherung enthält also nur Unlesbares. Jeder sieht nur seine eigenen
Einträge; die anderen merken nur die Wirkung (KI-Plan lässt Passendes weg, Hinweis „passt nicht für alle“ ohne Namen).
Die Einträge gehen nie an eine KI.
"""
import difflib
import os
import re
import time

import speicher as db
import zutaten
from i18n import _

SCHLUESSEL = os.environ.get("ESSEN_VORLIEBEN_KEY", "/data/vorlieben.key")
ARTEN = ("allergie", "mag_nicht")


def _fernet():
    from cryptography.fernet import Fernet
    if not os.path.exists(SCHLUESSEL):
        os.makedirs(os.path.dirname(SCHLUESSEL) or ".", exist_ok=True)
        k = Fernet.generate_key()
        fd = os.open(SCHLUESSEL, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(k)
    return Fernet(open(SCHLUESSEL, "rb").read())


def _tabellen():
    """Tabellen legt speicher.SCHEMA beim Verbinden an (einmal, unter der Sperre) – hier nichts mehr zu tun."""


# ---------------------------------------------------------------- Bewertungen
def bewerten(rezept_id, wer, datum, sterne):
    _tabellen()
    sterne = int(sterne)
    if sterne == 0:
        db.tu("DELETE FROM bewertungen WHERE rezept_id=? AND wer=? AND datum=?", rezept_id, wer, datum)
    elif 1 <= sterne <= 5:
        db.tu("INSERT OR REPLACE INTO bewertungen VALUES (?,?,?,?,?)", rezept_id, wer, datum, sterne, time.time())
    else:
        raise ValueError("1 bis 5 Sterne")
    return bewertung(rezept_id)


def bewertung(rezept_id):
    _tabellen()
    r = db.eins("SELECT AVG(sterne) s, COUNT(*) n FROM bewertungen WHERE rezept_id=?", rezept_id)
    return {"schnitt": round(r["s"], 1) if r["s"] else None, "anzahl": r["n"]}


def schnitte():
    """rezept_id -> Durchschnitt (für Rezeptliste und KI-Plan)"""
    _tabellen()
    return {r["rezept_id"]: round(r["s"], 1) for r in db.alle("SELECT rezept_id, AVG(sterne) s FROM bewertungen GROUP BY rezept_id")}


def meine_am(wer, datum):
    _tabellen()
    return {r["rezept_id"]: r["sterne"] for r in db.alle("SELECT rezept_id, sterne FROM bewertungen WHERE wer=? AND datum=?", wer, datum)}


# ---------------------------------------------------------------- Vorlieben (verschlüsselt)
def _norm(t):
    t = (t or "").lower().strip()
    for a, b in (("ä", "a"), ("ö", "o"), ("ü", "u"), ("ß", "ss")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9 ]", "", t)


def _stamm(t):
    t = _norm(t)
    return t[:max(4, len(t) - 2)] if len(t) > 4 else t


def eintragen(wer, art, wert):
    _tabellen()
    if art not in ARTEN:
        raise ValueError(_('Type must be allergie or mag_nicht.'))
    wert = str(wert or "").strip()[:60]
    if len(_norm(wert)) < 3:
        raise ValueError(_('Please at least 3 letters (e.g. “nuts”, “coriander”).'))
    vid = db.tu("INSERT INTO vorlieben (wer, art, wert, zeit) VALUES (?,?,?,?)", wer, art,
                _fernet().encrypt(wert.encode()).decode(), time.time())
    return vid


def loeschen(wer, vid):
    _tabellen()
    db.tu("DELETE FROM vorlieben WHERE id=? AND wer=?", int(vid), wer)


def eigene(wer):
    _tabellen()
    f = _fernet()
    return [{"id": r["id"], "art": r["art"], "wert": f.decrypt(r["wert"].encode()).decode()}
            for r in db.alle("SELECT * FROM vorlieben WHERE wer=? ORDER BY art, id", wer)]


def _alle():
    """Intern für die Planung: [(wer, art, stamm)] – verlässt den Server nie."""
    _tabellen()
    rows = db.alle("SELECT wer, art, wert FROM vorlieben")
    if not rows:
        return []
    f = _fernet()
    erg = []
    for r in rows:
        try:
            erg.append((r["wer"], r["art"], _stamm(f.decrypt(r["wert"].encode()).decode())))
        except Exception:  # noqa: BLE001 – Schlüssel weg/kaputt: Eintrag ignorieren
            continue
    return erg


def _rezepttexte(rezept):
    teile = set()
    for z in rezept.get("zutaten") or []:
        teile.add(_norm(z))
        for t in zutaten.zerlege(z):
            teile.add(_norm(t["name"]))
    return teile


def trifft(rezept, eintraege=None):
    """-> {"allergie": {wer…}, "mag_nicht": {wer…}} für ein Rezept"""
    erg = {"allergie": set(), "mag_nicht": set()}
    texte = _rezepttexte(rezept)
    for wer, art, stamm in (eintraege if eintraege is not None else _alle()):
        if any(stamm in t for t in texte):
            erg[art].add(wer)
    return erg


# ---------------------------------------------------------------- Doppelte Rezepte
def _titel_norm(t):
    t = _norm(t)
    t = re.sub(r"\b(rezept|einfach|schnell|lecker|klassisch|omas?|selbstgemacht|selbstgemachte|und|mit|der|die|das)\b", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def doppelte():
    """Ähnliche Rezepte finden: gleiche Quelle oder sehr ähnlicher Titel (bzw. gleiche Zutaten)."""
    rz = db.alle("SELECT id, titel, quelle, bild, zutaten FROM rezepte WHERE status='ok' ORDER BY id")
    paare, gesehen = [], set()
    for i, a in enumerate(rz):
        for b in rz[i + 1:]:
            grund = None
            if a["quelle"] and a["quelle"] == b["quelle"]:
                grund = _('same source')
            else:
                q = difflib.SequenceMatcher(None, _titel_norm(a["titel"]), _titel_norm(b["titel"])).ratio()
                if q >= 0.88:
                    grund = _('almost the same title')
                elif q >= 0.7 and a["zutaten"] == b["zutaten"]:
                    grund = _('same ingredients')
            if grund and (a["id"], b["id"]) not in gesehen:
                gesehen.add((a["id"], b["id"]))
                paare.append({"a": {"id": a["id"], "titel": a["titel"], "quelle": a["quelle"], "bild": a["bild"]},
                              "b": {"id": b["id"], "titel": b["titel"], "quelle": b["quelle"], "bild": b["bild"]}, "grund": grund})
    return paare


def zusammenfuehren(behalten, weg):
    """Alles von „weg“ auf „behalten“ umhängen (Plan, Notizen, Bewertungen, Einkauf), dann „weg“ löschen. -> hatte_bild"""
    _tabellen()
    behalten, weg = int(behalten), int(weg)
    if behalten == weg:
        raise ValueError(_('The same recipe twice.'))
    a, b = db.eins("SELECT * FROM rezepte WHERE id=?", behalten), db.eins("SELECT * FROM rezepte WHERE id=?", weg)
    if not a or not b:
        raise ValueError(_('Recipe does not exist.'))
    db.tu("UPDATE vorschlaege SET rezept_id=? WHERE rezept_id=?", behalten, weg)
    db.tu("UPDATE OR IGNORE kommentare SET rezept_id=? WHERE rezept_id=?", behalten, weg)
    db.tu("UPDATE OR IGNORE bewertungen SET rezept_id=? WHERE rezept_id=?", behalten, weg)
    db.tu("UPDATE OR IGNORE uebernommen SET rezept_id=? WHERE rezept_id=?", behalten, weg)
    db.tu("UPDATE importe SET rezept_id=? WHERE rezept_id=?", behalten, weg)
    if not a["quelle"] and b["quelle"]:
        db.tu("UPDATE rezepte SET quelle=? WHERE id=?", b["quelle"], behalten)
    db.tu("DELETE FROM bewertungen WHERE rezept_id=?", weg)
    db.tu("DELETE FROM rezepte WHERE id=?", weg)
    return {"bild_uebernehmen": (not a["bild"]) and bool(b["bild"])}
