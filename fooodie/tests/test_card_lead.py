# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the lead time line of a recipe (“⏳ Marinate 3–5 days ahead – for …”), run in node with stand-ins."""
import unittest

from tests.test_card_startup import NODE, run


@unittest.skipUnless(NODE, "node not installed")
class LeadLine(unittest.TestCase):
    def test_texts(self):
        r = run(r"""
const c = card({ _courseDay: (iso) => iso });
console.log(JSON.stringify([
  c._leadText({ min: 3, max: 5, what: "marinate" }),
  c._leadText({ min: 3, max: 5, what: "marinate", date: "2026-12-25", start: "2026-12-20", latest: "2026-12-22" }),
  c._leadText({ min: 2, max: 2, what: "soak", date: "2026-12-25", start: "2026-12-23", latest: "2026-12-23" }),
  c._leadText({ min: 1, max: 1, what: "rest" }),
  c._leadText({ min: 1, max: 1, what: "unknown" }),
]));
""")
        self.assertEqual(r, ["⏳ Marinate 3–5 days ahead",
                             "⏳ Marinate 3–5 days ahead – for 2026-12-25: from 2026-12-20, at the latest 2026-12-22",
                             "⏳ Soak 2 days ahead – for 2026-12-25: 2026-12-23",
                             "⏳ Prepare the day before", "⏳ Prepare the day before"])
