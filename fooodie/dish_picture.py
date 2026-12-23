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
                          r"stärke\b|starch\b|natron|schmalz\b|(?:sauce|soße)n-?(?:leb)?kuchen\b|"
                          r"würze?\b|margarine|teig\b|dough\b|pastry\b|paste\b|pulver\b|powder\b", re.I)
_FLAVOUR = {"zwiebel", "knoblauch", "ingwer", "chili", "zitrone", "limette", "ei", "sahne"}     # there, but not the point
_HERB = {"petersilie"}        # the catalogue's group of all fresh herbs

# English names of products by the word in the recipe. The catalogue only knows groups (“Seelachsfilet” is salmon to it, “Wildschwein”
# pork): a longer word that is not here goes to the image AI as it is – a German name is better than the wrong thing.
_ENGLISH = {
    "suppengemüse": "soup vegetables (carrots, leek, celeriac)", "suppengrün": "soup vegetables (carrots, leek, celeriac)",
    "suppennudeln": "soup noodles", "bandnudeln": "tagliatelle", "eiernudeln": "egg noodles", "glasnudeln": "glass noodles",
    "reisnudeln": "rice noodles", "spaghetti": "spaghetti", "penne": "penne", "spätzle": "spaetzle", "gnocchi": "gnocchi",
    "lasagneplatten": "lasagne sheets", "basmatireis": "basmati rice", "jasminreis": "jasmine rice", "risottoreis": "risotto rice",
    "suppenhuhn": "cooked chicken meat", "huhn": "chicken", "brathähnchen": "roast chicken", "hähnchenschenkel": "chicken legs",
    "hähnchenkeulen": "chicken legs", "hähnchenkeule": "chicken legs", "hähnchenbrustfilet": "chicken breast",
    "hähnchenbrustfilets": "chicken breast", "hähnchenfilet": "chicken breast", "pute": "turkey", "putenbrust": "turkey breast",
    "putenschnitzel": "turkey escalopes", "putenschinken": "turkey ham", "ente": "duck", "entenbrust": "duck breast", "gans": "goose",
    "rindfleisch": "beef", "rinderhack": "ground beef", "rinderhackfleisch": "ground beef", "hackfleisch": "ground meat",
    "schweinehackfleisch": "ground pork", "lammhackfleisch": "ground lamb", "geflügelhackfleisch": "ground poultry",
    "hähnchenhackfleisch": "ground chicken", "schweinefleisch": "pork", "schweinefilet": "pork tenderloin", "schweinebraten": "roast pork",
    "kalbfleisch": "veal", "lammfleisch": "lamb", "wildschwein": "wild boar", "gulasch": "diced stewing meat", "rindergulasch": "diced beef",
    "schweinegulasch": "diced pork", "lammgulasch": "diced lamb", "hirschgulasch": "diced venison", "wildgulasch": "diced venison",
    "speck": "bacon", "speckwürfel": "diced bacon", "würstchen": "sausages", "bratwurst": "bratwurst", "mettenden": "smoked sausages",
    "kasseler": "smoked pork", "fisch": "fish", "lachsfilet": "salmon fillet", "lachsfilets": "salmon fillets", "räucherlachs": "smoked salmon",
    "seelachsfilet": "saithe fillet", "seelachs": "saithe", "thunfisch": "tuna", "thunfischsteak": "tuna steak", "tintenfisch": "squid",
    "garnelen": "shrimp", "kabeljau": "cod", "forelle": "trout",
    "süßkartoffel": "sweet potato", "süßkartoffeln": "sweet potato", "salzkartoffeln": "boiled potatoes", "pellkartoffeln": "boiled potatoes",
    "möhre": "carrot", "möhren": "carrot", "rotkohl": "red cabbage", "wirsing": "savoy cabbage", "spitzkohl": "pointed cabbage",
    "weißkohl": "white cabbage", "kohl": "cabbage", "rosenkohl": "Brussels sprouts", "rote bete": "beetroot", "rucola": "rocket",
    "feldsalat": "lamb's lettuce", "porree": "leek", "schalotte": "shallot", "steinpilze": "porcini mushrooms", "pilze": "mushrooms",
    "champignon": "mushroom", "kirschtomaten": "cherry tomatoes", "cocktailtomaten": "cherry tomatoes", "spargel": "asparagus",
    "hokkaido": "hokkaido pumpkin", "sauerkraut": "sauerkraut", "salzgurken": "pickled cucumbers", "schnittlauch": "chives",
    "basilikum": "basil", "dill": "dill", "koriander": "coriander leaves", "minze": "mint", "linsen": "lentils", "kichererbsen": "chickpeas",
    "bohnen": "beans", "weiße bohnen": "white beans", "grüne bohnen": "green beans", "quark": "quark", "crème fraîche": "crème fraîche",
    "mandeln": "almonds", "nüsse": "nuts", "haselnüsse": "hazelnuts", "walnüsse": "walnuts", "erdbeeren": "strawberries",
    "himbeeren": "raspberries", "heidelbeeren": "blueberries", "kirschen": "cherries", "äpfel": "apple", "birne": "pear", "birnen": "pear",
    "pflaumen": "plums", "pfirsiche": "peaches", "ananas": "pineapple", "mangos": "mango", "granatapfel": "pomegranate", "rhabarber": "rhubarb",
    "butternusskürbis": "butternut squash", "butternutkürbis": "butternut squash", "hokkaido-kürbis": "hokkaido pumpkin",
    "rinderfilet": "beef tenderloin", "rinderbraten": "beef roast", "kochschinken": "ham", "schinkenwürfel": "diced ham",
    "salatgurke": "cucumber", "gemüsezwiebel": "onion", "vollkornnudeln": "wholegrain pasta", "milchreis": "short-grain rice", "fetakäse": "feta",
    "butternut-kürbis": "butternut squash", "zartbitterschokolade": "dark chocolate", "zartbitterkuvertüre": "dark chocolate",
    "vollmilchkuvertüre": "milk chocolate", "kuvertüre": "chocolate", "rosinen": "raisins", "blattspinat": "spinach",
    "knollensellerie": "celeriac", "staudensellerie": "celery", "kartoffelklöße": "potato dumplings", "kartoffelknödel": "potato dumplings",
    "klöße": "dumplings", "knödel": "dumplings", "semmelknödel": "bread dumplings",
    "fleischtomaten": "tomato", "putenhackfleisch": "ground turkey", "wiener": "sausages", "suppenfleisch": "beef", "kekse": "cookies",
    "melone": "melon", "thai-basilikum": "Thai basil", "geriebener käse": "grated cheese"}
_NO_MEAT = re.compile(r"\bvegan|\bvegetar|\bveggie|\bpflanzlich|\bsoja(?![ -]?(?:spross|sauce|soße|bohne|milch))|\btofu-|\bseitan-|plant[- ]based|"
                      r"\bv[ée]g[ée]ta[lr]|\bplantaardig", re.I)
# what the line is about: “Hackfleisch (oder veganes Hack)” is meat
_FIRST = re.compile(r"\b(?:oder|or|ou|o|of|alternativ|in|mit|with|nicht|not|ohne|without)\b", re.I)
# … and “of” is only the Dutch “or” where no English measure stands before it: “1 cup of vegan mince”
_MEASURE_OF = re.compile(r"(?<![a-z])(cups?|pounds?|lbs?|ounces?|oz|cans?|tins?|jars?|packs?|packets?|packages?|blocks?|bags?|slices?|pieces?|handfuls?|"
                         r"strips?|rashers?|chunks?|box|boxes|tubs?|fillets?|tablespoons?|teaspoons?|tbsp|tsp|grams?|g|kg|ml)\.?(?: ?\([^)]*\))? of\b"
                         r"(?! (?:vegetarisch|veganistisch|plantaardig))", re.I)
_ANIMAL = re.compile(r"huhn|hühn|hähnchen|pute|rind(?!en?\b)|schwein|speck|schinken|lachs|fisch|garnele|lamm|chicken|beef|pork|bacon|\bham\b|salmon|fish", re.I)
_DATE = r"(?!\d\d?\.\d\d?\.(?:\d\d){1,2}(?!\.?\d))"
_PRIVATE = re.compile(r"\S+ ?@ ?\S+\.\w+|\S*@\S*|(?:\+(?: (?=[1-9]\d ))?|\(?\b(?<!\d\.)" + _DATE + r"0)\d(?:[ ()/.\u2010-\u2015\u2212-]{0,3}\d){6,}|\d{7,}")
_NUMBER_OR_ADDRESS = re.compile(r"@|(?:\+|\b0)\d(?:[ /-]?\d){6}|\d{7}")          # a phone number in a line is no ingredient, and leaves the house to nobody

# the kind of dish, by the end of a word of its name (German compounds end with it), in all languages of the app
_SOUP = re.compile(r"(?:suppe|brühe|süppchen|suppentopf|bouillon|consomm[ée]|gazpacho|ramen|minestrone|borschtsch|soep|bouillabaisse|"
                   r"ribollita)n?\b|\b(?:soups?|broth|chowder|ph[oở]|soupes?|velout[ée]|sopas?|caldo|potaje|brodo|zuppa(?! inglese)|minestra)\b",
                   re.I)
_STEW = re.compile(r"(?:eintopf|eintöpfe|pichelsteiner|stoofpot|stamppot)\b|chili (?:con|sin) carne|\b(?:stews?|rago[uû]t|pot-au-feu|potée|"
                   r"cocido|estofado|guiso|stufato|spezzatino|hutspot)\b", re.I)
_CAKE = re.compile(r"(?:kuchen|torten?|törtchen|gugelhupf|biskuitrolle|taart|cheesecakes?)\b|\b(?:cakes?|brownies|g[âa]teaux?|tartas?|torta|"
                   r"bizcocho)\b", re.I)
_COOKIES = re.compile(r"gebäck\b|plätzchen\b|kekse?\b|\b(?:cookies|biscuits)\b|galletas|biscotti|koekjes", re.I)
_NO_CAKE = re.compile(r"(?:pfann|pfannen|flamm|zwiebel|reibe|leb|eier|kartoffel|speck|lauch|pan|reis|rice|fisch|fish|crab|potato|johnny|spinat|"
                      r"gemüse|puffer)[ -]?(?:kuchen|cakes?|torte)\b|(?:spinazie|prei|groente|hartige )taart\b|\bcakes? (?:salé|aux? )|"
                      r"\btartas? (?:salada|de (?:patatas?|espinacas?|jamón|verduras?|atún))|"
                      r"\btorta (?:salata|rustica|de jamón|di (?:patate|spinaci|verdure|riso)|al formaggio)", re.I)

# “clear broth” is only said of soups that are one by their name, and only if nothing in the recipe speaks against it
_CLEAR_NAME = re.compile(r"\bklare[rs]? (?:\w+ ){0,2}[\w-]*(?:suppe|brühe)\b|\bclear (?:(?:vegetable|chicken|beef|noodle|mushroom) )?(?:soup|broth)\b|"
                         r"bouillon\b|consomm[ée]|"
                         r"(?:hühner|hähnchen|rind(?:er|fleisch)?|fleisch|geflügel|nudel|flädle|frittaten|leberknödel|"
                         r"grießnockerl?|hochzeits)"
                         r"(?:nudel)?(?:suppe|brühe)\b|\b(?:chicken|beef)(?: noodle)? (?:soup|broth)\b|\bnoodle soup\b|\bbrodo\b|"
                         r"\bkippensoep\b|\bsopa de (?:pollo|fideos)\b", re.I)
_CLOUDY = re.compile(r"creme|cremig|cr[èe]me|cream|sahne|schmand|milch|milk|kokos|coconut|käse|cheese|passiert|passata|tomate|tomato|ajvar|"
                     r"\bmehl\b|flour|miso|curry|linse|lentil|kürbis|pumpkin|erdnuss|peanut|chinesisch|thai|asia|"
                     r"pürier|pur[ée]e|mixen|mixer|mixstab|zauberstab|passierstab|passieren|blitz|blend|tritura|frulla|binden|andicken|"
                     r"mehlschwitze|roux", re.I)
_BROTH = re.compile(r"brühe|bouillon|\bfond\b|broth|\bstock\b|consomm|abseihen|durch ein feines sieb|suppenhuhn|whole chicken|brodo|caldo", re.I)

# (part of a German dish name, English) – first the main thing, then the kind
_MAIN = [(r"hühner|huhn|hähnchen|hendl", "chicken"), (r"rind(?:er|s|fleisch)?|tafelspitz", "beef"), (r"schweine?", "pork"), (r"puten?", "turkey"),
         (r"lachs", "salmon"), (r"fisch", "fish"), (r"kartoffel", "potato"), (r"kürbis", "pumpkin"), (r"(?:kirsch)?tomaten?", "tomato"),
         (r"linsen", "lentil"), (r"erbsen", "pea"), (r"bohnen", "bean"), (r"zwiebel", "onion"), (r"gemüse", "vegetable"),
         (r"nudel", "noodle"), (r"reis", "rice"), (r"käse", "cheese"), (r"apfel", "apple"), (r"kirsch(?!tomate)", "cherry"), (r"erdbeer", "strawberry"),
         (r"schoko(?:laden?)?", "chocolate"), (r"nuss", "nut"), (r"möhren|karotten", "carrot"), (r"spargel", "asparagus"), (r"pilz|champignon", "mushroom"),
         (r"hack(?:fleisch)?", "ground meat"), (r"spinat", "spinach"), (r"brokkoli", "broccoli"), (r"lauch", "leek")]
_KIND = [(r"pfannkuchen\b|eierkuchen\b|palatschinken\b", "pancakes"), (r"reibekuchen\b|kartoffelpuffer\b", "crispy potato pancakes"),
         (r"flammkuchen\b", "thin, crispy tarte flambée"), (r"zwiebelkuchen\b", "savoury onion tart"), (r"lebkuchen\b", "gingerbread"),
         (r"spritzgebäck\b", "piped butter cookies"), (r"sauerbraten\b", "sliced braised beef in dark gravy"),
         (_NO_CAKE.pattern, ""), (_SOUP.pattern, "soup"), (_STEW.pattern, "stew"), (_CAKE.pattern, "cake"), (r"auflauf\b|gratin\b", "baked casserole"),
         (r"salat\b", "salad"), (r"hackbraten\b", "meatloaf"), (r"braten\b", "roast"), (r"gulasch\b", "goulash"), (r"schnitzel\b", "schnitzel"),
         (r"pfanne\b", "pan-fried dish"),
         (r"frikadellen\b|buletten\b", "meatballs"), (r"brot\b", "bread"), (r"brötchen\b", "bread rolls"), (r"curry\b", "curry"),
         (r"nudeln\b", "pasta dish"), (r"plätzchen\b|kekse\b", "cookies"), (r"klöße\b|knödel\b", "dumplings"), (r"rouladen\b", "roulades")]
_NAMED = {"pancakes", "crispy potato pancakes", "thin, crispy tarte flambée", "savoury onion tart", "gingerbread", "meatloaf", "meatballs",
          "piped butter cookies", "sliced braised beef in dark gravy"}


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
    if (name == group or (e.get("base") and name == e["w"][0])) and group in _WORDS:
        return _WORDS[group]
    last = name.split()[-1]                       # “grüner spargel” is asparagus
    return _english(last) if last in _ENGLISH else name


def _in_line(name, line):
    """The product as the line has it: “seelachsfilet”, where the catalogue only says “lachsfilet”."""
    e = ingredients.entry(name)
    if not e or " " in name:
        return name
    forms = sorted({*((name,) if len(name) > 3 else ()), *(w for w in e["w"] if " " not in w and len(w) > 3)}, key=len, reverse=True)
    for word in re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)*", _BRACKETS.sub(" ", line).lower()):
        for form in forms:
            m = re.search(re.escape(form) + r"(?:e?n|s|e)?(?:filets?|steaks?)?$", word)
            if m:
                word = re.sub(r"^(?:tk|bio)-", "", word)
                return word if word in _ENGLISH or not re.match(re.escape(form), word) else name
    return name


def _rank(name, title):
    group, section = _group(name), ingredients.section(name)
    if any(len(x) > 3 and x[:5] in title for x in (name, group)):       # what the dish is named after: onions in an onion soup
        return 0
    if group in _HERB:
        return 5
    if group in _FLAVOUR:
        return 4
    return {ingredients.MEAT: 0, ingredients.OG: 1, ingredients.DRY: 2}.get(section, 3)


def lines(r):
    return [re.sub(r"\s+", " ", str(z)[:400]) for z in (r.get("ingredients") or [])[:150]]     # (one line each, also with a break inside)


def main_ingredients(r):
    """The ingredients one sees on the finished dish, the main ones first, in English."""
    title = str(r.get("title") or "").lower()
    found: dict[str, int] = {}
    unseen = {"ei"} if _CAKE.search(title) or _NO_CAKE.search(title) or _COOKIES.search(title) else set()        # baked into it
    skip = False
    for line in lines(r):
        if ingredients.is_heading(line):
            skip = bool(_OPTIONAL.search(line))
            continue
        if skip or not _wanted(line) or _NUMBER_OR_ADDRESS.search(line) or _PRIVATE.search(line):
            continue
        for p in ingredients.split(line):
            name = p["name"]
            if name == "ground paprika" and not p["unit"] and p["amount"]:           # “2 Paprika” with an English app
                name = "paprika"
            if not name or _group(name) in _UNSEEN | unseen or ingredients.is_spice(name) or _UNSEEN_WORD.search(name):
                continue
            word = re.sub(r"^(?:vegan|vegetar)\w*[ -]", "", _in_line(name, line))
            english = _english(word)
            if _SOUP.search(title):                          # no whole bird in the bowl, no dry pasta
                english = {"pasta": "soup noodles", "whole chicken": "cooked chicken meat", "chicken": "cooked chicken meat"}.get(english, english)
            if without_meat(line):
                english = "vegetarian " + english
            found.setdefault(english[:60], _rank(name, title))
    return sorted(found, key=lambda x: found[x])[:MOST]


def tableware(r):
    """What the dish is served on or in."""
    title = str(r.get("title") or "")
    if _SOUP.search(title) or _STEW.search(title):
        return "in a deep bowl"
    if _CAKE.search(title) and not _NO_CAKE.search(title):
        return "on a cake plate"
    return "on a plate"


def _clear(r):
    """Is it a soup of clear broth? Only when its name says so and nothing speaks against it."""
    title = str(r.get("title") or "")
    if not _SOUP.search(title) or not _CLEAR_NAME.search(title):
        return False
    text = " ".join([title, *(z for z in lines(r) if _wanted(z)), *(str(z) for z in r.get("steps") or [])])
    return bool(_BROTH.search(text)) and not _CLOUDY.search(text)


def _in_english(title):
    """A short English description of the dish by its German name (“Hühnersuppe” -> “chicken soup”), "" if none is known."""
    t = title.lower()
    kind = next(((m, en) for m, en in ((re.search(p, t, re.I), en) for p, en in _KIND) if m), None)
    if not kind or not kind[1]:
        return ""
    m, en = kind
    word = t[:m.end()].split()[-1]       # the compound itself: “hühnersuppe”
    main = "" if en in _NAMED else next((e for p, e in _MAIN if re.match(r"(?:\w*-)?(?:" + p + ")", word)), "")
    return (main + " " + en).strip().replace("cheese cake", "cheesecake")


def without_meat(text):
    """Does the title or the line itself say that it is vegetarian (“vegan mince”)?"""
    return bool(_NO_MEAT.search(_FIRST.split(_MEASURE_OF.sub(r"\1", text), maxsplit=1)[0]))


def meat_free(title):
    """Is the whole dish vegetarian by its title? Not a “vegetarian paella with chicken”."""
    beside = re.split(r"\b(?:mit|with|und|and|vom|von|from)\b", title, flags=re.I)[1:]
    return without_meat(title) and not any(_ANIMAL.search(z) and not _NO_MEAT.search(z) for z in beside)


def vegetarian_mince(r):
    """Is the mince in the recipe a vegetarian one? Then “Hackauflauf” is a dish without meat."""
    mince = [without_meat(z) for z in lines(r) if re.search(r"hack(?!e|t)|\bmince\b", z, re.I) and not re.search(r"gewürz(?!t)", z, re.I)]
    return bool(mince) and all(mince)


def public(text, most=1000):
    """Without phone numbers and mail addresses: a text someone typed that goes to an AI (a service on the internet)."""
    one_line = re.sub(r"\s+", " ", text[:most])              # first: a break between the digits hides no number
    return re.sub(r" {2,}", " ", _PRIVATE.sub(" ", one_line)).strip()


def dish(r):
    """The dish by fixed rules, in English: its name, its main ingredients, what it is served in."""
    title = public(str(r.get("title") or "").replace('"', " "))[:120].strip()
    english = _in_english(title)
    if meat_free(title) or ("ground meat" in english and vegetarian_mince(r)):
        english = ("vegetarian " + english).strip()
    name = '"%s"' % (title or "home cooking") + (" (%s)" % english if english and english not in title.lower() else "")
    parts = main_ingredients(r)
    clear = _clear(r)
    return ("The dish %s%s%s. Served %s." % (name, ", a clear, golden broth with the ingredients visible in it" if clear else "",
                                               (", with " if clear else ", made with ") + ", ".join(parts) if parts else "", tableware(r)))


def photo(text):
    """The order for the picture AI: only what is on the plate differs from picture to picture."""
    return ("Appetizing, realistic food photograph. %s On a home dining table, 45 degree view, soft natural daylight, the whole dish in sharp focus, "
            "crisp detail. No text, no labels, no people, no hands." % text)


def description(r):
    """English picture description of a recipe without asking a text AI."""
    return photo(dish(r))
