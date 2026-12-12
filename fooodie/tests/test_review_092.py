# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""0.9.2: points from the review of the pull request (CodeRabbit)."""
import json
import os
import pathlib
import shutil
import tempfile
import threading
import time
import unittest
from unittest import mock

import db
import ingredients
import keys


class StepMapping(unittest.TestCase):
    def test_listed_compound_stays(self):
        self.assertEqual(ingredients.step_mapping(["200 g Nuss-Nougat-Creme"], ["Nuss-Nougat-Creme unterrühren."]), [[0]])
        self.assertEqual(ingredients.step_mapping(["250 g Mehl"], ["Die Mehl-Mischung unterheben."]), [[]])

    def test_brackets_line_is_fast(self):
        t = time.monotonic()
        ingredients.step_mapping(["(" * 50000 + "Mehl"], ["Mehl sieben."])
        self.assertLess(time.monotonic() - t, 2)


class Pantry(unittest.TestCase):
    def setUp(self):
        import pantry
        db.reconnect(":memory:")
        pantry.setup()
        p = mock.patch.dict(os.environ, {"FOOODIE_VOTERS": "Anna", "ADMINS": "Anna", "FOOODIE_READ_ONLY": ""})
        p.start()
        self.addCleanup(p.stop)

    def test_zero_takes_nothing(self):
        import pantry
        db.run("INSERT INTO stock (ingredient, amount, unit) VALUES ('mehl', 500, 'g')")
        pantry.use_up("Anna", ingredient="mehl", amount="0")
        self.assertEqual(db.one("SELECT amount FROM stock")["amount"], 500)
        pantry.use_up("Anna", ingredient="mehl", amount="100")
        self.assertEqual(db.one("SELECT amount FROM stock")["amount"], 400)
        pantry.use_up("Anna", ingredient="mehl")
        self.assertIsNone(db.one("SELECT amount FROM stock"))


class DeviceKeys(unittest.TestCase):
    def test_expired_by_last_use_or_creation(self):
        import server
        old = time.time() - (server.DEVICE_DAYS + 1) * 86400
        self.assertTrue(server.device_expired({"last_used": old, "created": time.time()}))
        self.assertTrue(server.device_expired({"last_used": None, "created": old}))
        self.assertFalse(server.device_expired({"last_used": time.time(), "created": old}))

    def test_pepper_is_created_once(self):
        with mock.patch.object(keys, "_pepper", None):
            seen = []
            threads = [threading.Thread(target=lambda: seen.append(keys.fast_hash("fp_x"))) for _ in range(8)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            self.assertEqual(len(set(seen)), 1)


class Import(unittest.TestCase):
    def test_offsets_with_dotted_capital_i(self):
        import recipe_import
        page = "<p>İİİİ</p><script type=\"application/ld+json\">{\"a\": 1}</script>"
        self.assertEqual(recipe_import.tag_blocks(page, "script")[0][1], '{"a": 1}')
        self.assertEqual(recipe_import._without_blocks("İİ<script>x</script>ok").replace(" ", ""), "İİok")

    def test_own_temporary_name_per_call(self):
        import recipe_import
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        names = []
        real = os.replace
        with mock.patch.object(recipe_import, "DIR_FD", False), \
                mock.patch("os.replace", side_effect=lambda a, b: (names.append(a), real(a, b))):
            recipe_import.write_safely(os.path.join(tmp, "p.jpg"), b"1")
            recipe_import.write_safely(os.path.join(tmp, "p.jpg"), b"2")
        self.assertNotEqual(names[0], names[1])
        self.assertEqual(pathlib.Path(os.path.join(tmp, "p.jpg")).read_bytes(), b"2")

    def test_upload_root_behind_a_link(self):
        import api
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        os.makedirs(os.path.join(tmp, "real", "uploads", "j1"))
        try:
            os.symlink(os.path.join(tmp, "real"), os.path.join(tmp, "config"), target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("no symbolic links here")
        uploads = os.path.join(tmp, "config", "uploads")
        good = os.path.join(uploads, "j1", "a.pdf")
        pathlib.Path(good).write_bytes(b"%PDF-")
        with mock.patch.object(api, "UPLOADS", uploads):
            self.assertEqual(api.upload_paths(api.MARKER + json.dumps([good])), [os.path.realpath(good)])
            self.assertEqual(api.upload_paths(api.MARKER + json.dumps([os.path.join(tmp, "x", "y")])), [])


class LongSteps(unittest.TestCase):
    STEP = ("Pfeffer, Piment, Wacholder und etwas Salz fein mörsern und den Braten damit einreiben. Das Fleisch in etwas Öl "
            "in einer Pfanne anbraten, anschließend in einen Bräter geben. In der Pfanne das Gemüse - z. B. Rote Bete - und die "
            "Zwiebeln anbraten, Tomatenmark dazugeben. Nach und nach mit Glühwein ablöschen. Zum Schluss die Rinderbrühe "
            "dazugeben. Bei 140 Grad etwa 2,5 Stunden im Ofen schmoren.")

    def test_a_long_step_is_split_at_sentence_ends(self):
        parts = ingredients.split_long(self.STEP)
        self.assertGreater(len(parts), 1)
        self.assertEqual(" ".join(parts), self.STEP)
        self.assertTrue(all(p.endswith(".") for p in parts))
        self.assertFalse(any(p.startswith("B. Rote") for p in parts))          # “z. B.” is no sentence end
        self.assertEqual(ingredients.split_long("Kurz rühren."), ["Kurz rühren."])

    def test_import_stores_steps_as_the_page_has_them(self):
        import recipe_import
        pairs = recipe_import._step_pairs([{"@type": "HowToStep", "text": self.STEP, "image": "https://x.example/1.jpg"},
                                           {"@type": "HowToStep", "text": "Servieren.", "image": "https://x.example/2.jpg"}])
        self.assertEqual(pairs, [(self.STEP, "https://x.example/1.jpg"), ("Servieren.", "https://x.example/2.jpg")])

    def test_faq_in_the_steps_is_left_out(self):
        import recipe_import
        steps = [{"@type": "HowToStep", "name": "Vorbereiten", "text": "Butter bräunen."},
                 {"@type": "HowToStep", "name": "", "text": "Scheiben schneiden und backen."},
                 {"@type": "HowToStep", "name": "Warum wird Heidesand in Zucker gewälzt?", "text": "Der Zuckerrand sorgt für Biss."},
                 {"@type": "HowToStep", "name": "Wie lange ist Heidesand haltbar?", "text": "Etwa drei Wochen."},
                 {"@type": "HowToSection", "name": "Häufige Fragen", "itemListElement": [{"@type": "HowToStep", "text": "Ja."}]},
                 {"@type": "HowToSection", "name": "Häufig gestellte Fragen:", "itemListElement": [{"@type": "HowToStep", "text": "Nein."}]},
                 {"@type": "HowToSection", "name": "FAQs", "itemListElement": [{"@type": "HowToStep", "text": "Vielleicht."}]}]
        self.assertEqual(recipe_import._steps(steps), ["Butter bräunen.", "Scheiben schneiden und backen."])

    def test_faq_headings_in_other_languages_and_with_a_topic(self):
        import recipe_import
        for name in ("Questions fréquentes", "Preguntas frecuentes sobre la receta", "Veelgestelde vragen over het recept",
                     "Domande frequenti sulla ricetta", "Häufig gestellte Fragen zum Rezept", "FAQ: Lagerung",
                     "Frequently asked questions about this recipe"):
            with self.subTest(name):
                self.assertTrue(recipe_import._faq(name))
        for name in ("Für den Teig", "Fragen", "Für die Füllung", "Questionable sauce", "Fazit"):
            with self.subTest(name):
                self.assertFalse(recipe_import._faq(name))

    def test_tiny_last_part_goes_to_the_part_before(self):
        a = "Das Fleisch " + "sehr " * 58 + "langsam anbraten."           # about 310 characters
        self.assertEqual(ingredients.split_long(a + " Heiß servieren."), [a + " Heiß servieren."])
        b, c = "Erst " + "x" * 230 + " rühren.", "Dann " + "y" * 230 + " rühren."
        self.assertEqual(ingredients.split_long(b + " " + c + " Heiß servieren."), [b, c + " Heiß servieren."])

    def test_two_letter_abbreviation_at_a_part_border(self):
        head = "Das Gemüse " + "fein " * 46 + "schneiden,"                   # about 245 characters
        t = head + " z. B. Rote Bete und Pastinaken. " + "Dann alles im Ofen bei 200 Grad etwa 40 Minuten garen und abschmecken."
        parts = ingredients.split_long(t)
        self.assertEqual(" ".join(parts), t)
        self.assertTrue(any("z. B. Rote Bete" in p for p in parts))
        self.assertFalse(any(p.startswith("B.") for p in parts))

    def test_nothing_is_cut_off(self):
        t = " ".join("Satz %d wird gerührt." % i for i in range(1500))        # far more than 20 000 characters
        self.assertGreater(len(t), 25000)
        self.assertEqual(" ".join(ingredients.split_long(t)), t)

    def test_many_abbreviations_are_fast(self):
        t = time.monotonic()
        self.assertEqual(" ".join(ingredients.split_long("Ca. " * 40000 + "Ende.")), "Ca. " * 40000 + "Ende.")
        self.assertLess(time.monotonic() - t, 2)

    def test_long_step_is_stored_whole(self):
        words = "Wort " * 1700
        long_step = words + "Ende. " + words.strip()                     # far more than the old 4000 characters
        db.reconnect(":memory:")
        rid = db.save_recipe({"title": "Braten", "ingredients": ["1 kg Rind", "1 Zwiebel"],
                              "steps": ["Vorheizen.", long_step, None, 7]})
        stored = json.loads(db.one("SELECT steps FROM recipes WHERE id=?", rid)["steps"])
        self.assertEqual(stored, ["Vorheizen.", long_step, "7"])      # same indices: pictures and notes stay put
        self.assertGreater(len(ingredients.view_steps(stored)), 3)    # shown split

    def test_capitalized_preparation_word_keeps_the_ingredient(self):
        self.assertEqual(ingredients.step_mapping(["50 g Gemahlene, geschälte Mandeln"], ["Die Mandeln rösten."]), [[0]])
        self.assertEqual(ingredients.step_mapping(["100 g Butter, zimmerwarm"], ["Zimmerwarm stellen."]), [[]])

    def test_heading_is_no_listed_ingredient(self):
        m = ingredients.step_mapping(["## Mehl-Mischung", "250 g Mehl", "100 g Butter"], ["Die Mehl-Mischung unter die Butter heben."])
        self.assertEqual(m, [[2]])


class ShownSteps(unittest.TestCase):
    def test_view_keeps_short_steps_and_points_to_the_stored_step(self):
        self.assertEqual(ingredients.view_steps(["Waschen.", "Kochen."]), [("Waschen.", 0), ("Kochen.", 1)])
        self.assertEqual(ingredients.view_steps([]), [])
        long_step = LongSteps.STEP + " " + LongSteps.STEP
        view = ingredients.view_steps(["Vorheizen.", long_step])
        self.assertEqual(view[0], ("Vorheizen.", 0))
        self.assertEqual({o for _, o in view[1:]}, {1})
        self.assertEqual(" ".join(t for t, _ in view[1:]), long_step)

    def test_voice_counts_the_parts(self):
        import assist
        r = assist._as_shown({"id": 1, "title": "Braten", "steps": [LongSteps.STEP]})
        self.assertGreater(len(r["steps"]), 1)
        self.assertIsNone(assist._as_shown(None))


class CardNames(unittest.TestCase):
    def test_no_method_is_overwritten_by_state(self):
        # a method and a state field of the same name (this._view = "week") replace each other: the card breaks
        import re
        s = pathlib.Path(os.path.join(os.path.dirname(__file__), "..", "card.js")).read_text(encoding="utf-8")
        methods = set(re.findall(r"^  (?:async )?(_?\w+)\s*\([^)]*\)\s*\{", s, re.M))
        state = set(re.findall(r"this\.(\w+)\s*=[^=>]", s))
        self.assertGreater(len(methods), 50)
        self.assertEqual(methods & state, set())


class Upload(unittest.TestCase):
    def test_ingredient_over_two_lines_is_joined(self):
        self.assertEqual(ingredients.lines_join(["1 EL Kokosöl", "3 EL rote", "vegane Thai-Curry -Paste", "200 g Spinat",
                                                 "gekochter Reis zum Servieren"]),
                         ["1 EL Kokosöl", "3 EL rote vegane Thai-Curry-Paste", "200 g Spinat", "gekochter Reis zum Servieren"])
        self.assertEqual(ingredients.lines_join(["1 cup rice", "salt and pepper", "2 große", "Zwiebeln"]),
                         ["1 cup rice", "salt and pepper", "2 große", "Zwiebeln"])
        self.assertEqual(ingredients.lines_join(["2 EL frische", "für die Soße:", "200 ml Sahne"]),
                         ["2 EL frische", "für die Soße:", "200 ml Sahne"])           # a heading stays a heading
        self.assertEqual(ingredients.lines_join(["1 tsp grains of paradise", "salt to taste"]),
                         ["1 tsp grains of paradise", "salt to taste"])

    def test_advertising_after_a_dash_leaves_the_title(self):
        import recipe_import
        self.assertEqual(recipe_import.title_clean("Süßkartoffel-Erdnuss-Curry – dein neues Lieblingsrezept"), "Süßkartoffel-Erdnuss-Curry")
        self.assertEqual(recipe_import.title_clean("Chili - so gelingt es"), "Chili")
        self.assertEqual(recipe_import.title_clean("Ei – so gelingt es"), "Ei")
        self.assertEqual(recipe_import.title_clean("Pasta – mit Tomaten"), "Pasta – mit Tomaten")
        self.assertEqual(recipe_import.title_clean("Pasta – mit Tomaten – dein neues Lieblingsrezept"), "Pasta – mit Tomaten")
        self.assertEqual(recipe_import.title_clean("Pasta – mit schneller Tomatensauce"), "Pasta – mit schneller Tomatensauce")


class CardStatus(unittest.TestCase):
    def test_chip_text_is_not_repeated(self):
        import re
        import subprocess
        s = pathlib.Path(os.path.join(os.path.dirname(__file__), "..", "card.js")).read_text(encoding="utf-8")
        expr = re.search(r"rest = (st && chip .*?);\n", s).group(1)
        cases = [("✨ AI plan", "✨ AI plan", ""), ("📌 fixed", "📌 fixed by Alice", "by Alice"),
                 ("✓ Majority", "✓ Majority · for: Anna", "for: Anna"),
                 ("⏳ open", "⏳ still open – missing Ben · for: Anna", "⏳ still open – missing Ben · for: Anna"),
                 (None, "Proposal", "Proposal")]
        js = ("const out = []; for (const [c, st] of %s) { const chip = c === null ? null : { textContent: c };"
              " out.push(%s); } console.log(JSON.stringify(out));") % (json.dumps([[c, t] for c, t, _ in cases]), expr)
        try:
            run = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            self.skipTest("no node here")
        self.assertEqual(json.loads(run.stdout), [r for _, _, r in cases])


class Translation(unittest.TestCase):
    def test_rejected_markup_is_translated_again(self):
        import translation
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        state = mock.patch.dict(translation._state, {"pl": {"running": True}})
        with mock.patch.object(translation, "FOLDER", tmp), mock.patch.object(translation, "_cache", {}), state:
            translation._write(translation._path("pl"), {"Save": "<b>Zapisz</b>", "Cancel": "Anuluj"})
            self.assertNotIn("Save", translation.texts("pl"))
            with mock.patch.object(translation, "sources", return_value=["Save", "Cancel"]):
                self.assertIn("Save", [h["en"] for h in translation.check("pl")])
            asked = []

            def question(prompt):
                asked.append(prompt)
                return {}, "test"
            translation._run("pl", ["Save", "Cancel"], question)
            self.assertTrue(asked and "Save" in asked[-1] and '"Cancel"' not in asked[-1])


if __name__ == "__main__":
    unittest.main()
