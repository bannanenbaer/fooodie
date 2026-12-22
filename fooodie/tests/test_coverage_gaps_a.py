# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Small remaining paths of api, assist_sentences, browser_run, classify, db, migrate, news, pantry, providers,
reminders, runtime, server and translation. Home Assistant, the AI and the network are mocked."""
import contextlib
import datetime as dt
import io
import json
import os
import runpy
import shutil
import sqlite3
import tempfile
import unittest
from unittest import mock

import api
import assist_sentences
import classify
import db
import ingredients
import migrate
import news
import pantry
import plan
import providers
import recipe_import
import reminders
import runtime
import settings
import translation
from i18n import _
from tests.test_recipe_import_browser import FakePage, fake_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Stop(Exception):
    """Ends server.main() right at its start."""


class Answer(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def recipe(title, ingr, minutes=None):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."], "minutes": minutes})


def key(text):
    return ingredients.split(text)[0]["name"]


# ---------------------------------------------------------------- api.py, server.py
class ApiServer(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_cooking_page_needs_a_confirmed_device(self):
        # the general guard for personal POSTs answers before the route's own check (api.py:1068 is never reached)
        with mock.patch("assist.ui_cooking") as uc:
            status, answer = api.handle(api.Caller(), "POST", "/assist/cooking", {}, {"recipe_id": 1})
        self.assertEqual(status, 400)
        self.assertEqual(answer["error"], _("This device is not confirmed yet: open “Fooodie” in the sidebar once – then this works here too."))
        uc.assert_not_called()

    def test_server_as_script_starts_main(self):
        with mock.patch("migrate.files"), mock.patch("migrate.nas"), mock.patch("options.read", return_value={}), \
                mock.patch.dict(os.environ), mock.patch("db.con", side_effect=Stop) as con, self.assertRaises(Stop):
            runpy.run_path(os.path.join(HERE, "server.py"), run_name="__main__")
        con.assert_called_once_with()


# ---------------------------------------------------------------- assist_sentences.py
class Sentences(unittest.TestCase):
    def test_bad_sentences(self):
        for name, sentence, expected in (("none", None, ["empty"]), ("blank", "   ", ["empty"]), ("too long", "a" * 201, ["empty"]),
                                         ("nested", "cook [[the]] {dish}", ["brackets"]),
                                         ("closed first", "cook ]the[ {dish}", ["brackets"])):
            with self.subTest(name):
                self.assertEqual(assist_sentences.check_sentence(sentence), expected)


# ---------------------------------------------------------------- browser_run.py
class BrowserRun(unittest.TestCase):
    def test_result_without_pictures(self):
        out = io.StringIO()
        with mock.patch.object(recipe_import, "page_load_direct", return_value={"title": "Dal", "step_images": []}), \
                fake_playwright(FakePage())[0], mock.patch("sys.stdin", io.StringIO(json.dumps({"url": "u"}))), \
                mock.patch("sys.stdout", out), mock.patch("sys.stderr", io.StringIO()):
            runpy.run_path(os.path.join(HERE, "browser_run.py"))
        self.assertEqual(json.loads(out.getvalue()), {"ok": {"title": "Dal", "step_images": []}})


# ---------------------------------------------------------------- classify.py
class Classify(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_recheck_keeps_a_plausible_kind(self):
        rid = recipe("Linsensuppe", ["250 g rote Linsen"], 30)
        db.run("UPDATE recipes SET kind='main', classification='ai' WHERE id=?", rid)
        self.assertEqual(classify.recheck(), 0)
        self.assertEqual(db.one("SELECT kind FROM recipes WHERE id=?", rid)["kind"], "main")

    def test_ai_answer_without_kind_keeps_the_rule_kind(self):
        rid = recipe("Linsensuppe", ["250 g rote Linsen"], 30)
        classify.rules_catch_up()
        before = db.one("SELECT kind FROM recipes WHERE id=?", rid)["kind"]
        answer = {"recipes": [{"id": rid, "kind": "", "effort": "elaborate", "cost": "expensive"}]}
        with mock.patch("ai.question_json", return_value=(answer, "ollama")):
            self.assertEqual(classify.ai_classify([rid]), 1)
        r = db.one("SELECT kind, effort, cost, classification FROM recipes WHERE id=?", rid)
        self.assertEqual(r, {"kind": before, "effort": "elaborate", "cost": "expensive", "classification": "ai"})

    def test_once_runs_through_all_packages(self):
        rid = recipe("Linsensuppe", ["250 g rote Linsen"], 30)
        answer = {"recipes": [{"id": rid, "kind": "main", "effort": "simple", "cost": "cheap"}]}
        with mock.patch("ai.question_json", return_value=(answer, "ollama")) as q, mock.patch("time.sleep") as sleep, \
                mock.patch("ai.configured", return_value=True):
            classify.once(pause=0)
        q.assert_called_once()
        sleep.assert_called_once_with(0)
        self.assertEqual(db.one("SELECT classification FROM recipes WHERE id=?", rid)["classification"], "ai")


# ---------------------------------------------------------------- db.py
class DbUpgrade(unittest.TestCase):
    def test_imports_without_text_column(self):
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.executescript(db.SCHEMA)
        con.executescript("DROP TABLE imports; CREATE TABLE imports (id INTEGER PRIMARY KEY, url TEXT, recipe_id INTEGER);")
        db._upgrade(con)
        self.assertIn("text", {r[1] for r in con.execute("PRAGMA table_info(imports)")})


# ---------------------------------------------------------------- migrate.py
class Migrate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_gaps_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        p = mock.patch.object(migrate, "_log")
        p.start()
        self.addCleanup(p.stop)

    def test_activities_without_weekdays(self):
        con = sqlite3.connect(":memory:", isolation_level=None)
        self.addCleanup(con.close)
        con.execute("CREATE TABLE aktivitaeten (id INTEGER PRIMARY KEY, rezept_id INTEGER, wochentage TEXT)")
        con.execute("INSERT INTO aktivitaeten VALUES (1, 5, 'Mo,Fr'), (2, 6, NULL)")
        self.assertTrue(migrate.database(con))
        self.assertEqual(con.execute("SELECT id, weekdays FROM activities ORDER BY id").fetchall(), [(1, "Mon,Fri"), (2, None)])

    def test_nas_renames_only_old_backups(self):
        old = os.path.join(self.tmp, "sicherung")
        os.makedirs(old)
        for n in ("essen-2026-01-01.db", "notes.txt"):
            with open(os.path.join(old, n), "w") as f:
                f.write("x")
        migrate.nas(self.tmp)
        self.assertEqual(sorted(os.listdir(os.path.join(self.tmp, "backup"))), ["fooodie-2026-01-01.db", "notes.txt"])

    def test_replace_without_tries_changes_nothing(self):
        tmp, path = os.path.join(self.tmp, "a.new"), os.path.join(self.tmp, "a")
        with open(tmp, "w") as f:
            f.write("new")
        self.assertIsNone(migrate._replace(tmp, path, tries=0))
        self.assertEqual((os.path.exists(tmp), os.path.exists(path)), (True, False))


# ---------------------------------------------------------------- news.py
class News(unittest.TestCase):
    def test_plain_lines_inside_a_version_are_skipped(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        os.makedirs(os.path.join(d, "changelog"))
        with open(os.path.join(d, "CHANGELOG.md"), "w", encoding="utf-8") as f:
            f.write("## 2.0.0 – fresh\nAn intro paragraph.\n- first\nNot indented, not an item.\n- second\n")
        with mock.patch.object(news, "HERE", d):
            r = news.latest("en")
        self.assertEqual((r["version"], r["items"]), ("2.0.0", ["first", "second"]))


# ---------------------------------------------------------------- pantry.py
class Pantry(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        pantry.setup()

    def stock(self, ingredient, amount, unit, expiry=None):
        db.run("INSERT INTO stock (ingredient, ean, name, amount, unit, expiry, ts, who) VALUES (?,?,?,?,?,?,?,?)",
               ingredient, None, ingredient, amount, unit, expiry, 1.0, "x")

    def test_unknown_product_at_open_food_facts(self):
        with mock.patch("urllib.request.urlopen", return_value=Answer(json.dumps({"status": 0}).encode())) as u:
            p = pantry.product("4006381333955")
        u.assert_called_once()
        self.assertEqual((p["name"], p["brand"], p["amount"], p["unit"], p["source"]), ("", "", 1.0, "stk", None))

    def test_sums_keep_the_larger_unit_total(self):
        self.stock("milch", 500, "ml")
        self.stock("milch", 2, "stk")
        self.assertEqual(pantry.sums()["milch"], {"amount": 500, "unit": "ml"})

    def test_overview_package_without_expiry(self):
        self.stock("reis", 1000, "g")
        g = [x for x in pantry.overview()["pantry"] if x["ingredient"] == "reis"][0]
        self.assertNotIn("days", g["packages"][0])
        self.assertIsNone(g["earliest"])

    def test_recipes_for_only_those_with_the_ingredient(self):
        dal = recipe("Dal", ["200 g rote Linsen"])
        recipe("Pasta", ["500 g Penne"])
        self.assertEqual([r["id"] for r in pantry.recipes_for(key("200 g rote Linsen"))], [dal])


# ---------------------------------------------------------------- providers.py
class Providers(unittest.TestCase):
    def test_json_without_braces(self):
        self.assertEqual(providers._json_off("[1, 2]"), [1, 2])

    def test_ollama_without_pictures(self):
        with mock.patch("ai.BusyLock", return_value=contextlib.nullcontext()), \
                mock.patch.object(providers, "_post", return_value={"response": '{"a": 1}'}) as post:
            self.assertEqual(providers.question({"kind": "ollama", "url": "http://o:11434", "model": "m"}, "p"), {"a": 1})
        self.assertEqual(post.call_args[0][0], "http://o:11434/api/generate")
        self.assertNotIn("images", post.call_args[0][1])


# ---------------------------------------------------------------- reminders.py
class Reminders(unittest.TestCase):
    WEDNESDAY = dt.date(2026, 11, 18)

    def setUp(self):
        db.reconnect(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")
        settings.current.clear()
        self.addCleanup(settings.current.clear)

    def plan_tomorrow(self, today, ingr):
        rid = recipe("Eintopf", ingr)
        with mock.patch.object(plan, "today", return_value=today):
            plan.suggest((today + dt.timedelta(days=1)).isoformat(), rid, os.environ["FOOODIE_VOTERS"].split(",")[0])
        return rid

    def test_staples_are_not_needed(self):
        db.run("INSERT INTO pantry (name, staple) VALUES (?, 1)", key("Salz"))
        for name, ingr, expected in (("some staples", ["Salz", "500 g Hackfleisch"], [["Hackfleisch"]]),
                                     ("only staples", ["Salz"], [])):
            with self.subTest(name):
                db.run("DELETE FROM polls")
                self.plan_tomorrow(self.WEDNESDAY, ingr)
                with mock.patch.object(plan, "today", return_value=self.WEDNESDAY):
                    found = reminders.missing_shopping(self.WEDNESDAY, [])
                self.assertEqual([[x.lower() for x in f["ingredients"]] for f in found], [[x.lower() for x in e] for e in expected])

    def test_check_without_thaw_and_with_pending_or_nothing_missing(self):
        today = dt.date.today()
        now = dt.datetime.combine(today, dt.time(20, 0))
        settings.current.update(vote_remind=False, thaw_remind=True, shopping_check=True)   # off by default since 0.9.3.3
        for name, open_list, expected in (("pending", ["500 g Hackfleisch"], 1), ("all bought", ["Milch"], 0)):
            with self.subTest(name):
                db.reconnect(":memory:")
                db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")
                rid = self.plan_tomorrow(today, ["500 g Hackfleisch"])
                db.run("INSERT INTO shopped VALUES (?,?,?)", (today + dt.timedelta(days=1)).isoformat(), rid, 0)
                send = mock.Mock()
                with mock.patch.object(reminders, "thaw", return_value=None):
                    reminders.check(now, send, mock.Mock(return_value=open_list))
                self.assertEqual(send.call_count, expected)
                if expected:
                    _names, _title, text, target = send.call_args[0]
                    self.assertEqual(target, "shopping")
                    self.assertIn("Eintopf", text)
                    self.assertIn("500 g Hackfleisch", text)
                self.assertTrue(db.one("SELECT 1 FROM reminded WHERE kind='thaw' AND date=?", today.isoformat()))
                self.assertTrue(db.one("SELECT 1 FROM reminded WHERE kind='shopping' AND date=?", today.isoformat()))


# ---------------------------------------------------------------- runtime.py
class Runtime(unittest.TestCase):
    def test_use_without_store_keeps_the_store(self):
        store, spawn = runtime._store, runtime._spawn
        self.addCleanup(runtime.use, None, spawn)

        def own(fn, *a):
            return fn(*a)
        runtime.use(spawn=own)
        self.assertIs(runtime._store, store)
        self.assertIs(runtime._spawn, own)


# ---------------------------------------------------------------- translation.py
class Translation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_tr_gaps_")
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

    def read(self, name):
        with open(os.path.join(self.folder, name), encoding="utf-8") as f:
            return json.load(f)

    def test_empty_translation(self):
        self.assertEqual(translation.verify("fr", "Save the plan", "   "), ["empty"])

    def test_check_of_the_source_languages_reads_no_stored_texts(self):
        self.write("en.json", {"Save": "<b>broken</b>"})
        with mock.patch.object(translation, "sources", return_value=["Save"]):
            self.assertEqual(translation.check("en"), [])

    def test_new_without_glossary(self):
        self.write("fr.json", {"Save": "Enregistrer"})
        with mock.patch.object(translation, "sources", return_value=["Save"]), mock.patch("runtime.spawn") as spawn, \
                mock.patch.object(translation, "_run"):
            translation.launch("fr", new=True)
            spawn.assert_called_once()
            self.assertEqual(self.read("fr.json"), {"Save": "Enregistrer"})        # untouched until the job runs
            spawn.call_args[0][0](*spawn.call_args[0][1:])
        self.assertEqual(sorted(os.listdir(self.folder)), ["fr.json", "fr.json.alt"])
        self.assertEqual(self.read("fr.json"), {"Save": "Enregistrer"})       # in use until the new one is there

    def test_answer_that_is_no_object(self):
        self.write("fr.glossary.json", {"meal plan": "menu"})
        translation._state["fr"] = {"running": True}
        prompts = []

        def question(p):
            prompts.append(p)
            return ["Enregistrer"], "t"
        translation._run("fr", ["Save"], question)
        self.assertEqual(len(prompts), 1)
        self.assertEqual(self.read("fr.json"), {})
        self.assertEqual(translation._state["fr"], {"running": False, "done_packages": 1})


if __name__ == "__main__":
    unittest.main()
