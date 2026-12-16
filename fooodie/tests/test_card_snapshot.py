# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the plan kept on this device for an offline start (run in node with a stand-in localStorage)."""
import unittest

from tests.test_card_startup import NODE, run


@unittest.skipUnless(NODE, "node not installed")
class Snapshot(unittest.TestCase):
    def test_an_older_load_finishing_later_keeps_the_newer_plan(self):
        r = run(r"""
const c = card({ _h: { user: { name: "Anna" } } });
const key = "fooodie_snapshot:Anna:x:days";
c._snapshot(key, "new", 200);                 // the newer load is saved first …
c._snapshot(key, "old", 100);                 // … the older one finishing later does not replace it
const kept = JSON.parse(localStorage.getItem(key)).state;
c._snapshot(key, "newest", 300);              // a newer one still does
const after = JSON.parse(localStorage.getItem(key)).state;
localStorage.setItem(key, "{");               // an unreadable entry is replaced
c._snapshot(key, "fixed", 50);
console.log(JSON.stringify({ kept, after, fixed: JSON.parse(localStorage.getItem(key)).state }));
""")
        self.assertEqual(r, {"kept": "new", "after": "newest", "fixed": "fixed"})
