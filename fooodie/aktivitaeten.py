"""Aktivitäten statt Kochen: Reste essen, Essen gehen … – in den Einstellungen änderbar und erweiterbar.

Jede Aktivität hat ein Platzhalter-Rezept (status 'aktivitaet'), damit sie wie ein Gericht im Plan stehen, abgestimmt und
festgelegt werden kann. Diese Rezepte erscheinen nicht in der Rezeptliste, nicht im KI-Pool und nicht auf der Einkaufsliste.
Der KI-Plan verteilt die Aktivitäten nach ihrer Häufigkeit auf erlaubte Wochentage (siehe verteilen()).
"""
import datetime as dt
import re
import threading

import speicher as db
import i18n
from i18n import _

TAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
# Häufigkeit pro Woche -> Beschriftung (0 = die KI schlägt sie nie von selbst vor, man kann sie aber selbst eintragen)
HAEUFIGKEIT = {0: "never (only add yourself)", 0.25: "about once a month", 0.5: "every 2 weeks", 1: "once a week",
               2: "twice a week", 3: "3 times a week"}
STANDARD = [
    dict(name="Leftovers", name_de="Reste", emoji="🍲", haeufigkeit=1, wochentage=["Mo", "Di", "Mi", "Do", "Fr"],
         muster=r"(reste|reste ?essen|resteessen|reste-essen|resteverwertung|leftovers?|leftover day)"),
    dict(name="Eating out", name_de="Essen gehen", emoji="🍽️", haeufigkeit=0.25, wochentage=["Fr", "Sa", "So"],
         muster=r"(essen gehen|auswärts( essen)?|restaurant|eating out|eat out|dining out)"),
]
_MARKE = ("_system", "aktivitaeten_angelegt")
_lock = threading.Lock()


def _platzhalter(name, rid=None):
    """Platzhalter-Rezept anlegen oder umbenennen (bleibt beim Löschen der Aktivität erhalten: alte Pläne zeigen sie weiter)."""
    if rid:
        db.tu("UPDATE rezepte SET titel=?, status='aktivitaet', art='aktivitaet', einstufung='hand' WHERE id=?", name, rid)
        return rid
    rid = db.rezept_speichern(dict(titel=name, status="aktivitaet", herkunft="aktivitaet"))
    db.tu("UPDATE rezepte SET art='aktivitaet', einstufung='hand' WHERE id=?", rid)
    return rid


def einrichten():
    """Einmalig: Standard-Aktivitäten anlegen. Gibt es schon Rezepte wie „Reste“, werden sie übernommen (Bild und Plan bleiben)."""
    with _lock:
        if db.eins("SELECT 1 FROM gemerkt WHERE wer=? AND name=?", *_MARKE):
            return
        deutsch = i18n.standard() == "de"
        for i, s in enumerate(STANDARD):
            s = dict(s, name=s["name_de"] if deutsch else s["name"])
            alt = [r for r in db.alle("SELECT id, titel FROM rezepte WHERE status IN ('ok','uebernahme','import_fehler','ohne_quelle') ORDER BY id")
                   if re.fullmatch(s["muster"], r["titel"].strip().lower())]
            rid = None
            if alt:
                # das am häufigsten geplante behalten, die anderen zeigen auf dieses (nichts wird gelöscht)
                alt.sort(key=lambda r: -db.eins("SELECT COUNT(*) n FROM vorschlaege WHERE rezept_id=?", r["id"])["n"])
                rid = alt[0]["id"]
                for r in alt[1:]:
                    db.tu("UPDATE vorschlaege SET rezept_id=? WHERE rezept_id=?", rid, r["id"])
                    db.tu("UPDATE gaenge SET rezept_id=? WHERE rezept_id=?", rid, r["id"])
                    db.tu("UPDATE rezepte SET status='aktivitaet', art='aktivitaet', einstufung='hand' WHERE id=?", r["id"])
                _platzhalter(s["name"], rid)
            else:
                rid = _platzhalter(s["name"])
            db.tu("INSERT INTO aktivitaeten (name, emoji, rezept_id, haeufigkeit, wochentage, reihenfolge) VALUES (?,?,?,?,?,?)",
                  s["name"], s["emoji"], rid, s["haeufigkeit"],
                  ",".join(s["wochentage"]), i)
        db.tu("INSERT OR REPLACE INTO gemerkt VALUES (?,?,?)", *_MARKE, "true")


def liste():
    einrichten()
    erg = []
    for a in db.alle("""SELECT a.*, r.bild FROM aktivitaeten a LEFT JOIN rezepte r ON r.id=a.rezept_id
                        ORDER BY a.reihenfolge, a.id"""):
        a["wochentage"] = [t for t in (a["wochentage"] or "").split(",") if t in TAGE]
        a["haeufigkeit"] = float(a["haeufigkeit"] or 0)
        erg.append(a)
    return erg


def rezept_ids():
    """Alle Platzhalter-Rezepte (auch die von gelöschten Aktivitäten)."""
    return {r["id"] for r in db.alle("SELECT id FROM rezepte WHERE status='aktivitaet'")}


def _haeufigkeit(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        raise ValueError(_("Invalid frequency."))
    return min(HAEUFIGKEIT, key=lambda h: abs(h - x))


def speichern(eintraege):
    """Ganze Liste speichern (Reihenfolge wie übergeben). Fehlende Aktivitäten werden aus der Liste genommen;
    ihr Platzhalter bleibt, damit alte Tage im Plan weiter richtig angezeigt werden."""
    if not isinstance(eintraege, list) or len(eintraege) > 20:
        raise ValueError(_("At most 20 activities."))
    einrichten()
    vorhanden = {a["id"]: a for a in db.alle("SELECT * FROM aktivitaeten")}
    behalten = set()
    namen = set()
    for i, e in enumerate(eintraege):
        if not isinstance(e, dict):
            raise ValueError(_("Invalid activity."))
        name = re.sub(r"\s+", " ", str(e.get("name") or "")).strip()[:60]
        if not name:
            raise ValueError(_("Every activity needs a name."))
        if name.lower() in namen:
            raise ValueError(_("“%s” appears twice.") % name)
        namen.add(name.lower())
        emoji = str(e.get("emoji") or "").strip()[:8]
        tage = [t for t in TAGE if t in (e.get("wochentage") or [])] or list(TAGE)
        h = _haeufigkeit(e.get("haeufigkeit", 0))
        aid = e.get("id")
        if aid in vorhanden:
            a = vorhanden[aid]
            rid = _platzhalter(name, a["rezept_id"] if db.eins("SELECT 1 FROM rezepte WHERE id=?", a["rezept_id"]) else None)
            db.tu("UPDATE aktivitaeten SET name=?, emoji=?, rezept_id=?, haeufigkeit=?, wochentage=?, reihenfolge=? WHERE id=?",
                  name, emoji, rid, h, ",".join(tage), i, aid)
            behalten.add(aid)
        else:
            # Gleichnamiger Platzhalter einer früher gelöschten Aktivität: wiederverwenden (Bild, alte Pläne)
            alt = db.eins("SELECT id FROM rezepte WHERE status='aktivitaet' AND lower(titel)=lower(?) AND id NOT IN "
                          "(SELECT rezept_id FROM aktivitaeten WHERE rezept_id IS NOT NULL)", name)
            rid = _platzhalter(name, alt["id"] if alt else None)
            behalten.add(db.tu("INSERT INTO aktivitaeten (name, emoji, rezept_id, haeufigkeit, wochentage, reihenfolge) VALUES (?,?,?,?,?,?)",
                               name, emoji, rid, h, ",".join(tage), i))
    for aid in vorhanden:
        if aid not in behalten:
            db.tu("DELETE FROM aktivitaeten WHERE id=?", aid)
    return {"aktivitaeten": liste(), "haeufigkeit": haeufigkeit_namen()}


def haeufigkeit_namen():
    return {k: _(v) for k, v in HAEUFIGKEIT.items()}


def verteilen(tage, belegt, zufall):
    """Aktivitäten für den KI-Plan auf freie Tage legen.

    tage: freie Tage (ISO), die neu geplant werden. belegt(iso) -> Rezept-ID des Tages (für alle anderen Tage).
    Regeln: nur erlaubte Wochentage; nie zwei Aktivitäten direkt hintereinander; ab 1× pro Woche höchstens so oft in
    der Kalenderwoche (Mo–So, schon Geplantes zählt mit); seltener als wöchentlich: Mindestabstand 14 bzw. 28 Tage.
    -> {iso: rezept_id}"""
    alle = liste()
    ids = rezept_ids()
    frei = set(tage)
    wahl, cache = {}, {}

    def r_an(d):
        k = d.isoformat()
        if k in wahl:
            return wahl[k]
        if k in frei:
            return None
        if k not in cache:
            cache[k] = belegt(k)
        return cache[k]

    for a in sorted((a for a in alle if a["haeufigkeit"] > 0 and a["rezept_id"]), key=lambda a: -a["haeufigkeit"]):
        kand = [d for d in tage if d not in wahl and TAGE[dt.date.fromisoformat(d).weekday()] in a["wochentage"]]
        zufall.shuffle(kand)
        for k in kand:
            d = dt.date.fromisoformat(k)
            if any(r_an(d + dt.timedelta(days=x)) in ids for x in (-1, 1)):
                continue
            if a["haeufigkeit"] >= 1:
                mo = d - dt.timedelta(days=d.weekday())
                if sum(1 for i in range(7) if r_an(mo + dt.timedelta(days=i)) == a["rezept_id"]) >= a["haeufigkeit"]:
                    continue
            else:
                abstand = round(7 / a["haeufigkeit"])
                if any(r_an(d + dt.timedelta(days=s * i)) == a["rezept_id"] for i in range(1, abstand) for s in (-1, 1)):
                    continue
            wahl[k] = a["rezept_id"]
    return wahl
