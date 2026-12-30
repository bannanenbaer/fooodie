# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Barcode scanner on the wall tablet: an empty package goes onto the shopping list and out of the pantry.

The flow: docs/how-it-works.md#barcode-scanner
"""
import re
import threading
import time

import ha
import shopping
import db as db
import pantry
import i18n
import ingredients
import translation
from i18n import _

LOCK_S = 10
UNKNOWN = 'Unknown item (EAN %s)'
_last_used: dict[str, float] = {}
_lock = threading.Lock()


def valid_code(code):
    c = re.sub(r"\D", "", str(code or ""))
    if len(c) not in (8, 12, 13, 14):
        raise ValueError(_('Not a valid barcode: %s') % code)
    return c


def duplicate(code, now=None):
    """True if the same code was scanned just now (otherwise remembers the scan)."""
    now = time.time() if now is None else now
    with _lock:
        old = _last_used.get(code)
        if old is not None and now - old < LOCK_S:
            return True
        _last_used[code] = now
        for k in [k for k, t in _last_used.items() if now - t > 300]:
            del _last_used[k]
        return False


def forget(code: str, scanned: float) -> None:
    """The scan of this moment failed: the next one of this code counts, however soon it comes. The mark of a newer
    scan stays."""
    with _lock:
        if _last_used.get(code) == scanned:
            del _last_used[code]


def detect(code, look_up=None):
    """-> {ean, name, brand, ingredient, text, known}  (text = what goes on the shopping list)"""
    ean = valid_code(code)
    p = db.one("SELECT * FROM products WHERE ean=?", ean)
    if not p or not (p.get("name") or p.get("ingredient")):
        try:
            p = (look_up or pantry.product)(ean)
        except OSError:            # without network: unknown
            p = {"ean": ean, "name": "", "brand": "", "ingredient": "", "amount": 1, "unit": "stk", "shelf_life_days": None}
        with db.transaction():
            meanwhile = db.one("SELECT * FROM products WHERE ean=?", ean)
            if meanwhile and (meanwhile.get("name") or meanwhile.get("ingredient")):
                p = meanwhile          # someone named it or checked it in while the look-up waited: that stays
            else:      # remember – also unknown ones (empty name), so that they show up in the app for naming later
                db.run("INSERT OR REPLACE INTO products (ean, name, brand, ingredient, amount, unit, shelf_life_days, ts) VALUES (?,?,?,?,?,?,?,?)",
                      ean, p.get("name") or "", p.get("brand") or "", p.get("ingredient") or "", p.get("amount") or 1,
                      p.get("unit") or "stk", p.get("shelf_life_days"), time.time())
    name, ingredient, text = _named(p)
    return {"ean": ean, "name": name, "brand": p.get("brand") or "", "ingredient": ingredient,
            "text": text or _(UNKNOWN) % ean, "known": bool(text)}


def _named(product):
    """-> name, ingredient and what goes on the shopping list (empty: the product has no name yet)"""
    # (cut: a name stored before it was cut when read)
    name = (product.get("name") or "").strip()[:120]
    ingredient = (product.get("ingredient") or "").strip().lower()
    if ingredient and ingredients.entry(ingredient):
        return name, ingredient, ingredients.display(ingredient, ingredient)
    return name, ingredient, name or ingredient[:1].upper() + ingredient[1:]


def text_of(ean):
    """What a product is called on the shopping list now, or “”."""
    return _named(db.one("SELECT * FROM products WHERE ean=?", ean) or {})[2]


def _names(texts):
    return {t["name"] for x in texts if not ha.too_long(x) for t in ingredients.split(x)}


def already_on_it(pending, text):
    return bool(_names([text]) & _names(pending)) or any(text.lower() == o.lower() for o in pending)


def new_list(pending, text):
    """Open entries + new text -> {items, already_on_it}. The same is not entered twice."""
    if already_on_it(pending, text):
        return {"items": None, "already_on_it": True}
    return {"items": shopping.compute(list(pending) + [text], days=0, remember=False)["items"], "already_on_it": False}


def off_pantry(ean, ingredient):
    """Take out one package (same barcode, otherwise same ingredient). -> name of the package or None."""
    rows = db.rows("SELECT * FROM stock WHERE ean=? ORDER BY COALESCE(expiry,'9999'), id", ean)
    if not rows and ingredient:
        rows = db.rows("SELECT * FROM stock WHERE ingredient=? ORDER BY COALESCE(expiry,'9999'), id", ingredient)
    if not rows:
        return None
    db.run("DELETE FROM stock WHERE id=?", rows[0]["id"])
    return rows[0]["name"] or rows[0]["ingredient"]


def unknown():
    return db.rows("SELECT ean, ts FROM products WHERE COALESCE(name,'')='' AND COALESCE(ingredient,'')='' ORDER BY ts DESC")


def set_name(ean, name):
    """Name an unknown code later. -> its text on the shopping list"""
    ean, name = valid_code(ean), str(name or "").strip()[:80]
    if len(name) < 2:
        raise ValueError("Bitte einen Namen angeben.")
    ingredient = pantry.ingredient_by(name)
    if db.one("SELECT 1 FROM products WHERE ean=?", ean):
        db.run("UPDATE products SET name=?, ingredient=?, ts=? WHERE ean=?", name, ingredient, time.time(), ean)
    else:
        db.run("INSERT INTO products (ean, name, brand, ingredient, amount, unit, shelf_life_days, ts) VALUES (?,?,?,?,?,?,?,?)",
              ean, name, "", ingredient, 1, "stk", None, time.time())
    return detect(ean)["text"]


def unnamed_on(pending, ean):
    """The entry of a product scanned before its name was known, or None. The scan may have been in another language."""
    texts = set()
    for code in ("en", "de", *translation.present()):
        with i18n.temporarily(code):
            texts.add(_(UNKNOWN).replace("%s", ean))           # an odd “%” in one language stops no scan
    return next((o for o in pending if o in texts), None)
