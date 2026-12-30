# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Recipes as text: a clearly structured pasted text is read without an AI, and the answer of an AI is brought into one
form (ingredient lines, steps) or refused – never stored half-understood (a text taken apart into letters, lost amounts)."""
import collections
import re
from decimal import Decimal

import allergens
import ingredients

_REFS = re.compile(r"[ \t]{0,3}\[\d{1,3}(?:[ \t]*[,;–-][ \t]*\d{1,3}){0,40}\]")          # “[1, 2, 3]”: sources named by an AI chat
_BULLET = re.compile(r"^[ \t]*(?:[-–—•*·▢☐◦‣▪]|\[[ xX]?\])[ \t]+")
_NUMBERED = re.compile(r"^[ \t]*(?:(?:schritt|step|étape|paso|passo|stap)[ \t]+)?(\d{1,2})[ \t]*[.):][ \t]+(?=\S)", re.I)
# “Zutaten für 4 Personen:” – every word once only, so that a long line cannot be split in many ways
_FOR = (r"(?:[\W\d_]|(?<![^\W\d_])(?:für|for|pour|para|per|voor|ca|personen|person|portionen|portion|people|servings?|serves|personnes|personas|"
        r"porciones|raciones|persone|porzioni|porties)(?![^\W\d_]))*")
_INGREDIENTS = re.compile(r"^\W*(?:zutaten(?:liste)?|ingredients|ingrédients|ingredientes|ingredienti|ingrediënten)(?![\w-])" + _FOR + r"$", re.I)
_WORD_INGREDIENTS = re.compile(r"zutaten|ingr[eé]dients|ingredientes|ingredienti|ingrediënten", re.I)
_STEPS = re.compile(r"^\W*(?:zubereitung(?:sschritte)?|anleitung|so geht['’]?s|schritte|method|instructions|directions|steps|preparation|"
                    r"préparation|étapes|preparación|elaboración|instrucciones|pasos|preparazione|procedimento|bereiding(?:swijze)?)\W*$", re.I)
_END = re.compile(r"^\W*(?:(?:\w+[ \t]+){0,2}(?:tipps?|tips?|hinweise?|notizen|nährwerte|quellen?|varianten?|notes?|nutrition|sources?|conseils?|"
                  r"consejos?|consigli|fuentes?|fonti|bronnen|variations?))\W*$", re.I)
# what a page puts among its ingredients, but is none
_NO_INGREDIENT = re.compile(r"\b(?:nährwert|brennwert|nutrition|nutritional|valeurs? nutri|valori nutri|valor(?:es)? nutri|información nutri|"
                            r"voedingswaarde|k?cal(?!\w)|kj(?!\w)|arbeitszeit|zubereitungszeit|kochzeit|backzeit|ruhezeit|gesamtzeit|prep time|"
                            r"cook(?:ing)? time|total time|temps de|tiempo de|tempo di|bereidingstijd)", re.I)
_FOR_PART = re.compile(r"^(?:für|for|pour|para|per|voor)\b", re.I)
_GOES_ON = re.compile(r"(?:,|\b(?:und|oder|and|or|et|ou|y|o|e|en|of))$", re.I)                       # the line was broken here
_PINCH = re.compile(r"^(?:prisen?|pinch|bund)$", re.I)                                               # said without a number, too
_AMOUNT_KEY = re.compile(r"^(?:quantit|amount|menge|weight|gewicht|gram|volume|anzahl|count|(?:g|kg|ml|l|el|tl)$)", re.I)
_STEP_NAME = re.compile(r"^(?:schritt|step|étape|paso|passo|stap)?[ \t]*\d{1,3}[.:)]?$", re.I)          # “Schritt 1”: a number, no text
_AMOUNT = re.compile(r"(?:\d|[½¼¾⅓⅔⅛])")
_UNITS = (r"g|gr|gramm|grams?|kg|mg|ml|cl|dl|l|liter|litres?|EL|TL|Esslöffel|Teelöffel|Stk|Stück|Dosen?|Bund|Prisen?|Zehen?|Pck|Packung(?:en)?|Tassen?|"
          r"Becher|tbsp|tsp|tablespoons?|teaspoons?|cups?|oz|ounces?|lbs?|pinch|pieces?|cucharadas?|cucharaditas?|cuillères?|cucchia(?:io|i|ini|ino)|"
          r"eetlepels?|theelepels?")
_AMOUNT_ONLY = re.compile(r"^(?:ca\.?[ \t]*)?[\d½¼¾⅓⅔⅛][\d½¼¾⅓⅔⅛.,/ –-]{0,20}(?:" + _UNITS + r")?\.?$", re.I)     # “200 g”, “1/2” – not “2 Eier”
_MEASURED = re.compile(r"(?<![\w,.])[\d½¼¾⅓⅔⅛][\d½¼¾⅓⅔⅛.,/–-]{0,8}[ \t]?(?:" + _UNITS + r")\.?[ \t]+([^\W\d_]{3,40}(?:[ \t]+[^\W\d_]{3,40})?)", re.I)
_WATER = {"wasser", "water", "eau", "acqua", "agua"}
_MEASURE = re.compile(r"^(?:" + _UNITS + r")\.?$", re.I)
_PREPARED = re.compile(r"^(?:in|fein|grob|klein|gut|leicht|finely|roughly|cut|en|à|a|al|in)\b", re.I)
_LISTED = re.compile(r"^[ \t]*(?:ca\.?[ \t]*)?(?:\d|[½¼¾⅓⅔⅛])[\d½¼¾⅓⅔⅛.,/–-]{0,12}[ \t]*[^\W\d_]")
_WITH_UNIT = re.compile(r"\d[ \t]?(?:" + _UNITS + r")(?!\w)", re.I)
_SERVINGS = re.compile(r"(\d{1,2})(?:[ \t]*[-–][ \t]*\d{1,2})?[ \t]*(?:portion|person|serving|people|ración|racion|porcion|porzion|portie)|"
                       r"\bserves[ \t]+(\d{1,2})", re.I)
_ONLY_SERVINGS = re.compile(r"^\W*(?:(?:für|for|pour|para|per|voor|ergibt|serves|makes)\s+)?"
                            r"\d{1,2}(?:\s*[-–]\s*\d{1,2})?"
                            r"(?:\s*(?:portion|person|serving|people|ración|racion|porcion|porzion|portie)\w{0,3})?"
                            r"\W*$", re.I)
_TITLE = re.compile(r"^(?:rezept|recipe|titel|title)\s*:\s*", re.I)
_DISH_DE = re.compile(r"\b[Ff]ür (ein|eine|einen|die|das|den)[ \t]+((?:[a-zäöüß-]{2,20}[ \t]+){0,4})([A-ZÄÖÜ][\wäöüß-]{2,40})")
_DISH_EN = re.compile(r"\brecipe for (?:an?[ \t]+|the[ \t]+)?([A-Za-z][\w' -]{2,50}?)(?=[,.:(]|[ \t]+(?:that|which|with)\b|$)")
_NO_DISH = re.compile(r"^(?:Portion|Person|Tag|Woche|Familie|Topf|Pfanne|Abend|Rezept)", re.I)
ABOVE_MAX = 10                   # lines above the ingredients: more is the menu of a copied page, kept behind the steps
PARTS_MAX = 40                   # ingredients in one line; more is no list (each part is looked up)
TEXT_MAX = 60000                 # characters looked at (a recipe has a few thousand)
TEXT_LIMIT = 200_000             # characters of a text taken in at all: a whole page with its comments, copied, fits
DATA_LIMIT = 2_000_000           # the same for recipe data (JSON, with all the ratings of a page)
_WORDS = {k: re.compile(r"(?<![\w-])(?:" + v + r")(?![\w-])", re.I) for k, v in {
    "de": "und|der|das|mit|ein|eine|den|dem|dann|nicht|lassen|geben|auf|bis|zum|für",
    "en": "and|the|with|then|until|for|into|add|of|over|from|your|it|to|heat",
    "es": "el|los|las|con|una|hasta|para|del|y|añadir|poner|por|se",
    "fr": "et|les|avec|une|dans|jusqu|pour|du|des|ajouter|pendant|le|aux",
    "it": "il|gli|con|una|fino|per|della|nel|aggiungere|e|di|poi|le",
    "nl": "het|een|met|van|tot|voor|en|de|toevoegen|niet|dan|laat|op"}.items()}


def without_refs(text):
    """“… dazu. [1, 2, 3]” -> “… dazu.”"""
    return _REFS.sub("", str(text or ""))


def _bare(line):
    """A line without bullet and Markdown marks."""
    t = _BULLET.sub("", line, count=1).strip()
    return re.sub(r"\s+", " ", re.sub(r"^#{1,6}[ \t]*|\*\*|__", "", t)).strip()


def _parts(text):
    """Split at commas and semicolons, not inside brackets and not inside a number (“2,5 l”). None: a bracket stays open."""
    out, depth, start = [], 0, 0
    for i, c in enumerate(text):
        if c in "([":
            depth += 1
        elif c in ")]":
            depth = max(0, depth - 1)
        elif c in ",;" and not depth and not (0 < i < len(text) - 1 and text[i - 1].isdigit() and text[i + 1].isdigit()):
            out.append(text[start:i])
            start = i + 1
    out.append(text[start:])
    return None if depth else [x.strip(" .") for x in out if x.strip(" .")]


def _several(text):
    """“1 Zwiebel, fein gehackt, 200 g Nudeln” -> two ingredients: how something is prepared stays with it. Only if every
    part names an ingredient Fooodie knows (“1 Dose Bohnen, 240 g Abtropfgewicht” is one)."""
    parts = _parts(text)
    if parts is None or len(parts) > PARTS_MAX:
        return [text]
    out: list[str] = []
    for p in parts:
        note = not _AMOUNT.search(p) and not ingredients.catalog_hits(p.lower()) and (p == p.lower() or _PREPARED.match(p))
        if out and note:
            out[-1] += ", " + p
        else:
            out.append(p)
    return out if all(ingredients.catalog_hits(p.lower()) for p in out) else [text]


def _group(t):
    """“Brühe: 1 Huhn, 2 l Wasser” -> (“Brühe”, “1 Huhn, 2 l Wasser”) or None."""
    m = re.match(r"^([^:\d(]{2,60}(?:\([^()]{0,80}\))?)[ ]?:\s*(.*)$", t)
    return (m.group(1).strip(), m.group(2).strip()) if m else None


def ingredient_lines(line):
    """One line of an ingredient list -> its lines: “Brühe: 1 Huhn, 2 l Wasser” is a heading with two ingredients,
    “200 g Mehl, 2 Eier” are two; “1 Zwiebel, fein gehackt” and “Zucker: 40 g” stay one."""
    t = _bare(without_refs(line)) if not ingredients.is_heading(line) else ingredients.ABOUT + _bare(without_refs(line))
    if not t.strip("# "):
        return []
    if ingredients.is_heading(t):
        return [t]
    group = _group(t)
    if group:
        name, rest = group
        if not rest:
            return [ingredients.ABOUT + name]
        items = _several(rest)
        if _AMOUNT_ONLY.match(rest):                       # “Zucker: 40 g”
            return ["%s %s" % (rest, name)]
        # “Einlage: 200 g Nudeln” – but not “Zwiebel: 1 große”
        if len(items) > 1 or len(_parts(rest) or [rest]) == 1 and _AMOUNT.search(rest) and ingredients.catalog_hits(rest.lower()):
            return [ingredients.ABOUT + name, *items]
        return [t]
    items = _several(t)
    return items if len(items) > 1 and all(_LISTED.match(x) for x in items) else [t]


def _sections(text):
    """The lines before the ingredients, those of the ingredients and those of the steps – or None without both headings."""
    lines = without_refs(text[:TEXT_MAX]).replace("\r", "").split("\n")
    first = next((i for i, z in enumerate(lines) if _INGREDIENTS.match(z)), None)
    if first is None:
        return None
    second = next((i for i in range(first + 1, len(lines)) if _STEPS.match(lines[i])), None)
    if second is None:
        return None
    return lines[:first], lines[first], lines[first + 1:second], lines[second + 1:]


def _ingredients(lines):
    """The lines of the list; None if it is not clear what one of them is."""
    listed = [z for z in lines if z.strip()]
    marked = any(_BULLET.match(z) for z in listed)
    out: list[str] = []
    for i, z in enumerate(listed):
        t = _bare(z)
        if _END.match(z) or _NO_INGREDIENT.search(t) or _INGREDIENTS.match(z) or _GOES_ON.search(t):
            return None
        # a line without a bullet in front of a list with bullets is the name of that part (“Für den Teig”) – or an
        # ingredient that lost its bullet (“Salz und Pfeffer”)
        if marked and not _BULLET.match(z) and i + 1 < len(listed) and _BULLET.match(listed[i + 1]) and len(t) <= 60 and not _AMOUNT.search(t):
            if not t.endswith(":") and not _FOR_PART.match(t) and ingredients.catalog_hits(t.lower()):
                return None
            out.append(ingredients.ABOUT + t.rstrip(":").strip())
            continue
        got = ingredient_lines(z)
        if got == [t] and not _AMOUNT.search(t) and (not marked or _FOR_PART.match(t)):              # “Für den Teig”, “Salz”, “Belag” – which is which?
            known = ingredients.catalog_hits(t.lower())
            if _FOR_PART.match(t) and not known:
                got = [ingredients.ABOUT + t]
            elif _FOR_PART.match(t) or not known:
                return None
        if len(got) == 1 and (g := _group(got[0])) and len(_parts(g[1]) or ["", ""]) > 1:       # a group – of what?
            return None
        out += got
    items = ingredients.groups_normal(out)
    # a heading with nothing below it: a part, or an ingredient (“Erdnüsse:”)?
    empty = any(ingredients.is_heading(z) and not part
                for z, part in zip(items, ingredients.named_parts(items), strict=True))
    return None if empty or len(items) < len(out) else items


# every way to write an amount: “1 1/2”, “2x50”, “2 – 3”, “1½”, “30 bis 40” – read as one number before the patterns below look
_NUMBER = r"[\d¼-¾⅐-⅞]"
_ONE_AMOUNT = re.compile(_NUMBER + r"(?:(?:[ \t.,/⁄–—x×-]{1,6}|[ \t]{0,3}(?:bis|oder|to|or|à|a|o|ou|tot|of)[ \t]{1,3})?" + _NUMBER +
                         r"){0,40}", re.I)
# “50 g Erdnüsse”, “1 1/2 EL …”, “2 - 3 Eier”, “🥜 etwa 50 g …”, “1 (50 g) Packung …” – and the first word behind the number
_COUNTED = re.compile(r"^(?:[^\w]|(?:je|jeweils|etwa|circa|ca|rund|noch|gut|knapp)\b){0,20}(?:\d|[½¼¾⅓⅔⅛])(?:[^\w]|\d|[½¼¾⅓⅔⅛]|x\b){0,20}([^\W\d_]+)", re.I)
# numbers of something else: times, temperatures, portions, stars
_NO_FOOD = re.compile(r"[hcfx]|min|minut\w{0,3}|minuut|std|stunden?|sek|sekunden?|sec|seconds?|seg|segundos?|hours?|heures?|uur|horas?|or[ae]|grad|grados?|"
                      r"gradi|degr[eé]s?|degrees?|graden|tagen?|tage|days?|jours?|d[ií]as?|giorn[oi]|dag|dagen|wochen?|weeks?|portion\w{0,3}|person\w{0,3}|"
                      r"servings?|people|porcion\w{0,2}|racion\w{0,2}|porzion[ei]|porties?|kcal|kj|cal|mal|times|von|of|sternen?|stars?|kommentare?|"
                      r"comments?", re.I)
# of these, some are measures, too: “1 c peanuts”, “10 dag Erdnüsse”, “1 Portion Reis” – a food behind the word decides
_MAYBE_FOOD = re.compile(r"^\W{0,20}[\d½¼¾⅓⅔⅛][\d.,/ ½¼¾⅓⅔⅛–-]{0,20}(?:[cfx]|dag|portion\w{0,3}|person\w{0,3}|von)\b(.*)", re.I)
# “Erdnüsse 50 g”, “Erdnüsse (ca. 50 g), gehackt”
_AMOUNT_LAST = re.compile(r"^([^\d.:!?]{2,40}?)[ \t(]+(?:ca\.?[ \t]*)?\d[\d.,/–-]{0,12}"
                          r"(?:[ \t]?(" + _UNITS + r")(?!\w)\)?(?:,[ \t]*\w{3,20}|[ \t]+(?:ge|ver|zer)\w{2,20})?)?$", re.I)




def _is_ingredient(line):
    """A line of the preparation that begins or ends with an amount of something. As a step, an ingredient would be missing from
    the ingredients – and from the allergy check. “200 g Mehl sieben” is a real step, but telling the two apart by words fails
    too often (“200 g krabben”): the whole text is then read by an AI."""
    z = _NUMBERED.sub("", line)
    if z.endswith(":") and _WORD_INGREDIENTS.match(z):
        return True
    z = _ONE_AMOUNT.sub("1", z.rstrip(" .!…,;"))
    last = _AMOUNT_LAST.match(z)
    if last and (last.group(2) or ingredients.catalog_hits(last.group(1).lower())):
        return True
    maybe = _MAYBE_FOOD.match(z)
    if maybe and ingredients.catalog_hits(maybe.group(1).lower()):
        return True
    return any(m and not _NO_FOOD.fullmatch(m.group(1)) for m in map(_COUNTED.match, [z, *ingredient_lines(z)]))


_SAME = {"möhre": "karotte"}         # two names of one food that the catalogue keeps apart


def _unlisted(steps, listed):
    """Do the steps name an allergen that no ingredient holds (“Für den Dip 2 Handvoll Erdnüsse zerstoßen”)? However the amount is written:
    the shopping list and every check that looks at the ingredients only would miss it."""
    if any(any(map(g.in_step, steps)) and not any(map(g.hits, listed)) for g in allergens.PLAIN.values()):
        return True
    # any other food with an amount in the middle of a step (“Dann 200 g Erdbeeren unterheben”); water is on no list. What belongs to an
    # allergen group has been looked at above, whatever its language (“Add 200 g flour” with Mehl listed)
    known = {_SAME.get(hit[0], hit[0]) for hit in map(ingredients.catalog_hits, " ".join(listed).lower().split()) if hit}
    foods = {m.group(1).lower() for s in steps for m in _MEASURED.finditer(s)}
    # the word behind the amount, or the one behind that (“200 g frische Erdbeeren”, not “200 g Mehl und Butter”)
    hits = [ingredients.catalog_hits(f.split()[0]) or ingredients.catalog_hits(f) for f in foods
            if not any(g.hits(f) for g in allergens.PLAIN.values())]
    # (a kind of it is the same: “Tomaten” with Kirschtomaten listed, “Zitronensaft” with a Zitrone)
    named = [_SAME.get(h[0], h[0]) for h in hits if h and h[0] not in _WATER]
    return any(not any(n in name or name in n for name in known) for n in named)


def _steps(lines):
    """The steps, or None if it is not clear where one ends."""
    if any(_INGREDIENTS.match(z) or _STEPS.match(z) for z in lines):           # a second part with a list of its own
        return None
    end = next((i for i, z in enumerate(lines) if _END.match(z)), len(lines))
    if any(_NUMBERED.match(_bare(z)) for z in lines[end:]):                    # the note was in the middle
        return None
    lines = lines[:end]
    if any(_is_ingredient(z) for z in map(_bare, lines)):
        return None
    numbers = [int(m.group(1)) for m in map(_NUMBERED.match, map(_bare, lines)) if m]
    if numbers:
        if numbers != list(range(1, len(numbers) + 1)):       # counted anew per part: which part is which, an AI has to say
            return None
        out: list[str] = []
        after: list[str] = []                                  # after the last number and an empty line: “Guten Appetit!”
        gap = fresh = False
        for z in lines:
            t = _bare(z)
            if _NUMBERED.match(t):
                if after:                                      # it went on: the lines between belong to the step before
                    out[-1] += " " + " ".join(after)
                    after = []
                out.append(_NUMBERED.sub("", t))
                gap = False
            elif not t:
                gap = fresh = True
            elif not out:
                return None                                    # text before the first number
            elif gap:
                if after and not fresh:
                    after[-1] += " " + t                       # one paragraph, broken into lines
                else:
                    after.append(t)
                fresh = False
            else:
                out[-1] += " " + t
        after = [z for z in after if re.search(r"\w", z)]             # “---”
        return out + ingredients.after_steps(out, after) if len(" ".join(after)) <= 200 else None
    filled = [z for z in lines if z.strip()]
    out = [_bare(z) for z in filled]
    if filled and all(_BULLET.match(z) for z in filled):
        return out
    # one step per line only if every line is a sentence of its own (a text broken into lines goes to the AI)
    whole = all(re.search(r"[.!?…][)\"“”’']?$", z) and not z[0].islower() and len(z) >= 15 for z in out)
    return out if whole and not any(_BULLET.match(z) for z in filled) else None


def title_of(before):
    """The dish named in the lines above the ingredients: the only short line there (several may be a page's menu), else
    “für eine klassische Suppe”."""
    lines = [_bare(z) for z in before if z.strip()]
    short = []
    for z in lines[:30]:
        t = _TITLE.sub("", z)
        if 3 <= len(t) <= 80 and len(t.split()) <= 10 and not re.search(r"[.!?:,]$|https?://", t) and not _SERVINGS.search(t):
            if t != z:
                return t
            short.append(t)
    if len(short) == 1:
        return short[0]
    text = " ".join(lines)[:600]
    m = _DISH_DE.search(text)
    if m and not _NO_DISH.match(m.group(3)):
        # “für einen klassischen Eintopf”: only the noun, the words before it are declined
        t = (m.group(2) if m.group(1) in ("eine", "die") else "") + m.group(3)
        return t[0].upper() + t[1:]
    m = _DISH_EN.search(text)
    return m.group(1).strip().capitalize() if m else ""


def servings_in(lines):
    m = _SERVINGS.search(" ".join(lines)[:2000])
    return int(m.group(1) or m.group(2)) if m else None


def _servings(head, before):
    """How many it is for, as the lines before the ingredients or their heading (“Zutaten für 4:”) say it."""
    m = re.search(r"\b(?:für|for|pour|para|per|voor)[ \t]+(\d{1,2})(?:[ \t]*[-–][ \t]*\d{1,2})?\W*$", head, re.I)
    return servings_in([head, *before]) or (int(m.group(1)) if m else None)


def read(text):
    """A text with an ingredient list and a preparation under headings of their own -> {"title", "ingredients", "steps",
    "servings"}; None if anything is unclear (then an AI reads it). The title may be empty."""
    s = _sections(text)
    if not s:
        return None
    before, head, listed, rest = s
    items, steps = _ingredients(listed), _steps(rest)
    if items is None:
        return None
    real = [z for z in items if not ingredients.is_heading(z)]
    if not steps or len(steps) < 2 or not 3 <= len(real) <= 150 or max(map(len, items)) > ingredients.LINE_MAX \
            or max(map(len, steps)) > ingredients.STEP_MAX or len(steps) > 100:
        return None
    # hardly an amount: is it a list at all? An amount on a line of its own: which ingredient is it for?
    if sum(1 for z in real if _AMOUNT.search(z)) < 0.4 * len(real) or any(_AMOUNT_ONLY.match(z) for z in real):
        return None
    if _unlisted(steps, real):
        return None
    return {"title": title_of(before), "ingredients": items, "steps": steps, "servings": _servings(head, before)}


def is_data(text):
    """Recipe data (JSON) instead of a text to read – “[Family recipe]” and “{"Grandma's" cake}” are texts."""
    # in a list, empty entries may come first: “[{}, {"@type": …”
    return bool(re.match(r'(?:\[(?:[\[\],\s]|\{\s*\})*)?\{\s*"(?:[^"\\]|\\.)*"\s*:', text))


def draft(text):
    """What the form for own recipes starts with when no AI could read the text: nothing of it is lost – what comes after
    TEXT_MAX is not looked at any closer, its lines follow as steps, and what a recipe does not store as it is
    (db.save_recipe: LINES_MAX ingredients, STEPS_MAX steps) goes into fewer, longer steps."""
    end = len(text) if len(text) <= TEXT_MAX else text.rfind("\n", 0, TEXT_MAX) + 1 or TEXT_MAX
    d = _draft(text[:end])
    d["steps"] += [_bare(z) for z in without_refs(text[end:]).replace("\r", "").split("\n") if z.strip()]
    fits = [z for z in d["ingredients"] if len(z) <= ingredients.LINE_MAX][:ingredients.LINES_MAX]
    left = collections.Counter(d["ingredients"]) - collections.Counter(fits)
    steps: list[str] = []
    for z in [*left.elements(), *d["steps"]]:
        for part in _PARTS.findall(z):
            if len(steps) > 100 and len(steps[-1]) + len(part) + 3 <= ingredients.STEP_MAX:
                steps[-1] += " / " + part         # (not a new line: the form makes a step of each)
            else:
                steps.append(part)
    d.update(ingredients=fits, steps=steps)
    return d


_PARTS = re.compile(r".{1,%d}(?=\s|$)|.{1,%d}" % (ingredients.STEP_MAX, ingredients.STEP_MAX))      # a line in parts, between two words


def _draft(text):
    s = _sections(text)
    if s:
        before, head, listed, rest = s
        title, servings = title_of(before), _servings(head, before)
        # what stands above the ingredients (“contains peanuts”) goes in front of the steps
        above = [z for z in map(_bare, before)
                 if z.strip() and _TITLE.sub("", z) != title
                 and not (servings and _ONLY_SERVINGS.match(z) and servings_in([z]) == servings)]      # not “Für 4”
        steps = [_NUMBERED.sub("", _bare(z)) for z in rest if z.strip()]
        return {"title": title, "ingredients": _ingredients(listed) or [_bare(z) for z in listed if z.strip()],
                "steps": above + steps if len(above) <= ABOVE_MAX else steps + above, "servings": servings}
    lines = [_bare(z) for z in without_refs(text).replace("\r", "").split("\n") if z.strip()]
    return {"title": "", "ingredients": [], "steps": lines, "servings": None}


def language(text):
    """The language a text is written in, None if that is not clear."""
    text = str(text or "")[:20000]
    hits = sorted(((len(r.findall(text)), k) for k, r in _WORDS.items()), reverse=True)
    return hits[0][1] if hits[0][0] >= 5 and hits[0][0] >= 1.5 * hits[1][0] else None


def speaks(text, code):
    """Is there more than a stray word of this language in the text? (a page may tell its recipe in two)"""
    return len(_WORDS[code].findall(str(text or "")[:TEXT_MAX])) >= 3


def listed(text):
    """How many ingredients with an amount the text lists under a heading of their own, at least (0: none to be seen)."""
    s = _sections(text)
    n = 0
    for z in (s[2] if s else [])[:300]:
        if _END.match(z) or _NO_INGREDIENT.search(z):
            break
        n += sum(1 for x in ingredient_lines(z) if _LISTED.match(x) and not _AMOUNT_ONLY.match(x))
    return n


def start(text):
    """Where the ingredients begin: their heading, else the first time the word is there; -1: nowhere."""
    pos = 0
    for z in text[:20 * TEXT_MAX].split("\n"):
        if _INGREDIENTS.match(z):
            return pos
        pos += len(z) + 1
    m = _WORD_INGREDIENTS.search(text)
    return m.start() if m else -1


def has_list(text):
    """Is there an ingredient list in the text? Then “no recipe” is a wrong answer."""
    lines = [z for z in map(_bare, text[:TEXT_MAX].split("\n")) if _LISTED.match(z) and not _NUMBERED.match(z)][:200]
    return listed(text) >= 3 or sum(1 for z in lines if ingredients.catalog_hits(z.lower())) >= 3 or len(_WITH_UNIT.findall(text[:TEXT_MAX])) >= 3


# ---------------------------------------------------------------- the answer of an AI
class Form(ValueError):
    """An answer that cannot be brought into the form of a recipe for certain."""


_NAME = ("name", "ingredient", "item", "food", "product", "zutat")
_QUANTITY = ("quantity", "amount", "qty", "menge", "value")
_UNIT = ("unit", "einheit", "measure")
_NOTE = ("note", "notes", "preparation", "comment", "hinweis")
_GROUP = ("group", "section", "heading", "title", "category", "gruppe", *_NAME)
_ITEMS = ("ingredients", "items", "zutaten", "list")
_STEP = ("text", "description", "instruction", "instructions", "action", "step", "schritt")


def _pick(d, keys):
    """The value of the first of these keys (upper or lower case) that is there."""
    small = {str(k).strip().lower(): v for k, v in d.items()}
    return next((small[k] for k in keys if small.get(k) not in (None, "", [], {})), None)


def _word(v):
    if v is None:
        return ""
    if isinstance(v, bool) or not isinstance(v, (str, int, float)):
        raise Form("a value of another kind")
    if isinstance(v, float):
        if v != 0 and not 1e-6 <= v <= 1e9:                            # NaN, too
            raise Form("an amount that is no number")
        # 200.0 -> “200”; a small amount (0.0004 kg) must not become nothing
        v = ("%.3f" % v).rstrip("0").rstrip(".") if abs(v) >= 1 else format(Decimal("%.3g" % v), "f")
    return re.sub(r"\s+", " ", str(v)).strip()


def _amount(d):
    """The amount of an ingredient object as (text in front, “200 g”; words behind, “nach Geschmack”), "" if it has none."""
    amount, unit = _pick(d, _QUANTITY), _pick(d, _UNIT)
    if isinstance(amount, dict):                                      # {"quantity": {"value": 200, "unit": "g"}}
        amount, unit = _pick(amount, _QUANTITY), _pick(amount, _UNIT) or unit
    a, u = _word(amount), _word(unit)
    if a == "0":                                                      # “to taste”, as some write it
        a = u = ""
    if not a and any(_AMOUNT_KEY.match(str(k).strip()) and str(k).strip().lower() not in _QUANTITY and _AMOUNT.match(str(v)) for k, v in d.items()):
        raise Form("an amount under an unknown name")
    if a:                                                             # {"quantity": "200 g", "unit": "g"}: once is enough
        return (a if not u or re.search(r"(?:^|[\s\d])" + re.escape(u) + r"(?!\w)", a, re.I) else a + " " + u), ""
    if not u or _PINCH.match(u) or _AMOUNT.search(u):
        return u, ""
    if _MEASURE.match(u):
        raise Form("a unit without an amount")
    return "", u


def _from_dict(d):
    """An ingredient, a group or a table {ingredient: amount} – whatever an AI makes of “one per entry”."""
    group = _pick(d, _ITEMS)
    if isinstance(group, (list, dict, str)):                         # {"group": "Teig", "items": […]}
        name = _word(_pick(d, _GROUP))
        return ([ingredients.ABOUT + name] if name else []) + lines_from(group)
    name = _pick(d, _NAME)
    if name is not None:                                              # {"name": "Mehl", "quantity": 200, "unit": "g"}
        (amount, how), name = _amount(d), _word(name)
        line = name if (name + " ").startswith(amount + " ") else " ".join(x for x in (amount, name) if x)          # already in the name
        return [", ".join(x for x in (line, how, _word(_pick(d, _NOTE))) if x)]
    out: list[str] = []
    for k, v in d.items():
        k = _word(k)
        if isinstance(v, (list, dict)):                               # {"Teig": ["200 g Mehl", …]}
            out += [ingredients.ABOUT + k, *lines_from(v)]
        elif not _word(v):                                             # {"Salz": ""}
            out.append(k)
        elif _AMOUNT_ONLY.match(_word(v)):                             # {"Mehl": "200 g"}
            out.append("%s %s" % (_word(v), k))
        elif len(got := ingredient_lines("%s: %s" % (k, _word(v)))) > 1:   # {"Teig": "200 g Mehl, 2 Eier"}
            out += got
        elif _AMOUNT.search(_word(v)) and len(_parts(_word(v)) or []) == 1:       # {"Zwiebel": "1 große"}
            out.append("%s %s" % (_word(v), k))
        elif ingredients.WITHOUT_AMOUNT.search(_word(v)):               # {"Salz": "nach Geschmack"}
            out.append("%s, %s" % (k, _word(v)))
        else:
            raise Form("an ingredient without a known form")
    return out


def lines_from(x):
    """The ingredients of an answer as lines, headings as “## …”."""
    if isinstance(x, str):
        lines = [z for z in x.replace("\r", "").split("\n") if z.strip()]
        return [y for z in lines for y in (ingredient_lines(z) if len(lines) > 1 or ":" in z else _several(_bare(without_refs(z))))]
    if isinstance(x, dict):
        return _from_dict(x)
    if not isinstance(x, list):
        raise Form("ingredients are no list")
    out: list[str] = []
    for z in x:
        if isinstance(z, str):
            out += [y for part in z.split("\n") if part.strip() for y in ingredient_lines(part)]
        elif isinstance(z, dict):
            out += _from_dict(z)
        else:
            raise Form("an ingredient that is no text")
    return out


def steps_from(x):
    """The steps of an answer as texts."""
    if isinstance(x, str):
        lines = [z for z in x.replace("\r", "").split("\n") if z.strip()]
        if len(lines) == 1:
            one = re.sub(r"\s+", " ", lines[0]).strip()
            parts = re.split(r" (?=\d{1,2}[.)] \S)", one)                 # “1. … 2. …” – not “auf der 2. Schiene”
            lines = parts if [z.split(".")[0].split(")")[0] for z in parts] == [str(n + 1) for n in range(len(parts))] else [one]
        x = lines
    if isinstance(x, dict):                                           # {"1": "…", "2": "…"}
        if all(str(k).strip().isdecimal() for k in x):
            x = [x[k] for k in sorted(x, key=lambda k: int(str(k)))]
        else:
            x = [x] if _pick(x, _STEP) is not None else list(x.values())
    if not isinstance(x, list):
        raise Form("steps are no list")
    out: list[str] = []
    for z in x:
        if isinstance(z, dict):
            inner = _pick(z, ("steps", _STEP[0], *_STEP[1:]))
            if isinstance(inner, (list, dict)):                       # {"name": "Teig", "steps": […]}
                out += steps_from(inner)
                continue
            name = _word(_pick(z, ("title", "name", "heading")))
            name = "" if _STEP_NAME.match(name) else name
            if inner is None or _STEP_NAME.match(_word(inner)):
                raise Form("a step without a text")
            z = (name + ": " if name else "") + _word(inner)
        if not isinstance(z, str):
            raise Form("a step that is no text")
        t = _NUMBERED.sub("", _bare(without_refs(z)))
        if t:
            out.append(t)
    return out


def from_answer(a):
    """{"recipe_found", "title", "ingredients", "steps", "servings"} in one form, whatever form the AI chose."""
    if isinstance(a, list) and len(a) == 1:
        a = a[0]
    if not isinstance(a, dict):
        raise Form("no JSON object")
    if isinstance(a.get("recipe"), dict) and not a.get("ingredients"):
        a = {"recipe_found": a.get("recipe_found", True), **a["recipe"]}
    if a.get("recipe_found") in (False, None, "false", "False", "no", 0) and not a.get("ingredients"):
        return None
    lines = [z for z in lines_from(a.get("ingredients") or []) if z.strip()]
    steps = steps_from(a.get("steps") or a.get("instructions") or [])
    # a text taken apart into its letters
    if lines and sum(1 for z in lines if len(z) <= 2) > 0.3 * len(lines) or steps and sum(1 for z in steps if len(z) <= 2) > 0.3 * len(steps):
        raise Form("single letters instead of lines")
    servings = a.get("servings")
    return {"title": _word(a.get("title")) if isinstance(a.get("title"), (str, int, float)) else "",
            "ingredients": ingredients.groups_normal(lines), "steps": steps,
            "servings": servings if isinstance(servings, (str, int, float, list)) and not isinstance(servings, bool) else None}
