# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Allergen groups: a common allergy also matches its typical ingredient words, in all supported languages.

An allergy (or dislike) whose stored text is one of a group's names – the welcome chips in any language, the English key
or a usual alternative such as “Lupine” or “Sulfite”, compared without case and accents – matches every ingredient that
contains one of the group's words. Free text without a group keeps the plain stem match in preferences.py.

Fail-safe: a missed allergen is far worse than a needless warning. A word is in a group when it may contain the
allergen (coconut and pine nuts for nuts, beer and soy sauce for gluten, wine for sulphites …); a look-alike is only
cut out (``skip``) when it is certainly harmless for that allergy, each with its reason. Matching only sees the words of
the ingredients and, for an allergy, of the steps – ready-made products, unusual names, typos and traces can still be missed; the app says so.

Matching runs on folded text (lower case, accents and punctuation removed, words separated by single spaces):
- ``words`` match anywhere, also inside compound words and inflections (“Haselnusskrokant”, “Garnelen”, “zeevruchten”),
- ``whole`` (and every name) only as a whole word – short terms like “Ei” (not in “Reis”) or “lait” (not in “laitue”),
- ``skip`` ({reason: look-alikes}) is cut out of the text first.

The card gets each grouped entry's terms with /api/preferences (``spec``) and matches the same way (card.js
fooodieAllergenHit), so the sidebar highlights exactly what the plan leaves out.

Sources (as of 2026-12-10; tools/allergens_check.py compares them weekly with the snapshot allergens_sources.json):
- EU: Regulation (EU) No 1169/2011, Annex II (consolidated version 02011R1169-20250401) – the 14 allergens. The group
  names contain the official Annex II term of each entry in DE/EN/FR/ES/IT/NL, taken from
  https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02011R1169-20250401 (and /DE/, /FR/, /ES/, /IT/, /NL/).
- US: FDA major food allergens (FALCPA 2004 + FASTER Act 2021: milk, eggs, fish, crustacean shellfish, tree nuts,
  peanuts, wheat, soybeans, sesame), https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/food-allergies
  – tree nuts in the wider US sense (coconut, pine nut, chestnut, shea …) are in the nuts group.
- Canada: Health Canada priority food allergens (also molluscs, mustard, sulphites, wheat and triticale),
  https://www.canada.ca/en/health-canada/services/food-allergies-intolerances/food-allergies.html
Crustaceans (no. 2) and molluscs (no. 14) are two groups as in Annex II; the “shellfish” chip means both.
"""
import copy
import re
import unicodedata

import allergen_dishes as dishes
import allergen_words
import kept

# characters nobody sees (soft hyphen, zero-width space, joiners, direction marks, variants): “Erd\u00adnüsse” is one word (F35)
INVISIBLE = re.compile("[\u00ad\u034f\u061c\u180b-\u180f\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufe00-\ufe0f\ufeff]")


def _letters(t):
    t = unicodedata.normalize("NFKD", INVISIBLE.sub("", str(t or "")).lower())
    t = t.replace("ß", "ss").replace("œ", "oe").replace("æ", "ae")
    return re.sub("[\u1680\u2028\u2029]", " ", re.sub("[\u0300-\u036f]", "", t))      # blanks that NFKD keeps


def fold(t):
    """Lower case, without accents and punctuation, single spaces – the same in card.js (fooodieFold)."""
    return " ".join(re.sub(r"[^a-z0-9]+", " ", _letters(t)).split())


# “Erd- und Walnüsse”, “Kuh- oder Hafermilch”: a hanging first word that names the allergen only with the end of the last one (F61).
# Only these: other nuts are known without their end, and a compound (“Pad-Thai-Erdnuss-Sauce”) hangs nowhere
# – in Dutch the same way: “koe- of havermelk”, “volkoren- en rijstmeel”
_AND = r"(?:[,/&+]|(?:und|oder|bzw|sowie|en|of|u(?=\.))\b\.?)"
# the last word only gives a size or shape (“…nussgroße”, “…beerenförmig”): it names no food of its own, so no hanging word is
# completed from it, yet the same food named plainly anywhere else still warns (the card uses the same tail)
_SIZE_WORD = r"(?:gro(?:ß|ss)|dick|förmig|formig)(?:e[nrs]?)?"   # only the whole last word (a size/shape), not “…dicksaft”
_NO_SIZE = r"(?![a-zäöüß]*?" + _SIZE_WORD + r"(?![a-zäöüß]))"                                 # … and the last word is no size/shape
_TO = r")[-‐‑–](?=\s?" + _AND + r"(?:\s|" + _AND + r"|[a-zäöüß]{2,15}[-‐‑–]){0,12}" + _NO_SIZE   # … up to the last word, which has the end
_HANGING = re.compile(r"(?:^|[^a-zäöüß])(?:(erd" + _TO + r"(?!muskat|butternu|genu)[a-zäöüß]{0,15}?(?:n[uü](?:ss|ß)[a-zäöüß]{0,12}|kerne?n?)(?![a-zäöüß]))"
                      r"|(kuh|ziegen|schafs?|stuten|büffel|voll|mager|frisch|roh|heu|weide|kondens|trocken|dick|sauer|h"
                      r"|koe(?:ien)?|geiten|schapen|(?:half)?volle|magere|karne|rauwe"
                      + _TO + r"[a-zäöüß]{0,15}?(?:milch|melk)(?![a-zäöüß]))"
                      r"|(schlag|slag" + _TO + r"[a-zäöüß]{0,15}?(?:sahne|room)(?![a-zäöüß]))"
                      r"|(vollkorn|volkoren" + _TO + r"[a-zäöüß]{0,15}?(?:mehl|meel|bloem)(?![a-zäöüß])))", re.IGNORECASE)
_WHOLE = ("Erdnuss", "Kuhmilch", "Schlagsahne", "Vollkornmehl")          # what each of the four is, written out


_MEANT = [(re.compile(pattern, re.ASCII), name) for pattern, name in allergen_words.MEANT]
_NO_UMLAUT = re.compile(allergen_words.NO_UMLAUT, re.ASCII)


def _written_out(text):
    """A text as it is meant, before it is split (the same in card.js, fooodieWritten). What is made of it is added as parts of its
    own, nothing is put into the text: whatever the words said before is still found."""
    # (blanks for Python only: the card would not end a sentence there)
    t = re.sub("[\x1c-\x1f\x85]", " ", unicodedata.normalize("NFC", str(text or "")))
    if INVISIBLE.search(t):        # it may stand in a word or between two: both are looked at
        t = INVISIBLE.sub("", t) + "\n" + INVISIBLE.sub(" ", t)
    whole = [name for m in _HANGING.finditer(t) for name, found in zip(_WHOLE, m.groups(), strict=True) if found]
    plain = _letters(t)
    meant = [name for pattern, name in _MEANT if pattern.search(plain)]
    # “Kaese”, “Haselnuesse”: written without umlauts. Added as words of their own, “paella” stays as it is
    umlauts = [re.sub("([aou])e", r"\1", word) for word in _NO_UMLAUT.findall(plain)]
    return "\n".join([t, *whole, *meant, *umlauts])


# any hanging word with the last one, for own words: “Him- und Brombeeren”
_HUNG = re.compile(r"(?:^|[\W\d_])([^\W\d_]{2,15})[-‐‑–](?=\s?" + _AND + r"(?:\s|" + _AND
                   + r"|[^\W\d_]{2,15}[-‐‑–]){0,12}(?![^\W\d_]*?" + _SIZE_WORD + r"(?![^\W\d_]))([^\W\d_]{4,30})(?![^\W\d_]|[-‐‑–]))", re.IGNORECASE)


def hung(text):
    """Each hanging word with the last one, whose end it shares: “Him- und Brombeeren” -> {("Him", "Brombeeren")}. Which end that
    is, only an entry tells (preferences._in_hung). The same in card.js (fooodieHung)."""
    t = INVISIBLE.sub("", unicodedata.normalize("NFC", str(text or "")))
    return {(m[1], m[2]) for m in _HUNG.finditer(t)}


SEPARATORS = re.compile(r"[+,;/&|()\[\]\n]")        # the same in card.js (fooodieAllergenHit)
# in a step a sentence ends, too: “Serve with toast. The soup keeps” is no “toast the” (the same in card.js, fooodieStepParts)
_SENTENCES = re.compile(SEPARATORS.pattern + "|[.!?:…][\"”“’»')]*(?=\\s|$)|\\s[-–—]+\\s")
# a full stop that ends no sentence: “noix de St. Jacques”, “500 gr. rape”, “a 9 in. pan”
_SHORT = re.compile(r"\b(ste?|k?gr?|in(?=\. pans?\b))\.", re.IGNORECASE | re.ASCII)


def step_parts(text):
    """A step in parts: at the separators, at the end of a sentence and at a dash between words."""
    return _SENTENCES.split(_SHORT.sub(r"\1", unicodedata.normalize("NFC", text)))


# in a step, but no food (folded text; no lookbehind, the card uses the same): tools, shapes and sizes, and verbs that hold a
# food's name (“halbieren”, “Toast the spices”). Only the harmless phrase goes, never the bare name of a food: “une noix de
# beurre” keeps the butter, “el rape” stays monkfish. “pan” is a pan next to English or Dutch words, else it may be bread.
_FOR = ("(?: (?:a|en) (?:muffins?|gateaux?|cakes?|tartes?|tartelettes?|manque|silicone|kouglof|madeleines?|financiers?|souffles?|cupcakes?))")      # moule à …
NOT_FOOD = "(?:^ toast (?:lightly|gently|briefly)(?= (?:$|in (?:a|the) |for [0-9]|until ))| (?:" + "|".join((
    "(?:nudel|teig|well)holz|(?:back|kuchen|brot|butter|butterbrot|pergament|bak)papier|[a-z]+(?:schaber|messer|reibe|sieb|pinsel|gross(?:e[nrs]?)?|formig(?:e[nrs]?)?|weich(?:e[nrs]?)?|zacht)",
    "(?:wein|bier)glas|eierbecher|milchtopf|muschelform|nutcracker|(?:bread|butter) knife|cheese grater|cheesecloth|(?:wine|beer) glass",
    "tee ei|egg timer|pastry (?:brush|cutter|blender|bag)|(?:walnut|hazelnut|almond|chestnut|peanut|nut|egg) sized",
    "size of (?:a|an) (?:walnut|hazelnut|almond|chestnut|peanut|nut|egg)",
    "dough hook|fish out the|(?:ab|heraus|raus)fischen|perch the|(?:some|enough|leave|more|little|make) room|room temperature|toast (?:the|them|it)",
    "(?:and|then) toast (?:lightly|gently|briefly)(?= (?:$|in (?:a|the) |for [0-9]|until ))",
    # (the end of the word is looked for first: else a long “schwenkschwenk…1” costs its length squared, F1)
    "(?=[a-z]* )[a-z]*(?:halbier|probier|schwenk)[a-z]*|(?:zer|ein|ab|auf|aus)?reiss(?:en|t)|(?:um)?kreis(?:e[ns]?|formig[a-z]*)?|preis(?:e[ns]?)?"
    "|zerbrosel[a-z]*|zu schnecken",
    "creamy(?! (?:sauce|topping) )|buttery|nutty|nussig[a-z]*|milchig[a-z]*|cremeu(?:x|ses?)|soyeu(?:x|ses?)",
    "wrap (?:the|it|them|each|tightly|loosely|up|(?:in|with) (?:foil|plastic|cling|parchment|paper|a))|(?:plastic|cling|saran) wrap|filo da cucina",
    "cocottes?|(?:le|un|du|au|votre|ce) moule" + _FOR + "?|(?:de)?moul(?:er|ez|age)|demoul[a-z]*|moules? individuels?",
    "(?:(?:graiss|rempl)[a-z]+ (?:(?:un|le|les|des|vos) )?|dans (?:(?:un|le|les|des|vos|de petits|des petits|[0-9]+) )?)moules?" + _FOR + "?",
    "moules?" + _FOR,
    "une noix de(?! (?:coco|cajou|pecan|macadamia|grenoble|bresil) )"
    "|(?:taille|grosseur) d une (?:noix|noisette|amande)",
    "una nuez de(?! (?:macadamia|brasil|castilla|california|pecan|la india|caju|nogal) )"
    "|(?:tamano|medida) de una (?:nuez|avellana|almendra)",
    "una noce di(?! (?:cocco|pecan|macadamia|sorrento|grenoble|california) )"
    "|(?:grand[ei] come|grandezza di|dimension[ei] di) una (?:noce|nocciola|mandorla)",
    "de taart(?= (?:afkoelen|rusten|uit de (?:oven|vorm)) )",
    "raspe?n? met (?:een|de) (?:fijne |grove )?kaasrasp",             # (“bestrooi met de kaasrasp” is the grated cheese)
    "grootte van een (?:walnoot|hazelnoot|amandel|ei)",
    "(?:este|esten|quede|queden|vea|vean|bien|ligeramente|superficie|masa|cebollas?|verduras?|patatas?) (?:dorad|cuajad)[ao]s?",
    "(?:hacer|haz|formar|obtener) una pasta|una pasta (?:homogenea|suave|espesa)|al sole",
    "(?:an?|the|your|same|another|separate|large|big|small|medium|wide|deep|shallow|heavy|hot|warm|cold|dry|clean|empty|greased|oiled"
    "|stick|nonstick|bottomed|iron|frying|saute|grill|roasting|baking|cake|loaf|oven|heat|preheat|put|remove|shake|swirl|rotate|grease|return|cover|sheet|muffin|inch|to|into|in|from|each"
    "|een|hete|warme|droge|koude|grote|ruime|kleine|diepe|brede|zware|dezelfde|(?:in|uit|van|naar|op|met|haal|verwarm|verhit|zet|schud|laat"
    "|neem|roer|vet|leg|plaats) de)"
    " pans?(?! (?:carre|di|grattato|duro|rallado|integral|de|con|dulce|rustico|tostado|crujiente"
    "|casero|blanco|negro|frances|fresco|acimo|pita|recien|soffice|bauletto|briosciato|tostato|brioche) )",
    # the bottom of a pan or mould where nothing else is named, and at full power (“à fond”). In doubt it is the stock
    # (“ajouter le fond”, “le fond de poulet”, “le fond chaud”) and stays; “un fond de moules” is one of mussels. A mould is
    # “le moule”, “la moule” a mussel: where it can be either (“de chaque moule”, “des moules”), only the bottom goes
    "fonds? (?:du|d une?|des|de (?:la|l|votre|vos|ce|cette|chaque)) (?:petite?s? |grande?s? )?(?:plat|poele|casserole|cocotte"
    "|marmite|assiette|verre|verrine|ramequin|tourtiere|saladier)s?",
    "fonds? (?:du|d un|de ce) (?:petit |grand )?moule" + _FOR + "?",
    "fonds? de (?:votre|chaque)(?= moule )|fonds (?:des|de vos)(?= moules )",
    "(?:gratt|racl|chemis|tapiss)(?:er|ez|e|ant) (?:le|les) fonds?(?= (?:$|(?:et|avec|puis) ))",
    "(?:gratt|racl|chemis|tapiss|garn|napp|(?:re)?couvr|fonc)(?:er|ir|ez|issez|e|ant) (?:le|les) fonds?"
    "(?= (?:des|de vos|de ces) moules )",
    "(?:re)?(?:couvr|garn|napp|fonc)(?:ir|ez|issez|er) (?:le|les) fonds?(?= (?:$|et (?:les|le|la|ses) (?:bords?|parois?) ))",
    "a fond(?= (?:$|(?:et|avec|puis|pour|pendant|epais|amovible) ))",
    "pans? (?:over|with|on|until|and|is|off|from|juices|drippings|fry|fried|seared)",
)) + "))(?= )"
_not_food = re.compile(NOT_FOOD, re.MULTILINE)      # the parts of a text are looked at at once, one per line (_lines)
POTS = re.compile("töpfen", re.IGNORECASE)      # pots; folded they read like Topfen, the curd cheese (the same in card.js)
# the food, not the verb (“heat the warm wrap”; the same in card.js)
_A_WRAP = re.compile(" (an?|the|each|every|one|your|this|per|another|[0-9]+)( (?!(?:plastic|cling|saran|foil|film) )[a-z]+)? wrap(?= )")


# “beurrer les moules”, “beurrer le fond”: the butter stays, the moulds (no mussels) and their bottom go; the same in card.js
_BUTTERED = re.compile(" (beurr(?:er|ez)) (?:(?:un|le|les|des|vos) )?(?:moules?" + _FOR + "?"
                       "|fonds?(?= (?:$|(?:et|avec|puis|(?:des|de vos|de ces) moules) )))(?= )",
                       re.MULTILINE)

_kept = kept.Kept(4_000_000)       # folded lines and steps: every allergen group and every person asks for the same ones


def _lines(parts):
    """The parts of a text folded, one per line (“ cream \n milk ”): no word or phrase goes from one into the next."""
    t = re.sub(r"[^a-z0-9\n]+", " ", _letters("\n".join(parts)))
    return " %s " % re.sub(r" ?\n[ \n]*", " \n ", t).strip()


def _line_food(text):
    """An ingredient line in its parts: at the separators, and once more as a step is split, too – “For the rice: milk” holds no
    rice milk (F60). Both, so that nothing is lost: “soy - sauce”."""
    def make():
        t = _written_out(text)
        whole = SEPARATORS.split(t)
        known = set(whole)
        return _lines(whole + [p for p in step_parts(t) if p not in known])
    return _kept.get(("line", text), len(text), make)


def _step_food(text):
    """The parts of a step without tools and shapes."""
    return _kept.get(("step", text), len(text),
                     lambda: _food(_lines(step_parts(POTS.sub(" ", _written_out(text))))))


def _food(text):
    """A folded step without tools and shapes; a wrap to eat stays, the verb goes."""
    return _not_food.sub(" ", _BUTTERED.sub(r" \1", _A_WRAP.sub(r" \1\2 wraps", text)))


_STUFF = re.compile(" (?:aus|voll|hinein|zu|nach)?stopfen(?= )")      # the same in card.js


def own_food(text):
    """A step to look for own words in, written as preferences._norm does, its parts one per line; without tools and shapes."""
    return _food("\n".join(" %s " % " ".join(z.split()) for z in text.split("\n")))


def word_in_step(stem, text, full=""):
    """An allergy in one's own words (stem and text as preferences._norm writes them): inside a word (“Kirschtomaten”), a short
    one at its start or, from four letters on, its end (“Babymais”; “Ente” is not in “Zentrum”, “Rübe” not in “darüber”).
    full: the whole word entered. From five letters on it counts anywhere, too: the stem of “Tomate” has only four."""
    return word_in_food(stem, own_food(text), full)


def word_in_food(stem, t, full=""):
    """word_in_step for a text own_food() has made ready: once per step, not once per entry (F34)."""
    stem, full = " ".join(stem.split()), " ".join(full.split())
    if full == "topfen":          # curd cheese: its stem is a pot (“im Kochtopf”), only the whole word counts, not stuffing
        return full in _STUFF.sub(" ", t)
    if len(full) > 4 and full in t:
        return True
    return stem in t if len(stem) > 4 else " " + stem in t or len(stem) == 4 and stem + " " in t


# “2 fish cake pan-fried” is fried in a pan, no “cake pan”: an exclusion that ends with a pan leaves it alone (the same in card.js)
_PAN_FRIED = "(?! (?:fried|fry|seared|roasted|toasted|cooked|grilled|browned|crisped|crisp|sauteed|charred|braised) )"


def _pan(w):
    return re.escape(w) + (_PAN_FRIED if w.endswith(" pan") else "")


def _longest_first(words):
    return sorted(set(words), key=lambda w: (-len(w), w))


class Group:
    def __init__(self, key, names, words, whole=(), skip=None, dishes_of=None):
        self.key = key
        self.names = {fold(n) for n in (key, *names)}
        # (dishes by their name, too: “Spätzle” are gluten and eggs)
        of = [dishes.BY_GROUP[k] for k in dishes_of or (key,) if k in dishes.BY_GROUP]
        self.named = (sorted({fold(w) for w in words}), sorted(self.names | {fold(w) for w in whole}))      # without the dishes
        self.words = sorted({*self.named[0], *(w for dish, _alone in of for w in dish)})
        self.whole = sorted({*self.named[1], *(w for _dish, alone in of for w in alone)})
        self.reasons = {**(skip or {}), **(dishes.NOT_THE_DISH if of else {}), **dishes.NOT_IN.get(key, {})}
        every = [w for ws in self.reasons.values() for w in ws]
        # an exclusion ends with the word, plus at most an inflection ending (-e, -n, -s, -en, -er, -es …; never a word
        # of its own like “nut” in “cocoanut”) – it never eats the start of a longer word (“coconut milk” in
        # “coconut milkshake”); such a compound is checked like any other word (fail-safe).
        # It also starts with a word: “oat milk” never takes the milk out of “goat milk” (a consumed space, no
        # lookbehind – Safari before 16.4 cannot compile one; the space comes back as the replacement).
        # A leading * also covers every compound the word ends (“*schmalz”: Butterschmalz is fat, no malt), a leading and
        # trailing * the word anywhere (“*schwein*”: Schweinefilet, Wildschweinbraten are pork, never wine).
        self.skip = _longest_first(fold(w) for w in every if "*" not in w)
        self.suffix = _longest_first(fold(w) for w in every if w.startswith("*") and not w.endswith("*"))
        self.inner = _longest_first(fold(w) for w in every if w.startswith("*") and w.endswith("*"))
        end = "(?:e|n|s|en|er|es|ns|ern|nen)?(?= )"
        parts = []
        if self.skip:
            parts.append(" (?:%s)%s" % ("|".join(map(_pan, self.skip)), end))
        if self.suffix:
            parts.append("(?:%s)%s" % ("|".join(map(re.escape, self.suffix)), end))
        if self.inner:
            parts.append("|".join(map(re.escape, self.inner)))
        self._skip = re.compile("|".join(parts)) if parts else None
        self.compile()

    def compile(self):
        self.lines = sorted(dishes.LINES_ONLY.intersection(self.words + self.whole).difference(*self.named))
        self._hit, self._hit_step = (
            re.compile("|".join([*(re.escape(w) for w in self.words if w not in out), *(" %s " % re.escape(w) for w in self.whole if w not in out)]))
            for out in ((), self.lines))

    def plain(self):
        """The group by the names of the allergen alone, without the dishes: is it said that peanuts are in it? “Form the dumplings”
        names no new ingredient, and sushi rice is no fish."""
        g = copy.copy(self)
        g.words, g.whole = self.named
        g.compile()
        return g

    def hits(self, text):
        """Each part of a line on its own (split at + , ; / & | and brackets, and as a step): folding would join “coconut + milk” to
        “coconut milk” and the exclusion would hide the milk."""
        return self._found(_line_food(str(text or "")), self._hit)

    def in_step(self, text):
        """hits() for a step of the method: running text, where tools and shapes carry the names of food, too."""
        return self._found(_step_food(str(text or "")), self._hit_step)

    def _found(self, t, hit):
        if self._skip:
            t = self._skip.sub(" ", t)
        return bool(hit.search(t))

    def spec(self):
        """The terms for the card (folded, plain data)."""
        return {"words": self.words, "whole": self.whole, "skip": self.skip, "suffix": self.suffix, "inner": self.inner,
                "tools": NOT_FOOD, "lines": self.lines,
                "meant": allergen_words.MEANT, "umlaut": allergen_words.NO_UMLAUT}


GROUPS = {g.key: g for g in (
    Group("nuts",                 # EU Annex II no. 8, plus the wider US tree nuts (coconut, pine nut, chestnut, shea …)
          ("nut", "tree nuts", "Nüsse", "Nuss", "Schalenfrüchte", "frutos secos", "frutos de cascara", "fruits à coque",
           "noix", "frutta a guscio", "noci", "noten", "notenallergie"),
          ("hazelnut", "walnut", "almond", "cashew", "pecan", "pistachio", "macadamia", "brazil nut", "pine nut",
           "chestnut", "coconut", "nutella", "nougat", "marzipan", "pralin", "pesto", "amaretto", "amaretti",
           "frangelico", "nocino", "nuss", "nusse", "mandel", "pistazie", "pekan", "pinienkern", "kastanie", "marone",
           "maroni", "kokos", "krokant", "noisette", "amande", "cajou", "pistache", "pignon", "chataigne", "marron",
           "noix", "massepain", "nuez", "nueces", "avellana", "almendra", "anacardo", "pistacho", "pinon", "castana",
           "coco", "mazapan", "nocciol", "mandorl", "anacardi", "pistacchi", "pinoli", "castagn", "cocco",
           "marzapane", "noot", "noten", "amandel", "pijnboompit", "kastanje", "kaschu", "paranuss", "pacana", "alfoncigo",
           "acagiu", "paranot", "shea", "karite", "hickory", "pili", "ginkgo", "lychee nut", "beechnut", "bucheckern", "butternut",
           "frangipan", "gianduj", "turron", "torrone"),
          ("nuts", "noce"),
          {"champignons are mushrooms (“pignon” is the pine nut)": ("*champignon*",),
           "nutmeg is a seed spice, not a nut": (
              "nutmeg", "muskatnuss", "muskatnusse", "noix de muscade", "nuez moscada", "noce moscata", "nootmuskaat"),
           "butternut squash is a pumpkin (a lone “butternut” may be the nut and stays)": (
               "butternut squash", "butternut kurbis", "butternutkurbis", "butternusskurbis", "butternut pumpkin", "courge butternut",
               "zucca butternut", "calabaza butternut", "butternutpompoen"),
           "beurre noisette is browned butter (named after its colour)": ("beurre noisette",),
           "noix de Saint-Jacques is scallop meat": ("noix de saint jacques", "noix de st jacques"),
           "water chestnut is a water plant tuber": ("wasserkastanie", "water chestnut", "chataigne d eau"),
           "cocoa is no coconut": ("cocoa",),
           "Hefeknoten etc. are yeast-dough knots": ("*knoten",),
           "Genuss, shears, a watermelon and pitted olives only contain the letters; azúcar marrón is brown sugar": (
               "genuss", "genusse", "genussvoll", "genusslich", "hochgenuss", "shear", "shears", "cocomero", "cocomeri", "*cocotte*",
               "*snocciol*", "*denocciol*", "il nocciolo", "dal nocciolo", "senza nocciolo", "azucar marron", "zucchero marrone")}),
    Group("peanuts",              # EU Annex II no. 5
          ("peanut", "aardnoten", "aardnoot", "Erdnüsse", "Erdnuss", "cacahuetes", "cacahuete", "cacahuètes", "maní", "arachides", "arachide",
           "arachidi", "pinda's", "pinda"),
          ("peanut", "groundnut", "erdnuss", "erdnusse", "cacahuet", "cacahuate", "arachid", "pinda", "nocciolin",
           "apenoot", "aardnoot", "aardnoten", "satay"),
          ("mani", "manies", "sate")),
    Group("gluten",               # EU Annex II no. 1 (wheat, rye, barley, oats, spelt, khorasan), US/Canada: wheat, triticale
          ("Gluten", "glutine", "cereals containing gluten", "glutenhaltiges Getreide", "cereales que contengan gluten",
           "céréales contenant du gluten", "cereali contenenti glutine", "glutenbevattende granen", "Weizen", "wheat",
           "blé", "trigo", "grano", "tarwe", "celiac", "coeliac", "Zöliakie", "celiaquía", "cœliaquie", "celiachia", "coeliakie"),
          ("wheat", "weizen", "trigo", "frumento", "tarwe", "flour", "mehl", "farine", "harina", "farina", "bloem",
           "meel", "barley", "gerst", "cebada", "orzo", "rogge", "seigle", "centeno", "segale", "spelt",
           "dinkel", "epeautre", "espelta", "farro", "hafer", "avoine", "avena", "haver", "oatmeal", "emmer",
           "einkorn", "kamut", "khorasan", "triticale", "grunkern", "freekeh", "bulgur", "boulgour", "couscous", "semolina", "semola", "semoule", "gries",
           "pasta", "nudel", "noodle", "spaghett",
           "macaroni", "makkaroni", "maccheroni", "lasagn", "tagliatell",
           "fettuccin", "tortellin", "ravioli", "gnocchi", "spatzle", "bread", "brot", "brood", "broodkruim",
           "panko", "panier", "crouton", "cracker", "biscuit", "biscott", "keks", "zwieback", "galleta", "seitan",
           "malt", "malz", "pizza", "pastry", "teig", "dough", "deeg", "sfoglia", "hojaldre", "baguette",
           "ciabatta", "focaccia", "brioche", "croissant", "pretzel", "brezel", "bier", "cerveza", "birra",
           "sojasauce", "sojasosse", "soy sauce", "soya sauce", "sauce soja", "salsa de soja",
           "salsa di soia", "sojasaus", "ketjap", "kecap", "teriyaki", "hoisin", "semmel", "brosel",
           "pitatasch", "pappardell", "tagliolin", "spirelli", "tortiglioni", "paccheri", "bagel",
           "piadin", "panini", "panino", "panecillo", "burgerbun", "kornwrap", "proteinwrap", "maiswrap", "kornpenne", "korntoast", "knodel",
           "strudel", "graupen", "udon", "ramen",
           "chapelure", "fideo", "cuscus", "pangrattato", "grissini", "beschuit", "vermicell",
           "fusilli", "maultasche", "farfalle", "rigatoni", "linguin", "orecchiett", "cannellon", "canelon", "macarron", "bucatini", "conchigli",
           "tortilla", "coquillette",
           "biskuit", "pennette"),
          ("pate", "pates", "rye", "oat", "oats", "orge", "beer", "beers", "ale", "ales", "pain", "pains", "pan", "panes", "pane", "ble", "toast",
           "toasts", "penne", "wrap", "wraps", "pita", "pitas", "naan", "migas", "orzo", "filo", "yufka", "bun", "buns"),
          {"buckwheat is not a cereal and has no gluten": ("buchweizen", "buckwheat", "sarrasin", "grano saraceno",
                                                           "alforfon", "boekweit", "buchweizenmehl",
                                                           "buckwheat flour", "farine de sarrasin",
                                                           "harina de alforfon", "farina di grano saraceno",
                                                           "boekweitmeel", "boekweitbloem"),
           "rice, maize, potato, nut and pulse flours have no gluten": (
               "reismehl", "maismehl", "mandelmehl", "kokosmehl", "kichererbsenmehl", "kartoffelmehl", "rice flour",
               "corn flour", "cornflour", "almond flour", "coconut flour", "chickpea flour", "potato flour",
               "farine de riz", "farine de mais", "harina de arroz", "harina de maiz", "farina di riso",
               "farina di mais", "rijstebloem", "rijstmeel", "maisbloem", "maismeel", "amandelmeel", "kokosmeel"),
           "rice and glass (mung bean) noodles have no gluten": ("reisnudel", "glasnudel", "rice noodle",
                                                                "glass noodle", "rice vermicelli",
                                                                "nouilles de riz", "nouille de riz"),
           "pasta sauce and tomato paste are no pasta": ("pastasauce", "pasta sauce", "pastasosse",
                                                         "pasta de tomate"),
           "Schmalz is rendered fat – also at the end of a compound (Butterschmalz)": ("*schmalz",),
           "cauliflower and sunflower (Dutch bloemkool, zonnebloem)": ("bloemkool", "zonnebloem", "zonnebloemolie", "zonnebloempitten"),
           "ginger ale is a soft drink": ("ginger ale",),
           "un filo d’olio is a drizzle of oil, a filo in a thin stream": (
               "filo d olio", "un filo di", "con filo di", "a filo di", "olio a filo", "versare a filo",
               "a filo l olio", "a filo l acqua", "a filo il", "a filo lo"),
           "geraspelt, broth, feinkörnig, steigen … only contain the letters": (
               "*raspelt", "*raspeltem", "*broth", "*feinkornig*", "*schlemmer*", "*scorzoner*", "sforzo", "steige", "steigt", "steigend", "steigern",
               "steigert", "gesteigert", "ansteigen", "ansteigt", "aufsteigen", "aufsteigt", "aufsteigend", "impastare",
               "halbier", "halbiert", "mehlig", "mehligkochend"),
           "sweetbread is offal (in one word it may be a sweet bread, too)": (
               "veal sweetbread", "calf sweetbread", "lamb sweetbread", "beef sweetbread"),
           "whole grains of pepper, coffee or maize, a steamer basket": (
               "pimienta en grano", "grano de pimienta", "cafe en grano", "maiz en grano", "panier vapeur")}),
    Group("milk",                 # EU Annex II no. 7 (including lactose)
          ("dairy", "Milch", "Milchprodukte", "Kuhmilch", "leche", "lácteos", "lait", "produits laitiers", "latte",
           "latticini", "melk", "zuivel", "lactose", "Laktose"),
          ("milk", "milch", "leche", "latte", "melk", "cream", "sahne", "rahm", "creme", "crema", "panna",
           "schlagobers", "slagroom", "kookroom", "butter", "beurre", "mantequilla", "burro", "boter", "cheese",
           "kase", "fromage", "queso", "formaggi", "kaas", "parmesan", "parmezaan", "parmigian", "grana padano", "mozzarella",
           "ricotta", "mascarpone", "gouda", "emmental", "cheddar", "gruyere", "pecorino", "camembert",
           "gorgonzola", "raclette", "halloumi", "burrata", "provolone", "manchego", "roquefort", "requeson",
           "quark", "joghurt", "jogurt", "yoghurt", "yogur", "yaourt", "kefir", "skyr", "whey", "molke", "schmand",
           "kwark", "lactose", "laktose", "lattosio", "lactosa", "casein", "kasein", "custard", "pudding", "bechamel",
           "besciamella", "dulce de leche", "ghee", "topfen", "paneer", "cuajada", "taleggio", "stracchin",
           "edamer", "edammer", "tilsit", "reblochon", "fontina", "asiago", "scamorza", "stilton", "leerdammer", "greyerzer",
           "obazda", "obatzda", "philadelphia", "appenzeller", "bergkase", "harzer", "limburger", "munster kase"),
          ("lait", "laits", "nata", "natas", "room", "obers", "feta", "brie", "curd", "curds", "comte", "grana", "edam"),
          {"plant drinks and coconut cream contain no cow's milk": (
              "kokosmilch", "kokosnussmilch", "coconut milk", "lait de coco", "leche de coco", "latte di cocco",
              "kokosmelk", "mandelmilch", "almond milk", "lait d amande", "leche de almendra", "latte di mandorla",
              "amandelmelk", "hafermilch", "oat milk", "lait d avoine", "leche de avena", "latte di avena", "havermelk",
              "sojamilch", "soy milk", "soya milk", "lait de soja", "leche de soja", "latte di soia", "sojamelk",
              "reismilch", "rice milk", "lait de riz", "leche de arroz", "latte di riso", "rijstmelk", "kokoscreme",
              "kokossahne", "coconut cream", "creme de coco", "crema di cocco"),
           "nut and seed butters, cocoa butter and butter beans are no dairy": (
              "erdnussbutter", "peanut butter", "almond butter", "kakaobutter", "cocoa butter",
              "cacao butter", "butterbohne", "butter bean", "beurre de cacahuete", "beurre de cacao",
              "mantequilla de cacahuete", "mantequilla de mani", "burro di arachidi", "burro di cacao", "pindakaas"),
           "bean curd is tofu": ("bean curd", "beancurd"),
           "pots and stuffing are no Topfen, breadcrumbs (gepaneerd) no paneer": (
              "*gepaneerd*",
              "*kochtopfen", "*eintopfen", "stopfen", "ausstopfen", "vollstopfen", "hineinstopfen", "paneermeel"),
           "butternut squash is a pumpkin": ("butternut", "butternuss"),
           "cream of tartar is a grape salt; balsamic cream and crème de cassis have no milk": (
              "cream of tartar", "creme de cassis", "crema di balsamico", "crema di aceto", "crema balsamica",
              "balsamico creme", "balsamicocreme", "balsamic cream", "creme balsamique"),
           "Bleche are baking trays, not leche": ("*bleche",),
           "Blätter, Platte, glatt, Rahmen, flatten … only contain the letters": (
              "*blatter", "*platte", "*platter", "glatte", "glatter", "glattem", "spiegelglatte", "flatten", "flattened", "flattening", "flatter", "latter",
              "rahmen", "butterfly", "butterflied", "buttercup squash")}),
    Group("eggs",                 # EU Annex II no. 3
          ("egg", "Eier", "Ei", "Hühnerei", "huevos", "huevo", "œufs", "œuf", "uova", "uovo", "eieren"),
          ("egg", "eier", "eigelb", "eiweiss", "eiklar", "eidotter", "eischnee", "ruhrei", "spiegelei", "huhnerei",
           "vollei", "flussigei", "trockenei", "eipulver", "wachtelei", "freilandei",
           "oeuf", "huevo", "uovo", "uova", "tuorl", "albume", "eidooier", "eiwit", "eigeel", "yolk", "mayonnaise", "mayonaise",
           "mayonesa", "maionese", "meringue", "merengue", "meringa", "baiser", "custard", "zabaione", "zabaglione",
           "carbonara", "hollandaise", "bearnaise", "aioli", "alioli", "remoulade", "biskuit"),
          ("ei", "solei", "mayo", "yema", "yemas", "clara", "claras"),
          {"eggplant (aubergine) is a vegetable": ("eggplant", "eierfrucht"),
           "veggie and Reggiano only contain the letters": ("veggie", "reggiano", "reggio"),
           "bœuf is beef": ("boeuf",),
           "Eierschwammerl are chanterelle mushrooms": ("eierschwammerl",),
           "Feier, zweierlei, leggermente, galleggiare, nuovo … only contain the letters": (
               "feier", "feiertag", "dreierlei", "zweierlei", "leggero", "leggera", "leggeri", "leggermente", "correggere", "proteggere",
               "nuovo", "nuova", "nuovi", "nuove", "nuovamente", "*eggia*", "*eggio*", "schegge")}),
    Group("fish",                 # EU Annex II no. 4
          ("Fisch", "Fische", "pescado", "pescados", "poisson", "poissons", "pesce", "vis"),
          ("fish", "fisch", "pescad", "pesce", "poisson", "salmon", "lachs", "saumon", "salmone", "zalm", "tuna",
           "atun", "tonno", "tonijn", "kabeljau", "cabillaud", "bacalao", "baccala", "merluz", "stoccafisso",
           "dorsch", "anchov", "sardell", "anchois", "anchoa", "acciug", "alici", "ansjovis", "sardin", "trout",
           "forel", "truite", "trucha", "trota", "herring", "hering", "matjes", "rollmops", "hareng", "arenque", "aringa", "haring",
           "mackerel", "makrele", "maquereau", "caballa", "sgombro", "makreel", "haddock", "pollock", "seehecht",
           "tilapia", "pangasius", "dorade", "branzino", "lubina", "surimi", "caviar", "kaviar", "bottarga",
           "worcester", "nuoc mam", "nam pla", "colatura", "dashi", "bonito", "visfilet", "vissaus", "vissoep",
           "heilbutt", "scholle", "barsch", "seezunge", "steinbutt", "karpfen", "hechtfilet", "aalfilet", "raucheraal", "saibling", "seeteufel",
           "sprotte", "halibut", "plaice", "turbot", "sea bass", "seabass", "whiting", "snapper", "sprat", "kippers",
           "mahi mahi", "fletan", "eglefin", "filet de bar", "filets de bar", "loup de mer", "lieu noir", "lieu jaune", "anguil",
           "lenguado", "boqueron", "sogliola", "spigola", "nasello", "heilbot", "zeebaars", "koolvis", "schelvis", "wijting", "sardien",
           "zeetong", "tongfilet", "tongschar", "zanderfilet", "welsfilet", "flunder", "flounder", "rotzunge", "daurade", "merlan", "limande",
           "rodaballo", "besugo", "platessa", "coda di rospo", "code di rospo", "zeeduivel", "snoekbaars"),
          ("vis", "vissen", "thon", "thons", "cod", "hake", "zander", "pez", "aal", "wels", "hecht", "buckling", "bucklinge", "sole", "soles",
           "carp", "eel", "eels", "pike", "perch", "bream", "coley", "kipper", "colin", "merlu", "merlus", "carpe", "lotte", "raie", "grouper",
           "groupers", "brochet", "brochets", "skrei", "sandre", "sandres",
           "rouget", "rougets", "corvina", "triglia", "triglie", "mullet", "mullets", "rapes", "g rape", "1 rape", "2 rape", "3 rape", "4 rape",
           "5 rape", "6 rape", "8 rape", "kg rape", "gr rape",
           "al rape", "un rape", "rape mediano", "el rape", "de rape",
           "rape en", "rape fresco", "rape limpio", "rape grande",
           "rape congelado",
           "dorada", "doradas",
           "orata", "orate", "schol", "schollen", "tong", "paling", "snoek", "rochen", "rochenflugel"),
          {"shellfish and squid are no fish (the shellfish group has them)": (
              "shellfish", "*tintenfisch*", "cuttlefish", "crayfish", "jellyfish"),
           "Lachsschinken is pork": ("lachsschinken",),
           "Italian rape are turnips, rape oil is a plant oil; al sole means in the sun, die Sole is brine": (
              "in die sole", "in der sole", "sole aufkochen", "sole abkuhlen", "salzsole",
              "cime di rape", "rape rosse", "rape bianche", "di rape", "foglie de rape", "rape oil", "rape seed", "al sole"),
           "browned, not the fish": ("cebolla dorada", "cipolla dorata", "carne dorada"),
           "olives (aceituna), sharing, gathering, flax (Flachs) … only contain the letters": (
              "*aceituna*", "fortuna", "opportunamente", "sharing", "gathering", "calici", "flachs", "flachssamen")}),
    Group("crustaceans",          # EU Annex II no. 2
          ("Krebstiere", "Krustentiere", "crustacean", "crustáceos", "crustaceos", "crustacea", "crostaceo"),
          ("crustac", "crostace", "krebstier", "krustentier", "schaaldier", "shrimp", "prawn", "crab", "lobster",
           "crayfish", "langoust", "langost", "languste", "cigala", "scampi", "krill", "garnele", "krab", "krebs", "hummer", "crevette",
           "homard", "ecrevisse", "gamba", "camaron", "cangrejo", "bogavante", "gamber", "granchi", "aragost",
           "astice", "garnaal", "garnalen", "kreeft"),
          ()),
    Group("molluscs",             # EU Annex II no. 14
          ("mollusc", "mollusks", "mollusk", "Weichtiere", "Weichtier", "mollusques", "moluscos", "molluschi",
           "weekdieren", "schelpdieren"),
          ("mollus", "molusc", "weichtier", "weekdier", "schelpdier", "mussel", "clam", "oyster", "scallop", "squid",
           "octopus", "calamar", "calmar", "petoncle", "cuttlefish", "snail", "escargot", "whelk", "abalone", "kalmar", "tintenfisch",
           "oktopus", "krake", "auster", "muschel", "schnecke", "moule", "huitre", "jacques", "poulpe", "seiche",
           "palourde", "bulot", "bigorneau", "mejillon", "almeja", "ostric", "vieira", "pulpo", "sepia", "chipiron",
           "caracol", "cozz", "vongol", "capesant", "polpo", "seppi", "lumach", "mossel", "oester", "jakobsschelp",
           "inktvis", "slak"),
          ("ostra", "ostras", "coquilles"),
          {"shell-shaped pasta is pasta, semoule is semolina": ("muschelnudel", "semoule"),
           "oyster mushrooms are mushrooms": ("austernpilz", "oyster mushroom", "oesterzwam", "oesterzwammen"),
           "scalloped potatoes are a potato gratin": ("scalloped",),
           "a clamp holds a lid": ("clamp", "clamped"),
           "sweet yeast rolls (Schnecken) are pastry": ("zimtschnecke", "nussschnecke", "rosinenschnecke",
                                                        "puddingschnecke", "quarkschnecke", "schneckennudel")}),
    Group("soy",                  # EU Annex II no. 6
          ("soya", "Soja", "soia", "Sojabohnen", "soybeans", "soybean", "soja bohnen"),
          ("soja", "soy", "soia", "tofu", "tempeh", "edamame", "miso", "shoyu", "ketjap", "kecap", "teriyaki",
           "hoisin"),
          ("tamari", "natto"),
          {"soyez, permiso and compromiso only contain the letters": ("soyez", "permiso", "compromiso")}),
    Group("celery",               # EU Annex II no. 9
          ("Sellerie", "apio", "céleri", "sedano", "selderij", "selder"),
          ("celery", "celeri", "sellerie", "apio", "sedano", "selder", "suppengrun", "suppengemuse", "soepgroente"),
          (), {"tapioca is starch from cassava": ("*tapioca*",)}),
    Group("mustard",              # EU Annex II no. 10
          ("Senf", "mostaza", "moutarde", "senape", "mosterd"),
          ("mustard", "senf", "mostaza", "moutarde", "senape", "mostard", "mosterd", "dijon", "remoulade"),
          (), {"Ochsenfleisch, Hasenfilet, Linsenfrikadelle, Eisenform … only contain the letters": (
              "ochsenfleisch", "ochsenfilet", "ochsenfond", "ochsenfett", "hasenfleisch", "hasenfilet", "hasenfond", "linsenfrikadelle",
              "linsenfullung", "linsenfladen", "erbsenflocke", "erbsenfalafel", "eisenform", "gusseisenform", "dosenfisch", "dosenfrucht",
              "dosenfruchte", "dosenfleisch", "riesenfladen", "sossenfond", "essenfertig")}),
    Group("sesame",               # EU Annex II no. 11
          ("Sesam", "Sesamsamen", "sesame seeds", "graines de sésame", "granos de sésamo", "semi di sesamo", "sésamo", "sésame", "sesamo", "sesamzaad"),
          ("sesam", "tahin", "gomasio", "gomashio", "halva", "halwa", "helva", "hummus", "houmous", "za atar",
           "zaatar", "furikake", "ajonjoli"),
          ("humus",)),
    Group("lupin",                # EU Annex II no. 13
          ("lupins", "Lupine", "Lupinen", "lupino", "lupini", "altramuz", "altramuces", "lupinen"),
          ("lupin", "lupine", "lupino", "lupini", "altramu", "tremoco"), ("chochos", "tarwi")),
    Group("sulphites",            # EU Annex II no. 12
          ("sulphite", "Sulphite", "Schwefeldioxid und Sulphite", "sulphur dioxide and sulphites", "Zwaveldioxide",
           "dióxido de azufre", "anidride solforosa", "sulfiet",
           "anhydride sulfureux et sulfites", "dióxido de azufre y sulfitos", "anidride solforosa e solfiti",
           "zwaveldioxide en sulfieten", "sulfite", "sulfites", "Sulfite", "Schwefel", "Schwefeldioxid", "sulphur dioxide",
           "sulfitos", "solfiti", "sulfieten", "anhydride sulfureux"),
          ("sulfit", "sulphit", "schwefel", "sulfito", "solfit", "sulfiet", "sulfur", "sulphur", "wine", "wein",
           "vino", "wijn", "sekt", "champagne", "prosecco", "sherry", "marsala", "madeira", "vermouth", "wermut",
           "cidre", "cider", "vinegar", "essig", "vinaigre", "aceto", "azijn", "vinagre", "balsamic", "balsamico",
           "raisin", "rosine", "sultan", "dried fruit", "trockenobst", "trockenfrucht", "dorrobst", "dried apricot",
           "getrocknete aprikose"),
          ("vin", "vins", "cava"),
          {"Schwein is pork – also in compounds (Schweinefilet, Schweinebauch)": ("*schwein*",),
           "Weinstein is a grape salt without sulphites": ("weinstein", "weinsteinbackpulver", "weinsteinsaure"),
           "twine, bovino, acetosa (sorrel), verdwijnen, Insekten only contain the letters": (
              "twine", "bovino", "ovino", "acetosa", "*verdwijn*", "zwijn", "everzwijn", "insekt")}),
)}
# The “shellfish” chip (and the chip labels it had before, e.g. French “crustacés”) means crustaceans AND molluscs.
# Fail-safe: a nut allergy also warns on peanuts (a legume, but often confused, processed together and cross-reactive) –
# the nuts group takes over every peanut term, its exclusions (nutmeg …) stay.
GROUPS["nuts"] = Group("nuts", tuple(GROUPS["nuts"].names), (*GROUPS["nuts"].named[0], *GROUPS["peanuts"].named[0]),
                       (*GROUPS["nuts"].named[1], *GROUPS["peanuts"].named[1]), GROUPS["nuts"].reasons, ("nuts", "peanuts"))
GROUPS["shellfish"] = Group(
    "shellfish",
    ("seafood", "Schalentiere", "Meeresfrüchte", "marisco", "mariscos", "fruits de mer", "frutti di mare", "zeevruchten",
     "crustacés", "crostacei", "schaaldieren", "crustacés et mollusques", "crostacei e molluschi", "schaal en weekdieren"),
    ("shellfish", "seafood", "schalentier", "meeresfrucht", "marisco", "fruits de mer", "frutti di mare", "zeevrucht",
     *GROUPS["crustaceans"].named[0], *GROUPS["molluscs"].named[0]),
    (*GROUPS["crustaceans"].named[1], *GROUPS["molluscs"].named[1]),
    {**GROUPS["crustaceans"].reasons, **GROUPS["molluscs"].reasons}, ("crustaceans", "molluscs"))
PLAIN = {k: g.plain() for k, g in GROUPS.items()}        # by the names of the allergens alone (Group.plain)

_BY_NAME = {n: g for g in GROUPS.values() for n in g.names}


def group(value):
    """The group whose name is the stored text (any language, any case), else None."""
    return _BY_NAME.get(fold(value))
