"""Einkaufsliste: offene Einträge aus HA + Zutaten der geplanten Gerichte -> zusammengerechnet, nach Abteilungen sortiert."""
import datetime as dt
import time

import ai
import plan
import db as db
import ingredients
import ingredients_ai
from i18n import _


def _pantry_db():
    return {r["name"]: bool(r["staple"]) for r in db.all("SELECT * FROM pantry WHERE staple IS NOT NULL")}


def sections_learn(names):
    """Unbekannte Zutaten einer Abteilung zuordnen: erst Regeln (sofort), dann einmal die KI (eilig: Gemini über HA zuerst).
    Was die KI sagt, wird gemerkt. „Sonstiges“ wird nur gemerkt, wenn auch keine Regel passt."""
    remembered = {r["name"]: r["section"] for r in db.all("SELECT * FROM section_memory")}
    pending = sorted({str(n)[:80] for n in names if not ingredients.entry(n) and n not in remembered and not ingredients.section_rule(n)})[:150]
    if pending:
        prompt = (_('Assign each ingredient/item to exactly one supermarket section. Sections: %s.\nMeat, poultry and fish belong to "Fleisch & Fisch", dough, cheese and dairy to "Kühlregal", nuts, seeds, dried fruit and spices to "Backen & Gewürze".\nAnswer ONLY as a JSON object {"item": "section"} with exactly the items as given.\nItems: %s')
                  % ("; ".join(ingredients.SECTIONS), "; ".join(pending)))
        try:
            answer, source = ai.question_json(prompt, urgent=True)
            small = {str(k).strip().lower(): v for k, v in (answer or {}).items()}
            for n in pending:
                a = _section_name(small.get(n))
                if a:
                    db.run("INSERT OR REPLACE INTO section_memory VALUES (?,?)", n, a)
                    remembered[n] = a
            print(_('Sections via AI (%s): %d of %d') % (source, sum(1 for n in pending if n in remembered), len(pending)), flush=True)
        except Exception as e:  # noqa: BLE001 – ohne KI landet es unter „Sonstiges“ (nicht gemerkt, nächstes Mal neu)
            print(_('Sections via AI failed: %s') % e, flush=True)
    return remembered


def _section_name(a):
    """Antwort der KI auf eine der festen Abteilungen abbilden (Groß/klein, „und“ statt „&“, nur der Anfang)."""
    if not isinstance(a, str):
        return None
    t = a.strip().lower().replace(_(' and '), " & ")
    for name in ingredients.SECTIONS:
        if t == name.lower() or t.split(" &")[0].split(",")[0] == name.lower().split(" &")[0].split(",")[0]:
            return name
    return None


def compute(present, start=None, days=7, remember=True, classify=None, days_choice=None, progress=None, only_days=False):
    """vorhanden: offene Einträge der HA-Liste (Texte); bleiben immer.
    auswahl: Namen der Zutaten aus Plan/Mindestbestand, die auf die Liste sollen (None = alle).
    tage_wahl: nur diese Tage (Datum) aus dem Plan nehmen (None = alle). Abgewählte Tage bleiben offen und kommen später dran.
    fortschritt(prozent, text): für den Balken in der App (optional).
    -> {liste, abteilungen (mit posten: name/text), tage, weggelassen}."""
    days = 0 if str(days) == "0" else plan.days_limit(days)
    report = progress or (lambda p, t: None)
    report(10, _('Collecting dishes …'))
    parts, left_out, new_days, already = [], [], [], []
    start_d = dt.date.fromisoformat(start) if start else plan.today()
    if not only_days:                 # fremde Sprache/Einheiten: einmal von der KI umschreiben lassen (gemerkt)
        try:
            lines_all = list(present or [])
            for i in range(int(days)):
                d = (start_d + dt.timedelta(days=i)).isoformat()
                if days_choice is not None and d not in days_choice:
                    continue
                for g in plan.courses(d):
                    large = db.recipe(g["recipe_id"]) if g["recipe_id"] else None
                    lines_all += large["ingredients"] if large else [g["text"]]
                rid = plan.winner_recipe(d)
                if rid:
                    lines_all += (db.recipe(rid) or {}).get("ingredients") or []
            report(20, _('Understanding ingredients …'))
            ingredients_ai.prepare(lines_all)
        except Exception as e:  # noqa: BLE001
            print(_("Ingredient lines via AI failed: %s") % e, flush=True)
    for t in present or []:
        for x in ingredients_ai.split(t):          # was jemand selbst einträgt, bleibt – auch Salz
            x["present"] = True
            parts.append(x)
    pantry = _pantry_db()
    start = dt.date.fromisoformat(start) if start else plan.today()
    for i in range(int(days)):
        d = (start + dt.timedelta(days=i)).isoformat()
        # menu (starter, sides, dessert): own entries, so that later additions still get onto the list
        for g in plan.courses(d):
            key = -g["id"]
            if db.one("SELECT 1 FROM shopped WHERE date=? AND recipe_id=?", d, key) and (days_choice is None or d not in days_choice):
                continue
            if days_choice is not None and d not in days_choice:
                continue
            large = db.recipe(g["recipe_id"]) if g["recipe_id"] else None
            lines = large["ingredients"] if large else [g["text"]]
            new_days.append({"date": d, "title": "+ " + g["title"], "course": g["kind"]})
            for z in lines:
                for x in ingredients_ai.split(z):
                    x["recipe"] = g["title"]
                    if ingredients.staple(x["name"], pantry):
                        left_out.append(x["display"])
                    else:
                        parts.append(x)
            if remember:
                db.run("INSERT OR REPLACE INTO shopped VALUES (?,?,?)", d, key, time.time())
        rid = plan.winner_recipe(d)
        if not rid or (db.one("SELECT status FROM recipes WHERE id=?", rid) or {}).get("status") == "activity":
            continue                     # Reste, Essen gehen …: nichts einzukaufen
        # schon übernommen -> nur, wenn der Tag ausdrücklich gewählt ist (Liste wurde z. B. geleert)
        if db.one("SELECT 1 FROM shopped WHERE date=? AND recipe_id=?", d, rid) and (days_choice is None or d not in days_choice):
            already.append({"date": d, "title": db.recipe(rid)["title"]})
            continue
        if days_choice is not None and d not in days_choice:
            continue
        r = db.recipe(rid)
        new_days.append({"date": d, "title": r["title"]})
        for z in r["ingredients"]:
            for x in ingredients_ai.split(z):
                x["recipe"] = r["title"]               # für die Anzeige „für …“ in der Einkaufsliste
                if ingredients.staple(x["name"], pantry):
                    left_out.append(x["display"])
                else:
                    parts.append(x)
        if remember:
            db.run("INSERT OR REPLACE INTO shopped VALUES (?,?,?)", d, rid, time.time())
    if only_days:                 # Schritt 1 der Einkaufsliste: nur welche Gerichte infrage kommen (schnell, ohne KI)
        return {"days": new_days, "already": already}
    # Mindestbestand unterschritten -> nachkaufen (nur wenn es nicht schon auf der Liste steht)
    try:
        import pantry
        for k in pantry.low():
            if not any(x["name"] == k["ingredient"] for x in parts):
                parts.append(dict(original=k["ingredient"], recipe=_('Minimum stock'), amount=k["missing"] if k["unit"] != "stk" else max(1, round(k["missing"])),
                                  unit=None if k["unit"] == "stk" else k["unit"], name=k["ingredient"],
                                  display=ingredients._display(k["ingredient"] if ingredients.entry(k["ingredient"]) else None, k["ingredient"]),
                                  known=True, mz=None))
    except Exception:  # noqa: BLE001 – ohne Vorrat-Tabellen (Tests) einfach weiter
        pass
    for r in db.all("SELECT name FROM pantry WHERE used_up=1"):
        if not any(x["name"] == r["name"] for x in parts):
            parts += [dict(x, recipe=_('run out')) for x in ingredients.split(r["name"])]
        if remember:
            db.run("UPDATE pantry SET used_up=0 WHERE name=?", r["name"])
    if classify is not None:
        classify = set(classify)
        parts = [x for x in parts if x.get("present") or x["name"] in classify]
    report(40, _('Adding up ingredients …'))
    extra = ingredients.summarize(parts)
    report(55, _('Sorting unknown ingredients (AI) …'))
    remembered = sections_learn([e["name"] for e in extra])
    report(90, _('Sorting by supermarket …'))
    is_sorted = ingredients.sort(extra, remembered)
    groups = []
    for e in is_sorted:
        if not groups or groups[-1]["name"] != ingredients.section_display(e["section"]):
            groups.append({"name": ingredients.section_display(e["section"]), "entries": [], "post": []})
        groups[-1]["entries"].append(e["text"])
        groups[-1]["post"].append({"name": e["name"], "text": e["text"], "recipes": e.get("recipes") or []})
    descriptions = {e["text"]: for_text(e.get("recipes")) for e in is_sorted if e.get("recipes")}
    return {"items": [e["text"] for e in is_sorted], "sections": groups, "days": new_days, "descriptions": descriptions,
            "left_out": sorted(set(left_out))}


def new_compute(pending, start=None, days=7, classify=None, days_choice=None):
    """Liste komplett neu: Einträge, die aus Rezepten des Zeitraums stammen, werden neu gerechnet (mit „für …“),
    selbst eingetragene (passen zu keiner Zutat der Rezepte) bleiben. -> wie berechnen()."""
    days = 0 if str(days) == "0" else plan.days_limit(days)
    start_d = dt.date.fromisoformat(start) if start else plan.today()
    days_list = [(start_d + dt.timedelta(days=i)).isoformat() for i in range(int(days))]
    recipe_names = set()
    for d in days_list:
        for v in db.all("SELECT recipe_id FROM shopped WHERE date=?", d):
            r = db.recipe(v["recipe_id"])
            for z in (r or {}).get("ingredients") or []:
                for x in ingredients.split(z):         # auch die Grundzutat: alte Einträge („Bohnen“ statt „Chili-Bohnen“)
                    recipe_names |= {x["name"], ingredients.VARIETY_BASE.get(x["name"][:80], x["name"])}
        db.run("DELETE FROM shopped WHERE date=?", d)
    stays = [t for t in pending if not any(x["name"] in recipe_names for x in ingredients.split(t))]
    return compute(stays, start=start, days=days, classify=classify, days_choice=days_choice)


def for_remember(mapping):
    import json
    db.run("INSERT OR REPLACE INTO remembered VALUES ('_system','shopping_for',?)", json.dumps(mapping, ensure_ascii=False))


def for_remembered():
    """Eintrag auf der Einkaufsliste -> „für …“ (vom letzten Füllen)."""
    import json
    r = db.one("SELECT value FROM remembered WHERE who='_system' AND name='shopping_for'")
    try:
        return json.loads(r["value"]) if r else {}
    except ValueError:
        return {}


def for_text(recipes):
    """[„Kassler mit Sauerkraut – nach Hausfrauenart“, „Gulasch“] -> „für Kassler mit Sauerkraut · Gulasch“ (für Liste und Ausdruck)."""
    import re
    import net
    short = [net.md_text(re.split(r" – | - | / |: ", r)[0], 60) for r in (recipes or [])[:20] if r]   # HA zeigt Markdown: keine Links/Bilder
    return (_('for ') + " · ".join(short))[:120] if short else ""


def is_all(name):
    n = ingredients.split(name)
    key = n[0]["name"] if n else name.lower()
    db.run("INSERT INTO pantry (name, staple, used_up) VALUES (?,NULL,1) ON CONFLICT(name) DO UPDATE SET used_up=1", key)
    return key


def pantry_list():
    # Nur, was jemand selbst als „immer im Haus“ markiert hat (the pantry starts empty)
    own = {r["name"]: r for r in db.all("SELECT * FROM pantry")}
    names = sorted(k for k, r in own.items() if r["staple"])
    res = []
    for n in names:
        r = own.get(n, {})
        if r.get("staple") == 0:
            continue
        res.append({"name": n, "display": ingredients._display(n if ingredients.entry(n) else None, n), "all": bool(r.get("all"))})
    return res


def pantry_setzen(name, actual):
    n = ingredients.split(name)
    key = n[0]["name"] if n else name.lower()
    db.run("INSERT INTO pantry (name, staple, used_up) VALUES (?,?,0) ON CONFLICT(name) DO UPDATE SET staple=?",
          key, 1 if actual else 0, 1 if actual else 0)
    return key
