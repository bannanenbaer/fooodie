# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""What an AI picture of a dish should show (image_ai.py), in English – the image AIs understand that best.

Nobody is asked for a translation: the ingredients come from the catalogue, the kind of dish from its name (“Hühnersuppe” is
a chicken soup). The dish's own name stays in the description, so what is not known here is not lost."""
import re

import ingredients
import ingredients_en

MOST = 6                      # ingredients named at most
_BRACKETS = re.compile(r"\([^()]*\)")
_OPTIONAL = re.compile(r"\b(?:optional\w*|nach (?:wunsch|belieben|geschmack)|wer mag|evtl|eventuell|ggf|if (?:you )?(?:like|desired|wanted)|"
                       r"to taste|facultati\w+|opcional\w*|opzional\w*|optione+l\w*|al gusto|a piacere|naar smaak|au goût)\b", re.I)
_ONLY_OPTIONAL = re.compile(r"\(\s*" + _OPTIONAL.pattern + r"\s*\)", re.I)

# what nobody sees on the finished dish, besides the catalogue's spices
_UNSEEN = {"wasser", "zucker", "mehl", "öl", "olivenöl", "sesamöl", "essig", "hefe", "backpulver", "brühe", "tomatenmark", "sojasauce",
           "honig", "wein", "backpapier", "butter", "milch"}
_UNSEEN_WORD = re.compile(r"wasser\b|water\b|zucker\b|sugar\b|mehl\b|flour\b|öl\b|\boil\b|essig\b|vinegar\b|brühe\b|fond\b|stock\b|broth\b|"
                          r"stärke\b|starch\b|natron|würze?\b|margarine|teig\b|dough\b|pastry\b|paste\b|pulver\b|powder\b", re.I)
_FLAVOUR = {"zwiebel", "knoblauch", "ingwer", "chili", "zitrone", "limette", "ei", "sahne"}     # there, but not the point
_HERB = {"petersilie"}        # the catalogue's group of all fresh herbs

# English names the catalogue has no word of its own for: its groups are wider than one product
_ENGLISH = {
    "suppengemüse": "soup vegetables (carrots, leek, celeriac)", "suppengrün": "soup vegetables (carrots, leek, celeriac)",
    "suppenhuhn": "cooked chicken meat", "huhn": "chicken", "hähnchenschenkel": "chicken legs", "hähnchenkeule": "chicken legs",
    "hähnchenbrustfilet": "chicken breast", "pute": "turkey", "putenbrust": "turkey breast", "ente": "duck", "gans": "goose",
    "rindfleisch": "beef", "rinderhackfleisch": "ground beef", "schweinefleisch": "pork", "schweinefilet": "pork tenderloin",
    "speck": "bacon", "würstchen": "sausages", "fisch": "fish", "lachsfilet": "salmon fillet", "thunfisch": "tuna",
    "garnelen": "shrimp", "kabeljau": "cod", "forelle": "trout", "süßkartoffel": "sweet potato", "möhre": "carrot",
    "rotkohl": "red cabbage", "wirsing": "savoy cabbage", "spitzkohl": "pointed cabbage", "kohl": "cabbage", "rucola": "rocket",
    "feldsalat": "lamb's lettuce", "porree": "leek", "schalotte": "shallot", "steinpilze": "porcini mushrooms", "pilze": "mushrooms",
    "schnittlauch": "chives", "basilikum": "basil", "dill": "dill", "koriander": "coriander leaves", "minze": "mint",
    "spaghetti": "spaghetti", "penne": "penne", "spätzle": "spaetzle", "gnocchi": "gnocchi", "lasagneplatten": "lasagne sheets",
    "basmatireis": "basmati rice", "linsen": "lentils", "kichererbsen": "chickpeas", "bohnen": "beans", "weiße bohnen": "white beans",
    "grüne bohnen": "green beans", "quark": "quark", "mandeln": "almonds", "nüsse": "nuts", "haselnüsse": "hazelnuts",
    "walnüsse": "walnuts", "erdbeeren": "strawberries", "himbeeren": "raspberries", "heidelbeeren": "blueberries", "kirschen": "cherries",
    "birne": "pear", "pflaumen": "plums", "rhabarber": "rhubarb", "spargel": "asparagus", "hokkaido": "hokkaido pumpkin", "sauerkraut": "sauerkraut",
    "champignon": "mushrooms", "crème fraîche": "crème fraîche", "mettenden": "smoked sausages", "kasseler": "smoked pork", "gulasch": "diced beef"}

# the kind of dish, by the end of a word of its name (German compounds end with it), in all languages of the app
_SOUP = re.compile(r"(?:suppe|brühe|süppchen|suppentopf|bouillon|consomm[ée]|gazpacho|ramen|minestrone|borschtsch)n?\b|"
                   r"\b(?:soups?|chowder|ph[oở]|soupes?|velout[ée]|sopas?|caldo|zuppa|minestra|soep)\b", re.I)
_STEW = re.compile(r"(?:eintopf|eintöpfe|pichelsteiner)\b|chili (?:con|sin) carne|\b(?:stews?|casseroles?|rago[uû]t|pot-au-feu|potée|"
                   r"cocido|estofado|guiso|stufato|spezzatino|stoofpot|stamppot|hutspot)\b", re.I)
_CAKE = re.compile(r"(?:kuchen|torten?|törtchen|gugelhupf|biskuitrolle)\b|\b(?:cakes?|cheesecakes?|brownies|g[âa]teaux?|tartas?|torta|"
                   r"bizcocho|taart|cake)\b", re.I)
_NO_CAKE = re.compile(r"(?:pfann|pfannen|flamm|zwiebel|reibe|leb|eier|kartoffel|speck|pan|reis|rice|fisch|fish|crab|spinat|gemüse|puffer)"
                      r"[ -]?(?:kuchen|cakes?|torte)\b|tarta de (?:patatas?|espinacas?)|torta salata|hartige taart", re.I)
_CREAMY = re.compile(r"cremig|creme|cream|kokos|coconut|kartoffel|potato|linse|lentil|erbsen|\bpeas?\b|bohnen|\bbeans?\b|kürbis|pumpkin|"
                     r"tomate|tomato|gulasch|käse|cheese|möhren|karotten|carrot|curry|chili|gazpacho|minestrone|borschtsch|chowder|velout", re.I)
_BLENDED = re.compile(r"pürier|mixstab|stabmixer|blend|purée|puree|mixer|tritura|frulla|binden|andicken|mehlschwitze", re.I)
_BROTH = re.compile(r"brühe|bouillon|\bfond\b|broth|\bstock\b|consomm|klare|\bclear\b|abseihen|durch ein feines sieb", re.I)
_THICKENED = {"sahne", "kokosmilch", "linsen", "kartoffel", "käse", "frischkäse", "mehl", "tomate", "kürbis"}

# (part of a German dish name, English) – first the main thing, then the kind
_MAIN = [(r"hühner|huhn|hähnchen|hendl", "chicken"), (r"rind(?:er|s|fleisch)?|tafelspitz", "beef"), (r"schweine?", "pork"), (r"puten?", "turkey"),
         (r"lachs", "salmon"), (r"fisch", "fish"), (r"kartoffel", "potato"), (r"kürbis", "pumpkin"), (r"tomaten?", "tomato"),
         (r"linsen", "lentil"), (r"erbsen", "pea"), (r"bohnen", "bean"), (r"zwiebel", "onion"), (r"gemüse", "vegetable"),
         (r"nudel", "noodle"), (r"reis", "rice"), (r"käse", "cheese"), (r"apfel", "apple"), (r"kirsch", "cherry"), (r"erdbeer", "strawberry"),
         (r"schoko(?:laden?)?", "chocolate"), (r"nuss", "nut"), (r"möhren|karotten", "carrot"), (r"spargel", "asparagus"), (r"pilz|champignon", "mushroom"),
         (r"hack(?:fleisch)?", "ground beef"), (r"gulasch", "goulash"), (r"spinat", "spinach"), (r"brokkoli", "broccoli"), (r"lauch", "leek")]
_KIND = [(r"pfannkuchen\b|eierkuchen\b|palatschinken\b", "pancakes"), (r"reibekuchen\b|kartoffelpuffer\b", "crispy potato pancakes"),
         (r"flammkuchen\b", "thin, crispy tarte flambée"), (r"zwiebelkuchen\b", "savoury onion tart"), (r"lebkuchen\b", "gingerbread"),
         (_NO_CAKE.pattern, ""), (_SOUP.pattern, "soup"), (_STEW.pattern, "stew"), (_CAKE.pattern, "cake"), (r"auflauf\b|gratin\b", "baked casserole"),
         (r"salat\b", "salad"), (r"braten\b", "roast"), (r"gulasch\b", "goulash"), (r"schnitzel\b", "schnitzel"), (r"pfanne\b", "pan-fried dish"),
         (r"frikadellen\b|buletten\b", "meatballs"), (r"brot\b", "bread"), (r"brötchen\b", "bread rolls"), (r"curry\b", "curry"),
         (r"nudeln\b", "pasta dish"), (r"plätzchen\b|kekse\b", "cookies"), (r"klöße\b|knödel\b", "dumplings"), (r"rouladen\b", "roulades")]


def _wanted(line):
    """Is the line an ingredient the dish always has? (“1 bunch soup vegetables (carrots; optional parsnip)” is)"""
    return not _ONLY_OPTIONAL.search(line) and not _OPTIONAL.search(_BRACKETS.sub(" ", line))


def _group(name):
    """The German main word of the catalogue for a product (“onion” -> “zwiebel”), else the name itself."""
    e = ingredients.entry(name)
    return e.get("base", e["w"][0]) if e else name


_WORDS = {de: en.split("|")[0] for de, en, _plural, _more in ingredients_en.ENTRIES}


def _english(name):
    """The English name of a product; as it is if none is known for sure."""
    if name in _ENGLISH:
        return _ENGLISH[name]
    e = ingredients.entry(name) or {}
    if ingredients.entry_language(e) == "en":
        return name
    group = _group(name)
    # only the group's own word: “kohlrabi” and the like would come out as something else
    own = name == group or (e.get("base") and name == e["w"][0])
    if own and group in _WORDS:
        return _WORDS[group]
    last = name.split()[-1]                       # “grüner spargel” is asparagus
    return _english(last) if last in _ENGLISH or last in _WORDS else name


def _rank(name, title):
    group, section = _group(name), ingredients.section(name)
    if any(len(x) > 3 and x[:5] in title for x in (name, group)):       # what the dish is named after: onions in an onion soup
        return 0
    if group in _HERB:
        return 5
    if group in _FLAVOUR:
        return 4
    return {ingredients.MEAT: 0, ingredients.OG: 1, ingredients.DRY: 2}.get(section, 3)


def _lines(r):
    return [str(z)[:400] for z in (r.get("ingredients") or [])[:150]]


def main_ingredients(r):
    """The ingredients one sees on the finished dish, the main ones first, in English."""
    title = str(r.get("title") or "").lower()
    found: dict[str, int] = {}
    unseen = {"ei"} if _CAKE.search(title) or _NO_CAKE.search(title) else set()        # baked into it
    skip = False
    for line in _lines(r):
        if ingredients.is_heading(line):
            skip = bool(_OPTIONAL.search(line))
            continue
        if skip or not _wanted(line):
            continue
        for p in ingredients.split(line):
            name = p["name"]
            if name == "ground paprika" and not p["unit"] and p["amount"]:           # “2 Paprika” with an English app
                name = "paprika"
            if not name or _group(name) in _UNSEEN | unseen or ingredients.is_spice(name) or _UNSEEN_WORD.search(name):
                continue
            english = _english(name)
            if _SOUP.search(title):                          # no whole bird in the bowl, no dry pasta
                english = {"pasta": "soup noodles"}.get(english, "cooked chicken meat" if "chicken" in english else english)
            found.setdefault(english[:60], _rank(name, title))
    return sorted(found, key=lambda x: found[x])[:MOST]


def _table(r):
    """What the dish is served on or in."""
    title = str(r.get("title") or "")
    if _SOUP.search(title) or _STEW.search(title):
        return "in a deep bowl"
    if _CAKE.search(title) and not _NO_CAKE.search(title):
        return "on a cake plate"
    return "on a plate"


def _clear(r):
    """Is it a soup of clear broth? Only when nothing speaks against it."""
    title = str(r.get("title") or "")
    if not _SOUP.search(title) or _CREAMY.search(title):
        return False
    if re.search(r"\bklare|\bclear\b", title, re.I):
        return True
    lines = _lines(r)
    steps = " ".join(str(z) for z in r.get("steps") or [])
    if _BLENDED.search(steps) or any(_group(p["name"]) in _THICKENED for z in lines if _wanted(z) for p in ingredients.split(z)):
        return False
    return bool(_BROTH.search(" ".join([title, steps, *lines])))


def _in_english(title):
    """A short English description of the dish by its German name (“Hühnersuppe” -> “chicken soup”), "" if none is known."""
    t = title.lower()
    kind = next(((m, en) for m, en in ((re.search(p, t, re.I), en) for p, en in _KIND) if m), None)
    if not kind or not kind[1]:
        return ""
    m, en = kind
    word = t[:m.end()].split()[-1]       # the compound itself: “hühnersuppe”
    main = next((e for p, e in _MAIN if re.match(r"(?:\w*-)?(?:" + p + ")", word) and e != en), "")
    return (main + " " + en).strip().replace("cheese cake", "cheesecake")


def description(r):
    """English picture description of a recipe: the dish, what it is served in, its main ingredients."""
    title = re.sub(r'["\s]+', " ", str(r.get("title") or "")[:120]).strip()
    english = _in_english(title)
    name = '"%s"' % (title or "home cooking") + (" (%s)" % english if english and english not in title.lower() else "")
    parts = main_ingredients(r)
    clear = _clear(r)
    return ("Appetizing, realistic food photograph of the dish %s%s%s. Served %s on a home dining table, "
            "45 degree view, soft natural daylight, shallow depth of field. No text, no labels, no people, no hands."
            % (name, ", a clear, golden broth with the ingredients visible in it" if clear else "",
               (", with " if clear else ", made with ") + ", ".join(parts) if parts else "", _table(r)))
