# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""ingredients: rare spellings and edge cases of reading ingredient lines, headings, units and summing up."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")

import i18n  # noqa: E402
import ingredients as Z  # noqa: E402


def items(*lines):
    t = []
    for z in lines:
        t += Z.split(z)
    return [e["text"] for e in Z.summarize(t)]


class Numbers(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(Z._number("½"), 0.5)
        self.assertEqual(Z._number("1 1/2"), 1.5)
        self.assertEqual(Z._number("2½"), 2.5)
        self.assertIsNone(Z._number("1/0"))
        self.assertEqual(Z._number("1.000"), 1000)

    def test_second_amount_and_odd_lines(self):
        self.assertEqual(Z._drop_second_amount("1 lb / 500g beef mince"), "1 lb beef mince")
        self.assertEqual(Z._drop_second_amount("1 lb. / 500 g. beef"), "1 lb. beef")
        self.assertEqual(Z._drop_second_amount("1 lb / beef"), "1 lb / beef")
        self.assertEqual(Z.split("- "), [])
        self.assertEqual(Z.split("1/0 Ei")[0]["amount"], None)


class Headings(unittest.TestCase):
    def test_groups_normal(self):
        self.assertEqual(Z.groups_normal(["", "## ", "Für den Teig:", "## Teig", "200 g Mehl", "## Rest"]), ["## Teig", "200 g Mehl"])

    def test_groups_insert_refuses_unclear_cases(self):
        ingr = ["200 g Mehl", "1 Ei", "100 ml Milch"]
        self.assertEqual(Z.groups_insert(["## A", "1 Ei"], ["## A", "x"]), ["## A", "1 Ei"])      # already has headings
        self.assertEqual(Z.groups_insert(ingr, ["## A", "x"] * 200), ingr)                       # unrealistically long
        self.assertEqual(Z.groups_insert(ingr, ["## Teig", "200 g Mehl", "## Rest"]), ingr)       # heading without ingredient
        self.assertEqual(Z.groups_insert(ingr, ["## Teig", "Zucker", "## Rest", "Salz"]), ingr)  # not found in the list


class Languages(unittest.TestCase):
    def tearDown(self):
        i18n.apply(None)

    def test_other_languages(self):
        with mock.patch("i18n.language", side_effect=RuntimeError()):
            self.assertEqual(Z._language(), "de")
        i18n.apply("en")
        self.assertEqual(Z._word("Gibtsnicht"), "Gibtsnicht")
        self.assertEqual(Z.section_display("Gibtsnicht"), "Gibtsnicht")
        self.assertEqual(Z._t("Hallo", "Hello"), "Hello")
        i18n.apply("fr")
        self.assertTrue(items("1 Dose Tomaten"))


class Units(unittest.TestCase):
    def test_summing(self):
        self.assertEqual(Z._in_base({"name": "muskat", "amount": 1, "unit": "Msp"}), ("g", 0.3))
        self.assertEqual(Z._in_base({"name": "salz", "amount": 2, "unit": "Prise"}), ("g", 1.0))
        self.assertEqual(items("1 l Milch", "500 ml Milch"), ["Milch: 2 l"])            # bought by the litre
        self.assertTrue(any("Joghurt" in x for x in items("150 ml Joghurt", "500 g Joghurt")))
        self.assertTrue(any("Zwiebel" in x for x in items("200 g Zwiebeln", "1 Zwiebel")))
        self.assertTrue(items("2 l Wasser", "500 ml Wasser"))

    def test_variety_memory_is_limited(self):
        with mock.patch.dict(Z.VARIETY_BASE, {str(i): "x" for i in range(5001)}):
            Z.split("1 Dose Chili Bohnen")
            self.assertLess(len(Z.VARIETY_BASE), 10)

    def test_step_mapping_words(self):
        self.assertEqual(Z._stem("Zwiebelwürfel"), "zwiebe")
        m = Z.step_mapping(["## Teig", "2 Zwiebeln", "1 EL Olivenöl"], ["Zwiebelwürfel in Öl braten.", "Ab in den Ofen."])
        self.assertEqual(m[0], [1, 2])


if __name__ == "__main__":
    unittest.main()
