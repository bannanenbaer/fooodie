# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Recipe data from web pages with odd values must not break the import (found by the fuzz tests in /fuzz)."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")

import recipe_import as ri  # noqa: E402


class OddRecipeData(unittest.TestCase):
    def test_numbers_instead_of_lists(self):
        r = ri.off_jsonld([json.dumps({"@type": "Recipe", "name": "X", "recipeIngredient": 5, "recipeInstructions": 7})])
        self.assertEqual(r["ingredients"], [])
        self.assertEqual(r["steps"], [])

    def test_deeply_nested_data_is_skipped(self):
        deep = "[" * 100000 + "]" * 100000
        ok = json.dumps({"@type": "Recipe", "name": "Y", "recipeIngredient": ["1 Ei"]})
        self.assertEqual(ri.off_jsonld([deep, ok])["title"], "Y")

    def test_deeply_nested_field_is_skipped(self):
        nested = json.dumps({"@type": "Recipe", "name": json.loads("[" * 900 + "\"x\"" + "]" * 900)})
        ok = json.dumps({"@type": "Recipe", "name": "Z", "recipeIngredient": ["1 Ei"]})
        self.assertEqual(ri.off_jsonld([nested, ok])["title"], "Z")


if __name__ == "__main__":
    unittest.main()
