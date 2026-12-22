# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""translation: safe paths, the cache, the card texts, starting a translation (new / only hints), the AI run with
glossary and second try, and editing by hand. The AI is replaced by a function."""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

import translation


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_tr_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.folder, self.with_ = os.path.join(self.tmp, "ai"), os.path.join(self.tmp, "app")
        os.makedirs(self.folder)
        os.makedirs(self.with_)
        for p in (mock.patch.object(translation, "FOLDER", self.folder), mock.patch.object(translation, "WITH", self.with_),
                  mock.patch.dict(translation._cache, clear=True), mock.patch.dict(translation._state, clear=True)):
            p.start()
            self.addCleanup(p.stop)

    def write(self, name, d):
        with open(os.path.join(self.folder, name), "w", encoding="utf-8") as f:
            json.dump(d, f)


class Paths(Base):
    def test_safe_path_and_texts(self):
        self.assertRaises(ValueError, translation.safe_path, self.folder, "../x", ".json")
        self.assertRaises(ValueError, translation.safe_path, self.folder, "fr", ".exe")
        with mock.patch("os.path.realpath", side_effect=lambda p: "/elsewhere/x" if p.endswith(".json") else "/base"):
            self.assertRaises(ValueError, translation.safe_path, "/base", "fr", ".json")
        self.assertEqual(translation.name("zz"), "zz")
        self.assertEqual(translation.texts("fr"), {})                    # nothing there
        self.write("fr.json", {"Save": "Enregistrer", " Week ": "Semaine", "Empty": ""})
        self.assertEqual(translation.texts("fr"), {"Save": "Enregistrer", " Week ": " Semaine "})
        self.assertIs(translation.texts("fr"), translation.texts("fr"))  # cached

    def test_card_texts(self):
        js = os.path.join(self.tmp, "card.js")
        with open(js, "w", encoding="utf-8") as f:
            f.write('const FOOODIE_DE = {\n  "Save": "Speichern",\n  " ": "x"\n};\nObject.assign(FOOODIE_DE, {"Week": "Woche"});\n')
        self.assertEqual(translation.cards_texts(js), {"Save", "Week"})
        self.assertEqual(translation.cards_texts(os.path.join(self.tmp, "none.js")), set())
        with mock.patch.object(translation, "cards_texts", return_value=set()):
            self.assertIn("Hello", translation.sources(["Hello", 5, " "]))
            self.assertIn("Hello", translation.sources())             # remembered from the last card

    def test_verify(self):
        self.assertEqual(translation.verify("fr", "Answer ONLY as JSON {\"a\"}", ""), [])
        self.assertIn("font", translation.verify("ru", "Save the recipe", "Save the recipe"))
        self.assertIn("salutation", translation.verify("fr", "Save your recipe", "Enregistrez votre recette"))
        self.assertIn("emoji", translation.verify("fr", "🛒 Shopping", "Courses"))
        self.assertIn("breaks", translation.verify("fr", "a\nb", "a b"))
        self.assertIn("length", translation.verify("fr", "Save", "x" * 50))


class Launch(Base):
    def test_new_and_only_hints(self):
        self.write("fr.json", {"Save": "Enregistrez", "Week": "Semaine"})
        self.write("fr.glossary.json", {"meal plan": "menu"})
        with mock.patch.object(translation, "sources", return_value=["Save", "Week"]), mock.patch("threading.Thread") as th, \
                mock.patch.object(translation, "_run") as run:
            def work():
                th.call_args[1]["target"](*th.call_args[1]["args"])
            translation.launch("fr", only_hints=False)
            work()
            self.assertEqual(run.call_args[0][1], ["Save", "Week"])
            translation._state["fr"]["running"] = True
            self.assertTrue(translation.launch("fr")["running"])          # already running
            translation._state["fr"]["running"] = False
            with mock.patch.object(translation, "check", return_value=[{"en": "Save", "manual": False, "with_": False}]):
                translation.launch("fr", only_hints=True)
                work()
            self.assertEqual((run.call_args[0][1:], run.call_args[1]), ((["Save"], None, True), {"anew": True}))
            translation._state["fr"]["running"] = False
            translation.launch("fr", new=True)
            work()
        self.assertTrue(os.path.exists(os.path.join(self.folder, "fr.json.alt")))
        self.assertTrue(os.path.exists(os.path.join(self.folder, "fr.glossary.json.alt")))
        self.assertRaises(ValueError, translation.launch, "de")

    def test_run_with_glossary_second_try_and_error(self):
        translation._state["fr"] = {"running": True}
        prompts = []

        def question(p):
            prompts.append(p)
            if p.startswith("Translate these terms"):
                return {"meal plan": "menu", "x": "y", "week": 5}, "t"
            if "failed a check" in p:
                return {"Hello %s": "Bonjour %s"}, "t"
            return {"Save": "Enregistrer", "Hello %s": "Bonjour"}, "t"
        translation._run("fr", ["Save", "Hello %s"], question)
        with open(os.path.join(self.folder, "fr.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"Save": "Enregistrer", "Hello %s": "Bonjour %s"})
        self.assertEqual(len(prompts), 3)
        self.assertFalse(translation._state["fr"]["running"])
        os.remove(os.path.join(self.folder, "fr.glossary.json"))
        translation._state["fr"] = {"running": True}

        def broken(p):
            if p.startswith("Translate these terms"):
                raise RuntimeError("no glossary")
            raise RuntimeError("AI gone")
        translation._run("fr", ["Week"], broken)
        self.assertEqual(translation._state["fr"]["error"], "AI gone")
        translation._state["fr"] = {"running": True}
        with mock.patch("ai.question_json", return_value=({}, "t")):
            translation._run("fr", [], None)

    def test_without_question_the_ai_in_ha_is_asked_first(self):
        translation._state["fr"] = {"running": True}

        def answer(p, urgent=False, check=None):
            if p.startswith("Translate these terms"):
                return {"week": "semaine"}, "ha"
            return {"Week": "Semaine"}, "ha"
        with mock.patch("ai.question_json", side_effect=answer) as question:
            translation._run("fr", ["Week"], None)
        self.assertEqual({c.kwargs.get("urgent") for c in question.call_args_list}, {True})
        with open(os.path.join(self.folder, "fr.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"Week": "Semaine"})
        self.assertFalse(translation._state["fr"]["running"])

    def test_edit(self):
        self.assertRaises(ValueError, translation.edit, "fr", "x")
        self.assertRaises(ValueError, translation.edit, "fr", {"Hello %s": "Bonjour"})
        translation.edit("fr", {"Save": "Sauver"})
        self.assertEqual(translation.texts("fr")["Save"], "Sauver")
        translation.edit("fr", {"Save": ""})
        self.assertNotIn("Save", translation.texts("fr"))


class SettingsLabels(unittest.TestCase):
    def test_every_settings_label_has_a_german_text(self):
        """A label whose text is not a key of de.json stays English in every language (it happened to the image server)."""
        import settings
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "de.json"), encoding="utf-8") as f:
            german = json.load(f)
        self.assertEqual([x[4] for x in settings.LIST if x[4] not in german], [])
        self.assertEqual([v for v in settings.NOTES.values() if v not in german], [])     # the notes below them too

    def test_details_and_notes_belong_to_real_settings(self):
        """Every “shown only while …” points at a setting that exists, every note belongs to one."""
        import settings
        keys = {x[0] for x in settings.LIST}
        self.assertEqual({k for k in settings.REQUIRES if k not in keys}, set())
        self.assertEqual({v.split("=")[0] for v in settings.REQUIRES.values()} - keys, set())
        self.assertEqual((set(settings.NOTES) | settings.ADVANCED) - keys, set())


if __name__ == "__main__":
    unittest.main()
