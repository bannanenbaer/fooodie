# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What an import cannot take is said, never left out without a word."""
import unittest
from unittest import mock

import api
import db
import i18n
import ingredients
import recipe_import
from tests.test_card_cook_reconnect import go
from tests.test_card_startup import NODE


class LongRecipe(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        i18n.apply("en")
        self.addCleanup(i18n.apply, None)

    def imported(self, lines, steps, hint):
        recipe = {"title": "Quibble pan", "ingredients": lines, "steps": steps, "source": None, "servings": 4,
                  "minutes": 5, "image": None, "hint": hint}
        job = db.run("INSERT INTO imports (text, who, status, ts) VALUES ('text', 'Alex', 'open', 0)")
        with mock.patch.object(recipe_import, "off_pasted", return_value=recipe), \
                mock.patch.object(api.classify, "trigger"), mock.patch.object(api.filters, "trigger"):
            api._import_job(job, db.one("SELECT * FROM imports WHERE id=?", job))
        return db.recipe(db.one("SELECT MAX(id) i FROM recipes")["i"])

    def test_what_does_not_fit_is_said(self):
        said = "The recipe is very long: only the first 200 ingredients and 150 steps were kept."
        for lines, steps, hint, expected in ((201, 1, "Checked.", said + " Checked."), (1, 151, None, said),
                                             (200, 150, "Checked.", "Checked.")):
            with self.subTest(lines=lines, steps=steps):
                recipe = self.imported(["%d g quibble%d" % (i + 1, i) for i in range(lines)] + [" "],
                                       ["Stir %d." % i for i in range(steps)], hint)
                self.assertEqual((len(recipe["ingredients"]), len(recipe["steps"])), (min(lines, 200), min(steps, 150)))
                self.assertEqual(recipe["hint"], expected)

    def test_a_picture_for_every_step(self):
        addresses = ["https://a.example/%d.jpg" % i for i in range(ingredients.STEPS_MAX + 1)]
        with mock.patch.object(recipe_import.net, "fetch", return_value=(b"x" * 1001, "image/jpeg", "")):
            pictures = recipe_import._step_images_load(None, addresses, "https://a.example/")
        self.assertEqual([bool(picture) for picture in pictures], [True] * ingredients.STEPS_MAX + [False])


@unittest.skipUnless(NODE, "node not installed")
class ChosenFiles(unittest.TestCase):
    def test_more_than_can_be_taken_is_said(self):
        r = go("""const c = make("first");
out.said = [c._filesChosen(1, 1), c._filesChosen(8, 8), c._filesChosen(10, 8)];""")
        self.assertEqual(r["said"], ["1 file selected – tap “Import”", "8 files selected – tap “Import”",
                         "At most 8 photos/PDFs at once: only the first 8 of 10 are imported. Tap “Import”"])


if __name__ == "__main__":
    unittest.main()
