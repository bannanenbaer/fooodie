"""Aktivitäten statt Kochen: Reste essen, Essen gehen … – in den Einstellungen änderbar und erweiterbar.

Jede Aktivität hat ein Platzhalter-Rezept (status 'aktivitaet'), damit sie wie ein Gericht im Plan stehen, abgestimmt und
festgelegt werden kann. Diese Rezepte erscheinen nicht in der Rezeptliste, nicht im KI-Pool und nicht auf der Einkaufsliste.
Der KI-Plan verteilt die Aktivitäten nach ihrer Häufigkeit auf erlaubte Wochentage (siehe verteilen()).
"""
import datetime as dt
import re
import threading

import db as db
import i18n
from i18n import _

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
# Häufigkeit pro Woche -> Beschriftung (0 = die KI schlägt sie nie von selbst vor, man kann sie aber selbst eintragen)
FREQUENCY = {0: "never (only add yourself)", 0.25: "about once a month", 0.5: "every 2 weeks", 1: "once a week",
               2: "twice a week", 3: "3 times a week"}
DEFAULT = [
    dict(name="Leftovers", name_de="Reste", emoji="🍲", frequency=1, weekdays=["Mon", "Tue", "Wed", "Thu", "Fri"],
         pattern=r"(reste|reste ?essen|resteessen|reste-essen|resteverwertung|leftovers?|leftover day)"),
    dict(name="Eating out", name_de="Essen gehen", emoji="🍽️", frequency=0.25, weekdays=["Fri", "Sat", "Sun"],
         pattern=r"(essen gehen|auswärts( essen)?|restaurant|eating out|eat out|dining out)"),
]
_BRAND = ("_system", "activities_created")
_lock = threading.Lock()


def _placeholder(name, rid=None):
    """Platzhalter-Rezept anlegen oder umbenennen (bleibt beim Löschen der Aktivität erhalten: alte Pläne zeigen sie weiter)."""
    if rid:
        db.run("UPDATE recipes SET title=?, status='activity', kind='activity', classification='manual' WHERE id=?", name, rid)
        return rid
    rid = db.save_recipe(dict(title=name, status="activity", origin="activity"))
    db.run("UPDATE recipes SET kind='activity', classification='manual' WHERE id=?", rid)
    return rid


def setup():
    """Einmalig: Standard-Aktivitäten anlegen. Gibt es schon Rezepte wie „Reste“, werden sie übernommen (Bild und Plan bleiben)."""
    with _lock:
        if db.one("SELECT 1 FROM remembered WHERE who=? AND name=?", *_BRAND):
            return
        german = i18n.default() == "de"
        for i, s in enumerate(DEFAULT):
            s = dict(s, name=s["name_de"] if german else s["name"])
            old = [r for r in db.all("SELECT id, title FROM recipes WHERE status IN ('ok','takeover','import_error','without_source') ORDER BY id")
                   if re.fullmatch(s["pattern"], r["title"].strip().lower())]
            rid = None
            if old:
                # das am häufigsten geplante behalten, die anderen zeigen auf dieses (nichts wird gelöscht)
                old.sort(key=lambda r: -db.one("SELECT COUNT(*) n FROM suggestions WHERE recipe_id=?", r["id"])["n"])
                rid = old[0]["id"]
                for r in old[1:]:
                    db.run("UPDATE suggestions SET recipe_id=? WHERE recipe_id=?", rid, r["id"])
                    db.run("UPDATE courses SET recipe_id=? WHERE recipe_id=?", rid, r["id"])
                    db.run("UPDATE recipes SET status='activity', kind='activity', classification='manual' WHERE id=?", r["id"])
                _placeholder(s["name"], rid)
            else:
                rid = _placeholder(s["name"])
            db.run("INSERT INTO activities (name, emoji, recipe_id, frequency, weekdays, position) VALUES (?,?,?,?,?,?)",
                  s["name"], s["emoji"], rid, s["frequency"],
                  ",".join(s["weekdays"]), i)
        db.run("INSERT OR REPLACE INTO remembered VALUES (?,?,?)", *_BRAND, "true")


def items():
    setup()
    res = []
    for a in db.all("""SELECT a.*, r.image FROM activities a LEFT JOIN recipes r ON r.id=a.recipe_id
                        ORDER BY a.position, a.id"""):
        a["weekdays"] = [t for t in (a["weekdays"] or "").split(",") if t in DAYS]
        a["frequency"] = float(a["frequency"] or 0)
        res.append(a)
    return res


def recipe_ids():
    """Alle Platzhalter-Rezepte (auch die von gelöschten Aktivitäten)."""
    return {r["id"] for r in db.all("SELECT id FROM recipes WHERE status='activity'")}


def _frequency(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        raise ValueError(_("Invalid frequency."))
    return min(FREQUENCY, key=lambda h: abs(h - x))


def save(entries):
    """Ganze Liste speichern (Reihenfolge wie übergeben). Fehlende Aktivitäten werden aus der Liste genommen;
    ihr Platzhalter bleibt, damit alte Tage im Plan weiter richtig angezeigt werden."""
    if not isinstance(entries, list) or len(entries) > 20:
        raise ValueError(_("At most 20 activities."))
    setup()
    present = {a["id"]: a for a in db.all("SELECT * FROM activities")}
    keep = set()
    names = set()
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            raise ValueError(_("Invalid activity."))
        name = re.sub(r"\s+", " ", str(e.get("name") or "")).strip()[:60]
        if not name:
            raise ValueError(_("Every activity needs a name."))
        if name.lower() in names:
            raise ValueError(_("“%s” appears twice.") % name)
        names.add(name.lower())
        emoji = str(e.get("emoji") or "").strip()[:8]
        days = [t for t in DAYS if t in (e.get("weekdays") or [])] or list(DAYS)
        h = _frequency(e.get("frequency", 0))
        aid = e.get("id")
        if aid in present:
            a = present[aid]
            rid = _placeholder(name, a["recipe_id"] if db.one("SELECT 1 FROM recipes WHERE id=?", a["recipe_id"]) else None)
            db.run("UPDATE activities SET name=?, emoji=?, recipe_id=?, frequency=?, weekdays=?, position=? WHERE id=?",
                  name, emoji, rid, h, ",".join(days), i, aid)
            keep.add(aid)
        else:
            # Gleichnamiger Platzhalter einer früher gelöschten Aktivität: wiederverwenden (Bild, alte Pläne)
            old = db.one("SELECT id FROM recipes WHERE status='activity' AND lower(title)=lower(?) AND id NOT IN "
                          "(SELECT recipe_id FROM activities WHERE recipe_id IS NOT NULL)", name)
            rid = _placeholder(name, old["id"] if old else None)
            keep.add(db.run("INSERT INTO activities (name, emoji, recipe_id, frequency, weekdays, position) VALUES (?,?,?,?,?,?)",
                               name, emoji, rid, h, ",".join(days), i))
    for aid in present:
        if aid not in keep:
            db.run("DELETE FROM activities WHERE id=?", aid)
    return {"activities": items(), "frequency": frequency_names()}


def frequency_names():
    return {k: _(v) for k, v in FREQUENCY.items()}


def distribute(days, taken, rnd):
    """Aktivitäten für den KI-Plan auf freie Tage legen.

    tage: freie Tage (ISO), die neu geplant werden. belegt(iso) -> Rezept-ID des Tages (für alle anderen Tage).
    Regeln: nur erlaubte Wochentage; nie zwei Aktivitäten direkt hintereinander; ab 1× pro Woche höchstens so oft in
    der Kalenderwoche (Mo–So, schon Geplantes zählt mit); seltener als wöchentlich: Mindestabstand 14 bzw. 28 Tage.
    -> {iso: rezept_id}"""
    all = items()
    ids = recipe_ids()
    free = set(days)
    choice, cache = {}, {}

    def r_on(d):
        k = d.isoformat()
        if k in choice:
            return choice[k]
        if k in free:
            return None
        if k not in cache:
            cache[k] = taken(k)
        return cache[k]

    for a in sorted((a for a in all if a["frequency"] > 0 and a["recipe_id"]), key=lambda a: -a["frequency"]):
        cand = [d for d in days if d not in choice and DAYS[dt.date.fromisoformat(d).weekday()] in a["weekdays"]]
        rnd.shuffle(cand)
        for k in cand:
            d = dt.date.fromisoformat(k)
            if any(r_on(d + dt.timedelta(days=x)) in ids for x in (-1, 1)):
                continue
            if a["frequency"] >= 1:
                mo = d - dt.timedelta(days=d.weekday())
                if sum(1 for i in range(7) if r_on(mo + dt.timedelta(days=i)) == a["recipe_id"]) >= a["frequency"]:
                    continue
            else:
                gap = round(7 / a["frequency"])
                if any(r_on(d + dt.timedelta(days=s * i)) == a["recipe_id"] for i in range(1, gap) for s in (-1, 1)):
                    continue
            choice[k] = a["recipe_id"]
    return choice
