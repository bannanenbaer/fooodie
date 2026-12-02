"""Ingredients the catalog does not understand (other languages, unusual units): the AI rewrites the line once into the
language the app calculates in (German for German, otherwise English), e.g. “2 oignons” -> “2 onions”,
“1 cucharada de aceite” -> “1 tbsp oil”. Remembered in the database, so each line costs one AI call at most.
"""
import time

import ki
import speicher as db
import zutaten
from i18n import _

MAX_PRO_RUNDE = 80
_cache = {}


def _ziel():
    return zutaten._kat()


def _fremd(x):
    """Erkannt, aber in einer anderen Sprache als die Liste (z. B. „2 oignons“ auf einer englischen Liste):
    die KI schreibt es in die Sprache der Liste um, damit gleiche Zutaten zusammenkommen. Deutsch/Englisch untereinander wie bisher."""
    if not x.get("bekannt"):
        return False
    e = zutaten.eintrag(x["name"]) or {}
    ziel = _ziel()
    if ziel in (e.get("spr") or {}):
        return False
    sp = zutaten._lang(e)
    return sp != ziel and not (sp in ("de", "en") and ziel in ("de", "en"))


def _unbekannt(zeile):
    teile = zutaten.zerlege(zeile)
    return any(not x.get("bekannt") and x.get("menge") is not None for x in teile) or any(_fremd(x) for x in teile) or (
        teile and all(not x.get("bekannt") for x in teile) and len(str(zeile)) > 2)


def vorbereiten(zeilen):
    """Unbekannte Zeilen einmal von der KI umschreiben lassen (gesammelt in einer Anfrage)."""
    ziel = _ziel()
    zeilen = [str(z).strip()[:200] for z in zeilen if str(z).strip() and not zutaten.ist_ueberschrift(z)]
    gemerkt = {r["roh"]: r["neu"] for r in db.alle("SELECT roh, neu FROM zutat_zeile WHERE sprache=?", ziel)}
    _cache.update({(k, ziel): v for k, v in gemerkt.items()})
    offen = sorted({str(z)[:200] for z in list(zeilen)[:2000] if z not in gemerkt and _unbekannt(z)})[:MAX_PRO_RUNDE]
    if not offen:
        return 0
    import zutaten_welt
    sprache = {"de": "German", "en": "English", **zutaten_welt.NAMEN}.get(ziel, "English")
    einheiten = {"de": "g, kg, ml, l, EL, TL, Stück, Dose, Packung, Bund, Zehe, Prise",
                 "es": "g, kg, ml, l, cucharada, cucharadita, unidad, lata, paquete, manojo, diente, pizca",
                 "fr": "g, kg, ml, l, c. à soupe, c. à café, pièce, boîte, paquet, botte, gousse, pincée",
                 "nl": "g, kg, ml, l, eetlepel, theelepel, stuk, blik, pak, bos, teentje, snufje",
                 "it": "g, kg, ml, l, cucchiaio, cucchiaino, pezzo, lattina, confezione, mazzetto, spicchio, pizzico"}.get(
                     ziel, "g, kg, ml, l, tbsp, tsp, cup, piece, can, pack, bunch, clove, pinch")
    prompt = ("Rewrite each recipe ingredient line in plain %s so a shopping list can add them up. Keep the amount, "
              "convert the unit to one of: %s. Use the usual product name in %s "
              "(e.g. “2 oignons” -> “2 onions”). Drop preparation notes. If a line is already fine, return it unchanged.\n"
              "Answer ONLY as a JSON object {\"original line\": \"rewritten line\"} with exactly the lines given.\nLines:\n%s"
              % (sprache, einheiten, sprache, "\n".join("- " + z for z in offen)))
    try:
        antwort, quelle = ki.frage_json(prompt, eilig=True)
    except Exception as e:  # noqa: BLE001 – ohne KI bleibt die Zeile, wie sie ist
        print(_("Ingredient lines via AI failed: %s") % e, flush=True)
        return 0
    n = 0
    for roh in offen:
        if not isinstance(antwort, dict):
            break
        neu = antwort.get(roh)
        if not (isinstance(neu, str) and 0 < len(neu.strip()) <= 200):
            neu = roh                      # die KI kennt es auch nicht: so lassen, nicht noch einmal fragen
        if True:
            db.tu("INSERT OR REPLACE INTO zutat_zeile (roh, sprache, neu, zeit) VALUES (?,?,?,?)", roh, ziel, neu.strip(), time.time())
            _cache[(roh, ziel)] = neu.strip()
            n += 1
    print(_("Ingredient lines via AI (%s): %d of %d") % (quelle, n, len(offen)), flush=True)
    anzahl = db.eins("SELECT COUNT(*) n FROM zutat_zeile")["n"]
    if anzahl > 20000:                 # nur die neuesten behalten
        db.tu("DELETE FROM zutat_zeile WHERE rowid IN (SELECT rowid FROM zutat_zeile ORDER BY zeit LIMIT ?)", anzahl - 20000)
    if len(_cache) > 25000:
        _cache.clear()
    return n


def zerlege(zeile):
    """Wie zutaten.zerlege, aber mit der von der KI umgeschriebenen Zeile (falls es eine gibt)."""
    neu = _cache.get((str(zeile).strip()[:200], _ziel()))
    if not neu:
        return zutaten.zerlege(zeile)
    erg = zutaten.zerlege(neu)
    for x in erg:
        x["original"] = str(zeile)
    return erg
