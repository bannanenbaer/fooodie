"""Ein Rezept auf Wunsch in eine andere Sprache übersetzen (KI).

Gespeichert wird hier nichts: die Karte trägt die Übersetzung in den Rezept-Editor ein, man sieht sie an und speichert selbst.
Mengen und Zahlen müssen dabei erhalten bleiben – sonst gilt die Antwort als unbrauchbar.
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
    """Jede Zahl der Vorlage steht auch in der Übersetzung (Mengen, Grad, Minuten)."""
    rest = _numbers(new)
    for z in _numbers(old):
        if z not in rest:
            return False
        rest.remove(z)
    return True


def verify(r, a):
    """-> Liste der Mängel einer KI-Antwort (leer = brauchbar)."""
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
        for x, y in zip(old, new):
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
    """-> {"titel", "zutaten", "schritte", "sprache"} in der Zielsprache, ohne zu speichern."""
    target = str(target or "").lower()
    if target not in LANGUAGES:
        raise Error(_("This language is not available."))
    if not (r.get("ingredients") or r.get("steps")):
        raise Error(_("The recipe has no ingredients or steps to translate."))
    question = question or (lambda p: ai.question_json(p, urgent=True)[0])
    for retry in (False, True):
        try:
            a = question(_prompt(r, target, retry))
        except Exception as e:  # noqa: BLE001
            raise Error(_("The AI could not translate the recipe: %s") % e)
        if not verify(r, a):
            return {"title": a["title"].strip(), "ingredients": [x.strip() for x in a["ingredients"]],
                    "steps": [x.strip() for x in a["steps"]], "language": target}
    raise Error(_("The AI translation changed quantities or left out lines – please try again."))
