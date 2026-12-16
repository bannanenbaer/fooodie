# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""New features start switched off on a new install; an install from before keeps what it had (0.9.3.3)."""
import os
import sqlite3
import unittest
from unittest import mock

import ai
import api
import db as db
import settings

OFF = {"search_recipes": False, "vote_remind": False, "thaw_remind": False, "shopping_check": False, "ai_images": "off"}


class Defaults(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.old = dict(settings.current)
        settings.current.clear()
        settings._unsaved.clear()
        self.saved = {}
        p = mock.patch("options.save", side_effect=lambda new: self.saved.update(new) or True)
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        settings.current.clear()
        settings.current.update(self.old)

    def load(self, stored):
        with mock.patch("options.read", return_value=dict(stored)):
            settings.load()

    def test_a_new_install_starts_with_them_off(self):
        self.load({})
        self.assertEqual({k: settings.value(k) for k in OFF}, OFF)
        import image_ai
        with mock.patch.dict(os.environ, {"AI_IMAGES": ""}):
            self.assertEqual(image_ai.away(), "off")                        # no AI images unless switched on
        self.assertEqual(self.saved, {"defaults_version": settings.DEFAULTS_VERSION})

    def test_an_install_from_before_keeps_what_it_had(self):
        self.load({"voters": ["Alex Example"], "vote_remind": False})       # this one was switched off by the admin
        self.assertEqual({k: settings.value(k) for k in OFF},
                         {"search_recipes": True, "vote_remind": False, "thaw_remind": True, "shopping_check": True, "ai_images": "auto"})
        self.assertNotIn("vote_remind", self.saved)                          # what the admin chose stays as it is

    def test_recipes_alone_count_as_before_and_it_runs_once(self):
        db.save_recipe({"title": "Pasta", "ingredients": ["Nudeln"], "steps": ["Kochen."]})
        self.load({})
        self.assertTrue(settings.value("search_recipes"))
        self.saved.clear()
        self.load({"defaults_version": settings.DEFAULTS_VERSION})          # the next start: nothing again
        self.assertEqual(self.saved, {})

    def test_a_mark_that_could_not_be_stored_goes_with_the_next_save(self):
        with mock.patch("options.save", return_value=False):
            self.load({})
        self.assertEqual(settings._unsaved, {"defaults_version": settings.DEFAULTS_VERSION})
        with mock.patch("options.save", side_effect=lambda new: self.saved.update(new) or True):
            settings.apply({"fish_friday": True})
        self.assertEqual(self.saved["defaults_version"], settings.DEFAULTS_VERSION)
        self.assertEqual(settings._unsaved, {})
        settings._unsaved.update({"vote_remind": True})
        with mock.patch("options.save", return_value=False):
            settings.apply({"vote_remind": False})                       # not stored either
        self.assertEqual(settings._unsaved["vote_remind"], False)          # the admin's choice waits, not the old default

    def test_no_database_is_a_new_install(self):
        with mock.patch("db.one", side_effect=sqlite3.OperationalError("no such table")):
            self.load({})
        self.assertFalse(settings.value("search_recipes"))

    def test_a_busy_database_decides_nothing_and_the_environment_wins(self):
        with mock.patch("db.one", side_effect=sqlite3.OperationalError("database is locked")):
            self.load({})
        self.assertEqual(self.saved, {})                                   # tried again at the next start
        with mock.patch("db.one", side_effect=sqlite3.DatabaseError("broken")):
            self.load({})
        self.assertEqual(self.saved, {})
        with mock.patch.dict(os.environ, {"AI_IMAGES": "off"}):
            self.load({"voters": ["Alex Example"]})
        self.assertNotIn("ai_images", self.saved)                          # set by the operator: stays off
        self.assertTrue(self.saved["search_recipes"])

    def test_ai_set_up_or_not(self):
        with mock.patch("providers.items", return_value=[]), mock.patch.dict(os.environ, {"AI_HA_ENTITY": ""}):
            self.assertFalse(ai.configured())
            self.assertIs(api.handle(api.Caller(), "GET", "/status", {}, {})[1]["ai"], False)
        with mock.patch("providers.items", return_value=[{"kind": "ollama"}]):
            self.assertTrue(ai.configured())
        with mock.patch("providers.items", return_value=[]), mock.patch.dict(os.environ, {"AI_HA_ENTITY": "ai_task.google"}):
            self.assertTrue(ai.configured())


if __name__ == "__main__":
    unittest.main()
