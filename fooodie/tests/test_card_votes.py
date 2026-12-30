# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: open votes – a number at the top; the voting window opens only when asked for (run in node)."""
import unittest

from tests.test_card_dish_choice import STAGE
from tests.test_card_startup import NODE
from tests.test_card_timer_sheet import go

VOTES = STAGE + r"""
const cards = (n) => Array.from({ length: n }, (_, i) => ({ suggestion_id: i + 1 }));
const open = (o = {}, may = true) => {
  const c = stage({
    _c: { size: "week" }, open: 2, asked: 0, shown: [], said: [], _busy: () => false, _wk: () => el("button"),
    _plan: { days: [] }, _message(m) { this.said.push(m); },
    _show(kind, x) { this.shown.push([kind, x && x.cards.length]); },
    _run: (act) => act().catch(() => null),
    _api: async function () {
      this.asked++; if (this.down) throw new Error("down");
      return { cards: cards(this.open) };
    }, ...o,
  });
  Object.defineProperty(c, "_may", { value: may });
  top.append(c._header(c._c.size === "compact"));
  return c;
};
const hint = (c) => {
  const h = c.shadowRoot.querySelector(".votes-hint");
  return h ? (h.hidden ? "hidden" : h.textContent) : "none";
};
const address = (what) => { globalThis.location = { href: "http://ha/fooodie" + what };
  globalThis.history = { replaceState(s, t, to) { location.href = "http://ha" + to; } }; };
address("");
"""


@unittest.skipUnless(NODE, "node not installed")
class OpenVotes(unittest.TestCase):
    def test_a_number_and_no_window(self):
        r = go(VOTES + r"""
const c = open(), seen = [hint(c)];
await c._votesCheck(); c._tapCheck(); seen.push(hint(c));
c.down = true; await c._votesCheck(); seen.push(hint(c)); c.down = false;
c.open = 0; await c._votesCheck(); seen.push(hint(c));
console.log(JSON.stringify([seen, c.shown]));
""")
        self.assertEqual(r, [["hidden", "Vote (2)", "Vote (2)", "hidden"], []])

    def test_not_for_those_who_only_look_nor_on_a_tv_or_wall_tablet(self):
        r = go(VOTES + r"""
const out = [];
const look = async (c) => { await c._votesCheck(); out.push([hint(c), c.asked]); };
await look(open({}, false));
for (const size of ["tv", "calendar", "compact"]) await look(open({ _c: { size } }));
window.kioskSatellite = {}; await look(open()); delete window.kioskSatellite;
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [["none", 0]] * 5)

    def test_a_tap_opens_the_window(self):
        r = go(VOTES + r"""
const c = open(); await c._votesCheck();
await c.shadowRoot.querySelector(".votes-hint").act(); const tapped = [...c.shown];
c.open = 0; await c._votesShow(); const none = [c.shown.length, c.said.splice(0), hint(c)];
c.open = 2; c.down = true; await c._votesShow(); const down = c.shown.length; c.down = false;
c._api = async () => ({}); await c._votesShow();                             // no answer of Fooodie
const empty = [c.shown.length, c.said.length];
console.log(JSON.stringify([tapped, none, down, empty, hint(c)]));
""")
        self.assertEqual(r, [[["swipe", 2]], [1, ["You have voted on everything."], "hidden"], 1, [1, 0], "hidden"])

    def test_a_tapped_notification_opens_it_once(self):
        r = go(VOTES + r"""
const c = open(); address("?fooodie=vote"); c._busy = () => true; c._tapCheck();
const waits = [c.shown.length, c._tapWaits];
c._busy = () => false; c._tapCheck(); c._tapCheck(); await wait(1);
address("?fooodie=missing"); c._tapCheck();
const d = open({}, false); address("?fooodie=vote"); d._tapCheck(); await wait(1);
console.log(JSON.stringify([waits, c.shown, d.shown]));
""")
        self.assertEqual(r, [[0, True], [["swipe", 2], ["missing", None]], []])

    def test_the_tap_is_not_lost_to_the_look_of_the_load_nor_to_a_window_that_opens_first(self):
        r = go(VOTES + r"""
const c = open({ _tapLater: Card.prototype._tapLater, isConnected: true });
address("?fooodie=vote"); c._tapCheck(); c._votesCheck(); await wait(1);
const first = [c.shown.splice(0), hint(c)];
address("?fooodie=vote"); c._tapCheck(); c._busy = () => true; await wait(1); const meanwhile = c.shown.length;
c._busy = () => false; c._tapLater(); await wait(450); const after = c.shown.splice(0);
c._tapCheck(); await wait(1); const again = c.shown.length;
const own = c._votesShow(); c._busy = () => true; await own;               // only the hint was tapped: nothing waits
console.log(JSON.stringify([first, meanwhile, after, again, !!c._tapWaits]));
""")
        self.assertEqual(r, [[[["swipe", 2]], "Vote (2)"], 0, [["swipe", 2]], 0, False])

    def test_the_window_that_is_open_does_not_come_twice_and_the_shopping_reminder_goes_first(self):
        r = go(VOTES + r"""
const c = open(); const level = el("div", "level"), swipe = el("div", "swipe"); level.append(swipe); top.append(level);
c.shadowRoot.querySelector = (s) => (s === ".level .swipe" ? level.querySelector(".swipe") : top.querySelector(s));
address("?fooodie=vote"); c._tapCheck(); c._busy = () => true; await wait(1); const twice = !!c._tapWaits;
address("?fooodie=vote"); c._tapCheck(); const taken = !location.href.includes("vote");       // tapped while it is open
swipe.remove(); c._busy = () => false; address("?fooodie=vote"); c._tapCheck(); c._busy = () => true; await wait(1);
const waits = c._tapWaits; c._busy = () => false; address("?fooodie=missing"); c._tapCheck();
console.log(JSON.stringify([twice, taken, waits, c.shown, c._tapWaits]));
""")
        self.assertEqual(r, [False, True, True, [["missing", None]], True])

    def test_the_keyboard_keeps_its_place_when_the_page_is_drawn_anew(self):
        r = go(VOTES + r"""
const c = open(), page = el("div", "card"); let active = null;
top.append(page); delete c._render; c._pantryOn = () => true;
Object.defineProperty(c.shadowRoot, "activeElement", { get: () => active });
const put = (n) => {
  const tab = c._kept("view:week", el("button", "on", "Week"));
  const hint = c._kept("votes", el("button", "votes-hint", `Vote (${n})`));
  hint.hidden = !n; page.replaceChildren(tab, hint);
  for (const x of [tab, hint]) Object.assign(x, { focus() { active = x; }, closest: () => null });
  return hint;
};
c.shadowRoot.querySelector = () => page; page.querySelectorAll = () => page.children;
const seen = []; active = put(5);
for (const n of [4, 0]) { c._draw = () => { put(n); }; c._render(); seen.push(active.textContent); }
active = null; c._render(); seen.push(active);
// a look after the last vote learns that nothing is open any more
active = put(1); c.shadowRoot.querySelector = (s) => page.children[s === ".votes-hint" ? 1 : 0];
c._votesNow([{}]); seen.push(active.textContent); c._votesNow([]); seen.push(active.textContent);
active = null; c._votesNow([]); seen.push(active);
console.log(JSON.stringify(seen));
""")
        self.assertEqual(r, ["Vote (4)", "Week", None, "Vote (1)", "Week", None])

    def test_after_the_window_the_plan_and_the_other_cards_look_again(self):
        r = go(VOTES + r"""
const c = open(), other = open(), loads = []; c._load = () => loads.push(1);
c._timerPage = () => ({ cards: new Set([c, other]) });
c._votesDone(); const none = [loads.length, other.asked]; c._voted = true; c._votesDone(); c._votesDone();
console.log(JSON.stringify([none, loads.length, other.asked]));
""")
        self.assertEqual(r, [[0, 0], 1, 1])

    def test_an_answer_from_before_a_vote_does_not_bring_the_dish_back(self):
        r = go(VOTES + r"""
let come; const c = open({ _api: () => new Promise((ok) => { come = ok; }) });
const old = c._votesCheck(), answer = come;
c._votesLook++; c._votesNow(cards(1)); answer({ cards: cards(2) }); await old;
console.log(JSON.stringify(hint(c)));
""")
        self.assertEqual(r, "Vote (1)")


if __name__ == "__main__":
    unittest.main()
