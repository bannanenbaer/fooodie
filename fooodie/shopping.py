# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Shopping list: open entries from HA + ingredients of the planned dishes -> added up, sorted by section."""
import datetime as dt
import sqlite3
import time
from typing import Any

import ai
import bought
import plan
import db as db
import ingredients
import ingredients_ai
import prep
from i18n import _


def _pantry_db():
    return {r["name"]: bool(r["staple"]) for r in db.rows("SELECT * FROM pantry WHERE staple IS NOT NULL")}


def sections_learn(names):
    """Assign unknown ingredients to a section: rules first (instantly), then the AI once (urgent: Gemini via HA first).
    What the AI says is remembered. “Sonstiges” (other) is only remembered if no rule matches either."""
    remembered = {r["name"]: r["section"] for r in db.rows("SELECT * FROM section_memory")}
    pending = sorted({str(n)[:80] for n in names if not ingredients.entry(n) and n not in remembered and not ingredients.section_rule(n)})[:150]
    if pending:
        prompt = (_('Assign each ingredient/item to exactly one supermarket section. Sections: %s.\nMeat, poultry and fish belong to "Fleisch & '
                    'Fisch", dough, cheese and dairy to "Kühlregal", nuts, seeds, dried fruit and spices to "Backen & Gewürze".\nAnswer ONLY as a '
                    'JSON object {"item": "section"} with exactly the items as given.\nItems: %s')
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
        except (RuntimeError, AttributeError) as e:     # no AI / no JSON object: “Sonstiges” (not remembered, asked again next time)
            print(_('Sections via AI failed: %s') % e, flush=True)
    return remembered


def _section_name(a):
    """Map the AI's answer to one of the fixed sections (upper/lower case, “und” instead of “&”, only the beginning)."""
    if not isinstance(a, str):
        return None
    t = a.strip().lower().replace(_(' and '), " & ")
    for name in ingredients.SECTIONS:
        if t == name.lower() or t.split(" &")[0].split(",")[0] == name.lower().split(" &")[0].split(",")[0]:
            return name
    return None


# ---------------------------------------------------------------- whole day at home (off by default)
def _day_lines(d, lines_all):
    """The ingredient lines of a day's meals into lines_all (one group per recipe, free courses together)."""
    for g in plan.courses(d):
        large = db.recipe(g["recipe_id"]) if g["recipe_id"] else None
        if large:
            lines_all[ingredients_ai.recipe_scope(g["recipe_id"])] = list(large["ingredients"])
        else:
            lines_all[""].append(g["text"])
    rid = plan.winner_recipe(d)
    if rid:
        lines_all[ingredients_ai.recipe_scope(rid)] = list((db.recipe(rid) or {}).get("ingredients") or [])


def home_dates():
    """Days marked “everything at home” – as long as the same meals are planned there (another dish voted in, fixed or
    moved there: it is shopped for again). None while the setting is off (then the marks count for nothing)."""
    import settings
    if not settings.value("home_days"):
        return set()
    # from today on only: a past mark changes nothing any more (and would cost a look at its day each time)
    return {r["date"] for r in db.rows("SELECT date, what FROM home_days WHERE date>=?", plan.today().isoformat())
            if r["what"] == plan.meals_of(r["date"])}


def home(date, on, who):
    """Mark a day “everything at home” (on) or take that back. -> {"home": bool}"""
    import settings
    if not settings.value("home_days"):
        raise plan.Error(_("“Whole day at home” is switched off in the settings."))
    plan.check_who(who)
    try:
        d = dt.date.fromisoformat(str(date)).isoformat()      # one form of the date: other spellings never hide a mark
    except ValueError:
        raise plan.Error(_("Invalid date.")) from None
    if d < plan.today().isoformat():
        raise plan.Error(_("Past days can no longer be changed."))     # a mark there would count for nothing
    db.run("DELETE FROM home_days WHERE date<?", plan.today().isoformat())          # past marks: of no use any more
    if on:
        db.run("INSERT OR REPLACE INTO home_days VALUES (?,?,?,?)", d, plan.meals_of(d), who, time.time())
    else:
        db.run("DELETE FROM home_days WHERE date=?", d)
    return {"home": bool(on)}


def compute(present, start=None, days=7, remember=True, classify=None, days_choice=None, progress=None, only_days=False):
    """present: open entries of the HA list (texts); they always stay.
    selection: names of the ingredients from the plan/minimum stock that should go on the list (None = all).
    days_choice: only take these days (date) from the plan (None = all). Deselected days stay open and come later.
    progress(percent, text): for the bar in the app (optional).
    -> {items, sections (with item: name/text), days, left_out}."""
    days = 0 if str(days) == "0" else plan.days_limit(days)
    report = progress or (lambda p, t: None)
    report(10, _('Collecting dishes …'))
    parts, left_out, new_days, already = [], [], [], []
    at_home: list[dict[str, Any]] = []
    homes = home_dates()
    start_d = dt.date.fromisoformat(start) if start else plan.today()
    if not only_days:                 # foreign language/units: let the AI rewrite them once (remembered)
        try:
            lines_all = {"": list(present or [])}       # one group per recipe (F40)
            days_all = [(start_d + dt.timedelta(days=i)).isoformat() for i in range(int(days))]
            for d in days_all:
                if (days_choice is None or d in days_choice) and d not in homes:
                    _day_lines(d, lines_all)
            report(20, _('Understanding ingredients …'))
            ingredients_ai.prepare(lines_all)
            # a marked day whose meals changed meanwhile is shopped for after all – prepared like the others
            late: dict[str, list[str]] = {"": []}
            for d in sorted(homes - home_dates()):
                if days_choice is None or d in days_choice:
                    _day_lines(d, late)
            if late != {"": []}:
                ingredients_ai.prepare(late)
        except (RuntimeError, sqlite3.Error) as e:
            print(_("Ingredient lines via AI failed: %s") % e, flush=True)
    homes = home_dates()              # the marks as they are now, for the pass below
    for t in present or []:
        for x in ingredients_ai.split(t):          # what someone enters themselves stays – salt too
            x["present"] = True
            parts.append(x)
    pantry = _pantry_db()
    start = dt.date.fromisoformat(start) if start else plan.today()
    for i in range(int(days)):
        d = (start + dt.timedelta(days=i)).isoformat()
        if d in homes:                   # everything at home: the day is done for the shopping list
            r = db.recipe(plan.winner_recipe(d) or 0)
            titles = ([r["title"]] if r and r["status"] != "activity" else []) + ["+ " + g["title"] for g in plan.courses(d)]
            if titles:
                at_home.append({"date": d, "title": " ".join(titles)})
            continue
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
            for z in prep.to_buy(lines):          # no headings, nothing the recipe makes itself (“Sud der Marinade”)
                for x in ingredients_ai.split(z, ingredients_ai.recipe_scope(g["recipe_id"]) if large else ""):
                    x["recipe"] = g["title"]
                    if ingredients.staple(x["name"], pantry):
                        left_out.append(x["display"])
                    elif bought.have(x["name"], dt.date.fromisoformat(d)):
                        left_out.append(x["display"])
                        if remember:
                            bought.left_out(d, key, x["name"])
                    else:
                        parts.append(x)
            if remember:
                db.run("INSERT OR REPLACE INTO shopped VALUES (?,?,?)", d, key, time.time())
        rid = plan.winner_recipe(d)
        if not rid or (db.one("SELECT status FROM recipes WHERE id=?", rid) or {}).get("status") == "activity":
            continue                     # leftovers, eating out …: nothing to buy
        # already taken over -> only if the day is chosen explicitly (e.g. the list was emptied)
        if db.one("SELECT 1 FROM shopped WHERE date=? AND recipe_id=?", d, rid) and (days_choice is None or d not in days_choice):
            already.append({"date": d, "title": db.recipe(rid)["title"]})
            continue
        if days_choice is not None and d not in days_choice:
            continue
        r = db.recipe(rid)
        new_days.append({"date": d, "title": r["title"]})
        for z in prep.to_buy(r["ingredients"]):
            for x in ingredients_ai.split(z, ingredients_ai.recipe_scope(rid)):
                x["recipe"] = r["title"]               # for the display “for …” in the shopping list
                # always at home, or bought already (ticked off, “I still have it”) and not used up before this day
                if ingredients.staple(x["name"], pantry):
                    left_out.append(x["display"])
                elif bought.have(x["name"], dt.date.fromisoformat(d)):
                    left_out.append(x["display"])
                    if remember:             # used up later by an earlier meal: the reminder asks for it again
                        bought.left_out(d, rid, x["name"])
                else:
                    parts.append(x)
        if remember:
            db.run("INSERT OR REPLACE INTO shopped VALUES (?,?,?)", d, rid, time.time())
    if only_days:                 # step 1 of the shopping list: only which dishes are candidates (fast, without AI)
        return {"days": new_days, "already": already, "at_home": at_home}
    # below minimum stock -> buy more (only if it is not on the list already)
    try:
        import pantry
        for k in pantry.low():
            if not any(x["name"] == k["ingredient"] for x in parts):
                parts.append({"original": k["ingredient"], "recipe": _('Minimum stock'),
                              "amount": k["missing"] if k["unit"] != "stk" else max(1, round(k["missing"])),
                              "unit": None if k["unit"] == "stk" else k["unit"], "name": k["ingredient"],
                              "display": ingredients.display(k["ingredient"] if ingredients.entry(k["ingredient"]) else None, k["ingredient"]),
                              "known": True, "mz": None})
    except sqlite3.Error:      # without pantry tables (tests) just continue
        pass
    for r in db.rows("SELECT name FROM pantry WHERE used_up=1"):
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
    groups: list[dict[str, Any]] = []
    for entry in is_sorted:
        if not groups or groups[-1]["name"] != ingredients.section_display(entry["section"]):
            groups.append({"name": ingredients.section_display(entry["section"]), "entries": [], "post": []})
        groups[-1]["entries"].append(entry["text"])
        groups[-1]["post"].append({"name": entry["name"], "text": entry["text"], "recipes": entry.get("recipes") or []})
    descriptions = {e["text"]: for_text(e.get("recipes")) for e in is_sorted if e.get("recipes")}
    return {"items": [e["text"] for e in is_sorted], "sections": groups, "days": new_days, "descriptions": descriptions,
            "left_out": sorted(set(left_out))}


def new_compute(pending, start=None, days=7, classify=None, days_choice=None):
    """Rebuild the list completely: entries that come from recipes of the period are computed again (with “for …”),
    entries added by hand (matching no ingredient of the recipes) stay. -> like compute()."""
    days = 0 if str(days) == "0" else plan.days_limit(days)
    start_d = dt.date.fromisoformat(start) if start else plan.today()
    days_list = [(start_d + dt.timedelta(days=i)).isoformat() for i in range(int(days))]
    recipe_names = set()
    for d in days_list:
        for v in db.rows("SELECT recipe_id FROM shopped WHERE date=?", d):
            r = db.recipe(v["recipe_id"])
            for z in (r or {}).get("ingredients") or []:
                for x in ingredients.split(z):         # the base ingredient too: old entries (“Bohnen” instead of “Chili-Bohnen”)
                    recipe_names |= {x["name"], ingredients.VARIETY_BASE.get(x["name"][:80], x["name"])}
        db.run("DELETE FROM shopped WHERE date=?", d)
        db.run("DELETE FROM left_out WHERE date=?", d)
    stays = [t for t in pending if not any(x["name"] in recipe_names for x in ingredients.split(t))]
    return compute(stays, start=start, days=days, classify=classify, days_choice=days_choice)


def for_remember(mapping):
    import json
    db.run("INSERT OR REPLACE INTO remembered VALUES ('_system','shopping_for',?)", json.dumps(mapping, ensure_ascii=False))


def for_remembered():
    """Entry on the shopping list -> “for …” (from the last fill)."""
    import json
    r = db.one("SELECT value FROM remembered WHERE who='_system' AND name='shopping_for'")
    try:
        return json.loads(r["value"]) if r else {}
    except ValueError:
        return {}


def for_text(recipes):
    """[“Kassler mit Sauerkraut – nach Hausfrauenart”, “Gulasch”] -> “for Kassler mit Sauerkraut · Gulasch” (for list and printout)."""
    import re
    import net
    short = [net.md_text(re.split(r" – | - | / |: ", r)[0], 60) for r in (recipes or [])[:20] if r]   # HA shows Markdown: no links/pictures
    return (_('for ') + " · ".join(short))[:120] if short else ""


def is_all(name):
    n = ingredients.split(name)
    key = n[0]["name"] if n else name.lower()
    db.run("INSERT INTO pantry (name, staple, used_up) VALUES (?,NULL,1) ON CONFLICT(name) DO UPDATE SET used_up=1", key)
    return key


def pantry_list():
    # only what someone marked as “always at home” themselves (the pantry starts empty)
    own = {r["name"]: r for r in db.rows("SELECT * FROM pantry")}
    names = sorted(k for k, r in own.items() if r["staple"])
    return [{"name": n, "display": ingredients.display(n if ingredients.entry(n) else None, n), "all": bool(own[n]["used_up"])}
            for n in names]


def pantry_set(name, actual):
    n = ingredients.split(name)
    key = n[0]["name"] if n else name.lower()
    db.run("INSERT INTO pantry (name, staple, used_up) VALUES (?,?,0) ON CONFLICT(name) DO UPDATE SET staple=?",
          key, 1 if actual else 0, 1 if actual else 0)
    return key
