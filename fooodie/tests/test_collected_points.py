# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Small points collected from the reviews, server side: an older list of activities, late saves of the view, a provider's
address in two spellings, and “translate everything again” that broke off."""
import json
import unittest
from unittest import mock

import activities
import api
import db
import providers
import translation
from tests import test_translation_more


class OlderList(unittest.TestCase):
    def test_the_list_of_now_comes_before_a_complaint(self):
        """An older list with an entry that is refused by now: the answer is the list of now, not the complaint."""
        db.reconnect(":memory:")
        first = activities.save([{"name": "Reste"}])
        activities.save(first["activities"] + [{"name": "Pizza"}], first["revision"])
        late = activities.save([{"name": "A"}, {"name": "a"}], first["revision"])
        self.assertTrue(late["conflict"])
        self.assertEqual([a["name"] for a in late["activities"]], ["Reste", "Pizza"])


class LateSave(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        api._remember_seen.clear()
        self.addCleanup(api._remember_seen.clear)

    def stored(self, who="Anna"):
        return db.one("SELECT value FROM remembered WHERE who=? AND name='view'", who)["value"]

    def test_an_earlier_save_of_the_same_page_changes_nothing(self):
        self.assertEqual(api._remember("Anna", "view", "2", "p", 2), {"ok": True})
        self.assertEqual(api._remember("Anna", "view", "1", "p", 1), {"ok": True, "older": True})
        self.assertEqual(self.stored(), "2")
        api._remember("Anna", "view", "3", "other page", 1)              # another device counts for itself
        self.assertEqual(self.stored(), "3")
        api._remember("Ben", "view", "4", "p", 1)                        # and so does another person
        self.assertEqual((self.stored(), self.stored("Ben")), ("3", "4"))

    def test_an_older_card_and_odd_numbers_are_stored_as_they_come(self):
        api._remember("Anna", "view", "9", "p", 9)
        for n, (page, no) in enumerate([(None, None), ("p", None), ("p", True), ("", 1), ("x" * 41, 1), (5, 1), ("p", "1")]):
            with self.subTest(page=page, no=no):
                self.assertEqual(api._remember("Anna", "view", str(n), page, no), {"ok": True})
                self.assertEqual(self.stored(), str(n))

    def test_only_the_last_pages_are_kept(self):
        for n in range(510):
            api._remember("Anna", "view", "1", "p%d" % n, 1)
        self.assertEqual(len(api._remember_seen), 500)
        self.assertNotIn(("Anna", "view", "p0"), api._remember_seen)


class OneAddress(unittest.TestCase):
    def test_two_spellings_of_an_address(self):
        self.assertEqual(providers._origin("http://[::1]:11434/v1"), providers._origin("http://[0:0:0:0:0:0:0:1]:11434"))
        self.assertNotEqual(providers._origin("http://[::1]:11434"), providers._origin("http://[::2]:11434"))
        self.assertEqual(providers._origin("http://Ollama.local:1/a"), providers._origin("http://ollama.local:1/b"))


class EverythingAgain(test_translation_more.Base):
    def again(self, texts=("a", "b", "c"), **answers):
        """“Translate everything again”, one text per question -> (the texts asked for, the error); None: the AI is gone."""
        asked = []

        def question(prompt):
            if prompt.startswith("Translate these terms"):
                return {"week": "semaine"}, "t"
            asked.append(json.loads(prompt.rsplit("Texts:\n", 1)[1])[0])
            answer = answers.get(asked[-1], "neuf")
            if answer is None:
                raise RuntimeError("AI gone")
            return {asked[-1]: answer}, "t"
        translation._state["fr"] = {"running": True, "error": None}
        with mock.patch.object(translation, "PACKAGE", 1), mock.patch.object(translation, "verify", return_value=[]):
            translation._run("fr", list(texts), question, anew=True)
        return asked, translation._state["fr"]["error"]

    def test_what_was_not_reached_comes_first(self):
        self.assertEqual(self.again(b=None), (["a", "b"], "AI gone"))
        self.assertEqual(self.again(c=None), (["b", "c"], "AI gone"))             # broken off once more …
        self.assertEqual(self.again(), (["c", "a", "b"], None))                   # … c still comes first, then all the others
        self.assertEqual(self.again(), (["a", "b", "c"], None))                   # all through: from the first text again

    def test_a_text_that_never_passes_holds_up_no_other(self):
        for _i in range(2):
            self.assertEqual(self.again(("x", "a", "b"), x="")[0][:3], ["x", "a", "b"])
        self.assertEqual(self.again(("x", "a", "b", "c"), x="", b=None)[0], ["x", "a", "b"])
        self.assertEqual(self.again(("x", "a", "b", "c"), x="", a=None)[0], ["b", "c", "x", "a"])

    def test_kept_and_missing_texts_are_told_apart(self):
        self.write("fr.json", {"a": "vieux"})
        for texts, answers, words in ((("a", "b"), {"a": "", "b": ""}, ["1 Texte haben ihre alte", " · ", "1 Texte fehlen noch"]),
                                      (("a",), {"a": ""}, ["1 Texte haben ihre alte"]), (("b",), {"b": ""}, ["1 Texte fehlen noch"])):
            with self.subTest(texts):
                error = self.again(texts, **answers)[1]
                self.assertTrue(all(w in error for w in words), error)
                self.assertEqual(" · " in error, len(words) == 3)


if __name__ == "__main__":
    unittest.main()
