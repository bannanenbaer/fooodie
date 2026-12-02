"""Zutaten: Zeilen zerlegen, gleiche Zutaten zusammenrechnen, in einkaufbare Mengen umrechnen,
Supermarkt-Abteilung zuordnen und Vorrat erkennen.

Eine Zeile wie "2 EL Zucker" wird zu {"menge": 2, "einheit": "EL", "name": "zucker"}.
Der Katalog unten kennt typische Zutaten mit Abteilung, Vorrat-Kennung, Löffelgewicht und Packungsgröße.
"""
import functools
import os
import math
import re

SECTIONS = [
    "Obst & Gemüse", "Brot & Backwaren", "Kühlregal", "Fleisch & Fisch", "Nudeln, Reis & Konserven",
    "Backen & Gewürze", "Getränke", "Tiefkühl", "Drogerie & Haushalt", "Sonstiges",
]
OG, BREAD, CHILLED, MEAT, DRY, SPICE, GETR, TK, DRUGSTORE, ELSE = SECTIONS

# name: dict(a=Abteilung, w=weitere Wörter, v=Vorrat, el=Gramm je EL (sonst ml), st=Gramm je Stück,
#            p=(Packungsmenge, Basiseinheit g/ml, Packungswort), mz=Mehrzahl, art=fleisch/fisch/kartoffel/nudeln/reis)
K = {}


def _k(names, a, **x):
    names = names.split("|")
    K[names[0]] = dict(a=a, w=names, **x)


# Obst & Gemüse
_k("zwiebel|zwiebeln|schalotte|schalotten|gemüsezwiebel", OG, st=80, mz="Zwiebeln")
_k("rote zwiebel|rote zwiebeln", OG, st=80, mz="rote Zwiebeln")
_k("frühlingszwiebel|frühlingszwiebeln|lauchzwiebel|lauchzwiebeln", OG, st=20, mz="Frühlingszwiebeln")
_k("knoblauch|knoblauchzehe|knoblauchzehen", OG, st=4, mz="Zehen Knoblauch", clove=True)
_k("kartoffel|kartoffeln|drillinge|süßkartoffel|süßkartoffeln", OG, st=100, mz="Kartoffeln", kind="kartoffel", weigh=True)
_k("karotte|karotten|möhre|möhren|mohrrübe", OG, st=80, mz="Möhren")
_k("tomate|tomaten|cocktailtomaten|kirschtomaten|cherrytomaten|rispentomaten", OG, st=80, mz="Tomaten")
_k("paprika|paprikaschote|paprikaschoten", OG, st=150, mz="Paprika", one=True)
_k("zucchini", OG, st=250, mz="Zucchini")
_k("aubergine|auberginen", OG, st=300, mz="Auberginen")
_k("gurke|gurken|salatgurke", OG, st=400, mz="Gurken")
_k("lauch|porree", OG, st=250, mz="Stangen Lauch")
_k("sellerie|staudensellerie|knollensellerie", OG)
_k("brokkoli|broccoli", OG, st=400, mz="Brokkoli")
_k("blumenkohl", OG, st=800, mz="Blumenkohl")
_k("weißkohl|spitzkohl|wirsing|rotkohl|kohl", OG, st=1000, mz="Kohlköpfe")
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
_k("petersilie|schnittlauch|basilikum|dill|koriander|minze|thymian frisch|rosmarin frisch|salbei|estragon|kerbel|"
   "zitronenmelisse|liebstöckel|bärlauch|kresse", OG, st=1, mz="Bund")
_k("radieschen", OG, st=1, mz="Bund Radieschen")
_k("mais", DRY, p=(285, "g", "Dose"), round=True)
# Brot & Backwaren
_k("brot|brötchen|toast|toastbrot|baguette|fladenbrot|burger buns|burgerbrötchen|tortilla|tortillas|wraps", BREAD, st=1, mz="Stück")
_k("semmelbrösel|paniermehl", SPICE, tbsp=8)
# Kühlregal
_k("milch|vollmilch", CHILLED, p=(1000, "ml", "Liter"), round=True)
_k("sahne|schlagsahne|kochsahne|schmand|crème fraîche|creme fraiche|saure sahne", CHILLED, p=(200, "ml", "Becher"), round=True)
_k("butter", CHILLED, tbsp=15, p=(250, "g", "Stück"), round=True)
_k("joghurt|naturjoghurt|griechischer joghurt", CHILLED, p=(500, "g", "Becher"), round=True)
_k("quark|magerquark|speisequark", CHILLED, p=(250, "g", "Becher"), round=True)
_k("frischkäse", CHILLED, p=(200, "g", "Packung"), round=True)
_k("ziegenfrischkäse|ziegenkäse|ziegenkäserolle", CHILLED, one=True, mz="Ziegenfrischkäse")    # eigene Ware, nicht „Frischkäse“
_k("kräuterfrischkäse", CHILLED, p=(200, "g", "Packung"), round=True)
_k("yufkateig|yufka|filoteig|blätterteig|pizzateig|strudelteig|quicheteig|mürbeteig", CHILLED)
_k("ei|eier", CHILLED, st=1, mz="Eier")
_k("käse|gouda|emmentaler|cheddar|bergkäse|reibekäse|geriebener käse|gratinkäse", CHILLED, p=(200, "g", "Packung"), round=True)
_k("mozzarella", CHILLED, p=(125, "g", "Packung"), round=True)
_k("parmesan|grana padano|pecorino", CHILLED)
_k("feta|schafskäse|hirtenkäse", CHILLED, p=(200, "g", "Packung"), round=True)
_k("schinken|kochschinken|speck|bacon|schinkenwürfel|speckwürfel|salami|chorizo", CHILLED, kind="meat")
_k("tofu", CHILLED)
_k("hefe|frischhefe", CHILLED)
# Fleisch & Fisch
_k("hackfleisch|hack|rinderhack|gemischtes hack|gehacktes", MEAT, kind="meat", one=True)
_k("hähnchenbrust|hähnchenbrüste|hähnchenbrustfilet|hähnchenbrustfilets|hühnerbrust|hühnerbrüste|hähnchenfilet|hähnchenfilets",
   MEAT, kind="meat", one=True, mz="Hähnchenbrust")      # alles dieselbe Ware
_k("hähnchen|hähnchenschenkel|hähnchenkeulen|hühnchen|huhn|suppenhuhn|pute|putenbrust|putenschnitzel|geflügel", MEAT, kind="meat")
_k("rind|rindfleisch|rindergulasch|gulasch|rinderhüfte|steak|roastbeef|rinderbrust", MEAT, kind="meat")
_k("schwein|schweinefleisch|schweinenacken|schnitzel|kotelett|schweinefilet|schweinebauch|kasseler|kassler|gyros", MEAT, kind="meat")
_k("wurst|würstchen|bratwurst|currywurst|wiener|bockwurst|mettwurst", MEAT, kind="meat")
_k("lamm|lammfleisch|wild|ente|entenbrust", MEAT, kind="meat")
_k("lachs|lachsfilet|fisch|fischfilet|seelachs|kabeljau|thunfisch|garnelen|shrimps|forelle", MEAT, kind="fish")
# Nudeln, Reis, Konserven
_k("nudeln|spaghetti|penne|fusilli|tagliatelle|lasagneplatten|makkaroni|spätzle|gnocchi|bandnudeln|farfalle|rigatoni|eiernudeln|mie-nudeln|glasnudeln|reisnudeln", DRY, p=(500, "g", "Packung"), round=True, kind="nudeln")
_k("reis|basmatireis|jasminreis|risottoreis|langkornreis|milchreis", DRY, kind="reis")
_k("couscous|bulgur|quinoa|linsen|rote linsen", DRY)
_k("gehackte tomaten|stückige tomaten|passierte tomaten|tomaten aus der dose|dosentomaten|geschälte tomaten|passata", DRY, p=(400, "g", "Dose"), round=True, one=True)
_k("tomatenmark", DRY, tbsp=15)
_k("kidneybohnen|bohnen|weiße bohnen|kichererbsen", DRY, p=(400, "g", "Dose"), round=True)
_k("kokosmilch", DRY, p=(400, "ml", "Dose"), round=True)
_k("brühe|gemüsebrühe|hühnerbrühe|rinderbrühe|fond|brühwürfel", SPICE, v=True)
_k("sojasauce|sojasoße|ketchup|senf|mayonnaise|worcestersauce", DRY, tbsp=15)
_k("essig|balsamico|weißweinessig|apfelessig", SPICE, v=True)
_k("honig|marmelade|ahornsirup", DRY, tbsp=20)
# Backen & Gewürze (meist Vorrat)
_k("salz|meersalz|jodsalz", SPICE, v=True, tbsp=18, one=True, spice=True, mz="Salz")
_k("pfeffer|schwarzer pfeffer", SPICE, v=True, tbsp=7, one=True, spice=True, mz="Pfeffer")
_k("zucker|brauner zucker|puderzucker|rohrzucker", SPICE, v=True, tbsp=12)
_k("vanillezucker", SPICE, v=True)
_k("mehl|weizenmehl|dinkelmehl|speisestärke|stärke|maisstärke", SPICE, v=True, tbsp=10)
_k("öl|rapsöl|sonnenblumenöl|pflanzenöl|bratöl|speiseöl", SPICE, v=True, one=True)     # alles „Öl“
_k("olivenöl", SPICE, v=True)
_k("sesamöl", SPICE, v=True)
_k("backpulver|natron", SPICE, v=True)
# Gewürze: auf der Liste ohne Menge (man kauft eine Packung, keine „10 g“) – gewuerz=True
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
# Getränke
_k("wein|weißwein|rotwein|bier|wasser|mineralwasser|saft|orangensaft|apfelsaft", GETR)
# Tiefkühl
_k("erbsen|tk-erbsen|tiefkühlerbsen|tk-gemüse|rahmspinat|pommes|fischstäbchen|tk-beeren|beeren", TK)
# Drogerie
_k("backpapier|alufolie|frischhaltefolie|spülmittel|küchenrolle|toilettenpapier|müllbeutel|zahnpasta|shampoo|duschgel", DRUGSTORE)

import ingredients_en as _en
import ingredients_world as _world

CATALOG_LANGUAGES = ("de", "en") + tuple(_world.LANGUAGES)


def _language():
    try:
        import i18n
        return i18n.language()
    except Exception:  # noqa: BLE001
        return "de"


def _cat():
    """Sprache, in der die Einkaufsliste rechnet und schreibt (Sprachen ohne eigenen Katalog: englisch)."""
    s = _language()
    return s if s in CATALOG_LANGUAGES else "en"


def _long(e):
    return e.get("sp") or ("en" if e.get("en") else "de")


def _t(de, en):
    """Text in der Sprache der Anfrage: deutsch, englisch oder (über die Übersetzung) eine andere Sprache."""
    if _language() == "de":
        return de
    import i18n
    return i18n._(en)


def _word(de, n=1):
    """Einheit/Packungswort in der Sprache der Anfrage („Dose“ -> „can“/„cans“, „lata“/„latas“)."""
    if _language() == "de":
        return de
    w = _world.WORDS.get(_cat(), {}).get(de)
    if w:
        return w[0 if n <= 1 else 1]
    if de not in _en.WORDS:
        return de
    e = _en.WORDS[de][0 if n <= 1 else 1]
    import i18n
    return i18n._(e)


def section_display(a):
    """Name der Abteilung für die Anzeige (intern bleiben die deutschen Namen)."""
    if _language() == "de":
        return a
    if a in _world.SECTIONS.get(_cat(), {}):
        return _world.SECTIONS[_cat()][a]
    if a not in _en.SECTIONS:
        return a
    import i18n
    return i18n._(_en.SECTIONS[a])


for _de, _words, _mz, _extra in _en.ENTRIES:
    _base = dict(K[_de])
    _w = _words.split("|")
    if _w[0] in K:                     # gleiches Wort in beiden Sprachen („zucchini“, „butter“): nur Wörter ergänzen
        K[_w[0]]["w"] = K[_w[0]]["w"] + [x for x in _w if x not in K[_w[0]]["w"]]
        continue
    _base.update(w=_w, whole=True, en=True, **_extra)
    _base.pop("mz", None)
    if _mz:
        _base["mz"] = _mz
    K[_w[0]] = _base

for _code, _items in _world.LANGUAGES.items():          # Spanisch, Französisch, Niederländisch, Italienisch
    for _de, _words, _mz, _extra in _items:
        _w = _words.split("|")
        if _w[0] in K:                 # gleiches Wort wie in einer anderen Sprache („tomate“, „pasta“): Wörter ergänzen,
            K[_w[0]]["w"] = K[_w[0]]["w"] + [x for x in _w if x not in K[_w[0]]["w"]]     # Mehrzahl je Sprache merken
            K[_w[0]].setdefault("spr", {})[_code] = (_w[0], _mz)
            continue
        _base = dict(K[_de])
        _base.update(w=_w, whole=True, sp=_code, **_extra)
        _base.pop("mz", None)
        _base.pop("spr", None)
        if _mz:
            _base["mz"] = _mz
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
_NUMBER = r"(?:\d+[.,]\d+|\d+\s*/\s*\d+|\d+\s+\d/\d|\d+\s*[½⅓⅔¼¾⅛]|\d+|[½⅓⅔¼¾⅛])"
_AMOUNT_RE = re.compile(r"^(" + _NUMBER + r")(?:\s*(?:-|–|bis)\s*(" + _NUMBER + r"))?\s*")
WITHOUT_AMOUNT = re.compile(r"\b(etwas|n\.\s?b\.|nach belieben|nach geschmack|zum (?:bestreuen|garnieren|braten|anbraten)|"
                        + _en.WITHOUT_AMOUNT + "|" + _world.WITHOUT_AMOUNT + r")\b", re.I)
AWAY_EN = re.compile(r"\b(" + _en.AWAY + "|" + _world.AWAY + r")\b", re.I)
BEFORE_WORLD = re.compile(_world.BEFORE, re.I)
AWAY = re.compile(r"\b(frische?[rsn]?|fein(?:e[rsn]?)?|grob(?:e[rsn]?)?|gehackte?[rsn]?|gewürfelte?[rsn]?|kleine?[rsn]?|große?[rsn]?|"
                 r"mittelgroße?[rsn]?|geriebene?[rsn]?|gemahlene?[rsn]?|getrocknete?[rsn]?|weiche?[rsn]?|kalte?[rsn]?|"
                 r"warme?[rsn]?|zimmerwarme?[rsn]?|gekochte?[rsn]?|ca\.?|circa|evtl\.?|eventuell|optional|reife?[rsn]?|"
                 r"festkochende?[rsn]?|mehligkochende?[rsn]?|bio)\b", re.I)


def _number(t):
    t = t.strip()
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", t):       # „1.000 g“ = tausend (deutscher Tausenderpunkt)
        t = t.replace(".", "")
    t = t.replace(",", ".")
    m = re.match(r"^(\d+)\s*([½⅓⅔¼¾⅛])$", t)
    if m:
        return int(m.group(1)) + FRACTION[m.group(2)]
    if t in FRACTION:
        return FRACTION[t]
    m = re.match(r"^(\d+)\s+(\d)/(\d)$", t)
    if m:
        return int(m.group(1)) + int(m.group(2)) / int(m.group(3))
    if "/" in t:
        a, b = t.split("/")
        return float(a) / float(b) if float(b) else None
    return float(t)


_PATTERN = {}
WORD_TO_KEY = {}


def _canon(key, w):
    """Gruppenname für ein Katalogwort: Mehrzahl-Formen auf die Grundform ("zwiebeln" -> "zwiebel")."""
    e = K[key]
    if e.get("clove") or e.get("one"):   # alles dieselbe Ware (Knoblauch, Dosentomaten, Paprika, Hack)
        return key
    if e.get("sp") and " " not in w and " " not in key and abs(len(w) - len(key)) <= 3 \
            and len(os.path.commonprefix([w, key])) >= max(3, len(key) - 2):
        return key                       # „cipolle“ -> „cipolla“, „uova“ -> „uovo“ (die Endung ändert sich)
    short = [x for x in e["w"] if w.startswith(x) and len(w) - len(x) <= 2]
    return min(short, key=len) if short else w


def _pattern():
    german = _cat()
    if german not in _PATTERN:
        m = []
        for key, e in K.items():
            for w in e["w"]:
                k = _canon(key, w)
                WORD_TO_KEY.setdefault(k, key)
                whole = re.compile(r"(?:^|[\s\-])(" + re.escape(w) + (r"(?:e?n|s|e)?" if not e.get("whole") else r"(?:s|es)?")
                                  + r")(?=[\s\-])")
                end_date = re.compile(r"(" + re.escape(w) + r"(?:e?n|s)?)(?=[\s])") if len(w) >= 5 and not e.get("whole") else None
                m.append((len(w), 0 if _long(e) == german else 1, key, k, whole, end_date))
        _PATTERN[german] = [(x[0], x[2], x[3], x[4], x[5]) for x in sorted(m, key=lambda x: (-x[0], x[1]))]
    return _PATTERN[german]


def catalog_hits(name):
    return _catalog_hits(name, _cat())


@functools.lru_cache(maxsize=8192)
def _catalog_hits(name, _german):
    """Längstes Katalogwort im Text -> (Gruppenname, Katalogeintrag, Wortform im Text) oder None.
    Ganzes Wort oder Wortende ("Knoblauchzehen", "Hähnchenbrustfilets", "Bio-Eier")."""
    n = re.sub(r"\s+", " ", " " + re.sub(r"[^a-zäöüßàâáãçéèêëíìîïñóòôõúùûœæ\- ]", " ", name.lower()) + " ")
    for _, key, canon, whole, end_date in _pattern():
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


# Zwischenüberschriften in der Zutatenliste („## Für die Rösti“) – gliedern nur, sind keine Zutaten
ABOUT = "## "


def is_heading(line):
    return str(line or "").lstrip().startswith(ABOUT.strip())


def groups_normal(items):
    """Zeilen wie „Für die Soße:“ / „Rösti:“ (ohne Zahl, mit Doppelpunkt am Ende) und „## …“ einheitlich als Überschrift.
    Überschriften ohne folgende Zutat fallen weg."""
    off = []
    for z in items or []:
        t = re.sub(r"\s+", " ", str(z or "")).strip()
        if not t:
            continue
        if t.startswith("#"):
            t = ABOUT + t.lstrip("# ").rstrip(":").strip()
        elif re.match(r"^[^\d½¼¾⅓⅔⅛]{2,50}:$", t) and len(t.split()) <= 6:
            t = ABOUT + t[:-1].strip()
        if t == ABOUT.strip():
            continue
        if is_heading(t) and off and is_heading(off[-1]):
            off[-1] = t
            continue
        off.append(t)
    while off and is_heading(off[-1]):
        off.pop()
    return off


def _cmp(z):
    return re.sub(r"[^a-zäöüß]", "", str(z).lower())


def groups_insert(ingr, page):
    """Überschriften aus der Seite (seite: Liste mit „## …“) in die Zutaten aus den Rezept-Daten übernehmen,
    die selbst keine Gruppen kennen. Klappt es nicht eindeutig, bleibt die Liste, wie sie ist."""
    if not page or any(is_heading(z) for z in ingr or []):
        return ingr
    header = [(i, z) for i, z in enumerate(page) if is_heading(z)]
    if len(header) < 2 or len({z for _, z in header}) < len(header):
        return ingr
    if len(page) > 300 or len(ingr) > 300 or len(header) > 60:     # so lange Listen gibt es in echten Rezepten nicht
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


# Steht eine dieser Angaben direkt vor der erkannten Zutat („Chili Bohnen“, „Chilibohnen“, „Kräuterbutter“), ist es ein
# anderer Artikel – dann nicht auf die Grundzutat (Bohnen, Butter) zusammenfassen, sondern den ganzen Namen behalten.
_VARIETY = ("chili", "curry", "kräuter", "knoblauch", "ziegen", "schafs", "büffel", "trüffel", "räucher", "rauch", "schoko",
          "vanille", "zimt", "honig", "senf", "pfeffer", "sesam", "mohn", "grill", "barbecue", "bbq", "teriyaki", "kokos",
          "nuss", "mandel", "zitronen", "limetten", "orangen", "erdbeer", "himbeer", "kirsch", "pilz", "tomaten", "paprika",
          "jalapeño", "jalapeno", "salsa", "pesto", "spinat", "gemüse", "veggie", "vegane", "veganer", "vegetarische")


VARIETY_BASE = {}      # „chili bohnen“ -> „bohnen“: Abteilung der Grundzutat (Konserven), aber eigener Artikel


def _variety_before(text, word):
    """Angabe direkt vor dem Katalogwort im Text (zusammengeschrieben oder als Wort davor) -> (Sorte, Gesamtname) oder None."""
    t = re.sub(r"[^a-zäöüßñ\- ]", " ", text.lower())
    m = re.search(r"([a-zäöüßñ]*)" + re.escape(word.lower()), t)
    if not m:
        return None
    front = m.group(1)
    if front:                                       # „chilibohnen“
        variety = next((x for x in _VARIETY if front.endswith(x)), None)
        return (variety, front + word.lower()) if variety else None
    preceding = t[:m.start()].rstrip(" -").split()
    if preceding and preceding[-1] in _VARIETY:              # „chili bohnen“
        return preceding[-1], preceding[-1] + " " + word.lower()
    return None


def split(line):
    """Eine Zutatenzeile in Menge, Einheit und Name. Gibt eine Liste zurück ("Salz und Pfeffer" = zwei)."""
    if is_heading(line):
        return []
    raw = re.sub(r"\s+", " ", str(line or "")[:400]).strip()      # längere Zeilen gibt es in Rezepten nicht (Regex-Laufzeit)
    s = raw.lstrip("-•* ").strip()
    if not s:
        return []
    # eigene Ausgabeform "Zucker: 40 g" wieder einlesen
    m = re.match(r"^([^:\d]+):\s*(.+)$", s)
    if m and _AMOUNT_RE.match(m.group(2)):
        s = m.group(2) + " " + m.group(1)
    amount, unit = None, None
    # „1 lb / 500g beef mince“, „800g / 28 oz can …“: die zweite Angabe ist dieselbe Menge
    s = re.sub(r"^([\d.,½¼¾⅓⅔ ]*\d\s*[a-zA-Z]+\.?)\s*/\s*[\d.,½¼¾⅓⅔ ]+\s*[a-zA-Z]+\.?\s+", r"\1 ", s)
    s = re.sub(r"^(?:ca\.?|circa|etwa|ungefähr)\s+(?=\d|[½⅓⅔¼¾⅛])", "", s, flags=re.I)   # „ca. 200 g“: Menge zählt trotzdem
    times = re.match(r"^(\d+)\s*[x×]\s*(?=\d)", s)                                        # „2 x 200 g“ = 400 g
    factor_times = int(times.group(1)) if times else 1
    if times:
        s = s[times.end():]
    m = _AMOUNT_RE.match(s)
    if m:
        try:
            amount = _number(m.group(2) or m.group(1))   # Spanne "2-3": obere Zahl
            if amount is not None:
                amount *= factor_times
        except (ValueError, ZeroDivisionError):
            amount = None
        s = s[m.end():]
    s = re.sub(r"^(\w+)\((?:n|en|e|s|er)\)", r"\1", s)
    m = _UNIT_RE.match(s)
    if m:
        word = m.group(1)
        for pattern, uom, factor in UNITS:
            if re.fullmatch(pattern, word, re.I):
                unit = uom
                if amount is not None:
                    amount *= factor
                break
        s = s[m.end():].lstrip(". ")
    if unit in ("g", "ml"):           # „400 g can chopped tomatoes“, „1 x 400g tin …“
        s = re.sub(r"^(?:cans?|tins?|jars?|packs?|packets?|bags?|tubs?|cartons?)\s+", "", s, flags=re.I)
    s = re.sub(r"^(?:of|a|an|the|some)\s+", "", s, flags=re.I)
    for _x in range(2):                   # „de la“, „d’“, „di“, „een“ … vor dem Produkt
        s = BEFORE_WORLD.sub("", s.strip())
    # Klammern und Zusätze weg
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.split(r",| oder | or | zum | für (?!den)| for | to serve|" + _world.OR + "| para | pour | per servire| voor ", s)[0]
    s = re.sub(r"^(?:von|vom|der|die|das)\s+", "", s.strip(), flags=re.I)
    without = bool(WITHOUT_AMOUNT.search(raw))
    s = re.sub(r"\s+", " ", WITHOUT_AMOUNT.sub(" ", s)).strip(" .-")
    previous = s
    s = re.sub(r"\s+", " ", AWAY_EN.sub(" ", AWAY.sub(" ", s))).strip(" .-")
    if catalog_search(previous) and catalog_search(previous) != catalog_search(s):
        s = previous          # "gehackte Tomaten" ist eine eigene Zutat
    parts = [s]
    if re.search(r"\s(?:und|and|&|" + _world.AND + r")\s", s, re.I):
        t = [x.strip() for x in re.split(r"\s+(?:und|and|&|" + _world.AND + r")\s+", s, flags=re.I)]
        if len(t) > 1 and all(catalog_search(x) for x in t):
            parts = t
    res = []
    for t in parts:
        tr = catalog_hits(t)
        key, mz = (tr[0], tr[2] if len(tr[2]) > len(tr[0]) else None) if tr else (None, None)
        if key == "paprika" and (unit in ("EL", "TL", "Prise", "Msp") or re.search(r"edelsüß|rosenscharf|pulver|geräuchert|scharf", raw, re.I)):
            key, mz = "paprikapulver", None          # Paprika im Teelöffel ist Gewürz, keine Schote
        if key in ("paprika", "paprikapulver") and _cat() not in ("de", "nl") and not re.search(r"schote", raw, re.I):
            key, mz = _world.PAPRIKA_SPICE.get(_cat(), "ground paprika"), None     # englisch & Co. ist „paprika“ das Gewürz
        if key and tr and key not in ("paprikapulver", "ground paprika"):
            sd = _variety_before(t, tr[2])
            tr2 = catalog_hits(sd[1]) if sd else None
            if sd and not (tr2 and sd[0] in tr2[2]):   # kennt der Katalog die Sorte selbst (Kräuterfrischkäse), bleibt es dabei
                base = key
                key, mz = None, None                # „Chili Bohnen“ sind keine Kidneybohnen
                t = "-".join(w[:1].upper() + w[1:] for w in sd[1].split())     # „Chili-Bohnen“
                if len(VARIETY_BASE) > 5000:
                    VARIETY_BASE.clear()
                VARIETY_BASE[t.lower()[:80]] = base
        if key in _en.SYNONYMS:
            key, mz = _en.SYNONYMS[key], None
        if key in _world.SYNONYMS.get(_cat(), {}):   # nur die der Sprache der Liste (deutsche Gruppen bleiben, wie sie sind)
            key, mz = _world.SYNONYMS[_cat()][key], None
        if key in ("gewürz", "gewürze") and len(t.split()) > 1:
            key, mz = None, None                    # „Chili con Carne Gewürz“: eigener Artikel, nicht „Gewürz“
            t = re.sub(r"\s+", "-", t.strip()) if not re.search(r"-", t) else t.strip()
        if not key and amount is None:
            t = raw            # unbekannt und ohne Menge (z. B. "Geschenk für Oma"): so lassen, wie es dasteht
        res.append(dict(original=raw, amount=None if without or len(parts) > 1 else amount,
                        unit=None if without or len(parts) > 1 else unit,
                        name=key or t.lower(), display=_display(key, t), known=bool(key),
                        mz=_display(mz, mz) if mz else None))
    return res


def _mz(e, name):
    """Mehrzahl eines Katalogeintrags in der Sprache der Anfrage (nie die deutsche in einer anderen Sprache)."""
    k = _cat()
    s = (e.get("spr") or {}).get(k)
    if s and s[0] == name:
        return s[1]
    if k in _world.LANGUAGES and _long(e) != k:
        return None
    return e.get("mz")


def _display(key, text):
    if key and _language() != "de":
        return key[:1].upper() + key[1:]
    if key:
        return " ".join(w[:1].upper() + w[1:] for w in key.split(" "))
    t = text.strip()
    return t[:1].upper() + t[1:]


def staple(name, extra=None):
    """extra: dict name -> bool aus der Datenbank (überschreibt den Katalog)."""
    if extra and name in extra:
        return extra[name]
    return False      # Vorrat startet leer – „immer im Haus“ setzt jeder selbst (Katalog-Kennung v ist nur noch Hinweis)


def section(name, remembered=None):
    """Katalog -> von der KI gemerkt -> Regel. „Sonstiges“ von der KI zählt nur, wenn keine Regel passt."""
    e = entry(name) or entry(VARIETY_BASE.get((name or "")[:80], ""))
    if e:
        return e["a"]
    g = (remembered or {}).get(name)
    if g and g != ELSE:
        return g
    return section_rule(name) or g


_RULES = [   # (Muster im Namen, Abteilung) – wenn Katalog nichts weiß und die KI nicht (zuverlässig) antwortet
    (r"rind|schwein|hähnchen|hühn|huhn|pute|geflügel|chicken|beef|speck|bacon|schinken|wurst|würst|salami|salsiccia|chorizo|"
     r"\bhack|\bmett\b|kass?ler|lamm|\bente\b|\bgans|hirsch|\breh|wild(?:schwein|fond)|ochse|kalb|leber|"
     r"fisch|lachs|thun|garnele|scampi|shrimp|muschel|calamar|kabeljau|zander|forelle|hering|matjes|"
     r"\bpork|\blamb|turkey|\bveal|mince\b|sausage|\bham\b|\bfish|salmon|\bcod\b|prawn|tuna|steak", MEAT),
    (r"käse|quark|joghurt|sahne|schmand|crème|butter|milch|teig\b|teige\b|tofu|feta|mozzarella|ricotta|mascarpone|eier\b|"
     r"cheese|yog(?:h)?urt|\bcream\b|\bmilk\b|pastry|\beggs?\b", CHILLED),
    (r"gewürz|pulver\b|pfeffer|salz\b|kerne\b|nüsse|samen\b|zucker|backpulver|vanille|essig|öl\b|mehl\b|stärke|"
     r"spice|powder\b|seeds?\b|\bnuts?\b|sugar|vinegar|\boil\b|flour|extract|seasoning", SPICE),
    (r"dose|konserve|nudel|pasta|reis\b|bohnen|linsen|kichererbsen|flocken|sauce\b|soße\b|brühe|"
     r"\bcanned|\btinned|noodle|\brice\b|beans\b|lentils|chickpeas|stock\b|broth", DRY),
    (r"\btk\b|tk-|tiefkühl|gefroren|frozen", TK),
    (r"wein\b|saft\b|bier\b|wasser\b|sekt|likör|\brum\b|\bwine\b|juice|\bbeer\b|\bwater\b", GETR),
    (r"salat|kraut\b|kohl\b|beere|obst|gemüse|zwiebel|lauch|rübe|bete|pilz|kraut|minze|petersilie|salbei|kräuter\b|schote|"
     r"lettuce|salad|berr(?:y|ies)|fruit|vegetable|onion|\bleek|mushroom|herb|cabbage|kale|\bbeet|squash|pepper\b", OG),
]


def section_rule(name):
    n = (name or "").lower()
    return next((a for pattern, a in _RULES if re.search(pattern, n)), None)


def is_spice(name):
    e = entry(name) or {}
    return bool(e.get("spice")) or bool(re.search(r"gewürz(mischung|zubereitung)?$", name or ""))


def kind_by(name):
    e = entry(name)
    return e.get("kind") if e else None


def _in_base(z):
    """(Dimension, Wert): g, ml, stk:<Wort> oder None (ohne Menge)."""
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
        ml = {"EL": 15, "TL": 5, "Tasse": 150, "Schuss": 20, "Cup": 240}[uom] * m
        if e.get("tbsp"):
            return "g", ml / 15 * e["tbsp"]
        if uom == "Schuss" or re.search(_LIQUID, z["name"]):
            return "ml", ml
        return "stk:" + uom, m                   # Cranberrys, Kräuter …: „2 EL“ statt Milliliter
    p = e.get("p")
    if uom in ("Becher", "Dose", "Packung", "Glas") and p:
        return p[1], m * p[0]
    if uom in (None, "Stück") and p and p[2] == "Stück":
        return p[1], m * p[0]
    if uom == "Zehe" and e.get("clove"):
        return "stk", m
    if uom in ("Blatt", "Stiel", "Zweig") and e.get("st"):
        return "stk", m / 12            # „4 Blätter Kopfsalat“, „3 Stiele Basilikum“: ein Kopf bzw. Bund reicht
    if uom == "Kugel" and e.get("p"):
        return e["p"][1], m * e["p"][0]     # „1 Kugel Mozzarella“ = 1 Packung
    if uom in (None, "Stück"):
        return "stk", m
    return "stk:" + uom, m


_LIQUID = (r"öl\b|essig|milch|sahne|sauce|soße|wein|wasser|brühe|fond|saft|sirup|likör|rum\b|sherry|kokosmilch|schnaps|sekt|bier|"
             r"\boil\b|vinegar|milk\b|cream\b|\bwine\b|water\b|stock\b|broth|juice|syrup|\bbeer\b")


def _round(value, step):
    return int(math.ceil(value / step - 1e-9) * step)


def _weight_text(dim, value):
    comma = "," if _cat() in ("de", "es", "fr", "nl", "it") else "."
    if value < 1000 and _round(value, 10 if value < 200 else 50) >= 1000:
        value = 1000                     # 953 g -> 1 kg statt 1000 g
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


def summarize(ingredients):
    """Liste von zerlegten Zutaten -> Liste {name, anzeige, text}. Rechnet gleiche Zutaten zusammen."""
    groups = {}
    for z in ingredients:
        g = groups.setdefault(z["name"], {"display": z["display"], "sums": {}, "without": False, "raw": [], "mz": None, "recipes": []})
        if z.get("recipe") and z["recipe"] not in g["recipes"]:
            g["recipes"].append(z["recipe"])
        g["mz"] = g["mz"] or z.get("mz")
        dim, value = _in_base(z)
        if dim is None:
            g["without"] = True
            g["raw"].append(z["original"])
        else:
            g["sums"][dim] = g["sums"].get(dim, 0) + value
    res = []
    for name, g in groups.items():
        e = entry(name) or {}
        main = WORD_TO_KEY.get(name) == name or name in K
        plural = (_mz(e, name) if main else None) or g["mz"] or g["display"]
        s = dict(g["sums"])
        p0 = e.get("p")
        if p0 and p0[1] == "ml" and "g" in s:          # „200 g Sahne“ + „1 Becher Sahne“: Gramm ≈ Milliliter
            s["ml"] = s.get("ml", 0) + s.pop("g")
        elif p0 and p0[1] == "g" and "ml" in s:        # „150 ml Joghurt“ + „500 g Joghurt“
            s["g"] = s.get("g", 0) + s.pop("ml")
        if e.get("weigh") and "stk" in s:       # Kartoffeln kauft man nach Gewicht
            s["g"] = s.get("g", 0) + s.pop("stk") * e["st"]
        # Gramm in Stück umrechnen, wenn die Zutat stückweise gekauft wird (Zwiebeln, Paprika ...)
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
                per = _world.PER.get(_cat()) or _t("(je %d %s)", "(%d %s each)")
                package = (n, _word("Packung" if p[2] == "Stück" else p[2], n), per % (p[0], p[1]))
                parts.append("%d %s %s" % package)
        for dim in ("g", "ml"):
            if dim in s:
                parts.append(_weight_text(dim, s.pop(dim)))
        if "stk" in s:
            n = s.pop("stk")
            if not e.get("clove"):
                n = max(1, math.ceil(n - 1e-9))      # einkaufen geht nur ganzes Stück
            if e.get("clove"):
                parts.append("%s %s" % (_number_text(n), _word("Zehe", n) if _language() != "de" else ("Zehe" if n <= 1 else "Zehen")))
            else:
                parts.append(_number_text(n))
        for dim, n in s.items():
            uom = dim.split(":", 1)[1]
            if _language() != "de":
                uom = _word(uom, n)
            elif n > 1:
                uom = {"Scheibe": "Scheiben", "Zweig": "Zweige", "Stange": "Stangen", "Knolle": "Knollen", "Prise": "Prisen",
                       "Zehe": "Zehen", "Handvoll": "Handvoll"}.get(uom, uom)
            parts.append("%s %s" % (_number_text(n), uom))
        display = _mz(e, name) if e.get("weigh") and _mz(e, name) and main else g["display"]
        vb = _world.connector(_cat(), display)
        if not parts:
            text = display
        elif len(parts) == 1 and re.match(r"^[\d½]+$", parts[0]) and e.get("mz") in ("Bund", "bunch"):
            text = "%s %s %s%s" % (parts[0], _word("Bund", float(parts[0].replace("½", ".5") or 0.5)) if e.get("mz") == "bunch"
                                   else "Bund", vb if e.get("mz") == "bunch" else "", display)   # „1 Bund Basilikum“, „1 manojo de albahaca“
        elif len(parts) == 1 and re.match(r"^[\d½]+$", parts[0]):
            n = float(parts[0].replace("½", ".5") or 0.5)
            mz_text = plural if n > 1 else display
            if n > 1 and mz_text == display and _language() != "de":
                mz_text = _world.plural(_cat(), display) if _cat() in _world.LANGUAGES else _en.plural(display)
            text = "%s %s" % (parts[0], mz_text)
        elif len(parts) == 1 and package:
            text = "%d %s %s%s %s" % (package[0], package[1], vb, display, package[2])
        elif len(parts) == 1 and re.match(r"^\d+ (Becher|Dose|Packung|Stück|Glas|tubs?|cans?|packs?|pieces?|jars?|"
                                          + "|".join(re.escape(w) for d in _world.WORDS.values()
                                                     for k in ("Dose", "Packung", "Becher", "Glas", "Stück") for w in d[k]) + r")$", parts[0]):
            text = "%s %s%s" % (parts[0], vb, display)          # „1 Packung Yufkateig“, „1 paquete de masa de hojaldre“
        else:
            text = "%s: %s" % (display, " + ".join(parts))
        if is_spice(name):                 # Gewürze kauft man als Packung – ohne „10 g“
            text = (_mz(e, name) if _mz(e, name) and main else None) or g["display"]
        if _cat() in ("fr", "it"):           # „huile d olive“ -> „huile d’olive“ (Katalogwörter sind ohne Apostroph)
            text = re.sub(r"\b(d|l|dell|all|sott|nell)\s(?=[aeiouhéèêœ])", r"\1’", text, flags=re.I)
            display = re.sub(r"\b(d|l|dell|all|sott|nell)\s(?=[aeiouhéèêœ])", r"\1’", display, flags=re.I)
        if _language() != "de":                # englisch: „2 cans chopped tomatoes“ (klein im Satz), vorne groß
            for w in {display, plural, g["display"]}:
                if w and not text.startswith(w):
                    text = text.replace(" " + w, " " + w[:1].lower() + w[1:])
            text = text[:1].upper() + text[1:]
        res.append({"name": name, "display": display, "text": text.strip(), "recipes": g["recipes"]})
    return res


def sort(entries, remembered=None):
    """eintraege: [{name, text}] -> nach Abteilungen sortiert, mit Abteilungsname."""
    for e in entries:
        e["section"] = e.get("section") or section(e["name"], remembered) or ELSE
    row = {a: i for i, a in enumerate(SECTIONS)}
    return sorted(entries, key=lambda e: (row.get(e["section"], 99), e["text"].lower()))


def _stem(w):
    """Grobe Wortstamm-Form für den Vergleich mit Schritttexten („Zwiebeln“, „Zwiebelwürfel“ -> „zwieb“)."""
    w = w.lower()
    return w[:max(4, min(len(w) - 1, 6))] if len(w) > 4 else w


_FILL = {"in", "im", "an", "am", "zu", "es", "ab", "um", "so", "da", "je", "ca", "el", "tl", "die", "der", "das", "den", "dem", "ein", "eine", "frisch", "gehackt", "gerieben", "klein", "groß", "etwas", "nach", "belieben", "packung", "stück", "dose", "becher",
          "prise", "bund", "zehe", "zehen", "gramm", "liter", "esslöffel", "teelöffel", "scheiben", "scheibe", "rewe", "bio",
          "beste", "wahl", "zum", "für", "und", "oder", "mit", "type"}


def step_mapping(ingredients_list, steps):
    """Für jeden Schritt die Indizes der Zutaten, die im Schritttext vorkommen.
    Verglichen werden die markanten Wörter der Zutat (Katalogname, Anzeigename, Zeile) mit den Wörtern des Schritts:
    gleiches Wort, gleicher Anfang (5 Buchstaben) oder Abkürzung („Hack“ -> „Hackfleisch“, „Zwiebelwürfel“ -> „Zwiebel“)."""
    words_per = []
    for z in ingredients_list:
        terms = set()
        if is_heading(z):
            words_per.append(terms)
            continue
        for t in split(z):
            terms |= set(re.findall(r"[a-zäöüß]{2,}", (t["name"] + " " + t["display"]).lower()))
            _pattern()
            k = WORD_TO_KEY.get(t["name"], "")
            if k and k in t["name"]:          # „olivenöl“ -> auch „öl“ (aber nicht Oregano -> Gewürz-Sammelname)
                terms.add(k)
            if t["name"].endswith("öl"):        # Olivenöl, Sesamöl: im Schritt steht oft nur „Öl“
                terms.add("öl")
        terms |= set(re.findall(r"[a-zäöüß]{4,}", re.sub(r"\([^)]*\)", " ", z.lower())))
        words_per.append({w for w in terms if w not in _FILL})

    def fits(w, z):
        if w == z:
            return True
        if len(w) < 4 or len(z) < 4:
            return False
        return w[:5] == z[:5] or z.startswith(w) or (len(z) >= 5 and w.startswith(z))

    # Index statt „jedes Wort mit jedem“: gleiches Wort oder gleicher 4-Buchstaben-Anfang sind die einzigen Kandidaten
    exact, begin = {}, {}
    for i, ws in enumerate(words_per):
        for z in ws:
            exact.setdefault(z, set()).add(i)
            if len(z) >= 4:
                begin.setdefault(z[:4], []).append((z, i))
    remembered = {}

    def hits(w):
        if w not in remembered:
            t = set(exact.get(w, ()))
            if len(w) >= 4:
                t |= {i for z, i in begin.get(w[:4], ()) if fits(w, z)}
            remembered[w] = t
        return remembered[w]

    res = []
    for s in steps:
        words = set(re.findall(r"[a-zäöüß]{2,}", str(s).lower()[:4000])) - _FILL
        idx = set()
        for w in words:
            idx |= hits(w)
        res.append(sorted(idx))
    return res
