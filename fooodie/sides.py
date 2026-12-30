# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Ready side dishes (rice, potatoes, salad …) offered when a side is added – changeable in the settings.

The plan stores only the name of a side (courses.text). Its emoji and the amount to buy are looked up here by that name:
a side renamed or deleted later stays in the plan as plain text.
"""
import hashlib
import json
import re
from typing import Any

import allergens
import db
import i18n
import ingredients
import recipe_print
from i18n import _

SIDES_MAX = 30
NAME_MAX, EMOJI_MAX, AMOUNT_MAX = 40, 8, 20
_KEY = ("_system", "sides")
LANGUAGES = ("en", "de", "es", "fr", "it", "nl")
# emoji, amount per person, the name in each of LANGUAGES
DEFAULT = (
    ("🍚", "75 g", ("Rice", "Reis", "Arroz", "Riz", "Riso", "Rijst")),
    ("🍝", "100 g", ("Pasta", "Nudeln", "Pasta", "Pâtes", "Pasta", "Pasta")),
    ("🥔", "250 g", ("Potatoes", "Kartoffeln", "Patatas", "Pommes de terre", "Patate", "Aardappelen")),
    ("🥣", "", ("Mashed potatoes", "Kartoffelpüree", "Puré de patatas", "Purée de pommes de terre", "Purè di patate",
                "Aardappelpuree")),
    ("🍟", "200 g", ("Fries", "Pommes", "Patatas fritas", "Frites", "Patatine fritte", "Friet")),
    ("🥖", "", ("Bread", "Brot", "Pan", "Pain", "Pane", "Brood")),
    ("🥗", "", ("Salad", "Salat", "Ensalada", "Salade", "Insalata", "Salade")),
    ("🥦", "200 g", ("Vegetables", "Gemüse", "Verduras", "Légumes", "Verdure", "Groente")),
)


def _defaults(language: str) -> list[dict[str, str]]:
    i = LANGUAGES.index(language) if language in LANGUAGES else 0
    return [{"emoji": emoji, "name": names[i], "amount": amount} for emoji, amount, names in DEFAULT]


def _saved() -> list[dict[str, str]] | None:
    r = db.one("SELECT value FROM remembered WHERE who=? AND name=?", *_KEY)
    return json.loads(r["value"]) if r else None


def _listing(language: str) -> dict[str, Any]:
    saved = _saved()
    items = _defaults(language) if saved is None else saved
    return {"sides": items, "revision": hashlib.sha256(json.dumps(items).encode()).hexdigest()[:16]}


def listing() -> dict[str, Any]:
    """The sides in their order, with the revision an editor sends back when it saves."""
    return _listing(i18n.default())


def save(entries: Any, revision: str | None) -> dict[str, Any]:
    """Save the whole list. Changed since the editor read it (another admin): nothing is saved, and the list as it is
    now comes back with “conflict”."""
    language = i18n.default()       # may ask Home Assistant: before the transaction
    with db.transaction():
        now = _listing(language)
        if revision != now["revision"]:
            return dict(now, conflict=True)
        db.run("INSERT OR REPLACE INTO remembered VALUES (?,?,?)", *_KEY,
               json.dumps(_checked(entries), ensure_ascii=False))
        return _listing(language)


def _text(entry: dict[str, Any], key: str, longest: int) -> str:
    return re.sub(r"\s+", " ", str(entry.get(key) or "")).strip()[:longest].strip()


def _checked(entries: Any) -> list[dict[str, str]]:
    if not isinstance(entries, list) or len(entries) > SIDES_MAX:
        raise ValueError(_("At most %d ready side dishes.") % SIDES_MAX)
    clean: list[dict[str, str]] = []
    for e in entries:
        if not isinstance(e, dict) or not _text(e, "name", NAME_MAX):
            raise ValueError(_("Every side dish needs a name."))
        name, amount = _text(e, "name", NAME_MAX), _text(e, "amount", AMOUNT_MAX)
        if any(name.casefold() == x["name"].casefold() for x in clean):
            raise ValueError(_("“%s” appears twice.") % name)
        if amount and recipe_print.scale(amount, 2) == amount:      # nothing to multiply by the number of people
            raise ValueError(_("The amount of “%s” must start with a number, e.g. 75 g.") % name)
        if amount and len(ingredients.split(name)) > 1:             # the list would drop the amount
            raise ValueError(_("“%s” names several foods: leave out the amount, or make one side dish of each.") % name)
        clean.append({"emoji": _text(e, "emoji", EMOJI_MAX), "name": name, "amount": amount})
    return clean


def find(name: str) -> dict[str, str] | None:
    """The ready side of this name. While nobody has changed the list: in any language, as the plan may be older than
    the language set now."""
    saved = _saved()
    items = [x for language in LANGUAGES for x in _defaults(language)] if saved is None else saved
    return next((x for x in items if x["name"].casefold() == name.casefold()), None)


# mash that does not say of what, also with a word for homemade
_MASH = re.compile(r"(?:(?:selbstgemachte[rs]?|hausgemachte[rs]?|homemade) )?(?:puree|pure|purea|mash|mashed|stampf"
                   r"|mash potato(?:es)?)"
                   r"(?: (?:selbstgemacht|selbst gemacht|hausgemacht|homemade|maison|caser[oa]|fatt[oa] in casa"
                   r"|zelfgemaakt))?")


def in_full(name: str) -> str:
    """The name of a course for the allergy check: “Püree” alone is mashed potatoes, with milk
    (“Tomatenpüree” is not)."""
    return "%s (%s)" % (name, "Kartoffelpüree") if _MASH.fullmatch(allergens.fold(name)) else name


def amount_varies(name: str) -> bool:
    """Whether another amount may have been bought for this side than to_buy says now: the servings or the list of the
    settings may have changed since. Not if its own text says how much (“150 g Reis”)."""
    side, parts = find(name), ingredients.split(name)
    return bool(side and side["amount"]) or any(x["amount"] is None for x in parts)


def to_buy(name: str, persons: int) -> str:
    """The shopping line of a side: its amount for this many people, or only its name."""
    side = find(name)
    return "%s %s" % (recipe_print.to_buy(side["amount"], persons), name) if side and side["amount"] else name
