# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""An update with a filled database, for tools/upgrade_check.sh. Each mode runs in a container that has /data:
    seed            200 recipes with pictures, a plan, votes, stars, courses and notes, written into the running old version
    dump            everything in the database and the picture folder, as JSON
    serves          the running app gives out the recipes, the plan with its votes, the stars and a picture
On the host:
    stuck <before> <now>     the database as 0.9.3.4 leaves it: the same rows, the recipe table not built again
    same <before> <after>    built again, and not one row or picture is lost or changed"""
import datetime as dt
import glob
import hashlib
import json
import os
import sqlite3
import sys
import urllib.request
from collections.abc import Callable
from typing import Any

RECIPES = 200
# what people have entered. Not in here: marks and caches the app keeps for itself and may renew at any start
TABLES: dict[str, tuple[str, ...] | None] = {
          "recipes": ("id", "title", "source", "image", "servings", "minutes", "ingredients", "steps", "status", "origin", "created"),
          "suggestions": None, "votes": None, "ratings": None, "courses": None, "comments": None,
          "preferences": None, "stock": ("id", "name", "amount", "unit", "who"), "activities": ("id", "name"),
          "filter": ("id", "name"), "api_keys": ("id", "name", "hash", "who", "permission")}


# tables whose rows never get the number of a deleted one (db.NUMBERS_ONCE); stock is there once the pantry was used
ONCE = ("suggestions", "preferences", "stock", "comments", "filter", "activities", "api_keys")


def expect(what, found, wanted):
    if found != wanted:
        sys.exit("%s: %r instead of %r" % (what, found, wanted))


def seed():
    # Fooodie makes its own filters when the recipes are first asked for: after the update they would count as new rows
    urllib.request.urlopen("http://127.0.0.1:8098/api/recipes", timeout=20).read()
    today = dt.date.today()
    c = sqlite3.connect("/data/fooodie.db", timeout=30, isolation_level=None)
    os.makedirs("/data/images", exist_ok=True)
    c.execute("BEGIN IMMEDIATE")
    for n in range(1, RECIPES + 1):
        lines = ["%d g Mehl" % (100 + n), "2 Eier", "## Für den Belag", "400 g Tomaten"]
        steps = ["Schritt %d von Rezept %d: alles gut verrühren und ruhen lassen. " % (s, n) * 5 for s in range(1, 6)]
        c.execute("INSERT INTO recipes (id, title, image, servings, minutes, ingredients, steps, status, origin, created) "
                  "VALUES (?,?,1,4,30,?,?,'ok','manual',?)", (n, "Rezept %d" % n, json.dumps(lines, ensure_ascii=False),
                                                             json.dumps(steps, ensure_ascii=False), 1700000000.5 + n))
        for name in ("%d.jpg", "%d_small.jpg"):
            with open("/data/images/" + name % n, "wb") as f:
                f.write(b"\xff\xd8\xff\xe0 picture " + (name % n).encode() * 50 + b"\xff\xd9")
        c.execute("INSERT INTO ratings (recipe_id, who, date, stars, ts) VALUES (?,?,?,?,?)", (n, "Anna", "2026-11-%02d" % (n % 28 + 1), n % 5 + 1, n))
    for day in range(-7, 7):
        date = (today + dt.timedelta(days=day)).isoformat()
        plan = c.execute("INSERT INTO suggestions (date, recipe_id, author, ts, source) VALUES (?,?,?,?,'manual')", (date, day + 8, "Anna", 5.0)).lastrowid
        for who, value in (("Anna", "yes"), ("Ben", "no")):
            c.execute("INSERT INTO votes (suggestion_id, who, value, ts) VALUES (?,?,?,6.0)", (plan, who, value))
        c.execute("INSERT INTO courses (date, kind, recipe_id, who, ts) VALUES (?,'dessert',?,'Ben',7.0)", (date, day + 50))
        c.execute("INSERT INTO comments (recipe_id, who, text, ts) VALUES (?,'Ben','Weniger Salz',8.0)", (day + 8,))
    for n, who in enumerate(("Anna", "Ben", "Anna"), 1):
        # no key fits this text: it stays as it is, and must never be lost either
        c.execute("INSERT INTO preferences (who, kind, value, ts) VALUES (?,'allergy',?,9.0)", (who, "text %d" % n))
        c.execute("INSERT INTO stock (ingredient, name, amount, unit, who, ts) VALUES ('milch',?,1,'l',?,9.0)",
                  ("Milch %d" % n, who))
        c.execute("INSERT INTO activities (name, position) VALUES (?,?)", ("Ausflug %d" % n, 90 + n))
        c.execute("INSERT INTO filter (name, description, rule, position) VALUES (?,'','{}',?)",
                  ("Eigener Filter %d" % n, 90 + n))
        c.execute("INSERT INTO api_keys (name, hash, who, permission, created) VALUES (?,?,?,'read',9.0)",
                  ("Gerät %d" % n, "hash %d" % n, who))
    c.execute("COMMIT")
    c.close()


def dump():
    c = sqlite3.connect("/data/fooodie.db", timeout=30)
    c.row_factory = sqlite3.Row
    tables = {t: sorted(json.dumps({k: r[k] for k in columns or r.keys()}, sort_keys=True) for r in c.execute("SELECT * FROM " + t))
              for t, columns in TABLES.items()}
    pictures = {}
    for path in glob.glob("/data/images/*.jpg"):
        with open(path, "rb") as f:
            pictures[os.path.basename(path)] = hashlib.sha256(f.read()).hexdigest()
    made = c.execute("SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
    used_again = [name for name, sql in made
                  if name in ("recipes", *ONCE) and "AUTOINCREMENT" not in sql.upper()]
    json.dump({"tables": tables, "pictures": pictures, "built_again": "recipes" not in used_again,
               "used_again": used_again,
               "version": c.execute("PRAGMA user_version").fetchone()[0], "whole": c.execute("PRAGMA integrity_check").fetchone()[0],
               "left_over": [name for name, _ in made if name.endswith("_new")]}, sys.stdout)


def serves():
    def get(path):
        with urllib.request.urlopen("http://127.0.0.1:8098" + path, timeout=20) as r:
            return r.read()
    expect("recipes", len(json.loads(get("/api/recipes"))["recipes"]), RECIPES)
    days = [d for d in json.loads(get("/api/plan"))["days"] if d["suggestions"]]
    expect("a planned day", bool(days), True)
    for day in days:                 # who voted what – a name alone proves nothing: Anna is the author, too
        print("planned:", day["date"], day["suggestions"][0]["title"])
        expect("votes on " + day["date"], sorted((v["who"], v["value"]) for v in day["suggestions"][0]["votes"]), [("Anna", "yes"), ("Ben", "no")])
    expect("steps", len(json.loads(get("/api/recipe/77"))["steps"]), 5)
    with open("/data/images/77.jpg", "rb") as f:
        expect("picture", get("/api/image/77.jpg"), f.read())


def compare(before, after, built_again):
    with open(before, encoding="utf-8") as f, open(after, encoding="utf-8") as g:
        a, b = json.load(f), json.load(g)
    expect("integrity", b["whole"], "ok")
    expect("left over", b["left_over"], [])
    expect("recipe table built again", (a["built_again"], b["built_again"]), (False, built_again))
    expect("recipes at the start", len(a["tables"]["recipes"]), RECIPES)
    for table, rows in a["tables"].items():
        lost = [r for r in rows if r not in b["tables"][table]]
        more = [r for r in b["tables"][table] if r not in rows]
        expect(table + ", lost and new rows", (lost[:2], more[:2]), ([], []))
    expect("pictures", b["pictures"], a["pictures"])
    print("the same:", {t: len(rows) for t, rows in b["tables"].items()}, "pictures:", len(b["pictures"]), "version of the database:", b["version"])


def stuck(before, now):
    compare(before, now, False)
    with open(now, encoding="utf-8") as f:
        expect("version of the database", json.load(f)["version"], 2)


def same(before, after):
    compare(before, after, True)
    with open(after, encoding="utf-8") as f:      # the app starts without it, so only this shows that it went wrong
        expect("tables that use a number again", json.load(f)["used_again"], [])


MODES: dict[str, Callable[..., Any]] = {"seed": seed, "dump": dump, "serves": serves, "stuck": stuck, "same": same}

if __name__ == "__main__":
    MODES[sys.argv[1]](*sys.argv[2:])
