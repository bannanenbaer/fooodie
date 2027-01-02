# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""A settings file that cannot be read is no new install: it stays as it is, the last good state applies, nothing is
saved, and nobody gets rights that were not given."""
import contextlib
import datetime as dt
import json
import os
import pathlib
import shutil
import sqlite3
import tempfile
import time
import unittest
from unittest import mock

import api
import assist
import db
import ha_users
import migrate
import options
import pantry
import plan
import preferences
import reminders
import runtime
import settings
from tests.test_card_startup import NODE
from tests.test_card_timer_sheet import go
from tests.test_http_api import OUTSIDER, Base

GOOD = {"voters": ["Quill"], "admins": ["Quill"], "only_listed_users": True, "defaults_version": 2}
BROKEN = ("", "{", "[]", '{"admins": "Quill"}', "[" * 100_000, "\udcff", "{}", '{"voters": [1]}',
          '{"voters": ["Quill"], "defaults_version": "x"}', '{"voters": ["Quill"], "only_listed_users": "x"}',
          '{"voters": ["Quill"], "ai_providers": [{"kind": []}]}')
ADMIN = api.Caller(sidebar_who="Quill", sidebar_id="q", admin=True)


class Files(unittest.TestCase):
    def setUp(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        self.path = pathlib.Path(folder, "settings.json")
        self.last = pathlib.Path(str(self.path) + ".last")
        before = dict(settings.current), dict(settings._unsaved)
        settings._unsaved.clear()
        for patch in (mock.patch.object(options, "PATH", str(self.path)),
                      mock.patch.object(settings, "OPTIONS", str(self.path) + ".old"),
                      mock.patch.dict(options._state, {"problem": None}),
                      mock.patch.object(settings, "LOOK_AGAIN", -1),
                      mock.patch.dict(settings._opening, {"problem": None}),
                      mock.patch.dict(os.environ, {"FOOODIE_SETTINGS": str(self.path), "SUPERVISOR_TOKEN": "",
                                                   "FOOODIE_VOTERS": "", "ADMINS": "", "FOOODIE_READ_ONLY": "",
                                                   "FOOODIE_ONLY_LISTED_USERS": "false"})):
            patch.start()
            self.addCleanup(patch.stop)
        self.addCleanup(lambda: (settings.current.clear(), settings.current.update(before[0]),
                                 settings._unsaved.clear(), settings._unsaved.update(before[1])))

    def broken(self, text="{", copy=True):
        """The app started with GOOD once; then the file was damaged and the app started again."""
        self.path.write_text(json.dumps(GOOD), encoding="utf-8")
        settings.export()
        if not copy:
            self.last.unlink()
            for name in ("FOOODIE_VOTERS", "ADMINS"):
                os.environ[name] = ""
        self.path.write_text(text, encoding="utf-8", errors="surrogateescape")
        settings.export()

    def call(self, path, d=None, who=ADMIN):
        return api.handle(who, "GET" if d is None else "POST", "/api" + path, {}, d or {})


class Damaged(Files):
    def test_the_last_good_state_applies_and_the_file_stays(self):
        for text in BROKEN:
            with self.subTest(text[:20]):
                self.broken(text)
                as_it_is = self.path.read_bytes()
                self.assertEqual((options.problem(), plan.admins(), plan.access("Mog")), ("copy", ["Quill"], "none"))
                self.assertEqual(settings._unsaved, {})                       # not taken for a new install
                for save in (lambda: settings.apply({"days": 3}), lambda: options.save({"days": 3})):
                    with self.assertRaises(options.Damaged):
                        save()
                self.assertEqual(self.path.read_bytes(), as_it_is)
                self.assertEqual(json.loads(self.last.read_text(encoding="utf-8")), GOOD)

    def test_a_file_that_is_gone_is_no_new_install(self):
        self.broken()
        self.path.unlink()
        settings.export()
        self.assertEqual((options.problem(), plan.admins()), ("copy", ["Quill"]))
        self.last.unlink()
        self.assertEqual((settings.problem(), options.read()), (None, {}))    # neither file: a new one

    def test_damaged_while_it_runs(self):
        self.path.write_text(json.dumps(GOOD), encoding="utf-8")
        settings.export()
        self.path.write_text("{", encoding="utf-8")
        status, answer = self.call("/settings", {"values": {"days": 3}})
        self.assertEqual((status, answer["error"]), (400, str(options.Damaged())))
        self.assertEqual((options.problem(), settings.current.get("days")), ("copy", None))
        self.path.write_text(json.dumps({**GOOD, "fish_friday": True}), encoding="utf-8")
        with self.assertRaises(options.Damaged):       # repaired, but its people and rights do not apply yet
            options.save({"days": 3})
        self.assertTrue(settings.apply({"days": 3})["saved"])
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), {**GOOD, "fish_friday": True, "days": 3})
        self.assertEqual(self.path.read_bytes(), self.last.read_bytes())
        self.path.write_text("{", encoding="utf-8")
        self.last.unlink()
        with self.assertRaises(options.Damaged):
            options.save({"days": 3})
        self.assertEqual(options.problem(), "nothing")

    def test_once_it_is_closed_nobody_is_reminded(self):
        """Damaged while it runs, without a copy: nothing is switched on any more, and nobody is entered."""
        db.reconnect(":memory:")
        self.path.write_text(json.dumps(GOOD), encoding="utf-8")
        settings.export()
        now = dt.datetime.combine(dt.date.today(), dt.time(19, 5))
        goulash = {"title": "Gulasch", "ingredients": ["800 g Rindfleisch"], "steps": ["Kochen."]}
        plan.suggest(plan.iso(now.date() + dt.timedelta(days=1)), db.save_recipe(goulash), "Quill")
        on = {"thaw_remind": True, "thaw_time": "19:00"}

        def reached():
            db.run("DELETE FROM reminded")
            sent = []
            reminders.check(now, lambda names, title, text, target: sent.append(names), list)
            return sent
        settings.current.update(on)
        self.assertEqual(reached(), [["Quill"]])
        self.path.write_text("{", encoding="utf-8")
        self.last.unlink()
        self.assertEqual(self.call("/settings", {"values": {"days": 3}})[0], 400)      # the first to find it damaged
        self.assertTrue(plan.locked())
        self.assertEqual(reached(), [])
        settings.current.update(on)                          # even if this setting were still known
        self.assertEqual(reached(), [[]])

    def test_without_a_copy_it_is_closed_for_everyone(self):
        self.broken(copy=False)
        self.assertEqual((options.problem(), settings._unsaved), ("nothing", {}))
        self.assertTrue(api._setup_done())
        self.assertEqual([plan.access(w) for w in ("Quill", "Mog", None)], ["none"] * 3)
        self.assertFalse(plan.is_admin("Quill"))
        with mock.patch.object(ha_users, "is_ha_admin", return_value=None):          # Home Assistant does not tell
            self.assertFalse(api.may_configure(api.Caller(sidebar_who="Quill", sidebar_id="q")))
        for path, d in (("/plan", None), ("/status", None), ("/setup", {"done": True}), ("/preferences", None),
                        ("/settings", {"values": {"admins": ["Mog"]}}), ("/settings/restore", {})):
            status, answer = self.call(path, d)
            self.assertEqual(status, 503, path)                                # not “no allergies”: no answer at all
            self.assertEqual((set(answer), answer["code"]), ({"error", "code"}, "locked"))
        self.assertEqual(self.call("/card.js")[0], 503)
        self.assertEqual(api.handle(ADMIN, "GET", "/card.js", {}, {})[0], 200)
        with self.assertRaises(options.Damaged):
            settings.restore()
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{")
        self.path.write_text(json.dumps(GOOD), encoding="utf-8")               # repaired: it opens without a restart
        self.assertEqual((plan.access("Quill"), options.problem()), ("full", None))

    def test_only_an_admin_restores(self):
        self.broken()
        status = self.call("/status")[1]
        self.assertEqual((status["settings_damaged"], status["setup"]), (True, False))
        self.assertTrue(self.call("/settings")[1]["damaged"])
        mog = api.Caller(sidebar_who="Mog", sidebar_id="m", admin=False)
        self.assertFalse(api.handle(mog, "GET", "/api/status", {}, {})[1]["settings_damaged"])
        self.assertEqual(self.call("/settings/restore", {}, mog)[0], 403)
        with mock.patch.object(options, "_write", side_effect=OSError("full")), \
                mock.patch.object(os, "chmod", wraps=os.chmod) as rights:
            self.assertEqual(self.call("/settings/restore", {})[0], 400)
        self.assertEqual(options.problem(), "copy")
        self.assertFalse(self.call("/settings/restore", {})[1]["damaged"])
        self.assertIn(0o600, [c.args[1] for c in rights.call_args_list])       # there may be keys in it
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), GOOD)
        aside = list(self.path.parent.glob("*.damaged-*"))
        self.assertEqual([p.read_text(encoding="utf-8") for p in aside], ["{"])
        self.assertTrue(settings.apply({"days": 3})["saved"])
        with mock.patch.object(options, "restore", side_effect=lambda: self.assertTrue(settings._apply_lock.locked())):
            settings.restore()                                                 # nobody saves meanwhile
        settings.restore()                                                     # nothing to do any more
        self.assertEqual(settings.current["days"], 3)

    def test_locked_voice_tells_nothing_and_changes_nothing(self):
        self.broken(copy=False)
        for intent in ("week", "shopping", "swap"):
            with self.subTest(intent):
                said = api.assist_answer({"intent": intent, "language": "en"}, ("household", None))["answer"]
                self.assertEqual(said, plan.locked())
        self.broken()
        said = api.assist_answer({"intent": "week", "language": "en"}, ("household", None))["answer"]
        self.assertNotIn("locked", said)

    def test_the_voice_automation_speaks_why(self):
        self.broken(copy=False)
        home = api.Caller(from_ha=True)
        said = [self.call("/assist", {"intent": "week", "language": code}, home) for code in ("en", "de")]
        self.assertEqual([status for status, _answer in said], [200, 200])
        self.assertIn("Fooodie is locked", said[0][1]["answer"])
        self.assertIn("Fooodie ist gesperrt", said[1][1]["answer"])
        self.assertEqual(self.call("/assist", None, home)[0], 503)

    def test_a_printer_works_when_the_damage_shows_only_now(self):
        self.path.write_text(json.dumps(GOOD), encoding="utf-8")
        settings.export()
        with mock.patch.object(settings, "apply", side_effect=options.Damaged()):
            api._printer_keep("ipp://printer")
        with mock.patch.object(settings, "apply", side_effect=ValueError("x")), self.assertRaises(ValueError):
            api._printer_keep("ipp://printer")

    def test_blank_names_are_nobody(self):
        for blank in ("", " ", ",", " , "):
            with self.subTest(blank):
                self.broken(json.dumps({"voters": [blank], "admins": [blank]}))
                self.assertEqual(options.problem(), "copy")
                self.assertEqual(json.loads(self.last.read_text(encoding="utf-8")), GOOD)
                settings.restore()
                self.assertEqual(plan.admins(), ["Quill"])

    def test_nothing_to_restore(self):
        self.broken()
        self.last.write_text("{", encoding="utf-8")
        with mock.patch.object(settings, "LOOK_AGAIN", 60):
            settings._looked["ts"] = time.monotonic()
            status, answer = self.call("/settings/restore", {})
        self.assertEqual((status, answer["error"]), (400, str(options.Damaged())))

    def test_the_copy_cannot_be_written(self):
        self.last.write_text(json.dumps({**GOOD, "admins": ["Quill", "Mog"]}), encoding="utf-8")
        with mock.patch.object(options, "_write", side_effect=OSError("full")), contextlib.redirect_stdout(None):
            options._keep(GOOD)
        self.assertFalse(self.last.exists())                                   # Mog is no admin any more

    def test_nobody_gets_in_while_it_opens_again(self):
        self.broken(copy=False)
        self.path.write_text(json.dumps({**GOOD, "voice_assistant": "on"}), encoding="utf-8")
        seen, started = [], []
        load = settings.load

        def loaded():
            load()
            seen.append((options.problem(), plan.access("Mog"), api._setup_done(), settings._apply_lock.locked()))
        with mock.patch.object(settings, "load", loaded), \
                mock.patch.object(runtime, "spawn", side_effect=lambda f, *a: started.append((f, a))):
            self.assertIsNone(settings.problem())
        self.assertEqual(seen, [(None, "none", True, True)])
        self.assertEqual(plan.access("Mog"), "none")
        self.assertEqual(started, [(assist.setup, (True, False))])             # its switch could not be read before

    def test_read_at_the_start_only_the_second_time(self):
        self.broken(copy=False)
        self.path.write_text(json.dumps(GOOD), encoding="utf-8")
        settings._start()
        self.assertEqual((options.problem(), settings._opening["problem"]), (None, "nothing"))
        self.assertEqual((plan.access("Quill"), plan.access("Mog")), ("full", "none"))

    def test_a_value_that_is_gone_goes_back_to_its_default(self):
        self.path.write_text(json.dumps({**GOOD, "read_only": ["Mog"], "pantry": True}), encoding="utf-8")
        settings.export()
        self.path.write_text(json.dumps(GOOD), encoding="utf-8")
        settings.export()
        self.assertEqual((plan.read_only(), runtime.get("FOOODIE_PANTRY")), ([], "false"))

    def test_the_state_from_before_0_7_1_does_not_come_back(self):
        old = self.path.parent / "einstellungen.json"
        old.write_text(json.dumps({"admins": ["Mog"]}), encoding="utf-8")
        self.last.write_text(json.dumps(GOOD), encoding="utf-8")
        migrate.files(str(self.path.parent))
        self.assertFalse(self.path.exists())
        self.path.write_text('{"waehler": ["Quill"]}', encoding="utf-8")       # old names are understood
        self.assertEqual(options.read()["voters"], ["Quill"])

    def test_empty_values_and_no_moment_without_settings(self):
        class Never(dict):
            def clear(self):
                raise AssertionError("a request meanwhile would see the defaults")
        with mock.patch.object(settings, "current", Never(days=3)):
            self.path.write_text(json.dumps({**GOOD, "defaults_version": None, "admins": None}), encoding="utf-8")
            settings.export()
            self.assertEqual((options.problem(), settings.current.get("days")), (None, None))
            self.assertEqual(settings.current["defaults_version"], settings.DEFAULTS_VERSION)

    def test_on_the_disk_before_it_takes_the_old_ones_place(self):
        steps = []
        with mock.patch.object(os, "fsync", side_effect=lambda fd: steps.append("disk")), \
                mock.patch.object(os, "replace", side_effect=lambda a, b: steps.append("place")):
            options._write(GOOD, str(self.path))
        self.assertEqual(steps, ["disk", "place"])

    def test_a_printer_is_not_remembered_meanwhile(self):
        self.broken()
        api._printer_keep("192.168.1.21")                                      # it prints all the same
        self.assertNotIn("printer", settings.current)


class Lost(Files):
    """Fooodie is in use, but nobody is entered any more, or no settings can be read: only an administrator of Home
    Assistant gets in."""
    MOG = api.Caller(sidebar_who="Mog", sidebar_id="m", admin=False)
    PEOPLE = {"voters": ["Quill"], "admins": ["Quill"]}

    def setUp(self):
        super().setUp()
        folder = tempfile.mkdtemp()
        self.db, before = os.path.join(folder, "fooodie.db"), db.PATH
        key = mock.patch.multiple(preferences, KEY_OLD=os.path.join(folder, "k"), KEY=os.path.join(folder, "k2"))
        key.start()
        db.reconnect(self.db)
        db.con()
        self.addCleanup(shutil.rmtree, folder, True)
        self.addCleanup(db.reconnect, before)
        self.addCleanup(key.stop)
        for patch in (mock.patch.dict(os.environ, {"FOOODIE_DB": self.db}),
                      mock.patch.object(ha_users, "people", return_value=["Mog", "Quill"]),
                      mock.patch.object(ha_users, "admins", return_value=["Quill"])):
            patch.start()
            self.addCleanup(patch.stop)

    def in_use(self):
        db.run("INSERT INTO recipes(title, status) VALUES('Stew', 'active')")

    def next_way(self, who):
        return self.call("/settings/anew", None, who)[1]["next"]

    def test_a_new_installation_stays_as_it_was(self):
        settings.export()
        db.run("INSERT INTO recipes(title, status) VALUES('Eating out', 'activity')")
        db.run("INSERT INTO remembered(who, name, value) VALUES('_system', 'setup', 'false')")
        self.assertEqual((settings.nobody(), plan.locked(), self.next_way(ADMIN)), (False, None, None))
        self.assertTrue(self.call("/settings", {"values": self.PEOPLE})[1]["saved"])
        self.assertNotIn("only_listed_users", settings.current)
        self.assertEqual(plan.access("Mog"), "read")

    def test_both_files_gone(self):
        self.in_use()
        settings.export()
        self.assertEqual([plan.access(w) for w in ("Quill", "Mog", None)], ["none"] * 3)
        for path, d in (("/plan", None), ("/status", None), ("/preferences", None), ("/settings/anew", {})):
            self.assertEqual(self.call(path, d)[1]["code"], "locked", path)
        said = api.assist_answer({"intent": "week", "language": "en"}, ("household", None))["answer"]
        self.assertEqual(said, plan.locked())
        self.assertEqual((self.next_way(ADMIN), self.next_way(self.MOG)), ("people", None))
        for path, d in (("/settings", None), ("/settings", {"values": {"admins": ["Mog"]}}), ("/setup", None)):
            self.assertEqual(self.call(path, d, self.MOG)[0], 503)
        self.assertEqual(self.call("/setup")[1]["close_again"], True)
        seen, put = [], settings._set_env

        def one(key, value):
            put(key, value)
            seen.append(plan.access("Mog"))
        with mock.patch.object(settings, "_set_env", side_effect=one):
            self.assertTrue(self.call("/settings", {"values": self.PEOPLE})[1]["saved"])
        self.assertEqual((plan.access("Quill"), set(seen)), ("full", {"none"}))      # nobody else, not for a moment
        self.assertEqual((self.call("/plan")[0], self.next_way(ADMIN)), (200, None))

    def test_whether_only_listed_people_may_see_it_is_the_admins_choice(self):
        self.in_use()
        settings.export()
        self.call("/settings", {"values": {"only_listed_users": False}})
        self.assertFalse(self.call("/setup")[1]["close_again"])
        self.call("/settings", {"values": self.PEOPLE})
        self.assertEqual(plan.access("Mog"), "read")

    def test_an_admin_who_entered_only_others_still_reaches_the_people(self):
        self.in_use()
        settings.export()
        self.call("/settings", {"values": {"voters": ["Mog"], "admins": ["Mog"]}})
        self.assertEqual((plan.locked(), plan.access("Quill"), self.next_way(ADMIN)), (None, "none", "people"))
        self.assertEqual([self.call(p)[0] for p in ("/setup", "/settings", "/plan", "/recipes", "/preferences")],
                         [200, 200, 403, 403, 403])
        unsure = api.Caller(sidebar_who="Quill", sidebar_id="q")
        with mock.patch.object(ha_users, "is_ha_admin", return_value=None):
            self.assertEqual((self.call("/setup", None, unsure)[0], self.next_way(unsure)), (403, None))
        nobody = api.Caller(sidebar_who="Vex", sidebar_id="v", admin=False)
        self.assertEqual(self.call("/settings", {"values": {"voters": ["Vex"]}}, nobody)[0], 403)
        self.call("/settings", {"values": {"voters": ["Mog", "Quill"]}})
        self.assertEqual((self.call("/plan")[0], self.next_way(ADMIN)), (200, None))

    def test_only_who_is_an_administrator_for_sure(self):
        self.in_use()
        settings.export()
        unknown = api.Caller(sidebar_who="Quill", sidebar_id="q")
        for says, way in ((True, "people"), (False, None), (None, None)):
            with mock.patch.object(ha_users, "is_ha_admin", return_value=says):
                self.assertEqual(self.next_way(unknown), way)
                self.assertEqual(self.call("/settings", None, unknown)[0], 200 if says else 503)
        for nameless in (api.Caller(), api.Caller(sidebar_who="Quill", admin=True),
                         api.Caller(sidebar_id="q", admin=True)):
            self.assertIsNone(self.next_way(nameless))
            self.assertEqual(self.call("/settings", None, nameless)[0], 503)
        self.broken(copy=False)
        os.environ["ADMINS"] = "Quill"                                        # its own list proves nothing
        with mock.patch.object(ha_users, "is_ha_admin", return_value=None):
            self.assertEqual(self.call("/settings/anew", {}, unknown)[0], 503)

    def test_set_up_anew(self):
        self.in_use()
        self.path.with_name("settings.json.damaged-20250101-000000").write_text("old key", encoding="utf-8")
        self.broken('{"voters": ["Quill"', copy=False)
        self.assertEqual((self.next_way(ADMIN), self.next_way(self.MOG)), ("anew", None))
        self.assertEqual(self.call("/settings/anew", {}, self.MOG)[0], 503)
        with mock.patch.object(options, "_write", side_effect=OSError("full")):
            self.assertEqual(self.call("/settings/anew", {})[0], 400)
        self.assertEqual(self.path.read_text(encoding="utf-8"), '{"voters": ["Quill"')            # nothing moved yet
        self.assertEqual(self.call("/settings/anew", {}), (200, {"next": "people"}))
        aside = list(self.path.parent.glob("*.damaged-*"))
        self.assertEqual([p.read_text(encoding="utf-8") for p in aside], ['{"voters": ["Quill"'])
        self.assertEqual((plan.access("Quill"), db.one("SELECT title FROM recipes")["title"]), ("none", "Stew"))
        self.call("/settings", {"values": self.PEOPLE})
        self.assertEqual((plan.access("Quill"), plan.access("Mog")), ("full", "none"))

    def test_only_the_copy_is_left_and_damaged(self):
        self.last.write_text("{", encoding="utf-8")
        settings.export()
        settings.anew()
        self.assertEqual((options.problem(), len(list(self.path.parent.glob("*.damaged-*")))), (None, 1))

    def test_not_anew_while_there_is_a_good_state(self):
        self.broken()
        self.assertEqual(self.call("/settings/anew", {})[0], 400)
        self.assertEqual(self.call("/settings/anew", {}, self.MOG)[0], 403)
        with mock.patch.object(ha_users, "is_ha_admin", return_value=None), \
                mock.patch.object(options, "anew") as done:                    # an admin only in the app's own list
            self.assertEqual(self.call("/settings/anew", {}, api.Caller(sidebar_who="Quill", sidebar_id="q"))[0], 400)
        done.assert_not_called()
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{")
        self.path.write_text(json.dumps(GOOD), encoding="utf-8")
        options.anew()                                                         # repaired meanwhile: nothing to do
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), GOOD)

    def test_an_older_file_that_cannot_be_removed(self):
        self.broken()
        self.path.with_name("settings.json.damaged-1").write_text("", encoding="utf-8")
        with mock.patch.object(os, "remove", side_effect=PermissionError("in use")):
            settings.restore()
        self.assertIsNone(options.problem())

    def test_old_people_do_not_come_back(self):
        old = {"voters": ["Mog"], "admins": ["Mog"]}
        pathlib.Path(settings.OPTIONS).write_text(json.dumps(old), encoding="utf-8")
        self.path.with_name("einstellungen.json").write_text(json.dumps(old), encoding="utf-8")
        self.path.with_name("fooodie.db").write_bytes(b"")
        self.in_use()
        with mock.patch.object(options, "_from_supervisor", return_value=old) as asked:
            migrate.files(str(self.path.parent))
            settings.export()
        asked.assert_not_called()
        self.assertEqual((settings.current.get("voters"), plan.admins(), settings.nobody()), (None, [], True))

    def test_the_update_from_a_very_old_version(self):
        """0.7.0 and older: essen.db and, if anything was changed in Fooodie itself, einstellungen.json."""
        for name in ("options", "einstellungen.json"):
            with self.subTest(name):
                folder = pathlib.Path(tempfile.mkdtemp())
                self.addCleanup(shutil.rmtree, folder, True)
                with contextlib.closing(sqlite3.connect(self.db)) as c:
                    c.execute("DELETE FROM recipes")
                    c.execute("INSERT INTO recipes(title, status) VALUES('Stew', 'active')")
                    c.commit()
                    with contextlib.closing(sqlite3.connect(folder / "essen.db")) as old:
                        c.backup(old)
                people = {"waehler": ["Quill"], "admins": ["Quill"]}
                if name != "options":
                    (folder / name).write_text(json.dumps(people), encoding="utf-8")
                path, marker = folder / "settings.json", folder / "settings.json.updating"
                with mock.patch.object(options, "PATH", str(path)), \
                        mock.patch.dict(os.environ, {"FOOODIE_DB": str(folder / "fooodie.db")}):
                    migrate.files(str(folder))
                    if name == "options":                 # the Supervisor does not answer: the next start tries again
                        with mock.patch.object(options, "_from_supervisor", return_value=None):
                            self.assertEqual(options.read("missing"), {})
                        self.assertTrue(marker.exists())
                        migrate.files(str(folder))
                    with mock.patch.object(options, "_from_supervisor", return_value=people):
                        self.assertEqual(options.read("missing")["voters"], ["Quill"])
                    self.assertTrue(path.exists())
                    self.assertFalse(marker.exists())

    def test_the_update_goes_on_after_it_was_cut_off(self):
        folder = self.path.parent
        (folder / "essen.db").write_bytes(b"")
        (folder / "einstellungen.json").write_text(json.dumps(GOOD), encoding="utf-8")

        def half(_from, to):
            pathlib.Path(to).write_text("{", encoding="utf-8")
            raise OSError("full")
        with mock.patch.object(shutil, "copy2", side_effect=half), self.assertRaises(OSError):
            migrate.files(str(folder))
        migrate.files(str(folder))
        self.assertEqual(options.read()["voters"], ["Quill"])

    def test_saving_before_the_supervisor_answered_loses_nothing(self):
        self.in_use()
        self.path.with_name("settings.json.updating").write_text("", encoding="utf-8")
        for says, saved in ((None, False), ({"voters": ["Quill"], "days": 5}, True)):
            with mock.patch.object(options, "_from_supervisor", return_value=says):
                self.assertEqual((options.save({"days": 3}), self.path.exists()), (saved, saved))
        self.assertEqual(options.read(), {"voters": ["Quill"], "days": 3})

    def test_everything_of_the_household_is_data_too(self):
        pantry.setup()
        needed = {"suggestions": "(date, recipe_id) VALUES('2026-01-01', 1)", "stock": "(ingredient) VALUES('flour')",
                  "courses": "(date, kind) VALUES('2026-01-01', 'side')",
                  "comments": "(recipe_id, text) VALUES(1, 'x')"}
        db.run("INSERT INTO api_keys(name) VALUES('a key alone locks no new installation')")
        tables = ("preferences", "suggestions", "plans", "polls", "courses", "home_days", "comments", "pantry", "stock",
                  "min_stock", "imports")
        self.assertEqual(set(options.HOUSEHOLD), set(tables))
        for table in tables:
            with self.subTest(table):
                self.assertFalse(options.in_use(self.db))
                db.run("INSERT INTO %s %s" % (table, needed.get(table, "DEFAULT VALUES")))
                self.assertTrue(options.in_use(self.db))
                db.run("DELETE FROM " + table)

    def test_what_comes_with_the_first_save_applies_at_once(self):
        self.in_use()
        self.path.with_name("settings.json.updating").write_text("", encoding="utf-8")
        with mock.patch.object(options, "_from_supervisor", return_value=None):
            settings.export()
        with mock.patch.object(options, "_from_supervisor", return_value={"admins": ["Quill"], "days": 5}):
            self.assertTrue(settings.apply({"voters": ["Quill"]})["saved"])
        self.assertEqual((settings.current["days"], plan.admins(), plan.voters()), (5, ["Quill"], ["Quill"]))

    def test_a_database_that_cannot_be_read_counts_as_in_use(self):
        broken = self.path.with_name("broken.db")
        broken.write_text("no database at all, but something is there " * 40, encoding="utf-8")
        self.assertTrue(options.in_use(str(broken)))
        self.assertFalse(options.in_use(str(broken) + ".missing"))
        self.assertFalse(options.in_use(self.db))
        db.run("INSERT INTO remembered(who, name, value) VALUES('_system', 'setup', 'true')")
        self.assertTrue(options.in_use(self.db))

    def test_allergies_apply_again_for_the_same_person(self):
        self.in_use()
        settings.export()
        self.call("/settings", {"values": {"voters": ["Quill", "Mog"], "admins": ["Quill"]}})
        preferences.enter("Quill", "allergy", "peanuts")
        preferences.enter("Mog", "allergy", "milk")
        preferences.enter("Someone", "dislike", "olives")
        before = preferences.planning_entries()
        self.broken(copy=False)
        self.call("/settings/anew", {})
        self.assertEqual(self.call("/setup")[1]["allergies_unlisted"], ["Mog", "Quill"])
        self.call("/settings", {"values": self.PEOPLE})
        self.assertEqual(plan.allergy_entries(), before)
        self.assertEqual([e["value"] for e in preferences.owned("Quill")], ["peanuts"])
        warned = preferences.hits({"ingredients": ["100 g peanuts"], "steps": []}, plan.allergy_entries())
        self.assertIn("Quill", warned["allergy"])
        self.assertEqual(self.call("/settings")[1]["allergies_unlisted"], ["Mog"])     # the name, not what it is
        saved = self.call("/settings", {"values": {"voters": ["Quill", "Mog"]}})[1]
        self.assertEqual(saved["allergies_unlisted"], [])                              # after a change at once
        self.assertNotIn("allergies_unlisted", self.call("/settings", {"values": {"days": 7}})[1])


class Http(Base):
    def test_the_sidebar_says_what_is_wrong(self):
        with mock.patch.dict(options._state, {"problem": "nothing"}), \
                mock.patch.dict(settings._looked, {"ts": time.monotonic()}):
            for body in (None, {"x": 1}):
                code, r = self.ingress(OUTSIDER, "/api/vote", body, admin=False)
                self.assertEqual((code, r["code"]), (503, "locked"))           # not “no access – ask an admin”

    def test_too_large_while_locked_says_locked(self):
        # the card takes its saved plans away when it hears that; announced only, the body is refused unread
        announced = {"method": "POST", "headers": {"Content-Type": "application/json",
                                                   "Content-Length": str(self.server.SMALL_BODY + 1)}}
        for problem, expected in (("nothing", (503, "locked")), (None, (413, None))):
            with self.subTest(problem), mock.patch.dict(options._state, {"problem": problem}), \
                    mock.patch.dict(settings._looked, {"ts": time.monotonic()}):
                code, r = self.ingress(OUTSIDER, "/api/import", admin=False, **announced)
                self.assertEqual((code, r.get("code")), expected)

    def test_an_admin_who_is_not_entered_saves_the_people(self):
        with mock.patch.dict(os.environ, {"FOOODIE_ONLY_LISTED_USERS": "true"}), \
                mock.patch.object(settings, "apply", return_value={"ok": True}) as saved:
            values = {"values": {"days": 7}}
            self.assertEqual(self.ingress(OUTSIDER, "/api/settings", values, admin=False)[0], 403)
            saved.assert_not_called()
            self.assertEqual(self.ingress(OUTSIDER, "/api/settings", values), (200, {"ok": True}))
            self.assertEqual(self.ingress(OUTSIDER, "/api/vote", {"x": 1})[0], 403)

    def test_shut_out_the_texts_can_be_read(self):
        with mock.patch.dict(os.environ, {"FOOODIE_ONLY_LISTED_USERS": "true"}):
            got = [self.ingress(OUTSIDER, path, body, admin=False)[0] for path, body in (
                ("/api/language/fr", None), ("/api/languages", None), ("/api/plan", None),
                ("/api/language/fr", {"x": 1}))]
        self.assertEqual(got, [200, 200, 403, 403])


@unittest.skipUnless(NODE, "node not installed")
class Card(unittest.TestCase):
    def test_the_dialog_offers_the_last_good_state(self):
        r = go(r"""
const out = [];
for (const works of [false, true]) {
  const f = Object.assign(el("div", "f-content"), { closest: () => null });
  const asked = [], said = []; top.replaceChildren(f);
  const c = timers({ _window: () => f, _status: {}, _to() { said.push("closed"); }, _load() { said.push("loaded"); },
    _message(m) { said.push(m); }, _run: async (g) => { const r = await g(); return works ? r : null; },
    _api: async (path, d) => { asked.push([path, !!d]); return { damaged: true, values: {}, fields: [] }; } });
  await c._f_settings();
  const buttons = f.querySelectorAll("button"); await buttons[0].act();
  out.push([buttons.map((b) => b.textContent), f.querySelectorAll("input").length, asked, said]);
}
console.log(JSON.stringify(out));
""")
        asked = [["settings", False], ["settings/restore", True]]
        self.assertEqual(r, [[["Bring back the last good state"], 0, asked, []],
                             [["Bring back the last good state"], 0, asked,
                              ["closed", "loaded", "The settings are back."]]])

    def test_locked_the_card_says_so_instead_of_a_saved_plan(self):
        r = go(self.EVENTS + r"""
const out = [];
for (const code of ["locked", undefined]) {
  const k = el("div", "card"); top.replaceChildren(k); k.style = {}; let answer = null;
  const keys = ["s7:x:de", "s14:x:de", "scooking:1", "scookend", "other7:x"];
  for (const x of keys) localStorage.setItem("fooodie_snapshot:Ann:" + x, JSON.stringify({ at: Date.now() }));
  const c = timers({ _c: { size: "large" }, _plan: { hints: [], days: [], plans: [] }, _status: {},
    _h: { user: { name: "Ann" } },
    _days: () => 7, _snapKey: () => "fooodie_snapshot:Ann:s7:x:de", _snapSource: () => "fooodie_snapshot:Ann:s",
    _deviceConfirm: async () => {}, _loadSoon() {},
    _searchSoon() {}, _header: () => el("div"), _tsBar() { throw new Error("the plan is drawn"); },
    _apiAsk: async () => { if (answer) return answer; throw Object.assign(new Error("It is locked."),
      { status: 503, code }); } });
  c.shadowRoot.querySelector = () => k;
  delete c._load;                              // (the helper replaces it)
  try { await c._load(); } catch (e) { out.push(e.message); continue; }
  out.push([k.all().map((e) => e.textContent).join(""),
    keys.filter((x) => localStorage.getItem("fooodie_snapshot:Ann:" + x))]);
  await new Promise((ok) => setTimeout(ok, 5));
  answer = { days: [] }; c._render = () => {}; c._trLoad = async () => { throw new Error("far enough"); };
  await c._load(); out.push([c._locked, !!c._plan]);
  if (out.length > 2) continue;
  // the sidebar: the plan is gone before the answer, the button there after it and while it is asked again
  const seen = []; c._c.direct = true; c._plan = {}; c._trLoad = async () => {};
  c._render = () => seen.push([!!c._plan, c._next]);
  c._apiAsk = async (path) => { if (path === "settings/anew") return { next: "people" };
    throw Object.assign(new Error("It is locked."), { status: 503, code }); };
  c._next = null; await c._load(); await c._load(); out.push(seen);
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [["🔒It is locked.", ["scooking:1", "scookend", "other7:x"]], [False, True],
          [[False, None], [False, "people"], [False, "people"], [False, "people"]], "the plan is drawn"])

    EVENTS = r"""
const events = new EventTarget();
for (const f of ["addEventListener", "removeEventListener", "dispatchEvent"]) globalThis[f] = events[f].bind(events);
"""
    LOADS = EVENTS + r"""
const src = "fooodie_snapshot:Ann:s", at7 = src + "7:x:de";
const locked = () => Object.assign(new Error("It is locked."), { status: 503, code: "locked" });
const tick = () => new Promise((ok) => setTimeout(ok, 0));
const kept = () => !!localStorage.getItem(at7);
const make = (api) => { const c = timers({ _status: {}, _h: { user: { name: "Ann" } }, _days: () => 7,
  _snapKey: () => at7, _snapSource: () => src, _deviceConfirm: async () => {}, _loadSoon() {}, _searchSoon() {},
  _render() {}, classList: { toggle() {} }, _trLoad: async () => {},
  _welcomeCheck: async () => {}, _newsCheck() {}, _tapCheck() {}, _votesCheck() {}, _apiAsk: api });
  delete c._load; return c; };
"""

    def test_a_lock_heard_after_another_request_failed(self):
        r = go(self.LOADS + r"""
const out = [];
for (const late of ["status", "stock"]) {
  let answer; const slow = new Promise((ok, no) => { answer = no; });
  const c = make(async (p) => { if (p === late) return slow;
    if (p.startsWith("plan")) throw new Error("offline"); return {}; });
  localStorage.setItem(at7, JSON.stringify({ at: Date.now() })); c._snapTried = true; c._plan = { days: [] };
  await c._load(); out.push([kept(), !!c._plan, c._locked]);         // a plain failure: the offline plan stays
  answer(locked()); await tick(); await tick();
  out.push([kept(), !!c._plan, c._locked, c._error]);
}
console.log(JSON.stringify(out));
""")
        offline, shut = [True, True, False], [False, False, True, "It is locked."]
        self.assertEqual(r, [offline, shut, offline, shut])

    def test_a_lock_heard_before_another_request_fails(self):
        r = go(self.LOADS + r"""
const c = make(async (p) => { if (p === "stock") throw locked(); await tick(); throw new Error("offline"); });
c._snapTried = true; c._plan = { days: [] }; await c._load();
const shut = [!!c._plan, c._locked, c._error];
c._noAccess = true; c._next = "people"; c._api = async () => ({ days: [] });
await new Promise((ok) => setTimeout(ok, 5)); await c._load();
console.log(JSON.stringify([shut, [!!c._plan, c._locked, c._noAccess, c._next]]));
""")
        self.assertEqual(r, [[False, True, "It is locked."], [True, False, False, None]])

    def test_a_load_from_before_the_lock_saves_nothing_after_it(self):
        r = go(self.LOADS + r"""
let release; const gate = new Promise((ok) => { release = ok; });
const b = make(async (p) => { await gate; return p === "status" ? {} : { days: [] }; });
const a = make(async () => { throw locked(); });
const first = b._load(); await tick();
await a._load(); release(); await first;
const old = [kept(), !!b._plan, !!b._loadAgain];
localStorage.setItem(at7, JSON.stringify({ at: Date.now(), began: Date.now() - 1000, state: '[{"days":[]},{},null]' }));
const shown = b._snapshot(at7);     // written back by another tab
await new Promise((ok) => setTimeout(ok, 5)); await b._load();
console.log(JSON.stringify([old, shown, [kept(), !!b._plan], fooodieRefusals(src), fooodieRefusedAt(src)]));
""")
        self.assertEqual(r, [[False, False, True], None, [True, True], 0, 0])   # (cooking asks for refusals only)

    def test_a_saved_plan_on_another_card_goes_with_the_lock(self):
        r = go(self.LOADS + r"""
globalThis.document = { hidden: true };
const c = make(async () => ({}));
Object.assign(c, { _fromSnap: true, _snapRefusals: 0, _plan: { days: [] }, shadowRoot: null });
c.connectedCallback(); clearInterval(c._clock); clearInterval(c._tlook);
c._snapLocked("elsewhere"); const other = !!c._plan;
c._snapLocked(src); const gone = c._plan; c.disconnectedCallback(); clearTimeout(c._goneTimer);
Object.assign(c, { _fromSnap: Date.now() + 1000, _snapRefusals: 0, _plan: { days: [] } });   // locked meanwhile
c.connectedCallback(); clearInterval(c._clock); clearInterval(c._tlook);
console.log(JSON.stringify([other, gone, c._plan])); c.disconnectedCallback(); clearTimeout(c._goneTimer);
""")
        self.assertEqual(r, [True, None, None])

    def test_shut_out_an_admin_gets_the_way_in(self):
        r = go(r"""
const out = [];
for (const next of ["people", null]) {
  const k = el("div", "card"); top.replaceChildren(k); k.style = {}; const shown = [];
  const c = timers({ _c: { size: "large", direct: true }, _header: () => el("div"), _show(x) { shown.push(x); },
    _api: async () => ({ next }) });
  c.shadowRoot.querySelector = () => k;
  await c._loadFailed(Object.assign(new Error("No access."), { status: 403, code: "no_access" }));
  for (const b of k.querySelectorAll("button")) { out.push(b.textContent); b.act(); }
  out.push(shown);
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, ["Enter the people", ["setup"], []])

    def test_a_dialog_closed_meanwhile_opens_and_closes_nothing(self):
        r = go(r"""
const out = [];
for (const open of ["_f_anew", "_f_settings"]) {
  const f = Object.assign(el("div"), { closest: () => null }), did = []; top.replaceChildren(f);
  const c = timers({ _window: () => f, _status: {}, _to() { did.push("closed"); }, _load() { did.push("loaded"); },
    _show(x) { did.push(x); }, _message() {},
    _api: async (p, d) => { if (d) top.replaceChildren(el("div")); return { damaged: true }; } });
  await c[open](); const b = f.querySelectorAll("button"); await b[b.length - 1].act(); out.push(did);
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [["loaded"], ["loaded"]])

    def test_the_hint_follows_a_saved_change_of_the_people(self):
        r = go(r"""
const c = timers({ _unlisted: null }), seen = [];
c._run = async (g) => g();
c._api = async (p, d) => ({ values: {}, saved: true, ...(d.values.voters ? { allergies_unlisted: ["Old"] } : {}) });
const mem = c._settSaver({}, null);
mem("voters", ["Ann"]); await mem.now();                             // nobody shows it
const e = { allergies_unlisted: ["Ann"] }, hint = c._unlistedHint(e);
const see = () => seen.push(hint.children.map((x) => x.textContent.match(/here: (.*?)\./)[1]));
see(); mem("voters", ["Ann"]); await mem.now(); see(); mem("days", 3); await mem.now(); see();
c._unlisted([]); see(); seen.push(e.allergies_unlisted, c._unlistedHint({}).children.length);
console.log(JSON.stringify(seen));
""")
        self.assertEqual(r, [["Ann"], ["Old"], ["Old"], [], [], 0])

    def test_a_lock_heard_by_any_request_takes_the_plan_away(self):
        r = go(self.LOADS + r"""
globalThis.document = { hidden: true };
let shut = false; const asked = [];
const fresh = () => { const c = make(async (p) => { asked.push(p); if (shut) throw locked(); return { days: [] }; });
  c.shadowRoot = null; c.connectedCallback(); clearInterval(c._clock); clearInterval(c._tlook); return c; };
const a = fresh(), b = fresh();
await a._load(); await b._load(); await tick();
const out = [[!!a._plan, !!b._plan, kept()]];
shut = true; asked.length = 0;
const said = await a._api("recipe/1").catch((e) => e.code);
for (let n = 0; n < 5; n++) await tick();
out.push([said, a._plan, b._plan, a._locked, b._locked, kept()]);
const plans = asked.filter((p) => p.startsWith("plan")).length;       // each card asked once more, no circle
asked.length = 0; await a._api("recipe/1").catch(() => {});
for (let n = 0; n < 5; n++) await tick();
out.push([plans, asked]);
for (const c of [a, b]) { c.disconnectedCallback(); clearTimeout(c._goneTimer); }
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [[True, True, True], ["locked", None, None, True, True, False], [2, ["recipe/1"]]])

    def test_a_late_lock_takes_a_newer_plan_away_until_fooodie_answers(self):
        r = go(self.LOADS + r"""
globalThis.document = { hidden: true };
const out = [];
for (const [asked, offline] of [["recipe/1", false], ["recipe/1", true], ["status", false], ["status", true]]) {
  let answer, away = asked === "status"; let slow = new Promise((ok, no) => { answer = no; });
  const c = make(async (p) => { if (p === asked && slow) { const first = slow; slow = null; return first; }
    if (away) throw new Error("offline"); return { days: [] }; });
  c.shadowRoot = null; c.connectedCallback(); clearInterval(c._clock); clearInterval(c._tlook);
  const late = asked === "status" ? c._load() : c._api(asked).catch((e) => e.code);      // (a load that fails first)
  if (asked === "status") { await late; away = false; }
  await new Promise((ok) => setTimeout(ok, 5)); await c._load(); const newer = !!c._plan;
  const drawn = []; c._render = () => drawn.push([c._plan, c._locked]);
  away = offline; answer(locked());
  await new Promise((ok) => setTimeout(ok, 5)); await c._load();
  const gone = [drawn[0][0], drawn.some((x) => x[1])];   // away at once, never called locked: the newer load counts
  out.push([newer, gone, !!c._plan, kept(), c._error]); c.disconnectedCallback(); clearTimeout(c._goneTimer);
}
console.log(JSON.stringify(out));
""")
        gone = [None, False]
        self.assertEqual(r, [[True, gone, True, True, None], [True, gone, False, False, "offline"]] * 2)

    def test_a_lock_takes_the_plan_away_also_when_the_next_load_fails(self):
        r = go(self.LOADS + r"""
globalThis.document = { hidden: true };
const beats = (c) => { clearInterval(c._clock); clearInterval(c._tlook); clearTimeout(c._goneTimer); };
const fresh = async () => { const c = make(async () => ({ days: [] })); c.shadowRoot = null; c.connectedCallback();
  beats(c); await c._load(); return c; };
const offline = async () => { throw new Error("offline"); }, out = [];
const a = await fresh();                             // heard by a recipe, then the network is gone
a._apiAsk = async (p) => { if (p === "recipe/1") throw locked(); return offline(); };
await a._api("recipe/1").catch(() => {}); await tick(); await tick(); out.push([a._plan, a._error]);
a._apiAsk = async () => ({ days: [] }); await new Promise((ok) => setTimeout(ok, 5)); await a._load();
let drawn = 0; a._render = () => { drawn += a._plan ? 1 : 0; };                         // over before it asks again:
const real = a._load; a._load = () => {}; a._snapLocked(src); a._load = real;           // the same plan is drawn again
await new Promise((ok) => setTimeout(ok, 5)); await a._load(); out.push([!!a._plan, drawn]);
const b = await fresh(); b._apiAsk = () => new Promise((ok, no) => { (b.fails = b.fails || []).push(no); });
const load = b._load(); await tick(); b._snapLocked(src); const during = b._plan;       // heard while it loads
for (const no of b.fails) no(new Error("offline")); await load; out.push([during, b._plan, b._error]);
b._apiAsk = offline; a._apiAsk = offline; await new Promise((ok) => setTimeout(ok, 5));
const away = await fresh(), same = await fresh();    // put back after a lock heard elsewhere, and without one
same.disconnectedCallback(); same.connectedCallback(); beats(same); out.push(!!same._plan);
away.disconnectedCallback(); beats(away); away._apiAsk = offline; a._snapLocked(src); const still = !!away._plan;
away.connectedCallback(); beats(away); out.push([still, away._plan]);
for (const c of [a, b, away, same]) { c.disconnectedCallback(); beats(c); }
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [[None, "offline"], [True, 1], [None, None, "offline"], True, [True, None]])

    def test_the_lock_is_said_in_the_language_of_a_first_visit(self):
        for code in ("locked", "no_access"):
            with self.subTest(code):
                r = go(self.LOADS + "const code = %s;" % json.dumps(code) + r"""
const asked = []; let c;
c = make(async (p) => { asked.push(p.split("?")[0]); if (p === "language/fr") return { texts: { Cancel: "Annuler" } };
  throw Object.assign(new Error(fooodieLocale()), { status: code === "locked" ? 503 : 403, code }); });
delete c._trLoad; delete c._loadSoon; c._h.language = "fr"; c._status = null;
await c._load(); for (let n = 0; n < 9; n++) await tick();
const first = [c._locked || c._noAccess, c._error, T("Cancel"), asked.filter((p) => p === "language/fr").length];
await c._load(); await tick();
const times = (what) => asked.filter((p) => p === what).length;
console.log(JSON.stringify([first, times("language/fr"), times("plan")]));
""")
                # said again in French once, then as every load
                self.assertEqual(r, [[True, "fr", "Annuler", 1], 1, 3])

    def test_locked_is_no_restart_of_the_app(self):
        r = go(self.EVENTS + r"""
const out = [];
for (const code of ["locked", undefined]) {
  let asked = 0;
  const c = timers({ _ingressBase: async () => "/x/",
    _fetchApi: async () => { asked++; throw Object.assign(new Error("no"), { status: 503, code }); } });
  setTimeout = (f) => f();
  try { await c._api("plan"); } catch (e) { out.push([asked, e.code || ""]); }
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r[0], [1, "locked"])
        self.assertGreater(r[1][0], 1)                                       # the app restarts: asked again

    def test_an_open_dialog_says_locked_and_no_programming_error(self):
        r = go(r"""
const out = [];
for (const _locked of [true, false]) {
  const c = timers({ _locked, _error: "It is locked.", _viewAsked() {}, _message: (m) => out.push(m),
    _f_move() { throw new Error("raw"); } });
  c.shadowRoot.querySelector = () => null;
  await c._show("move");
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, ["It is locked.", "raw"])

    def test_the_way_out_for_an_admin(self):
        r = go(r"""
const out = [];
for (const next of ["anew", "people", null]) {
  const k = el("div", "card"); top.replaceChildren(k); k.style = {}; const shown = [];
  const c = timers({ _c: { size: "large", direct: true }, _error: "It is locked.", _locked: true,
    _header: () => el("div"), _show(x) { shown.push(x); }, _api: async () => ({ next }) });
  c.shadowRoot.querySelector = () => k;
  c._next = await c._wayOut(); c._render();
  for (const b of k.querySelectorAll("button")) { out.push(b.textContent); b.act(); }
  out.push(shown);
}
const c = timers({ _api: async () => { throw new Error("no"); } });
out.push(await c._wayOut());
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, ["Set up the settings anew", ["anew"], "Enter the people", ["setup"], [], None])

    def test_set_up_anew_only_after_the_question(self):
        r = go(r"""
const out = [];
for (const works of [true, false]) {
  const f = el("div"), did = []; top.replaceChildren(f);
  const c = timers({ _window: () => f, _to() { did.push("closed"); }, _load() { did.push("loaded"); },
    _show(x) { did.push(x); }, _run: async (g) => { const r = await g(); return works ? r : null; },
    _api: async (path, d) => { did.push([path, !!d]); return {}; } });
  await c._f_anew(); out.push([...did]);
  const [cancel, go_on] = f.querySelectorAll("button"); await go_on.act(); out.push([...did]);
  did.length = 0; await cancel.act(); out.push(did);
}
console.log(JSON.stringify(out));
""")
        asked = ["settings/anew", True]
        self.assertEqual(r, [[], [asked, "loaded", "setup"], ["closed"], [], [asked], ["closed"]])

    def test_the_people_step(self):
        r = go(r"""
globalThis.document = { createTextNode: (x) => el("span", "", x) };
const out = [];
const info = { people: ["Ann", "Bo"], admins_ha: ["Ann"], allergies_unlisted: ["Ann", "Old"] };
for (const nobody of [true, false]) {
  const z = el("div"), saved = []; top.replaceChildren(z);
  timers({})._setupPeople(z, {}, { ...info, nobody }, (k, v) => saved.push([k, v]));
  const hint = () => (z.querySelector(".warning") || {}).textContent || "";
  out.push([[...saved], hint().includes("Ann, Old")]);
  const ann = z.querySelectorAll("input")[0]; saved.length = 0;
  ann.checked = true; ann.on.change();
  out.push([saved, hint().includes("Ann"), hint().includes("Old")]);
}
for (const at of [{ _locked: true }, { _noAccess: true }, {}]) {
  const did = [], mem = Object.assign((k) => did.push(k), { now: async () => did.push("saved") });
  const z = el("div"), c = timers({ ...at, _load() { did.push("loaded"); } });
  c._setupPeople(z, { voters: ["Ann"] }, info, mem);
  await null; await null; out.push(did);
  c._unlisted(["Ann", "New"]); out.push(z.querySelector(".warning").textContent.includes("here: New."));
}
console.log(JSON.stringify(out));
""")
        both, ann, admin = ["voters", ["Ann", "Bo"]], ["voters", ["Ann"]], ["admins", ["Ann"]]
        self.assertEqual(r, [[[], True], [[ann, admin], False, True],          # lost: nobody is ticked beforehand
                             [[both, admin], False], [[both, admin], False, True],
                             *[["voters", "admins", "saved", "loaded"], True] * 2, ["voters", "admins"], True])

    def test_the_notice_on_the_card(self):
        r = go(r"""
const out = [];
for (const settings_damaged of [true, false]) {
  const k = el("div", "card"); top.replaceChildren(k); const shown = [];
  k.style = {}; const stop = new Error("enough");
  const c = timers({ _c: { size: "large" }, _status: { settings_damaged }, _plan: { hints: [], days: [], plans: [] },
    _header: () => el("div"), _tsBar() { throw stop; }, _show(x) { shown.push(x); } });
  c.shadowRoot.querySelector = () => k;
  try { c._render(); } catch (e) { if (e !== stop) throw e; }
  const b = k.querySelector(".banner"); if (b) b.querySelector("button").act();
  out.push([!!b, shown]);
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [[True, ["settings"]], [False, []]])


if __name__ == "__main__":
    unittest.main()
