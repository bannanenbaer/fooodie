# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Voice assistant: every answer and error path in English (the other languages are covered by test_assist.py),
the AI-made sentences, and creating/removing the automation in HA (mocked)."""
import datetime as dt
import os
import shutil
import tempfile
import unittest
from unittest import mock

import assist as A
import assist_sentences as S
import db
import i18n
import plan

P, Q = os.environ["FOOODIE_VOTERS"].split(",")[:2]


def day_in(n):
    return (plan.today() + dt.timedelta(days=n)).isoformat()


class Base(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        A._cook.clear()
        i18n.apply("en")
        self.addCleanup(i18n.apply, None)
        self.dal = db.save_recipe({"title": "Lentil dal / curry", "ingredients": ["200 g red lentils (Note 1)", "(, minced)", "1 l water"],
                                   "steps": ["Cook for 10-15 min.", "Serve."]})
        self.cake = db.save_recipe({"title": "Apple cake", "ingredients": [], "steps": []})

    def ask(self, kind=("household", None), **d):
        with mock.patch.object(A, "who_speaks", return_value=kind):
            return A.answer(dict(d, language="en"), lambda date: {"entries": 3})["answer"]


class Days(Base):
    def test_words_and_texts(self):
        h = dt.date(2026, 12, 2)
        self.assertEqual(A.date_off("", "en", h), h)
        self.assertEqual(A.date_off("yesterday", "en", h), h - dt.timedelta(days=1))
        self.assertEqual(A.date_off("today", None), plan.today())
        today = plan.today()
        for n, text in ((0, "today"), (1, "tomorrow"), (2, "the day after tomorrow"), (-1, "yesterday")):
            with self.subTest(text):
                self.assertEqual(A._day_text(today + dt.timedelta(days=n)), text)
        self.assertTrue(A._day_text(today + dt.timedelta(days=4)).startswith("on "))
        self.assertNotIn("on ", A._day_text(today + dt.timedelta(days=4), True))
        self.assertEqual(A._enumerate(["a"]), "a")
        self.assertIsNone(A.recipe_find(""))

    def test_on_equal_points_the_oldest_recipe_is_found(self):
        first = db.save_recipe({"title": "Soup", "ingredients": [], "steps": []})
        second = db.save_recipe({"title": "Soup", "ingredients": [], "steps": []})
        db.run("UPDATE recipes SET status='import_error' WHERE id=?", second)       # the status index would list it first
        self.assertEqual(A.recipe_find("soup")["id"], first)

    def test_ai_language_files(self):
        tmp = tempfile.mkdtemp(prefix="fooodie_assist_")
        self.addCleanup(shutil.rmtree, tmp, True)
        f = os.path.join(tmp, "xx_assist.json")
        with mock.patch.object(A, "_ai_file", return_value=f):
            self.assertEqual(A._ai_read("xx"), {})
            with open(f, "w", encoding="utf-8") as fh:
                fh.write("[1]")
            self.assertEqual(A._ai_read("xx"), {})
            self.assertEqual(A.days("xx"), S.DAYS["en"])


class Answers(Base):
    def test_meal_and_week(self):
        self.assertIn("Which day", self.ask(intent="meal", day="someday"))
        self.assertIn("Nothing is planned", self.ask(intent="meal", day="tomorrow"))
        plan.suggest(day_in(1), self.dal, P)
        plan.suggest(day_in(1), self.cake, Q)
        undecided = {"winner": None, "suggestions": [{"id": 1, "title": "Dal"}, {"id": 2, "title": "Cake"}], "status": "open"}
        with mock.patch("plan.day", return_value=undecided):
            self.assertIn("Suggested: Dal and Cake", self.ask(intent="meal", day="tomorrow"))
        with mock.patch("plan.day", return_value=dict(undecided, winner=1, status="pending")):
            self.assertIn("in the lead", self.ask(intent="meal", day="tomorrow"))
        plan.suggest(day_in(0), self.dal, P)
        plan.vote(db.one("SELECT id FROM suggestions WHERE date=?", day_in(0))["id"], Q, "yes")
        plan.course_add(day_in(0), "dessert", P, text="Ice cream")
        a = self.ask(intent="meal", day="today")
        self.assertIn("Lentil dal, curry", a)
        self.assertIn("With it", a)
        plan.suggest(day_in(-1), self.dal, P)
        plan.vote(db.one("SELECT id FROM suggestions WHERE date=?", day_in(-1))["id"], Q, "yes")
        self.assertIn("you had", self.ask(intent="meal", day="yesterday"))
        w = self.ask(intent="week")
        self.assertIn("nothing yet", w)
        self.assertEqual(w.count("."), 7 + w.count("..."))

    def test_ingredients_and_cooking(self):
        a = self.ask(intent="ingredients", dish="lentil dal")
        self.assertIn("200 grams red lentils", a)
        self.assertNotIn("Note", a)
        self.assertIn("No ingredients", self.ask(intent="ingredients", dish="apple cake"))
        self.assertIn("couldn't find a recipe", self.ask(intent="ingredients", dish="pizza hawaii"))
        self.assertIn("Which dish", self.ask(intent="ingredients", day="someday"))
        self.assertIn("Nothing is planned", self.ask(intent="ingredients", day="tomorrow"))
        self.assertIn("No steps", self.ask(intent="cook", dish="apple cake", device="k"))
        self.assertIn("timer for 15 minutes", self.ask(intent="cook", dish="lentil dal", device="k"))
        self.assertIn("Step 1", self.ask(intent="back", device="k"))
        self.assertIn("Step 2", self.ask(intent="next", device="k"))
        self.assertIn("last step", self.ask(intent="next", device="k"))
        self.ask(intent="cook", dish="lentil dal", device="k")
        self.assertIn("Enjoy", self.ask(intent="end", device="k"))

    def test_pantry(self):
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "false"}):
            self.assertIn("switched off", self.ask(intent="pantry", ingredient="milk"))
        groups = [{"ingredient": "milch", "display": "Milch", "packages": [1], "total": {"amount": 1.5, "unit": "l"}, "low": True},
                  {"ingredient": "butter", "display": "Butter", "packages": []},
                  {"ingredient": "eier", "display": "Eier", "packages": [1]}]
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}), mock.patch("pantry.overview", return_value={"pantry": groups}):
            self.assertIn("Which ingredient", self.ask(intent="pantry", ingredient=" "))
            a = self.ask(intent="pantry", ingredient="Milch")
            self.assertIn("1.5 l", a)
            self.assertIn("running low", a)
            self.assertIn("not in the pantry", self.ask(intent="pantry", ingredient="Butter"))
            self.assertEqual(self.ask(intent="pantry", ingredient="Eier"), "Yes, there is Eier.")
            self.assertIn("couldn't find", self.ask(intent="pantry", ingredient="Kaviar"))

    def test_shopping_plan_swap(self):
        self.assertIn("For which day", self.ask(intent="shopping", day="someday"))
        self.assertIn("nothing to put", self.ask(intent="shopping", day="tomorrow"))
        self.assertIn("For which day", self.ask(intent="plan_days", dish="dal", day="someday"))
        self.assertIn("already over", self.ask(intent="plan_days", dish="dal", day="yesterday"))
        self.assertIn("couldn't find", self.ask(intent="plan_days", dish="pizza hawaii", day="tomorrow"))
        self.assertIn("for tomorrow", self.ask(("person", P), intent="plan_days", dish="lentil dal", day="tomorrow"))
        self.assertIn("Which day", self.ask(intent="swap", day="someday"))
        with mock.patch("plan.ai_day", return_value={"days": []}):
            self.assertIn("couldn't find anything", self.ask(intent="swap", day="tomorrow"))
        with mock.patch("plan.ai_day", return_value={"days": [{"recipe_id": self.cake}]}):
            self.assertIn("Apple cake", self.ask(("person", P), intent="swap", day="tomorrow"))

    def test_votes(self):
        self.assertIn("no suggestion", self.ask(("person", P), intent="vote_for", dish="lentil dal"))
        plan.suggest(day_in(1), self.dal, Q)
        plan.suggest(day_in(2), self.cake, Q)
        self.assertIn("several suggestions", self.ask(("person", P), intent="vote_for"))
        a = self.ask(("person", P), intent="must", dish="apple cake")
        self.assertIn("really want", a)
        self.assertIn("for it", self.ask(("person", P), intent="vote_for", dish="lent", day="tomorrow"))
        self.assertIn("against", self.ask(("person", P), intent="vote_against", dish="apple cake the day after tomorrow"))

    def test_who_speaks(self):
        with mock.patch("ha_users.run", side_effect=RuntimeError()), mock.patch("traceback.print_exc"):
            self.assertEqual(A.who_speaks({}), ("no", None))
        with mock.patch("ha_users.run", return_value={"user_id": "u1"}), \
                mock.patch("ha_users.user", return_value=[{"id": "u1", "name": P}]):
            self.assertEqual(A.who_speaks({"run": "x"}), ("person", P))


class Automation(Base):
    def test_ai_generated_sentences(self):
        tmp = tempfile.mkdtemp(prefix="fooodie_assist_")
        self.addCleanup(shutil.rmtree, tmp, True)
        f = os.path.join(tmp, "sv", "_assist.json")
        good_days = S.DAYS["en"]
        sentences = {k: list(v) + ["{day} {day}", "[broken"] for k, v in S.SENTENCES["en"].items()}
        with mock.patch.object(A, "_ai_file", return_value=f), mock.patch("translation.name", return_value="Swedish"):
            self.assertRaises(A.Error, A._ai_generate, "sv", lambda p: {"days": "x"})
            self.assertRaises(A.Error, A._ai_generate, "sv", lambda p: {"days": good_days, "sentences": {}})
            good = A._ai_generate("sv", lambda p: {"days": good_days, "sentences": sentences})
            self.assertTrue(all("[broken" not in x for v in good.values() for x in v))
            self.assertEqual(A.sentences("sv"), good)

    def test_setup_on_off(self):
        with mock.patch("ha.available", return_value=False):
            self.assertRaises(A.Error, A.setup)
        with mock.patch("ha.available", return_value=True), mock.patch("ha.token", return_value="t"), \
                mock.patch("urllib.request.urlopen", side_effect=OSError()):
            self.assertEqual(A.setup(False)["languages"], [])
        calls = []
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call", side_effect=lambda p, d=None: calls.append(p) or (
                [{"domain": "rest_command", "services": {}}] if p == "/services" else None)), \
                mock.patch.object(A, "languages", return_value=["en", "sv"]), mock.patch("threading.Thread") as th, \
                mock.patch.dict(A._state, {"running": False}):
            s = A.setup(True)
            self.assertIn("rest_command.fooodie_post", s["message"])
            go = th.call_args[1]["target"]
            with mock.patch.object(A, "_ai_generate", side_effect=RuntimeError("no AI")), mock.patch("builtins.print"):
                go()
        self.assertIn("/config/automation/config/" + A.AUTOMATION, calls)
        with mock.patch("ha.call", side_effect=OSError()):
            self.assertIsNone(A._rest_command_there())
        with mock.patch("ha.call", return_value=[{"domain": "light"}]):
            self.assertFalse(A._rest_command_there())
        self.assertEqual(A.state()["languages"], A._state["languages"])


if __name__ == "__main__":
    unittest.main()
