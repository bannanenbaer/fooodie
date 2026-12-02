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

import ai
import db as db
from i18n import _

STATUS = ("ok", "takeover", "import_error", "without_source")
DEFAULT = [   # (regel, name, beschreibung, gruppe, vorausgewählt)
    ("mittag", '🍽 Main dish', 'Main dish (no cake, dessert, dip or breakfast)', "", 1),
    ("veggie", "🥦 Vegetarian", 'Vegetarian: no meat and no fish', "Meat", 0),
    ("meat", "🍗 Meat", 'With meat (beef, pork, poultry, sausage …)', "Meat", 0),
    ("fish", '🐟 Fish', 'With fish or seafood', "Meat", 0),
    ("fast", "⏱ Up to 30 min", 'Ready in 30 minutes at most', "", 0),
    ("simple", "👌 Easy", "Little effort, everyday", "", 0),
    ("cheap", '💶 Cheap', 'Inexpensive ingredients', "", 0),
    ("nudeln", '🍝 Pasta', 'With pasta as side or base', "Side", 0),
    ("kartoffel", '🥔 Potatoes', 'With potatoes', "Side", 0),
    ("reis", "🍚 Rice", "With rice", "Side", 0),
    ("good", "⭐ 4 stars and up", 'Rated at least 4 stars on average by the family', "", 0),
    ("long", '🕰 Not for a while', 'Not eaten for over 4 weeks (or never)', "", 0),
]
RULES = {r[0] for r in DEFAULT}
_run = threading.Event()
_lock = threading.Lock()
works = [False]       # KI ordnet gerade zu (für die Anzeige in den Einstellungen)


def _tables():
    """Tabellen stehen in speicher.SCHEMA; hier nur beim ersten Mal die mitgelieferten Filter anlegen."""
    with _lock:
        if not db.one("SELECT 1 FROM remembered WHERE who='_system' AND name='filter_created'"):
            for i, (rule, name, text, group_name, before) in enumerate(DEFAULT):
                db.run("INSERT INTO filter (name, description, rule, group_name, position, preselected, changed) VALUES (?,?,?,?,?,?,?)",
                      name, text, rule, group_name, i, before, time.time())
            db.run("INSERT OR REPLACE INTO remembered VALUES ('_system','filter_created','true')")


def all():
    _tables()
    return db.all("SELECT * FROM filter ORDER BY position, id")


def items():
    """Für Oberfläche und Einstellungen: Filter mit Stand der KI-Zuordnung."""
    fs = all()
    total = db.one("SELECT COUNT(*) n FROM recipes WHERE status IN (%s)" % ",".join("?" * len(STATUS)), *STATUS)["n"]
    for f in fs:
        if f["rule"]:          # built-in filters: name/description/group in the user's language
            f["name"], f["description"], f["group_name"] = _(f["name"]), _(f["description"] or ""), _(f["group_name"] or "")
        f["ai"] = not f["rule"]
        f["preselected"] = bool(f["preselected"])
        if f["ai"]:
            st = db.one("""SELECT COUNT(*) n, SUM(t.fits) p FROM recipe_tags t JOIN recipes r ON r.id=t.recipe_id
                            WHERE t.filter_id=? AND r.status IN (%s)""" % ",".join("?" * len(STATUS)), f["id"], *STATUS)
            f["assigned"], f["fit"], f["total"] = st["n"], st["p"] or 0, total
    return {"filter": fs, "runs": works[0]}


class Error(Exception):
    pass


def save(d):
    """d: {id?, name, beschreibung, gruppe, vorausgewaehlt, ki} -> Filter-id. Neue Filter entscheidet immer die KI."""
    _tables()
    name = (d.get("name") or "").strip()[:40]
    text = (d.get("description") or "").strip()[:400]
    group_name = (d.get("group_name") or "").strip()[:30]
    if not name:
        raise Error(_('Please give the filter a name.'))
    fid = d.get("id")
    old = db.one("SELECT * FROM filter WHERE id=?", int(fid)) if fid else None
    if fid and not old:
        raise Error(_('Filter does not exist.'))
    if db.one("SELECT 1 FROM filter WHERE lower(name)=lower(?) AND id<>?", name, int(fid or 0)):
        raise Error(_('A filter “%s” already exists.') % name)
    rule = old["rule"] if old else None
    rule_old = old["rule_old"] if old else None
    if d.get("ai") is True and rule:
        rule_old, rule = rule, None               # eingebaute Regel merken, falls man zurück will
    elif d.get("ai") is False and old and not rule and rule_old in RULES:
        rule = rule_old                            # zurück zur eingebauten Regel
    if not rule and not text:
        raise Error(_('Please describe which recipes should match – the AI goes by that.'))
    before = 1 if d.get("preselected") else 0
    if old:
        new_assign = not rule and (old["rule"] or (old["description"] or "") != text or old["name"] != name)
        db.run("UPDATE filter SET name=?, description=?, rule=?, rule_old=?, group_name=?, preselected=?, changed=? WHERE id=?",
              name, text, rule, rule_old, group_name, before, max(time.time(), (old.get("changed") or 0) + 0.001), old["id"])   # always changes, even within one clock tick
        if new_assign:
            db.run("DELETE FROM recipe_tags WHERE filter_id=? AND source<>'manual'", old["id"])
        fid = old["id"]
    else:
        n = db.one("SELECT COALESCE(MAX(position), -1) + 1 n FROM filter")["n"]
        fid = db.run("INSERT INTO filter (name, description, rule, group_name, position, preselected, changed) VALUES (?,?,?,?,?,?,?)",
                    name, text, None, group_name, n, before, time.time())
    if not rule:
        trigger()
    return fid


def delete(fid):
    _tables()
    if not db.one("SELECT 1 FROM filter WHERE id=?", int(fid)):
        raise Error(_('Filter does not exist.'))
    db.run("DELETE FROM recipe_tags WHERE filter_id=?", int(fid))
    db.run("DELETE FROM filter WHERE id=?", int(fid))


def move(fid, direction):
    fs = all()
    i = next((i for i, f in enumerate(fs) if f["id"] == int(fid)), None)
    if i is None:
        raise Error(_('Filter does not exist.'))
    j = i + (1 if int(direction) > 0 else -1)
    if 0 <= j < len(fs):
        fs[i], fs[j] = fs[j], fs[i]
    for n, f in enumerate(fs):
        db.run("UPDATE filter SET position=? WHERE id=?", n, f["id"])


def mapping_setzen(rid, fid, fits):
    """Von Hand (Rezeptansicht): passt=True/False, None = wieder der KI überlassen."""
    _tables()
    f = db.one("SELECT * FROM filter WHERE id=?", int(fid))
    if not f or not db.one("SELECT 1 FROM recipes WHERE id=?", int(rid)):
        raise Error(_('Recipe or filter does not exist.'))
    if f["rule"]:
        raise Error(_('This filter decides by rule – switch it to AI in the settings to correct it.'))
    if fits is None:
        db.run("DELETE FROM recipe_tags WHERE recipe_id=? AND filter_id=?", int(rid), int(fid))
        trigger()
    else:
        db.run("INSERT OR REPLACE INTO recipe_tags VALUES (?,?,?,?,?)", int(rid), int(fid), 1 if fits else 0, "manual", time.time())


def tags_by(rid):
    return {t["filter_id"]: t for t in db.all("SELECT * FROM recipe_tags WHERE recipe_id=?", int(rid))}


# ---------------------------------------------------------------- Welche Filter passen zu einem Rezept?
def _rule_fits(rule, r, today):
    if rule == "mittag":
        return not r.get("kind") or r["kind"] == "main"
    if rule == "veggie":
        return not r.get("meat")
    if rule in ("meat", "fish"):
        return r.get("meat") == rule
    if rule in ("nudeln", "kartoffel", "reis"):
        return r.get("side") == rule
    if rule == "fast":
        return bool(r.get("minutes")) and r["minutes"] <= 30
    if rule == "simple":
        return r.get("effort") == "simple"
    if rule == "cheap":
        return r.get("cost") == "cheap"
    if rule == "good":
        return (r.get("stars") or 0) >= 4
    if rule == "long":
        return not r.get("last_used") or (today - dt.date.fromisoformat(r["last_used"])).days > 28
    return False


def matching(recipes):
    """rezepte: Liste aus der Rezeptliste (mit fleisch, beilage, art, aufwand, kosten, sterne, zuletzt) -> setzt r["f"] = [Filter-ids]."""
    fs = all()
    tags = {}
    for t in db.all("SELECT recipe_id, filter_id FROM recipe_tags WHERE fits=1"):
        tags.setdefault(t["recipe_id"], set()).add(t["filter_id"])
    today = dt.date.today()
    for r in recipes:
        r["f"] = [f["id"] for f in fs if (_rule_fits(f["rule"], r, today) if f["rule"] else f["id"] in tags.get(r["id"], ()))]
    return recipes


# ---------------------------------------------------------------- KI ordnet zu (Hintergrund)
PROMPT = 'You assign recipes to a filter of a family recipe app.\nFilter “%s”: %s\n\nCheck every recipe individually by title, preparation time and ingredients. Only take recipes that really match.\nAnswer only as JSON: {"fits": [ids of the matching recipes]} – if none match: {"fits": []}\n\nRecipes:\n%s'


def ai_assign(f, rids):
    lines = []
    for rid in rids:
        r = db.recipe(rid)
        if r:
            ingr = ", ".join(z[:40] for z in (r["ingredients"] or [])[:15] if not z.lstrip().startswith("##"))
            lines.append(_('- id %d: %s | %s min | ingredients: %s') % (rid, r["title"], r.get("minutes") or "?", ingr))
    answer, _x = ai.question_json(PROMPT % (f["name"], f["description"] or f["name"], "\n".join(lines)))
    fits = set()
    for x in (answer or {}).get("fits") or []:
        try:
            fits.add(int(x.get("id") if isinstance(x, dict) else x))
        except (TypeError, ValueError):
            continue
    if not db.one("SELECT 1 FROM filter WHERE id=? AND rule IS NULL AND changed=?", f["id"], f["changed"]):
        return 0           # während die KI dachte, wurde der Filter geändert oder gelöscht – Antwort verwerfen
    now = time.time()
    for rid in rids:
        db.run("""INSERT INTO recipe_tags VALUES (?,?,?,?,?) ON CONFLICT(recipe_id, filter_id) DO UPDATE SET
                 fits=excluded.fits, source=excluded.source, ts=excluded.ts WHERE recipe_tags.source<>'manual'""",
              rid, f["id"], 1 if rid in fits else 0, "ai", now)
    return len(rids)


def pending(f):
    return [r["id"] for r in db.all(
        """SELECT id FROM recipes WHERE status IN (%s) AND id NOT IN (SELECT recipe_id FROM recipe_tags WHERE filter_id=?)
           ORDER BY id""" % ",".join("?" * len(STATUS)), *STATUS, f["id"])]


def once(stack=12):
    """Ein Durchlauf über alle KI-Filter. -> Anzahl zugeordneter Rezepte."""
    n, error = 0, 0
    for f in [f for f in all() if not f["rule"]]:
        rids = pending(f)
        for i in range(0, len(rids), stack):
            try:
                n += ai_assign(f, rids[i:i + stack])
            except Exception:  # noqa: BLE001 – KI weg: später noch mal
                traceback.print_exc()
                error += 1
                if error >= 2:
                    return n
            time.sleep(1)
    return n


def trigger():
    _run.set()


def background():
    """Eigener Faden: ordnet neue Rezepte und neue/geänderte Filter zu (alle 6 Std. oder wenn angestoßen)."""
    time.sleep(90)
    while True:
        _run.clear()
        works[0] = True
        try:
            once()
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        finally:
            works[0] = False
        _run.wait(6 * 3600)
