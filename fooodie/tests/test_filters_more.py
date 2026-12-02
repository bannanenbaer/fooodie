# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""filters: error paths when saving, deleting, moving and correcting by hand, odd AI answers, and the background loop."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")

import db  # noqa: E402
import filters  # noqa: E402


class Filters(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        p = mock.patch.object(filters, "trigger")
        p.start()
        self.addCleanup(p.stop)

    def test_errors(self):
        self.assertRaises(filters.Error, filters.save, {"id": 999, "name": "X", "description": "y"})
        self.assertRaises(filters.Error, filters.delete, 999)
        self.assertRaises(filters.Error, filters.move, 999, 1)
        self.assertRaises(filters.Error, filters.mapping_set, 1, 999, True)
        self.assertFalse(filters._rule_fits("unknown", {}, None))

    def test_back_to_ai_by_hand(self):
        fid = filters.save({"name": "Scharf", "description": "scharfe Gerichte"})
        rid = db.save_recipe({"title": "Chili", "ingredients": ["1 Chili"], "steps": ["x"]})
        filters.mapping_set(rid, fid, True)
        filters.mapping_set(rid, fid, None)                       # leave it to the AI again
        self.assertEqual(filters.tags_by(rid), {})

    def test_odd_ai_answers(self):
        fid = filters.save({"name": "Scharf", "description": "scharfe Gerichte"})
        rid = db.save_recipe({"title": "Chili", "ingredients": ["## Basis", "1 Chili"], "steps": ["x"]})
        f = db.one("SELECT * FROM filter WHERE id=?", fid)
        with mock.patch("ai.question_json", return_value=({"fits": [{"id": rid}, "kaputt", None]}, "t")):
            self.assertEqual(filters.ai_assign(f, [rid, 999]), 2)
        self.assertEqual(filters.tags_by(rid)[fid]["fits"], 1)

    def test_background_loop(self):
        with mock.patch("time.sleep"), mock.patch.object(filters, "once", side_effect=RuntimeError()), \
                mock.patch("traceback.print_exc"), mock.patch.object(filters._run, "wait", side_effect=SystemExit):
            self.assertRaises(SystemExit, filters.background)
        self.assertFalse(filters.works[0])


if __name__ == "__main__":
    unittest.main()
