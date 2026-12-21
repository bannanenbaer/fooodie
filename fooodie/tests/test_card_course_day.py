# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: a day with courses only (no main dish) opens its details on a tap like any other day – its menu and the
“all at home” button are there (CodeRabbit on #195, outside the diff); a day with nothing at all asks for a suggestion."""
import unittest

from tests.test_card_startup import NODE, run


@unittest.skipUnless(NODE, "node not installed")
class CourseDay(unittest.TestCase):
    def test_a_tap_opens_a_day_of_courses_only(self):
        r = run(r"""
const out = {};
for (const [name, t] of [["courses", { date: "2026-12-24", suggestions: [], courses: [{ kind: "dessert", title: "Pudding" }] }],
                         ["empty", { date: "2026-12-25", suggestions: [], courses: [] }],
                         ["old", { date: "2026-12-26", suggestions: [] }]]) {
  const shown = [];
  const c = Object.defineProperty(Object.create(Card.prototype), "_may", { value: true });   // a getter on the card
  Object.assign(c, { _wide: true, _focus: () => {}, _render: () => {}, _show: (k) => shown.push(k) });
  c._click(t);
  out[name] = { shown, pending: c._pending || null };
}
out.line = card({})._courseLine({ courses: [{ kind: "starter", title: "Salat" }, { kind: "dessert", title: "Pudding" }] });
console.log(JSON.stringify(out));
""")
        self.assertEqual(r["courses"], {"shown": [], "pending": "2026-12-24"})
        self.assertEqual(r["line"], "🥗 Salat · 🍰 Pudding")
        self.assertEqual(r["empty"], {"shown": ["choose"], "pending": None})
        self.assertEqual(r["old"], {"shown": ["choose"], "pending": None})


if __name__ == "__main__":
    unittest.main()
