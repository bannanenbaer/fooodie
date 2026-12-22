# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Translate a recipe into another language on request (AI).

Nothing is saved here: the card puts the translation into the recipe editor, you look at it and save yourself.
Amounts and numbers must be kept – otherwise the answer counts as unusable.
"""
import json
import re

import ai
import translation
from i18n import _

LANGUAGES = dict(translation.NAMES, de="German", en="English")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")


class Error(Exception):
    pass


def _numbers(text):
    return [z.replace(",", ".") for z in _NUMBER.findall(str(text))]


def _fits(old, new):
    """Every number of the original is also in the translation (amounts, degrees, minutes)."""
    rest = _numbers(new)
    for z in _numbers(old):
        if z not in rest:
            return False
        rest.remove(z)
    return True


def verify(r, a):
    """-> list of defects of an AI answer (empty = usable)."""
    if not isinstance(a, dict):
        return ["form"]
    defects = []
    if not isinstance(a.get("title"), str) or not a["title"].strip():
        defects.append("title")
    for k in ("ingredients", "steps"):
        old, new = r.get(k) or [], a.get(k)
        if not isinstance(new, list) or len(new) != len(old) or not all(isinstance(x, str) and x.strip() for x in new):
            defects.append(k)
            continue
        for x, y in zip(old, new, strict=False):
            if not _fits(x, y) or str(x).startswith("##") != y.strip().startswith("##"):
                defects.append("%s: %s" % (k, x))
    return defects


def _prompt(r, target, retry):
    data = {"title": r.get("title") or "", "ingredients": r.get("ingredients") or [], "steps": r.get("steps") or []}
    return ("Translate this cooking recipe into %s for a family cooking at home. Natural, everyday cooking language.\n"
            "Rules: keep every quantity and number exactly (do not convert amounts or units of measure, only translate unit words into "
            "the usual %s abbreviation); keep the same number of ingredient lines and step lines in the same order; a line starting with "
            "“##” is a subheading – keep the “##” and translate the rest; a well-known dish name may stay as it is.\n%s"
            "Answer ONLY as JSON {\"title\": \"…\", \"ingredients\": [\"…\"], \"steps\": [\"…\"]}.\nRecipe:\n%s"
            % (LANGUAGES[target], LANGUAGES[target],
               "Your previous answer changed numbers or the number of lines – keep them exactly this time.\n" if retry else "",
               json.dumps(data, ensure_ascii=False, indent=0)))


def translate(r, target, question=None):
    """-> {"title", "ingredients", "steps", "language"} in the target language, without saving."""
    target = str(target or "").lower()
    if target not in LANGUAGES:
        raise Error(_("This language is not available."))
    if not (r.get("ingredients") or r.get("steps")):
        raise Error(_("The recipe has no ingredients or steps to translate."))

    def check(a):
        if wrong := verify(r, a):
            raise ai.Unusable(str(wrong))
    question = question or (lambda p: ai.question_json(p, urgent=True, check=check)[0])
    for retry in (False, True):
        try:
            a = question(_prompt(r, target, retry))
        except ai.Unusable:            # every AI answered wrongly: once more with a hint
            continue
        except RuntimeError as e:
            raise Error(_("The AI could not translate the recipe: %s") % e) from e
        if not verify(r, a):
            return {"title": a["title"].strip(), "ingredients": [x.strip() for x in a["ingredients"]],
                    "steps": [x.strip() for x in a["steps"]], "language": target}
    raise Error(_("The AI translation changed quantities or left out lines – please try again."))
