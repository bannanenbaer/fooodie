"""Ein Rezept auf Wunsch in eine andere Sprache übersetzen (KI).

Gespeichert wird hier nichts: die Karte trägt die Übersetzung in den Rezept-Editor ein, man sieht sie an und speichert selbst.
Mengen und Zahlen müssen dabei erhalten bleiben – sonst gilt die Antwort als unbrauchbar.
"""
import json
import re

import ki
import uebersetzung
from i18n import _

SPRACHEN = dict(uebersetzung.NAMEN, de="German", en="English")
_ZAHL = re.compile(r"\d+(?:[.,]\d+)?")


class Fehler(Exception):
    pass


def _zahlen(text):
    return [z.replace(",", ".") for z in _ZAHL.findall(str(text))]


def _passt(alt, neu):
    """Jede Zahl der Vorlage steht auch in der Übersetzung (Mengen, Grad, Minuten)."""
    rest = _zahlen(neu)
    for z in _zahlen(alt):
        if z not in rest:
            return False
        rest.remove(z)
    return True


def pruefe(r, a):
    """-> Liste der Mängel einer KI-Antwort (leer = brauchbar)."""
    if not isinstance(a, dict):
        return ["form"]
    maengel = []
    if not isinstance(a.get("titel"), str) or not a["titel"].strip():
        maengel.append("titel")
    for k in ("zutaten", "schritte"):
        alt, neu = r.get(k) or [], a.get(k)
        if not isinstance(neu, list) or len(neu) != len(alt) or not all(isinstance(x, str) and x.strip() for x in neu):
            maengel.append(k)
            continue
        for x, y in zip(alt, neu):
            if not _passt(x, y) or str(x).startswith("##") != y.strip().startswith("##"):
                maengel.append("%s: %s" % (k, x))
    return maengel


def _prompt(r, ziel, nochmal):
    daten = {"titel": r.get("titel") or "", "zutaten": r.get("zutaten") or [], "schritte": r.get("schritte") or []}
    return ("Translate this cooking recipe into %s for a family cooking at home. Natural, everyday cooking language.\n"
            "Rules: keep every quantity and number exactly (do not convert amounts or units of measure, only translate unit words into "
            "the usual %s abbreviation); keep the same number of ingredient lines and step lines in the same order; a line starting with "
            "“##” is a subheading – keep the “##” and translate the rest; a well-known dish name may stay as it is.\n%s"
            "Answer ONLY as JSON {\"titel\": \"…\", \"zutaten\": [\"…\"], \"schritte\": [\"…\"]}.\nRecipe:\n%s"
            % (SPRACHEN[ziel], SPRACHEN[ziel],
               "Your previous answer changed numbers or the number of lines – keep them exactly this time.\n" if nochmal else "",
               json.dumps(daten, ensure_ascii=False, indent=0)))


def uebersetzen(r, ziel, frage=None):
    """-> {"titel", "zutaten", "schritte", "sprache"} in der Zielsprache, ohne zu speichern."""
    ziel = str(ziel or "").lower()
    if ziel not in SPRACHEN:
        raise Fehler(_("This language is not available."))
    if not (r.get("zutaten") or r.get("schritte")):
        raise Fehler(_("The recipe has no ingredients or steps to translate."))
    frage = frage or (lambda p: ki.frage_json(p, eilig=True)[0])
    for nochmal in (False, True):
        try:
            a = frage(_prompt(r, ziel, nochmal))
        except Exception as e:  # noqa: BLE001
            raise Fehler(_("The AI could not translate the recipe: %s") % e)
        if not pruefe(r, a):
            return {"titel": a["titel"].strip(), "zutaten": [x.strip() for x in a["zutaten"]],
                    "schritte": [x.strip() for x in a["schritte"]], "sprache": ziel}
    raise Fehler(_("The AI translation changed quantities or left out lines – please try again."))
