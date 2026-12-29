# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan of 2026-12-18 (CLAUDE-SECURITY-20261218-155104): allergy lengths, AI batches, voice runs."""
import base64
import datetime as dt
import importlib.util
import os
import shutil
import sqlite3
import tempfile
import time
import unittest
from unittest import mock

import classify
import db as db
import ha_users
import preferences

CRYPTO = importlib.util.find_spec("cryptography") is not None
S, W = "Sam Example", "Kim Example"


@unittest.skipUnless(CRYPTO, "cryptography not installed")
class AllergyLength(unittest.TestCase):
    """F15: the stored allergy no longer tells its length (“Erdnüsse” was 9 bytes, so it was plain to see)."""

    def setUp(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        p = mock.patch.multiple(preferences, KEY_OLD=os.path.join(d, "preferences.key"), KEY=os.path.join(d, "preferences.key2"))
        p.start()
        self.addCleanup(p.stop)
        s = mock.patch.dict(preferences._state, {"moved": False, "durable": None, "siv": False, "padded": False})
        s.start()
        self.addCleanup(s.stop)

    def test_same_length_and_readable(self):
        preferences.enter(S, "allergy", "Sellerie")
        preferences.enter(S, "allergy", "Schalentiere")
        preferences.enter(W, "allergy", "ü" * 60)                           # the longest an entry may be: one block
        sizes = [len(base64.b64decode(r["value"][4:])) for r in db.rows("SELECT value FROM preferences ORDER BY id")]
        self.assertEqual(sizes, [12 + 256 + 16] * 3)
        self.assertEqual(len(preferences._pad("x" * 300)), 512)                # longer than a block: the next one
        self.assertEqual(sorted(e["value"] for e in preferences.owned(S)), ["Schalentiere", "Sellerie"])
        self.assertEqual([e["value"] for e in preferences.owned(W)], ["ü" * 60])

    def test_old_entries_are_padded_once(self):
        preferences.enter(S, "allergy", "Erdnüsse")                         # the key is made; then an entry as before
        ciphers = preferences._cipher()
        prefix, cipher = next(iter(ciphers.items()))
        nonce = os.urandom(12)
        old = prefix + base64.b64encode(nonce + cipher.encrypt(nonce, "Senf".encode(), preferences._aad(W, "allergy"))).decode()
        db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?, 'allergy', ?, 1.0)", W, old)
        db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?, 'allergy', 'v2g:AAAA', 1.0)", W)      # broken: stays
        self.assertEqual([e["value"] for e in preferences.owned(W) if e["value"] == "Senf"], ["Senf"])         # read as before
        preferences._state["padded"] = False
        with mock.patch("builtins.print") as said:
            self.assertTrue(preferences._pad_all(ciphers))
        self.assertIn("padded to a fixed length: 1", str(said.call_args))
        self.assertEqual(preferences._open(ciphers, W, "allergy", db.one("SELECT value FROM preferences WHERE id=2")["value"]),
                         ("Senf", True))
        with mock.patch("builtins.print") as said:
            self.assertTrue(preferences._pad_all(ciphers))                  # nothing left: says nothing
        said.assert_not_called()
        with mock.patch.object(db, "transaction", side_effect=sqlite3.OperationalError("locked")):
            self.assertFalse(preferences._pad_all(ciphers))                  # tried again later

    def test_broken_padding(self):
        with self.assertRaises(ValueError):
            preferences._unpad(b"\x01Senf\x00\x00")
        self.assertEqual(preferences._unpad(preferences._pad("Senf")), ("Senf", True))


class AiBatches(unittest.TestCase):
    """F20: a recipe without an address, or pasted, never shares an AI request with the family's own recipes."""

    def setUp(self):
        db.reconnect(":memory:")

    def test_groups(self):
        def recipe(title, source=None, origin=None):
            rid = db.save_recipe({"title": title, "ingredients": ["1 Ei"], "steps": ["Kochen."], "source": source, "origin": origin})
            return rid
        own1, own2 = recipe("Omas Dal", origin="self"), recipe("Papas Suppe", origin="self")
        photo = recipe("Foto", origin="pasted")
        claimed = recipe("Behauptet", "https://www.chefkoch.de/x", origin="pasted")
        loaded = recipe("Geladen", "https://www.chefkoch.de/y", origin="import")
        other = recipe("Ohne alles")
        batches = classify.batches([own1, own2, photo, claimed, loaded, other], 8)
        self.assertIn([own1, own2], batches)
        for alone in (photo, claimed, loaded, other):
            self.assertIn([alone], batches)
        book1, book2 = recipe("A", "Omas Kochbuch", "import"), recipe("B", "Omas Kochbuch", "import")   # a label, no site
        own3 = recipe("C", "Omas Kochbuch", "self")                     # the family's own: with the own recipes
        self.assertEqual(sorted(classify.batches([book1, book2, own1, own3], 8)), sorted([[book1], [book2], [own1, own3]]))
        own4 = recipe("D", "https://www.chefkoch.de/z", "self")         # own, although it names the site of an imported one
        self.assertEqual(sorted(classify.batches([loaded, own1, own4], 8)), sorted([[loaded], [own1, own4]]))


class VoiceRuns(unittest.TestCase):
    """F21: a run that began before this Fooodie started is never taken (the used ones are only in memory)."""

    def test_before_the_start(self):
        now = dt.datetime.now(dt.timezone.utc)
        trace = {"timestamp": {"start": now.isoformat()}}
        with mock.patch.object(ha_users, "STARTED", time.time() - 5):
            self.assertTrue(ha_users._run_fresh(trace))
        with mock.patch.object(ha_users, "STARTED", time.time() + 5):            # started after the run
            self.assertFalse(ha_users._run_fresh(trace))


if __name__ == "__main__":
    unittest.main()
