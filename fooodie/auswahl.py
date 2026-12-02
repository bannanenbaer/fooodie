"""Rezepte einstufen: Art (Mittagsgericht, Kuchen/Dessert …), Aufwand und Kosten – damit der KI-Plan passend wählt.

Erst eine schnelle Schätzung nach Regeln (Titel, Zeit, teure Zutaten), danach im Hintergrund die KI (genauer).
Von Hand gesetzte Werte (einstufung='hand') überschreibt niemand.
"""
import re
import threading
import time
import traceback

import ki
import speicher as db
from i18n import _

ARTEN = {"haupt": 'Main dish', "suess": 'Cake/dessert', "beilage": 'Side/dip/bread',
         "fruehstueck": 'Breakfast', "snack": "Snack/Fingerfood", "sonstiges": "Sonstiges"}
AUFWAND = {"einfach": "einfach", "mittel": "mittel", "aufwendig": "aufwendig"}
KOSTEN = {"guenstig": 'cheap', "mittel": "mittel", "teuer": "teuer"}
STUFE = {"einfach": 0, "guenstig": 0, "mittel": 1, "aufwendig": 2, "teuer": 2, "egal": 9}

# herzhafte „…kuchen“ und süße Hauptgerichte bleiben Mittagessen
_KEIN_SUESS = r"(eier|pfann|flamm|zwiebel|kartoffel|reibe|fleisch|quiche|gemüse|lauch)kuchen"
_SUESS = re.compile(r"(kuchen|torte|brownie|muffin|cupcake|cookie|keks|plätzchen|tiramisu|mousse|pudding|dessert|"
                    r"nachtisch|\beis\b|crumble|mutzen|krapfen|berliner|waffel|kompott|panna cotta|cheesecake|"
                    r"parfait|zimtschnecke|strudel|rohrnudel|dampfnudel|creme brûlée|blaubeersuppe|grütze)", re.I)
_BEILAGE = re.compile(r"(\bdip\b|-dip\b|brot\b|brötchen|baguette|naan|chips|pesto|dressing|aufstrich|"
                      r"marmelade|^\S*(soße|sauce)$)", re.I)
_SNACK = re.compile(r"(fingerfood|snack|pizzaschnecke|pizza donut|quarkbällchen)", re.I)
_FRUEH = re.compile(r"(haferbrei|porridge|müsli|frühstück|french.toast|overnight oats)", re.I)
_TEUER = re.compile(r"(rinderfilet|filetspitzen|roastbeef|entrec|steak|rinderbraten|ochsen|kalb|lamm|hirsch|reh|"
                    r"wild|ente|gans|garnele|scampi|shrimp|jakobsmuschel|hummer|trüffel|pfifferling|steinpilz|"
                    r"portwein|rouladen|sauerbraten|saltimbocca|parmaschinken|serrano|pinienkern)", re.I)
_FLEISCH = re.compile(r"(fleisch|hack|hähnchen|huhn|hühner|pute|schwein|rind|speck|schinken|wurst|würst|"
                      r"lachs|fisch|thunfisch|kassler|gyros|chicken|beef|pork)", re.I)
_SUESS_HAUPT = re.compile(r"(pfannkuchen|eierkuchen|milchreis|kaiserschmarrn|grießbrei|germknödel)", re.I)
_HERZHAFT_HAUPT = re.compile(r"(burger|sandwich|wrap|currywurst|nugget|fried chicken|schnitzel|hot.?dog|döner|gyros)", re.I)
_lauf = threading.Event()


def plausibel(art, r):
    """KI-Urteil zur Art prüfen (die kleine KI irrt sich gern): offensichtlich Falsches durch die Regel ersetzen."""
    titel, zut = r.get("titel") or "", " ".join(r.get("zutaten") or [])
    regel = schaetzen(r)["art"]
    if _SUESS_HAUPT.search(titel) and regel == "haupt":
        return "haupt"                                   # süße Hauptgerichte sind Mittagessen
    if art in ("suess", "snack", "beilage", "fruehstueck") and _HERZHAFT_HAUPT.search(titel) and regel == "haupt"             and _FLEISCH.search(titel + " " + zut):
        return "haupt"                                   # Burger, Sandwich, Nuggets … mit Fleisch: Mittagessen
    if art == "suess" and regel != "suess" and (_FLEISCH.search(titel + " " + zut) or "zucker" not in zut.lower()):
        return regel                                     # „Dessert“ mit Fleisch oder ohne Zucker: nein
    return art


def schaetzen(r):
    """Regel-Schätzung -> {art, aufwand, kosten}."""
    titel = (r.get("titel") or "").strip()
    zut = " ".join(r.get("zutaten") or [])
    if re.fullmatch(r"reste.*", titel, re.I):
        art = "sonstiges"
    elif _FRUEH.search(titel):
        art = "fruehstueck"
    elif _SNACK.search(titel):
        art = "snack"
    elif _SUESS.search(titel) and not re.search(_KEIN_SUESS, titel, re.I) and not _FLEISCH.search(titel):
        art = "suess"
    elif _BEILAGE.search(titel) and not _FLEISCH.search(titel):
        art = "beilage"
    else:
        art = "haupt"
    m, schritte = r.get("minuten"), len(r.get("schritte") or [])
    if m:
        aufwand = "einfach" if m <= 40 else ("mittel" if m <= 75 else "aufwendig")
    else:
        aufwand = "mittel"
    if schritte > 12 and aufwand == "einfach":
        aufwand = "mittel"
    if _TEUER.search(titel + " " + zut):
        kosten = "teuer"
    elif not _FLEISCH.search(titel + " " + zut):
        kosten = "guenstig"
    else:
        kosten = "mittel"
    return {"art": art, "aufwand": aufwand, "kosten": kosten}


def von(r):
    """Einstufung eines Rezepts (aus der Datenbank, sonst geschätzt)."""
    if r.get("art") and r.get("aufwand") and r.get("kosten"):
        return {"art": r["art"], "aufwand": r["aufwand"], "kosten": r["kosten"]}
    return schaetzen(r)


def speichern(rid, werte, quelle):
    w = {k: v for k, v in (werte or {}).items() if v in {"art": ARTEN, "aufwand": AUFWAND, "kosten": KOSTEN}.get(k, ())}
    if not w:
        return
    db.tu("UPDATE rezepte SET " + ",".join(k + "=?" for k in w) + ", einstufung=? WHERE id=?", *w.values(), quelle, rid)


def von_hand(rid, werte):
    if not db.eins("SELECT 1 FROM rezepte WHERE id=?", rid):
        raise ValueError(_('Recipe does not exist.'))
    speichern(rid, werte, "hand")
    r = db.eins("SELECT art, aufwand, kosten FROM rezepte WHERE id=?", rid)
    voll = dict(schaetzen(db.rezept(rid)), **{k: v for k, v in r.items() if v})
    speichern(rid, voll, "hand")
    return voll


def nachpruefen():
    """Schon von der KI Eingestuftes noch einmal auf Plausibilität prüfen (z. B. nach besseren Regeln)."""
    n = 0
    for x in db.alle("SELECT id, art FROM rezepte WHERE einstufung='ki'"):
        neu = plausibel(x["art"], db.rezept(x["id"]))
        if neu != x["art"]:
            db.tu("UPDATE rezepte SET art=? WHERE id=?", neu, x["id"])
            n += 1
    return n


def regeln_nachholen():
    """Alles ohne Einstufung sofort schätzen (schnell) – die KI verfeinert danach."""
    for r in db.alle("SELECT id FROM rezepte WHERE einstufung IS NULL"):
        speichern(r["id"], schaetzen(db.rezept(r["id"])), "regel")


PROMPT = 'Classify these recipes for a family (3 people, main meal). For each recipe:\n- art: "haupt" = main dish (also soup, stew, bake, filling salad, burger, sweet main dishes such as pancakes, rice pudding, Kaiserschmarrn),\n  "suess" = cake, pastry, dessert; "beilage" = side dish, bread, dip, sauce, basic recipe; "fruehstueck" = breakfast; "snack" = finger food/party; "sonstiges" = other\n- aufwand: "einfach" (under 40 minutes, few steps, everyday), "mittel", "aufwendig" (braising/roasting over 1.5 h, yeast dough, many components)\n- kosten: "guenstig", "mittel", "teuer" (beef roast, steak, fillet, veal, lamb, game, duck, seafood, expensive mushrooms)\nAnswer only as JSON: {"rezepte": [{"id": 1, "art": "...", "aufwand": "...", "kosten": "..."}]}\n\nRecipes:\n%s'


def ki_einstufen(rids):
    zeilen = []
    for rid in rids:
        r = db.rezept(rid)
        if r:
            zut = ", ".join(z[:40] for z in (r["zutaten"] or [])[:12])
            zeilen.append(_('- id %d: %s | %s min | %d steps | ingredients: %s') % (
                rid, r["titel"], r.get("minuten") or "?", len(r.get("schritte") or []), zut))
    antwort, _x = ki.frage_json(PROMPT % "\n".join(zeilen))
    n = 0
    for e in (antwort or {}).get("rezepte") or []:
        try:
            rid = int(e.get("id"))
        except (TypeError, ValueError):
            continue
        alt = db.eins("SELECT einstufung FROM rezepte WHERE id=?", rid)
        if rid in rids and alt and alt["einstufung"] != "hand":
            w = {k: str(e.get(k) or "").strip().lower() for k in ("art", "aufwand", "kosten")}
            if w["art"]:
                w["art"] = plausibel(w["art"], db.rezept(rid))
            speichern(rid, w, "ki")
            n += 1
    return n


def anstossen():
    _lauf.set()


def hintergrund():
    """Läuft in einem eigenen Faden: neue Rezepte schätzen, dann nach und nach von der KI einstufen lassen."""
    time.sleep(60)
    while True:
        try:
            regeln_nachholen()
            offen = [r["id"] for r in db.alle("SELECT id FROM rezepte WHERE einstufung='regel' ORDER BY id")]
            fehler = 0
            for i in range(0, len(offen), 8):
                try:
                    ki_einstufen(offen[i:i + 8])
                except Exception:  # noqa: BLE001 – KI weg: später noch mal
                    traceback.print_exc()
                    fehler += 1
                    if fehler >= 2:
                        break
                time.sleep(5)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        _lauf.wait(6 * 3600)
        _lauf.clear()
