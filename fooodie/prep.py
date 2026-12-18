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
import re

import ingredients

_NUMBER_WORDS = {"ein": 1, "eine": 1, "einen": 1, "einem": 1, "zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6,
                 "sieben": 7, "one": 1, "a": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}
_N = r"(\d{1,2}|" + "|".join(sorted(_NUMBER_WORDS, key=len, reverse=True)) + r")"
_TO = r"\s*(?:bis|-|–|to|or|oder)\s*"
_DAYS = re.compile(rf"\b{_N}(?:{_TO}{_N})?\s*(?:tagen?|tage|days?)\b", re.I)
_MORE = re.compile(rf"(?:gerne auch|besser(?: noch)?|ideal(?:erweise)?|bis zu|up to|ideally|better)\s+{_N}\s*(?:tagen?|tage|days?)\b",
                   re.I)
_HOURS = re.compile(rf"\b{_N}(?:{_TO}{_N})?\s*(?:stunden|std\.?|hours?|hrs?)(?![a-z])", re.I)
_NIGHT = re.compile(r"über nacht|overnight|am vortag|am vorabend|the day before|the night before", re.I)
# what the time is for – only these count (a dough that rises 2 hours, a cake that cools: no lead time)
_WHAT = (("marinate", re.compile(r"marinier|marinade|beize|einlegen|eingelegt|marinat", re.I)),
         ("soak", re.compile(r"einweich|quellen lassen|wässern|soak", re.I)),
         ("rest", re.compile(r"ruhen|durchziehen|ziehen lassen|reifen|kühl(?:schrank|stellen)|kalt stellen|"
                             r"\brest\b|refrigerat|fridge|chill", re.I)))
# storage, not preparation (“hält sich 3 Tage im Kühlschrank”)
_KEEPS = re.compile(r"hält sich|haltbar|aufbewahr|lager|einfrier|tiefkühl|keeps?\b|stores?\b|freez", re.I)
_SENTENCE = re.compile(r"(?<=[.!?;])\s+")
HOURS_FOR_A_DAY = 8                 # from this many hours on it is done the day before (overnight)
DAYS_MAX = 14


def _n(word):
    w = str(word).lower()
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
    """The longest lead time of a recipe -> {"min", "max" (days before the meal), "what" (marinate|soak|rest),
    "step" (index of the stored step, None for a heading of the ingredients)} or None."""
    texts: list[tuple[int | None, str]] = [(None, str(z)[len(ingredients.ABOUT):])
                                           for z in ingredient_lines or [] if ingredients.is_heading(z)]
    texts += [(i, str(s)) for i, s in enumerate(steps or [])]
    best = None
    for i, text in texts:
        # what it is for, from the whole step: “Das Fleisch in der Marinade einlegen. 3 bis 5 Tage warten.”
        what = next((w for w, p in _WHAT if p.search(text)), None)
        if not what:
            continue
        for s in _SENTENCE.split(text):
            days = _sentence_lead(s)
            if days and (best is None or days[1] > best["max"] or (days[1] == best["max"] and days[0] > best["min"])):
                best = {"min": days[0], "max": days[1], "what": what, "step": i}
    return best


def start_days(date, prep):
    """When the lead time of a meal on `date` begins: (earliest, latest) start date."""
    d = date if isinstance(date, dt.date) else dt.date.fromisoformat(str(date))
    return d - dt.timedelta(days=prep["max"]), d - dt.timedelta(days=prep["min"])


# ---------------------------------------------------------------- parts made in the recipe itself
_MADE = re.compile(r"\b(?:sud|kochsud|kochwasser|nudelwasser|einweichwasser|bratensaft|bratenfond|marinade|beize|"
                   r"cooking liquid|pasta water|soaking liquid|pan juices|marinade)\b", re.I)
_FROM = re.compile(r"\b(?:der|des|vom|von der|aus der|aus dem|from the|of the|reserved|restliche[nrs]?|übrige[nrs]?|"
                   r"aufgefangene[nrs]?|beiseite gestellte[nrs]?|zurückbehaltene[nrs]?)\b", re.I)
# bought ready-made (“200 ml Marinade aus dem Glas”): no part the recipe makes
_BOUGHT = re.compile(r"\b(?:aus dem glas|aus der flasche|aus der tüte|aus dem beutel|fertige[nrs]?|gekaufte[nrs]?|"
                     r"store-bought|ready-made|bottled|from a jar|jarred)\b", re.I)
_HEADING_WORD = re.compile(r"([A-Za-zÄÖÜäöüß-]{4,})\W*$")


def _heading_word(heading):
    """“## Für die Marinade” -> “marinade” (the thing a part of the recipe makes)."""
    m = _HEADING_WORD.search(str(heading)[len(ingredients.ABOUT):])
    return m.group(1).lower() if m else None


def made_here(line, headings=()):
    """Is this ingredient line something the recipe makes itself? headings: the headings above the line."""
    t = str(line or "").lower()
    if _BOUGHT.search(t):
        return False
    if _MADE.search(t) and _FROM.search(t):
        return True
    for h in headings:
        w = _heading_word(h)
        if w and re.search(r"\b" + re.escape(w) + r"\b", t) and (_FROM.search(t) or _MADE.search(t)):
            return True
    return False


def to_buy(lines):
    """The ingredient lines of a recipe that are bought: no headings, nothing the recipe makes itself."""
    seen, out = [], []
    for z in lines or []:
        if ingredients.is_heading(z):
            seen.append(z)
        elif not made_here(z, seen[:-1]):          # a part made earlier – the group a line is in is still being made
            out.append(z)
    return out
