# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Brand names in ingredient lines: “1 Pck. Backin” -> “1 Pck. Backpulver”, “250 g REWE Beste Wahl Butter” -> “250 g Butter”.

Recipe pages of shops and manufacturers name their own products. In a recipe and on the shopping list the plain product is
meant (and a retailer search finds it). Two lists:
- STORE: own brands of shops and maker names in front of a product – they are left out (“Dr. Oetker Vanillezucker” -> “Vanillezucker”);
- PRODUCT: brands that stand for the product itself – they become its usual name in the language of the list.
Only whole words count; a line without a known brand stays exactly as it is.
"""
import re

# longer names first, so that “REWE Beste Wahl” goes as a whole and not just “REWE”
STORE = sorted([
    "REWE Beste Wahl", "REWE Bio", "REWE Feine Welt", "REWE", "ja!", "Gut & Günstig", "Gut&Günstig", "EDEKA Bio", "EDEKA",
    "K-Classic", "K-Bio", "Kaufland", "Milbona", "Alnatura", "dmBio", "dm Bio", "Aldi Nord", "Aldi Süd", "Aldi", "Lidl",
    "Globus",
    "Dr. Oetker", "Dr.Oetker", "Dr Oetker", "Kerrygold", "Bärenmarke", "Weihenstephan", "Landliebe", "Barilla",
    # with their product lines, so that no “Signature …” or “Value …” is left; makers whose name is part of a product
    # (“Knorr Fix”) are not in the list
    "Tesco Finest", "Tesco Value", "Tesco", "Sainsbury's", "Waitrose", "Great Value", "Kirkland Signature", "Hacendado",
    "Carrefour", "Albert Heijn", "AH Basic",
    "Esselunga", "Coop",
], key=len, reverse=True)

# brand -> plain product per language of the list (de, en, es, fr, it, nl)
PRODUCT = {
    "Backin": ("Backpulver", "baking powder", "levadura química", "levure chimique", "lievito per dolci", "bakpoeder"),
    "Mondamin": ("Speisestärke", "cornflour", "maicena", "fécule de maïs", "amido di mais", "maïzena"),
    "Gustin": ("Speisestärke", "cornflour", "maicena", "fécule de maïs", "amido di mais", "maïzena"),
    "Philadelphia": ("Frischkäse", "cream cheese", "queso crema", "fromage frais", "formaggio spalmabile", "roomkaas"),
    "Nutella": ("Nuss-Nougat-Creme", "hazelnut spread", "crema de avellanas", "pâte à tartiner", "crema di nocciole", "hazelnootpasta"),
    # brand and product named together (German pages): just the product
    "Backin Backpulver": ("Backpulver", "baking powder", "levadura química", "levure chimique", "lievito per dolci", "bakpoeder"),
    "Mondamin Speisestärke": ("Speisestärke", "cornflour", "maicena", "fécule de maïs", "amido di mais", "maïzena"),
    "Philadelphia Frischkäse": ("Frischkäse", "cream cheese", "queso crema", "fromage frais", "formaggio spalmabile", "roomkaas"),
    # a sweetened drink powder, not cocoa powder
    "Nesquik": ("Trinkkakao-Pulver", "drinking chocolate powder", "cacao soluble", "chocolat en poudre", "cacao solubile",
                "chocolademelkpoeder"),
    "Maggi Würze": ("Flüssigwürze", "liquid seasoning", "sazonador líquido", "assaisonnement liquide", "condimento liquido",
                    "vloeibare smaakmaker"),
}
_LANGUAGES = ("de", "en", "es", "fr", "it", "nl")
_MARK = r"[®™]?"


def _word(name):
    """A name as a whole word (“REWE” not in “Brewer”, “ja!” only with its “!”), with an optional ® or ™."""
    # the end also refuses ® and ™: otherwise “Nutella®-Brötchen” would match without its ® and lose the compound rule
    # a mark may also stand between the words (“Philadelphia® Frischkäse”)
    return r"(?<![\w&!])" + re.escape(name).replace(r"\ ", _MARK + r"\s+") + _MARK + (r"(?![\w&®™])" if name[-1].isalnum() else "")


# only in front of a product word: “1 Pck. Dr. Oetker” alone stays as it is, and so does a shop named as the source in a
# sentence (“die Butter von REWE schmelzen” – the word after it is no product)
_FROM = "".join(r"(?<!\b%s )" % w for w in ("von", "vom", "bei", "from", "at", "de", "du", "chez", "di", "da", "van", "bij"))
_STORE = re.compile(_FROM + r"(?:" + "|".join(_word(n) for n in STORE) + r")\s+(?=[^\W\d_])", re.I)
_FIRST_WORDS = re.compile(r"[^\W\d_][\w-]*(?:\s+[^\W\d_][\w-]*){0,2}")      # up to three words: “black beans”


def _store(m):
    """A shop or maker name goes only in front of an ingredient Fooodie knows (“Barilla Spaghetti” -> “Spaghetti”);
    before anything else – a note (“Barilla al dente”, “… nach Belieben”) or a product line (“Knorr Fix”) – it stays."""
    import ingredients                    # (brands is imported by ingredients: only when called)
    words = _FIRST_WORDS.match(m.string, m.end())             # always there: _STORE only matches before a word
    parts = (words.group(0) if words else "").lower().split()
    for k in range(1, len(parts) + 1):        # the ingredient must start right after the name: “Butter” (mit Meersalz),
        phrase = " ".join(parts[:k])          # “black beans” – not one found later in a note
        hit = ingredients.catalog_hits(phrase)
        if hit and (hit[2].strip() in parts[0] or phrase.startswith(hit[2].strip())):
            return ""
    return m.group(0)
STORE_PER_LINE = 2          # shop names looked at per line: each costs up to three catalogue look-ups (F3)
PRODUCT_PER_TEXT = 40       # product brands replaced per line or step – real ones name a few (scan 2026-12-19 F3)
KEPT_MAX = 200              # brand and word pairs kept from one ingredient list (scan 2026-12-19 F3)
AFTER = 120                 # characters after a brand that decide what it is – never the whole rest of a long text (F13)
# product brands: which word may follow is decided in plain() (a product line after it is something else)
_PRODUCT = re.compile(r"(?:" + "|".join(_word(n) for n in sorted(PRODUCT, key=len, reverse=True)) + r")(?!-)", re.I)   # not in a compound
# small words that may follow a product brand in an ingredient line (“Philadelphia natur”, “Backin für den Teig”)
_PRODUCT_NAMES = [(re.compile(_word(k), re.I), v) for k, v in PRODUCT.items()]     # compiled once, not per match (F13)
_FILL = re.compile(r"(?:natur|light|zum|zur|für|und|oder|mit|nach|or|and|for|with|to|plain|y|o|con|para|et|ou|avec|pour|e|per|"
                   r"en|of|met|voor)\b", re.I)


# typical words of an ingredient list per language – enough to tell which language a recipe is written in
_HINTS = {
    "de": r"EL|TL|Pck|Päckchen|Prise|Msp|Becher|Zehen?|und|etwas|gehackt|frisch(?:e|er|es)?",
    "en": r"cups?|tbsp|tsp|tablespoons?|teaspoons?|pinch|and|chopped|fresh|ounces?|oz|lbs?",
    "es": r"cucharadas?|cucharaditas?|pizca|y|de|dientes?|picad[oa]s?|fresc[oa]s?",
    "fr": r"cuillères?|c\.\s*à|pincée|et|de|du|des|gousses?|haché(?:e|s)?|frais|fraîche",
    "it": r"cucchiai(?:o|ni|no)?|pizzico|e|di|spicchi(?:o)?|tritat[oaie]|fresc[oaih]+",
    "nl": r"eetlepels?|theelepels?|snufje|en|van|teentjes?|gehakt|verse?",
}
_HINT_RE = {k: re.compile(r"(?<!\w)(?:" + v + r")(?!\w)", re.I) for k, v in _HINTS.items()}


def language_of(lines, default=None):
    """Language of a recipe judged by its ingredient lines (for the plain name of a brand); unsure: the default (None:
    then a product brand stays as it is – a word in the wrong language would be stored for good)."""
    text = " ".join(str(x) for x in (lines or [])[:60])[:4000]
    hits = {k: len(r.findall(text)) for k, r in _HINT_RE.items()}
    best = max(hits, key=lambda k: hits[k])
    return best if hits[best] >= 2 and list(hits.values()).count(hits[best]) == 1 else default


def kept(lines):
    """Product brands that stayed in ingredient lines with the word after them (“mondamin soßenbinder”): a step naming the
    same keeps it too, so list and steps name an ingredient alike."""
    out = set()
    for line in lines or []:
        for m in _PRODUCT.finditer(str(line)):
            nxt = re.match(r"\s*([\w-]+)", m.string[m.end():m.end() + AFTER])
            if nxt:
                out.add((re.sub(r"[®™\s]+", " ", m.group(0)).strip().lower(), nxt.group(1).lower()))
                if len(out) >= KEPT_MAX:
                    return frozenset(out)
    return frozenset(out)


def canonical(text):
    """The plain product of a brand in any language -> its German name (“hazelnut spread” -> “Nuss-Nougat-Creme”): the
    pantry keeps one name, whichever language a recipe was imported or is read in."""
    t = str(text or "")
    for names in PRODUCT.values():
        for n in names[1:]:
            t = re.sub(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", names[0], t, flags=re.I)
    return t


def products(text):
    """The plain names, in every language, of a product brand in a text (“Nutella” -> “Nuss-Nougat-Creme”, “hazelnut spread”
    …): what stands in a recipe instead of it – someone who avoids the brand by its name means that. [] without one.
    The brand alone will do where only brand and product together are known (“Maggi”), and a hyphen between them."""
    text = str(text or "")
    if m := _PRODUCT.search(text):
        return list(next(v for p, v in _PRODUCT_NAMES if p.fullmatch(m.group(0))))
    alone = " ".join(re.sub(r"[-®™]", " ", text).casefold().split())
    return next((list(v) for k, v in PRODUCT.items() if alone and (k.casefold() + " ").startswith(alone + " ")), [])


def plain(text, language="de", prose=False, keep=frozenset()):
    """The line without brand names; the replacement for a product brand in the given language (an unknown code: English;
    None: product brands stay, only shop and maker names go).
    prose: a recipe step – only product brands are replaced; a shop or maker name there may be the ingredient itself
    (“Barilla in Salzwasser kochen”), so it stays. keep: see kept() – brand and word kept in the ingredient list."""
    t = str(text or "")
    if not t:
        return t
    new = t
    if language:
        i = _LANGUAGES.index(language) if language in _LANGUAGES else 1
        brands = {b for b, _w in keep}        # once per text, not once per brand in it (scan 2026-12-19 F3)

        def product(m):
            names = next(v for p, v in _PRODUCT_NAMES if p.fullmatch(m.group(0)))
            after = m.string[m.end():m.end() + AFTER].lstrip()
            if any(re.match(re.escape(n) + r"(?![\w-])", after, re.I) for n in names):   # “Philadelphia Cream Cheese”: the brand
                return ""                                                                   # goes (not before “…-Kuchen”)
            if prose and re.sub(r"[®™\s]+", " ", m.group(0)).strip().lower() in brands:
                return m.group(0)        # the ingredient list keeps this brand (“Mondamin Soßenbinder”): every step keeps it too
            # in a step before any lowercase word (“mischen”, “vorsichtig unterheben”) – unless the ingredient list keeps
            # brand and word together (“Mondamin soßenbinder”)
            in_text = prose and after[:1].islower()
            if not after or not after[0].isalpha() or _FILL.match(after) or in_text:
                return names[i]          # alone, before a sign or a small word – in a step also before a verb (“mit Backin mischen”)
            return m.group(0)            # a product line after it (“Mondamin Soßenbinder”, “Mondamin soßenbinder”): stays
        new = _PRODUCT.sub(product, t, count=PRODUCT_PER_TEXT)
    new = new if prose else _STORE.sub(_store, new, count=STORE_PER_LINE)
    return t if new == t else re.sub(r"[ \t]{2,}", " ", new).strip(" \t")     # paragraphs of a step stay
