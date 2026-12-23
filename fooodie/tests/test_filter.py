# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Managing filters (admin) and assignment by the AI."""
import unittest
from unittest import mock

import db as db
import filters


def recipe(title, ingr, minutes=30):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."], "minutes": minutes})


class Filter(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.a = recipe("Pizza Margherita", ["Mehl", "Tomaten", "Mozzarella"])
        self.b = recipe("Chili con Carne", ["500 g Hackfleisch", "Bohnen", "Chili"], 50)
        self.c = recipe("Lachs mit Kartoffelbrei", ["2 Lachsfilets", "1 kg Kartoffeln"], 25)

    def test_default_filter_once_created(self):
        n = len(filters.rows())
        self.assertEqual(n, len(filters.DEFAULT))
        filters.delete(filters.rows()[0]["id"])
        self.assertEqual(len(filters.rows()), n - 1)          # deleted default filters do not come back

    def test_rules(self):
        import server
        rz = {r["id"]: r for r in server.api.recipes()}
        fid = {f["rule"]: f["id"] for f in filters.rows()}
        self.assertIn(fid["veggie"], rz[self.a]["f"])
        self.assertIn(fid["meat"], rz[self.b]["f"])
        self.assertNotIn(fid["fast"], rz[self.b]["f"])
        self.assertIn(fid["fish"], rz[self.c]["f"])
        self.assertIn(fid["kartoffel"], rz[self.c]["f"])
        self.assertIn(fid["long"], rz[self.a]["f"])

    def test_own_filter_ai_sorts_to(self):
        fid = filters.save({"name": "🎂 Kindergeburtstag", "description": "Mögen Kinder, nicht scharf"})
        f = next(x for x in filters.rows() if x["id"] == fid)
        self.assertIsNone(f["rule"])
        self.assertEqual(filters.pending(f), [self.a, self.b, self.c])
        with mock.patch("ai.question_json", return_value=({"fits": [self.a, self.c, 999999]}, "ollama")) as k:
            self.assertEqual(filters.once(), 3)
            self.assertIn("Kindergeburtstag", k.call_args[0][0])
        import server
        rz = {r["id"]: r for r in server.api.recipes()}
        self.assertIn(fid, rz[self.a]["f"])
        self.assertNotIn(fid, rz[self.b]["f"])
        st = next(x for x in filters.items()["filter"] if x["id"] == fid)
        self.assertEqual((st["assigned"], st["fit"], st["total"]), (3, 2, 3))
        # a correction by hand stays, even when the AI assigns again
        filters.mapping_set(self.b, fid, True)
        filters.save({"id": fid, "name": "🎂 Kindergeburtstag", "description": "Kinder mögen es, mild"})
        self.assertEqual(filters.pending(next(x for x in filters.rows() if x["id"] == fid)), [self.a, self.c])
        with mock.patch("ai.question_json", return_value=({"fits": [{"id": self.a}]}, "ollama")):
            filters.once()
        self.assertEqual({k: v["fits"] for k, v in filters.tags_by(self.b).items()}, {fid: 1})
        self.assertEqual(filters.tags_by(self.c)[fid]["fits"], 0)

    def test_answer_after_change_becomes_discarded(self):
        fid = filters.save({"name": "Herbst", "description": "herbstlich"})
        f = next(x for x in filters.rows() if x["id"] == fid)

        def question(_, check):
            filters.save({"id": fid, "name": "Herbst", "description": "Kürbis, Pilze"})
            return {"fits": [self.a]}, "ollama"
        with mock.patch("ai.question_json", side_effect=question):
            self.assertEqual(filters.ai_assign(f, [self.a]), 0)
        self.assertEqual(filters.tags_by(self.a), {})

    def test_checks(self):
        with self.assertRaises(filters.Error):
            filters.save({"name": ""})
        with self.assertRaises(filters.Error):
            filters.save({"name": "Ohne Text"})          # the AI needs a description
        with self.assertRaises(filters.Error):
            filters.save({"name": "🍝 pasta", "description": "x"})   # already exists
        rule = next(x for x in filters.rows() if x["rule"] == "nudeln")
        with self.assertRaises(filters.Error):
            filters.mapping_set(self.a, rule["id"], True)
        filters.save({"id": rule["id"], "name": "🍝 Pasta", "description": "Nudelgerichte", "ai": True})
        self.assertIsNone(next(x for x in filters.rows() if x["id"] == rule["id"])["rule"])
        filters.save({"id": rule["id"], "name": "🍝 Pasta", "description": "Nudelgerichte", "ai": False})
        self.assertEqual(next(x for x in filters.rows() if x["id"] == rule["id"])["rule"], "nudeln")     # back to the rule

    def test_ai_away_breaks_from(self):
        filters.save({"name": "Herbst", "description": "herbstlich"})
        with mock.patch("ai.question_json", side_effect=RuntimeError("away")), mock.patch("time.sleep"):
            self.assertEqual(filters.once(stack=1), 0)

    def test_move(self):
        ids = [f["id"] for f in filters.rows()]
        filters.move(ids[1], -1)
        self.assertEqual([f["id"] for f in filters.rows()][:2], [ids[1], ids[0]])
        filters.move(ids[1], -1)                         # already at the top: stays
        self.assertEqual(filters.rows()[0]["id"], ids[1])


if __name__ == "__main__":
    unittest.main()
