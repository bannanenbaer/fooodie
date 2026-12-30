# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan of 2026-12-23, ingredients and allergies: no allergen is missed because of how a line is written, and crafted
recipes cost neither minutes nor gigabytes."""
import json
import os
import shutil
import subprocess  # nosec B404
import sys
import threading
import time
import tracemalloc
import unittest
from unittest import mock

import allergens
import api
import brands
import db as db
import ingredients
import kept
import preferences
import prep

NODE = shutil.which("node")
HERE = os.path.dirname(os.path.abspath(__file__))
GROUPS = allergens.GROUPS

# ingredient lines and the allergy they must be found for
LINES = (("milk", "For the rice: milk and sugar"), ("milk", "coconut - cream"), ("milk", "Soy. Milk"), ("gluten", "For the rice: flour"),
         ("gluten", "200 ml soy - sauce"),                                                  # as one phrase it stays found
         ("peanuts", "100 g Erd\u00adnüsse"), ("celery", "2 Stangen Sel\u00adle\u00adrie"), ("crustaceans", "200 g Gar\u200bnelen"),
         ("eggs", "1\u200bEi"), ("eggs", "1\u2060Ei"), ("eggs", "1\ufeffEi"), ("eggs", "1\u200dEi"), ("peanuts", "\ufeffErd\u2060nüsse"),
         ("peanuts", "100 g Erd- und Walnüsse, gehackt"), ("peanuts", "Erd-, Hasel- und Walnüsse"), ("peanuts", "Erd-/Haselnüsse"),
         ("peanuts", "Erd- u\u0308nd Walnüsse, Erd- oder Walnuss"), ("milk", "200 ml Kuh- oder Hafermilch"),
         ("peanuts", "Erd\u2011 und Walnüsse"), ("peanuts", "Erd\u2013 und Walnüsse"), ("peanuts", "Erd- und Walnuß"),
         ("peanuts", "Erd- u. Walnusskerne"), ("peanuts", "Erd- und Haselnussmus"),
         ("peanuts", "Erd- oder Walnussöl"),
         ("milk", "Ziegen-, Schaf- oder Mandelmilch"), ("milk", "Kuh- oder Kokosnussmilch"), ("milk", "H- oder Hafermilch"),
         ("milk", "200 ml Schlag- oder Kokossahne"), ("gluten", "200 g Vollkorn- oder Reismehl"), ("peanuts", "50 g Erd- oder Cashewkerne"),
         ("milk", "200 ml koe- of havermelk"), ("milk", "geiten- en/of amandelmelk"), ("milk", "halfvolle- of sojamelk"),
         ("milk", "slag- of kokosroom"), ("gluten", "200 g volkoren- of rijstmeel"), ("milk", "\uff2dilch"),
         ("peanuts", "Erd- und Walnüsse zugeben"),                                       # F61 still warns for the real nut
         ("peanuts", "Erd- und walnussgroße Kugeln formen, Erdnüsse darüberstreuen"),     # the size word is ignored, the plain nut is not
         ("peanuts", "Erd- und Walnussdicksaft"))                                         # “dick” inside a food word is no size
# compounds, not hanging words: every allergen in them is still found
COMPOUNDS = (("eggs fish crustaceans soy shellfish peanuts", "2 EL Pad-Thai-Erdnuss-Sauce"), ("gluten soy peanuts", "Soy-Sauce-Erdnuss-Dip"),
             ("fish nuts", "Sea-Bass-Walnuss-Kruste"), ("fish peanuts", "Nam-Pla-Erdnuss-Dip"), ("fish nuts", "Loup-de-Mer-Walnuss"),
             ("fish crustaceans", "Tom-Kha-Kokosmilch"), ("gluten celery mustard nuts", "Hot-Dog-Walnuss-Relish"),
             ("eggs milk nuts", "Ice-Cream-Walnuss"), ("eggs milk", "Creme-Brulee-Kokosmilch"), ("eggs mustard nuts", "Tartar-Sauce-Walnuss"))
HARMLESS = (("milk", "400 ml Kokosmilch"), ("milk", "Kokos- und Hafermilch"), ("peanuts", "Erd- und Himbeeren"),
            ("peanuts", "Erd-, Him- und Brombeeren"), ("gluten", "Mais- und Reismehl"), ("nuts", "Noix de St. Jacques"),
            ("milk", "1 Dose Kokosmilch (400 ml) - gut geschüttelt"), ("nuts", "Pfeffer- und Muskatnuss"), ("nuts", "Zimt- und Muskatnuss"),
            ("milk", "Kürbis-Ingwer-Kokosmilch-Suppe"), ("gluten", "Bio-Vollkorn-Reismehl"), ("milk", "Mango- und Kokosmilch"),
            ("milk", "Haselnuss- oder Mandelmilch"), ("gluten", "Soja- und Reismehl"), ("gluten", "Linsen- und Kichererbsenmehl"),
            ("peanuts", "Erd- und Genuss"), ("peanuts", "Erd- und Butternusskürbis"), ("milk", "Kuh- und Walnüsse"),
            ("milk", "Schlag- und Hafermilch"), ("gluten", "Vollkorn- und Kokosmilch"), ("peanuts", "Pferd- und Walnüsse"),
            ("milk", "haver- of amandelmelk"), ("gluten", "rijst- en maismeel"),
            ("peanuts", "Erd- und walnussgroße Kugeln formen"), ("peanuts", "Erd- und nussförmige Plätzchen formen"),      # only a size/shape, no nut
            ("peanuts", "Erd- und walnussdicke Scheiben schneiden"))        # “-dick” as the whole last word is a size
# own words, a text, and whether they are in it
OWN = (("Himbeeren", "200 g Him- und Brombeeren", True), ("Johannisbeeren", "Rote Johannis-, Him- oder Brombeeren", True),
       ("Süßkartoffel", "Süß- und Salatkartoffeln", True), ("Knoblauch", "Knob- und Bärlauch", True), ("Himbeeren", "Him\u00ad- und Brombeeren", True),
       ("Pfirsich", "2 P\ufb01rsiche", True), ("Koriander", "\uff2boriander", True), ("Rosenkohl", "rosen-/Blumenkohl", True),
       ("Himbeeren", "Erd- und Brombeeren", False), ("Johannisbeeren", "Johannis-Brot und Brombeeren", False), ("Himbeeren", "Him- und Brombeer-Eis", False),
       ("Rosenkohl", "Rosen- und Kohl", True), ("Rosenkohl", "Rosen und Blumenkohl", False), ("Rotkohl", "Rot- und Weißkohl", True),
       ("Rotkohl", "Rot- und Kokosöl", False), ("Rote", "Rot- oder Weißkohl", False), ("Ente", "Zitronen- oder Limettensaft", False),
       ("Reis", "Kräuter- oder Weißweinessig", False), ("Reh", "500 g Rinder- und Schweinehack", False), ("Kakao", "Paprika- und Karottenstreifen", False),
       ("Chili", "Lauch- und Petersilie", False), ("M&M's", "100 g M&M\u00b4s", True), ("M&M\u00b4s", "100 g M&M's", True),
       ("Himbeeren", "Him- und brombeerengroße Kugeln formen", False),                        # only a size, no berry
       ("Himbeeren", "Him- und brombeerengroße Kugeln formen, Himbeeren untermischen", True),  # the plain berry still warns
       ("Himbeeren", "Him- und brombeerdicke Kugeln formen", False),                           # whole last word is the size “-dick”
       ("Himbeeren", "Him- und Brombeerdicksaft zugeben", True))                               # “dick” is only inside the food word


def seconds(work):
    """The time of this thread: other work on the computer does not count, and neither does measuring the coverage – it
    makes Python several times slower, so a limit would say more about that than about the work."""
    tracer = sys.gettrace()
    sys.settrace(None)
    try:
        start = time.thread_time()
        work()
        return time.thread_time() - start
    finally:
        sys.settrace(tracer)


def own(value):
    return [("A", "allergy", m) for m in preferences._matchers(value)]


class Found(unittest.TestCase):
    def test_every_name_fooodie_writes_for_a_brand_warns_like_the_brand(self):
        # F7: “Nutella” became “pâte à tartiner”, which no nut allergy knew
        for brand, names in brands.PRODUCT.items():
            for key, g in GROUPS.items():
                if g.hits(brand):
                    for name in names:
                        self.assertTrue(g.hits("200 g " + name) and g.in_step(name + " zugeben"), (brand, name, key))
        self.assertTrue(all(GROUPS[k].hits("Nutella") for k in ("nuts", "milk", "soy")))
        lines = ["250 g de farine", "50 cl de lait", "1 pincée de sel", "1 cuillère à soupe de sucre", "200 g de Nutella"]
        shown = [brands.plain(z, brands.language_of(lines)) for z in lines]
        self.assertEqual(shown[-1], "200 g de pâte à tartiner")
        self.assertTrue(preferences.hits({"ingredients": shown}, [("A", "allergy", GROUPS["nuts"])])["allergy"])

    def test_lines(self):
        # F60 (joined over a colon, a full stop or a dash), F35 (invisible characters), F61 (hanging hyphens)
        for key, line in LINES:
            self.assertTrue(GROUPS[key].hits(line), (key, line))
        for key, line in HARMLESS:
            self.assertFalse(GROUPS[key].hits(line), (key, line))
        for keys, line in COMPOUNDS:
            for key in keys.split():
                self.assertTrue(GROUPS[key].hits(line) and GROUPS[key].in_step(line + " zugeben."), (key, line))
        for key, line in LINES[5:]:
            self.assertTrue(GROUPS[key].in_step(line + " zugeben."), (key, line))
        self.assertEqual(allergens.group("Erd\u00adnüsse"), GROUPS["peanuts"])
        self.assertFalse(GROUPS["milk"].in_step("In den Töp\u00adfen garen."))            # pots, no curd cheese

    def test_own_words_without_their_accents(self):
        # F62
        for value, text in (("platano", "2 plátanos"), ("plátano", "2 platanos"), ("maïs", "200 g mais"), ("mais", "200 g de maïs"),
                            ("cœur", "1 coeur de laitue")):
            for recipe in ({"ingredients": [text]}, {"ingredients": [], "steps": ["Ajouter " + text + "."]}):
                self.assertEqual(preferences.hits(recipe, own(value))["allergy"], {"A"}, (value, recipe))
        self.assertEqual(preferences._norm(" Süß-\nKartoffel  x "), "susskartoffel x")

    def test_own_words_written_together(self):
        for value, text, there in OWN:
            for recipe in ({"ingredients": [text]}, {"ingredients": [], "steps": [text + " zugeben."]}):
                self.assertEqual(preferences.hits(recipe, own(value))["allergy"], {"A"} if there else set(), (value, recipe))
        chain = " ".join("a%c%c-" % (97 + i // 26 % 26, 97 + i % 26) for i in range(3900)).replace(" ", "/") + "b" * 30
        entries = [e for i in range(100) for e in own("aa%c%cbbbbbb" % (99 + i // 26, 97 + i % 26))]
        steps = [(chain + str(i)).ljust(20_000, ".") for i in range(10)]
        with mock.patch.object(preferences, "_hung_words", kept.Kept(100_000)), mock.patch.object(allergens, "hung", wraps=allergens.hung) as looked:
            self.assertLess(seconds(lambda: preferences.hits({"ingredients": [], "steps": steps}, entries)), 1.5)
            self.assertEqual(looked.call_count, 10)                       # not again for every entry, though too much to remember
            preferences.hits({"ingredients": [], "steps": [*steps, "y"]}, entries)
            self.assertEqual(looked.call_count, 10)                       # over the limit: nobody with an allergy may eat it anyway

    @unittest.skipUnless(NODE, "node is missing")
    def test_the_card_finds_the_same(self):
        with open(os.path.join(HERE, "..", "card.js"), encoding="utf-8") as f:
            card = f.read()
        code = card[card.index("const fooodieFold = "):card.index("AppleFooodieCard.prototype._f_welcome")]
        methods = card[card.index("  _stepAllergy(step) {"):card.index("  // print a recipe: the app prints the sheet")]
        cases = [*LINES, *HARMLESS, *((k, z) for _keys, z in COMPOUNDS for k in GROUPS)]
        # F107: one long word froze the tab
        slow = ["schwenk" * 2856 + "1", "a+" * 10000, ";" * 20000, "aa-" * 6600, "erd-, " * 3300, "h-, vollkorn-/" * 1500]
        js = code + "class C {" + methods + "}\nconst c = new C(), specs = %s, tools = %s;" % (
            json.dumps({k: g.spec() for k, g in GROUPS.items()}), json.dumps(allergens.NOT_FOOD)) + """
const out = %s.map(([k, t]) => { c._vl = [{ kind: "allergy", value: k, match: specs[k] }]; return [c._myHits(t) === "allergy", c._stepAllergy(t)]; });
const own = %s.map(([value, t]) => { c._vl = [{ kind: "allergy", value, tools }]; return [c._myHits(t) === "allergy", c._stepAllergy(t + " zugeben.")]; });
c._vl = [{ kind: "allergy", value: "platano", tools }, { kind: "allergy", value: "Kiwis" }];
const mine = [c._myHits("2 plátanos"), c._stepAllergy("Couper les plátanos."), c._stepAllergy("Kiwi"), c._stepAllergy("Salz")];
c._vl.push({ kind: "allergy", value: "milk", match: specs.milk });
const start = process.cpuUsage(), none = %s.some((t) => c._stepAllergy(t));
console.log(JSON.stringify([out, mine, none, process.cpuUsage(start).user / 1000, own]));""" % (
            json.dumps(cases), json.dumps([x[:2] for x in OWN]), json.dumps(slow))
        r = subprocess.run([NODE, "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)  # nosec B603
        self.assertEqual(r.returncode, 0, r.stderr)
        out, mine, none, ms, own_words = json.loads(r.stdout)
        self.assertEqual(own_words, [[there, there] for _value, _text, there in OWN])
        self.assertEqual(out, [[GROUPS[k].hits(t), GROUPS[k].in_step(t)] for k, t in cases])
        self.assertEqual((mine, none), (["allergy", True, True, False], False))
        self.assertLess(ms, 5000)


class Check(unittest.TestCase):
    ENTRIES = [("A", "allergy", GROUPS["nuts"]), *own("Kiwis"), ("B", "dislike", GROUPS["nuts"])]

    def test_long_words_and_many_parts(self):
        # the length squared per word, a string per semicolon, everything again for every entry;
        # nothing known from before
        for module, memory in ((allergens, "_kept"), (preferences, "_own_food"), (preferences, "_hung_words"),
                               (preferences, "_groups_found")):
            empty = mock.patch.object(module, memory, kept.Kept(4_000_000))
            empty.start()
            self.addCleanup(empty.stop)
        entries = [("A", "allergy", g) for g in GROUPS.values()]
        entries += [e for i in range(100) for e in own("zqword%c%c" % (97 + i // 26, 97 + i % 26))]
        self.assertLess(seconds(lambda: allergens._food(" " + "schwenk" * 2856 + "1 ")), 0.1)
        recipe = {"ingredients": ["1 g Salz"], "steps": ["%d" % i + ";" * 19000 for i in range(10)]}
        with mock.patch.object(allergens, "_food", wraps=allergens._food) as read:
            self.assertLess(seconds(lambda: self.assertFalse(preferences.hits(recipe, entries)["allergy"])), 2.5)
        # once for the groups and once for own words, never per entry
        self.assertEqual(read.call_count, 2 * len(recipe["steps"]))
        # the next day of the plan
        with mock.patch.object(allergens, "_food", side_effect=AssertionError("read again")):
            self.assertFalse(preferences.hits(recipe, entries)["allergy"])

    def test_too_long_to_check_is_never_harmless(self):
        long = {"ingredients": ["1 g Salz"], "steps": ["x" * 20000] * (preferences.CHECK_MAX // 20000)}
        self.assertEqual(preferences.hits(long, self.ENTRIES), {"allergy": set(), "dislike": set()})
        long["steps"].append("y")
        self.assertEqual(preferences.hits(long, self.ENTRIES), {"allergy": {"A"}, "dislike": set()})

    def test_the_found_groups_belong_to_their_text(self):
        one = {"ingredients": ["1 g Salz"], "steps": ["Mandeln dazu."]}
        for _twice in range(2):
            self.assertEqual(preferences.hits(one, self.ENTRIES), {"allergy": {"A"}, "dislike": set()})
            self.assertEqual(preferences.hits(dict(one, steps=["Salz dazu."]), self.ENTRIES), {"allergy": set(), "dislike": set()})
            self.assertEqual(preferences.hits(dict(one, ingredients=["Mandeln"]), self.ENTRIES), {"allergy": {"A"}, "dislike": {"B"}})

    def test_kept_results_are_bounded_by_size(self):
        k, made = kept.Kept(1000), []

        def get(key, size):
            return k.get(key, size, lambda: made.append(key) or key)
        self.assertEqual([get("a", 300), get("b", 200), get("a", 300)], ["a", "b", "a"])
        self.assertEqual(made, ["a", "b"])
        get("c", 200)                    # no room: “b”, the longest unused, goes
        get("a", 300)
        get("b", 200)
        self.assertEqual(made, ["a", "b", "c", "b"])
        get("huge", 5000)
        get("huge", 5000)                # never kept, and pushes nothing out
        get("b", 200)
        self.assertEqual(made, ["a", "b", "c", "b", "huge", "huge"])


class Recipes(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_a_recipe_is_cleaned_once(self):
        # F36: up to 3 million characters for every planned day
        rid = db.save_recipe({"title": "A", "ingredients": ["1 EL Backin", "1 Prise Salz und etwas Öl"], "steps": ["Backin mischen."]})
        first = db.recipe(rid)
        self.assertEqual((first["ingredients"][0], first["steps"]), ("1 EL Backpulver", ["Backpulver mischen."]))
        first["steps"].append("changed by its caller")
        with mock.patch.object(brands, "plain", side_effect=AssertionError("cleaned again")):
            self.assertEqual(db.recipe(rid)["steps"], ["Backpulver mischen."])
        db.save_recipe({"title": "A", "ingredients": ["1 Ei"], "steps": ["Kochen."]}, rid)
        self.assertEqual((db.recipe(rid)["ingredients"], db.recipe(rid)["steps"]), (["1 Ei"], ["Kochen."]))

    def test_duplicates(self):
        # F48: the letters two titles have in common decide first, and the search ends
        ids = [db.save_recipe({"title": t, "ingredients": [z], "steps": ["x"]}) for t, z in (
            ("Linsensuppe", "1 A"), ("Linsensuppen", "1 B"), ("Linsensuppe Indisch", "1 A"), ("Suppenlinsen", "1 C"), ("Gulasch", "1 A"))]
        pairs, whole = preferences.duplicate_search()
        self.assertEqual([(p["a"]["id"], p["b"]["id"]) for p in pairs], [(ids[0], ids[1]), (ids[0], ids[2])])
        self.assertTrue(whole)
        self.assertEqual(api._duplicates(), {"duplicates": pairs})
        with mock.patch.object(preferences, "DUPLICATES_SECONDS", -1):
            self.assertEqual(api._duplicates(), {"duplicates": [], "stopped": True})

    @unittest.skipUnless(NODE, "node is missing")
    def test_the_card_says_that_the_search_was_stopped(self):
        with open(os.path.join(HERE, "..", "card.js"), encoding="utf-8") as f:
            card = f.read()
        start = card.index("AppleFooodieCard.prototype._f_duplicates = ")
        js = "class AppleFooodieCard {}; const T = (t) => t;" + card[start:card.index("\n};", start) + 3] + """
(async () => {
  const out = [];
  for (const answer of [{ duplicates: [] }, { duplicates: [], stopped: true }]) {
    const c = new AppleFooodieCard(); let shown = [];
    c._el = (tag, cls, text) => ({ text, append(x) { shown.push(x.text); }, replaceChildren() { shown = []; } });
    c._window = () => ({ append() {} }); c._api = async () => answer;
    await c._f_duplicates(); out.push(shown);
  }
  console.log(JSON.stringify(out));
})();"""
        r = subprocess.run([NODE, "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)  # nosec B603
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), [["No duplicate recipes found. 👍"],
                                                ["The search took too long and was stopped – there may be more duplicates."]])

    def test_many_entries_at_once_stay_within_the_limit(self):
        # F70: all of them counted before the first was stored
        stored, errors = [], []
        together = threading.Barrier(4)

        def rows(sql, *a):
            time.sleep(0.05)                  # all that may read at the same time do
            return [{"id": i, "who": "A", "kind": "allergy", "value": v} for i, v in enumerate(stored)]

        def enter(value):
            together.wait()
            try:
                preferences.enter("A", "allergy", value)
            except ValueError as e:
                errors.append(e)
        with mock.patch.object(preferences, "MAX_PER_KIND", 2), mock.patch.object(preferences, "_snapshot", lambda sql, *a: ({}, rows(sql))), \
                mock.patch.object(preferences, "_entries", lambda c, r, who: r), mock.patch.object(preferences, "_encrypt", lambda c, w, k, v: v), \
                mock.patch.object(db, "run", lambda sql, who, kind, value, ts: stored.append(value)), \
                mock.patch.dict(preferences._state, {"moved": True}):
            threads = [threading.Thread(target=enter, args=("Wort" + x,)) for x in "abcd"]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual((len(stored), len(errors)), (2, 2))


class Ingredients(unittest.TestCase):
    def test_step_mapping_needs_little_memory(self):
        # F6: a set of all lines for every step word, 1.7 GB
        lines = ["1 g Zucker Butter Vanille %s" % ("abcdefgh"[i % 8] * 5) for i in range(200)]
        words = ["zucke%c%c%c" % (97 + i // 676, 97 + i // 26 % 26, 97 + i % 26) for i in range(12000)]
        steps = [" ".join(words[i:i + 2000]) for i in range(0, len(words), 2000)]
        tracemalloc.start()
        try:
            res = ingredients.step_mapping(lines, steps)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(res, [list(range(200))] * len(steps))
        self.assertLess(peak, 20_000_000)
        with mock.patch.object(ingredients, "MAPPING_WORDS", 0):           # nothing remembered: the same result
            self.assertEqual(ingredients.step_mapping(["1 Zwiebel", "2 Eier"], ["Zwiebeln und Eier", "Eier"]), [[0, 1], [1]])

    def test_a_line_made_of_word_beginnings(self):
        # F75, F33: over 1,000 patterns searched each of these lines
        starts = sorted({w[:3] for e in ingredients.K.values() for w in e["w"] if len(w) > 2})
        lines = ["1 fresh " + "".join(starts[i:] + starts[:i])[:290] for i in range(200)]
        ingredients.catalog_hits("Salz")
        searched = []

        class Pattern:
            def search(self, text):
                searched.append(text)
        patterns = [(*x[:3], Pattern(), Pattern()) for x in ingredients._pattern()]
        ingredients._catalog_hits.cache_clear()
        self.addCleanup(ingredients._catalog_hits.cache_clear)
        with mock.patch.object(ingredients, "_pattern", return_value=patterns):
            for z in lines:
                ingredients.catalog_hits(z)
        self.assertLess(len(searched) / len(lines), 300)

    def test_lines_are_joined_only_as_far_as_they_are_kept(self):
        looked = []
        pairs = [z for i in range(3000) for z in ("1 qxa%sen" % ("b" * (i % 200)), "a Ab")]
        with mock.patch.object(ingredients, "catalog_hits", side_effect=looked.append):
            out = ingredients.lines_join(["", *pairs])
        self.assertLess(len(looked), 2 * ingredients.LINES_MAX + 10)
        self.assertEqual(out[1:ingredients.LINES_MAX + 1], [a + " " + b for a, b in zip(pairs[:400:2], pairs[1:400:2], strict=True)])


class Buying(unittest.TestCase):
    def test_headings(self):
        # F8: a heading of hyphens took its length cubed, for every line below it
        for heading, word in (("## Für die Marinade", "marinade"), ("## Marinade –- ", "marinade"), ("## Thai-Curry:", "thai-curry"),
                              ("## Soße 2", None), ("## BBQ", None), ("## " + "-" * 290 + "1", None), ("## ----", None), ("## Teil_", None)):
            self.assertEqual(prep._heading_word(heading), word, heading)
        self.assertTrue(prep.made_here("400 ml Sud der Marinade", ["## Für die Marinade"]))
        lines = [z for i in range(100) for z in ("## " + "-" * 290 + "%d" % i, "%d g Salz" % i)]
        self.assertLess(seconds(lambda: self.assertEqual(len(prep.to_buy(lines)), 100)), 0.5)

    def test_dots_and_digits(self):
        # F11: dots, digits and a missing space could be split in n³ ways
        lines = ["." * 95 + "1" * (190 - i % 9) + ";brine" for i in range(200)]
        self.assertLess(seconds(lambda: prep.to_buy(lines)), 0.5)
        for text, first in (("100 ml aufgefangene Flüssigkeit", True), ("100ml Wasser", True), ("1-2 EL kaltes Wasser", True), ("1 Wasser", True),
                            ("- 1 EL Saft", True), ("Flüssigkeit (Aquafaba)", True), ("1 Dose Kichererbsen", False), ("1 Glas Gurken Wasser", False)):
            self.assertEqual(bool(prep._LIQUID_FIRST.search(text)), first, text)

    def test_every_bought_line_is_judged_once(self):
        # F76: every liquid line judged every bought line anew
        prep._in_liquid.cache_clear()
        lines = ["Einlegeflüssigkeit von Honig"] * 100 + ["%d Glas Honig;" % i + "1 Glas Honig;" * 20 for i in range(100)]
        with mock.patch.object(prep, "_items", wraps=prep._items) as items:
            self.assertEqual(len(prep.to_buy(lines)), 200)
        self.assertLess(items.call_count, 1000)


if __name__ == "__main__":
    unittest.main()
