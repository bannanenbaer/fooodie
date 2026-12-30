# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Lead time of a recipe and the parts it makes itself.

Lead time: a step that has to start days before the meal – marinating (“3 bis 5 Tage in den Kühlschrank”), soaking,
resting overnight. The recipe view shows it, an evening reminder comes when it has to start, and the shopping
reminder asks for its ingredients in time.

Made in the recipe: an ingredient line that names something an earlier part of the recipe makes (“400 ml Sud der
Marinade”). It is no shopping: it stays off the shopping list and out of the shopping reminder.
"""
import datetime as dt
import functools
import re

import ingredients

_NUMBER_WORDS = {"ein": 1, "eine": 1, "einen": 1, "einem": 1, "zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6,
                 "sieben": 7, "one": 1, "a": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}
_N = r"(\d{1,2}|" + "|".join(sorted(_NUMBER_WORDS, key=len, reverse=True)) + r")"
_TO = r"\s*(?:bis|-|–|to|or|oder)\s*"
_DAY = r"(?:tag(?:e|en)?|days?)\b"
_DAYS = re.compile(rf"\b{_N}(?:{_TO}{_N})?\s*{_DAY}", re.I)
_MORE = re.compile(rf"(?:gerne auch|besser(?: noch)?|ideal(?:erweise)?|bis zu|up to|ideally|better)\s+{_N}\s*{_DAY}", re.I)
_HOURS = re.compile(rf"\b{_N}(?:{_TO}{_N})?\s*(?:stunden|std\.?|hours?|hrs?)(?![a-z])", re.I)
_NIGHT = re.compile(r"über nacht|overnight|am vortag|am vorabend|the day before|the night before", re.I)
# what the time is for – only these count (a dough that rises 2 hours, a cake that cools: no lead time)
_WHAT = (("marinate", re.compile(r"marinier|marinade|beize|einlegen|eingelegt|marinat", re.I)),
         ("soak", re.compile(r"einweich|quellen lassen|wässern|soak", re.I)),
         ("rest", re.compile(r"ruhen|durchziehen|ziehen lassen|reifen|kühl(?:schrank|stellen)|kalt stellen|"
                             r"\brest\b|refrigerat|fridge|chill", re.I)))
# a sentence that only says how long (“3 bis 5 Tage warten.”) belongs to the preparation named just before it
_WAIT = re.compile(r"warten|lassen|stehen|liegen|ruhen|ziehen|kühl|kalt|wait|leave|let\b|rest|chill|fridge", re.I)
# storage, not preparation (“hält sich 3 Tage im Kühlschrank”)
_KEEPS = re.compile(r"hält sich|haltbar|aufbewahr|lager|einfrier|tiefkühl|keeps?\b|stores?\b|freez", re.I)
_SENTENCE = re.compile(r"(?<=[.!?;])\s+")
HOURS_FOR_A_DAY = 8                 # from this many hours on it is done the day before (overnight)
DAYS_MAX = 14


# letters re.I takes for an ASCII one, but whose lower() is no key of _NUMBER_WORDS (“zweı Tage”: KeyError, scan 2026-12-19 F14)
_LOOK_ALIKES = str.maketrans({"\u0131": "i", "\u0130": "i", "\u017f": "s"})


def _n(word):
    w = str(word).translate(_LOOK_ALIKES).lower()
    return int(w) if w.isdigit() else _NUMBER_WORDS[w]


def _sentence_lead(s):
    """-> (min days, max days) for one sentence, or None."""
    if _KEEPS.search(s):
        return None
    m = _DAYS.search(s)
    if m:
        lo = _n(m.group(1))
        hi = _n(m.group(2)) if m.group(2) else lo
        more = _MORE.search(s)
        if more:
            hi = max(hi, _n(more.group(1)))
        lo, hi = min(lo, hi), max(lo, hi)
        return (lo, hi) if 1 <= lo and hi <= DAYS_MAX else None
    m = _HOURS.search(s)
    if m:
        hours = sorted([_n(m.group(1)), _n(m.group(2) or m.group(1))])      # “24 bis 48 Stunden”: 1 to 2 days
        if hours[1] >= HOURS_FOR_A_DAY:
            lo, hi = (max(1, round(h / 24)) for h in hours)
            return lo, hi
        return None
    return (1, 1) if _NIGHT.search(s) else None


def lead(steps, ingredient_lines=()):
    """The lead time of a recipe -> {"min", "max" (days before the meal), "what" (marinate|soak|rest),
    "step" (index of the stored step, None for a heading of the ingredients)} or None.
    max and what: of the longest preparation; min: the latest a start can be so that every preparation gets its
    shortest time (3 to 5 days marinating and 4 days soaking: from 5 days before, at the latest 4 days before)."""
    texts: list[tuple[int | None, str]] = [(None, str(z)[len(ingredients.ABOUT):])
                                           for z in ingredient_lines or [] if ingredients.is_heading(z)]
    texts += [(i, str(s)) for i, s in enumerate(steps or [])]
    best, shortest = None, 0
    for i, text in texts:
        what, before, timed = None, False, False
        for s in _SENTENCE.split(text):
            here = next((w for w, p in _WHAT if p.search(s)), None)
            # a time counts in the sentence naming the preparation, or in the next one if it only says how long to wait
            # (“Das Fleisch in der Marinade einlegen. 3 bis 5 Tage warten.” – not “Den Braten 3 Tage vorher kaufen.”)
            if here or (before and _WAIT.search(s)):
                # the first one named: “Marinade darüber … 3 bis 5 Tage in den Kühlschrank” – until it has its time: “Das
                # Fleisch 1 Tag marinieren. Die Bohnen 3 Tage einweichen.” are two
                what = (here or what) if timed else (what or here)
                days = _sentence_lead(s)
                if days:
                    timed = True
                    shortest = max(shortest, days[0])
                    if best is None or days[1] > best["max"]:
                        best = {"min": days[0], "max": days[1], "what": what, "step": i}
            before = bool(here)
    if best:
        best["min"] = min(best["max"], shortest)
    return best


def start_days(date, prep):
    """When the lead time of a meal on `date` begins: (earliest, latest) start date."""
    d = date if isinstance(date, dt.date) else dt.date.fromisoformat(str(date))
    return d - dt.timedelta(days=prep["max"]), d - dt.timedelta(days=prep["min"])


# ---------------------------------------------------------------- parts made in the recipe itself
_MADE = re.compile(r"\b(?:sud|kochsud|kochwasser|nudelwasser|einweichwasser|bratensaft|bratenfond|marinade|beize|"
                   r"cooking liquid|pasta water|soaking liquid|pan juices|marinade)\b", re.I)
_FROM = re.compile(r"\b(?:der|des|vom|von der|aus der|of the|reserved|restliche[nrs]?|übrige[nrs]?|"
                   r"aufgefangene[nrs]?|beiseite gestellte[nrs]?|zurückbehaltene[nrs]?)\b", re.I)
# bought ready-made (“200 ml Marinade aus dem Glas”): no part the recipe makes
_BOUGHT = re.compile(r"\b(?:aus dem glas|aus der flasche|aus der tüte|aus dem beutel|aus dem supermarkt|aus dem laden|"
                     r"fertige[nrs]?|gekaufte[nrs]?|store-bought|ready-made|bottled|from a jar|jarred|from the store)\b", re.I)
# the products themselves, whole words with their plural (“Kichererbsenmehl” brings no aquafaba)
# – not as part of another product (“Gewürzgurken-Kartoffelsalat”)
# nor followed by another product's name (“pickle relish”, “chickpea flour”; “pickle chips” are slices)
_NOT_ITSELF = (r"\b(?!-|\s+(?:relish|salad|flour|pasta|crisps?|spread|dip|hummus|soup|curry|burgers?|fritters?|salt|seasoning|"
               r"noodles?|penne|miso|puffs?|powder|spice|potato|sauce|paste|creme?|cream|jam|jelly|butter|oil|ketchup|salsa|pesto|"
               r"tapenade|chutney|mehl|nudeln|suppe|öl|aufstrich)\b)")
_JAR_SOURCES = ((re.compile(r"gurke|pickle|gherkin", re.I),
                 re.compile(r"\b(?:gewürzgurken?|essiggurken?|saure gurken?|cornichons?|pickles?|gherkins?)" + _NOT_ITSELF + "|"
                            r"\bgurken\b(?!-).*\bglas\b|\bglas gurken\b(?!-)", re.I)),
                (re.compile(r"aquafaba|kichererbse|chickpea", re.I), re.compile(r"\b(?:kichererbsen?|chickpeas?)" + _NOT_ITSELF + r"(?!\s+chips?\b)", re.I)))
# what another product is made of (“250 g Hummus aus Kichererbsen”) – a container before it is none (“Glas mit Kapern”)
_MADE_OF = re.compile(r"\b(?:aus|mit|from|with|made of)\b", re.I)
_MEASURE = re.compile(r"[\d.,/½¼¾–-]+|\b(?:kg|g|ml|cl|l|el|tl|tbsp|tsp|cups?|oz|lb|große[nrs]?|kleine[nrs]?|large|small)\b", re.I)
# a dry form of the product brings no liquid (“1 Packung geröstete Kichererbsen”)
_DRY = re.compile(r"\b(?:geröstet\w*|getrocknet\w*|trockene?[nrs]?|knusprig\w*|roasted|dried|crispy|dry)\b", re.I)
# truly dry goods, also behind a comma (“Kichererbsen, getrocknet”) – not “Dose Kichererbsen, geröstet”: roasted at home
# – soaked: bought dry
_DRY_GOODS = re.compile(r"\b(?:getrocknet\w*|trockene?[nrs]?|trockengewicht|\w*eingeweicht\w*|dried|dry|soaked)\b", re.I)
# what to do with it, no dry form (“trocken getupft”, “patted dry”, “rinsed and dried”)
_PAT_DRY = re.compile(r"\btrocken\s*(?:ge|zu)?\s*(?:tupf\w*|reib\w*|rieb\w*|schütteln?|geschüttelt|schleuder\w*)|"
                      r"\b(?:pat(?:ted)?|wiped?|spun|blot(?:ted)?)\s+(?:them\s+)?dry\b|\b(?:rinsed|drained|washed)(?:,| and)+\s*dried\b", re.I)
# something bought in a jar or can: an unnamed liquid (“Einlegeflüssigkeit”) can come with it. Not packs or bags (mostly
# dry goods: Vanillezucker, Spaghetti), and English “can”/“tin” only as a container (“2 cans”, “can of”), not the verb
_PACKED = re.compile(r"\b(?:gl(?:a|ä)s(?:er)?|dosen?\w*|konserven?|jars?)\b|\d\s*(?:cans?|tins?)\b|\b(?:cans?|tins?) of\b", re.I)
# … and lies in one: “Einlegeflüssigkeit” next to a jar of mustard or honey comes from nowhere and is bought (Copilot on
# #192). Only what is known to – a product missing here means one line too many on the list, never one too few
_LIES_IN_LIQUID = re.compile(
    r"\b(?:\w*gurken?|cornichons?|pickles?|gherkins?|cucumbers?|kapern?|kapernäpfel|capers?|oliven?|olives?|kichererbsen?|chickpeas?|"
    r"\w*bohnen?|(?:\w+ )?beans?|linsen|lentils|erbsen|peas|(?:gemüse|zucker)?mais|(?:sweet)?corn|champignons?|\w*pilze|mushrooms?|"
    r"artischocken(?:herzen|böden)?|artichokes?(?: hearts?)?|\w*paprikas?|peperonis?|pepperonis?|peppers?|jalape[nñ]os?|"
    r"rote bete|rote beete|beetroots?|beets?|sauerkraut|\w*tomaten|tomato(?:es)?|\w*zwiebeln?|onions?|ananas|pineapples?|pfirsiche?|peach(?:es)?|"
    r"\w*kirschen|cherries|mandarinen|\w*birnen?|pears?|aprikosen|apricots?|thunfisch|tuna|sardinen|sardines|sardellen\w*|"
    r"anchov\w+|\w*heringe?|rollm[oö]pse?|schattenmorellen|\w*pflaumen|mirabellen|rotkohl|"
    r"\w*spargel|asparagus|\w*kürbis|mozzarella|feta)"
    + _NOT_ITSELF, re.I)
# … in brine: a plain “brine” comes with these only, not with a can of corn or tomatoes
_LIES_IN_BRINE = re.compile(r"\b(?:\w*gurken?|cornichons?|pickles?|gherkins?|oliven?|olives?|kapern?|capers?|feta|jalape[nñ]os?|"
                            r"pepp?eroncini|sauerkraut)" + _NOT_ITSELF + r"|\bin (?:\w+ )?brine\b|\bbrine reserved\b", re.I)
# corn is the same in both languages: its brine comes only with corn that is surely from a can or jar – frozen or fresh
# corn, or one of the two (“canned or frozen corn”), brings none
_CORN = re.compile(r"\b(?:(?:gemüse|zucker|dosen)?mais|(?:sweet ?)?corn)" + _NOT_ITSELF +
                   r"(?!\s+(?:chips?|tortillas?|chowder|bread|syrup|starch|hash|pudding)\b)", re.I)
_CANNED = re.compile(r"\b(?:canned|tinned|jarred|from (?:a|the) (?:can|tin|jar))\b|"
                     r"\b(?:oz\.?|ounces?)\)? (?:cans?|tins?)\b", re.I)
# … at a comma, too, but not before a mere “canned” or “aus der Dose”
_NEXT_PRODUCT = re.compile(r"\b(?:und|and|mit|with)\b|[&+]|,(?!\s*(?:canned|tinned|jarred|"
                           r"from (?:a|the) (?:can|tin|jar)|aus (?:der|dem|einer|einem) (?:dose|glas))"
                           r"\s*(?:[,(]|$))", re.I)
_NO_JAR_CORN = re.compile(r"\b(?:tk|tiefgekühlt\w*|tiefkühl\w*|gefroren\w*|frozen|frisch\w*|fresh|cream(?:ed|y)?|"
                          r"\w*kolben|cobs?|ears?|"
                          r"(?:not|never|nicht|keine?) (?:from |aus )?(?:(?:an?|the|der|dem|einer|einem) )?"
                          r"(?:canned|tinned|jarred|cans?|tins?|jars?|dosen?|glas))\b", re.I)
_ANY_CORN = re.compile(r"mais|corn", re.I)                       # also “Mais-Körner”, which _CORN leaves out
# the only words beside the corn that say nothing against its brine
_CORN_WORDS = re.compile(r"(?:(?:gemüse|zucker|dosen)?mais|(?:sweet)?corn|kernels?|niblets|"
                         r"canned|tinned|jarred|cans?|tins?|jars?|dosen?|konserven?|gl(?:a|ä)s(?:ern?)?|"
                         r"cups?|oz|ounces?|gr?|ml|about|etwa|ca|à|je|from|of|the|an?|in|its|own|aus|der|dem|"
                         r"einer|einem|im|no|salt|added|n|kl|"
                         r"light|salted|leicht\w*|gesalzen\w*|brine|water|liquid|salzlake|lake|salzwasser|wasser|"
                         r"flüssigkeit|(?:un)?drained|rinsed|reserved|and|und|(?:gut )?abgetropft\w*|gut|well|"
                         r"abgespült\w*|abgegossen\w*|abtropfen|abtropfgewicht|"
                         r"small|large|big|medium|klein\w*|groß\w*|mittelgroß\w*|whole|ganze[rns]?|"
                         r"yellow|white|golden|gelbe[rns]?|sweet|süße[rns]?|organic|bio)", re.I)
# … but not together: “in 1 can of water” is no can of corn, “no water added” is vacuum packed
_NOT_THE_CORNS_CAN = re.compile(r"\bin\s+\d|\bno\b(?!\s+(?:added\s+)?salt)|"
                                r"\b(?:cans?|tins?|jars?|dosen?|glas)\s+(?:of\s+)?(?:water|wasser|brine|\w*lake)", re.I)
_COBS = re.compile(r"kolben|\b(?:cobs?|ears?)\b", re.I)
# the only words a jar may have that brings brine: anything else (“in oil”, “salted”, “dressing”, a second product) may
# mean there is none in it, and then the brine is bought – one line too many, never one too few (Copilot on #192)
_BRINE_WORDS = re.compile(
    r"(?:jars?|cans?|tins?|glas|gläser|dosen?|of|the|a|an|with|in|their|its|own|light|brine|brined|reserved|drained|rinsed|"
    r"salzlake|lake|salzwasser|small|large|big|medium|mini|baby|whole|pitted|unpitted|sliced|chopped|diced|halved|quartered|minced|"
    r"green|black|red|yellow|mixed|kalamata|castelvetrano|manzanilla|spanish|greek|nonpareil|dill|kosher|sweet|sour|spicy|hot|mild|"
    r"organic|good|quality|cheese|spears|chips|rings|slices|peppers|cut|into|packed|ounces?|"
    r"klein\w*|groß\w*|grün\w*|schwarz\w*|entsteint\w*|abgetropft\w*|mit|saure|"
    r"\w*gurken?|cornichons?|pickles?|gherkins?|oliven?|olives?|kapern?|capers?|feta|jalape[nñ]os?|pepp?eroncini|sauerkraut)", re.I)
_SAYS_BRINE = re.compile(r"\bin (?:\w+ )?brine\b|\bbrine reserved\b", re.I)
_NO_BRINE_LEFT = re.compile(r"\b(?:not|no|without|ohne|discard\w*)\b", re.I)
_WITHOUT_BRINE = re.compile(r"\b(?:not in|no|without|ohne)\s+(?:\w+\s+)?(?:brine|\w*lake|liquid|flüssigkeit)\b|\bdiscard\w*", re.I)
_OTHER_THAN_BRINE = re.compile(r"\b(?:\w*öl|\w*oil|dry-salted|salt-packed|dressing|marinat\w*|mariniert\w*|in salt|in salz)\b", re.I)     # “pickles in oil”
# a note that says what a jar lies in instead of brine (“pickles (in extra-virgin olive oil)”, “Gurken (mit Öl)”)
_IN_ANOTHER = re.compile(r"\b(?:in|with|mit)\b[^()]*\b(?:\w*öl|\w*oil|dressing|vinaigrette)\b|\bin\s+(?:\w+\s+)?(?:salt|\w*salz)\b|"
                         r"\b(?:oil|salt)-\w", re.I)
# the liquid itself, where a source phrase names it (“from a jar in brine”)
_PACKED_IN = re.compile(r"\w*(?:brine|lake|öl|oil|wasser|water|saft|juice|liquid|flüssigkeit|vinegar|essig|sud)", re.I)
_BRINE_FOR = re.compile(r"\b(?:for|to(?!\s+taste)|für|zum|zur)\b", re.I)
# “1 Glas Honig, 2 Zwiebeln”, “1 Glas Honig; Oliven” are two items – “Oliven (entsteint; im Glas)” is one (_items)
_ITEMS = re.compile(r";|,\s*(?=\d)")
# sounds like it, but no: strained, fried, ground or cooked with sugar, coffee beans, a chutney called pickle
_NO_BRINE = re.compile(r"passiert|gehackte\w* tomate|chopped tomato|pur[eé]e|(?:röst|geröstete |gebratene )zwiebel|fried onion|"
                       r"refried|baked beans|edelsüß|gemahlen|ground|konfitüre|marmelade|preserves|gravy|syrup|sirup|starch|"
                       r"stärke|kaffee|kakao|coffee|cocoa|espresso|"
                       r"(?:lime|mango|branston)[ -]pickle", re.I)
# one of two (“1 Dose Bohnen/Kichererbsen”): nobody knows which one is bought
_EITHER = re.compile(r"\bbzw\b|[^\W\d_]{3}\s*/\s*[^\W\d_]{3}", re.I)
# a glass as a measure of a drink (“1 Glas Weißwein”, “2 Gläser kalte Milch”) is no jar that brings a liquid – a jar of
# something packed in one (“1 Glas Champignons in Wasser”) is
_GLASS_OF = re.compile(r"\bgl(?:a|ä)s(?:er)?\b", re.I)
_GLASS_DRINK = re.compile(r"\bgl(?:a|ä)s(?:er)?\s+(?:\w+\s+)?(?:\w*wein|\w*saft|sekt|\w*bier|\w*milch|\w*wasser|sahne|"
                          r"wine|juice|beer|milk|water)\b", re.I)
# what a line is about, without its note (“1 Dose Kichererbsen (Aquafaba aufheben)” is the can, not the aquafaba)
_NOTE = re.compile(r"\([^)]*\)")
# a note naming an alternative (“1 Dose Mais (Alternative: Kichererbsen)”) is nothing the recipe buys
_ALT_NOTE = re.compile(r"\([^)]*\b(?:alternativ\w*|oder|statt|anstelle|ersatz\w*|or|instead|substitute\w*)\b[^)]*\)", re.I)
# … only another product to take instead (“or capers in oil”), nothing about this one (“in oil”, “green or black olives in oil”)
_OTHER_PRODUCT = re.compile(r"\(\s*(?:alternativ\w*|oder|or)\b(?![^)]*\b(?:both|beide\w*)\b)"
                            r"(?=:?\s+(?:(?!(?:in|mit|with|ohne|without|no|not|nicht|kein\w*|like|wie|using|\w*stuffed|gefüllt\w*|"
                            r"(?:and|und|plus|samt|nebst|sowie)\b(?=[^)]*,))\b)"          # “garlic and onions, in oil” – not “garlic and herb olives in oil”
                            r"[\w-]+\s+){0,4}" + _LIES_IN_LIQUID.pattern + ")", re.I)
# … or after it (“1 Dose Mais, alternativ Kichererbsen”, “Mais oder Kichererbsen”)
_ALT_TAIL = re.compile(r"(?:,\s*|\s+)(?:alternativ\w*|oder|statt|anstelle|ersatzweise|or|instead)\b.*$", re.I)
# the source a liquid names (“Einlegeflüssigkeit von Kapern”) – not its container (“aus dem Glas”, “from the jar”)
_NAMED_FROM = re.compile(r"\b(?:von|vom|aus|from|of|der|des)\s+(?:(?:den|der|dem|des|the|einem|einer|a|an)\s+)?"
                         r"(?:[\d½¼¾.,/–-]+\s*)?(?:(?:gl(?:a|ä)s(?:ern?)?|dosen?|jars?|cans?|tins?)\s+(?:of\s+)?)?"
                         r"([A-Za-zÄÖÜäöüß-]{2,}(?:\s+[A-Za-zÄÖÜäöüß-]{2,}){0,11})", re.I)
# how large a container is (“15-ounce can”, “400-g-Dose”, “14 oz. can”)
_SIZE = re.compile(r"\b\d[\d.,/]*(?:\s*[–-]\s*\d[\d.,/]*)?[\s-]*(?:fluid |fl\.? )?(?:ounces?|oz|ml|cl|g|gr|grams?|gramm|kg|lbs?|pounds?|liter|l)\b\.?-?", re.I)
_HOW_LARGE = re.compile(r"(?:klein|groß)\w*|small|large|big|one|two|three|zwei|drei|whole|ganzen?", re.I)
_CONTAINER = re.compile(r"^(?:gl(?:a|ä)s(?:ern?)?|dosen?|konserven?|packung(?:en)?|jars?|cans?|tins?)$", re.I)
# bought on its own after all (“Aquafaba, gekauft”, “Gurkenlake aus der Flasche”) – “aus dem Glas” is the product's jar
_JAR_BOUGHT = re.compile(r"\b(?:gekauft\w*|fertige[nrs]?|aus der flasche|aus der packung|aus der tüte|aus dem beutel|"
                         r"aus dem supermarkt|aus dem laden|"
                         r"store-bought|bottled|ready-made|carton|from the store)\b|"
                         # its own package, with a number or not: “1 Packung Aquafaba”, “Aquafaba (1 kleine Packung)”
                         r"(?:^|[(,])\W{0,3}(?:\d[\d.,/]*\s*)?(?:(?:kleine|große|small|large)[nrs]?\s+)?"
                         r"(?:packung(?:en)?|päckchen|pck|pkg|flaschen?|beutel|tetra ?pa(?:ck?|k)|packs?|packages?|bottles?|cartons?)\b|"
                         r"^\W{0,3}(?:\d[\d.,/]*\s*)?(?:dosen?|cans?|tins?)\s+(?:of\s+)?aquafaba\b", re.I)


def _names_liquid(line):
    """Is the line about a jar liquid? “1 jar pickles in brine” is about the pickles, only a line of its own is the brine."""
    m = ingredients.JAR_LIQUID.search(line)
    return m is not None and (not m.group(0).lower().endswith(("brine", "lake")) or _is_liquid(line, m))


def _brings_liquid(lines):
    """What the recipe buys that can bring its liquid, and of that what lies in brine (worked out once for all lines) – and
    of the first what a plain “brine from the …” can come from: nothing its note puts in oil, salt or a dressing. Last:
    is corn from a can or jar among it?"""
    # a heading (“## Kichererbsen”) is no product the recipe buys, nor is the liquid itself
    bought = [(af, z) for af, z in ((_alt_free(z), z) for z in _bought(lines)) if not _names_liquid(af) or _source(af)]
    bought = [(af, z) for af, z in bought if not (_is_dry(af) or _NO_BRINE.search(af) or _EITHER.search(_NOTE.sub("", af)))]
    wet = [(_itself(_described(af)), z) for af, z in bought]
    briny = [af for af, _z in bought if _in_brine(af)]
    salty = [w for w, z in wet if _brings_brine(w, z)]
    return [w for w, _z in wet], briny, salty, any(_is_canned_corn(w, z) for w, z in wet)


def _is_canned_corn(product: str, line: str) -> bool:
    """Does the line (product: what it is about) buy corn that is surely from a can or jar, and so lies in brine?"""
    if (_alt_free(line) != line or _fresh_or_frozen_corn(line) or not _only_corn(line)
            or not _brings_brine(product, line)):
        return False
    # the can is the corn's own: not “200 g corn and 1 can of beans”
    return any(_CORN.search(p) and (_packed(p) or _CANNED.search(p))
               for item in _items(product) for p in _NEXT_PRODUCT.split(item))


def _only_corn(line: str) -> bool:
    """Does the line say nothing but plain corn, beside other products with their own amount? Any word not known to be
    harmless (“vacuum packed”, “in butter sauce”, “200 g corn in canned tomato sauce”) may mean there is no brine."""
    if _NOT_THE_CORNS_CAN.search(line):
        return False
    parts = [p for item in _items(line) for p in _NEXT_PRODUCT.split(item) if not _is_other_than_corn(p)]
    return all(_CORN_WORDS.fullmatch(w) for part in parts for w in _words(part))


def _fresh_or_frozen_corn(line: str) -> bool:
    """Is the corn of the line fresh, frozen or creamed? Only what is surely said of another product means nothing
    (“1 can corn and 1 fresh tomato”); anything else may be about the corn (“1 can corn, preferably frozen”)."""
    parts = _NEXT_PRODUCT.split(_NOTE.sub(lambda m: _NEXT_PRODUCT.sub(" ", m.group(0)), line))
    return any(_NO_JAR_CORN.search(part) for part in parts if not _is_other_than_corn(part))


def _is_other_than_corn(part: str) -> bool:
    """Is the part of a line surely another product: a food with its own amount, neither corn nor cobs?"""
    return bool(re.match(r"\s*[\d½¼¾⅓⅔]", part) and not _ANY_CORN.search(part) and not _COBS.search(part)
                and ingredients.catalog_hits(part))


def _items(line):
    """The single items of a line; a semicolon in a note separates none."""
    return _ITEMS.split(_NOTE.sub(lambda m: m.group(0).replace(";", " "), line))


def _brings_brine(product, line):
    """Can a plain “brine from the …” come from this product? Not if it or a note of its whole line says otherwise."""
    return not (_OTHER_THAN_BRINE.search(product) or _WITHOUT_BRINE.search(product)
                or any(_IN_ANOTHER.search(n) or _WITHOUT_BRINE.search(n)
                       for n in _NOTE.findall(line) if not _OTHER_PRODUCT.match(n)))


def _in_brine(line):
    """Does the line buy a jar or can of something that lies in brine – and nothing in it says or may mean otherwise?"""
    part = next((p for p in _items(line) if _packed(p) and _LIES_IN_BRINE.search(p)), None)
    # corn has its own rule: a brine that does not name it is not the corn's, whatever the can says
    if part is None or _NO_BRINE_LEFT.search(line) or _CORN.search(part):
        return False
    return bool(_SAYS_BRINE.search(part)) or ("/" not in part and "+" not in part
                                              and all(_BRINE_WORDS.fullmatch(w) for w in _words(part)))


def _jar_liquid(line, wet, briny, salty, corn):
    """Is the line the liquid of a product the recipe buys anyway (the others: _brings_liquid of its lines)? Every check
    reads the lines without their alternatives (“Aquafaba (statt Gurkenwasser)” is aquafaba, “Gemüsebrühe (statt
    Gurkenwasser)” no jar liquid at all, “1 Dose Kichererbsen oder Aquafaba” buys the can)."""
    tt = _alt_free(str(line or ""))
    m = ingredients.JAR_LIQUID.search(tt)
    if not m or _JAR_BOUGHT.search(tt) or not _is_liquid(tt, m):
        return False
    words = _source_words(tt)
    # “Maislake”, “Lake vom Mais”
    if re.search("mais|corn", m.group(0), re.I) or (words and _CORN.fullmatch(_product_word(words))):
        return corn
    plain = m.group(0).lower() in ("brine", "lake")           # often the salt water for a turkey, made at home
    if plain and ("%" in tt or _BRINE_FOR.search(tt[m.end():])):         # “5% brine”, “brine for the chicken”
        return False
    # a source it names comes first (“Aquafaba von weißen Bohnen” is no chickpea liquid): only with that product
    if words:
        if plain:                                   # “brine from the pickles”: not out of a jar of them in oil
            wet = salty
        word = _product_word(words)
        family = next((source for named, source in _JAR_SOURCES if named.search(word) or source.search(word)), None)   # “Cornichons”
        if family:                                  # “Abtropfwasser der Gewürzgurken”: as the product family below
            return any(family.search(z) for z in wet)
        # the product word itself with an inflection ending at most (“Kapern”/“Kaper”, “Oliven”/“Olive” – not
        # “Olivenöl”, “Mais” not “Maisöl”)
        base = re.sub(r"(?:en|er|e|n|s)$", "", word.casefold()) if len(word) > 4 else word.casefold()
        own = re.compile(r"\b(?:" + re.escape(word.casefold()) + "|" + re.escape(base) + r")(?:e|en|n|er|ern|s|es)?\b", re.I)
        return any(own.search(z) and _in_liquid(z) for z in wet)
    for named, source in _JAR_SOURCES:
        if named.search(tt):
            return any(source.search(z) for z in wet)
    # “Einlegeflüssigkeit”, “Abtropfwasser”: no product named – it comes with a jar or can the recipe buys
    if plain:
        return bool(briny)
    return any(_in_liquid(z) for z in wet)


# amounts, also without a space (“100ml”) or behind the liquid
_AMOUNT = re.compile(r"[\d.,/½¼¾⅓⅔–-]+|(?<![^\W\d_])(?:ml|cl|dl|l|g|kg|el|tl|tbsps?|tsps?|cups?|fl|oz|lb|esslöffel|teelöffel|tablespoons?|teaspoons?|"
                     r"tassen?|becher|schuss|spritzer|schluck|splash|dash|liter|milliliter|gramm|grams?|ounces?)(?![^\W\d_])", re.I)
# the only words before a jar liquid that is the ingredient itself: how much, and which (“3 EL aufgefangenes Gurkenwasser”)
_BEFORE_LIQUID = re.compile(r"(?:etwas|some|the|das|die|der|vom|des|ein|eine|einen|einige|zwei|drei|guter|großer|kleiner|a|an|few|of|ca|circa|"
                            r"about|approx|etwa|ungefähr|evtl|eventuell|optional|extra|heaped|bis|to|"
                            r"(?:restlich|übrig|aufgefangen|aufgehoben|abgetropft|aufbewahrt|reserviert|\w*kalt|gekühlt|\w*warm)\w*|"
                            r"reserved|remaining|leftover|drained|chilled|cold|saved)", re.I)
# … and after it
_AFTER_LIQUID = re.compile(r"(?:steif|geschlagen\w*|aufgeschlagen\w*|aufgefangen\w*|aufgehoben\w*|reserviert\w*|gekühlt\w*|\w*kalt\w*|"
                           r"\w*warm\w*|optional|evtl|ca|etwa|whipped|beaten|reserved|chilled|cold|saved)", re.I)
# where it comes from (“aus 1 Dose Kichererbsen”, “from a 15-ounce can”) and what for: any words, but no other amount – that
# would be a second ingredient (“Aquafaba zum Binden 200 g Zucker”)
_FROM_OR_FOR = re.compile(r"\s*(?:(?:aus|von|vom|der|des|from|of)\b(?:\s+(?:a|an|the|einer|einem|der|dem))?(?:\s+[\d.,/½¼¾⅓⅔-]+)?|"
                          r"(?:zum|zur|für|for|to(?!\s+taste))\b)[^\d½¼¾⅓⅔]*$", re.I)
_TO_TASTE = re.compile(r"\s*(?:nach (?:geschmack|belieben|bedarf)|bei bedarf|to taste|as needed|at room temperature)\s*$", re.I)
_NEXT_PART = re.compile(r"[,;:()|•\n–—]|\.\s|\s-\s")
_NEW_ITEM = re.compile(r"[;|•\n]|,(?!\d)")
# a second ingredient in the line (“Aquafaba und 200 g Zucker”)
_SECOND = re.compile(r"\b(?:und|u|and|plus|bzw|sowie|mit|with|w|samt|inkl|inklusive)\b|[&+/]", re.I)
_JAR_OF = re.compile(r"\b(?:glas|dose)\s+mit\s+(?=(?-i:[a-zäöüß]+en\s+){0,2}" + _LIES_IN_LIQUID.pattern + ")", re.I)      # “aus dem Glas mit Kapern”
# between a liquid named first and its jar name: “Flüssigkeit (Aquafaba)”, “Flüssigkeit aus der Dose (Aquafaba)”
_FIRST_THEN = re.compile(r"\s*(?:(?:aus|von|vom|der|des|from|of)\b[^,;:(]*)?\(?\s*$", re.I)


def _words(text):
    return re.findall(r"[^\W\d_]+", _AMOUNT.sub(" ", text))


def _is_liquid(line, m):
    """Is the jar liquid (m: where it stands in the line) the ingredient itself, and the only one – not what another
    one is made of or lies in (“vegane Mayonnaise mit Aquafaba”), nor followed by more (“Aquafaba, 150 g Zucker”)? Only what is known to be harmless may
    stand next to it: too much on the list beats an ingredient that is missing."""
    first = _LIQUID_FIRST.search(line)
    if first and first.end() <= m.start():
        if not _FIRST_THEN.match(line[first.end():m.start()]):
            return False
    elif _NEW_ITEM.search(line[:m.start()]) or not all(_BEFORE_LIQUID.fullmatch(w) for w in _words(line[:m.start()])):
        return False
    rest = re.sub(r"(?:(?<=[/(])|/)\s*" + ingredients.JAR_LIQUID.pattern, " ", line[m.end():], flags=re.I)
    rest = re.sub(r"\s*/\s*(?=\W|$)|/\s*$", " ", rest)
    rest = _JAR_OF.sub("Glas ", rest)
    if line[m.end():m.end() + 1] == "-" or _SECOND.search(re.sub(r"\d\s*/\s*\d", " ", rest)):
        return False
    return all(_FROM_OR_FOR.match(part) or _TO_TASTE.match(part) or all(_AFTER_LIQUID.fullmatch(w) for w in _words(part))
               for part in _NEXT_PART.split(rest))


@functools.lru_cache(512)               # asked for every bought line by every liquid line of a recipe (F76)
def _in_liquid(line):
    """Does the line buy a jar or can of something that lies in liquid? Both in one item: “1 Glas Honig, 2 Zwiebeln” is not."""
    return any(_packed(part) and _LIES_IN_LIQUID.search(part) for part in _items(line))


def _is_dry(line):
    """A dry form of the product, which brings no liquid – anywhere in the line, also in a note or behind a comma
    (“Kichererbsen (400 g, getrocknet)”, “…, getrocknet”); “trocken getupft” only says what to do with it."""
    t = _PAT_DRY.sub(" ", line)
    return bool(_DRY.search(_NOTE.sub(" ", t).split(",")[0]) or any(_DRY.search(n) for n in _NOTE.findall(t))
                or _DRY_GOODS.search(t))


def _itself(line):
    """The product a line buys, without what it is made of (“250 g Hummus aus Kichererbsen” -> “250 g Hummus”) – a
    container or an amount alone is no product (“1 Glas mit Kapern”), and where it comes from stays (“aus dem Glas”)."""
    m = _MADE_OF.search(line)
    if not m or _packed(line[m.end():]) or _CANNED.match(line[m.start():]):         # “from a can”
        return line
    rest = _MEASURE.sub(" ", line[:m.start()]).split()
    return line[:m.start()] if any(re.search(r"\w{3}", w) and not _CONTAINER.match(w) for w in rest) else line


def _after_container(words):
    """A source phrase without its container: “large can of white beans” -> of white beans, “white bean can” -> white bean.
    Neither it nor its size is a product: “can” is no sign that the chickpea can is meant (Copilot on #192)."""
    end = next((i for i, w in enumerate(words) if i and w.lower() in _PHRASE_END), len(words))
    at = next((i for i, w in enumerate(words[:end]) if _CONTAINER.match(w)), None)
    if at is None:
        return words
    return words[at + 1:] or [w for w in words[:at] if not _HOW_LARGE.fullmatch(w)]


def _source_words(line):
    """The words of the first source phrase that names a product: “aus dem Glas mit Kapern”, “aus dem Glas (von
    Kapern)” -> Kapern; a container or a purpose (“zum Abschmecken”) names none."""
    for m in _NAMED_FROM.finditer(_SIZE.sub(" ", line)):
        words = _after_container(m.group(1).split())
        while words and words[0].lower() in (_PHRASE_END - _PURPOSE) | _ARTICLES:
            words = words[1:]
        if words and not _CONTAINER.match(words[0]) and words[0].lower() not in _PURPOSE:
            return words
    return []


def _alt_free(line):
    """The line without the alternatives it names (in a note or after it)."""
    return _ALT_TAIL.sub("", _ALT_NOTE.sub("", line))


_PURPOSE = {"zum", "zur", "für", "for", "to"}
_ARTICLES = {"der", "die", "das", "den", "dem", "des", "ein", "eine", "einem", "einer", "the", "a", "an"}
_PHRASE_END = {"zum", "zur", "für", "mit", "ohne", "in", "im", "am", "aus", "von", "vom", "der", "des", "dem", "den", "und",
               "oder", "for", "with", "without", "and", "or", "to", "from", "of", "at"}   # “von Kapern aus dem Glas”


def _product_word(words):
    """The product in a source phrase, up to its first preposition or conjunction (“Mais zum Binden” -> Mais): the last
    noun (“roten Zwiebeln” – capitalised in German), else the last word (English: “of green onions” -> onions)."""
    end = next((i for i, w in enumerate(words) if i and w.lower() in _PHRASE_END), len(words))
    words = words[:end]
    nouns = [w for i, w in enumerate(words) if w[:1].isupper() and (i or len(words) == 1)]   # not a sentence's capital
    if nouns:
        return nouns[-1]
    return words[-1]


# a line that starts with a liquid (“Flüssigkeit (Aquafaba) aus 1 Dose Kichererbsen”) is that liquid, not its product
# (qualified: “100 ml aufgefangene Flüssigkeit”, “reserved liquid” – lower-case words only, a noun is a product)
# (possessive: dots are \W and part of a number, digits part of a word – else dots and digits can be split in n³ ways, F11)
_LIQUID_FIRST = re.compile(r"^\W*+(?:[\d.,/½¼¾]++(?:\s*+(?:[-–—]|bis|to)\s*+[\d.,/½¼¾]++)?(?:\s*+\w++\s++|\s++))?"
                           r"(?-i:[a-zäöüß]+(?:e|en|er|es|em|ed)\s+){0,2}(?:flüssigkeit|liquid|wasser|water|saft|juice|sud|lake|brine)\b", re.I)


def _bought(lines):
    """The lines a recipe buys before looking at jar liquids: no headings, nothing it makes itself (“200 g Kichererbsen
    aus der Marinade” brings no can)."""
    seen = []
    for z in ingredients.with_lone_headings(lines):
        if ingredients.is_heading(z):
            seen.append(z)
        elif not made_here(z, seen[:-1]):    # a part made earlier – the group a line is in is still being made
            yield z


def _described(line):
    """Without notes that only describe (“250 g Hummus (aus Kichererbsen)”) – a note naming a jar or can stays
    (“Gurken (aus dem Glas)”)."""
    # … not one naming another product's can (“250 g Hummus (aus Kichererbsen aus der Dose)”)
    # – but one that says what the product's own lies in (“200 g Oliven (aus dem Glas in Salzlake)”)
    def own(note):
        words = _source_words(note)
        if not words:
            return _packed(note) or bool(_CANNED.search(note) and not _LIES_IN_LIQUID.search(note))
        liquid = _product_word(words)            # (the container first: “aus Wasser und 1 Glas Tahin” is what it is made of)
        return bool(_PACKED_IN.fullmatch(liquid)) and _packed(note[:note.rfind(liquid)]) and not _LIES_IN_LIQUID.search(note)
    return _NOTE.sub(lambda m: m.group(0) if own(m.group(0)) else "", line)


def _source(line):
    """Does the line buy a product, its liquid named only in its note (“1 Dose Kichererbsen (Aquafaba aufheben)”)?"""
    t = _NOTE.sub("", line)
    return (not ingredients.JAR_LIQUID.search(t) and not _LIQUID_FIRST.search(t)
            and (any(source.search(t) for _, source in _JAR_SOURCES) or _packed(t)))


def _packed(line):
    """Is the line something bought in a jar or can (not a glass of a drink)?"""
    if not _PACKED.search(line):
        return False
    return not _GLASS_DRINK.search(line) or bool(_PACKED.search(_GLASS_OF.sub("", line)))


_LONGEST = 300
_NO_HEADING_LETTER = re.compile(r"[^A-Za-zÄÖÜäöüß-]")


@functools.lru_cache(512)               # asked for every line below it
def _heading_word(heading):
    """“## Für die Marinade” -> “marinade” (the thing a part of the recipe makes): its last word, of four letters or more.
    Taken from the end, not searched for: a row of hyphens cost its length cubed (F8)."""
    t = heading[len(ingredients.ABOUT):]
    end = len(t)
    while end and not (t[end - 1].isalnum() or t[end - 1] == "_"):
        end -= 1
    word = _NO_HEADING_LETTER.split(t[:end])[-1].strip("-")
    return word.lower() if len(word) >= 4 else None


def made_here(line, headings=()):
    """Is this ingredient line something the recipe makes itself? headings: the headings above the line."""
    t = str(line or "").lower()
    if _BOUGHT.search(t):
        return False
    if _MADE.search(t) and _FROM.search(t):
        return True
    for h in headings:
        w = _heading_word(str(h))
        if w and re.search(r"\b" + re.escape(w) + r"\b", t) and (_FROM.search(t) or _MADE.search(t)):
            return True
    return False


def to_buy(lines):
    """The ingredient lines of a recipe that are bought: no headings, nothing the recipe makes itself."""
    # a line longer than any ingredient (a page from the net) is neither a jar nor its liquid: it is not even looked at
    brought = _brings_liquid([z for z in lines or [] if len(str(z or "")) <= _LONGEST])
    return [z for z in _bought(lines) if len(str(z or "")) > _LONGEST or not _jar_liquid(z, *brought)]
