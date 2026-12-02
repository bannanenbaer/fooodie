# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Ingredients the catalog does not understand (other languages, unusual units): the AI rewrites the line once into the
language the app calculates in (German for German, otherwise English), e.g. “2 oignons” -> “2 onions”,
“1 cucharada de aceite” -> “1 tbsp oil”. Remembered in the database, so each line costs one AI call at most.
"""
import time

import ai
import db as db
import ingredients
from i18n import _

MAX_PRO_ROUND = 80
_cache = {}


def _target():
    return ingredients._cat()


def _foreign(x):
    """Recognised, but in a language other than the list's (e.g. “2 oignons” on an English list):
    the AI rewrites it into the language of the list so that equal ingredients come together. German/English among each other as before."""
    if not x.get("known"):
        return False
    e = ingredients.entry(x["name"]) or {}
    target = _target()
    if target in (e.get("spr") or {}):
        return False
    sp = ingredients._long(e)
    return sp != target and not (sp in ("de", "en") and target in ("de", "en"))


def _unknown(line):
    parts = ingredients.split(line)
    return any(not x.get("known") and x.get("amount") is not None for x in parts) or any(_foreign(x) for x in parts) or (
        parts and all(not x.get("known") for x in parts) and len(str(line)) > 2)


def prepare(lines):
    """Let the AI rewrite unknown lines once (collected in one request)."""
    target = _target()
    lines = [str(z).strip()[:200] for z in lines if str(z).strip() and not ingredients.is_heading(z)]
    remembered = {r["raw"]: r["new"] for r in db.all("SELECT raw, new FROM ingredient_line_cache WHERE language=?", target)}
    _cache.update({(k, target): v for k, v in remembered.items()})
    pending = sorted({str(z)[:200] for z in list(lines)[:2000] if z not in remembered and _unknown(z)})[:MAX_PRO_ROUND]
    if not pending:
        return 0
    import ingredients_world
    language = {"de": "German", "en": "English", **ingredients_world.NAMES}.get(target, "English")
    units = {"de": "g, kg, ml, l, EL, TL, Stück, Dose, Packung, Bund, Zehe, Prise",
                 "es": "g, kg, ml, l, cucharada, cucharadita, unidad, lata, paquete, manojo, diente, pizca",
                 "fr": "g, kg, ml, l, c. à soupe, c. à café, pièce, boîte, paquet, botte, gousse, pincée",
                 "nl": "g, kg, ml, l, eetlepel, theelepel, stuk, blik, pak, bos, teentje, snufje",
                 "it": "g, kg, ml, l, cucchiaio, cucchiaino, pezzo, lattina, confezione, mazzetto, spicchio, pizzico"}.get(
                     target, "g, kg, ml, l, tbsp, tsp, cup, piece, can, pack, bunch, clove, pinch")
    prompt = ("Rewrite each recipe ingredient line in plain %s so a shopping list can add them up. Keep the amount, "
              "convert the unit to one of: %s. Use the usual product name in %s "
              "(e.g. “2 oignons” -> “2 onions”). Drop preparation notes. If a line is already fine, return it unchanged.\n"
              "Answer ONLY as a JSON object {\"original line\": \"rewritten line\"} with exactly the lines given.\nLines:\n%s"
              % (language, units, language, "\n".join("- " + z for z in pending)))
    try:
        answer, source = ai.question_json(prompt, urgent=True)
    except Exception as e:  # noqa: BLE001 – without AI the line stays as it is
        print(_("Ingredient lines via AI failed: %s") % e, flush=True)
        return 0
    n = 0
    for raw in pending:
        if not isinstance(answer, dict):
            break
        new = answer.get(raw)
        if not (isinstance(new, str) and 0 < len(new.strip()) <= 200):
            new = raw                      # the AI does not know it either: leave it, do not ask again
        if True:
            db.run("INSERT OR REPLACE INTO ingredient_line_cache (raw, language, new, ts) VALUES (?,?,?,?)", raw, target, new.strip(), time.time())
            _cache[(raw, target)] = new.strip()
            n += 1
    print(_("Ingredient lines via AI (%s): %d of %d") % (source, n, len(pending)), flush=True)
    count = db.one("SELECT COUNT(*) n FROM ingredient_line_cache")["n"]
    if count > 20000:                 # keep only the newest
        db.run("DELETE FROM ingredient_line_cache WHERE rowid IN (SELECT rowid FROM ingredient_line_cache ORDER BY ts LIMIT ?)", count - 20000)
    if len(_cache) > 25000:
        _cache.clear()
    return n


def split(line):
    """Like ingredients.split, but with the line rewritten by the AI (if there is one)."""
    new = _cache.get((str(line).strip()[:200], _target()))
    if not new:
        return ingredients.split(line)
    res = ingredients.split(new)
    for x in res:
        x["original"] = str(line)
    return res
