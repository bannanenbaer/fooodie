# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the right column of the day view (wide layout) never hangs out of the picture – its height is the room below
its top edge in the visible area, measured again when the window or the card changes (Benno, 20.12.2026)."""
import unittest

from tests.test_card_startup import NODE, run


@unittest.skipUnless(NODE, "node not installed")
class ColumnFit(unittest.TestCase):
    def test_the_room_below_its_top_edge(self):
        r = run(r"""
globalThis.innerHeight = 820;
const listeners = [];
globalThis.addEventListener = (ev) => listeners.push("window:" + ev);
let top = 208;
const right = { style: {}, getBoundingClientRect: () => ({ top }) };
const k = { scrollHeight: 1200, clientHeight: 780, getBoundingClientRect: () => ({ bottom: 804 }),
  addEventListener: (ev) => listeners.push("card:" + ev), querySelector: () => right };
const c = card({ shadowRoot: { querySelector: () => k } });
const out = {};
c._fitRight(k, right); out.scrolls = right.style.maxHeight;                       // the card scrolls itself: its bottom counts
top = -50; c._fitRight(k, right); out.above = right.style.maxHeight;              // stuck above the top: from the top on
top = 700; c._fitRight(k, right); out.short = right.style.maxHeight;              // never below a usable height
k.scrollHeight = 700; top = 208; c._fitRight(k, right); out.page = right.style.maxHeight;   // the page scrolls: the window
top = 100; c._fitWatch(); out.watched = right.style.maxHeight;                    // scrolled: measured again
out.listeners = listeners;
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, {"scrolls": "580px", "above": "788px", "short": "240px", "page": "596px", "watched": "704px",
                             "listeners": ["card:scroll", "window:scroll"]})          # watched once, not at every render

    def test_a_new_height_refits_without_a_new_render(self):
        r = run(r"""
let fitted = 0, rendered = 0;
const right = {}, k = { querySelector: () => right };
const c = card({ _c: { size: "large" }, clientWidth: 1180, _wide: true, shadowRoot: { querySelector: () => k },
  _render: () => { rendered++; }, _fitRight: (a, b) => { if (a === k && b === right) fitted++; } });
c._measure();                                    // same layout, other height
c.clientWidth = 600; c._measure();               // narrow: the one-column layout, rendered anew
const none = card({ _c: { size: "large" }, clientWidth: 600, _wide: false, shadowRoot: null, _render: () => {}, _fitRight: () => { fitted++; } });
none._measure();                                 // no column, nothing to fit
console.log(JSON.stringify({ fitted, rendered }));
""")
        self.assertEqual(r, {"fitted": 1, "rendered": 1})


if __name__ == "__main__":
    unittest.main()
