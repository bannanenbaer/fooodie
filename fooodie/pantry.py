# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Pantry shelf: check in products by barcode (with expiry date), use them up, minimum stock, expiring soon.

Amounts in stock are in base units (g, ml or stk), assigned to an ingredient from the catalogue
(“Weihenstephan H-Milch 3,5 %” -> milch), so that recipes, shopping list and plan can compute with them.
Product data come from Open Food Facts (only the barcode is queried) and are remembered.
"""
import datetime as dt
import functools
import http.client
import json
import re
import time
import urllib.request
from typing import Any

import brands
import i18n
import plan
import db as db
import ingredients
import ingredients_world
from i18n import _

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
  ean TEXT PRIMARY KEY, name TEXT, brand TEXT, ingredient TEXT, amount REAL, unit TEXT, shelf_life_days INTEGER, ts REAL
);
CREATE TABLE IF NOT EXISTS stock (
  id INTEGER PRIMARY KEY, ingredient TEXT NOT NULL, ean TEXT, name TEXT, amount REAL, unit TEXT, expiry TEXT, ts REAL, who TEXT
);
CREATE TABLE IF NOT EXISTS min_stock (ingredient TEXT PRIMARY KEY, amount REAL, unit TEXT);
CREATE TABLE IF NOT EXISTS cooked (date TEXT PRIMARY KEY, recipe_id INTEGER, ts REAL);
"""
SHELF_LIFE = {"Obst & Gemüse": 6, "Brot & Backwaren": 4, "Kühlregal": 10, "Fleisch & Fisch": 3, "Nudeln, Reis & Konserven": 365,
           "Backen & Gewürze": 365, "Getränke": 180, "Tiefkühl": 180, "Drogerie & Haushalt": 730, "Sonstiges": 30}
SOON_DAYS = 3
TEXT_MAX = 400           # characters of a name or line that are read, as ingredients.split
EAN_MAX = 20             # digits of a code that are kept; a real one has 8 to 14
ANSWER_MAX = 1024 * 1024 # bytes of an Open Food Facts answer – a longer one is none
OFF = ("https://world.openfoodfacts.org/api/v2/product/%s.json"
       "?fields=product_name,product_name_de,brands,quantity,product_quantity,product_quantity_unit,categories_tags")


def setup():
    db.con().executescript(SCHEMA)
    _one_form()
    _plain_keys()


# “paprika” as a spice in the other languages' lists: in the pantry it is “paprikapulver”, as recipes are deducted
_SPICE_NAMES = ({"ground paprika", "sweet paprika", "hot paprika", "paprika powder"}
                | {str(v).lower() for v in ingredients_world.PAPRIKA_SPICE.values()}) - {"paprika", "paprikapulver"}


def _one_form():
    """Names stored as a word of their own until 0.9.3.5 (“äpfel” beside “apfel”, “loaves” beside “bread”) follow the one
    name the shopping list reads now – once, else a mark “always at home” or a held-back bread would not be found."""
    tables = (("stock", "ingredient"), ("products", "ingredient"), ("scan_recent", "ingredient"), ("min_stock", "ingredient"),
              ("bought", "name"), ("fresh_later", "name"), ("left_out", "name"), ("pantry", "name"))
    with db.transaction():
        for table, column in tables:
            for r in db.rows("SELECT DISTINCT %s AS name FROM %s WHERE %s IS NOT NULL" % (column, table, column)):
                new = ingredients.renamed(r["name"])
                if new == r["name"]:
                    continue
                if table == "pantry":            # marks under both names are kept together
                    db.run("""UPDATE pantry SET staple=MAX(COALESCE(staple,(SELECT staple FROM pantry WHERE name=?1)),
                              COALESCE((SELECT staple FROM pantry WHERE name=?1),staple)),
                              used_up=MAX(COALESCE(used_up,0),COALESCE((SELECT used_up FROM pantry WHERE name=?1),0)) WHERE name=?2""",
                           r["name"], new)
                if table == "bought":            # of two purchases the one that covers more days stays (a mark without an amount longest)
                    db.run("""DELETE FROM bought WHERE name=?1 AND (COALESCE(until,''),amount IS NULL) <
                              (SELECT COALESCE(until,''),amount IS NULL FROM bought WHERE name=?2)""", new, r["name"])
                # one already there under the new name stays; the old one goes then
                db.run("UPDATE OR IGNORE %s SET %s=? WHERE %s=?" % (table, column, column), new, r["name"])
                db.run("DELETE FROM %s WHERE %s=?" % (table, column), r["name"])


def _plain_keys():
    """Stock and minimum stock under the name without a brand (“nutella” -> “nuss-nougat-creme”), as recipes are deducted
    since 0.9.3.2 – once for entries from before; nothing to do afterwards."""
    for table in ("stock", "products", "min_stock"):
        for r in db.rows("SELECT DISTINCT ingredient FROM %s WHERE ingredient IS NOT NULL" % table):
            spice = r["ingredient"].lower() in _SPICE_NAMES     # the spice as an English, Spanish … list kept it
            if not spice and brands.canonical(brands.plain(r["ingredient"], "de")).lower() == r["ingredient"].lower():
                continue                     # no brand, no brand's product in another language: stays as it is (“mystery-gewürz”)
            new = "paprikapulver" if spice else _derive(r["ingredient"])
            if table == "min_stock":         # one minimum per ingredient: one already under the new name is kept
                db.run("UPDATE OR IGNORE min_stock SET ingredient=? WHERE ingredient=?", new, r["ingredient"])
                db.run("DELETE FROM min_stock WHERE ingredient=?", r["ingredient"])
            else:
                db.run("UPDATE %s SET ingredient=? WHERE ingredient=?" % table, new, r["ingredient"])
    # “always at home” marks (shopping list) are kept under the name the shopping list reads: the brand goes there too
    for r in db.rows("SELECT * FROM pantry"):
        n = ingredients.split(r["name"])
        new = n[0]["name"] if n else r["name"]
        if brands.plain(r["name"], "de") == r["name"] or new == r["name"]:
            continue                      # no brand in it (or the same name anyway): nothing to do
        there = db.one("SELECT * FROM pantry WHERE name=?", new)
        if there:                         # one mark under each name: kept together (nothing switched off by it)
            staple = None if there["staple"] is None and r["staple"] is None else max(there["staple"] or 0, r["staple"] or 0)
            db.run("UPDATE pantry SET staple=?, used_up=? WHERE name=?", staple, max(there["used_up"] or 0, r["used_up"] or 0), new)
            db.run("DELETE FROM pantry WHERE name=?", r["name"])
        else:
            db.run("UPDATE pantry SET name=? WHERE name=?", new, r["name"])


def _today():
    return plan.today()


def key(name):
    """An ingredient name as the pantry keeps it – exactly as a recipe line is deducted (deduct): without a brand, the
    same in every language (a brand's product gets its German name, as catalogue keys), the catalogue's key where it
    knows the ingredient (“Philadelphia natur” -> “frischkäse”), otherwise the name in lower case."""
    low = str(name or "").strip()[:TEXT_MAX].lower()
    if low and db.one("SELECT 1 FROM stock WHERE ingredient=? UNION SELECT 1 FROM min_stock WHERE ingredient=?", low, low):
        return low                   # a name the pantry already keeps (e.g. from the overview) is used as it is
    return _derive(name)


def _parts(text):
    """A text read for pantry names: German, brand-free, and always as with an amount – a recipe line with one and a
    name without (“Chili Bohnen”) then give the same name (“chili-bohnen”). Only the names count, not the amount."""
    with i18n.temporarily("de"):     # pantry names in German whatever the request's language
        line = brands.canonical(brands.plain(str(text or "").strip()[:TEXT_MAX], "de")).strip()
        t = ingredients.split(line) if line else []
        if t and t[0]["amount"] is None and ":" not in line:     # no amount found (“Mystery: 40 g”, “circa 2 Eier” have one)
            t = ingredients.split("1 " + line)
        return line, t


def _derive(name):
    """The pantry name worked out from a text (see key) – without looking at what is kept already."""
    line, t = _parts(name)
    new = t[0]["name"] if t else line.lower()
    return "paprikapulver" if new in _SPICE_NAMES else new     # “Ground Paprika” checked in: the spice


def ingredient_by(text):
    return key(text)


@functools.lru_cache(maxsize=2048)
def _package_section(name: str, ingredient: str) -> str | None:
    """Where a package stands: “TK-Himbeeren” with the frozen products, although the pantry keeps them as raspberries.
    None: its name does not say the ingredient."""
    with i18n.temporarily("de"):     # as the pantry's names, whatever the request's language
        line = next((z for z in ingredients.split(name) if z["name"] == ingredient), None)
        return ingredients.line_section(line) if line else None


def _amount_off(text):
    """“500 g”, “1,5 l”, “6 x 0,33 l” -> (amount, unit) in g/ml/stk."""
    t = str(text or "").lower().replace(",", ".")[:60]            # Open Food Facts sometimes delivers very long values
    m = re.search(r"(\d+)\s*x\s*(\d+(?:\.\d+)?)\s*(kg|g|ml|cl|l)\b", t)
    factor = 1.0
    if m:
        factor, t = float(m.group(1)), "%s %s" % (m.group(2), m.group(3))
    m = re.search(r"(\d+(?:\.\d+)?)\s*(kg|g|ml|cl|l)\b", t)
    if not m:
        return 1.0, "stk"
    number, e = float(m.group(1)) * factor, m.group(2)
    return {"kg": (number * 1000, "g"), "g": (number, "g"), "l": (number * 1000, "ml"), "cl": (number * 10, "ml"), "ml": (number, "ml")}[e]


def product(ean, turn=None):
    """Known product or suggestion from Open Food Facts. -> dict with name, ingredient, amount, unit, shelf_life_days.
    turn(ask): asks Open Food Facts when there is a slot for it – a product known already needs none."""
    ean = re.sub(r"\D", "", str(ean or ""))
    if not 8 <= len(ean) <= EAN_MAX:
        raise plan.Error(_('Not a valid barcode.'))
    p = db.one("SELECT * FROM products WHERE ean=?", ean)
    if p and (p["name"] or p["ingredient"]):          # (kept without a name: the look-up failed or was busy then – asked again)
        p["known"] = True
        return p
    name, brand, amount, unit, source = "", "", 1.0, "stk", None

    def ask():
        req = urllib.request.Request(OFF % ean, headers={"User-Agent": _('fooodie/1.3 (Home Assistant app)')})
        with urllib.request.urlopen(req, timeout=12) as r:
            return r.read(ANSWER_MAX + 1)
    try:
        raw = turn(ask) if turn else ask()
        d = json.loads(raw.decode()) if len(raw) <= ANSWER_MAX else None
        if isinstance(d, dict) and d.get("status") == 1:
            # anyone can edit Open Food Facts: a field may come as a number or a list – taken as text, never a 500
            pr = d.get("product")
            pr = pr if isinstance(pr, dict) else {}
            name = str(pr.get("product_name_de") or pr.get("product_name") or "").strip()[:120]     # as check_in does
            brands = pr.get("brands") or ""
            brand = (",".join(map(str, brands)) if isinstance(brands, list) else str(brands)).split(",")[0].strip()[:80]
            if pr.get("product_quantity") and pr.get("product_quantity_unit") in ("g", "ml"):
                amount, unit = float(pr["product_quantity"]), pr["product_quantity_unit"]
            else:
                amount, unit = _amount_off(pr.get("quantity"))
            try:
                _amount_check(amount)
            except plan.Error:         # “inf”, “nan” or 1e400 from anyone's edit there: not cached, no Infinity in JSON (F35)
                amount, unit = 1.0, "stk"
            source = "openfoodfacts"
    # no network / odd answer (RecursionError: nested deeper than the parser goes): by hand
    except (OSError, ValueError, TypeError, AttributeError, RecursionError, http.client.HTTPException):
        pass
    ingredient = ingredient_by(name) if name else ""
    # “TK-Himbeeren” keep longer than fresh ones
    dept = _package_section(name, ingredient) or ingredients.section(ingredient) or ingredients.ELSE
    return {"ean": ean, "name": name, "brand": brand, "ingredient": ingredient, "amount": amount, "unit": unit,
            "shelf_life_days": SHELF_LIFE.get(dept, 30), "known": False, "source": source}


def check_in(d, who):
    """d: ean?, name, ingredient, amount, unit, expiry (YYYY-MM-DD), count. Remembers product and shelf life."""
    plan.check_who(who)
    name = str(d.get("name") or "").strip()[:120]
    ingredient = (key(d.get("ingredient")) or ingredient_by(name))[:80]
    if not ingredient:
        raise plan.Error(_('Please say what it is.'))
    amount, unit = _amount_check(d.get("amount") or 1), d.get("unit") or "stk"
    if unit not in ("g", "ml", "stk"):
        raise plan.Error(_('Unit must be g, ml or stk.'))
    expiry = d.get("expiry") or None
    if expiry:
        dt.date.fromisoformat(expiry)
    count = max(1, min(int(d.get("count") or 1), 24))
    ean = re.sub(r"\D", "", str(d.get("ean") or ""))[:EAN_MAX] or None
    for _x in range(count):
        db.run("INSERT INTO stock (ingredient, ean, name, amount, unit, expiry, ts, who) VALUES (?,?,?,?,?,?,?,?)",
              ingredient, ean, name or ingredient, amount, unit, expiry, time.time(), who)
    if ean:
        shelf_life = (dt.date.fromisoformat(expiry) - _today()).days if expiry else None
        old = db.one("SELECT shelf_life_days FROM products WHERE ean=?", ean)
        db.run("INSERT OR REPLACE INTO products (ean, name, brand, ingredient, amount, unit, shelf_life_days, ts) VALUES (?,?,?,?,?,?,?,?)",
              ean, name, str(d.get("brand") or "")[:80], ingredient, amount, unit,
              shelf_life if shelf_life and shelf_life > 0 else (old or {}).get("shelf_life_days"), time.time())
    return {"ingredient": ingredient, "count": count, "amount": amount, "unit": unit}


def use_up(who, stock_id=None, ean=None, ingredient=None, amount=None):
    """Take out one package (oldest first) or a partial amount. -> affected ingredient."""
    plan.check_who(who)
    if stock_id:
        rows = db.rows("SELECT * FROM stock WHERE id=?", int(stock_id))
    elif ean:
        code = re.sub(r"\D", "", str(ean))
        # (the whole code first: packages checked in before codes were cut)
        rows = db.rows("SELECT * FROM stock WHERE ean IN (?,?) ORDER BY ean<>?, COALESCE(expiry,'9999'), id",
                       code, code[:EAN_MAX], code)
    else:
        rows = db.rows("SELECT * FROM stock WHERE ingredient=? ORDER BY COALESCE(expiry,'9999'), id", key(ingredient))
    if not rows:
        raise plan.Error(_('None of it is in the pantry.'))
    r = rows[0]
    amount = _amount_check(amount) if amount not in (None, "") else None     # no -inf: Infinity breaks the JSON for everyone
    if amount is not None and amount < r["amount"]:      # an explicit 0 takes nothing out (as before 0.9.2)
        db.run("UPDATE stock SET amount=? WHERE id=?", r["amount"] - amount, r["id"])
    else:
        db.run("DELETE FROM stock WHERE id=?", r["id"])
    return r["ingredient"]


def deduct(ingredient_list):
    """Subtract recipe ingredients (texts) from the stock, oldest package first. Only matching units."""
    deducted = []
    spice = spice_paprika(ingredient_list)
    for text in ingredient_list:
        with i18n.temporarily("de"):     # names as the stock keeps them, in German (see key)
            parts = ingredients.split(brands.canonical(brands.plain(str(text)[:TEXT_MAX], "de")))
        for z in parts:
            z["name"] = _paprika(z["name"], text, spice)
            dim, value = ingredients.in_base(z)
            if dim is None or value is None:
                continue
            unit = "stk" if dim.startswith("stk") else dim
            rest = value
            for r in db.rows("SELECT * FROM stock WHERE ingredient=? AND unit=? ORDER BY COALESCE(expiry,'9999'), id", z["name"], unit):
                if rest <= 0:
                    break
                take = min(rest, r["amount"])
                if take >= r["amount"] - 1e-6:
                    db.run("DELETE FROM stock WHERE id=?", r["id"])
                else:
                    db.run("UPDATE stock SET amount=? WHERE id=?", r["amount"] - take, r["id"])
                rest -= take
            if rest < value:
                deducted.append(z["display"])
    return deducted


def cooked(date, who):
    """Mark the day as cooked and take its dish out of the stock – one step (Codex 4): pressing “Cooked” twice at once
    deducts once, the second is told the day is done; a failure on the way leaves the stock as it was. The minimum
    stock is checked by the caller afterwards, outside."""
    plan.check_who(who)
    # the language fixed before the lock: with “auto” finding it may ask Home Assistant – never under the lock
    with i18n.temporarily(i18n.language()), db.transaction():
        if db.one("SELECT 1 FROM cooked WHERE date=?", date):
            raise plan.Error(_('This day is already marked as cooked.'))
        rid = plan.winner_recipe(date)
        if not rid:
            raise plan.Error(_('No dish is fixed for this day.'))
        r = db.recipe(rid)
        away = deduct(r["ingredients"])
        db.run("INSERT INTO cooked VALUES (?,?,?)", date, rid, time.time())
    return {"deducted": away}


UNITS = ("g", "ml", "stk")       # the units stock and minimum stock are kept in


def per_unit():
    """ingredient -> {unit: amount} – only the same unit is added up (800 g and 3 packages stay apart)."""
    s: dict[str, dict[str, float]] = {}
    for r in db.rows("SELECT ingredient, unit, SUM(amount) m FROM stock GROUP BY ingredient, unit"):
        s.setdefault(r["ingredient"], {})[r["unit"]] = r["m"]
    return s


def sums(units=None, mins=None):
    """ingredient -> {amount, unit} for the display: in the unit of its minimum stock if it has one (so the display and
    the shopping list compare the same – Codex 17), else the unit with the largest amount."""
    units = per_unit() if units is None else units
    mins = {r["ingredient"]: r["unit"] for r in db.rows("SELECT * FROM min_stock")} if mins is None else mins
    s: dict[str, dict[str, Any]] = {}
    for name, by in units.items():
        want = mins.get(name)
        known = {u: a for u, a in by.items() if u in UNITS} or by          # an unknown unit (old data) never wins (Copilot)
        unit = want if want is not None and want in by else max(known, key=lambda u: known[u])
        s[name] = {"amount": by[unit], "unit": unit}
    return s


def low(units=None, mins=None):
    """Ingredients below minimum stock -> [{ingredient, missing, unit}]: what is there in the minimum's unit only."""
    units = per_unit() if units is None else units
    res = []
    for m in (db.rows("SELECT * FROM min_stock") if mins is None else mins):
        has = units.get(m["ingredient"], {}).get(m["unit"], 0)
        if has < m["amount"]:
            res.append({"ingredient": m["ingredient"], "missing": m["amount"] - has, "unit": m["unit"]})
    return res


def soon_expiring(days=SOON_DAYS):
    limit = (_today() + dt.timedelta(days=days)).isoformat()
    return db.rows("SELECT * FROM stock WHERE expiry IS NOT NULL AND expiry<=? ORDER BY expiry", limit)


def min_set(ingredient, amount, unit, who):
    plan.check_who(who)
    if unit not in (None, "", "g", "ml", "stk"):
        raise plan.Error(_('Unit must be g, ml or stk.'))
    if amount:
        _amount_check(amount)                  # a wrong amount is refused first
    ingredient = key(ingredient)[:80]          # the brand-free name, as stock is kept
    if not amount or _amount_check(amount) <= 0:
        db.run("DELETE FROM min_stock WHERE ingredient=?", ingredient)
    else:
        db.run("INSERT OR REPLACE INTO min_stock VALUES (?,?,?)", ingredient, _amount_check(amount), unit or "stk")


def _amount_check(x):
    """Finite number between 0 and 1 000 000 (no “inf”, no “nan”)."""
    import math
    try:
        m = float(x)
    except (TypeError, ValueError):
        raise plan.Error(_('Quantity must be a number.')) from None
    if not math.isfinite(m) or m < 0 or m > 1_000_000:
        raise plan.Error(_('Quantity must be between 0 and 1,000,000.'))
    return m


def overview():
    today = _today()
    m = {r["ingredient"]: r for r in db.rows("SELECT * FROM min_stock")}
    units = per_unit()
    s = sums(units, {k: r["unit"] for k, r in m.items()})
    lows = low(units, list(m.values()))   # read once: the tile and the list below agree
    short = {x["ingredient"] for x in lows}
    groups: dict[str, dict[str, Any]] = {}
    for r in db.rows("SELECT * FROM stock ORDER BY ingredient, COALESCE(expiry,'9999'), id"):
        g = groups.setdefault(r["ingredient"], {"ingredient": r["ingredient"],
                                                "display": ingredients.display(r["ingredient"] if ingredients.entry(r["ingredient"]) else None,
                                                                                r["ingredient"]),
                                            "packages": [], "section": ingredients.section(r["ingredient"]) or ingredients.ELSE})
        if r["expiry"]:
            r["days"] = (dt.date.fromisoformat(r["expiry"]) - today).days
        g["packages"].append(r)
    for z in m:
        groups.setdefault(z, {"ingredient": z, "display": ingredients.display(z if ingredients.entry(z) else None, z), "packages": [],
                               "section": ingredients.section(z) or ingredients.ELSE})
    row = {a: i for i, a in enumerate(ingredients.SECTIONS)}
    items = []
    for g in groups.values():
        stands = {_package_section(p["name"], g["ingredient"]) or g["section"] for p in g["packages"]}
        if len(stands) == 1:                         # different ones, as fresh and frozen, stand where the fresh ones do
            g["section"] = stands.pop()
        g["total"] = s.get(g["ingredient"])
        g["min"] = m.get(g["ingredient"])
        g["low"] = g["ingredient"] in short          # the same comparison as the shopping list (low())
        days = [p["days"] for p in g["packages"] if p.get("days") is not None]
        g["earliest"] = min(days) if days else None
        items.append(g)
    items.sort(key=lambda g: (row.get(g["section"], 99), g["display"].lower()))
    return {"pantry": items, "soon": [dict(r, days=(dt.date.fromisoformat(r["expiry"]) - today).days) for r in soon_expiring()],
            "low": lows, "cooked": [r["date"] for r in db.rows("SELECT date FROM cooked WHERE date>=?", (today - dt.timedelta(days=7)).isoformat())]}


def spice_paprika(lines):
    """In an English, Spanish, French or Italian recipe “paprika” is the spice (as on the shopping list), so the
    vegetable stays – the recipe's language by its lines; unsure: the shopping list's language."""
    return (brands.language_of(lines) or ingredients.list_language()) in ("en", "es", "fr", "it")


def _paprika(name, line, spice):
    if spice and name == "paprika" and not re.search(r"schote|bell|pepper|pimiento|poivron|peperon", str(line), re.I):
        return "paprikapulver"
    return name


def names(line, spice=False):
    """The pantry names in a recipe line – read as deduct() and key() read them (German, brand-free; spice: see
    spice_paprika), so a recipe matches the stock it would be deducted from."""
    return [_paprika(t["name"], line, spice) for t in _parts(line)[1]]


@functools.lru_cache(maxsize=2048)
def _recipe_names(stored, _language):
    """All pantry names of a recipe's stored ingredient list – read once per list and language, not on every look-up
    of every recipe (scan 2026-12-19 F36)."""
    lines = json.loads(stored or "[]")
    spice = spice_paprika(lines)
    return frozenset(n for z in lines for n in names(z, spice))


def recipes_for(ingredient):
    """Own recipes that use this ingredient (for “expires soon”)."""
    res = []
    for r in db.rows("SELECT id, title, image, ingredients FROM recipes WHERE status IN ('ok','without_source','takeover','import_error')"):
        if ingredient in _recipe_names(r["ingredients"], ingredients.list_language()):
            res.append({"id": r["id"], "title": r["title"], "image": r["image"]})
    return res
