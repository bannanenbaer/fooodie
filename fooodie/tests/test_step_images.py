# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Step pictures (1.10.0): mapping from recipe data and page, sorting out duplicates and the recipe picture."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts

import recipe_import as ri  # noqa: E402

S = ["Zwiebeln schälen und fein würfeln, dann in Butter glasig dünsten.",
     "Kartoffeln kochen, abgießen und kurz ausdampfen lassen, bis sie trocken sind.",
     "Alles mischen, mit Salz und Pfeffer abschmecken und sofort servieren."]


class StepImages(unittest.TestCase):
    def test_off_jsonld(self):
        ld = json.dumps({"@type": "Recipe", "name": "X", "recipeIngredient": ["1 Zwiebel", "2 Kartoffeln"],
                         "recipeInstructions": [{"@type": "HowToStep", "text": S[0], "image": "https://x.de/1.jpg"},
                                                {"@type": "HowToStep", "text": S[1]},
                                                {"@type": "HowToStep", "text": S[2], "image": {"url": "https://x.de/3.jpg"}}]})
        r = ri.off_jsonld([ld])
        self.assertEqual(r["steps"], S)
        self.assertEqual(r["step_image_urls"], ["https://x.de/1.jpg", None, "https://x.de/3.jpg"])

    def test_mapping_about_text_and_page(self):
        ld = [(S[2], "https://x.de/3.jpg")]                       # data only for step 3
        dom = ["https://x.de/a.jpg", None, "https://x.de/b.jpg"]  # page for 1 (and 3)
        self.assertEqual(ri.step_image_urls(S, ld, dom, None), ["https://x.de/a.jpg", None, "https://x.de/3.jpg"])

    def test_recipe_image_and_same_images_out(self):
        self.assertEqual(ri.step_image_urls(S, None, ["h.jpg", "s.jpg", None], "h.jpg"), [None, "s.jpg", None])
        self.assertEqual(ri.step_image_urls(S, None, ["g.jpg"] * 3, None), [None, None, None])
        self.assertEqual(ri.step_image_urls(S, None, ["a.jpg", "a.jpg", "b.jpg"], None), ["a.jpg", None, "b.jpg"])


if __name__ == "__main__":
    unittest.main()
