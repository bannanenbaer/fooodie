# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Ingredients: split lines, add up equal ingredients, convert into amounts you can buy,
assign the supermarket section and recognise pantry items.

A line like "2 EL Zucker" becomes {"amount": 2, "unit": "EL", "name": "zucker"}.
The catalogue below knows typical ingredients with section, pantry flag, spoon weight and package size.
"""
import functools
import itertools
import os
import math
import re
import unicodedata
from collections.abc import Collection, Iterable
from fractions import Fraction
from typing import Any

import allergens
import brands
import ingredients_en as _en
import ingredients_world as _world
import runtime

SECTIONS = [
    "Obst & Gemüse", "Brot & Backwaren", "Kühlregal", "Fleisch & Fisch", "Nudeln, Reis & Konserven",
    "Backen & Gewürze", "Getränke", "Tiefkühl", "Drogerie & Haushalt", "Sonstiges",
]
OG, BREAD, CHILLED, MEAT, DRY, SPICE, GETR, TK, DRUGSTORE, ELSE = SECTIONS

# name: dict(a=section, w=more words, v=pantry, tbsp=grams per tablespoon (otherwise ml), st=grams per piece,
#            p=(package amount, base unit g/ml, package word), mz=plural, kind=meat/fish/kartoffel/nudeln/reis)
K: dict[str, dict[str, Any]] = {}


def _k(names, a, **x):
    names = names.split("|")
    K[names[0]] = dict(a=a, w=names, **x)


# fruit & vegetables
_k("zwiebel|zwiebeln|schalotte|schalotten|gemüsezwiebel", OG, st=80, mz="Zwiebeln")
_k("rote zwiebel|rote zwiebeln", OG, st=80, mz="rote Zwiebeln")
_k("frühlingszwiebel|frühlingszwiebeln|lauchzwiebel|lauchzwiebeln", OG, st=20, mz="Frühlingszwiebeln")
_k("knoblauch|knoblauchzehe|knoblauchzehen", OG, st=4, mz="Zehen Knoblauch", clove=True)
_k("kartoffel|kartoffeln|drillinge|süßkartoffel|süßkartoffeln", OG, st=100, mz="Kartoffeln", kind="kartoffel", weigh=True)
_k("karotte|karotten|möhre|möhren|mohrrübe", OG, st=80, mz="Karotten")
_k("tomate|tomaten|cocktailtomaten|kirschtomaten|cherrytomaten|rispentomaten", OG, st=80, mz="Tomaten")
_k("paprika|paprikaschote|paprikaschoten", OG, st=150, mz="Paprika", one=True)
_k("zucchini", OG, st=250, mz="Zucchini")
_k("aubergine|auberginen", OG, st=300, mz="Auberginen")
_k("gurke|gurken|salatgurke", OG, st=400, mz="Gurken")
_k("lauch|porree", OG, st=250, mz="Stangen Lauch")
_k("sellerie|staudensellerie|knollensellerie", OG)
_k("brokkoli|broccoli", OG, st=400, mz="Brokkoli")
_k("blumenkohl", OG, st=800, mz="Blumenkohl")
_k("weißkohl|spitzkohl|wirsing|rotkohl|kohl", OG, st=1000, mz="Weißkohl")
_k("champignons|champignon|pilze|egerlinge|steinpilze|pfifferlinge", OG)
_k("sauerkraut", DRY)
_k("gewürzgurken|gewürzgurke|essiggurken|essiggurke|saure gurken|cornichons|cornichon", DRY, one=True, st=1, mz="Gewürzgurken")
_k("spinat|blattspinat|babyspinat", OG)
_k("salat|kopfsalat|eisbergsalat|rucola|feldsalat", OG, st=1, mz="Salat")
_k("kürbis|hokkaido", OG, st=1000, mz="Kürbisse")
_k("ingwer", OG)
_k("chili|chilischote|chilischoten|peperoni", OG, st=10, mz="Chilischoten")
_k("zitrone|zitronen|zitronensaft", OG, st=1, mz="Zitronen")
_k("limette|limetten|limettensaft", OG, st=1, mz="Limetten")
_k("apfel|äpfel", OG, st=150, mz="Äpfel")
_k("banane|bananen", OG, st=120, mz="Bananen")
_k("avocado|avocados", OG, st=1, mz="Avocados")
_k("erdbeere|erdbeeren", OG, one=True, weigh=True, in_cans=True, st=15, mz="Erdbeeren")
_k("himbeere|himbeeren", OG, one=True, weigh=True, in_cans=True, st=4, mz="Himbeeren")
_k("blaubeere|blaubeeren|heidelbeeren|heidelbeere", OG, one=True, weigh=True, in_cans=True, st=2, mz="Blaubeeren")
_k("brombeere|brombeeren", OG, one=True, weigh=True, in_cans=True, st=5, mz="Brombeeren")
_k("johannisbeere|johannisbeeren", OG, one=True, weigh=True, in_cans=True, st=1, mz="Johannisbeeren")
_k("stachelbeere|stachelbeeren", OG, one=True, weigh=True, in_cans=True, st=5, mz="Stachelbeeren")
_k("preiselbeere|preiselbeeren", OG, one=True, weigh=True, in_cans=True, st=1, mz="Preiselbeeren")
_k("holunderbeere|holunderbeeren", OG, one=True, weigh=True, in_cans=True, st=1, mz="Holunderbeeren")
_k("grüne bohnen|prinzessbohnen|buschbohnen|stangenbohnen|brechbohnen", OG, mz="grüne Bohnen",
   canned="dosenbohnen")
_k("petersilie|schnittlauch|basilikum|dill|koriander|minze|thymian frisch|rosmarin frisch|salbei|estragon|kerbel|"
   "zitronenmelisse|liebstöckel|bärlauch|kresse", OG, st=1, mz="Bund")
_k("radieschen", OG, st=1, mz="Bund Radieschen")
_k("mais", DRY, p=(285, "g", "Dose"), round=True)
# bread & bakery
_k("brot|brötchen|toast|toastbrot|baguette|fladenbrot|burger buns|burgerbrötchen|tortilla|tortillas|wraps", BREAD, st=1, mz="Brote")
# hot dog buns are long rolls of their own, not just any rolls (“4 Hot Dog Brötchen” was “Brötchen” on the list)
_k("hotdogbrötchen|hotdog-brötchen|hot dog brötchen|hot-dog-brötchen|hotdog brötchen|hot-dog brötchen|hot dog-brötchen", BREAD,
   one=True, st=1, mz="Hotdog-Brötchen")
_k("semmelbrösel|paniermehl", SPICE, tbsp=8)
# chilled
_k("milch|vollmilch", CHILLED, p=(1000, "ml", "Liter"), round=True)
_k("sahne|schlagsahne|kochsahne|schmand|crème fraîche|creme fraiche|saure sahne", CHILLED, p=(200, "ml", "Becher"), round=True)
_k("butter", CHILLED, tbsp=15, p=(250, "g", "Stück"), round=True)
_k("joghurt|naturjoghurt|griechischer joghurt", CHILLED, p=(500, "g", "Becher"), round=True)
_k("quark|magerquark|speisequark", CHILLED, p=(250, "g", "Becher"), round=True)
_k("frischkäse", CHILLED, p=(200, "g", "Packung"), round=True)
_k("ziegenfrischkäse|ziegenkäse|ziegenkäserolle", CHILLED, one=True, mz="Ziegenfrischkäse")    # its own product, not “Frischkäse”
_k("kräuterfrischkäse", CHILLED, p=(200, "g", "Packung"), round=True)
_k("yufkateig|yufka|filoteig|blätterteig|pizzateig|strudelteig|quicheteig|mürbeteig", CHILLED)
_k("ei|eier", CHILLED, st=1, mz="Eier")
_k("käse|gouda|emmentaler|cheddar|bergkäse|reibekäse|geriebener käse|gratinkäse", CHILLED, p=(200, "g", "Packung"), round=True)
_k("mozzarella", CHILLED, p=(125, "g", "Packung"), round=True)
_k("parmesan|grana padano|pecorino", CHILLED)
_k("feta|schafskäse|hirtenkäse", CHILLED, p=(200, "g", "Packung"), round=True)
_k("schinken|kochschinken|speck|bacon|schinkenwürfel|speckwürfel|salami|chorizo", CHILLED, kind="meat")
_k("tofu", CHILLED)
_k("ravioli|tortellini|maultaschen", CHILLED, in_cans=True)
_k("dosenbohnen", DRY, p=(400, "g", "Dose"), round=True, shown="grüne bohnen")
_k("dosenravioli|ravioli aus der dose", DRY, one=True)
_k("hefe|frischhefe", CHILLED)
# meat & fish
_k("hackfleisch|hack|rinderhack|gemischtes hack|gehacktes", MEAT, kind="meat", one=True)
_k("hähnchenbrust|hähnchenbrüste|hähnchenbrustfilet|hähnchenbrustfilets|hühnerbrust|hühnerbrüste|hähnchenfilet|hähnchenfilets",
   MEAT, kind="meat", one=True, mz="Hähnchenbrust")      # all the same product
_k("hähnchen|hähnchenschenkel|hähnchenkeulen|hühnchen|huhn|suppenhuhn|pute|putenbrust|putenschnitzel|"
   "putensteak|putensteaks|geflügel", MEAT, kind="meat")
_k("rind|rindfleisch|rindergulasch|gulasch|rinderhüfte|steak|roastbeef|rinderbrust", MEAT, kind="meat")
_k("schwein|schweinefleisch|schweinenacken|schweinesteak|schweinesteaks|nackensteak|nackensteaks|"
   "schnitzel|kotelett|schweinefilet|schweinebauch|kasseler|kassler|gyros", MEAT, kind="meat")
_k("wurst|würstchen|bratwurst|currywurst|wiener|bockwurst|mettwurst", MEAT, kind="meat")
_k("lamm|lammfleisch|wild|ente|entenbrust", MEAT, kind="meat")
_k("lachs|lachsfilet|fisch|fischfilet|seelachs|kabeljau|thunfisch|garnelen|shrimps|forelle|"
   "thunfischsteak|thunfischsteaks|lachssteak|lachssteaks", MEAT, kind="fish")
# pasta, rice, canned goods
_k("nudeln|spaghetti|penne|fusilli|tagliatelle|lasagneplatten|makkaroni|spätzle|gnocchi|bandnudeln|farfalle|rigatoni|eiernudeln|"
   "mie-nudeln|glasnudeln|reisnudeln", DRY, p=(500, "g", "Packung"), round=True, kind="nudeln")
_k("reis|basmatireis|jasminreis|risottoreis|langkornreis|milchreis", DRY, kind="reis")
_k("couscous|bulgur|quinoa|linsen|rote linsen", DRY)
_k("gehackte tomaten|stückige tomaten|passierte tomaten|tomaten aus der dose|dosentomaten|geschälte tomaten|passata", DRY, p=(400, "g", "Dose"),
   round=True, one=True)
_k("getrocknete tomaten", DRY, mz="getrocknete Tomaten")
_k("tomatenmark", DRY, tbsp=15)
_k("kidneybohnen|bohnen|weiße bohnen|kichererbsen", DRY, p=(400, "g", "Dose"), round=True)
_k("kokosmilch", DRY, p=(400, "ml", "Dose"), round=True)
_k("brühe|gemüsebrühe|hühnerbrühe|rinderbrühe|fond|brühwürfel", SPICE, v=True)
_k("sojasauce|sojasoße|ketchup|senf|mayonnaise|worcestersauce", DRY, tbsp=15)
_k("essig|balsamico|weißweinessig|apfelessig", SPICE, v=True)
_k("honig|marmelade|ahornsirup", DRY, tbsp=20)
# baking & spices (mostly pantry)
_k("salz|meersalz|jodsalz", SPICE, v=True, tbsp=18, one=True, spice=True, mz="Salz")
_k("pfeffer|schwarzer pfeffer", SPICE, v=True, tbsp=7, one=True, spice=True, mz="Pfeffer")
_k("zucker|brauner zucker|puderzucker|rohrzucker", SPICE, v=True, tbsp=12)
_k("vanillezucker", SPICE, v=True)
_k("mehl|weizenmehl|dinkelmehl|speisestärke|stärke|maisstärke", SPICE, v=True, tbsp=10)
_k("öl|rapsöl|sonnenblumenöl|pflanzenöl|bratöl|speiseöl", SPICE, v=True, one=True)     # all “oil”
_k("olivenöl", SPICE, v=True)
_k("sesamöl", SPICE, v=True)
_k("backpulver|natron", SPICE, v=True)
# spices: on the list without an amount (you buy a package, not “10 g”) – spice=True
_k("paprikapulver|rosenpaprika|edelsüß|rosenscharf|paprika edelsüß|paprika rosenscharf|geräuchertes paprikapulver|smoked paprika",
   SPICE, v=True, tbsp=7, one=True, spice=True, mz="Paprikapulver")
_k("lorbeer|lorbeerblatt|lorbeerblätter", SPICE, v=True, one=True, spice=True, mz="Lorbeerblätter")
_k("nelken|nelke|gewürznelken|gewürznelke", SPICE, v=True, one=True, spice=True, mz="Gewürznelken")
_k("wacholderbeeren|wacholderbeere|wacholder", SPICE, v=True, one=True, spice=True, mz="Wacholderbeeren")
_k("pfefferkörner|pfefferkorn", SPICE, v=True, one=True, spice=True, mz="Pfefferkörner")
_k("piment|pimentkörner", SPICE, v=True, one=True, spice=True, mz="Piment")
_k("muskat|muskatnuss", SPICE, v=True, one=True, spice=True, mz="Muskatnuss")
_k("curry|currypulver|kreuzkümmel|kümmel|cumin|zimt|oregano|thymian|"
   "rosmarin|majoran|basilikum getrocknet|kräuter der provence|chiliflocken|cayennepfeffer|kurkuma|"
   "gewürz|gewürze|italienische kräuter|knoblauchpulver|zwiebelpulver|garam masala|ingwerpulver",
   SPICE, v=True, tbsp=7, spice=True)
_k("schokolade|kakao|nüsse|mandeln|haselnüsse|walnüsse|walnusskerne|walnuss|pinienkerne|cashewkerne|cashews|erdnüsse|"
   "kürbiskerne|sonnenblumenkerne|sesam|rosinen|cranberrys|cranberries|getrocknete cranberries", SPICE)
_k("cornflakes|haferflocken|müsli|cerealien", DRY)
# drinks
_k("wein|weißwein|rotwein|bier|wasser|mineralwasser|saft|orangensaft|apfelsaft", GETR)
# frozen
_k("erbsen|tk-erbsen|tiefkühlerbsen|tk-gemüse|rahmspinat|pommes|fischstäbchen|tk-beeren|beeren", TK)
_k("tk-mais", TK)                                     # not a can of corn
# drugstore
_k("backpapier|alufolie|frischhaltefolie|spülmittel|küchenrolle|toilettenpapier|müllbeutel|zahnpasta|shampoo|duschgel", DRUGSTORE)


CATALOG_LANGUAGES = ("de", "en") + tuple(_world.LANGUAGES)


def _language():
    with runtime.keep_going():
        import i18n
        return i18n.language()
    return "de"


def list_language():
    """Language in which the shopping list computes and writes (languages without their own catalogue: English)."""
    s = _language()
    return s if s in CATALOG_LANGUAGES else "en"


def entry_language(e):
    return e.get("sp") or ("en" if e.get("en") else "de")


def _t(de, en):
    """Text in the language of the request: German, English or (via the translation) another language."""
    if _language() == "de":
        return de
    import i18n
    return i18n._(en)


def _word(de, n=1):
    """Unit/package word in the language of the request (“Dose” -> “can”/“cans”, “lata”/“latas”)."""
    if _language() == "de":
        return de
    w = _world.WORDS.get(list_language(), {}).get(de)
    if w:
        return w[0 if n <= 1 else 1]
    if de not in _en.WORDS:
        return de
    e = _en.WORDS[de][0 if n <= 1 else 1]
    import i18n
    return i18n._(e)


def section_display(a):
    """Name of the section for display (internally the German names stay)."""
    if _language() == "de":
        return a
    if a in _world.SECTIONS.get(list_language(), {}):
        return _world.SECTIONS[list_language()][a]
    if a not in _en.SECTIONS:
        return a
    import i18n
    return i18n._(_en.SECTIONS[a])


for _de, _words, _plural, _extra in _en.ENTRIES:
    _base = dict(K[_de])
    _w = _words.split("|")
    if _w[0] in K:                     # same word in both languages (“zucchini”, “butter”): only add words
        K[_w[0]]["w"] = K[_w[0]]["w"] + [x for x in _w if x not in K[_w[0]]["w"]]
        continue
    _base.update(w=_w, whole=True, en=True, base=_de, **_extra)
    _base.pop("mz", None)
    if _plural:
        _base["mz"] = _plural
    K[_w[0]] = _base

for _code, _items in _world.LANGUAGES.items():          # Spanish, French, Dutch, Italian
    for _de, _words, _plural, _extra in _items:
        _w = _words.split("|")
        if _w[0] in K:                 # same word as in another language (“tomate”, “pasta”): add words,
            K[_w[0]]["w"] = K[_w[0]]["w"] + [x for x in _w if x not in K[_w[0]]["w"]]     # remember the plural per language
            K[_w[0]].setdefault("spr", {})[_code] = (_w[0], _plural)
            continue
        _base = dict(K[_de])
        _base.update(w=_w, whole=True, sp=_code, base=_de, **_extra)
        _base.pop("mz", None)
        _base.pop("spr", None)
        if _plural:
            _base["mz"] = _plural
        K[_w[0]] = _base

UNITS = [
    (r"kg|kilo(?:gramm)?", "g", 1000), (r"g|gr\.?|gramm", "g", 1), (r"mg", "g", 0.001),
    (r"l|liter", "ml", 1000), (r"ml|milliliter", "ml", 1), (r"cl", "ml", 10), (r"dl", "ml", 100),
    (r"el|essl(?:ö|oe)ffel|essl\.", "EL", 1), (r"tl|teel(?:ö|oe)ffel|teel\.", "TL", 1),
    (r"prisen?", "Prise", 1), (r"msp\.?|messerspitzen?", "Msp", 1), (r"tassen?", "Tasse", 1),
    (r"becher", "Becher", 1), (r"dosen?", "Dose", 1), (r"gl(?:ä|a)ser|glas", "Glas", 1),
    (r"pck\.?|pkg\.?|packung(?:en)?|p(?:ä|a)ckchen|pk\.?|beutel|tüten?", "Packung", 1),
    (r"bund|bd\.?", "Bund", 1), (r"zehen?", "Zehe", 1), (r"st(?:ü|u)cke?|stk\.?|st\.", "Stück", 1),
    (r"scheiben?", "Scheibe", 1), (r"zweige?", "Zweig", 1), (r"stangen?", "Stange", 1),
    (r"kn(?:ö|o)llen?", "Knolle", 1), (r"handvoll", "Handvoll", 1), (r"schuss|spritzer", "Schuss", 1),
    (r"köpfe?|kopf", "Stück", 1), (r"würfel", "Würfel", 1),
    (r"bl(?:ä|a)tt(?:er)?", "Blatt", 1), (r"stiele?|st(?:ä|a)ngel", "Stiel", 1), (r"kugeln?", "Kugel", 1),
    (r"tropfen", "Tropfen", 1), (r"rollen?", "Rolle", 1),
] + _en.UNITS + _world.UNITS
_UNIT_RE = re.compile(r"^(" + "|".join(e[0] for e in UNITS) + r")(?=\s|$|\.|,)", re.I)
FRACTION = {"½": 0.5, "⅓": 1 / 3, "⅔": 2 / 3, "¼": 0.25, "¾": 0.75, "⅛": 0.125}
# a mixed fraction: “1 1/2”, “1 1/16”, “2 3/16” – but “1 14/15 oz can”, “12 16/20 prawns” and “2 10/12 inch tortillas”
# give a size after the count (“1 15/16 oz can” as well, but not “1 15/16 oz flour”); card.js has the same rule (_mixed)
MIXED = (r"\d+\s+(?:\d\s*/\s*\d|1\s*/\s*\d\d|[57]\s*/\s*12|(?:[3579]|1[13])\s*/\s*16|"
         r"15\s*/\s*16(?!\s*(?:-\s*(?:oz|ounces?)(?![a-z])|(?:oz|ounces?)\.?[\s-]+(?:cans?|tins?|jars?|bottles?|bags?|"
         r"box(?:es)?|cartons?|containers?|pack(?:s|ets?|ages?)?|pkgs?|tubs?)(?![a-z]))))(?!\d)")
_NUMBER = "(?:" + MIXED + r"|\d+[.,]\d+|\d+\s*/\s*\d+|\d+\s*[½⅓⅔¼¾⅛]|\d+|[½⅓⅔¼¾⅛])"
_AMOUNT_RE = re.compile(r"^(" + _NUMBER + r")(?:(?:\s*[-–‑‒−]\s*|\s*bis\s*|\s+(?:to|oder|or|ou|o)\s+)(" + _NUMBER + r"))?\s*", re.I)   # “1 to 2 kg”
# “2 x 5 cm piece ginger”: the size of a piece multiplies nothing. One side: “x 5-6”, all of them: “x 5 cm x 3 cm”
_SIDE = r"\s*[x×]\s*" + _NUMBER + r"(?:\s*(?:[-–‑‒−]|bis|to|à|a|tot)\s*" + _NUMBER + ")?"
_LENGTH = (r"[\s-]*(?:(?:cms?|mms?|[cz]ent[ií]m\w*|mill?[ií]m\w*|"
           r"inch(?:es)?|zoll|pouces?|pulgadas?|pollic[ei]|duim)(?!\w)"
           r"|[\"”″](?!\w))")             # not the quote of “2 x 6 "Bio" Eier”
_SIZE = re.compile("^(" + _NUMBER + ")(?:" + _SIDE + "(?:" + _LENGTH + ")?)*" + _SIDE + _LENGTH + r"\s*", re.I)
WITHOUT_AMOUNT = re.compile(r"\b(etwas|n\.\s?b\.|nach belieben|nach geschmack|zum (?:bestreuen|garnieren|braten|anbraten)|"
                        + _en.WITHOUT_AMOUNT + "|" + _world.WITHOUT_AMOUNT + r")\b", re.I)
AWAY_EN = re.compile(r"\b(" + _en.AWAY + "|" + _world.AWAY + r")\b", re.I)
BEFORE_WORLD = re.compile(_world.BEFORE, re.I)
AWAY = re.compile(r"\b(frische?[rsn]?|fein(?:e[rsn]?)?|grob(?:e[rsn]?)?|gehackte?[rsn]?|gewürfelte?[rsn]?|kleine?[rsn]?|große?[rsn]?|"
                 r"mittelgroße?[rsn]?|geriebene?[rsn]?|gemahlene?[rsn]?|getrocknete?[rsn]?|weiche?[rsn]?|kalte?[rsn]?|"
                 r"warme?[rsn]?|zimmerwarme?[rsn]?|gekochte?[rsn]?|ca\.?|circa|evtl\.?|eventuell|optional|reife?[rsn]?|"
                 r"festkochende?[rsn]?|mehligkochende?[rsn]?|bio)\b", re.I)


# “1 große Dose”, “1 large or 2 small cans”: the size of what it is sold in
_SIZE_WORD = (r"(?:(?:mittel)?gro(?:ße|ss)[rns]?|kleine?[rns]?|large|small|medium(?:-sized)?|big|"
              r"grandes?|pequeñ[oa]s?|petite?s?|piccol[oaie]|groo?te?|kleine?)")
_SIZE_OF_UNIT = re.compile(
    rf"^{_SIZE_WORD}(?: (?:oder|or|o|ou|of) {_NUMBER} {_SIZE_WORD})? (?={_UNIT_RE.pattern[1:]})", re.I)
# “1 Schale Erdbeeren”: no single berry
_BASKET = re.compile(
    r"^(?:schalen?|schälchen|körbchen|punnets?|baskets?)(?: of)? (?=[\w-]*(?:beeren|berries)\b)", re.I)
# “Thunfisch in Öl”, “black olives in oil”: the product is what lies in it
_LIES_IN = re.compile(
    r"(?<=\w) (?:in (?:(?:oliven|sonnenblumen|raps|pflanzen)?öl|(?:olive |sunflower |vegetable )?oil|water|"
    r"brine|wasser|(?:salz)?lake|(?:olijf|zonnebloem)?olie)|en aceite(?: de oliva)?|"
    r"à l['’]huile(?: d['’]olive)?|sott['’]olio)$", re.I)
# a large unit after a dotted amount makes the dot a decimal point: “1.250 kg”
LARGE_UNIT = re.compile(r"^\s*(?:kg|kilo\w*|l|lit(?:er|re|ro|ri|res|ers)?|dl|cl|el|tl|tbsp|tbsps|tbs|tsp|tsps|"
                        r"tablespoons?|teaspoons?|cups?|lbs?|pounds?|oz|ounces?|esslöffel|teelöffel|cucharadas?|"
                        r"cucharaditas?|cuillères?|cucchiai[oa]?|cucchiain[oi]|"
                        r"eetlepels?|theelepels?|tazas?|tasses?|tazz[ae]|kopjes?)"
                        r"(?![^\W\d_])", re.I)


def _number(t, small=True):
    """An amount as a number. A dot before three digits groups thousands (“1.000 g”, “1.000 gramos”, “1.000.000”) – with
    one group not before a large unit (kg, l, EL, cup): “1.250 kg” is one and a quarter kilos, as the card shows it."""
    t = t.strip()
    if re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3}){2,}", t) or (small and re.fullmatch(r"[1-9]\d{0,2}\.\d{3}", t)):
        t = t.replace(".", "")
    t = t.replace(",", ".")
    m = re.match(r"^(\d+)\s*([½⅓⅔¼¾⅛])$", t)
    if m:
        return int(m.group(1)) + FRACTION[m.group(2)]
    if t in FRACTION:
        return FRACTION[t]
    m = re.match(r"^(\d+)\s+(\d+)\s*/\s*(\d+)$", t)
    if m:
        return int(m.group(1)) + int(m.group(2)) / int(m.group(3))
    if "/" in t:
        a, b = t.split("/")
        return float(a) / float(b) if float(b) else None
    return float(t)


_PATTERN: dict[str, list[tuple[int, str, str, re.Pattern[str], re.Pattern[str] | None]]] = {}
_INDEX: dict[str, tuple[dict[str, list[int]], list[int], list[str]]] = {}      # per language: first three letters -> patterns
WORD_TO_KEY: dict[str, str] = {}
RENAMED: dict[str, str] = {"loaf": "bread", "loaves": "bread", "lente-uien": "lente-ui"}     # names of their own until 0.9.3.5 -> the name now
PLURAL_ONLY: dict[str, str] = {}      # plurals the list writes that are no catalogue word: only as the whole name (“choux”, not “choux de Bruxelles”)


def renamed(name):
    """The name an ingredient stored under an older version has now (“äpfel” -> “apfel”): stored names follow it."""
    _pattern()
    if name in WORD_TO_KEY and name not in ("loaf", "loaves"):
        return name                   # still a name of its own: “banane” is German, and the Italian plural of “banana”
    return RENAMED.get(name) or PLURAL_ONLY.get(name, name)


def _plurals(e):
    """The plurals the list writes for this entry (“äpfel”, “cipolle rosse”) – not one counted in another word (“2 Bund”)."""
    return {p.lower() for p in [e.get("mz"), *(p for _name, p in (e.get("spr") or {}).values())]
            if p and not re.match(r"(?:bund|bunch|bos)\b", p, re.I)}


def _canon(key, w):
    """Group name for a catalogue word: plural forms to the base form ("zwiebeln" -> "zwiebel")."""
    old = _canon_by_letters(key, w)
    if old == w != key and w in _plurals(K[key]):      # a plural of another word of the entry (“chilischoten”) stays with that
        RENAMED[old] = key               # else “1 Apfel” and “2 Äpfel” stood on the list side by side
        return key
    return old


def _canon_by_letters(key, w):
    e = K[key]
    if e.get("clove") or e.get("one"):   # all the same product (garlic, canned tomatoes, paprika, mince)
        return key
    if e.get("sp") and " " not in w and " " not in key and abs(len(w) - len(key)) <= 3 \
            and len(os.path.commonprefix([w, key])) >= max(3, len(key) - 2):
        return key                       # “cipolle” -> “cipolla”, “uova” -> “uovo” (the ending changes)
    short = [x for x in e["w"] if w.startswith(x) and len(w) - len(x) <= 2]
    return min(short, key=len) if short else w


def _pattern(german=None):
    # a caller that already holds the language passes it: patterns and index then come from the same language
    german = german or list_language()
    if german not in _PATTERN:
        m = []
        for key, e in K.items():
            for p in _plurals(e) - set(e["w"]) - set(K):
                PLURAL_ONLY.setdefault(p, key)
            for w in e["w"]:
                k = _canon(key, w)
                WORD_TO_KEY.setdefault(k, key)
                whole = re.compile(r"(?:^|[\s\-])(" + re.escape(w) + (r"(?:e?n|s|e)?" if not e.get("whole") else r"(?:s|es)?")
                                  + r")(?=[\s\-])")
                end_date = re.compile(r"(" + re.escape(w) + r"(?:e?n|s)?)(?=[\s])") if len(w) >= 5 and not e.get("whole") else None
                m.append((len(w), 0 if entry_language(e) == german or german in (e.get("spr") or {}) else 1, key, k, whole, end_date, w))
        m.sort(key=lambda x: (-x[0], x[1]))
        # a pattern can only match where its word stands in the text, so where the word's first three letters are: a
        # text is searched by the few patterns whose letters it holds, not by all 2,500 (scan 2026-12-19 F5, F27)
        index: dict[str, list[int]] = {}
        short: list[int] = []
        for i, x in enumerate(m):
            (index.setdefault(x[6][:3], []) if len(x[6]) >= 3 else short).append(i)
        _INDEX[german] = (index, short, [x[6] for x in m])      # first: whoever finds the patterns finds their index too
        _PATTERN[german] = [(x[0], x[2], x[3], x[4], x[5]) for x in m]
    return _PATTERN[german]


def catalog_hits(name):
    # one name: some 2,500 patterns search it, so a 200,000-character “word” must never get here whole (F38)
    return _catalog_hits(str(name)[:400], list_language())


@functools.lru_cache(maxsize=8192)
def _catalog_hits(name, _german):
    """Longest catalogue word in the text -> (group name, catalogue entry, word form in the text) or None.
    Whole word or word ending ("Knoblauchzehen", "Hähnchenbrustfilets", "Bio-Eier")."""
    n = re.sub(r"\s+", " ", " " + re.sub(r"[^a-zäöüßàâáãçéèêëíìîïñóòôõúùûœæ\- ]", " ", name.lower()) + " ")
    patterns = _pattern(_german)
    index, short, words = _INDEX[_german]
    near = set(short)
    for i in range(len(n) - 2):
        near.update(index.get(n[i:i + 3], ()))
    # in the catalogue's order, as before; of a line made of word beginnings over 1,000 patterns are near, but their words are not in it (F75)
    for _, key, canon, whole, end_date in (patterns[i] for i in sorted(near) if words[i] in n):
        t = whole.search(n) or (end_date.search(n) if end_date else None)
        if t:
            return canon, key, t.group(1)
    return None


def catalog_search(name):
    t = catalog_hits(name)
    return t[0] if t else None


def entry(name):
    _pattern()
    return K.get(name) or K.get(WORD_TO_KEY.get(name, ""))


# subheadings in the ingredient list (“## Für die Rösti”) – only structure, they are no ingredients
ABOUT = "## "


def is_heading(line):
    return str(line or "").lstrip().startswith(ABOUT.strip())


_ARTICLE = r"(?:(?:den|die|das|the|la|le|les|el|los|las|il|lo|gli|het|de) |l['’])"
_FOR = re.compile(r"[#\s]*(?:für|for|pour|para|per|voor) %s\w+\s*" % _ARTICLE, re.I)


def named_parts(lines):
    """For each line: is it a heading that says what is made of the ingredients below it (“## Kuchen”)? One with nothing
    below it may be an ingredient itself. “Für den Kuchen” is none, also with another heading in between – but only
    just that: “For serving burgers” may be one."""
    parts, direct, any_below = [], False, False
    for z in reversed(lines):
        heading = is_heading(z)
        parts.append(heading and (direct or any_below and bool(_FOR.fullmatch(z))))
        if z.strip():
            direct = not heading
            any_below = any_below or direct
    return parts[::-1]


def with_lone_headings(lines: Iterable[Any] | None) -> list[str]:
    """The lines with every heading that is an ingredient itself (“## Erdnüsse”) as one – for shopping and reading out,
    so it has to name a known food or an amount (the allergy marks take any heading named_parts leaves open)."""
    texts = [str(z or "") for z in lines or []]
    names = [None if part or not is_heading(z) else z.strip("#: ")
             for z, part in zip(texts, named_parts(texts), strict=True)]
    res: list[str] = []
    for z, name in zip(texts, names, strict=True):
        if not name or not _an_ingredient(name):
            res.append(z)
        elif _AMOUNT_RE.match(name):
            res.append(name)
        else:                                       # “Salz, Pfeffer”: a line is read only up to its comma
            res += [food for food in re.split(r"\s*[,+&]\s*", name) if food]
    return res


_STEP = re.compile(r"\d+[.)]\s")
_A_DISH = re.compile(r"\w*(?:teig|lasagne)", re.I)              # in the catalogue, too
_IN_JARS = re.compile(r"kapern?|capers?|alcaparras?|câpres?|capperi|kappertjes|"             # food it does not know
                      r"oliven?|olives?|aceitunas?|olijven", re.I)
_AND = re.compile(r"\s*(?:[,/&+]|\b(?:und|oder|and|or|y|o|et|ou|e|en|of)\b)\s*", re.I)


def _an_ingredient(name: str) -> bool:
    """An amount of something (“50 g Mandelstifte”, “2 Eier”, but not “12 Muffins”), or nothing but known foods (“Salz
    und Pfeffer”, but not “Tomato sauce”)?"""
    number = None if _STEP.match(name) else _AMOUNT_RE.match(name)
    if number:
        rest = name[number.end():]
        unit = _UNIT_RE.match(rest)
        return bool(rest[unit.end():].strip(" .") if unit else len(rest.split()) < 3 and catalog_hits(rest.lower()))
    return all(_IN_JARS.fullmatch(x) or _is_food(x.lower()) and not _A_DISH.fullmatch(x) for x in _AND.split(name))


def _is_food(name: str) -> bool:
    """Is the whole name a word of the catalogue, also in the plural (“äpfel”)?"""
    found = catalog_hits(name)
    return bool(entry(name) or name in PLURAL_ONLY or found and found[2] == name)


_PART = re.compile(r"(?:zutaten|ingr[eé]d\w*)(?: (?:für|for|pour|para|per|voor) .*)?|"
                   r"(?:für|zum|zur|for|pour|para|per|voor) %s?\w+" % _ARTICLE, re.I)


def _nothing_said(heading):
    """Only the name of a part (“Für die Soße”, but not “Zum Garnieren Kapern”)?"""
    name = heading[len(ABOUT):]
    return bool(_PART.fullmatch(name)) and not catalog_hits(name.lower()) \
        and not any(g.hits(name) for g in allergens.GROUPS.values())


def groups_normal(items):
    """Lines like “Für die Soße:” / “Rösti:” (no number, colon at the end) and “## …” uniformly as a heading.
    A heading without a following ingredient is dropped only if it names nothing but a part: “Erdnüsse:” stays, and the
    allergy check reads headings, too."""
    off: list[str] = []
    for z in items or []:
        t = re.sub(r"\s+", " ", str(z or "")).strip()
        if not t:
            continue
        if t.startswith("#"):
            t = ABOUT + t.lstrip("# ").rstrip(": ")
        elif re.match(r"^[^\d½¼¾⅓⅔⅛]{2,50}:$", t) and len(t.split()) <= 6:
            t = ABOUT + t.rstrip(": ")
        if t.strip() == ABOUT.strip():         # a bare “#” line: no empty heading
            continue
        while is_heading(t) and off and is_heading(off[-1]) and (off[-1] == t or _nothing_said(off[-1])):
            off.pop()
        off.append(t)
    if off and is_heading(off[-1]) and _nothing_said(off[-1]):
        off.pop()
    return off


_BROKEN_HYPHEN = re.compile(r"(?<=[a-zäöüß]) -(?=[A-ZÄÖÜ][a-zäöüß])")            # “Thai-Curry -Paste”
_OPEN_END = re.compile(r"^[\d½¼¾⅓⅔⅛][\d½¼¾⅓⅔⅛.,/ -]*(?:[A-Za-zÄÖÜäöü]{1,6}\.? )?((?:[a-zäöüß]+ )*[a-zäöüß]+(?:e|en|er|es|em))$")


LINE_MAX = 300                    # longest ingredient line the database keeps (db.save_recipe)
LINES_MAX = 200                   # … and how many of them


def kept_length(line: Any) -> int:
    """How much room a line needs to be kept whole: as typed and as stored, for “#Soße” becomes “## Soße”."""
    return max(map(len, [str(line), *groups_normal([line])]))


def lines_join(items):
    """New imports: “3 EL rote” + “vegane Thai-Curry -Paste” (one ingredient over two lines of the page) -> one line;
    “Thai-Curry -Paste” -> “Thai-Curry-Paste”. A line is joined only if the line before has an amount and ends in an
    inflected adjective that is no ingredient, and the next line starts in lower case and holds a capitalized noun
    (German: “salt to taste” after “grains of paradise” stays apart). Saved recipes are not touched."""
    out: list[str] = []
    cut = False                    # the line before was cut to LINE_MAX: its end is no real end, nothing joins it
    count = 0
    for z in items or []:
        if count > LINES_MAX:      # the lines a recipe keeps are complete: thousands more would only be looked up (F33)
            break
        t = _BROKEN_HYPHEN.sub("-", re.sub(r"\s+", " ", str(z)[:LINE_MAX]).strip())     # as saved: 300 (F38)
        m = _OPEN_END.match(out[-1]) if out and not cut else None
        cut = len(str(z)) > LINE_MAX
        heading = str(z).rstrip().endswith(":")       # a heading stays a heading, even if the cut took its colon
        if (m and re.match(r"[a-zäöüß]", t) and re.search(r"\s[A-ZÄÖÜ][a-zäöüß]", " " + t) and not heading
                and not catalog_hits(m.group(1).split()[-1])):
            out[-1] += " " + t
        else:
            out.append(t)
            count += bool(t)
    return out


def _cmp(z):
    return re.sub(r"[^a-zäöüß]", "", str(z).lower())


# marks between two numbers in _same_key, characters no text has (private ones): a range, and any other gap
_RANGE, _GAP = "\ue000", "\ue001"


def _one_form(t: str) -> str:
    """One form for an amount, by its exact value: “½”, “1/2” and “0,5”, also “⅓” and “0.33”. “1.250” may be 1250: as it
    is written."""
    # whole numbers too: “tipo 00” is not “tipo 0”
    if len(t) > 12 or t.isdecimal() or re.fullmatch(r"[1-9]\d*[.,]\d{3}", t):
        return t
    parts = re.sub(r"[½⅓⅔¼¾⅛]", lambda m: f" {Fraction(FRACTION[m[0]]).limit_denominator(8)}", t.replace(",", "."))
    try:
        amount = sum((Fraction(part) for part in parts.split()), Fraction())
    except ZeroDivisionError:                 # “1/0”, “3 1/0”
        return t
    if re.search(r"[.,](?:33+|6+[67])$", t):  # a third written as a decimal number: “0.33”, “0,667” – not “0.337”
        amount = Fraction(round(amount * 3), 3)
    return str(amount)


def _same_key(z: object) -> str:
    """A line as the page and the stored recipe both write it: letters and digits only (“▢ 250 ml Rotwein”, “250 ml
    Rotwein”), the amounts in one form and apart from each other."""
    import unicodedata

    def kept(text: str) -> str:
        # letters, their marks and digits of every script (“चना” is not “चीनी”), and , . / (“1,5 kg” is not “15 kg”)
        return "".join(c for c in text if unicodedata.category(c)[0] in "LMN" or c in ",./")
    t = unicodedata.normalize("NFC", re.sub(f"[{_RANGE}{_GAP}]", "", str(z)).lower())
    t = re.sub(r"(?<=\d) ?/ ?(?=\d)", "/", re.sub(r"\s+", " ", t))
    out, end = "", 0
    for m in re.finditer(_NUMBER, t):
        between = t[end:m.start()]
        there = kept(between)
        if end and not there.strip(",./"):                # no word between two numbers
            # any dash: “1-2 Eier” is not “12 Eier”; anything else: “1 (400 g)” and “1 400 g can” are not “1400 g”
            there = _RANGE if any(unicodedata.category(c) == "Pd" or c == "−" for c in between) else _GAP
        out += there + _one_form(m.group())
        end = m.end()
    return out + kept(t[end:])


def groups_insert(ingr, page, same=False):
    """Take the headings from the page (page: list with “## …”) over into the ingredients from the recipe data,
    which know no groups themselves. If it does not work out unambiguously, the list stays as it is.
    same: only if every line is the page's, in its order – a stored recipe somebody changed by hand stays as it is."""
    if not page or any(is_heading(z) for z in ingr or []):
        return ingr
    # a stored recipe: exactly the page's lines, amounts included (a line added, changed or moved by hand: unchanged)
    # the page's lines as they would be stored (LINE_MAX characters, as save_recipe keeps them)
    if same and [_same_key(z) for z in ingr or []] != [_same_key(str(z)[:LINE_MAX]) for z in page if not is_heading(z)]:
        return ingr
    header = [(i, z) for i, z in enumerate(page) if is_heading(z)]
    if len(header) < 2 or len({z for _, z in header}) < len(header):
        return ingr
    if len(page) > 300 or len(ingr) > 300 or len(header) > 60:     # real recipes have no lists this long
        return ingr
    simple = [z for z in page if not is_heading(z)]
    if len(simple) == len(ingr):
        off, k = [], 0
        for z in page:
            if is_heading(z):
                off.append(z)
            else:
                off.append(ingr[k])
                k += 1
        return off
    plain, start = [], 0
    for i, h in header:
        following = next((z for z in page[i + 1:] if not is_heading(z)), None)
        if following is None:
            return ingr
        n = _cmp(following)
        pos = next((j for j in range(start, len(ingr)) if _cmp(ingr[j]) == n), None)
        if pos is None:
            return ingr
        plain.append((pos, h))
        start = pos + 1
    off = list(ingr)
    for pos, h in reversed(plain):
        off.insert(pos, h)
    return off


# If one of these words is right in front of the recognised ingredient (“Chili Bohnen”, “Chilibohnen”, “Kräuterbutter”), it is
# another product – then do not merge it into the base ingredient (beans, butter) but keep the whole name.
_VARIETY = ("chili", "curry", "kräuter", "knoblauch", "ziegen", "schafs", "büffel", "trüffel", "räucher", "rauch", "schoko",
          "vanille", "zimt", "honig", "senf", "pfeffer", "sesam", "mohn", "grill", "barbecue", "bbq", "teriyaki", "kokos",
          "nuss", "mandel", "zitronen", "limetten", "orangen", "erdbeer", "himbeer", "kirsch", "pilz", "tomaten", "paprika",
          "jalapeño", "jalapeno", "salsa", "pesto", "spinat", "gemüse", "veggie", "vegane", "veganer", "vegetarische")


VARIETY_BASE: dict[str, str] = {}      # “chili bohnen” -> “bohnen”: section of the base ingredient (canned goods), but its own product


# the liquid a bought product comes in (“40 ml Gewürzgurkenfond” next to “4 Gewürzgurke”): it comes with the jar or can
# when the recipe buys that product too (pickle water alone for a brine, aquafaba alone for meringue are bought)
JAR_LIQUID = re.compile(r"\b(?:\w*gurken(?:fond|wasser|sud|lake)|kichererbsenwasser|einlegeflüssigkeit|einlegesud|"
                        r"abtropfflüssigkeit|abtropfwasser|aquafaba|"
                        r"(?:(?:kosher )?(?:dill|sweet|sour) )?(?:pickle|gherkin) (?:juice|brine)|"
                        r"brine from the jar|(?:(?:sweet ?)?corn )?brine|(?:mais-?)?lake)\b", re.I)
# “pickles in brine”, “Feta aus der Lake”, “1 can chickpeas plus aquafaba”: the product
_LIES_IN_IT = re.compile(r"\b(?:in|with|mit|and|und|aus|from|samt|inkl\w*|incl\w*|plus|ohne|without)\b|[+&]", re.I)
_NAMES_ITS_SOURCE = re.compile(r"\s*$|\s+(?:von|vom|aus|der|des|from|of)\b", re.I)     # not “lake trout”


# frozen corn by one name per language, also where it is said behind (“corn, frozen”, “Mais (TK)”): only at the end of
# that part, as “corn, frozen peas” are two products and “corn, frozen or canned” is either
def _behind(word: str) -> str:
    """The word for frozen behind the name: at a comma or in brackets of its own."""
    end = r"(?=\s*(?:$|[.,;()]|and thawed|und aufgetaut))"
    return rf"(?:,\s*{word}\b{end}|\s*\(\s*{word}\b{end}[^()]*(?:\)|$))"


# made of corn, no corn itself (“tortillas de maíz congeladas”): the word for frozen goes, the dish keeps its name
_MADE_OF_CORN = (r"\b((?:tortill\w+|tortitas?|arepas?|nachos|chips|galet\w+|gallet\w+|crêpes?|crepes?|"
                 r"pan(?:e|es|ini)?|pains?|poll[oi]s?|poulets?|tamal(?:es)?|aceite|huile|amido|fideos|pâtes|crème|"
                 r"salades?|insalat[ae]|harina|farin[ae]|semol\w+|semoule|polenta|copos|flocons|fiocchi|gnocchi|pasta) "
                 r"(?:de|di) (?:maíz|maïs|mais)(?: (?:dulce|doux|dolce))?)")
# not “maïs congelé (ou en boîte)”, “Mais TK, oder frisch”: either, as “corn, frozen or canned”
_OR_CANNED = (r"(?!.*\b(?:oder|ou|o) "
              r"(?:(?:\d+(?:[.,/]\d+)?(?: ?(?:k?g|gr|ml|cl|l))?|eine?|aus|der|dem|en|in|une?|de|du|la|au|una?|di|del|"
              r"della|al|maïs|mais|doux|dolce) )*"
              r"(?:frische[rnms]?|frisch|dosen?(?:mais)?|glas|gläser|frais|fraîches?|fresc\w+|boîtes?|bocal|bocaux|"
              r"conserves?|latt(?:a|in[ae])|scatol[ae]|barattol[oi]|vasett[oi])\b)")
_CORN_FROZEN = tuple((re.compile(pattern, re.I), name) for pattern, name in (
    (r"\bfrozen (?:white|yellow) (?=(?:sweet ?)?corn\b)", "frozen "),
    # a dish of corn is none (“frozen corn tortillas”)
    (r"\bfrozen (?=(?:sweet ?)?corn[ -]?(?:(?:flour )?tortillas?|flour|meal|starch|bread|chips?|dogs?|flakes?|chowder|"
     r"fritters?|muffins?)\b)", ""),
    (_MADE_OF_CORN + r"(?: (?:congelad[oa]s?|(?:sur|con)gelée?s?|(?:sur|con)gelat[oaie])\b|" +
     _behind("(?:congelad[oa]s?|(?:sur|con)gelée?s?|(?:sur|con)gelat[oaie])") + ")", r"\1"),
    (r"\bfrozen (?:yellow |white )?"
     r"(?:whole[ -]kernel |super )?(?:sweet ?)?corn(?: kernels| niblets)?\b", "frozen corn"),
    (r"\b(?:whole[ -]kernel |super )?(?:sweet ?)?corn(?: kernels| niblets)?" + _behind("frozen"), "frozen corn"),
    (r"\b(?:tk[ -]|tiefkühl[ -]?|(?:gefroren|tiefgekühlt|tiefgefroren)e[rn]? )(?:zucker|gemüse)?mais(?:körner)?\b(?!-)",
     "TK-Mais"),
    (r"\b(?:zucker|gemüse)?mais(?:körner)?(?: (?:tk|gefroren|tiefgekühlt|tiefgefroren)(?=\s*(?:$|[,(]))" + _OR_CANNED +
     "|" + _behind("(?:tk|gefroren|tiefgekühlt|tiefgefroren)") + ")", "TK-Mais"),
    (r"\bmaíz(?: dulce)?(?: congelados?\b|" + _behind("congelados?") + ")", "maíz congelado"),
    (rf"\bmaïs(?: doux)?(?: (?:surgelés?|congelés?{_OR_CANNED})\b|" + _behind(f"(?:surgelés?|congelés?{_OR_CANNED})") +
     ")", "maïs surgelé"),
    (rf"\bmais(?: dolce)?(?: (?:surgelat[oi]|congelat[oi]{_OR_CANNED})\b|" +
     _behind(f"(?:surgelat[oi]|congelat[oi]{_OR_CANNED})") + ")", "mais surgelato"),
    (r"\bmaïs(?:korrels)?" + _behind("diepvries"), "diepvriesmaïs"),
    (r"\bdiepvries[ -]?maïs(?:korrels)?\b", "diepvriesmaïs")))


def _frozen_corn(s: str) -> str:
    """A line about frozen corn with the name the catalogue knows; any other line as it is."""
    if re.fullmatch(rf"(?!.*(?:canned|tinned)){_A_CAN}", re.split(_OR, s)[0].strip(), re.I):
        return re.sub(rf"\b{_SAID_FROZEN}[ -]?", "", s, flags=re.I).strip()       # “1 Dose oder Mais TK”: a can
    s = _NOT_FROZEN_CHOICE.sub("fresh", s)
    negated = _NOT_FROZEN.search(s)
    if negated:
        s = s[:negated.start()] + s[negated.end():]
        other = re.split(rf",|{_OR}", s[negated.start():])[0].strip()
        if not other or catalog_search(other) == catalog_search("corn"):
            return s.strip()                              # “not frozen corn”, unlike “frozen corn or not frozen peas”
    for pattern, name in _CORN_FROZEN:
        s = pattern.sub(name, s)
    return s


# the word for frozen in the languages of the catalogue
_FROZEN_GERMAN = "tk|tiefkühl|(?:gefroren|tiefgekühlt|tiefgefroren)(?:e[rnms]?)?"
_FROZEN_BEFORE = "frozen|diepvries|bevroren"
_FROZEN_AFTER = "congelad[oa]s?|congelée?s?|congelat[oaie]|surgelée?s?|surgelat[oaie]|diepvries|bevroren"
_FROZEN = re.compile(rf"\b(?:tk|tiefkühl|(?:tief)?gefroren|tiefgekühlt|{_FROZEN_BEFORE}|{_FROZEN_AFTER})", re.I)

_SAID_FROZEN = rf"(?:{_FROZEN_GERMAN}|{_FROZEN_BEFORE}|{_FROZEN_AFTER})"

# “quick-frozen”, “schockgefroren”, “ultracongeladas” are no more than frozen; “unfrozen” is bought like fresh
_FROZEN_COMPOUND = re.compile(
    r"\b(?:individually )?(?:quick|deep|flash|fast|snap|blast|shock|pre)[ -](?=frozen\b)|"
    r"(?<![,(–—-])(?<![,(–—-] )\bpreviously (?=frozen\b)|\b(?:schock|frisch)(?=gefroren)|\bultra-?(?=congel)", re.I)
_UNFROZEN = re.compile(r"(?<!not )(?<!nicht )(?<!niet )\b(?:un-?frozen|ungefroren(?:e[rnms]?)?|onbevroren)\b", re.I)

# another way to buy a product than frozen
_KEPT = (r"frische?[rnms]?|fresh|fresc\w+|fresch\w|frais|fraîches?|verse?|canned|tinned|dried|thawed|chilled|"
         r"descongelad[oa]s?|décongelée?s?|scongelat[oaie]|"
         r"gekühlte?[rnms]?|getrocknete?[rnms]?|aufgetaute?[rnms]?|enlatad[oa]s?|sec[oa]s?|"
         r"séchée?s?|secc\w+|gedroogde?|ontdooide?")
_KEPT_OTHERWISE = re.compile(_KEPT, re.I)
_KEPT_OR_FROZEN = re.compile(rf"{_KEPT}|{_SAID_FROZEN}", re.I)

# the kinds of one product a line may leave open (“frische oder TK-Himbeeren”, “rote, gelbe oder grüne Paprika”)
_KIND_COLOUR = re.compile(
    r"(?:rot|gelb|grün|weiß|schwarz|braun|blau|hell|dunkl)e[rnms]?|blue|red|yellow|green|white|black|brown|dark|light|"
    r"roj[oa]s?|amarill[oa]s?|verdes?|blanc[oa]s?|negr[oa]s?|moren[oa]s?|rouges?|jaunes?|verte?s?|blanch?e?s?|"
    r"noire?s?|ross[oaie]|giall[oaie]|verd[ei]|bianc(?:o|a|hi|he)|ner[oaie]|rode|gele|groene|witte|zwarte|bruine", re.I)
_KIND = re.compile(
    rf"{AWAY.pattern[3:-3]}|{_en.AWAY}|{_world.AWAY}|{_SAID_FROZEN}|{_KIND_COLOUR.pattern}|"
    r"(?:geschält|blanchiert|geschmolzen)e[rnms]?|canned|thawed|ground|gehakte|rijpe|fijn gehakt|"
    r"raw|whole|lean|unsalted|bone-in|skim|skimmed|heavy|dry|roasted|smoked|orange|"
    r"(?:roh|ganz|mager|ungesalzen|stückig|trocken|geräuchert)e[rnms]?|trockne[rnms]?|"
    rf"{_KEPT}", re.I)
_IS_FROZEN = re.compile(rf"\b{_SAID_FROZEN}", re.I)          # not “unfrozen”, “descongeladas”
# what is sold in orange, among other colours
_ORANGE_TOO = re.compile(r"pepper|paprika|poivron|lentil|linsen|linzen", re.I)
# kinds of the languages that say them in front of the name, and what goes on with them without one (“2 large, finely
# cut”)
_BEFORE_A_NAME = re.compile(
    rf"{_en.AWAY}|rijpe|grote|kleine|verse|geraspte|gehakte|gesneden|red|yellow|green|white|black|"
    r"rode|gele|groene", re.I)
_GOES_ON = re.compile(r"(?:hal(?:f|ves)|pieces|chunks|slices|strips|cubes|wedges|rings|lengthwise|crosswise)\b", re.I)
_A_NUMBER = re.compile(
    r"^\s*(?:\d+(?:[.,]\d+)?|zwei|drei|vier|two|three|four|dos|tres|deux|trois|due|tre|twee|drie)\s+", re.I)
# “red, yellow, or green” too; the Dutch “of” is never one in “2 cups of frozen peaches” or “1 can of beans”
_OR = rf",?(?: oder | or |{_world.OR}|(?<!\bcan)(?<!\bcans)(?<!\btin)(?<!\btins) of (?!.*\bfrozen\b))"
_OR_A_KIND = (rf",?(?: oder | or |{_world.OR}|"
              rf" of (?!.*\bfrozen\b)(?=(?:\d+ )?(?:{_KIND.pattern})\b))")            # not “fillets of cod”
_SHADE = re.compile(r"light|dark|(?:hell|dunkl)e[rnms]?", re.I)
# no product begins like this: “3 small, peeled and sliced”, “fresh or frozen with the juice”
_ADDITION = re.compile(r"\b(?:und|and|et|mit|with|con|avec|met|in|im|en|zum|zur|für|for|to|para|pour|per|voor|if|falls|"
                       r"nach|ohne|without|sans|senza|sin|zonder|"
                       r"under|over|on|at|by|about|from|vom|von|aus|auf|as|am|so|wie|of)\b", re.I)

# what may stand between “not” and “frozen” (“never been frozen”, “not previously frozen”), unlike “non-GMO frozen”
_HOW_FROZEN = (
    r"(?:\w+ly|\w+ment|\w+mente|before|been|yet|longer|quite|already|still|ever|pre|zuvor|wieder|zu|stark|"
    r"mehr|ganz|noch|vorher|vollständig|völlig|komplett|richtig|encore|été|plus|ancora|stat[oaie]|più|ya|aún|"
    r"todavía|sido|eerder|meer|helemaal|volledig)")
_NOT_FROZEN = re.compile(
    r"\b(?:nicht|nie|kein\w*|never|not|non?|niet|nooit|geen|nunca|jamais|pas|mai)[ -]"
    rf"(?:{_HOW_FROZEN}[ -]){{0,2}}{_SAID_FROZEN}\b", re.I)
_MAYBE_FROZEN = rf"\b(?:oder|or|ou|of(?!.*\bfrozen\b)|o)[ -]{_SAID_FROZEN}\b|\b{_SAID_FROZEN},? (?:oder|or|ou|of|o)\b"
_HALF_FROZEN = (
    r"\b(?:almost|nearly|casi|presque|quasi|bijna|leicht|halb|teilweise|half|lightly|partially|partly|slightly|"
    rf"semi|parcialmente|medio|partiellement|parzialmente|gedeeltelijk|deels)[ -]{_SAID_FROZEN}\b")
# one of the two in “TK- oder nicht gefrorener Spinat”, “not frozen or frozen peaches”: as good as fresh
_NOT_FROZEN_CHOICE = re.compile(
    rf"(?:(?<= oder )|(?<= or )|(?<= ou )|(?<= of )|(?<= o ))(?:{_NOT_FROZEN.pattern}|{_HALF_FROZEN})(?= [^\W\d_])|"
    rf"(?:{_NOT_FROZEN.pattern}|{_HALF_FROZEN})(?=,? (?:oder|or|ou|of|o) )", re.I)
# the other way to buy it in “surgelés (ou en boîte)”, “frozen or 1 can”, unlike “or canned tomatoes”
_A_CAN = (r"(?:aus der |de la |en |in |uit |\d+ |an? |eine |une |una )?"
          r"(?:(?:kleine|große) )?(?:dosen?|konserven?|cans?|canned|tins?|tinned|boîtes?|conserves?|latas?|"
          r"scatol(?:a|e|ett[ae])|lattin[ae]|blik)"
          r"(?=\s*(?:$|[,)]|(?:de|da|à|zu) \d))")
# “not frozen”, “frozen or fresh”, “partially frozen beef”: bought like any other
_NOT_SURELY_FROZEN = re.compile(
    rf"{_NOT_FROZEN.pattern}|{_MAYBE_FROZEN}|"
    rf"\bfast (?:{_FROZEN_GERMAN})\b|"          # but English “fast-frozen”
    rf"{_HALF_FROZEN}|"
    r"\b(?:frische[rnms]?|fresh|fresc\w+|fresch\w|frais|fraîches?|verse)\b|"
    rf"\b(?:oder|or|ou|o|of) {_A_CAN}|"
    # “oder frisch gepflückt”, but not “frisch gehackter TK-Spinat”
    r"\b(?:frisch|vers)\b(?! ge\w)|\b(?:oder|or|of) (?:frisch|freshly|vers)\b", re.I)
# behind “spinaci surgelati o …” still the same product: “molto freschi”, “frisch gepflückt”, “vom Markt”, unlike
# “bietole fresche”
_SAME_ONE = re.compile(
    r"^\s*(?:(?:sehr|ganz|very|really|muy|bien|très|molto|heel|erg|zeer) )?"
    r"(?:frische?[rsn]?|fresh|fresc\w+|fresch\w|frais|fraîches?|verse?)\s*$|\bfrisch\b|\bfresh(?:ly)? \w+ed\b|\bsame\b|"
    r"^\s*(?:(?:vom|von|from|du|del|dal|al|van|the|de|dem) ){1,2}(?:markt|market|marché|mercato|mercado)\b", re.I)
# frozen butter to grate: bought like any other
_BUTTER = re.compile(r"\b(?:butter|mantequilla|beurre|burro|boter)(?! beans)\b", re.I)


def _without_amount(text: str) -> str:
    """“500 g frischer” behind an “or”: “frischer”."""
    number = _A_NUMBER.match(text)
    if not number:
        return text.strip()
    unit = _UNIT_RE.match(text[number.end():])
    return text[number.end() + (unit.end() if unit else 0):].strip(" .")


# what may stand beside a food without naming another one, also where the catalogue knows it on its own
_A_CUT = re.compile(r"steak|filet|butternut", re.I)
# has the name of another food in its own
_ONLY_SOUNDS_ALIKE = re.compile(
    r"pineapple|(?:sinaas|aard|granaat)appel|(?:blumen|rosen|grün|chinas?)kohl|kohlrabi|(?:bloem|boeren|spruit)kool|"
    r"koolrabi|kichererbse|kikkererwt|erdnu|(?:kokos|muskat)nuss|coconut|peanut")
# “sweet potatoes”, “spring rolls”, “cherry pie”: another food than potatoes, rolls and cherries
_OWN_FOOD = re.compile(r"\b(?:sweet|spring|(?:pie|cake|tart|soup|juice|sauce|dumpling)s?)\b", re.I)


def _same_food(word: str, product: str) -> bool:
    """Does the product name the food of this word, if more or less closely (“Blattspinat”, “Spinat”)?"""
    one, compounds = word.casefold(), list_language() in ("de", "nl")

    def same(other: str) -> bool:
        # “Spinat” in “Blattspinat”; but a pineapple is no apple, and Mangold no mango
        inside = compounds and len(other) > 3 and abs(len(one) - len(other)) > 2 and (other in one or one in other)
        return _same_words(one, other) or (
            inside and _ONLY_SOUNDS_ALIKE.findall(one) == _ONLY_SOUNDS_ALIKE.findall(other))

    others = [other for other in product.casefold().split() if not _KIND.fullmatch(other)]
    rest = " ".join(other for other in others if not same(other) and not _A_CUT.match(other))
    # salmon and salmon fillets, unlike cherries and cherry tomatoes
    return any(same(other) for other in others) and not catalog_search(rest)


def _same_choice(one: str, other: str) -> bool:
    """The same food, whichever one names the cut: “salmon fillets or salmon”, not “sweet potatoes or potatoes”."""
    return _same_food(one, other) or (_same_food(other, one) and not _OWN_FOOD.search(one))


def _without_kinds(text: str) -> str:
    return " ".join(word for word in _kinds_before(text)[1].split() if not _KIND.fullmatch(word))


def _plain_frozen(text: str) -> str:
    return _UNFROZEN.sub("fresh", _FROZEN_COMPOUND.sub("", text))


def _all_frozen(text: str) -> bool:
    """Is every choice surely a frozen one (“TK- oder gefrorener Spinat”)?"""
    return all(_IS_FROZEN.search(choice) and not _NOT_SURELY_FROZEN.search(choice)
               for choice in re.split(_OR, text.replace("(", " "), flags=re.I))


def _left_open(line: str, name: str) -> bool:
    """May the product be bought fresh as well: “fresas congeladas o frescas”, “TK-Mango oder 500 g frische”?"""
    line = line.replace("(", " ")                                 # “frozen peaches (or fresh)”
    one = _without_kinds(re.split(_OR, name.replace("(", " "))[0])
    for choice in re.finditer(_OR, line):
        other = _without_amount(re.split(r"[,)]", line[choice.end():])[0])
        product = _without_kinds(_NOT_FROZEN.sub("", other))
        # “frozen or fresh qzxv”, unlike “large or small frozen qzxv”
        same = (not product or _same_words(one, product) or _same_choice(one, product)
                if one else _KEPT_OR_FROZEN.search(line[:choice.start()]))
        kinds = [*_kinds_before(other)[0], *other.split()]
        before = line[:choice.start()]
        # “large or small frozen qzxv”, unlike “chopped or frozen qzxv”
        for_both = (not _without_kinds(_without_amount(before)) and not _KEPT_OR_FROZEN.search(before)
                    and not _IS_FROZEN.match(other))
        only_frozen = (for_both or _all_frozen(before)) and _all_frozen(other)
        kept = any(_KEPT_OR_FROZEN.fullmatch(kind) for kind in kinds) or _SAME_ONE.search(other)
        if same and not only_frozen and kept:
            return True
    return False


def _with_frozen(line: str, name: str) -> str:
    """A product the catalogue does not know, with the word for frozen behind it (“sliced peaches, frozen”)."""
    said = re.search(rf"{re.escape(name)}(?P<how>{_behind(f'(?:{_FROZEN_GERMAN}|frozen)')})", line, re.I)
    if not said or _NOT_SURELY_FROZEN.search(line) or _left_open(line, name):
        return name
    return f"frozen {name}" if "frozen" in said["how"].lower() else f"TK-{_capital(name)}"


def _without_other_product(line: str, word: str) -> str:
    """The line up to the “or” that leads to another product than this one: “frozen spinach or fresh kale”."""
    for choice in re.finditer(_OR, line):
        before = re.split(r"[,(]", line[:choice.start()])[-1].split()
        behind = _NOT_FROZEN.sub("", _ADDITION.split(re.split(r"[,()]", line[choice.end():])[0])[0])
        kinds, product = _kinds_before(BEFORE_WORLD.sub("", _without_amount(behind)))
        # “frozen spinach or kale”, “espinacas congeladas o kale”, not “TK oder frisch gepflückt”
        unknown = (product and before and not _SAME_ONE.search(behind)
                   and not re.match(_A_CAN, line[choice.end():].strip(), re.I)
                   and (not _KIND.fullmatch(before[-1]) or not kinds and _kinds_before(" ".join(before))[1]))
        other, name = catalog_search(behind), " ".join(before[-2:]) if _A_CUT.match(word) else word    # “tuna steaks”
        if (other or unknown) and other != catalog_search(word) and not _same_choice(name, _without_kinds(product)):
            return line[:choice.start()]
    return line


def _frozen_name(line: str, part: str, word: str) -> str | None:
    """How a frozen product is written on the list (“TK-Himbeeren”, “Frozen spinach”), None if it is not a frozen one.

    line: the ingredient line, part: the product in it, word: the word of the catalogue found there (“beeren”)."""
    line = _without_other_product(line, word)
    if _all_frozen(line):                     # “frozen chopped spinach or frozen whole spinach”: frozen either way
        choices = re.split(_OR, line, flags=re.I)
        line = next((choice for choice in choices if word.casefold() in choice.casefold()), line)
    if not _FROZEN.search(line) or _NOT_SURELY_FROZEN.search(line) or _BUTTER.search(line):
        return None
    name = rf"(?P<name>[^\W\d_]*{re.escape(word)})\b"
    behind = _behind(f"(?:{_FROZEN_GERMAN}|frozen|{_FROZEN_AFTER})")
    front = re.search(rf"\b(?P<how>{_FROZEN_GERMAN}|{_FROZEN_BEFORE})[ -]?(?:[\w-]+ )?{name}", part, re.I)
    said = (front or re.search(rf"{name}(?: [\w-]+)? (?P<how>{_FROZEN_AFTER})\b", part, re.I)
            or re.search(rf"{name} (?P<how>{_FROZEN_GERMAN})$", part, re.I)        # “Brokkoli TK”
            or re.search(rf"{name}[^,(]*?(?P<how>{behind})", line, re.I))
    if not said:
        return None
    how = re.findall(r"\w+", said["how"].lower())[0]             # “ (frozen, thawed)”: “frozen”
    if re.fullmatch(_FROZEN_GERMAN, how):
        return "TK-" + _capital(said["name"])
    product = said["name"].lower()
    if how in ("diepvries", "bevroren"):
        return f"Diepvries {product}"
    return _capital(f"{how} {product}" if front or how == "frozen" else f"{product} {how}")


_WORD_ENDINGS = ("a", "e", "i", "o", "y", "s", "x", "n", "en", "er", "es", "he", "hi", "ia", "ies", "je", "jes", "tjes",
                 "eren")


def _word_stems(word: str) -> set[str]:
    """The word without accents and doubled letters, whole and without each ending of singular or plural it may have:
    “cipolla” and “cipolle”, “banaan” and “bananen”, “Apfel” and “Äpfel” have one in common."""
    letters = "".join(c for c in unicodedata.normalize("NFD", word.casefold()) if not unicodedata.combining(c))
    plain = re.sub(r"(.)\1", r"\1", letters)
    stems = {plain, *(plain.removesuffix(end) for end in _WORD_ENDINGS if len(plain) > len(end) + 1)}
    return {re.sub(r"v$", "f", stem) for stem in stems}           # “loaf”, “loaves”


def _same_words(one: str, other: str) -> bool:
    """Are two names the same but for singular and plural?"""
    pairs = itertools.zip_longest(re.findall(r"\w+", one), re.findall(r"\w+", other), fillvalue="")
    return all(_word_stems(a) & _word_stems(b) for a, b in pairs)


def _frozen_together(lines: list[dict[str, Any]]) -> str | None:
    """The frozen name for all lines of one product; None: written like the product that is not frozen."""
    names = {z.get("frozen") or "" for z in lines}
    if "" in names:
        return None                                       # fresh and frozen spinach
    if len(lines) > 1 and all(z["unit"] is None and (z["amount"] or 2) <= 1 for z in lines):
        return None                                       # one and one more: only the catalogue has the plural
    if not all(_same_words(max(names), name) for name in names):
        return None                                       # “TK-Himbeeren” and “TK-Erdbeeren” are both “beeren”
    most = max(lines, key=lambda z: (z["unit"] is None and (z["amount"] or 0) > 1, len(z["frozen"]), z["frozen"]))
    return str(most["frozen"])                            # “2 uova surgelate” has the plural, “1 uovo surgelato” not


def _frozen_plural(frozen: str, of: dict[str, Any], plural: str | None) -> str | None:
    """“TK-Zwiebeln” for “TK-Zwiebel” on a German list, None if the name stays as it was said: the catalogue has another
    word there (“TK-Himbeere”), a shorter one (“TK-Hähnchenbrüste”) or cannot read it back (“TK-Kürbisse”)."""
    product = frozen.removeprefix("TK-")
    if not plural or product == frozen or list_language() != "de" or entry_language(of) != "de":
        return None
    fits = len(plural) >= len(product) and _same_words(product, plural) and catalog_hits(plural)
    return f"TK-{_capital(plural)}" if fits else None


def _is_jar_liquid(name: str) -> bool:
    """Is it the liquid itself (“brine from the corn”, “olive brine”), not what lies in it?"""
    m = JAR_LIQUID.search(name)
    return m is not None and not _LIES_IN_IT.search(name[:m.start()]) and bool(_NAMES_ITS_SOURCE.match(name[m.end():]))


def _own_product(name: str, base: str) -> None:
    """Remember the base ingredient of a product that keeps its own name: the two share a section."""
    if len(VARIETY_BASE) > 5000:
        VARIETY_BASE.clear()
    VARIETY_BASE[name.lower()[:80]] = base


def _variety_before(text, word):
    """Word right in front of the catalogue word in the text (written together or as a word before) -> (variety, full name) or None."""
    t = re.sub(r"[^a-zäöüßñ\- ]", " ", text.lower())
    m = re.search(r"([a-zäöüßñ]*)" + re.escape(word.lower()), t)
    if not m:
        return None
    front = m.group(1)
    if front:                                       # “chilibohnen”
        variety = next((x for x in _VARIETY if front.endswith(x)), None)
        return (variety, front + word.lower()) if variety else None
    preceding = t[:m.start()].rstrip(" -").split()
    if preceding and preceding[-1] in _VARIETY:              # “chili bohnen”
        return preceding[-1], preceding[-1] + " " + word.lower()
    return None


_NUMBER_CHARS = set("0123456789.,½¼¾⅓⅔ ")
_LETTERS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")


def _drop_second_amount(s):
    """“1 lb / 500g beef mince” -> “1 lb beef mince” (the value after the slash is the same amount in other units)."""
    left, slash, right = s.partition("/")
    if not slash:
        return s
    first = left[:-1] if left.endswith(" ") else left
    core = first[:-1] if first.endswith(".") else first
    i = len(core)
    while i and core[i - 1] in _LETTERS:
        i -= 1
    number = core[:i - 1] if core[:i].endswith(" ") else core[:i]
    if i == len(core) or not number or not number[-1].isdecimal() \
            or not all(c.isdecimal() or c in _NUMBER_CHARS for c in number):
        return s
    k = 0
    while k < len(right) and right[k] in _NUMBER_CHARS:
        k += 1
    j = k
    while j < len(right) and right[j] in _LETTERS:
        j += 1
    if j < len(right) and right[j] == "." and j > k:
        j += 1
    w = j
    while w < len(right) and right[w].isspace():
        w += 1
    if k == 0 or j == k or w == j:
        return s
    return first + " " + right[w:]


def _without_brackets(s):
    """Replace every “(…)” by a space (without a regex: linear also for many unclosed brackets)."""
    out, i = [], 0
    while True:
        a = s.find("(", i)
        b = s.find(")", a) if a >= 0 else -1
        if b < 0:
            break
        out.append(s[i:a] + " ")
        i = b + 1
    out.append(s[i:])
    return "".join(out)


# Spanish “para” ends a name like “for” – but “pan(es) para hot dog” is the name of the rolls
_PARA = r"(?<!\b(?i:pan))(?<!\b(?i:panes)) para | para (?!(?i:hot[ -]?dog|perrito))"


def _kinds_before(text: str) -> tuple[list[str], str]:
    """The kinds a product is named with and the product: “große rote Zwiebeln” is (["große", "rote"], "Zwiebeln"). Word
    by word, as a pattern for all of them together would try every way to divide a long line."""
    words = re.sub(rf"\b({_SAID_FROZEN})-(?=\w)|\b(diepvries)(?=\w)", r"\1\2 ", text, flags=re.I).split()
    kinds: list[str] = []
    while words:
        size = next((n for n in (2, 1) if _KIND.fullmatch(" ".join(words[:n]).strip("-"))), 0)
        if not size:
            break
        kinds.append(" ".join(words[:size]).strip("-"))
        words = words[size:]
    return kinds, " ".join(words)


def _open_kinds(parts: list[str], kinds: list[list[str]]) -> tuple[list[str], bool]:
    """The kinds to buy of a choice such as “rote, gelbe oder grüne”: the first. Only a colour may come from a later one
    (“große, rote oder gelbe Zwiebeln”). And is it open whether to buy it frozen (“chopped or frozen”, “frozen chopped
    or canned”, not “frozen chopped or sliced”)?"""
    beside_or = [kinds[m // 2] for n in range(1, len(parts), 2) if parts[n] != "," for m in (n - 1, n + 1)]
    kept = any(_KEPT_OTHERWISE.fullmatch(kind) for some in kinds for kind in some)
    is_open = any(_IS_FROZEN.fullmatch(kind) for some in kinds for kind in some) and (
        kept or any(len(some) == 1 and _IS_FROZEN.fullmatch(some[0]) for some in beside_or)
        and not all(any(_IS_FROZEN.fullmatch(kind) for kind in some) for some in beside_or))      # “TK oder gefrorene”
    colours = [kind for some in kinds for kind in some if _KIND_COLOUR.fullmatch(kind)]
    first = [kind for kind in kinds[0] if not (is_open and (_IS_FROZEN.fullmatch(kind) or _SAME_ONE.search(kind)))]
    if kinds[-1] and _KEPT_OR_FROZEN.fullmatch(kinds[-1][0]):
        first += [kind for kind in kinds[-1][1:] if kind not in colours]       # “fresh or frozen ground beef”
    if kinds[0] and kinds[-1] and _SHADE.fullmatch(kinds[0][-1]) and _SHADE.fullmatch(kinds[-1][0]):
        first += kinds[-1][1:]                                # “light or dark brown sugar”
    if not is_open and not any(_IS_FROZEN.fullmatch(kind) for kind in first):
        first += [kind for kind in kinds[-1] if _IS_FROZEN.fullmatch(kind)]      # “large or small frozen dumplings”
    return (first if any(kind in colours for kind in first) else first + colours[:1]), is_open


def _first_dutch(line: str) -> str:
    """“spinazie of broccoli en zout” → “spinazie en zout”, unlike “juice of 1 lemon” on a Dutch list."""
    def chosen(food: str) -> str:
        choices = re.split(" of ", food, flags=re.I)
        both = [entry(catalog_search(x)) for x in choices[:2]]
        # one word that is not English is enough: “spinazie of broccoli”, “maïs of paprika”
        return choices[0] if all(both) and {*map(entry_language, both)} != {"en"} else food

    foods = _JOINED.split(line)
    foods[::2] = map(chosen, foods[::2])
    return "".join(foods)


def _first_choice(s: str, amount: float | None) -> str:
    """The first of “a, b oder c”. Is it only a kind (“rote oder grüne Paprika”), the product comes from behind the next
    kinds: “rote Paprika”; what a comma adds counts too: “chopped, frozen spinach” is frozen."""
    if list_language() == "nl":
        s = _first_dutch(s)
    parts = re.split(rf"({_OR_A_KIND}|,(?!\d))", s, flags=re.I)
    kinds: list[list[str]] = []
    product, counted = "", False
    while not product and 2 * len(kinds) < len(parts):
        text = parts[2 * len(kinds)]
        counted = counted or bool(kinds and _A_NUMBER.match(text))
        some, product = _kinds_before(_without_amount(text) if kinds else text)
        kinds.append(some)
        if not some:
            break
    last = 2 * len(kinds) - 2                                 # where the product stands
    named = (last and parts[last - 1] != "," or catalog_search(product)
             or re.search(r"\b[A-ZÄÖÜ]", product)
             or any(_IS_FROZEN.fullmatch(kind) for some in kinds for kind in some)
             or product.endswith("s") and not _GOES_ON.match(product)
             and all(_BEFORE_A_NAME.fullmatch(kind) for kind in kinds[-1]))
    in_a_container = counted and re.match(rf"(?:{_UNIT_RE.pattern[1:]}|heads?\b)", product, re.I)
    # “1 Orange oder 2 kleine Mandarinen”, unlike “2 orange oder rote Paprika”
    a_colour = not counted and any(parts[n] != "," for n in range(1, last, 2)) and _ORANGE_TOO.search(product)
    a_fruit = kinds[0] and (kinds[0][-1] == "Orange" or kinds[0][-1] == "orange" and not a_colour)
    no_product = amount is None or a_fruit or not product[:1].isalpha() or _ADDITION.match(product) or in_a_container
    if not (last and named and kinds[-1]) or no_product:
        first, *others = re.split(r",| oder | or |" + _world.OR, s)
        only_kinds = first and not _kinds_before(first)[1] and not _IS_FROZEN.search(first) and not a_fruit
        other = _without_amount(others[0]) if only_kinds and others and len(parts) > 1 and parts[1] != "," else ""
        # “weißer oder Apfelessig”, “black or kidney beans”; “Trockenhefe” is only known as “Hefe”
        base = next((word for word in K if len(word) > 3 and other.casefold().endswith(word)), first)
        return other if catalog_search(other) else base
    choice = max((n for n in range(1, last, 2) if parts[n] != ","), default=-1) + 1      # up to here one or the other
    words, is_open = _open_kinds(parts[:choice + 1], kinds) if choice else (kinds[0], False)
    words = words + [kind for some in kinds[choice // 2 + 1:] for kind in some]
    frozen = [] if is_open else [kind for kind in words if _IS_FROZEN.fullmatch(kind)][:1]
    colours = [kind for kind in words if _KIND_COLOUR.fullmatch(kind)]
    others = [kind for kind in words if kind not in colours and not _IS_FROZEN.fullmatch(kind)]
    if counted and amount == 1 and not catalog_search(product):
        # “1 große oder zwei kleine Mangos”; where the singular is not sure, as in “pastries”, the name stays
        product = re.sub(r"(?<=each)es$|(?<=o)es$|'s$|(?<=o)s$|(?<=[^n]a)s$", "", product)
    for corn in (f"{kind} {' '.join(more)}" for kind in frozen for more in ([product], [*others, product])):
        if any(pattern.search(corn) for pattern, _name in _CORN_FROZEN):
            return _frozen_corn(corn)                         # “frozen, yellow corn”, “frozen, whole kernel corn”
    # the order the catalogue knows: “peeled frozen ground beef”, “frozen red onions”
    plain = catalog_search(product)
    defining = [kind for kind in others if catalog_search(f"{kind} {product}") != plain]
    others = [kind for kind in others if kind not in defining]
    if frozen and re.fullmatch(_FROZEN_GERMAN, frozen[0], re.I):
        defining = [*defining, *frozen]                       # “gehackte TK-Tomaten”
        frozen = []
    return " ".join([*dict.fromkeys(others), *frozen, *dict.fromkeys(defining), *colours, product])


def _two_berries(s: str) -> str:
    """Short ways to write them: “Him- & Brombeeren” (both), “Him- oder Brombeeren” (the first)."""
    s = re.sub(r"\b(\w+-) ?(?:[&+/]|und/oder) ?(?=\w+beeren\b)", r"\1 und ", s)
    return re.sub(r"\b(\w+)- oder \w+(beeren)\b", r"\1\2", s)


_CAN = (r"(?:(?:konserven)?dosen?|gl[aä]s(?:er)?|konserven?|cans?|tins?|jars?|latas?|botes?|conserva|conserve|boîtes?|"
        r"bocal|bocaux|blik(?:ken|jes?)?|pot(?:ten|jes?)?|scatol[ae]|lattin[ae]|barattol[oi])\b")
_FEW_CANS = r"(?:an?|one|two|three|eine?|zwei|drei|une?|una|deux|dos|een|twee|due)"
_ABOUT = (r"(?:ca\.?|circa|etwa|ungefähr|je|jeweils|noch|ggf\.?|evtl\.?|about|approx\.?|approximately|environ|"
          r"unos|unas|aproximadamente|ongeveer)")
_CAN_SIZE = rf"(?:(?:oz|ounces?|g|ml)\b[\s.)-]*)?(?:{_SIZE_WORD} )?{_CAN}"
# “grüne Bohnen, 1 Dose (400 g)”, but not “Himbeeren, 1 Glas Sekt”
_CAN_BEHIND = (rf",\s+(?:[\d½¼¾]|{_FEW_CANS}\s)[\d\s.,/½¼¾x(-]*{_CAN_SIZE}(?:\s*\([^()]*\))?"
               r"(?:\W*(?:\d+|à|a|de|da|di|van|von|of|ca|je|each|g|kg|ml|oz|ounces?|and|und|et|y|e|en|"
               r"drained|rinsed|abgetropft|égoutté\w*|escurrid\w*|scolat\w*|uitgelekt)\b)*\W*(?:,|$)")
# the can right behind the count (“1 (14 oz) can …”), or said of the product (“… aus der Dose”, “… (Dose)”)
_IN_A_CAN = re.compile(
    rf"^(?:(?:{_ABOUT}|{_FEW_CANS})\s+)*[\d\s.,/½¼¾x(-]*{_CAN_SIZE}|{_CAN_BEHIND}|"
    r"\b(?:canned|tinned)\b|"
    rf"(?:\baus (?:der|dem|einer|einem) |\b(?:en|in|uit|de(?= lata)) (?:(?:an?|une?|una|een) )?|"
    rf"\((?:\d+ )?){_CAN}\)?\s*(?:,|$)", re.I)
# a choice or a “not” about the can itself, unlike “1 can …, drained or undrained” and “1 jar of …”
_MAYBE_A_CAN = re.compile(
    rf"(?:\b(?!(?:cans?|tins?|jars?) of\b){_CAN}|\bcanned|\btinned)\)?,?(?:{_OR})|"
    rf"(?:{_OR}|\b(?:nicht|kein\w*|not|non?|pas|niet)\b) ?(?:[^\W\d]+ ){{0,2}}(?:{_CAN}|canned|tinned)", re.I)
_EITHER_CAN = re.compile(rf"\b{_CAN}(?:{_OR})(?:\d+ )?(?={_CAN})", re.I)            # “1 Dose oder 1 Glas …”
# what a second food of the line begins with: an own count, or fresh where the other one is not
_JOINED = re.compile(rf"(\s+(?:und|and|{_world.AND})\s+|\s*[&+]\s*)", re.I)
_NEXT_FOOD = re.compile(rf"(\s+(?:und|and|{_world.AND})\s+|\s*[&+]\s*|,\s+)", re.I)
_OWN_COUNT = re.compile(
    rf"(?!\s*(?:\w+ )?{_CAN}\W*$)"                                # “judías verdes en una lata” is one food
    r"\s*(?:[\d½¼¾⅓⅔]|(?:an?|one|two|three|eine?n?|zwei|drei|un[aeo]?|deux|trois|dos|tres|due|tre|"
    r"een|twee|drie)\b)", re.I)
_FRESH_OR_FROZEN = re.compile(rf"\b(?:frisch|fresh|fresc|frais|fraîche|freschi?|verse?\b|{_SAID_FROZEN}\b)", re.I)


_MARKERS = "-–—•·●◦▪‣☐□✓* "                                    # of a list, in front of the ingredient


def _bare(line: str) -> str:
    """The line without the marker of a list and with the amount in front: “• Mais: 1 Dose” is “1 Dose Mais”."""
    line = line.lstrip(_MARKERS).strip()
    name, colon, rest = line.partition(":")
    rest = rest.lstrip()
    if colon and name and rest and not any(c.isdigit() for c in name) and _AMOUNT_RE.match(rest):
        return rest + " " + name
    return line


def _has_in_cans(text: str) -> bool | None:
    """Is the product bought fresh as well as in cans, such as berries? None: unknown."""
    e = entry(catalog_search(text))
    return bool(e.get("in_cans")) if e else None


def _own_part(name: str, line: str) -> str:
    """What the line says of this product alone, neither of a second food nor of another one to choose instead."""
    def is_it(text: str) -> bool:
        choices = (_foods(x)[1] for x in re.split(_OR, text, flags=re.I))
        return own in next(filter(any, choices), [])             # not “Tomaten” in “Tomatenmark”

    def names_it(text: str) -> bool:
        return name.lower() in text.lower()

    own = catalog_search(name) or name
    first, *others = _NEXT_FOOD.split(_NOT_FROZEN.sub("", _plain_frozen(_bare(line))))
    foods, kind = [first], _has_in_cans(first)
    for joint, food in zip(others[::2], others[1::2], strict=True):
        if "," in joint and not (_OWN_COUNT.match(food) and catalog_search(food)):
            foods[-1] += joint + food                            # “grüne Bohnen, abgetropft”, “Tomaten, 400 g”
            continue
        before, kind = kind, _has_in_cans(food)
        unlike = {before, kind} == {True, False} or _FRESH_OR_FROZEN.search(foods[-1] + joint + food)
        if unlike or _OWN_COUNT.match(food):
            foods.append(food)
        else:
            foods[-1] += joint + food                            # “1 Dose Erbsen und Möhren”: one can
    part = next(filter(is_it, foods), None) or next(filter(names_it, foods), line)
    first, *others = re.split(rf"({_OR})", part, flags=re.I)
    first_names_it = is_it(first) or names_it(first)
    for choice, other in zip(others[::2], others[1::2], strict=True):
        food = re.sub(rf"\b{_SAID_FROZEN}[ -]?", "", other, flags=re.I)
        if not first_names_it or not catalog_search(food):
            first += choice + other                              # “canned or frozen”, unlike “… oder TK-Spinat”
    return first.strip()


def _in_a_can(name: str, line: str) -> bool:
    """Does the line say the product comes in a can or a jar?"""
    part = _EITHER_CAN.sub("", _own_part(name, line))
    return bool(_IN_A_CAN.search(part)) and not _MAYBE_A_CAN.search(part) and not _FROZEN.search(part)


def _canned(key: str | None, name: str, line: str) -> str | None:
    """The key of the canned product where the catalogue keeps one apart from the fresh: “1 Dose grüne Bohnen”."""
    return (entry(key) or {}).get("canned", key) if _in_a_can(name, line) else key


_MINCED = re.compile(r"hack|gulasch|goulash|minced?\b|\bground\b|picada|hachée?|macinat|\btrita|gehakt", re.I)
_ANIMAL = re.compile(
    r"(?:(?:vom|de|di|van|ground|minced) )?(?:rinder?|schweine?|lamm|kalbs?|beef|pork|lamb|veal|ternera|cerdo|cordero|"
    r"b(?:oe|œ)uf|porc|agneau|veau|manzo|maiale|agnello|vitello|rund(?:er)?|varkens?|kalfs?)"
    r"(?:[ -]?(?:hack(?:fleisch)?|mince|gehakt))?", re.I)


def _foods(text: str) -> tuple[list[str], list[str | None]]:
    """The parts of “Salz und Pfeffer” and what the catalogue knows them as."""
    parts = [x.strip() for x in _JOINED.split(text)[::2]]
    return parts, [catalog_search(x) for x in parts]


def _with_mixes(text: str) -> list[str]:
    """The foods of a line, minced meat of two animals as one: “Hack Rind + Schwein + Zwiebeln” are two."""
    first, *others = _JOINED.split(text)
    foods = [first.strip()]
    for joint, food in zip(others[::2], map(str.strip, others[1::2]), strict=True):
        meat = section(catalog_search(foods[-1])) == MEAT and _ANIMAL.fullmatch(food)
        if meat and "+" in joint and _MINCED.search(f"{foods[-1]} {food}"):
            foods[-1] += f" + {food}"
        else:
            foods.append(food)
    return foods


def _without_extras(text: str) -> str:
    """Without “gehackt”, “klein”, “petits” …, unless the product is another one or unknown without them."""
    foods = _JOINED.split(text)
    if len(foods) > 1 and all(map(catalog_search, foods[::2])):
        foods[::2] = map(_without_extras, foods[::2])                     # “haricots verts et thym frais”
        return "".join(foods)
    short = re.sub(r"\s+", " ", AWAY_EN.sub(" ", AWAY.sub(" ", text))).strip(" .-")
    another = catalog_search(text) and catalog_search(text) != catalog_search(short)     # “gehackte Tomaten”
    return text if another else short


def split(line):
    """Split an ingredient line into amount, unit and name. Returns a list ("Salz und Pfeffer" = two)."""
    if is_heading(line):
        return []
    raw = re.sub(r"\s+", " ", str(line or "")[:400]).strip()      # recipes have no longer lines (regex run time)
    said = _plain_frozen(raw)
    s = brands.plain(said.lstrip(_MARKERS).strip(), list_language())    # “REWE Beste Wahl Butter” is butter on the list
    if not s:
        return []
    s = _bare(s)                                         # reads our own output form "Zucker: 40 g" back in
    s = _frozen_corn(_two_berries(s))
    amount, unit = None, None
    # “1 lb / 500g beef mince”, “800g / 28 oz can …”: the second value is the same amount
    s = _drop_second_amount(s)
    s = re.sub(r"^(?:ca\.?|circa|etwa|ungefähr)\s+(?=\d|[½⅓⅔¼¾⅛])", "", s, flags=re.I)   # “ca. 200 g”: the amount counts anyway
    s = _SIZE.sub(r"\1 ", s)
    times = re.match("^(" + _NUMBER + r")\s*[x×]\s*(?=\d)", s, re.I)     # “2 x 200 g” = 400 g, “1,5 x 200 g” = 300 g
    try:
        count = _number(times.group(1)) if times else None
    except ZeroDivisionError:             # “1 1/0 x 400 g”: no count, and no amount either
        times = count = None
    factor_times = 1 if count is None else count
    if times:
        s = s[times.end():]
    m = _AMOUNT_RE.match(s)
    if m:
        try:
            dotted = not LARGE_UNIT.match(s[m.end():])
            amount = max((_number(x, dotted) for x in m.groups() if x), default=None,     # range "2-3", “4 oder 2”: the larger
                         key=lambda x: -1 if x is None else x)
            if amount is not None:
                amount *= factor_times
            if amount is not None and not 0 <= amount <= 1_000_000:
                amount = None          # “999…9½ sugar” on the shared list must not break fill/scan/reminder
        except (ValueError, ZeroDivisionError, OverflowError):
            amount = None
        s = s[m.end():]
    s = re.sub(r"^(\w+)\((?:n|en|e|s|er)\)", r"\1", s)
    s = _SIZE_OF_UNIT.sub("", s)
    s = _BASKET.sub("Becher ", s)
    m = _UNIT_RE.match(s)
    if m and len(m.group(1)) > 3 and not _without_brackets(s[m.end():]).split(",")[0].strip(" ."):
        m = None                      # nothing behind it: “2 cloves” are the thing itself, no unit of nothing
    if m:
        word = m.group(1)
        # _UNIT_RE is made of the same patterns: one of them always fits
        unit, factor = next((uom, factor) for pattern, uom, factor in UNITS if re.fullmatch(pattern, word, re.I))
        if amount is not None:
            amount *= factor
        s = s[m.end():].lstrip(". ")
    if unit in ("g", "ml"):           # “400 g can chopped tomatoes”, “1 x 400g tin …”
        s = re.sub(r"^(?:cans?|tins?|jars?|packs?|packets?|bags?|tubs?|cartons?)\s+", "", s, flags=re.I)
    s = re.sub(r"^(?:of|a|an|the|some)\s+", "", s, flags=re.I)
    for _x in range(2):                   # “de la”, “d’”, “di”, “een” … in front of the product
        s = BEFORE_WORLD.sub("", s.strip())
    # remove brackets and additions
    s = _without_brackets(s)
    s = _first_choice(s, amount)
    s = re.split(r" zum | für (?!den)| for | to serve|" + _PARA + "| pour | per servire| voor ", s)[0]
    s = re.sub(r"^(?:von|vom|der|die|das)\s+", "", s.strip(), flags=re.I)
    without = bool(WITHOUT_AMOUNT.search(raw))
    s = re.sub(r"\s+", " ", WITHOUT_AMOUNT.sub(" ", s)).strip(" .-")
    s = _LIES_IN.sub("", s)
    s = _without_extras(s)
    parts = [s]
    both = _with_mixes(s)
    foods = [catalog_search(x) for x in both]
    if len(both) > 1 and all(foods) and len(set(foods)) > 1:
        parts = both
    res = []
    for t in parts:
        t = re.sub(r"\bmeat[ -]?loa(f|ves)\b", r"meat loa\1", t, flags=re.I)
        if amount is not None and not catalog_hits(t) and _left_open(said, t):      # “fresas congeladas o frescas”
            t = re.sub(rf"\b(\w+){_OR}\1$", r"\1", t, flags=re.I)        # “aardbeien of aardbeien”, its “verse” is gone
            t = re.sub(rf"{_OR}$", "", t + " ", flags=re.I)                     # “frozen peaches or not frozen”
            t = re.split(_OR_A_KIND, t, flags=re.I)[0]
            t = re.sub(rf"\b(?:{_SAID_FROZEN}\b[ -]?|diepvries(?=\w))", "", t, flags=re.I).strip()
        tr = catalog_hits(t)
        if re.search(r"\w- und \w+beeren\b", t):
            tr = None                                     # “Him- und Brombeeren”: both of them, with the one amount
        if t.lower() in PLURAL_ONLY:
            tr = (PLURAL_ONLY[t.lower()], PLURAL_ONLY[t.lower()], t.lower())
        key, mz = (tr[0], tr[2] if len(tr[2]) > len(tr[0]) else None) if tr else (None, None)
        if tr and tr[2] in ("loaf", "loaves") and _en.OTHER_LOAF.search(t):     # a meat loaf is no bread
            tr = key = mz = None
            t = re.sub(r"[ -]loa(?:f|ves)\b", " loaf", t, flags=re.I)
        if tr and tr[2] in _world.ROLLS:             # “4 broodjes”, “2 panini” are rolls, no loaves
            key, mz = _world.ROLLS[tr[2]]
        if key == "paprika" and (unit in ("EL", "TL", "Prise", "Msp") or re.search(r"edelsüß|rosenscharf|pulver|geräuchert|scharf", raw, re.I)):
            key, mz = "paprikapulver", None          # paprika by the teaspoon is a spice, not a pod
        if key in ("paprika", "paprikapulver") and list_language() not in ("de", "nl") and not re.search(r"schote", raw, re.I):
            key, mz = _world.PAPRIKA_SPICE.get(list_language(), "ground paprika"), None     # in English & co. “paprika” is the spice
        if key and tr and key not in ("paprikapulver", "ground paprika"):
            sd = _variety_before(t, tr[2])
            tr2 = catalog_hits(sd[1]) if sd else None
            if sd and not (tr2 and sd[0] in tr2[2]):   # if the catalogue knows the variety itself (Kräuterfrischkäse), keep it
                base = key
                key, mz = None, None                # “Chili Bohnen” are not kidney beans
                t = "-".join(w[:1].upper() + w[1:] for w in sd[1].split())     # “Chili-Bohnen”
                _own_product(t, base)
        if key in _en.SYNONYMS:
            key, mz = _en.SYNONYMS[key], None
        if key in _world.SYNONYMS.get(list_language(), {}):   # only those of the language of the list (German groups stay as they are)
            key, mz = _world.SYNONYMS[list_language()][key], None
        if key in ("gewürz", "gewürze") and len(t.split()) > 1:
            key, mz = None, None                    # “Chili con Carne Gewürz”: its own product, not “spice”
            t = re.sub(r"\s+", "-", t.strip()) if not re.search(r"-", t) else t.strip()
        liquid_of = key if key and _is_jar_liquid(t) else None
        if liquid_of:                               # “Lake vom Mais” is no corn
            _own_product(t, catalog_search(JAR_LIQUID.sub(" ", t)) or liquid_of)
            key, mz = None, None
        if not key and amount is None and not liquid_of:
            t = brands.plain(raw, list_language())   # unknown and without an amount (e.g. "Geschenk für Oma"): as it is
        elif not key and not liquid_of:
            t = _with_frozen(said, t)
        frozen = _frozen_name(said if len(parts) == 1 else t, t, tr[2]) if key and tr else None
        own = catalog_hits(frozen) if frozen else None
        if own and tr and own[0] != tr[0]:  # “Erbsen (TK)”: “TK-Erbsen” are a product of their own
            key, mz, frozen = own[0], None, None
        key = _canned(key, t, raw)
        res.append({"original": raw, "amount": None if without or len(parts) > 1 else amount,
                        "unit": None if without or len(parts) > 1 else unit,
                        "name": key or t.lower(), "display": display(key, t), "known": bool(key),
                        "liquid_of": liquid_of,     # the product a brine is named after
                        "frozen": frozen,           # the same product for pantry and scanner, but written “TK-…”
                        "mz": display(mz, mz) if mz else None})
    return res


def entry_lines(text):
    """An entry of the list in several units (“Reis: 200 g + 2 Tassen”) as one line per amount: read as a whole, only the
    first counts. Any other entry stays as it is."""
    name, _colon, rest = str(text or "")[:400].partition(":")
    amounts = [a.strip() for a in rest.split(" + ")]
    if len(amounts) < 2 or not name.strip() or any(c.isdigit() for c in name) or not all(_AMOUNT_RE.match(a) for a in amounts):
        return [text]
    return ["%s: %s" % (name.strip(), a) for a in amounts]


def _mz(e, name):
    """Plural of a catalogue entry in the language of the request (never the German one in another language)."""
    k = list_language()
    s = (e.get("spr") or {}).get(k)
    if s and s[0] == name:
        return s[1]
    if k in _world.LANGUAGES and entry_language(e) != k:
        return None
    return e.get("mz")


def _capital(word: str) -> str:
    """The word with a capital at the front (“tk-mais”: “TK-Mais”)."""
    start = 3 if word.startswith("tk-") else 0
    return word[:start].upper() + word[start:start + 1].upper() + word[start + 1:]


def display(key, text):
    if not key:
        return _capital(text.strip())
    german = _language() == "de"           # nouns with a capital; elsewhere only the first word
    return " ".join(_capital(w) if german or not i or w.startswith("tk-") else w for i, w in enumerate(key.split(" ")))


def _in_its_can(e: dict[str, Any], name: str) -> str:
    """The name behind “1 can”: “green beans”, not “canned green beans” once more."""
    return display(e["shown"], name) if "shown" in e else name


def _within_a_sentence(text: str, names: set[str | None]) -> str:
    """The names behind an amount in lower case, but not “TK-Mais” or “BBQ sauce”; the longest name goes first."""
    for name in sorted(filter(None, names), key=lambda x: (-len(x), x)):
        if not text.startswith(name) and not name[:2].isupper():
            text = re.sub(rf"([ ’]){re.escape(name)}", lambda m: m[1] + m[0][1].lower() + m[0][2:], text)
    return text


def staple(name, extra=None):
    """extra: dict name -> bool from the database (overrides the catalogue)."""
    if extra and name in extra:
        return extra[name]
    return False      # the pantry starts empty – everyone sets “always at home” themselves (the catalogue flag v is only a hint)


# “Fresh shortly before” (shopping.py): what keeps only a few days – meat and fish, bread and rolls, salad, fresh herbs
# and the short-lived dairy products (not butter, hard cheese or eggs)
FRESH_KEYS = {"salat", "petersilie", "milch", "sahne", "joghurt", "quark", "frischkäse", "kräuterfrischkäse",
              "ziegenfrischkäse", "mozzarella"}


# “1 Bund frischer Thymian”: splitting drops “frisch”, the name is the dried herb – the line still says it is fresh
_FRESH_WORD = re.compile(r"\b(?:frisch\w*|bund|zweige?|fresh|bunch|sprigs?)\b", re.I)


def fresh(name, original=""):
    """Does the ingredient keep only a few days? (original: the recipe line, for a fresh herb)"""
    if name in _world.ROLL_NAMES:
        return True
    _pattern()
    if (name or "") + " frisch" in WORD_TO_KEY and _FRESH_WORD.search(str(original or "")):
        name += " frisch"                                    # “thymian frisch” is a fresh herb, “thymian” the dried one
    key = name if name in K else WORD_TO_KEY.get(name) or VARIETY_BASE.get((name or "")[:80], "")   # “büffel-mozzarella”
    e = K.get(key)
    return e is not None and (e["a"] in (MEAT, BREAD) or e.get("base", key) in FRESH_KEYS)


def section(name, remembered=None):
    """Catalogue -> remembered from the AI -> rule. “Sonstiges” (other) from the AI only counts if no rule matches."""
    e = entry(name) or entry(VARIETY_BASE.get((name or "")[:80], ""))
    if e:
        return e["a"]
    if name in _world.ROLL_NAMES:
        return BREAD
    g = (remembered or {}).get(name)
    if g and g != ELSE:
        return g
    return section_rule(name) or g


_RULES = [   # (pattern in the name, section) – when the catalogue knows nothing and the AI does not answer (reliably)
    (r"rind|schwein|hähnchen|hühn|huhn|pute|geflügel|chicken|beef|speck|bacon|schinken|wurst|würst|salami|salsiccia|chorizo|"
     r"\bhack|\bmett\b|kass?ler|lamm|\bente\b|\bgans|hirsch|\breh|wild(?:schwein|fond)|ochse|kalb|leber|"
     r"fisch|lachs|thun|garnele|scampi|shrimp|muschel|calamar|kabeljau|zander|forelle|hering|matjes|"
     r"\bmeat loaf|\bpork|\blamb|turkey|\bveal|mince\b|sausage|\bham\b|\bfish|salmon|\bcod\b|prawn|tuna|steak", MEAT),
    (r"käse|quark|joghurt|sahne|schmand|crème|butter|milch|teig\b|teige\b|tofu|feta|mozzarella|ricotta|mascarpone|eier\b|"
     r"cheese|yog(?:h)?urt|\bcream\b|\bmilk\b|pastry|\beggs?\b", CHILLED),
    (r"gewürz|pulver\b|pfeffer|salz\b|kerne\b|nüsse|samen\b|zucker|backpulver|vanille|essig|öl\b|mehl\b|stärke|"
     r"spice|powder\b|seeds?\b|\bnuts?\b|sugar|vinegar|\boil\b|flour|extract|seasoning", SPICE),
    (r"dose|konserve|nudel|pasta|reis\b|bohnen|linsen|kichererbsen|flocken|sauce\b|soße\b|brühe|"
     r"\bcanned|\btinned|noodle|\brice\b|beans\b|lentils|chickpeas|stock\b|broth", DRY),
    (r"\btk\b|tiefkühl|gefroren|tiefgekühlt|\bfrozen\b|\bdiepvries|\bbevroren\b|"
     rf"\b(?:{_FROZEN_AFTER})\b", TK),
    (r"wein\b|saft\b|bier\b|wasser\b|sekt|likör|\brum\b|\bwine\b|juice|\bbeer\b|\bwater\b", GETR),
    (r"salat|kraut\b|kohl\b|beere|obst|gemüse|zwiebel|lauch|rübe|bete|pilz|kraut|minze|petersilie|salbei|kräuter\b|schote|"
     r"lettuce|salad|berr(?:y|ies)|fruit|vegetable|onion|\bleek|mushroom|herb|cabbage|kale|\bbeet|squash|pepper\b", OG),
]


def _for_the_freezer(name: str, pattern: str) -> bool:
    """“frozen qzxv or not frozen kale”, but not “qzxv, not frozen” or “frozen or fresh qzxv”."""
    name = _plain_frozen(name)
    first = re.split(_OR, name)[0]
    said = first if _NOT_FROZEN.search(first) else name             # “not frozen qzxv or frozen kale”
    return bool(re.search(pattern, _NOT_FROZEN.sub("", said))) and not _left_open(name, name)


def _by_the_can(z: dict[str, Any]) -> bool:
    """Is it counted in cans? One of two foods has lost its amount: “1 Dose Tomaten + 200 g grüne Bohnen”."""
    line = z.get("original", "")
    part = _own_part(z["name"], line) if z.get("unit") == "Dose" or z.get("amount") is None else _bare(line)
    if part == _bare(line):
        return z.get("unit") == "Dose"
    return any(x["unit"] == "Dose" for x in split(part))         # not the can of “1 Dose Ananas und 200 g Tomaten”


def line_section(z: dict[str, Any], remembered: dict[str, str] | None = None) -> str | None:
    """The section of one line: frozen and canned products stand apart from the fresh ones of the same name."""
    if z.get("frozen"):
        return TK
    fresh = section(z["name"], remembered)
    if (entry(z["name"]) or {}).get("in_cans"):
        canned = _in_a_can(z["name"], z.get("original", ""))       # “1 Glas Himbeeren”, but not “1 Glas Petersilie”
    else:
        canned = fresh == OG and _by_the_can(z)                    # “1 Dose Tomaten”
    return DRY if canned else fresh


def section_rule(name):
    n = (name or "").lower()
    return next((a for pattern, a in _RULES
                 if re.search(pattern, n) and (a != TK or _for_the_freezer(n, pattern))), None)


def is_spice(name):
    e = entry(name) or {}
    return bool(e.get("spice")) or bool(re.search(r"gewürz(mischung|zubereitung)?$", name or ""))


def kind_by(name):
    e = entry(name)
    return e.get("kind") if e else None


# millilitres per kitchen unit: the shopping list adds them up with these, and an AI rewrite of a line must keep
# the quantity by the same factors (ingredients_ai._keeps_amount)
UNIT_ML = {"EL": 15, "TL": 5, "Tasse": 150, "Schuss": 20, "Cup": 240}


def in_base(z):
    """(dimension, value): g, ml, stk:<word> or None (without an amount)."""
    e = entry(z["name"]) or {}
    m, uom = z["amount"], z["unit"]
    if m is None:
        return None, None
    if uom in ("g", "ml"):
        return uom, m
    if uom in ("EL", "TL", "Prise", "Msp", "Tasse", "Schuss", "Cup"):
        if uom == "Prise":
            return ("g", m * 0.5)
        if uom == "Msp":
            return ("g", m * 0.3)
        ml = UNIT_ML[uom] * m
        if e.get("tbsp"):
            return "g", ml / 15 * e["tbsp"]
        if uom == "Schuss" or re.search(_LIQUID, z["name"]):
            return "ml", ml
        return "stk:" + uom, m                   # cranberries, herbs …: “2 EL” instead of millilitres
    p = e.get("p")
    if uom in ("Becher", "Dose", "Packung", "Glas") and p:
        return p[1], m * p[0]
    if uom in (None, "Stück") and p and p[2] == "Stück":
        return p[1], m * p[0]
    if uom == "Zehe" and e.get("clove"):
        return "stk", m
    if uom in ("Blatt", "Stiel", "Zweig") and e.get("st"):
        return "stk", m / 12            # “4 Blätter Kopfsalat”, “3 Stiele Basilikum”: one head or bunch is enough
    if uom == "Kugel" and e.get("p"):
        return e["p"][1], m * e["p"][0]     # “1 Kugel Mozzarella” = 1 package
    if uom in (None, "Stück"):
        return "stk", m
    return "stk:" + uom, m


_LIQUID = (r"öl\b|essig|milch|sahne|sauce|soße|wein|wasser|brühe|fond|saft|sirup|likör|rum\b|sherry|kokosmilch|schnaps|sekt|bier|"
             r"\boil\b|vinegar|milk\b|cream\b|\bwine\b|water\b|stock\b|broth|juice|syrup|\bbeer\b")


def _round(value, step):
    return int(math.ceil(value / step - 1e-9) * step)


def _weight_text(dim, value):
    comma = "," if list_language() in ("de", "es", "fr", "nl", "it") else "."
    if value < 1000 and _round(value, 10 if value < 200 else 50) >= 1000:
        value = 1000                     # 953 g -> 1 kg instead of 1000 g
    if dim == "g":
        if value >= 1000:
            return ("%.1f kg" % (math.ceil(value / 100 - 1e-9) / 10)).replace(".0 ", " ").replace(".", comma)
        return "%d g" % _round(value, 10 if value < 200 else 50)
    if value >= 1000:
        return ("%.1f l" % (math.ceil(value / 100 - 1e-9) / 10)).replace(".0 ", " ").replace(".", comma)
    return "%d ml" % _round(value, 10 if value < 200 else 50)


def _number_text(x):
    x = math.ceil(x * 2 - 1e-9) / 2 if x < 3 else math.ceil(x - 1e-9)
    return ("%g" % x).replace(".5", "½").replace("0½", "½")


# German units with their plural (“2 Dosen Tomate”)
_MANY = {"Scheibe": "Scheiben", "Zweig": "Zweige", "Stange": "Stangen", "Knolle": "Knollen", "Prise": "Prisen", "Zehe": "Zehen",
         "Dose": "Dosen", "Packung": "Packungen", "Glas": "Gläser", "Tasse": "Tassen", "Kugel": "Kugeln", "Blatt": "Blätter",
         "Stiel": "Stiele", "Rolle": "Rollen"}


def _many(name, display):
    """The plural by rule for a line of the list – only if it is read back as the same product: “2 leches de coco” was
    milk at the next fill, “2 mozzarelle” became “2 mozzarelli”. Else the word stays as it is."""
    code = list_language()
    text = _world.plural(code, display) if code in _world.LANGUAGES else _en.plural(display)
    back = split("2 " + text)
    known = entry(name) is not None
    return text if len(back) == 1 and (back[0]["name"] == name if known else not back[0]["known"]) else display


def amount_bought(x):
    """(dimension, value) of an ingredient as the list counts it: potatoes by weight, onions by the piece, cream in millilitres."""
    dim, value = in_base(x)
    e = entry(x["name"]) or {}
    p = e.get("p")
    if dim in ("g", "ml") and p:
        return p[1], value
    if dim == "stk" and e.get("weigh"):
        return "g", value * e["st"]
    if dim == "g" and e.get("st", 0) > 1 and e.get("mz") and not e.get("weigh"):
        return "stk", value / e["st"]
    return dim, value


# units of a frozen product that are not turned into the package or bunch of the fresh one
_KEPT_WHEN_FROZEN = ("Becher", "Dose", "Packung", "Glas", "Blatt", "Stiel", "Zweig")


def summarize(ingredients):
    """List of split ingredients -> list {name, display, text}. Adds up equal ingredients."""
    groups: dict[str, dict[str, Any]] = {}
    lines: dict[str, list[dict[str, Any]]] = {}
    for z in ingredients:
        lines.setdefault(z["name"], []).append(z)
    for z in (z for same in lines.values() for z in same):
        g = groups.get(z["name"])
        if not g:
            g = groups[z["name"]] = {"display": z["display"], "sums": {}, "without": False, "raw": [], "mz": None,
                                     "recipes": [], "frozen": _frozen_together(lines[z["name"]]),
                                     "canned": all(line_section(x) == DRY for x in lines[z["name"]])}
        if z.get("recipe") and z["recipe"] not in g["recipes"]:
            g["recipes"].append(z["recipe"])
        g["mz"] = g["mz"] or z.get("mz")
        if g["frozen"] and z["amount"] and z["unit"] in _KEPT_WHEN_FROZEN:
            dim, value = "stk:" + z["unit"], z["amount"]      # frozen beans come in no can, frozen parsley in no bunch
        else:
            dim, value = in_base(z)
        if dim is None:
            g["without"] = True
            g["raw"].append(z["original"])
        else:
            g["sums"][dim] = g["sums"].get(dim, 0) + value
    res = []
    for name, g in groups.items():
        e = entry(name) or {}
        # “zucchine surgelate” has the plural already
        said_as_many = g["frozen"] and (_mz(e, name) or " ").lower() in g["frozen"].lower().split()
        if g["frozen"]:                  # no cans, no pieces instead of grams and no plural of the fresh product
            g.update(display=g["frozen"], mz=_frozen_plural(g["frozen"], e, _mz(e, name)))
            e = {"clove": e.get("clove")}
        main = WORD_TO_KEY.get(name) == name or name in K
        plural = (_mz(e, name) if main else None) or g["mz"] or g["display"]
        s = dict(g["sums"])
        p0 = e.get("p")
        if p0 and p0[1] == "ml" and "g" in s:          # “200 g Sahne” + “1 Becher Sahne”: grams ≈ millilitres
            s["ml"] = s.get("ml", 0) + s.pop("g")
        elif p0 and p0[1] == "g" and "ml" in s:        # “150 ml Joghurt” + “500 g Joghurt”
            s["g"] = s.get("g", 0) + s.pop("ml")
        if e.get("weigh") and "stk" in s:       # potatoes are bought by weight
            s["g"] = s.get("g", 0) + s.pop("stk") * e["st"]
        # convert grams into pieces if the ingredient is bought by the piece (onions, peppers ...)
        elif e.get("st") and not e.get("weigh") and "g" in s and e.get("mz") and e["st"] > 1:
            s["stk"] = s.get("stk", 0) + s.pop("g") / e["st"]
        parts = []
        package = None
        p = e.get("p")
        if p and e.get("round") and p[1] in s:
            n = max(1, math.ceil(s.pop(p[1]) / p[0] - 0.05))
            if p[2] == "Liter":
                parts.append("%d l" % n)
            elif _language() == "de":
                package = (n, "%s%s" % (p[2], "" if n == 1 or p[2] in ("Stück",) else
                                        {"Dose": "n", "Packung": "en", "Becher": "", "Glas": ""}.get(p[2], "")), "(je %d %s)" % (p[0], p[1]))
                parts.append("%d %s %s" % package)
            else:
                per = _world.PER.get(list_language()) or _t("(je %d %s)", "(%d %s each)")
                package = (n, _word("Packung" if p[2] == "Stück" else p[2], n), per % (p[0], p[1]))
                parts.append("%d %s %s" % package)
        for dim in ("g", "ml"):
            if dim in s:
                parts.append(_weight_text(dim, s.pop(dim)))
        if "stk" in s:
            n = s.pop("stk")
            if not e.get("clove"):
                n = max(1, math.ceil(n - 1e-9))      # you can only buy whole pieces
            if e.get("clove"):
                parts.append("%s %s" % (_number_text(n), _word("Zehe", n) if _language() != "de" else ("Zehe" if n <= 1 else "Zehen")))
            else:
                parts.append(_number_text(n))
        for dim, n in s.items():
            uom = dim.split(":", 1)[1]
            if _language() != "de":
                uom = _word(uom, n)
            elif n > 1:
                uom = _MANY.get(uom, uom)
            parts.append("%s %s" % (_number_text(n), uom))
        display = _mz(e, name) if e.get("weigh") and _mz(e, name) and main else g["display"]
        vb = _world.connector(list_language(), display)
        mz_text = plural
        if not parts:
            text = display
        elif len(parts) == 1 and re.match(r"^[\d½]+$", parts[0]) and e.get("mz") in ("Bund", "bunch"):
            text = "%s %s %s%s" % (parts[0], _word("Bund", float(parts[0].replace("½", ".5") or 0.5)) if e.get("mz") == "bunch"
                                   else "Bund", vb if e.get("mz") == "bunch" else "", display)   # “1 Bund Basilikum”, “1 manojo de albahaca”
        elif len(parts) == 1 and re.match(r"^[\d½]+$", parts[0]):
            n = float(parts[0].replace("½", ".5") or 0.5)
            mz_text = plural if n > 1 else display
            if n > 1 and mz_text == display and _language() != "de" and not said_as_many:
                mz_text = _many(name, display)
            text = "%s %s" % (parts[0], mz_text)
        elif len(parts) == 1 and package:
            display = _in_its_can(e, display)
            text = "%d %s %s%s %s" % (package[0], package[1], vb, display, package[2])
        elif len(parts) == 1 and re.match(r"^\d+ (Becher|Dosen?|Packung(?:en)?|Stück|Glas|Gläser|tubs?|cans?|packs?|pieces?|jars?|"
                                          + "|".join(re.escape(w) for d in _world.WORDS.values()
                                                     for k in ("Dose", "Packung", "Becher", "Glas", "Stück") for w in d[k]) + r")$", parts[0]):
            text = "%s %s%s" % (parts[0], vb, display)          # “1 Packung Yufkateig”, “1 paquete de masa de hojaldre”
        else:
            text = "%s: %s" % (display, " + ".join(parts))
        if is_spice(name):                 # spices are bought as a package – without “10 g”
            text = (_mz(e, name) if _mz(e, name) and main else None) or g["display"]
        if list_language() in ("fr", "it"):           # “huile d olive” -> “huile d’olive” (catalogue words have no apostrophe)
            text = re.sub(r"\b(d|l|dell|all|sott|nell)\s(?=[aeiouhéèêœ])", r"\1’", text, flags=re.I)
            display = re.sub(r"\b(d|l|dell|all|sott|nell)\s(?=[aeiouhéèêœ])", r"\1’", display, flags=re.I)
        if _language() != "de":                # English: “2 cans chopped tomatoes” (lower case within the sentence), capital at the front
            text = _within_a_sentence(text, {display, plural, mz_text, g["display"]})
            text = text[:1].upper() + text[1:]
        res.append({"name": name, "display": display, "text": text.strip(), "recipes": g["recipes"],
                    **({"section": TK} if g["frozen"] else
                       {"section": DRY} if g["canned"] and section(name) != DRY else {})})
    return res


def sort(entries, remembered=None):
    """entries: [{name, text}] -> sorted by section, with the section name."""
    for e in entries:
        e["section"] = e.get("section") or section(e["name"], remembered) or ELSE
    row = {a: i for i, a in enumerate(SECTIONS)}
    return sorted(entries, key=lambda e: (row.get(e["section"], 99), e["text"].lower()))


def _stem(w):
    """Rough word stem for comparing with step texts (“Zwiebeln”, “Zwiebelwürfel” -> “zwieb”)."""
    w = w.lower()
    return w[:max(4, min(len(w) - 1, 6))] if len(w) > 4 else w


_FILL = {"in", "im", "an", "am", "zu", "es", "ab", "um", "so", "da", "je", "ca", "el", "tl", "die", "der", "das", "den", "dem", "ein", "eine",
         "frisch", "gehackt", "gerieben", "klein", "groß", "etwas", "nach", "belieben", "packung", "stück", "dose", "becher",
          "prise", "bund", "zehe", "zehen", "gramm", "liter", "esslöffel", "teelöffel", "scheiben", "scheibe", "rewe", "bio",
          "beste", "wahl", "zum", "für", "und", "oder", "mit", "type"}
# words that describe the state of an ingredient, not the ingredient – they occur in many steps
_DESCRIBING = {"zimmerwarm", "zimmerwarme", "zimmertemperatur", "raumtemperatur", "weich", "weiche", "kalt", "kalte", "kaltes",
               "warm", "warme", "gesiebt", "gemahlen", "gemahlene", "geschmolzen", "geschmolzene", "flüssig", "flüssige",
               "größe", "groß", "große", "kleine", "mittelgroß", "mittelgroße", "fein", "feine", "grob", "grobe",
               "bestreichen", "optional", "ggf", "evtl", "softened", "melted", "large", "small", "medium", "room", "temperature",
               "chopped", "sifted", "ground", "zart", "zarte", "weichen", "fest", "feste", "fester", "softly", "tender"}


# hyphenated compounds that name a finished mixture, not the raw ingredient (“Mehl-Mischung”, “Butter-Zucker-Masse”)
# (only from the start of a word: without the lookbehind every letter of a long word is a new start – quadratic)
_MIXTURE = re.compile(r"(?<![a-zäöüß-])[a-zäöüß]+(?:-[a-zäöüß]+)*-(?:masse|mischung|teig|creme)\b")


STEP_LONG = 320          # longer steps (“the whole recipe in step 1”) are split at sentence ends …
STEP_PART = 250          # … into parts of about this length
_JOIN = "⁠"          # word joiner: no whitespace, so “z. B.” is never cut between its two letters
_TWO_LETTERS = re.compile(r"\b([zudo])\. ([a-zA-Z])\.")         # z. B., u. a., d. h., o. Ä.
_ABBREVIATION = re.compile(r"(?:\b[zudo]\.⁠?[a-zA-Z]\.|\b(?:ca|bzw|evtl|ggf|min|std|max|inkl|vgl|etc|bspw|usw|tl|el|gr|pkg|pck)\.)$",
                           re.I)


_SENTENCE_START = re.compile(r"[A-ZÄÖÜ0-9„\"(]")


def split_long(t):
    """A very long step -> several steps of whole sentences (about STEP_PART characters each), nothing left out.
    The one place for this: every recipe is shown with it (view_steps) – the stored steps stay as they are."""
    if len(t) <= STEP_LONG:
        return [t]
    pieces: list[list[str]] = []          # split after . ! ? – a sentence starts with a capital, a digit or a quote, else it goes on
    for x in re.split(r"(?<=[.!?])\s+", _TWO_LETTERS.sub(r"\1." + _JOIN + r"\2.", t)):
        if pieces and not _SENTENCE_START.match(x):
            pieces[-1].append(x)
        else:
            pieces.append([x])
    groups: list[list[str]] = []
    for x in (" ".join(p) for p in pieces):
        if groups and _ABBREVIATION.search(groups[-1][-1]):
            groups[-1].append(x)              # “ca. 5 Minuten”, “z. B. Rote Bete” is no sentence end
        else:
            groups.append([x])
    sentences = [" ".join(g) for g in groups]   # joined once: no growing sentence rescanned per fragment
    parts: list[str] = []
    for x in sentences:
        if parts and len(parts[-1]) + 1 + len(x) <= STEP_PART:
            parts[-1] += " " + x
        else:
            parts.append(x)
    if len(parts) > 1 and len(parts[-1]) < 60:     # no tiny last step: it goes to the part before
        last = parts.pop()
        parts[-1] += " " + last
    return [p.replace(_JOIN, " ") for p in parts]


STEP_MAX = 20000         # longest stored step: kept whole (no index shift for step pictures and notes), shown split
STEPS_MAX = 150          # steps a recipe keeps (its ingredients: LINES_MAX)


# trivia a recipe site appends to its last step (“Info: Chicken Tikka Masala is a British invention …”); only markers
# of background knowledge – “Tipp:”/“Hinweis:” often hold a real cooking hint and stay in the step
_INFO = re.compile(r"(?:^|(?<=[.!?…])\s+)(?:info|infos|wissenswert|gut zu wissen|schon gewusst|did you know|good to know|fun fact"
                   r"|le saviez-vous|bon à savoir|wist je dat|goed om te weten)\s?[:?]\s*", re.I)
# an “Info:” with a time or a temperature is still something to do (“Info: den Teig 2 Stunden kühlen”)
# numbers in words (also the teens and tens by their endings: “fifteen”, “fünfzehn”, “quinze”, “quindici”, “vijftien”)
_COUNT_WORD = (r"(?:zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|elf|zwölf|one|two|three|four|five|six|"
                r"seven|eight|nine|ten|eleven|twelve|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|quinze|"
                r"vingt|trente|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|quince|veinte|treinta|due|tre|"
                r"quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici|quindici|venti|trenta|twee|drie|vier|vijf|zes|zeven|"
                r"acht|negen|tien|elf|twaalf|vijftien|twintig|dertig|several|mehrere|einige|plusieurs|varias|varie|enkele|"
                r"(?:drei|vier|fünf|sech|sieb|acht|neun)zehn|zwanzig|dreißig|(?:vier|fünf|sech|sieb|acht|neun)zig|thirteen|"
                r"(?:four|fif|six|seven|eigh|nine)teen|(?:twen|thir|for|fif|six|seven|eigh|nine)ty|(?:veer|vijf|zes|zeven|tach|negen)tig)")
# … and the words for “one” that are also articles (“a minute”, “eine Stunde”) – only before a time unit
_NUMBER_WORD = r"(?:a|an|ein|eine|einen|einer|un|une|uno|una|een|" + _COUNT_WORD + ")"
_TO_DO = re.compile(r"[\d½¼¾⅓⅔⅛][\s-]*(?:min(?:\.|s|ütchen|ute[ns]?|utos?|uti|uut)?\b|std\b|stunden?\b|h\b|hrs?\b|hours?\b|heures?\b|"
                   r"uur\b|uren\b|horas?\b|ora\b|ore\b|sek(?:\.|unden?)?\b|sec(?:\.|s|onds?|ondes?|ondi|onden)?\b|seg(?:undos?)?\b|"
                   r"s\b|°|grad\b|grados?\b|gradi\b|degrees?\b|degrés?\b|graden\b|[FC]\b|tage?n?\b|days?\b|jours?\b|d[ií]as?\b|giorn[oi]\b|"
                   r"dag(?:en)?\b|wochen?\b|weeks?\b|semaines?\b|semanas?\b|settiman[ae]\b|weken?\b)"
                   # durations in words (“eine halbe Stunde”, “über Nacht”, “half an hour”)
                   r"|(?:halbe|eine|einer)\s+stunde|über\s+nacht|half\s+an\s+hour|an\s+hour|overnight|demi-heure|une\s+heure|"
                   r"toute\s+la\s+nuit|media\s+hora|una\s+hora|toda\s+la\s+noche|mezz['’]?ora|un['’]?ora|tutta\s+la\s+notte|"
                   r"half\s+uur|een\s+uur|een\s+nacht|"
                   # a number in words before a whole time unit (“two hours”, “zwei Stunden” – not “two oranges”)
                   r"\b" + _NUMBER_WORD + r"\s+(?:minut(?:e[ns]?|os?|i)|minuut|stunden?|hours?|heures?|horas?|ore|ora|uur|uren|tage?n?|"
                   r"days?|jours?|d[ií]as?|giorn[oi]|dag(?:en)?|wochen?|weeks?|semaines?|semanas?|settiman[ae]|nächte|nacht|nights?|"
                   r"nuits?|noches?|notte|nott[ei]|sekunden?|seconds?|segundos?|second[ei]|secondes?|seconden)\b", re.I)


# a stored step that is only a hint (“TIPP: Wichtig ist, sie nicht zu oft zu wenden …”): no step to cook, but a tip at
# the step before it (cooking mode and recipe show it to open, the print below that step)
_TIP = re.compile(r"^\W{0,3}(?:tipp?s?|hinweis|consejos?|astuces?|consigli[oi]?|suggerimento|let op)\s*(?:[:!]|[–-]\s)\s*", re.I)
# a closing wish of the author (“Ich wünsche Dir … guten Appetit”, “Viel Spaß beim Nachkochen!”): no step either – shown
# small below the steps like the trivia
# every sentence of the step must start with one (“Kartoffeln abgießen und guten Appetit!” stays a step)
_WISH = re.compile(r"^\W*(?:(?:ich|wir) wünsche|viel (?:spaß|freude)|lass(?:t)? (?:es )?(?:dir|euch)\b.*\bschmecken|(?:i|we) hope you (?:enjoy|like)|"
                   # short wishes only as the whole sentence (“Happy cooking, and remove the bay leaf …” is cooking text)
                   r"(?:enjoy(?:\s+(?:your meal|it))?|happy cooking|guten appetit|bon appétit|bonne dégustation|buen provecho|"
                   r"buon appetito|eet smakelijk|smakelijk eten)\s*(?:[.!]\s*)?$)", re.I)       # no nested spaces to backtrack (F4)
_WISH_MAX = 250          # a longer step is still cooking text, even if it ends with a wish


# a wish that goes on with something to do (“I hope you enjoy this, but remove the bay leaf …”, “…, and stir in 200 g
# cream”: an amount) is cooking text
_WISH_AND_MORE = re.compile(r"[;:\d½¼¾⅓⅔⅛]|\b" + _COUNT_WORD + r"\s+\w|\b(?:but|aber|mais|pero|ma|maar|then|dann|danach|puis|luego|poi|daarna|before|vorher|"
                            r"avant|antes|prima|voor)\b", re.I)


# … and it ends as a wish too (“… einen guten Appetit.”, “… viel Spaß beim Nachkochen!”, “I hope you enjoy it.”):
# “I hope you enjoy this soup, and stir in the cream.” ends with something to do
_WISH_END = re.compile(r"(?:guten appetit|viel (?:spaß|freude)(?:\s+beim\s+\w+)?|schmecken|(?:enjoy|like)(?:\s+(?:it|this|them|"
                       r"your meal|(?:the|this)\s+\w+))?|happy cooking|bon appétit|bonne dégustation|buen provecho|buon appetito|eet smakelijk|"
                       r"smakelijk eten)\W*$", re.I)


# a step that only points to the recipe page (“*Hinweis: Schaue dir das Rezept-Video + Schritt-für-Schritt-Fotos oben im
# Blog-Beitrag an!”, “Watch the video above”): nothing to cook – shown small below the steps like the trivia
# A step that only points to the recipe page (“*Hinweis: Schaue dir das Rezept-Video + Schritt-für-Schritt-Fotos oben im
# Blog-Beitrag an!”, “Watch the video above.”): nothing to cook – shown small below the steps like the trivia.
# The whole sentence must be exactly that: looking verb, small words, the media, its place on the page, done. Anything
# else (“Watch the dough rise (video above)”, “Watch the video above while kneading”) stays a step – in doubt, a step.
_SRC_LOOK = r"(?:schau(?:e|t|en)?|sieh(?:e|t)?|guck(?:e|t)?|watch|see|check\s+out|regarde[sz]?|voir|mira|guarda|bekijk|kijk)"
_SRC_FILL = (r"(?:dir|euch|sie|das|die|den|dem|the|our|my|this|these|those|le|la|les|el|los|las|il|lo|gli|de|het|"
             r"unser\w*|mein\w*|nuestr\w*|notre|nos|nostr\w*|onze|mijn|auch|also|gerne|unbedingt|mal|einfach)")
# one whole word holding a media word – matched one way only (a lookahead, then the word taken whole): "fotofotofoto"
# could otherwise match in as many ways as it holds media words, and a row of them in exponentially many (scan
# 2026-12-19 F2)
_SRC_MEDIA = r"(?=[\w-]*?(?:video|fotos?|photos?|bilder|blog|beitrag|post|artikel|article|articolo|art[íi]culo))[\w-]++"
_SRC_PLACE = (r"(?:(?:oben|unten|above|below|ci-dessus|ci-dessous|arriba|abajo|sopra|sotto|hierboven|hieronder)"
              r"(?:\s+(?:im|in the|on the|on my|dans l'|en el|nel|in het|op de|op mijn)\s*" + _SRC_MEDIA + r")?|"
              r"(?:im|in the|on the|on my|auf dem|auf meinem|dans l'|en el|nel|in het|op de|op mijn)\s*" + _SRC_MEDIA + r")")
_SOURCE_POINTER = re.compile(r"(?:(?:bitte|please|s'il vous plaît|por favor|per favore|graag)\s+)?" + _SRC_LOOK
                             + r"(?:\s+" + _SRC_FILL + r")*\s+" + _SRC_MEDIA
                             + r"(?:\s*[+&]\s*(?:" + _SRC_FILL + r"\s+)*" + _SRC_MEDIA + r")*\s+" + _SRC_PLACE
                             + r"(?:\s+(?:an|aan|at|out))?\s*[.!]*", re.I)


def _source_hint(s):
    """Only a pointer to the recipe page: every sentence is exactly a pointer (see _SOURCE_POINTER)."""
    text = _TIP.sub("", s, count=1).strip()
    sentences = [x.strip().lstrip("*-• ") for x in re.split(r"(?<=[.!?])\s+", text) if x.strip()]
    return 0 < len(s) <= _WISH_MAX and not _TO_DO.search(s) and not re.search(r"\d", s) and all(   # no amount, time, temperature
        len(re.findall(r"\w+", x)) <= 14 and _SOURCE_POINTER.fullmatch(x) for x in sentences)


def _kinds(steps, keep=()):
    """Per stored step: "step", "tip" (a hint for the step before it) or "wish" (a closing wish at the end).
    keep: stored steps with a picture or a note – they stay steps, so their picture and notes stay reachable."""
    # first a pointer to the recipe page, anywhere (never the only step) – then the tips see the steps that remain
    pointers = {i for i, s in enumerate(steps) if i not in keep and len(steps) > 1 and _source_hint(s)}
    kinds = []
    for i, s in enumerate(steps):
        if i in pointers:
            kinds.append("wish")
            continue
        # a tip with a time or temperature is still something to do (and gets its timer): it stays a step
        kinds.append("tip" if _TIP.match(s) and "step" in kinds and i not in keep and not _TO_DO.search(s) else "step")
    if "step" not in kinds:                         # only pointers (and tips): they stay steps – something to show
        return ["step" for _ in steps]
    for i in range(len(steps) - 1, 0, -1):          # wishes only at the end, and never the only step
        if kinds[i] == "tip" or i in pointers:      # a page pointer after the wish (“Recipe: example.org”) is no cooking
            continue
        if kinds[i] != "step" or len(steps[i]) > _WISH_MAX:      # long: cooking text – the patterns never see it (F4)
            break
        sentences = [x for x in re.split(r"(?<=[.!?])\s+", steps[i].strip()) if x]     # only wishes in it, no cooking
        wishes = sentences and all(_WISH.search(x) and _WISH_END.search(x) and not _WISH_AND_MORE.search(x) for x in sentences)
        if wishes and not _TO_DO.search(steps[i]) and "step" in kinds[:i] and i not in keep:
            kinds[i] = "wish"
            continue
        break
    return kinds


def after_steps(steps, rest):
    """What stands behind the last step, without closing wishes (“Guten Appetit! 😊”): it may be something to do, so it is kept."""
    kinds = _kinds([*steps, *(re.sub(r"[^\w\s.!?)]{1,10}\s*$", "", z).strip() or z for z in rest)])[len(steps):]
    return [z for z, k in zip(rest, kinds, strict=True) if k != "wish"]


def _trivia_at(last):
    """Where the trivia starts in the last cooking step – only after cooking text, and without a time or temperature."""
    m = _INFO.search(last)
    if not m or not last[:m.start()].strip() or _TO_DO.search(last[m.start():]):
        return None
    return m.start()


def _view(steps, keep=()):
    """(shown steps [(text, index of the stored step)], tips per shown step, info below the steps). The stored recipe is
    never changed (old recipes too, without migrating anything)."""
    steps = [str(s) for s in steps or []]
    kinds = _kinds(steps, keep)
    real = [i for i, k in enumerate(kinds) if k == "step"]
    texts = {i: steps[i] for i in real}
    info = []
    cut = _trivia_at(texts[real[-1]]) if real else None
    if cut is not None:
        info.append(texts[real[-1]][cut:].strip())
        texts[real[-1]] = texts[real[-1]][:cut].strip()
    info += [steps[i].strip() for i, k in enumerate(kinds) if k == "wish"]
    shown = [(p, i) for i in real for p in split_long(texts[i])]
    tips: list[list[str]] = [[] for _ in shown]
    for i, k in enumerate(kinds):
        if k == "tip":                                # to the last shown part of the cooking step before it
            before = max(j for j, (_t, o) in enumerate(shown) if o < i)
            tips[before].append(_TIP.sub("", steps[i], count=1).strip())
    return shown, tips, info


def view_steps(steps, keep=()):
    """Steps as shown (recipe, cooking mode, voice): [(text, index of the stored step)]. Long stored steps become
    several; a tip step goes to the step before it (see view_tips), trivia and closing wishes below the steps (see
    view_info)."""
    return _view(steps, keep)[0]


def view_tips(steps, keep=()):
    """Per shown step the tips that belong to it (“TIPP: nicht zu oft wenden” after the frying step)."""
    return _view(steps, keep)[1]


def mapped_view(steps, keep=()):
    """The shown steps for the ingredient mapping: tips are read with their step, the trivia with the last one, where
    the cooking mode shows it – a hint that names an ingredient (“Info: mit Sahne verdünnen”) lists it there."""
    shown, tips, info = _view(steps, keep)
    texts = [" ".join([t, *tp]) for (t, _o), tp in zip(shown, tips, strict=True)]
    if info and texts:
        texts[-1] = " ".join([texts[-1], *info])
    return texts


def view_info(steps, keep=()):
    """The trivia cut from the last step and the closing wishes. Nothing is lost: the recipe and the print show it below
    the steps, the cooking mode on its last step, the voice reads it with the last step."""
    return _view(steps, keep)[2]


# where a recipe as shown can carry an allergy mark (preferences.marks, print, voice)
MARKED_PARTS = ("ingredients", "steps", "info")


def view_fields(steps: list[str], keep: Collection[int] = ()) -> dict[str, Any]:
    """A recipe's steps as shown, the way the card gets them: view_origin is the index of the stored step (pictures and
    notes belong to it), view_info the trivia below the steps, view_tips the tips per shown step."""
    shown, tips, info = _view(steps, keep)
    return {"view_steps": [text for text, _stored in shown], "view_origin": [stored for _text, stored in shown],
            "view_info": info, "view_tips": tips}


# words that end the name of the dish in a title: “Chicken Tikka Masala | mit Basmati-Reis und Koriander”
_TITLE_END = {"mit", "und", "an", "auf", "aus", "im", "in", "nach", "vom", "von", "zu", "with", "and", "on", "from",
              "avec", "et", "au", "aux", "à", "met", "en", "op", "van"}


_ANY_WORD = re.compile(r"[^\W\d_]+")      # words of any language (“jalapeño”, “rôti”)
_NAME_MAX = 8                 # words of a dish's name that count; longer titles are a sentence, not a name


def _dish_name(title):
    """The words of the dish's name: the title up to the first linking word, comma or bracket (at most _NAME_MAX)."""
    words: list[str] = []
    for w in re.findall(_ANY_WORD.pattern + r"|[,(/]", str(title or "").lower()[:300]):
        if w in _TITLE_END or w in ",(/" or len(words) == _NAME_MAX:
            break
        words.append(w)
    return words


def _start(w):
    """The word as the mapping compares it (same beginning: “potato” – “potatoes”, see fits in step_mapping)."""
    return w[:5]


def _holds(line, name):
    """Whether an ingredient line is the dish itself: nothing but an amount and a unit before the whole name
    (“200 g Chicken Tikka Masala”, “1,5 EL Sweet Chili Sauce”) – not “Chicken-Tikka-Masala-Gewürz”, not “Gewürz für
    das Chicken Tikka Masala”. Notes in brackets and anything after a comma are left out; words compared by their
    beginnings, as _without_dish_name sees them."""
    if len(name) < 3:
        return False
    line, before = str(line)[:500], None
    while line != before:                         # a note (“für Chicken Tikka Masala (optional)”) is no name
        before, line = line, re.sub(r"\([^()]*\)", " ", line)     # innermost first; at most 250 rounds on 500 characters
    head = re.split(r",(?!\d)", line)[0].strip()            # “…, gehackt” is no name either; “1,5 EL” keeps its comma
    head = head.lstrip("-–•*· ")                             # a bullet (“- 200 g …”), as split takes it off
    amount = _AMOUNT_RE.match(head)
    head = head[amount.end():] if amount else head
    def named(t):
        return [_start(w) for w in _ANY_WORD.findall(t.lower())] == name
    unit = _UNIT_RE.match(head)                   # the name first: “Clove Infused Oil” starts with a unit word
    return named(head) or bool(unit and named(head[unit.end():].lstrip(". ")))


def _without_dish_name(text, name):
    """The step text without the whole name of the dish (“Chicken Tikka Masala anrichten” names the dish, not the
    garam masala) – only a name of three or more words, all of them in a row with nothing but spaces or hyphens
    between them. Parts of the name (“Garam Masala zugeben”) and two-word names (“Roast chicken until done”) stay:
    there the words are mostly the ingredient itself. name: the words' beginnings (_start)."""
    n = len(name)
    if n < 3:
        return text
    tokens = list(_ANY_WORD.finditer(text))
    words = [_start(t.group()) for t in tokens]
    def joined(a):                                  # only spaces or hyphens between word a and the next
        return not text[tokens[a].end():tokens[a + 1].start()].strip(" -")
    out, last, i = [], 0, 0
    while i <= len(words) - n:
        if words[i] == name[0] and words[i:i + n] == name and all(joined(k) for k in range(i, i + n - 1)):
            out.append(text[last:tokens[i].start()] + " ")
            last = tokens[i + n - 1].end()
            i += n
        else:
            i += 1
    return "".join(out) + text[last:]


MAPPING_WORK = 200_000             # fits() calls one step mapping may make
MAPPING_WORDS = 20_000             # different step words one mapping remembers (a real recipe has some hundred)
COMPONENTS_TEXT = 60_000           # characters of all steps step_components reads (a real recipe: some 10,000)
MIXTURE_WORDS = 500                # different “…-Teig”/“…-Masse” words one step mapping searches the list for


def step_mapping(ingredients_list, steps, title=""):
    """For every step the indices of the ingredients that occur in the step text.
    The distinctive words of the ingredient (catalogue name, display name, line) are compared with the words of the step:
    same word, same beginning (5 letters) or abbreviation (“Hack” -> “Hackfleisch”, “Zwiebelwürfel” -> “Zwiebel”).
    The whole dish's name from the title (three or more words) counts for no ingredient."""
    name = [_start(w) for w in _dish_name(title)]
    # the dish may itself be a listed ingredient (“Sweet Chili Sauce”): its name then maps to that line alone
    holders = [i for i, z in enumerate(ingredients_list) if not is_heading(z) and _holds(z, name)]
    words_per = []
    for z in ingredients_list:
        terms: set[str] = set()
        if is_heading(z):
            words_per.append(terms)
            continue
        for t in split(z):
            terms |= set(re.findall(r"[a-zäöüß]{2,}", (t["name"] + " " + t["display"]).lower()))
            _pattern()
            k = WORD_TO_KEY.get(t["name"], "")
            if k and k in t["name"]:          # “olivenöl” -> also “öl” (but not oregano -> collective spice name)
                terms.add(k)
            # olive oil, strawberries: the step often just says “Öl” or “Beeren”
            terms |= {kind for kind in ("öl", "beeren", "steak")
                      if t["name"].removesuffix("n").endswith(kind.removesuffix("n")) and not is_spice(t["name"])}
            if t["name"] in (*K["grüne bohnen"]["w"], "dosenbohnen"):
                terms.add("bohnen")                 # “Prinzessbohnen”
        # words of the line itself without notes in brackets; state words (“zimmerwarm”, “Größe M”) are dropped below
        line = str(z)[:500]                # bracket patterns below are quadratic on a crafted line of “((((…”
        line = re.sub(r"\([^)]*\)", " ", re.sub(r"\([^()]*\([^)]*\)[^)]*\)", " ", line))
        head, comma, _rest = line.partition(",")
        nouns = [w for w in re.findall(r"\b[A-ZÄÖÜ][a-zäöüß]{2,}", head) if w.lower() not in _DESCRIBING | _FILL]
        if comma and nouns:      # “Butter, zimmerwarm” – but “(Gemahlene|gemahlene), geschälte Mandeln” keeps all
            line = head
        terms |= set(re.findall(r"[a-zäöüß]{4,}", line.lower()))
        words_per.append({w for w in terms if w not in _FILL and w not in _DESCRIBING})

    def fits(w, z):
        if w == z:
            return True
        return w[:5] == z[:5] or z.startswith(w) or (len(z) >= 5 and w.startswith(z))

    # index instead of “every word with every word”: the same word or the same 4-letter beginning are the only candidates
    # the lines of a word as the bits of one number: a set of 200 lines per step word took 1.7 GB for a crafted recipe (F6)
    exact: dict[str, int] = {}
    begin: dict[str, dict[str, int]] = {}
    for i, ws in enumerate(words_per):
        for z in ws:
            exact[z] = exact.get(z, 0) | 1 << i
            if len(z) >= 4:
                begin.setdefault(z[:4], {})[z] = exact[z]     # each word once per beginning
    remembered: dict[str, int] = {}
    work = [0]                           # fits() calls so far: real recipes need a few thousand at most

    def hits(w):
        t = remembered.get(w)
        if t is None:
            t = exact.get(w, 0)
            bucket = begin.get(w[:4], {}) if len(w) >= 4 else {}
            # a crafted recipe (all words “aaaa…”, or many distinct ones against a full bucket) must not cost
            # seconds per view: buckets over 200 words, and any work past MAPPING_WORK, are left out (F39)
            if len(bucket) <= 200 and work[0] + len(bucket) <= MAPPING_WORK:
                work[0] += len(bucket)
                for z, i in bucket.items():
                    if fits(w, z):
                        t |= i
            if len(remembered) < MAPPING_WORDS:
                remembered[w] = t
        return t

    listed = " ".join(str(z).lower()[:500] for z in ingredients_list if not is_heading(z))

    looked: dict[str, bool] = {}

    def mixture(m):                    # “Nuss-Nougat-Creme” as a listed ingredient stays
        # each word searched in the list once, and only so many different ones per recipe: every search reads the whole
        # list (scan 2026-12-19 F9) – one past them counts as not listed
        w = m.group(0)
        if w not in looked:
            looked[w] = len(looked) < MIXTURE_WORDS and w in listed
        return w if looked[w] else " "

    res = []
    for s in steps:
        raw = str(s).lower()[:STEP_MAX]
        named = _without_dish_name(raw, name)          # the dish's name first: “Nuss-Nougat-Creme zugeben” may be it
        rest = _MIXTURE.sub(mixture, named)  # “die Mehl-Mischung unter die Butter-Zucker-Masse” is no raw flour or butter
        words = set(re.findall(r"[a-zäöüß]{2,}", rest)) - _FILL - _DESCRIBING     # “zart und mürbe” is no Zartbitter
        found = 0
        for w in words:
            found |= hits(w)
        idx = {i for i in range(len(words_per)) if found >> i & 1}
        if named != raw:                         # the dish's whole name was in the step: the lines that are it
            idx |= set(holders)
        res.append(sorted(idx))
    return res


# what a recipe makes in one step and uses in a later one (“die Marinade beiseitestellen” … “in der Marinade wenden”):
# nouns only – “dip”, “rub”, “glaze” or “crumble” are verbs in English steps too; no “pâte” (“pâtes” are noodles)
_MADE = ("marinade", "soße", "sosse", "sauce", "dressing", "teig", "füllung", "glasur", "creme", "mischung", "paste",
         "streusel", "topping", "sirup", "panade", "guss", "vinaigrette", "dough", "batter", "filling", "mixture",
         "syrup", "farce", "glaçage", "mélange", "appareil", "marinata", "salsa", "impasto", "ripieno", "glassa",
         "composto", "pastella", "marinada", "masa", "relleno", "glaseado", "mezcla", "aliño", "saus", "deeg", "vulling",
         "glazuur", "mengsel", "beslag")
# a mixture is made again and again (“die Eier-Mischung”, later “die Mischung”): the last one is meant, not the first
_MADE_ENDS: dict[int, dict[str, tuple[int, str, str]]] = {}     # length -> ending -> (rank, component, inflection)
for _r, (_m, _end) in enumerate((m, e) for m in _MADE for e in ("", "s", "n", "en")):
    _MADE_ENDS.setdefault(len(_m + _end), {}).setdefault(_m + _end, (_r, _m, _end))
_MADE_LENGTHS = sorted(_MADE_ENDS)
_MIXES = {"mischung", "mixture", "mélange", "mezcla", "mengsel", "composto"}
# words in front that are no part of a name (“Fleisch und Marinade”, “in der Sauce”)
_NO_NAME = {"und", "oder", "mit", "von", "vom", "zum", "zur", "für", "der", "die", "das", "den", "dem", "des", "ein", "eine",
            "einer", "einem", "in", "im", "am", "auf", "aus", "and", "or", "with", "of", "for", "the", "a", "an",
            "into", "to", "on", "de", "du", "la", "le", "les", "et", "ou", "avec", "dans", "con", "en", "el", "los",
            "las", "y", "il", "lo", "e", "nella", "van", "met", "het", "een", "op"}
_NOT_MADE = re.compile(r"steig(?:en|t|st)$|^(?:aus|ab|auf|zu)guss$")   # “aufsteigen” is no Teig, the “Ausguss” is the sink
# words that only describe a state, not which component it is: “fertige Sauce”, “hausgemachte Soße”, “homemade sauce” –
# colours and tastes stay part of the name (“white sauce” and “brown sauce” are two sauces)
_DESCRIBES = re.compile(r"(?:fertig|selbstgemacht|hausgemacht|frisch|kalt|warm|heiß|heiss|cremig|dick|dünn)(?:e[nmrs]?)?$|"
                        r"(?:ready|homemade|fresh|cold|warm|hot|creamy|thick|thin)$")
_COLOUR = re.compile(r"(?:weiß|weiss|braun|rot|grün|gelb|schwarz|hell|dunkel)(?:e[nmrs]?)?$|(?:white|brown|red|green|yellow|black|dark|light)$")
_JOINED_WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")    # “Käse-Sauce” stays one word: another sauce than “Tomaten-Sauce”


def _made_in(word):
    """The component a word of a step names and its own key: (“marinade”, “marinade”) for “Marinade”/“Marinaden”,
    (“marinade”, “joghurtmarinade”) for a compound – “Tomatensauce” and “Käsesauce” are two sauces. None if none."""
    if _NOT_MADE.search(word):
        return None
    # “Joghurtmarinaden” is the “Joghurtmarinade”: the word's last letters looked up – a few look-ups a word instead of
    # 180 comparisons, the first of _MADE winning as before (scan 2026-12-19 F10)
    best = min((_MADE_ENDS[n][word[-n:]] for n in _MADE_LENGTHS if word[-n:] in _MADE_ENDS[n]), default=None)
    if best is None:
        return None
    _rank, m, end = best
    return m, word[:len(word) - len(end)]


def _components_of(text, starts):
    """The components a text names: [(kind, key, name)]. A plain word gets the word of the list in front of it, with
    nothing but a space between (“tomato sauce”, “cheese sauce”): two words, one name, as a compound is one word."""
    text = str(text)[:5000]
    found, last = [], None
    for m in _JOINED_WORD.finditer(text):
        w = m.group()
        made = _made_in(w.lower())
        if made:
            kind, key = made
            if (key == kind and last and last.end() < m.start() and not text[last.end():m.start()].strip()
                    and len(last.group()) > 2 and last.group().lower() not in _NO_NAME
                    and (last.group().lower()[:5] in starts or _COLOUR.match(last.group().lower()))   # “brown sauce”
                    and not _UNIT_RE.fullmatch(last.group())                  # “1 Dose Sauce”: a can, no “can sauce”
                    and not _DESCRIBES.match(last.group().lower())           # “fertige Sauce” is still a sauce
                    and not _made_in(last.group().lower())):
                front = last.group().lower()
                front = re.sub(r"^((?:weiß|weiss|braun|rot|grün|gelb|schwarz|hell|dunkel))e[nmrs]?$", r"\1", front)   # “weißen” = “weiße”
                key, w = f"{front} {kind}", f"{last.group()} {w}"
            found.append((kind, re.sub(r"[-\s]", "", key), w[:1].upper() + w[1:]))   # “Soja-Sauce” is the “Sojasauce”
        last = m
    return found


def step_components(ingredients_list, steps):
    """For every shown step the components made in an earlier step that it uses again: [[{"name", "step"}]], step =
    index of the step naming it before (where it is made; for a mixture the last such step), name = the word as written
    there (“Joghurtmarinade”). A component of the ingredient list is bought, not made (“Sojasauce”, “soy sauce”,
    “200 ml Soße”); headings (“## Für die Marinade”) and notes (“… für die Sauce”) of the list name no purchase.
    A plain word (“die Sauce”) points to the one component of its kind named so far – with two (“Tomatensauce”,
    “Käsesauce”), or after a bought one was named in a step (“Tomatensauce erhitzen”), it is left out."""
    names = [re.split(r"\b(?:für|for|pour|per|para|voor|zum|zur|to|at|as|nach|à|au|al)\b",
                      re.split(r",(?!\d)", re.sub(r"\([^)]*\)", " ", str(z)[:500]))[0], maxsplit=1)[0]
             for z in ingredients_list or [] if not is_heading(z)]
    starts = {w.lower()[:5] for z in names for w in _JOINED_WORD.findall(z)}
    bought_found = [c for z in names for c in _components_of(z, starts)]
    bought = {key for _kind, key, _name in bought_found}
    used_bought: set[str] = set()                   # kinds of which a bought one was named in a step
    first: dict[str, tuple[int, str]] = {}
    kinds: dict[str, list[str]] = {}
    out: list[list[dict]] = []
    budget = COMPONENTS_TEXT
    for j, text in enumerate(steps or []):
        here: list[dict] = []
        seen: set[str] = set()
        # all steps together are read up to a limit: split into many short parts a long step would multiply the
        # 5,000-character limit of one part (scan 2026-12-19 F10)
        budget -= min(len(str(text)), 5000)
        if budget < 0:
            out.append(here)
            continue
        for kind, key, name in _components_of(text, starts):
            if key in bought:
                used_bought.add(kind)
                continue
            if key == kind and (kind in used_bought or len(kinds.get(kind, ())) > 1):   # “die Sauce”: which one?
                continue
            if key == kind and kind in kinds:            # “die Sauce”: the one sauce so far
                key = kinds[kind][0]
            if key in seen:
                continue
            seen.add(key)
            if key not in first:
                first[key] = (j, name)
                kinds.setdefault(kind, []).append(key)
                continue
            here.append({"name": first[key][1], "step": first[key][0]})
            if kind in _MIXES:
                first[key] = (j, first[key][1])           # the next “Mischung” is this one
        out.append(here)
    return out
