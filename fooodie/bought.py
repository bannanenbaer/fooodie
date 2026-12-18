# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""What was bought or is at home anyway: ticked off on the shopping list, or marked “I still have it”.

The shopping reminder and the shopping list leave it out while it counts: lasting things (spices, rice, pasta, tins,
drinks) 60 days, fresh ones until the end of the week. A bought amount is used up by the first planned meal that
needs the ingredient; a mark without an amount (“I still have it”, salt) lasts its whole time.
With the pantry switched on, a ticked-off line also goes into the pantry (with its date), where cooking takes it out.
"""
import datetime as dt
import re
import time

import db as db
import ingredients
import plan
import prep
import runtime

LASTING_DAYS = 60
LASTING = {"Backen & Gewürze", "Nudeln, Reis & Konserven", "Getränke", "Tiefkühl", "Drogerie & Haushalt"}
WATCH_MINUTES = 5                   # how often the list is looked at for ticked-off lines


def _remembered():
    return {r["name"]: r["section"] for r in db.rows("SELECT name, section FROM section_memory")}


# lasting by its name when no section is known (“Currypaste” in a jar, “Gemüsebrühe”)
_LASTING_NAME = re.compile(r"(?:paste|pulver|würze|gewürz|brühe|fond|sauce|soße|essig|öl|senf|honig|sirup|zucker|"
                           r"mehl|reis|nudeln|pasta|konserve|paste|powder|stock|vinegar|oil|sauce)$", re.I)


def until(name, day):
    """Until when a line bought on `day` counts as at home."""
    section = ingredients.section(name, _remembered())
    if section in LASTING or (section is None and _LASTING_NAME.search(name)):
        return day + dt.timedelta(days=LASTING_DAYS)
    return day + dt.timedelta(days=6 - day.weekday())         # fresh: until Sunday


def note(text, day, kept=False):
    """A shopping list line (“400 ml Kokosmilch”) as bought on `day`. kept: “I still have it” – no amount, so no meal
    uses it up. -> names noted."""
    names = []
    for t in ingredients.split(str(text or "")):
        amount = None if kept else t.get("amount")
        db.run("INSERT OR REPLACE INTO bought (name, amount, unit, day, until) VALUES (?,?,?,?,?)", t["name"], amount,
               None if kept else t.get("unit"), day.isoformat(), until(t["name"], day).isoformat())
        names.append(t["name"])
        if not kept and runtime.get("FOOODIE_PANTRY") == "true":     # the pantry switched on: there too
            _to_pantry(t, until(t["name"], day))
    return names


def _to_pantry(t, expiry):
    """Into the pantry, in its base units (only an amount it can count: “Salz” stays out)."""
    dim, value = ingredients.in_base(t)
    if dim is None or value is None:
        return
    db.run("INSERT INTO stock (ingredient, ean, name, amount, unit, expiry, ts, who) VALUES (?,?,?,?,?,?,?,?)",
           t["name"], None, t["display"], value, "stk" if dim.startswith("stk") else dim, expiry.isoformat(), time.time(),
           "shopping list")


def _used_by(name, day):
    """Does the meal planned on `day` need the ingredient?"""
    rid = plan.winner_recipe(day.isoformat())
    r = db.recipe(rid) if rid else None
    if not r:
        return False
    return any(t["name"] == name for z in prep.to_buy(r["ingredients"]) for t in ingredients.split(z))


def have(name, meal_day):
    """Is the ingredient at home for the meal on `meal_day`?"""
    r = db.one("SELECT * FROM bought WHERE name=?", name)
    if not r or r["until"] < meal_day.isoformat():
        return False
    if r["amount"] is None:
        return True
    start = dt.date.fromisoformat(r["day"])
    # a bought amount: the first meal from the day of buying on that needs it uses it up
    return not any(_used_by(name, start + dt.timedelta(days=i)) for i in range((meal_day - start).days))


def watch(now, ticked, open_list):
    """Every few minutes: lines that were open last time and are ticked off now count as bought.
    ticked(): texts ticked off on the list; open_list(): texts still open. The first look only learns what is open."""
    if now.minute % WATCH_MINUTES:
        return
    done = set(ticked())
    for r in db.rows("SELECT text FROM list_open"):
        if r["text"] in done:
            note(r["text"], now.date())
    db.run("DELETE FROM list_open")
    for t in set(open_list()):
        db.run("INSERT OR IGNORE INTO list_open VALUES (?)", t)
