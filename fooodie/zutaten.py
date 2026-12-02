"""Zutaten: Zeilen zerlegen, gleiche Zutaten zusammenrechnen, in einkaufbare Mengen umrechnen,
Supermarkt-Abteilung zuordnen und Vorrat erkennen.

Eine Zeile wie "2 EL Zucker" wird zu {"menge": 2, "einheit": "EL", "name": "zucker"}.
Der Katalog unten kennt typische Zutaten mit Abteilung, Vorrat-Kennung, Löffelgewicht und Packungsgröße.
"""
import functools
import os
import math
import re

ABTEILUNGEN = [
    "Obst & Gemüse", "Brot & Backwaren", "Kühlregal", "Fleisch & Fisch", "Nudeln, Reis & Konserven",
    "Backen & Gewürze", "Getränke", "Tiefkühl", "Drogerie & Haushalt", "Sonstiges",
]
OG, BROT, KUEHL, FLEISCH, TROCKEN, GEWUERZ, GETR, TK, DROG, SONST = ABTEILUNGEN

# name: dict(a=Abteilung, w=weitere Wörter, v=Vorrat, el=Gramm je EL (sonst ml), st=Gramm je Stück,
#            p=(Packungsmenge, Basiseinheit g/ml, Packungswort), mz=Mehrzahl, art=fleisch/fisch/kartoffel/nudeln/reis)
K = {}


def _k(namen, a, **x):
    namen = namen.split("|")
    K[namen[0]] = dict(a=a, w=namen, **x)


# Obst & Gemüse
_k("zwiebel|zwiebeln|schalotte|schalotten|gemüsezwiebel", OG, st=80, mz="Zwiebeln")
_k("rote zwiebel|rote zwiebeln", OG, st=80, mz="rote Zwiebeln")
_k("frühlingszwiebel|frühlingszwiebeln|lauchzwiebel|lauchzwiebeln", OG, st=20, mz="Frühlingszwiebeln")
_k("knoblauch|knoblauchzehe|knoblauchzehen", OG, st=4, mz="Zehen Knoblauch", zehe=True)
_k("kartoffel|kartoffeln|drillinge|süßkartoffel|süßkartoffeln", OG, st=100, mz="Kartoffeln", art="kartoffel", wiegen=True)
_k("karotte|karotten|möhre|möhren|mohrrübe", OG, st=80, mz="Möhren")
_k("tomate|tomaten|cocktailtomaten|kirschtomaten|cherrytomaten|rispentomaten", OG, st=80, mz="Tomaten")
_k("paprika|paprikaschote|paprikaschoten", OG, st=150, mz="Paprika", eins=True)
_k("zucchini", OG, st=250, mz="Zucchini")
_k("aubergine|auberginen", OG, st=300, mz="Auberginen")
_k("gurke|gurken|salatgurke", OG, st=400, mz="Gurken")
_k("lauch|porree", OG, st=250, mz="Stangen Lauch")
_k("sellerie|staudensellerie|knollensellerie", OG)
_k("brokkoli|broccoli", OG, st=400, mz="Brokkoli")
_k("blumenkohl", OG, st=800, mz="Blumenkohl")
_k("weißkohl|spitzkohl|wirsing|rotkohl|kohl", OG, st=1000, mz="Kohlköpfe")
_k("champignons|champignon|pilze|egerlinge|steinpilze|pfifferlinge", OG)
_k("sauerkraut", TROCKEN)
_k("gewürzgurken|gewürzgurke|essiggurken|essiggurke|saure gurken|cornichons|cornichon", TROCKEN, eins=True, st=1, mz="Gewürzgurken")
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
_k("mais", TROCKEN, p=(285, "g", "Dose"), runde=True)
# Brot & Backwaren
_k("brot|brötchen|toast|toastbrot|baguette|fladenbrot|burger buns|burgerbrötchen|tortilla|tortillas|wraps", BROT, st=1, mz="Stück")
_k("semmelbrösel|paniermehl", GEWUERZ, el=8)
# Kühlregal
_k("milch|vollmilch", KUEHL, p=(1000, "ml", "Liter"), runde=True)
_k("sahne|schlagsahne|kochsahne|schmand|crème fraîche|creme fraiche|saure sahne", KUEHL, p=(200, "ml", "Becher"), runde=True)
_k("butter", KUEHL, el=15, p=(250, "g", "Stück"), runde=True)
_k("joghurt|naturjoghurt|griechischer joghurt", KUEHL, p=(500, "g", "Becher"), runde=True)
_k("quark|magerquark|speisequark", KUEHL, p=(250, "g", "Becher"), runde=True)
_k("frischkäse", KUEHL, p=(200, "g", "Packung"), runde=True)
_k("ziegenfrischkäse|ziegenkäse|ziegenkäserolle", KUEHL, eins=True, mz="Ziegenfrischkäse")    # eigene Ware, nicht „Frischkäse“
_k("kräuterfrischkäse", KUEHL, p=(200, "g", "Packung"), runde=True)
_k("yufkateig|yufka|filoteig|blätterteig|pizzateig|strudelteig|quicheteig|mürbeteig", KUEHL)
_k("ei|eier", KUEHL, st=1, mz="Eier")
_k("käse|gouda|emmentaler|cheddar|bergkäse|reibekäse|geriebener käse|gratinkäse", KUEHL, p=(200, "g", "Packung"), runde=True)
_k("mozzarella", KUEHL, p=(125, "g", "Packung"), runde=True)
_k("parmesan|grana padano|pecorino", KUEHL)
_k("feta|schafskäse|hirtenkäse", KUEHL, p=(200, "g", "Packung"), runde=True)
_k("schinken|kochschinken|speck|bacon|schinkenwürfel|speckwürfel|salami|chorizo", KUEHL, art="fleisch")
_k("tofu", KUEHL)
_k("hefe|frischhefe", KUEHL)
# Fleisch & Fisch
_k("hackfleisch|hack|rinderhack|gemischtes hack|gehacktes", FLEISCH, art="fleisch", eins=True)
_k("hähnchenbrust|hähnchenbrüste|hähnchenbrustfilet|hähnchenbrustfilets|hühnerbrust|hühnerbrüste|hähnchenfilet|hähnchenfilets",
   FLEISCH, art="fleisch", eins=True, mz="Hähnchenbrust")      # alles dieselbe Ware
_k("hähnchen|hähnchenschenkel|hähnchenkeulen|hühnchen|huhn|suppenhuhn|pute|putenbrust|putenschnitzel|geflügel", FLEISCH, art="fleisch")
_k("rind|rindfleisch|rindergulasch|gulasch|rinderhüfte|steak|roastbeef|rinderbrust", FLEISCH, art="fleisch")
_k("schwein|schweinefleisch|schweinenacken|schnitzel|kotelett|schweinefilet|schweinebauch|kasseler|kassler|gyros", FLEISCH, art="fleisch")
_k("wurst|würstchen|bratwurst|currywurst|wiener|bockwurst|mettwurst", FLEISCH, art="fleisch")
_k("lamm|lammfleisch|wild|ente|entenbrust", FLEISCH, art="fleisch")
_k("lachs|lachsfilet|fisch|fischfilet|seelachs|kabeljau|thunfisch|garnelen|shrimps|forelle", FLEISCH, art="fisch")
# Nudeln, Reis, Konserven
_k("nudeln|spaghetti|penne|fusilli|tagliatelle|lasagneplatten|makkaroni|spätzle|gnocchi|bandnudeln|farfalle|rigatoni|eiernudeln|mie-nudeln|glasnudeln|reisnudeln", TROCKEN, p=(500, "g", "Packung"), runde=True, art="nudeln")
_k("reis|basmatireis|jasminreis|risottoreis|langkornreis|milchreis", TROCKEN, art="reis")
_k("couscous|bulgur|quinoa|linsen|rote linsen", TROCKEN)
_k("gehackte tomaten|stückige tomaten|passierte tomaten|tomaten aus der dose|dosentomaten|geschälte tomaten|passata", TROCKEN, p=(400, "g", "Dose"), runde=True, eins=True)
_k("tomatenmark", TROCKEN, el=15)
_k("kidneybohnen|bohnen|weiße bohnen|kichererbsen", TROCKEN, p=(400, "g", "Dose"), runde=True)
_k("kokosmilch", TROCKEN, p=(400, "ml", "Dose"), runde=True)
_k("brühe|gemüsebrühe|hühnerbrühe|rinderbrühe|fond|brühwürfel", GEWUERZ, v=True)
_k("sojasauce|sojasoße|ketchup|senf|mayonnaise|worcestersauce", TROCKEN, el=15)
_k("essig|balsamico|weißweinessig|apfelessig", GEWUERZ, v=True)
_k("honig|marmelade|ahornsirup", TROCKEN, el=20)
# Backen & Gewürze (meist Vorrat)
_k("salz|meersalz|jodsalz", GEWUERZ, v=True, el=18, eins=True, gewuerz=True, mz="Salz")
_k("pfeffer|schwarzer pfeffer", GEWUERZ, v=True, el=7, eins=True, gewuerz=True, mz="Pfeffer")
_k("zucker|brauner zucker|puderzucker|rohrzucker", GEWUERZ, v=True, el=12)
_k("vanillezucker", GEWUERZ, v=True)
_k("mehl|weizenmehl|dinkelmehl|speisestärke|stärke|maisstärke", GEWUERZ, v=True, el=10)
_k("öl|rapsöl|sonnenblumenöl|pflanzenöl|bratöl|speiseöl", GEWUERZ, v=True, eins=True)     # alles „Öl“
_k("olivenöl", GEWUERZ, v=True)
_k("sesamöl", GEWUERZ, v=True)
_k("backpulver|natron", GEWUERZ, v=True)
# Gewürze: auf der Liste ohne Menge (man kauft eine Packung, keine „10 g“) – gewuerz=True
_k("paprikapulver|rosenpaprika|edelsüß|rosenscharf|paprika edelsüß|paprika rosenscharf|geräuchertes paprikapulver|smoked paprika",
   GEWUERZ, v=True, el=7, eins=True, gewuerz=True, mz="Paprikapulver")
_k("lorbeer|lorbeerblatt|lorbeerblätter", GEWUERZ, v=True, eins=True, gewuerz=True, mz="Lorbeerblätter")
_k("nelken|nelke|gewürznelken|gewürznelke", GEWUERZ, v=True, eins=True, gewuerz=True, mz="Gewürznelken")
_k("wacholderbeeren|wacholderbeere|wacholder", GEWUERZ, v=True, eins=True, gewuerz=True, mz="Wacholderbeeren")
_k("pfefferkörner|pfefferkorn", GEWUERZ, v=True, eins=True, gewuerz=True, mz="Pfefferkörner")
_k("piment|pimentkörner", GEWUERZ, v=True, eins=True, gewuerz=True, mz="Piment")
_k("muskat|muskatnuss", GEWUERZ, v=True, eins=True, gewuerz=True, mz="Muskatnuss")
_k("curry|currypulver|kreuzkümmel|kümmel|cumin|zimt|oregano|thymian|"
   "rosmarin|majoran|basilikum getrocknet|kräuter der provence|chiliflocken|cayennepfeffer|kurkuma|"
   "gewürz|gewürze|italienische kräuter|knoblauchpulver|zwiebelpulver|garam masala|ingwerpulver",
   GEWUERZ, v=True, el=7, gewuerz=True)
_k("schokolade|kakao|nüsse|mandeln|haselnüsse|walnüsse|walnusskerne|walnuss|pinienkerne|cashewkerne|cashews|erdnüsse|"
   "kürbiskerne|sonnenblumenkerne|sesam|rosinen|cranberrys|cranberries|getrocknete cranberries", GEWUERZ)
_k("cornflakes|haferflocken|müsli|cerealien", TROCKEN)
# Getränke
_k("wein|weißwein|rotwein|bier|wasser|mineralwasser|saft|orangensaft|apfelsaft", GETR)
# Tiefkühl
_k("erbsen|tk-erbsen|tiefkühlerbsen|tk-gemüse|rahmspinat|pommes|fischstäbchen|tk-beeren|beeren", TK)
# Drogerie
_k("backpapier|alufolie|frischhaltefolie|spülmittel|küchenrolle|toilettenpapier|müllbeutel|zahnpasta|shampoo|duschgel", DROG)

import zutaten_en as _en
import zutaten_welt as _welt

KATALOG_SPRACHEN = ("de", "en") + tuple(_welt.SPRACHEN)


def _sprache():
    try:
        import i18n
        return i18n.sprache()
    except Exception:  # noqa: BLE001
        return "de"


def _kat():
    """Sprache, in der die Einkaufsliste rechnet und schreibt (Sprachen ohne eigenen Katalog: englisch)."""
    s = _sprache()
    return s if s in KATALOG_SPRACHEN else "en"


def _lang(e):
    return e.get("sp") or ("en" if e.get("en") else "de")


def _t(de, en):
    """Text in der Sprache der Anfrage: deutsch, englisch oder (über die Übersetzung) eine andere Sprache."""
    if _sprache() == "de":
        return de
    import i18n
    return i18n._(en)


def _wort(de, n=1):
    """Einheit/Packungswort in der Sprache der Anfrage („Dose“ -> „can“/„cans“, „lata“/„latas“)."""
    if _sprache() == "de":
        return de
    w = _welt.WOERTER.get(_kat(), {}).get(de)
    if w:
        return w[0 if n <= 1 else 1]
    if de not in _en.WOERTER:
        return de
    e = _en.WOERTER[de][0 if n <= 1 else 1]
    import i18n
    return i18n._(e)


def abteilung_anzeige(a):
    """Name der Abteilung für die Anzeige (intern bleiben die deutschen Namen)."""
    if _sprache() == "de":
        return a
    if a in _welt.ABTEILUNGEN.get(_kat(), {}):
        return _welt.ABTEILUNGEN[_kat()][a]
    if a not in _en.ABTEILUNGEN:
        return a
    import i18n
    return i18n._(_en.ABTEILUNGEN[a])


for _de, _woerter, _mz, _extra in _en.EINTRAEGE:
    _basis = dict(K[_de])
    _w = _woerter.split("|")
    if _w[0] in K:                     # gleiches Wort in beiden Sprachen („zucchini“, „butter“): nur Wörter ergänzen
        K[_w[0]]["w"] = K[_w[0]]["w"] + [x for x in _w if x not in K[_w[0]]["w"]]
        continue
    _basis.update(w=_w, ganz=True, en=True, **_extra)
    _basis.pop("mz", None)
    if _mz:
        _basis["mz"] = _mz
    K[_w[0]] = _basis

for _code, _liste in _welt.SPRACHEN.items():          # Spanisch, Französisch, Niederländisch, Italienisch
    for _de, _woerter, _mz, _extra in _liste:
        _w = _woerter.split("|")
        if _w[0] in K:                 # gleiches Wort wie in einer anderen Sprache („tomate“, „pasta“): Wörter ergänzen,
            K[_w[0]]["w"] = K[_w[0]]["w"] + [x for x in _w if x not in K[_w[0]]["w"]]     # Mehrzahl je Sprache merken
            K[_w[0]].setdefault("spr", {})[_code] = (_w[0], _mz)
            continue
        _basis = dict(K[_de])
        _basis.update(w=_w, ganz=True, sp=_code, **_extra)
        _basis.pop("mz", None)
        _basis.pop("spr", None)
        if _mz:
            _basis["mz"] = _mz
        K[_w[0]] = _basis

EINHEITEN = [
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
] + _en.EINHEITEN + _welt.EINHEITEN
_EINH_RE = re.compile(r"^(" + "|".join(e[0] for e in EINHEITEN) + r")(?=\s|$|\.|,)", re.I)
BRUCH = {"½": 0.5, "⅓": 1 / 3, "⅔": 2 / 3, "¼": 0.25, "¾": 0.75, "⅛": 0.125}
_ZAHL = r"(?:\d+[.,]\d+|\d+\s*/\s*\d+|\d+\s+\d/\d|\d+\s*[½⅓⅔¼¾⅛]|\d+|[½⅓⅔¼¾⅛])"
_MENGE_RE = re.compile(r"^(" + _ZAHL + r")(?:\s*(?:-|–|bis)\s*(" + _ZAHL + r"))?\s*")
OHNE_MENGE = re.compile(r"\b(etwas|n\.\s?b\.|nach belieben|nach geschmack|zum (?:bestreuen|garnieren|braten|anbraten)|"
                        + _en.OHNE_MENGE + "|" + _welt.OHNE_MENGE + r")\b", re.I)
WEG_EN = re.compile(r"\b(" + _en.WEG + "|" + _welt.WEG + r")\b", re.I)
VOR_WELT = re.compile(_welt.VOR, re.I)
WEG = re.compile(r"\b(frische?[rsn]?|fein(?:e[rsn]?)?|grob(?:e[rsn]?)?|gehackte?[rsn]?|gewürfelte?[rsn]?|kleine?[rsn]?|große?[rsn]?|"
                 r"mittelgroße?[rsn]?|geriebene?[rsn]?|gemahlene?[rsn]?|getrocknete?[rsn]?|weiche?[rsn]?|kalte?[rsn]?|"
                 r"warme?[rsn]?|zimmerwarme?[rsn]?|gekochte?[rsn]?|ca\.?|circa|evtl\.?|eventuell|optional|reife?[rsn]?|"
                 r"festkochende?[rsn]?|mehligkochende?[rsn]?|bio)\b", re.I)


def _zahl(t):
    t = t.strip()
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", t):       # „1.000 g“ = tausend (deutscher Tausenderpunkt)
        t = t.replace(".", "")
    t = t.replace(",", ".")
    m = re.match(r"^(\d+)\s*([½⅓⅔¼¾⅛])$", t)
    if m:
        return int(m.group(1)) + BRUCH[m.group(2)]
    if t in BRUCH:
        return BRUCH[t]
    m = re.match(r"^(\d+)\s+(\d)/(\d)$", t)
    if m:
        return int(m.group(1)) + int(m.group(2)) / int(m.group(3))
    if "/" in t:
        a, b = t.split("/")
        return float(a) / float(b) if float(b) else None
    return float(t)


_MUSTER = {}
WORT_ZU_KEY = {}


def _kanon(key, w):
    """Gruppenname für ein Katalogwort: Mehrzahl-Formen auf die Grundform ("zwiebeln" -> "zwiebel")."""
    e = K[key]
    if e.get("zehe") or e.get("eins"):   # alles dieselbe Ware (Knoblauch, Dosentomaten, Paprika, Hack)
        return key
    if e.get("sp") and " " not in w and " " not in key and abs(len(w) - len(key)) <= 3 \
            and len(os.path.commonprefix([w, key])) >= max(3, len(key) - 2):
        return key                       # „cipolle“ -> „cipolla“, „uova“ -> „uovo“ (die Endung ändert sich)
    kurz = [x for x in e["w"] if w.startswith(x) and len(w) - len(x) <= 2]
    return min(kurz, key=len) if kurz else w


def _muster():
    deutsch = _kat()
    if deutsch not in _MUSTER:
        m = []
        for key, e in K.items():
            for w in e["w"]:
                k = _kanon(key, w)
                WORT_ZU_KEY.setdefault(k, key)
                ganz = re.compile(r"(?:^|[\s\-])(" + re.escape(w) + (r"(?:e?n|s|e)?" if not e.get("ganz") else r"(?:s|es)?")
                                  + r")(?=[\s\-])")
                ende = re.compile(r"(" + re.escape(w) + r"(?:e?n|s)?)(?=[\s])") if len(w) >= 5 and not e.get("ganz") else None
                m.append((len(w), 0 if _lang(e) == deutsch else 1, key, k, ganz, ende))
        _MUSTER[deutsch] = [(x[0], x[2], x[3], x[4], x[5]) for x in sorted(m, key=lambda x: (-x[0], x[1]))]
    return _MUSTER[deutsch]


def katalog_treffer(name):
    return _katalog_treffer(name, _kat())


@functools.lru_cache(maxsize=8192)
def _katalog_treffer(name, _deutsch):
    """Längstes Katalogwort im Text -> (Gruppenname, Katalogeintrag, Wortform im Text) oder None.
    Ganzes Wort oder Wortende ("Knoblauchzehen", "Hähnchenbrustfilets", "Bio-Eier")."""
    n = re.sub(r"\s+", " ", " " + re.sub(r"[^a-zäöüßàâáãçéèêëíìîïñóòôõúùûœæ\- ]", " ", name.lower()) + " ")
    for _, key, kanon, ganz, ende in _muster():
        t = ganz.search(n) or (ende.search(n) if ende else None)
        if t:
            return kanon, key, t.group(1)
    return None


def katalog_suche(name):
    t = katalog_treffer(name)
    return t[0] if t else None


def eintrag(name):
    _muster()
    return K.get(name) or K.get(WORT_ZU_KEY.get(name, ""))


# Zwischenüberschriften in der Zutatenliste („## Für die Rösti“) – gliedern nur, sind keine Zutaten
UEBER = "## "


def ist_ueberschrift(zeile):
    return str(zeile or "").lstrip().startswith(UEBER.strip())


def gruppen_normal(liste):
    """Zeilen wie „Für die Soße:“ / „Rösti:“ (ohne Zahl, mit Doppelpunkt am Ende) und „## …“ einheitlich als Überschrift.
    Überschriften ohne folgende Zutat fallen weg."""
    aus = []
    for z in liste or []:
        t = re.sub(r"\s+", " ", str(z or "")).strip()
        if not t:
            continue
        if t.startswith("#"):
            t = UEBER + t.lstrip("# ").rstrip(":").strip()
        elif re.match(r"^[^\d½¼¾⅓⅔⅛]{2,50}:$", t) and len(t.split()) <= 6:
            t = UEBER + t[:-1].strip()
        if t == UEBER.strip():
            continue
        if ist_ueberschrift(t) and aus and ist_ueberschrift(aus[-1]):
            aus[-1] = t
            continue
        aus.append(t)
    while aus and ist_ueberschrift(aus[-1]):
        aus.pop()
    return aus


def _vgl(z):
    return re.sub(r"[^a-zäöüß]", "", str(z).lower())


def gruppen_einsetzen(zut, seite):
    """Überschriften aus der Seite (seite: Liste mit „## …“) in die Zutaten aus den Rezept-Daten übernehmen,
    die selbst keine Gruppen kennen. Klappt es nicht eindeutig, bleibt die Liste, wie sie ist."""
    if not seite or any(ist_ueberschrift(z) for z in zut or []):
        return zut
    kopf = [(i, z) for i, z in enumerate(seite) if ist_ueberschrift(z)]
    if len(kopf) < 2 or len({z for _, z in kopf}) < len(kopf):
        return zut
    if len(seite) > 300 or len(zut) > 300 or len(kopf) > 60:     # so lange Listen gibt es in echten Rezepten nicht
        return zut
    einfach = [z for z in seite if not ist_ueberschrift(z)]
    if len(einfach) == len(zut):
        aus, k = [], 0
        for z in seite:
            if ist_ueberschrift(z):
                aus.append(z)
            else:
                aus.append(zut[k])
                k += 1
        return aus
    einf, start = [], 0
    for i, h in kopf:
        naechste = next((z for z in seite[i + 1:] if not ist_ueberschrift(z)), None)
        if naechste is None:
            return zut
        n = _vgl(naechste)
        pos = next((j for j in range(start, len(zut)) if _vgl(zut[j]) == n), None)
        if pos is None:
            return zut
        einf.append((pos, h))
        start = pos + 1
    aus = list(zut)
    for pos, h in reversed(einf):
        aus.insert(pos, h)
    return aus


# Steht eine dieser Angaben direkt vor der erkannten Zutat („Chili Bohnen“, „Chilibohnen“, „Kräuterbutter“), ist es ein
# anderer Artikel – dann nicht auf die Grundzutat (Bohnen, Butter) zusammenfassen, sondern den ganzen Namen behalten.
_SORTE = ("chili", "curry", "kräuter", "knoblauch", "ziegen", "schafs", "büffel", "trüffel", "räucher", "rauch", "schoko",
          "vanille", "zimt", "honig", "senf", "pfeffer", "sesam", "mohn", "grill", "barbecue", "bbq", "teriyaki", "kokos",
          "nuss", "mandel", "zitronen", "limetten", "orangen", "erdbeer", "himbeer", "kirsch", "pilz", "tomaten", "paprika",
          "jalapeño", "jalapeno", "salsa", "pesto", "spinat", "gemüse", "veggie", "vegane", "veganer", "vegetarische")


SORTE_BASIS = {}      # „chili bohnen“ -> „bohnen“: Abteilung der Grundzutat (Konserven), aber eigener Artikel


def _sorte_davor(text, wort):
    """Angabe direkt vor dem Katalogwort im Text (zusammengeschrieben oder als Wort davor) -> (Sorte, Gesamtname) oder None."""
    t = re.sub(r"[^a-zäöüßñ\- ]", " ", text.lower())
    m = re.search(r"([a-zäöüßñ]*)" + re.escape(wort.lower()), t)
    if not m:
        return None
    vorn = m.group(1)
    if vorn:                                       # „chilibohnen“
        sorte = next((x for x in _SORTE if vorn.endswith(x)), None)
        return (sorte, vorn + wort.lower()) if sorte else None
    davor = t[:m.start()].rstrip(" -").split()
    if davor and davor[-1] in _SORTE:              # „chili bohnen“
        return davor[-1], davor[-1] + " " + wort.lower()
    return None


def zerlege(zeile):
    """Eine Zutatenzeile in Menge, Einheit und Name. Gibt eine Liste zurück ("Salz und Pfeffer" = zwei)."""
    if ist_ueberschrift(zeile):
        return []
    roh = re.sub(r"\s+", " ", str(zeile or "")[:400]).strip()      # längere Zeilen gibt es in Rezepten nicht (Regex-Laufzeit)
    s = roh.lstrip("-•* ").strip()
    if not s:
        return []
    # eigene Ausgabeform "Zucker: 40 g" wieder einlesen
    m = re.match(r"^([^:\d]+):\s*(.+)$", s)
    if m and _MENGE_RE.match(m.group(2)):
        s = m.group(2) + " " + m.group(1)
    menge, einheit = None, None
    # „1 lb / 500g beef mince“, „800g / 28 oz can …“: die zweite Angabe ist dieselbe Menge
    s = re.sub(r"^([\d.,½¼¾⅓⅔ ]*\d\s*[a-zA-Z]+\.?)\s*/\s*[\d.,½¼¾⅓⅔ ]+\s*[a-zA-Z]+\.?\s+", r"\1 ", s)
    s = re.sub(r"^(?:ca\.?|circa|etwa|ungefähr)\s+(?=\d|[½⅓⅔¼¾⅛])", "", s, flags=re.I)   # „ca. 200 g“: Menge zählt trotzdem
    mal = re.match(r"^(\d+)\s*[x×]\s*(?=\d)", s)                                        # „2 x 200 g“ = 400 g
    faktor_mal = int(mal.group(1)) if mal else 1
    if mal:
        s = s[mal.end():]
    m = _MENGE_RE.match(s)
    if m:
        try:
            menge = _zahl(m.group(2) or m.group(1))   # Spanne "2-3": obere Zahl
            if menge is not None:
                menge *= faktor_mal
        except (ValueError, ZeroDivisionError):
            menge = None
        s = s[m.end():]
    s = re.sub(r"^(\w+)\((?:n|en|e|s|er)\)", r"\1", s)
    m = _EINH_RE.match(s)
    if m:
        wort = m.group(1)
        for muster, ein, faktor in EINHEITEN:
            if re.fullmatch(muster, wort, re.I):
                einheit = ein
                if menge is not None:
                    menge *= faktor
                break
        s = s[m.end():].lstrip(". ")
    if einheit in ("g", "ml"):           # „400 g can chopped tomatoes“, „1 x 400g tin …“
        s = re.sub(r"^(?:cans?|tins?|jars?|packs?|packets?|bags?|tubs?|cartons?)\s+", "", s, flags=re.I)
    s = re.sub(r"^(?:of|a|an|the|some)\s+", "", s, flags=re.I)
    for _x in range(2):                   # „de la“, „d’“, „di“, „een“ … vor dem Produkt
        s = VOR_WELT.sub("", s.strip())
    # Klammern und Zusätze weg
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.split(r",| oder | or | zum | für (?!den)| for | to serve|" + _welt.ODER + "| para | pour | per servire| voor ", s)[0]
    s = re.sub(r"^(?:von|vom|der|die|das)\s+", "", s.strip(), flags=re.I)
    ohne = bool(OHNE_MENGE.search(roh))
    s = re.sub(r"\s+", " ", OHNE_MENGE.sub(" ", s)).strip(" .-")
    vorher = s
    s = re.sub(r"\s+", " ", WEG_EN.sub(" ", WEG.sub(" ", s))).strip(" .-")
    if katalog_suche(vorher) and katalog_suche(vorher) != katalog_suche(s):
        s = vorher          # "gehackte Tomaten" ist eine eigene Zutat
    teile = [s]
    if re.search(r"\s(?:und|and|&|" + _welt.UND + r")\s", s, re.I):
        t = [x.strip() for x in re.split(r"\s+(?:und|and|&|" + _welt.UND + r")\s+", s, flags=re.I)]
        if len(t) > 1 and all(katalog_suche(x) for x in t):
            teile = t
    erg = []
    for t in teile:
        tr = katalog_treffer(t)
        key, mz = (tr[0], tr[2] if len(tr[2]) > len(tr[0]) else None) if tr else (None, None)
        if key == "paprika" and (einheit in ("EL", "TL", "Prise", "Msp") or re.search(r"edelsüß|rosenscharf|pulver|geräuchert|scharf", roh, re.I)):
            key, mz = "paprikapulver", None          # Paprika im Teelöffel ist Gewürz, keine Schote
        if key in ("paprika", "paprikapulver") and _kat() not in ("de", "nl") and not re.search(r"schote", roh, re.I):
            key, mz = _welt.GEWUERZPAPRIKA.get(_kat(), "ground paprika"), None     # englisch & Co. ist „paprika“ das Gewürz
        if key and tr and key not in ("paprikapulver", "ground paprika"):
            sd = _sorte_davor(t, tr[2])
            tr2 = katalog_treffer(sd[1]) if sd else None
            if sd and not (tr2 and sd[0] in tr2[2]):   # kennt der Katalog die Sorte selbst (Kräuterfrischkäse), bleibt es dabei
                basis = key
                key, mz = None, None                # „Chili Bohnen“ sind keine Kidneybohnen
                t = "-".join(w[:1].upper() + w[1:] for w in sd[1].split())     # „Chili-Bohnen“
                if len(SORTE_BASIS) > 5000:
                    SORTE_BASIS.clear()
                SORTE_BASIS[t.lower()[:80]] = basis
        if key in _en.SYNONYME:
            key, mz = _en.SYNONYME[key], None
        if key in _welt.SYNONYME.get(_kat(), {}):   # nur die der Sprache der Liste (deutsche Gruppen bleiben, wie sie sind)
            key, mz = _welt.SYNONYME[_kat()][key], None
        if key in ("gewürz", "gewürze") and len(t.split()) > 1:
            key, mz = None, None                    # „Chili con Carne Gewürz“: eigener Artikel, nicht „Gewürz“
            t = re.sub(r"\s+", "-", t.strip()) if not re.search(r"-", t) else t.strip()
        if not key and menge is None:
            t = roh            # unbekannt und ohne Menge (z. B. "Geschenk für Oma"): so lassen, wie es dasteht
        erg.append(dict(original=roh, menge=None if ohne or len(teile) > 1 else menge,
                        einheit=None if ohne or len(teile) > 1 else einheit,
                        name=key or t.lower(), anzeige=_anzeige(key, t), bekannt=bool(key),
                        mz=_anzeige(mz, mz) if mz else None))
    return erg


def _mz(e, name):
    """Mehrzahl eines Katalogeintrags in der Sprache der Anfrage (nie die deutsche in einer anderen Sprache)."""
    k = _kat()
    s = (e.get("spr") or {}).get(k)
    if s and s[0] == name:
        return s[1]
    if k in _welt.SPRACHEN and _lang(e) != k:
        return None
    return e.get("mz")


def _anzeige(key, text):
    if key and _sprache() != "de":
        return key[:1].upper() + key[1:]
    if key:
        return " ".join(w[:1].upper() + w[1:] for w in key.split(" "))
    t = text.strip()
    return t[:1].upper() + t[1:]


def ist_vorrat(name, extra=None):
    """extra: dict name -> bool aus der Datenbank (überschreibt den Katalog)."""
    if extra and name in extra:
        return extra[name]
    return False      # Vorrat startet leer – „immer im Haus“ setzt jeder selbst (Katalog-Kennung v ist nur noch Hinweis)


def abteilung(name, gemerkt=None):
    """Katalog -> von der KI gemerkt -> Regel. „Sonstiges“ von der KI zählt nur, wenn keine Regel passt."""
    e = eintrag(name) or eintrag(SORTE_BASIS.get((name or "")[:80], ""))
    if e:
        return e["a"]
    g = (gemerkt or {}).get(name)
    if g and g != SONST:
        return g
    return abteilung_regel(name) or g


_REGELN = [   # (Muster im Namen, Abteilung) – wenn Katalog nichts weiß und die KI nicht (zuverlässig) antwortet
    (r"rind|schwein|hähnchen|hühn|huhn|pute|geflügel|chicken|beef|speck|bacon|schinken|wurst|würst|salami|salsiccia|chorizo|"
     r"\bhack|\bmett\b|kass?ler|lamm|\bente\b|\bgans|hirsch|\breh|wild(?:schwein|fond)|ochse|kalb|leber|"
     r"fisch|lachs|thun|garnele|scampi|shrimp|muschel|calamar|kabeljau|zander|forelle|hering|matjes|"
     r"\bpork|\blamb|turkey|\bveal|mince\b|sausage|\bham\b|\bfish|salmon|\bcod\b|prawn|tuna|steak", FLEISCH),
    (r"käse|quark|joghurt|sahne|schmand|crème|butter|milch|teig\b|teige\b|tofu|feta|mozzarella|ricotta|mascarpone|eier\b|"
     r"cheese|yog(?:h)?urt|\bcream\b|\bmilk\b|pastry|\beggs?\b", KUEHL),
    (r"gewürz|pulver\b|pfeffer|salz\b|kerne\b|nüsse|samen\b|zucker|backpulver|vanille|essig|öl\b|mehl\b|stärke|"
     r"spice|powder\b|seeds?\b|\bnuts?\b|sugar|vinegar|\boil\b|flour|extract|seasoning", GEWUERZ),
    (r"dose|konserve|nudel|pasta|reis\b|bohnen|linsen|kichererbsen|flocken|sauce\b|soße\b|brühe|"
     r"\bcanned|\btinned|noodle|\brice\b|beans\b|lentils|chickpeas|stock\b|broth", TROCKEN),
    (r"\btk\b|tk-|tiefkühl|gefroren|frozen", TK),
    (r"wein\b|saft\b|bier\b|wasser\b|sekt|likör|\brum\b|\bwine\b|juice|\bbeer\b|\bwater\b", GETR),
    (r"salat|kraut\b|kohl\b|beere|obst|gemüse|zwiebel|lauch|rübe|bete|pilz|kraut|minze|petersilie|salbei|kräuter\b|schote|"
     r"lettuce|salad|berr(?:y|ies)|fruit|vegetable|onion|\bleek|mushroom|herb|cabbage|kale|\bbeet|squash|pepper\b", OG),
]


def abteilung_regel(name):
    n = (name or "").lower()
    return next((a for muster, a in _REGELN if re.search(muster, n)), None)


def ist_gewuerz(name):
    e = eintrag(name) or {}
    return bool(e.get("gewuerz")) or bool(re.search(r"gewürz(mischung|zubereitung)?$", name or ""))


def art_von(name):
    e = eintrag(name)
    return e.get("art") if e else None


def _in_basis(z):
    """(Dimension, Wert): g, ml, stk:<Wort> oder None (ohne Menge)."""
    e = eintrag(z["name"]) or {}
    m, ein = z["menge"], z["einheit"]
    if m is None:
        return None, None
    if ein in ("g", "ml"):
        return ein, m
    if ein in ("EL", "TL", "Prise", "Msp", "Tasse", "Schuss", "Cup"):
        if ein == "Prise":
            return ("g", m * 0.5)
        if ein == "Msp":
            return ("g", m * 0.3)
        ml = {"EL": 15, "TL": 5, "Tasse": 150, "Schuss": 20, "Cup": 240}[ein] * m
        if e.get("el"):
            return "g", ml / 15 * e["el"]
        if ein == "Schuss" or re.search(_FLUESSIG, z["name"]):
            return "ml", ml
        return "stk:" + ein, m                   # Cranberrys, Kräuter …: „2 EL“ statt Milliliter
    p = e.get("p")
    if ein in ("Becher", "Dose", "Packung", "Glas") and p:
        return p[1], m * p[0]
    if ein in (None, "Stück") and p and p[2] == "Stück":
        return p[1], m * p[0]
    if ein == "Zehe" and e.get("zehe"):
        return "stk", m
    if ein in ("Blatt", "Stiel", "Zweig") and e.get("st"):
        return "stk", m / 12            # „4 Blätter Kopfsalat“, „3 Stiele Basilikum“: ein Kopf bzw. Bund reicht
    if ein == "Kugel" and e.get("p"):
        return e["p"][1], m * e["p"][0]     # „1 Kugel Mozzarella“ = 1 Packung
    if ein in (None, "Stück"):
        return "stk", m
    return "stk:" + ein, m


_FLUESSIG = (r"öl\b|essig|milch|sahne|sauce|soße|wein|wasser|brühe|fond|saft|sirup|likör|rum\b|sherry|kokosmilch|schnaps|sekt|bier|"
             r"\boil\b|vinegar|milk\b|cream\b|\bwine\b|water\b|stock\b|broth|juice|syrup|\bbeer\b")


def _rund(wert, schritt):
    return int(math.ceil(wert / schritt - 1e-9) * schritt)


def _gewicht_text(dim, wert):
    komma = "," if _kat() in ("de", "es", "fr", "nl", "it") else "."
    if wert < 1000 and _rund(wert, 10 if wert < 200 else 50) >= 1000:
        wert = 1000                     # 953 g -> 1 kg statt 1000 g
    if dim == "g":
        if wert >= 1000:
            return ("%.1f kg" % (math.ceil(wert / 100 - 1e-9) / 10)).replace(".0 ", " ").replace(".", komma)
        return "%d g" % _rund(wert, 10 if wert < 200 else 50)
    if wert >= 1000:
        return ("%.1f l" % (math.ceil(wert / 100 - 1e-9) / 10)).replace(".0 ", " ").replace(".", komma)
    return "%d ml" % _rund(wert, 10 if wert < 200 else 50)


def _zahl_text(x):
    x = math.ceil(x * 2 - 1e-9) / 2 if x < 3 else math.ceil(x - 1e-9)
    return ("%g" % x).replace(".5", "½").replace("0½", "½")


def zusammenfassen(zutaten):
    """Liste von zerlegten Zutaten -> Liste {name, anzeige, text}. Rechnet gleiche Zutaten zusammen."""
    gruppen = {}
    for z in zutaten:
        g = gruppen.setdefault(z["name"], {"anzeige": z["anzeige"], "summen": {}, "ohne": False, "roh": [], "mz": None, "rezepte": []})
        if z.get("rezept") and z["rezept"] not in g["rezepte"]:
            g["rezepte"].append(z["rezept"])
        g["mz"] = g["mz"] or z.get("mz")
        dim, wert = _in_basis(z)
        if dim is None:
            g["ohne"] = True
            g["roh"].append(z["original"])
        else:
            g["summen"][dim] = g["summen"].get(dim, 0) + wert
    erg = []
    for name, g in gruppen.items():
        e = eintrag(name) or {}
        haupt = WORT_ZU_KEY.get(name) == name or name in K
        mehrzahl = (_mz(e, name) if haupt else None) or g["mz"] or g["anzeige"]
        s = dict(g["summen"])
        p0 = e.get("p")
        if p0 and p0[1] == "ml" and "g" in s:          # „200 g Sahne“ + „1 Becher Sahne“: Gramm ≈ Milliliter
            s["ml"] = s.get("ml", 0) + s.pop("g")
        elif p0 and p0[1] == "g" and "ml" in s:        # „150 ml Joghurt“ + „500 g Joghurt“
            s["g"] = s.get("g", 0) + s.pop("ml")
        if e.get("wiegen") and "stk" in s:       # Kartoffeln kauft man nach Gewicht
            s["g"] = s.get("g", 0) + s.pop("stk") * e["st"]
        # Gramm in Stück umrechnen, wenn die Zutat stückweise gekauft wird (Zwiebeln, Paprika ...)
        elif e.get("st") and not e.get("wiegen") and "g" in s and e.get("mz") and e["st"] > 1:
            s["stk"] = s.get("stk", 0) + s.pop("g") / e["st"]
        teile = []
        packung = None
        p = e.get("p")
        if p and e.get("runde") and p[1] in s:
            n = max(1, math.ceil(s.pop(p[1]) / p[0] - 0.05))
            if p[2] == "Liter":
                teile.append("%d l" % n)
            elif _sprache() == "de":
                packung = (n, "%s%s" % (p[2], "" if n == 1 or p[2] in ("Stück",) else
                                        {"Dose": "n", "Packung": "en", "Becher": "", "Glas": ""}.get(p[2], "")), "(je %d %s)" % (p[0], p[1]))
                teile.append("%d %s %s" % packung)
            else:
                je = _welt.JE.get(_kat()) or _t("(je %d %s)", "(%d %s each)")
                packung = (n, _wort("Packung" if p[2] == "Stück" else p[2], n), je % (p[0], p[1]))
                teile.append("%d %s %s" % packung)
        for dim in ("g", "ml"):
            if dim in s:
                teile.append(_gewicht_text(dim, s.pop(dim)))
        if "stk" in s:
            n = s.pop("stk")
            if not e.get("zehe"):
                n = max(1, math.ceil(n - 1e-9))      # einkaufen geht nur ganzes Stück
            if e.get("zehe"):
                teile.append("%s %s" % (_zahl_text(n), _wort("Zehe", n) if _sprache() != "de" else ("Zehe" if n <= 1 else "Zehen")))
            else:
                teile.append(_zahl_text(n))
        for dim, n in s.items():
            ein = dim.split(":", 1)[1]
            if _sprache() != "de":
                ein = _wort(ein, n)
            elif n > 1:
                ein = {"Scheibe": "Scheiben", "Zweig": "Zweige", "Stange": "Stangen", "Knolle": "Knollen", "Prise": "Prisen",
                       "Zehe": "Zehen", "Handvoll": "Handvoll"}.get(ein, ein)
            teile.append("%s %s" % (_zahl_text(n), ein))
        anzeige = _mz(e, name) if e.get("wiegen") and _mz(e, name) and haupt else g["anzeige"]
        vb = _welt.verbinder(_kat(), anzeige)
        if not teile:
            text = anzeige
        elif len(teile) == 1 and re.match(r"^[\d½]+$", teile[0]) and e.get("mz") in ("Bund", "bunch"):
            text = "%s %s %s%s" % (teile[0], _wort("Bund", float(teile[0].replace("½", ".5") or 0.5)) if e.get("mz") == "bunch"
                                   else "Bund", vb if e.get("mz") == "bunch" else "", anzeige)   # „1 Bund Basilikum“, „1 manojo de albahaca“
        elif len(teile) == 1 and re.match(r"^[\d½]+$", teile[0]):
            n = float(teile[0].replace("½", ".5") or 0.5)
            mz_text = mehrzahl if n > 1 else anzeige
            if n > 1 and mz_text == anzeige and _sprache() != "de":
                mz_text = _welt.mehrzahl(_kat(), anzeige) if _kat() in _welt.SPRACHEN else _en.mehrzahl(anzeige)
            text = "%s %s" % (teile[0], mz_text)
        elif len(teile) == 1 and packung:
            text = "%d %s %s%s %s" % (packung[0], packung[1], vb, anzeige, packung[2])
        elif len(teile) == 1 and re.match(r"^\d+ (Becher|Dose|Packung|Stück|Glas|tubs?|cans?|packs?|pieces?|jars?|"
                                          + "|".join(re.escape(w) for d in _welt.WOERTER.values()
                                                     for k in ("Dose", "Packung", "Becher", "Glas", "Stück") for w in d[k]) + r")$", teile[0]):
            text = "%s %s%s" % (teile[0], vb, anzeige)          # „1 Packung Yufkateig“, „1 paquete de masa de hojaldre“
        else:
            text = "%s: %s" % (anzeige, " + ".join(teile))
        if ist_gewuerz(name):                 # Gewürze kauft man als Packung – ohne „10 g“
            text = (_mz(e, name) if _mz(e, name) and haupt else None) or g["anzeige"]
        if _kat() in ("fr", "it"):           # „huile d olive“ -> „huile d’olive“ (Katalogwörter sind ohne Apostroph)
            text = re.sub(r"\b(d|l|dell|all|sott|nell)\s(?=[aeiouhéèêœ])", r"\1’", text, flags=re.I)
            anzeige = re.sub(r"\b(d|l|dell|all|sott|nell)\s(?=[aeiouhéèêœ])", r"\1’", anzeige, flags=re.I)
        if _sprache() != "de":                # englisch: „2 cans chopped tomatoes“ (klein im Satz), vorne groß
            for w in {anzeige, mehrzahl, g["anzeige"]}:
                if w and not text.startswith(w):
                    text = text.replace(" " + w, " " + w[:1].lower() + w[1:])
            text = text[:1].upper() + text[1:]
        erg.append({"name": name, "anzeige": anzeige, "text": text.strip(), "rezepte": g["rezepte"]})
    return erg


def sortieren(eintraege, gemerkt=None):
    """eintraege: [{name, text}] -> nach Abteilungen sortiert, mit Abteilungsname."""
    for e in eintraege:
        e["abteilung"] = e.get("abteilung") or abteilung(e["name"], gemerkt) or SONST
    reihe = {a: i for i, a in enumerate(ABTEILUNGEN)}
    return sorted(eintraege, key=lambda e: (reihe.get(e["abteilung"], 99), e["text"].lower()))


def _stamm(w):
    """Grobe Wortstamm-Form für den Vergleich mit Schritttexten („Zwiebeln“, „Zwiebelwürfel“ -> „zwieb“)."""
    w = w.lower()
    return w[:max(4, min(len(w) - 1, 6))] if len(w) > 4 else w


_FUELL = {"in", "im", "an", "am", "zu", "es", "ab", "um", "so", "da", "je", "ca", "el", "tl", "die", "der", "das", "den", "dem", "ein", "eine", "frisch", "gehackt", "gerieben", "klein", "groß", "etwas", "nach", "belieben", "packung", "stück", "dose", "becher",
          "prise", "bund", "zehe", "zehen", "gramm", "liter", "esslöffel", "teelöffel", "scheiben", "scheibe", "rewe", "bio",
          "beste", "wahl", "zum", "für", "und", "oder", "mit", "type"}


def schritt_zuordnung(zutaten_liste, schritte):
    """Für jeden Schritt die Indizes der Zutaten, die im Schritttext vorkommen.
    Verglichen werden die markanten Wörter der Zutat (Katalogname, Anzeigename, Zeile) mit den Wörtern des Schritts:
    gleiches Wort, gleicher Anfang (5 Buchstaben) oder Abkürzung („Hack“ -> „Hackfleisch“, „Zwiebelwürfel“ -> „Zwiebel“)."""
    worte_je = []
    for z in zutaten_liste:
        worte = set()
        if ist_ueberschrift(z):
            worte_je.append(worte)
            continue
        for t in zerlege(z):
            worte |= set(re.findall(r"[a-zäöüß]{2,}", (t["name"] + " " + t["anzeige"]).lower()))
            _muster()
            k = WORT_ZU_KEY.get(t["name"], "")
            if k and k in t["name"]:          # „olivenöl“ -> auch „öl“ (aber nicht Oregano -> Gewürz-Sammelname)
                worte.add(k)
            if t["name"].endswith("öl"):        # Olivenöl, Sesamöl: im Schritt steht oft nur „Öl“
                worte.add("öl")
        worte |= set(re.findall(r"[a-zäöüß]{4,}", re.sub(r"\([^)]*\)", " ", z.lower())))
        worte_je.append({w for w in worte if w not in _FUELL})

    def passt(w, z):
        if w == z:
            return True
        if len(w) < 4 or len(z) < 4:
            return False
        return w[:5] == z[:5] or z.startswith(w) or (len(z) >= 5 and w.startswith(z))

    # Index statt „jedes Wort mit jedem“: gleiches Wort oder gleicher 4-Buchstaben-Anfang sind die einzigen Kandidaten
    genau, anfang = {}, {}
    for i, ws in enumerate(worte_je):
        for z in ws:
            genau.setdefault(z, set()).add(i)
            if len(z) >= 4:
                anfang.setdefault(z[:4], []).append((z, i))
    gemerkt = {}

    def treffer(w):
        if w not in gemerkt:
            t = set(genau.get(w, ()))
            if len(w) >= 4:
                t |= {i for z, i in anfang.get(w[:4], ()) if passt(w, z)}
            gemerkt[w] = t
        return gemerkt[w]

    erg = []
    for s in schritte:
        woerter = set(re.findall(r"[a-zäöüß]{2,}", str(s).lower()[:4000])) - _FUELL
        idx = set()
        for w in woerter:
            idx |= treffer(w)
        erg.append(sorted(idx))
    return erg
