# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Ratings, allergies/“I don't like” (encrypted) and duplicate recipes (1.14.0)."""
import datetime as dt
import importlib.util
import os
import tempfile
import unittest
from unittest import mock

import db as db
import plan
import preferences

CRYPTO = importlib.util.find_spec("cryptography") is not None

B, S, W = "Alex Example", "Sam Example", "Kim Example"


def recipe(title, ingr, source=None):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."], "source": source})


class Rating(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_stars(self):
        r = recipe("Gulasch", ["1 kg Rind"])
        preferences.rate(r, B, "2026-11-18", 5)
        preferences.rate(r, S, "2026-11-18", 3)
        self.assertEqual(preferences.rating(r), {"average": 4.0, "count": 2})
        preferences.rate(r, B, "2026-11-18", 0)                 # withdraw
        self.assertEqual(preferences.sections(), {r: 3.0})
        with self.assertRaises(ValueError):
            preferences.rate(r, B, "2026-11-18", 7)

    def test_duplicates_and_merge(self):
        a = recipe("Omas Gulasch", ["1 kg Rind"], "https://x.de/gulasch")
        b = recipe("Gulasch – schnell und einfach", ["1 kg Rind"], "https://x.de/gulasch")
        c = recipe("Linsensuppe", ["Linsen"])
        p = preferences.duplicates()
        self.assertEqual([(x["a"]["id"], x["b"]["id"], x["reason"]) for x in p], [(a, b, "gleiche Quelle")])
        d = (plan.today() + dt.timedelta(days=2)).isoformat()
        plan.suggest(d, b, B)
        preferences.rate(b, S, "2026-11-01", 4)
        preferences.merge(a, b)
        self.assertEqual(plan.winner_recipe(d), a)
        self.assertEqual(preferences.sections(), {a: 4.0})
        self.assertIsNone(db.one("SELECT 1 FROM recipes WHERE id=?", b))
        self.assertTrue(db.one("SELECT 1 FROM recipes WHERE id=?", c))


@unittest.skipUnless(CRYPTO, "cryptography fehlt")
class Preferences(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.k = mock.patch.object(preferences, "KEY", os.path.join(tempfile.mkdtemp(), "v.key"))
        self.k.start()

    def tearDown(self):
        self.k.stop()

    def test_encrypted_and_only_own(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        preferences.enter(W, "dislike", "Koriander")
        raw = db.rows("SELECT value FROM preferences")
        self.assertFalse(any("nüsse" in r["value"].lower() or "korian" in r["value"].lower() for r in raw))
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        self.assertEqual(preferences.owned(B), [])
        with self.assertRaises(ValueError):
            preferences.enter(S, "allergy", "x")

    def test_hits(self):
        preferences.enter(S, "allergy", "Nüsse")
        t = preferences.hits({"ingredients": ["100 g gehackte Walnüsse", "1 Apfel"]})
        self.assertEqual(t["allergy"], {S})
        self.assertEqual(preferences.hits({"ingredients": ["1 Apfel"]})["allergy"], set())

    def test_ai_plan_lets_allergy_away(self):
        nut = recipe("Nusskuchen", ["200 g Haselnüsse", "3 Eier"])
        recipe("Linsensuppe", ["250 g Linsen", "1 Zwiebel"])
        recipe("Kartoffelsuppe", ["1 kg Kartoffeln", "1 Zwiebel"])
        preferences.enter(W, "allergy", "Haselnuss")
        start = (plan.today() + dt.timedelta(days=30)).isoformat()
        info = plan.ai_plan(B, start, 2)
        self.assertNotIn(nut, [t["recipe_id"] for t in info["days"]])
        u = plan.overview(start, 2)
        self.assertTrue(all(not v.get("fits_not") for t in u["days"] for v in t["suggestions"]))



@unittest.skipUnless(CRYPTO, "cryptography fehlt")
class Encryption(unittest.TestCase):
    """AES-256-GCM-SIV per entry, the person and kind as associated data, moving the Fernet entries of 0.9.2.8."""

    def setUp(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        self.dir = tempfile.mkdtemp()
        old = os.path.join(self.dir, "preferences.key")
        p = mock.patch.multiple(preferences, KEY_OLD=old, KEY=old + "2")
        p.start()
        self.addCleanup(p.stop)
        s = mock.patch.dict(preferences._state, {"moved": False})
        s.start()
        self.addCleanup(s.stop)

    def old_entry(self, who, kind, text):
        from cryptography.fernet import Fernet
        if not os.path.exists(preferences.KEY_OLD):
            with open(preferences.KEY_OLD, "wb") as f:
                f.write(Fernet.generate_key())
        with open(preferences.KEY_OLD, "rb") as f:
            token = Fernet(f.read()).encrypt(text.encode()).decode()
        return db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,?,?,1.0)", who, kind, token)

    def test_new_key_and_form(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        with open(preferences.KEY, "rb") as f:
            self.assertEqual(len(f.read()), 32)
        if os.name == "posix":
            self.assertEqual(os.stat(preferences.KEY).st_mode & 0o777, 0o600)
        value = db.one("SELECT value FROM preferences")["value"]
        self.assertTrue(value.startswith(("v2s:", "v2g:")))
        preferences.enter(S, "dislike", "Haselnüsse")
        a, b = (r["value"] for r in db.rows("SELECT value FROM preferences"))
        self.assertNotEqual(a[4:], b[4:])                                     # a new nonce every time

    def test_gcm_where_gcm_siv_is_missing(self):
        from cryptography.exceptions import UnsupportedAlgorithm
        from cryptography.hazmat.primitives.ciphers import aead
        with mock.patch.object(aead, "AESGCMSIV", side_effect=UnsupportedAlgorithm("no")):
            preferences.enter(S, "allergy", "Haselnüsse")
            self.assertTrue(db.one("SELECT value FROM preferences")["value"].startswith("v2g:"))
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])     # GCM stays readable

    def test_changed_or_moved_entries_are_refused(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        row = db.one("SELECT id, value FROM preferences")
        for name, sql, args in (
                ("moved to another person", "UPDATE preferences SET who=? WHERE id=?", (W, row["id"])),
                ("other kind", "UPDATE preferences SET who=?, kind='dislike' WHERE id=?", (S, row["id"])),
                ("changed ciphertext", "UPDATE preferences SET kind='allergy', value=? WHERE id=?",
                 (row["value"][:-6] + ("AAAAAA" if row["value"][-6:] != "AAAAAA" else "BBBBBB"), row["id"])),
                ("unknown form", "UPDATE preferences SET value='v9x:AAAA' WHERE id=?", (row["id"],)),
                ("not base64", "UPDATE preferences SET value='v2g:***' WHERE id=?", (row["id"],))):
            with self.subTest(name):
                db.run(sql, *args)
                self.assertEqual(preferences.owned(S), [])
                self.assertEqual(preferences.owned(W), [])
                self.assertEqual(preferences.planning_entries(), [])

    def test_broken_key_is_refused(self):
        with open(preferences.KEY, "wb") as f:
            f.write(b"short")
        with self.assertRaises(ValueError):
            preferences.enter(S, "allergy", "Haselnüsse")

    def test_key_created_by_another_thread(self):
        real = os.open

        def raced(path, flags, mode=0o777):
            with open(path, "wb") as f:
                f.write(b"k" * 32)
            return real(path, flags, mode)
        with mock.patch.object(preferences.os, "open", side_effect=raced):
            preferences.enter(S, "allergy", "Haselnüsse")
        with open(preferences.KEY, "rb") as f:
            self.assertEqual(f.read(), b"k" * 32)

    def test_old_entries_are_moved_once(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        self.old_entry(W, "dislike", "Koriander")
        db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?, 'allergy', 'broken', 1.0)", B)
        with open(preferences.KEY_OLD, "rb") as f:
            old_key = f.read()
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        self.assertEqual(sorted(e[0] for e in preferences.planning_entries()), sorted([S, W]))
        values = [r["value"] for r in db.rows("SELECT value FROM preferences ORDER BY id")]
        self.assertTrue(all(v.startswith(("v2s:", "v2g:")) for v in values[:2]))
        self.assertEqual(values[2], "broken")                                 # unreadable before: left as it is
        self.assertFalse(os.path.exists(preferences.KEY_OLD))
        with open(preferences.KEY_OLD + ".old", "rb") as f:
            self.assertEqual(f.read(), old_key)                               # kept, not deleted

    def test_planning_first_after_the_update(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        self.assertEqual(preferences.planning_entries(), [(S, "allergy", preferences._stem("Haselnüsse"))])

    def test_restored_old_database_uses_the_kept_key(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        preferences.owned(S)                                                  # converted, key kept as .old
        self.old_entry_with(preferences.KEY_OLD + ".old", W, "dislike", "Koriander")    # an old backup restored
        preferences._state["moved"] = False                                   # as after the restart
        self.assertEqual([e["value"] for e in preferences.owned(W)], ["Koriander"])
        self.assertTrue(os.path.exists(preferences.KEY_OLD + ".old"))        # kept again
        self.assertFalse(os.path.exists(preferences.KEY_OLD))

    def old_entry_with(self, path, who, kind, text):
        from cryptography.fernet import Fernet
        with open(path, "rb") as f:
            token = Fernet(f.read()).encrypt(text.encode()).decode()
        return db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,?,?,1.0)", who, kind, token)

    def test_move_is_all_or_nothing(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        self.old_entry(W, "dislike", "Koriander")
        before = [r["value"] for r in db.rows("SELECT value FROM preferences ORDER BY id")]
        real = preferences._encrypt
        calls = []

        def second_fails(*a):
            calls.append(1)
            if len(calls) == 2:
                raise OSError("disk full")
            return real(*a)
        with mock.patch.object(preferences, "_encrypt", side_effect=second_fails), self.assertRaises(OSError):
            preferences.owned(S)
        self.assertEqual([r["value"] for r in db.rows("SELECT value FROM preferences ORDER BY id")], before)
        self.assertTrue(os.path.exists(preferences.KEY_OLD))                  # the old key stays until it worked
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])     # next time it works

    def test_old_key_not_renamed(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        with mock.patch.object(preferences.os, "replace", side_effect=OSError("read-only")), \
                mock.patch("builtins.print") as said:
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        self.assertIn("could not be renamed", said.call_args[0][0])
        self.assertTrue(db.one("SELECT value FROM preferences")["value"].startswith("v2"))


if __name__ == "__main__":
    unittest.main()
