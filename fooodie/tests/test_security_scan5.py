# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan of 2026-12-18 (CLAUDE-SECURITY-20261218-155104): prepared recipes must not cost minutes of CPU."""
import json
import time
import unittest
from unittest import mock

import brands
import db as db
import ingredients
import recipe_print
from tests.test_card_startup import NODE, run


class Font:
    """Every character 6 px wide; counts how many characters were measured."""
    def __init__(self):
        self.measured = 0

    def getlength(self, text):
        self.measured += len(text)
        return 6.0 * len(text)


class Wrap(unittest.TestCase):
    def test_one_long_word_is_cut_in_halves(self):
        # F2: 20000 letters without a space took hours one character at a time
        pages = recipe_print._Pages.__new__(recipe_print._Pages)
        font = Font()
        lines = pages.wrap("a" * 20000 + " Ende", font, 600)
        self.assertEqual("".join(lines[:-1]), "a" * 20000)
        self.assertTrue(all(len(x) <= 100 for x in lines))
        self.assertEqual(lines[-1], "Ende")
        self.assertLess(font.measured, 3_000_000)
        self.assertEqual(pages.wrap("ab", Font(), 6), ["a", "b"])            # narrower than two letters

    def test_a_long_word_in_a_narrow_column_is_not_measured_again_and_again(self):
        # the ingredient column holds about 25 letters: each cut measures a piece, not the whole rest of the word
        pages = recipe_print._Pages.__new__(recipe_print._Pages)
        font = Font()
        lines = pages.wrap("a" * 20000, font, 150)
        self.assertEqual("".join(lines), "a" * 20000)
        self.assertTrue(all(len(x) == 25 for x in lines))
        self.assertLess(font.measured, 300_000)


class Patterns(unittest.TestCase):
    def test_closing_wish_with_a_long_run_of_spaces(self):
        # F4: one long run of spaces in a stored step held the GIL for seconds on every view
        start = time.monotonic()
        kinds = ingredients._kinds(["Kochen.", "Guten Appetit" + " " * 30000 + "x"])
        self.assertLess(time.monotonic() - start, 1)
        self.assertEqual(kinds, ["step", "step"])
        self.assertEqual(ingredients._kinds(["Kochen.", "Guten Appetit!  "]), ["step", "wish"])

    def test_shop_names_are_looked_at_twice_a_line(self):
        # F3: every shop name in a line cost up to three catalogue scans
        line = " ".join("ja! qa%d qb%d" % (i, i) for i in range(30))
        with mock.patch.object(ingredients, "catalog_hits", return_value=None) as hits:
            brands.plain(line)
        self.assertLessEqual(hits.call_count, 2 * 3)
        self.assertEqual(brands.plain("250 g REWE Beste Wahl Butter und 1 EDEKA Bio Ei"), "250 g Butter und 1 Ei")

    def test_product_brand_reads_only_a_short_piece_after_it(self):
        # F13: each match copied the whole rest of the text
        text = "Backin " * 5000
        start = time.monotonic()
        brands.plain(text, "de", prose=True)
        self.assertLess(time.monotonic() - start, 2)
        self.assertEqual(brands.plain("1 Pck. Backin", "de"), "1 Pck. Backpulver")
        self.assertEqual(brands.kept(["2 EL Mondamin Soßenbinder"]), frozenset({("mondamin", "soßenbinder")}))


class LongLines(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_a_line_stored_too_long_is_cut_when_read(self):
        # F8: headings fetched later went past the 300 characters of save_recipe
        rid = db.save_recipe({"title": "X", "ingredients": ["1 Ei"], "steps": ["Kochen."]})
        db.run("UPDATE recipes SET ingredients=? WHERE id=?", json.dumps(["## " + "Ü" * 5000] + ["1 Ei"] * 300), rid)
        r = db.recipe(rid)
        self.assertEqual((len(r["ingredients"][0]), len(r["ingredients"])), (300, 200))


@unittest.skipUnless(NODE, "node not installed")
class ScaleText(unittest.TestCase):
    def test_amounts_after_a_long_run_of_spaces(self):
        # F16: the text before every amount was the whole step; patterns with spaces backtracked for seconds
        r = run(r"""
const c = card({});
const step = "Mehl " + " ".repeat(4000) + "200 g Mehl";
const start = process.cpuUsage();            // other work on the computer does not count
const out = c._scaleText(step.repeat(1), 2, ["200 g Mehl"]);
console.log(JSON.stringify({ ms: process.cpuUsage(start).user / 1000, end: out.slice(-10) }));
""")
        self.assertLess(r["ms"], 1500)
        self.assertEqual(r["end"], "400 g Mehl")


if __name__ == "__main__":
    unittest.main()
