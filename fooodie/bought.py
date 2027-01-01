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
import ha
import ingredients
import ingredients_ai
import plan
import prep
import retailers
import runtime

LASTING_DAYS = 60
LASTING = {"Backen & Gewürze", "Nudeln, Reis & Konserven", "Getränke", "Tiefkühl", "Drogerie & Haushalt"}
WATCH_MINUTES = 5                   # how often the list is looked at for ticked-off lines
LOOKED = "\x00looked"              # a row of list_done: the list was looked at once (no line has this text)
SCAN_HOURS = 48                     # a row of the list watch this young is the package a scan checks in
NOTED_MINUTES = 15                  # a line added and ticked off just before the scan: seen by the next looks, or never


def _remembered():
    return {r["name"]: r["section"] for r in db.rows("SELECT name, section FROM section_memory")}


# lasting by its name when no section is known (“Currypaste” in a jar, “Gemüsebrühe”)
_LASTING_NAME = re.compile(r"(?:paste|pulver|würze|gewürz|brühe|fond|sauce|soße|essig|öl|senf|honig|sirup|zucker|"
                           r"mehl|reis|nudeln|pasta|konserve|paste|powder|stock|vinegar|oil|sauce)$", re.I)


def until(line, day):
    """Until when a line (as `ingredients.split` reads it) bought on `day` counts as at home."""
    name, section = line["name"], ingredients.line_section(line, _remembered())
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
               None if kept else t.get("unit"), day.isoformat(), until(t, day).isoformat())
        names.append(t["name"])
        if not kept and runtime.get("FOOODIE_PANTRY") == "true":     # the pantry switched on: there too
            _to_pantry(t, until(t, day))
    return names


def _to_pantry(t, expiry):
    """Into the pantry, in its base units (only an amount it can count: “Salz” stays out). A package a scan checked in
    shortly before (the line ticked off first, scanned before the watch looked) is in the pantry already."""
    scan = db.one("SELECT rowid FROM scan_recent WHERE ingredient=? AND ts>=? ORDER BY ts LIMIT 1", t["name"],
                  time.time() - SCAN_HOURS * 3600)
    if scan:
        db.run("DELETE FROM scan_recent WHERE rowid=?", scan["rowid"])
        return
    dim, value = ingredients.in_base(t)
    if dim is None or value is None:
        return
    db.run("INSERT INTO stock (ingredient, ean, name, amount, unit, expiry, ts, who) VALUES (?,?,?,?,?,?,?,?)",
           t["name"], None, t["display"], value, "stk" if dim.startswith("stk") else dim, expiry.isoformat(), time.time(),
           "shopping list")


def _used_by(name, day):
    """Does the meal planned on `day` need the ingredient – its main dish or a course of its menu (recipe or text)?"""
    # read as the shopping list reads them (a line rewritten by the AI for another language has its own name)
    lines: list[tuple[str, str]] = []
    for rid in [plan.winner_recipe(day.isoformat())] + [g["recipe_id"] for g in plan.courses(day.isoformat())]:
        r = db.recipe(rid) if rid else None
        if r:
            lines += [(z, ingredients_ai.recipe_scope(rid)) for z in prep.to_buy(r["ingredients"])]
    lines += [(z, "") for g in plan.courses(day.isoformat()) if not g["recipe_id"] and g["text"]
              for z in prep.to_buy(plan.course_lines(g))]
    return any(t["name"] == name for z, scope in lines for t in ingredients_ai.split(z, scope))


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
    """Every few minutes: lines ticked off since the last look count as bought – also one added and ticked off in
    between. ticked(): texts ticked off on the list; open_list(): texts still open. The first look only learns what is
    ticked off already (that is from before)."""
    if now.minute % WATCH_MINUTES:
        return
    looked = time.time()
    still = set(open_list())             # read first: a failed read changes nothing (and loses no tick)
    # the same text open again (a new line): not bought yet; one too long to be read is nobody's product (ha.too_long)
    done = {t for t in ticked() if not ha.too_long(t)} - still
    with db.transaction():               # noted and the new picture together – never noted twice
        skip = {r["text"] for r in db.rows("SELECT text FROM list_skip")}     # ticked off by a scan meanwhile
        before = {r["text"] for r in db.rows("SELECT text FROM list_done")}
        if LOOKED in before:             # not the first look: whatever is ticked off now and was not before is new
            for t in sorted(done - before - skip):
                note(t, now.date())
            # every one, not only the new: it may have been open and sent between two looks. Also one ticked off by a
            # scan; not while the same line, perhaps written “milch”, is still open
            for line in {retailers.line_key(t) for t in done} - {retailers.line_key(t) for t in still}:
                retailers.ticked(line, looked)
        db.run("DELETE FROM list_done")
        for t in done | {LOOKED}:
            db.run("INSERT OR IGNORE INTO list_done VALUES (?)", t)
        db.run("DELETE FROM list_open")
        for t in still - skip:           # a picture read before the scan does not bring its line back
            db.run("INSERT OR IGNORE INTO list_open VALUES (?)", t)
        for t in skip - still:           # once the scanned line is off the open list, it needs no more care
            db.run("DELETE FROM list_skip WHERE text=?", t)
        _scans_seen(still - skip)


def _for_a_moment(now: float) -> float:
    """The time a scan without an open line is noted with: it counts for NOTED_MINUTES."""
    return now - SCAN_HOURS * 3600 + NOTED_MINUTES * 60


def _scans_seen(still: set[str]) -> None:
    """A scan noted (scanned) that this look has seen, and no line of its ingredient is open any more: ticked off, or
    deleted. What is ticked off from now on was bought later. A scan without an open line keeps its moment."""
    now = time.time()
    noted = db.rows("SELECT rowid, ingredient FROM scan_recent WHERE ts<? AND ts>?",
                    now - NOTED_MINUTES * 60, _for_a_moment(now))
    still_open = {t["name"] for text in still for t in ingredients.split(text)} if noted else set()
    for r in noted:
        if r["ingredient"] not in still_open:
            db.run("DELETE FROM scan_recent WHERE rowid=?", r["rowid"])


def forget(text):
    """A line ticked off by Fooodie itself (a scan that checked the product in): already in the pantry, not noted again –
    also by a look at the list that began before the scan (list_skip)."""
    with db.transaction():
        db.run("DELETE FROM list_open WHERE text=?", text)
        db.run("INSERT OR IGNORE INTO list_skip VALUES (?)", text)


def _packages(line: str, unsaid: tuple[float, str] | None) -> list[tuple[float, str] | None]:
    """The amounts of a line in the units of the pantry; unsaid for one it does not say (“Reis”)."""
    amounts = [ingredients.in_base(t) for t in ingredients.split(line)]
    return [unsaid if dim is None or value is None else (value, "stk" if dim.startswith("stk") else dim)
            for dim, value in amounts]


def newest_row() -> int:
    """The number of the newest row of the pantry: a later one came after this moment (the clock may stand still)."""
    return db.one("SELECT COALESCE(MAX(id), 0) AS id FROM stock")["id"]


def scanned(ingredient, package, now=None, struck=None, newest=None):
    """A package checked in by a scan: the row the list watch added for it (ticked off shortly before the scan) goes, so
    one package is one row. Only a row of the last SCAN_HOURS – an older purchase of the same ingredient is another
    package and stays. A tick the watch has not seen yet is noted: for a line that was open at the last look as long as
    such a row, otherwise only for a moment – what is ticked off later was bought later. package: its amount and unit
    (told, not looked up: another scan may have come in between). struck: the line the scan ticked off itself. It was
    its own unless it has another amount, or the watch has just seen a line of the same amount ticked by hand
    (NOTED_MINUTES; one ticked longer ago was a purchase before this one). newest: newest_row() before the scan ticked
    off. A later row of the struck line is the scan's own tick, seen before forget(), whatever its amount."""
    now = now if now is not None else time.time()
    with db.transaction():               # one unit: a look of the watch cannot come in between (it is one too)
        ticked = db.rows("SELECT * FROM stock WHERE ingredient=? AND who='shopping list' AND ts>=?"
                         " ORDER BY ts DESC, id DESC", ingredient, now - SCAN_HOURS * 3600)
        own = next((r for r in ticked if struck and newest is not None and r["id"] > newest
                    and (r["amount"], r["unit"]) in _packages(struck, None)), None)
        if own:
            db.run("DELETE FROM stock WHERE id=?", own["id"])
            ticked.remove(own)
        same = [r for r in ticked if (r["amount"], r["unit"]) == package]
        if struck and package in _packages(struck, package):
            same = [r for r in same if r["ts"] >= now - NOTED_MINUTES * 60]
            if not same:
                return
        row = next(iter(same if same or struck else ticked), None)
        if row:
            db.run("DELETE FROM stock WHERE id=?", row["id"])
        else:                            # the watch has not seen the tick yet: it will skip this package
            db.run("DELETE FROM scan_recent WHERE ts<?", now - SCAN_HOURS * 3600)
            on_list = not struck and any(t["name"] == ingredient for r in db.rows("SELECT text FROM list_open")
                          for t in ingredients.split(r["text"]))
            db.run("INSERT INTO scan_recent VALUES (?,?)", ingredient, now if on_list else _for_a_moment(now))

