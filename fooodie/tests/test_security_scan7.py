# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan of 2026-12-19 (CLAUDE-SECURITY-20261219-124734): recipe text must not cost seconds or hours of CPU."""
import json
import re
import itertools
import time
import unittest
from unittest import mock

import brands
import db as db
import ingredients
import pantry


class SourcePointer(unittest.TestCase):
    def test_a_row_of_media_words_is_matched_one_way(self):
        # F2: “fotofotofoto” could match in three ways – a row of them in exponentially many, for hours
        start = time.monotonic()
        for n in (8, 12):
            self.assertFalse(ingredients._source_hint("see " + " + ".join(["foto" * 6] * n) + " x"))
        self.assertFalse(ingredients._source_hint("See " + "+".join(["fotofotofoto"] * 19)))     # too many words: no regex
        self.assertLess(time.monotonic() - start, 1)
        self.assertTrue(ingredients._source_hint("Schau dir das Video oben an."))
        self.assertTrue(ingredients._source_hint("Siehe Fotos oben."))
        self.assertTrue(ingredients._source_hint("Schau dir unbedingt auch das Video + die Fotos im Blogbeitrag an!"))


class Catalogue(unittest.TestCase):
    def full_search(self, name):
        """The search before the index: every pattern of the catalogue, in its order."""
        n = re.sub(r"\s+", " ", " " + re.sub(r"[^a-zäöüßàâáãçéèêëíìîïñóòôõúùûœæ\- ]", " ", name.lower()) + " ")
        for _, key, canon, whole, end_date in ingredients._pattern():
            t = whole.search(n) or (end_date.search(n) if end_date else None)
            if t:
                return canon, key, t.group(1)
        return None

    def test_the_index_finds_what_the_full_search_finds(self):
        # F5, F27: a name the catalogue does not know ran some 2,500 patterns – now only those whose letters it holds
        words = [w for e in ingredients.K.values() for w in e["w"]]
        texts = ["200 g Mehl", "3 Knoblauchzehen", "Bio-Eier", "1 Dose Kichererbsen", "ein Schuss Öl", "qa xyz", "",
                 "2 Hähnchenbrustfilets", "Ei"] + words[::7] + [a + "n " + b for a, b in zip(words[::11], words[5::13], strict=False)]
        for t in texts:
            ingredients._catalog_hits.cache_clear()
            self.assertEqual(ingredients.catalog_hits(t), self.full_search(t), t)

    def test_the_language_is_read_once_per_lookup(self):
        # a language change between catalog_hits and the pattern build must not mix one language's index with another's
        ingredients._catalog_hits.cache_clear()
        with mock.patch.dict(ingredients._PATTERN, clear=True), mock.patch.dict(ingredients._INDEX, clear=True), \
                mock.patch.object(ingredients, "list_language", return_value="en"):
            self.assertEqual(ingredients._catalog_hits("200 g Mehl", "de")[1], "mehl")
            self.assertEqual(set(ingredients._PATTERN), {"de"})
        ingredients._catalog_hits.cache_clear()

    def test_unknown_names_are_quick(self):
        ingredients._catalog_hits.cache_clear()
        start = time.monotonic()
        for i in range(3000):
            ingredients.catalog_hits("qa%d xyz qb%d" % (i, i))
        self.assertLess(time.monotonic() - start, 1)


class Brands(unittest.TestCase):
    def test_kept_brands_are_counted_once_and_capped(self):
        # F3: the kept brands were collected again for every brand in a step
        lines = ["Backin X%03d" % i for i in range(brands.KEPT_MAX + 50)]
        keep = brands.kept(lines)
        self.assertEqual(len(keep), brands.KEPT_MAX)
        step = "Backin Backin " * 2000
        start = time.monotonic()
        out = brands.plain(step, "de", prose=True, keep=keep)
        self.assertLess(time.monotonic() - start, 1)
        self.assertEqual(out, step)                               # kept in the list: kept in the step
        many = "mit Backin mischen. " * (brands.PRODUCT_PER_TEXT + 5)
        self.assertEqual(brands.plain(many, "de", prose=True).count("Backpulver"), brands.PRODUCT_PER_TEXT)

    def test_shop_names_in_a_line_cost_a_few_look_ups(self):
        # F3: each shop name costs up to three searches of the whole catalogue. Counted, not timed: the seconds depended
        # on what else the computer was doing
        line = " ".join("ja! qa%d qb%d" % (j, j) for j in range(25))
        with mock.patch.object(ingredients, "catalog_hits", wraps=ingredients.catalog_hits) as look_ups:
            self.assertEqual(brands.plain(line), line)
        self.assertTrue(brands.STORE_PER_LINE <= look_ups.call_count <= brands.STORE_PER_LINE * 3, look_ups.call_count)


class StepWork(unittest.TestCase):
    def test_mixture_words_are_looked_up_once_and_capped(self):
        # F9: every “…-teig” of every step searched the whole ingredient list again
        listed = ["%d g Zutat%d" % (i, i) for i in range(1, 150)] + ["1 Nuss-Nougat-Creme"]
        words = ["".join(c) + "-teig" for c in itertools.product("abcdefghijkl", repeat=3)]
        self.assertGreater(len(words), ingredients.MIXTURE_WORDS)
        steps = [" ".join(words[k:k + 400] * 2) for k in range(0, len(words), 400)]
        self.assertEqual({m.group() for s in steps for m in ingredients._MIXTURE.finditer(s)}, set(words))     # they are looked up
        steps.append("Die Nuss-Nougat-Creme und die Mehl-Mischung zugeben, dann noch mehr Mehl-Mischung.")
        start = time.monotonic()
        ingredients.step_mapping(listed, steps)
        self.assertLess(time.monotonic() - start, 5)
        with mock.patch.object(ingredients, "MIXTURE_WORDS", 0):     # past the limit: counted as not listed
            self.assertEqual(ingredients.step_mapping(["1 Nuss-Nougat-Creme"], ["Nuss-Nougat-Creme zugeben."]), [[]])
        self.assertEqual(ingredients.step_mapping(["1 Nuss-Nougat-Creme"], ["Nuss-Nougat-Creme zugeben."]), [[0]])

    def test_component_words_cost_a_few_look_ups_and_all_steps_have_a_budget(self):
        # F10: 180 comparisons a word, and no limit across the parts of a split step
        self.assertEqual(ingredients._made_in("joghurtmarinaden"), ("marinade", "joghurtmarinade"))
        self.assertEqual(ingredients._made_in("tomatensauce"), ("sauce", "tomatensauce"))
        self.assertIsNone(ingredients._made_in("aufsteigen"))
        self.assertIsNone(ingredients._made_in("butter"))
        steps = ["Die Marinade anrühren."] + ["a " * 2500] * 40 + ["Das Fleisch in der Marinade wenden."]
        start = time.monotonic()
        out = ingredients.step_components(["500 g Fleisch"], steps)
        self.assertLess(time.monotonic() - start, 5)
        self.assertEqual(out[-1], [])                              # past the budget: nothing looked for
        self.assertEqual(ingredients.step_components(["500 g Fleisch"], [steps[0], steps[-1]])[1],
                         [{"name": "Marinade", "step": 0}])


class Imports(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_only_the_lines_a_recipe_keeps_go_through_the_brand_rules(self):
        # F11: thousands of imported lines each went through the catalogue before the 200-line limit
        import server
        found = {"title": "Viel", "ingredients": ["%d g Zutat" % i for i in range(1, 1001)], "image": None,
                 "steps": ["", None, " "] + ["Schritt %d." % i for i in range(400)], "source": "https://www.example.org/v"}
        jid = db.run("INSERT INTO imports (url, who, status, ts, auto) VALUES (?,?,?,?,?)", found["source"], "Anna", "open", 0, 0)
        with mock.patch("recipe_import.import_recipe", return_value=found), mock.patch("classify.trigger"), \
                mock.patch("filters.trigger"), mock.patch("brands.kept", return_value=frozenset()) as kept, \
                mock.patch("brands.plain", side_effect=lambda z, *a, **k: z) as plain:
            server.api._import_job(jid, db.one("SELECT * FROM imports WHERE id=?", jid))
        self.assertEqual(len(kept.call_args[0][0]), 200)                     # the lines after the brand rules
        texts = {c.args[0] for c in plain.call_args_list}
        self.assertIn("Schritt 149.", texts)
        self.assertNotIn("Schritt 150.", texts)                               # past what a recipe keeps: never read
        self.assertNotIn("201 g Zutat", texts)
        rid = db.one("SELECT recipe_id FROM imports WHERE id=?", jid)["recipe_id"]
        self.assertEqual(len(json.loads(db.one("SELECT ingredients FROM recipes WHERE id=?", rid)["ingredients"])), 200)
        self.assertEqual(len(json.loads(db.one("SELECT steps FROM recipes WHERE id=?", rid)["steps"])), 150)   # empty ones first out


class Pantry(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_a_recipe_list_is_read_once(self):
        # F36: every look-up read every ingredient line of every recipe again
        db.save_recipe({"title": "Kuchen", "ingredients": ["250 g Mehl", "2 Eier"], "steps": ["Backen."]})
        pantry._recipe_names.cache_clear()
        self.assertEqual([r["title"] for r in pantry.recipes_for("mehl")], ["Kuchen"])
        with mock.patch("pantry.names") as names:
            self.assertEqual([r["title"] for r in pantry.recipes_for("mehl")], ["Kuchen"])
            self.assertEqual(pantry.recipes_for("reis"), [])
        names.assert_not_called()


if __name__ == "__main__":
    unittest.main()
