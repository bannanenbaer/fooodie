# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Codex, 21.12.2026, finding 1): allergies that cannot be read must fail safe – rather plan nothing
than a dish someone must not eat. The plan shows a general hint (no names); a dislike that cannot be read is only left
out; once the entries can be read again, planning works as before."""
import os
import random
import unittest
import tempfile
from unittest import mock

import db
import plan
import preferences
from tests import test_card_startup as card_test
from tests.test_plan_more import A, B, Base


class AllergiesFailSafe(Base):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        k = mock.patch.object(preferences, "KEY", os.path.join(folder.name, "v.key"))
        k.start()
        self.addCleanup(k.stop)
        preferences.enter(A, "allergy", "Linsen")                     # Dal holds lentils: never on the plan
        self.rnd = random.Random(1)

    def planned(self):
        return db.one("SELECT COUNT(*) n FROM suggestions")["n"]

    def test_a_store_that_cannot_be_read_plans_nothing(self):
        with mock.patch("preferences.planning_entries", side_effect=OSError("key not readable")):
            with self.assertRaises(plan.Error):
                plan.ai_plan(A, days=2, rnd=self.rnd, do_search=False)
            self.assertEqual(self.planned(), 0)                       # stopped before anything was written
            hint = plan.overview(days=1, who=A)["hints"][0]
        self.assertEqual((hint["kind"], hint["days"]), ("allergy", []))
        self.assertIn("Allerg", hint["text"])
        self.assertNotIn(A, hint["text"])                             # no names in the warning

    def test_one_allergy_entry_that_cannot_be_read_plans_nothing(self):
        db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,?,?,?)", B, "allergy", "broken", 1.0)
        with mock.patch("builtins.print"), self.assertRaises(plan.Error):
            plan.ai_plan(A, days=2, rnd=self.rnd, do_search=False)
        self.assertEqual(self.planned(), 0)
        # read again once it is entered anew: planned as before, the lentils left out
        db.run("DELETE FROM preferences WHERE value='broken'")
        info = plan.ai_plan(A, days=1, rnd=self.rnd, do_search=False)
        self.assertTrue(info["days"])
        self.assertNotIn(self.dal, [d["recipe_id"] for d in info["days"]])     # the lentils left out
        self.assertEqual(plan.overview(days=1, who=A)["hints"], [])

    def test_a_dislike_that_cannot_be_read_is_only_left_out(self):
        db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,?,?,?)", B, "dislike", "broken", 1.0)
        with mock.patch("builtins.print") as said:
            info = plan.ai_plan(A, days=1, rnd=self.rnd, do_search=False)
        self.assertTrue(info["days"])
        self.assertNotIn(self.dal, [d["recipe_id"] for d in info["days"]])     # the lentils left out
        self.assertIn("cannot be read", said.call_args[0][0])

    def test_a_store_not_even_readable_plans_nothing(self):
        import sqlite3                 # reviewer: locked or a disk error – allergies could be there
        with mock.patch("preferences.planning_entries", side_effect=OSError("key not readable")), \
                mock.patch.object(db, "one", side_effect=sqlite3.OperationalError("database is locked")):
            self.assertRaises(plan.Error, plan.allergy_entries)

    def test_a_locked_store_while_reading_them_plans_nothing(self):
        import sqlite3                 # Copilot: the first read failing (locked) is not let through either
        with mock.patch("preferences.planning_entries", side_effect=sqlite3.OperationalError("database is locked")):
            self.assertRaises(plan.Error, plan.allergy_entries)
            self.assertEqual(plan.overview(days=1, who=A)["hints"][0]["kind"], "allergy")

    def test_a_row_without_a_kind_counts_as_an_allergy(self):
        # Copilot on #206: kind NULL (damaged) – NULL <> 'dislike' is not true, the probe must still find it
        db.run("DELETE FROM preferences")
        db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,?,?,?)", B, None, "broken", 1.0)
        with mock.patch("builtins.print"), self.assertRaises(plan.Error):
            plan.ai_plan(A, days=1, rnd=self.rnd, do_search=False)
        self.assertEqual(plan.overview(days=1, who=A)["hints"][0]["kind"], "allergy")

    def test_nothing_stored_plans_as_before(self):
        db.run("DELETE FROM preferences")
        with mock.patch("preferences.planning_entries", side_effect=OSError("key not readable")):
            self.assertTrue(plan.ai_plan(A, days=1, rnd=self.rnd, do_search=False)["days"])


@unittest.skipUnless(card_test.NODE, "node not installed")
class CardHint(unittest.TestCase):
    def test_the_allergy_hint_is_always_shown_open(self):
        r = card_test.run("""console.log(JSON.stringify([Card.splitHints([{text: "meat twice", days: ["d"]},
                             {text: "allergies", days: [], kind: "allergy"}]), Card.splitHints(undefined)]));""")
        self.assertEqual(r, [[[{"text": "allergies", "days": [], "kind": "allergy"}], [{"text": "meat twice", "days": ["d"]}]],
                             [[], []]])

    def test_every_card_size_shows_it(self):
        # Copilot: the calendar and the TV card return early – the hint comes before that, in every size
        r = card_test.run("""
const out = {};
for (const size of ["calendar", "tv", "compact", "large"]) {
  const k = { children: [], style: {}, scrollTop: 0, offsetHeight: 0, append(...x) { this.children.push(...x); },
              replaceChildren() { this.children = []; }, querySelector() { return null; } };
  const c = card({ _c: { size }, _view: "week", _plan: { days: [], hints: [{ text: "allergies", days: [], kind: "allergy" }] },
    shadowRoot: { querySelector: () => k }, _pantryOn: () => false, _el: (tag, cls, text) => ({ tag, cls, text }),
    _calendar: () => {}, _tvView: () => {}, _header: () => ({ tag: "header" }) });
  try { c._render(); } catch (e) { /* the large card needs more than this stand-in: only the hint matters here */ }
  out[size] = k.children.filter((x) => x.cls === "hints").map((x) => x.text);
}
console.log(JSON.stringify(out));""")
        for size in ("calendar", "tv", "compact", "large"):
            self.assertEqual(r[size], ["⚠︎ allergies"], size)
