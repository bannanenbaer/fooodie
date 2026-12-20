# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the right column of the day view (wide layout) never hangs out of the picture – when the card scrolls
itself, its height is the room below its top edge in the visible area, measured again when the window or the card
changes (Benno, 20.12.2026). Checked in a browser at 1180×820, 1180×600, 820×1180 (one column) and 390×844."""
import unittest

from tests.test_card_startup import NODE, run


@unittest.skipUnless(NODE, "node not installed")
class ColumnFit(unittest.TestCase):
    def test_the_room_below_its_top_edge(self):
        r = run(r"""
globalThis.innerHeight = 820;
const frames = [];
globalThis.requestAnimationFrame = (fn) => { frames.push(fn); return frames.length; };
let top = 208, writes = 0, cardListeners = 0;
const style = {}; let mh = "";
Object.defineProperty(style, "maxHeight", { get: () => mh, set: (v) => { mh = v; writes++; } });
const right = { style, getBoundingClientRect: () => ({ top }) };
const k = { scrollHeight: 1200, clientHeight: 780, getBoundingClientRect: () => ({ bottom: 804 }),
  addEventListener: () => { cardListeners++; }, querySelector: () => right };
const c = card({ shadowRoot: { querySelector: () => k } });
const out = {};
c._fitRight(k, right); out.scrolls = mh;                                         // the card scrolls itself: its bottom counts
c._fitRight(k, right); out.writes = writes;                                      // the same value: not written again
top = -50; c._fitRight(k, right); out.above = mh;                                // stuck above the top: from the top on
top = 700; c._fitRight(k, right); out.short = mh;                                // never below a usable height
k.scrollHeight = 700; top = 2000; c._fitRight(k, right); out.page = mh;          // the page scrolls: the window, wherever
k.scrollHeight = 1200; top = 100;
c._fitLater()(); c._fitLater()();                                                // many scroll events, one frame
out.frames = frames.length; frames[0](); out.watched = mh;
c._fitLater()(); out.next = frames.length;                                       // the next frame measures again
out.cardListeners = cardListeners;
const empty = card({ shadowRoot: { querySelector: () => null } });
empty._fitLater()(); frames[frames.length - 1]();                                // no column (one-column layout): nothing
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, {"scrolls": "580px", "writes": 1, "above": "788px", "short": "240px", "page": "718px",
                             "frames": 1, "watched": "688px", "next": 2, "cardListeners": 1})

    def test_window_scroll_and_resize_only_while_connected(self):
        r = run(r"""
const seen = [];
globalThis.addEventListener = (ev, fn) => seen.push(["add", ev, fn]);
globalThis.removeEventListener = (ev, fn) => seen.push(["remove", ev, fn]);
globalThis.document = { hidden: false };
const pages = { cards: new Set() };
const c = card({ _timerPage: () => pages, _searchSoon() {}, _snapSource: () => "x", _timersUnwatch() {}, shadowRoot: null });
c.connectedCallback(); c.disconnectedCallback(); c.connectedCallback(); c.disconnectedCallback();
clearInterval(c._clock); clearInterval(c._tlook); clearTimeout(c._goneTimer);
const fit = seen.filter((x) => x[1] === "scroll" || x[1] === "resize");
console.log(JSON.stringify({ order: fit.map((x) => x[0] + ":" + x[1]), same: fit.every((x) => x[2] === c._fitLater()) }));
""")
        self.assertEqual(r["order"], ["add:scroll", "add:resize", "remove:scroll", "remove:resize"] * 2)
        self.assertTrue(r["same"])                     # the same function each time: removing it really removes it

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
