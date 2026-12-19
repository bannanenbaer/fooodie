# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: on a phone, opening or closing a day keeps it where it was on the screen (iOS jumped to the top)."""
import unittest

from tests.test_card_startup import NODE, run


@unittest.skipUnless(NODE, "node not installed")
class PhoneScroll(unittest.TestCase):
    def test_the_tapped_day_stays_in_place(self):
        r = run(r"""
let top = 300, scrolled = [], rendered = 0;
const box = { getBoundingClientRect: () => ({ top }) };
const c = card({ _wide: false, _focus: () => {}, _dayBox: () => box,
  _render: () => { rendered++; top = 120; }, _scrollBy: (dy) => scrolled.push(dy) });
c._click({ date: "2026-12-22", suggestions: [{ id: 1 }] });
const open = c._pending;
c._click({ date: "2026-12-22", suggestions: [{ id: 1 }] });
console.log(JSON.stringify({ open, closed: c._pending, scrolled, rendered }));
""")
        self.assertEqual(r, {"open": "2026-12-22", "closed": None, "scrolled": [-180, 0], "rendered": 2})

    def test_wide_screens_are_left_alone(self):
        r = run(r"""
let scrolled = 0;
const c = card({ _wide: true, _focus: () => {}, _render: () => {}, _scrollBy: () => { scrolled++; },
  _dayBox: () => { throw new Error("not asked"); } });
c._click({ date: "2026-12-22", suggestions: [{ id: 1 }] });
console.log(JSON.stringify({ pending: c._pending, scrolled }));
""")
        self.assertEqual(r, {"pending": "2026-12-22", "scrolled": 0})

    def test_scroll_by_finds_what_scrolls(self):
        r = run(r"""
const moved = [];
let top = 10;
const scroller = { nodeType: 1, scrollHeight: 900, clientHeight: 400,
  get scrollTop() { return top; }, set scrollTop(v) { top = Math.max(0, Math.min(500, v)); } };
const plain = { nodeType: 1, scrollHeight: 100, clientHeight: 100, parentNode: scroller };
global.getComputedStyle = (el) => ({ overflowY: el === scroller ? "auto" : "visible" });
global.window = Object.assign(global.window || {}, { scrollBy: (x, y) => moved.push(y) });
let start = plain;
const c = card({ shadowRoot: { querySelector: () => start } });
c._scrollBy(50); c._scrollBy(0);
const after = top;
c._scrollBy(-100);              // only 60 to the top: the other 40 go on to the page (CodeRabbit on #174)
start = { nodeType: 1, scrollHeight: 1, clientHeight: 1, parentNode: null };      // nothing scrolls: the page
c._scrollBy(30);
console.log(JSON.stringify({ after, top, page: moved }));
""")
        self.assertEqual(r, {"after": 60, "top": 0, "page": [-40, 30]})
