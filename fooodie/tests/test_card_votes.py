# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: open votes – a number at the top; the voting window opens only when asked for (run in node)."""
import unittest

from tests.test_card_dish_choice import STAGE
from tests.test_card_startup import NODE
from tests.test_card_timer_sheet import go

VOTES = STAGE + r"""
const cards = (n) => Array.from({ length: n }, (_, i) => ({ suggestion_id: i + 1, for_it: [] }));
const open = (o = {}, may = true) => {
  const c = stage({
    _c: { size: "week" }, open: 2, asked: 0, shown: [], said: [], _busy: () => false, _wk: () => el("button"),
    _plan: { days: [] }, _message(m, error) { this.said.push(error ? [m] : m); }, _run: Card.prototype._run,
    _show(kind, x) { this.shown.push([kind, x && x.cards.length]); },
    _api: async function () {
      this.asked++; if (this.down) throw new Error("down");
      return { cards: cards(this.open) };
    }, ...o,
  });
  Object.defineProperty(c, "_may", { value: may });
  top.append(c._header(c._c.size === "compact"), el("div", "level"));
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
# the open votes come when polls gives them; a vote is stored at once, or refused
SLOW = r"""
const polls = [], votes = []; let refuse = false; globalThis.document = { addEventListener() {} };
El.prototype.style = {};
const slow = async (path, d) => {
  if (path !== "vote") return new Promise((ok) => { polls.push(ok); });
  votes.push([d.suggestion_id, d.value]); if (refuse) throw new Error("no");
  return { day: { suggestions: [{ id: d.suggestion_id, votes: [{ who: "Anna", value: d.value }] }] } };
};
Object.defineProperty(Card.prototype, "_who", { value: "Anna", configurable: true });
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
c.open = 2; c.down = true; await c._votesShow(); const down = [c.shown.length, c.said.splice(0)]; c.down = false;
c._api = async () => ({}); await c._votesShow();                             // no answer of Fooodie
const empty = [c.shown.length, c.said];
console.log(JSON.stringify([tapped, none, down, empty, hint(c)]));
""")
        self.assertEqual(r, [[["swipe", 2]], [1, ["You have voted on everything."], "hidden"],
                             [1, [["down"]]], [1, [["no response"]]], "hidden"])      # an error, each time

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
const c = open(); const level = top.querySelector(".level"), swipe = el("div", "swipe"); level.append(swipe);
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

    def test_the_plan_loads_anew_after_a_window_with_a_vote(self):
        r = go(VOTES + r"""
const c = open(), other = open(), loads = []; c._load = () => new Promise((ok) => loads.push(ok));
c._timerPage = () => ({ cards: new Set([c, other]) }); const asked = () => [loads.length, c.asked, other.asked];
c._votesDone(); const seen = [asked()]; c._votesChanged(true); c._votesDone(); seen.push(asked());
loads[0](); await wait(1); seen.push(asked());                               // the plan is there: now the votes
console.log(JSON.stringify(seen));
""")
        self.assertEqual(r, [[0, 0, 0], [1, 0, 0], [1, 1, 1]])

    def test_an_answer_from_before_a_vote_does_not_bring_the_dish_back(self):
        r = go(VOTES + SLOW + r"""
const c = open({ _api: slow }), other = open({ _api: slow });
const page = { cards: new Set([c, other]) }; top.append(c.dialog);
for (const x of [c, other]) x._timerPage = () => page;
c._votesNow(cards(2).reverse()); const left = () => [c, other].map((x) => (x._votes || []).map((v) => v.suggestion_id));
const count = c._votesCheck(), shows = other._votesShow(true), old = polls.splice(0);
c._f_swipe({ cards: cards(1) });                                            // a vote by the voting window
await c.dialog.querySelectorAll("button").find((b) => b.textContent === "👍").act();
const now = [left(), polls.splice(0).map((give) => give({ cards: [cards(2)[1]] })).length]; await wait(1);
now.push(left());                                                            // the other card did not wait for the end
for (const give of old) give({ cards: cards(2) });
await wait(1); const again = [polls.length, left(), other.shown.length];
for (const give of polls.splice(0)) give({ cards: [cards(2)[1]] });
await Promise.all([count, shows]);
console.log(JSON.stringify([now, again, left(), other.shown]));
""")
        rest = [[2], [2]]
        self.assertEqual(r, [[[[2], []], 1, rest], [2, rest, 0], rest, [["swipe", 1]]])

    def test_an_answer_from_before_a_recipe_or_an_allergy_was_saved_is_asked_for_again(self):
        """Its warnings are the old ones: an open window would keep them until the next look, minutes later."""
        r = go(VOTES + SLOW + r"""
const seen = [], c = open({ _api: slow, _rcache: {}, _load() {} });
c._votesWindow = { ids: () => "1", marks: (found) => seen.push(found[0].allergy) };
const answer = (allergy) => polls.shift()({ cards: [{ ...cards(1)[0], allergy }], others: [] });
const mine = { owned: [] };
for (const change of [() => c._recipeStored({ id: 7 }), () => c._prefsChanged(mine), () => c._prefs(mine)]) {
  const look = c._votesCheck(); change(); answer(false); await wait(1);
  seen.push(polls.length); if (polls.length) answer(true);
  await look;
}
console.log(JSON.stringify(seen));
""")
        self.assertEqual(r, [1, True, 1, True, False, 0])                        # only read: nothing to ask again

    def test_every_button_that_changes_allergies_has_the_votes_asked_for_again(self):
        r = go(VOTES + SLOW + r"""
const entries = { owned: [{ id: 1, kind: "allergy", value: "nuts" }], unreadable: [{ id: 2, kind: "allergy" }] };
let down = false; const seen = {};
const api = async (path, d) => {
  if (!path.startsWith("preferences")) return slow(path, d);
  if (down) throw new Error("no response");                                  // stored all the same, perhaps
  return entries;
};
for (const name of ["_f_preferences", "_f_welcome"]) {
  const c = open({ _api: api, _rcache: {}, _load() {}, _c: { size: "week", direct: true } }); await c[name]();
  c.dialog.querySelectorAll("input")[0].value = "kiwi";
  const find = (text) => c.dialog.querySelectorAll("button").filter((b) => b.textContent === text);
  seen[name] = [];
  const buttons = [() => find("Remove")[0], () => find("Remove")[1], () => find("Add")[0]];
  for (const [at, press] of [...buttons, ...buttons].entries()) {
    down = at > 2; c.dialog.querySelectorAll("input")[0].value = "kiwi";
    const look = c._votesCheck(), button = press(); (button.act || button.on.click)(); await wait(1);
    polls.shift()({ cards: [] }); await wait(1);
    seen[name].push(polls.length); if (polls.length) polls.shift()({ cards: [] });
    await look;
  }
  down = false;
}
console.log(JSON.stringify(seen));
""")
        self.assertEqual(r, {"_f_preferences": [1] * 6, "_f_welcome": [1] * 6})

    def test_the_answer_to_the_last_question_counts(self):
        """A look from before the window opened asks again with its dishes, also if a later look is answered first."""
        r = go(VOTES + SLOW + r"""
const c = open({ _api: slow, _rcache: {}, _load() {} }); top.append(c.dialog); c._show = (kind, x) => c._f_swipe(x);
const text = () => c.dialog.querySelector(".w-warnings").children.length;
const look = c._votesCheck(), shows = c._votesShow(true), [early, late] = polls.splice(0);
late({ cards: cards(1) }); await shows; const seen = [text()];
c._prefsChanged({ owned: [] }); early({ cards: cards(1) }); await wait(1);
polls.shift()({ cards: [{ ...cards(1)[0], fits_not: true }], others: [] }); await look; seen.push(text());
console.log(JSON.stringify([seen, polls.length]));
""")
        self.assertEqual(r, [[0, 1], 0])

    def test_a_window_opens_with_the_newest_answer(self):
        """Its own question may be answered last."""
        r = go(VOTES + SLOW + r"""
const c = open({ _api: slow, _rcache: {}, _load() {} }); top.append(c.dialog); c._show = (kind, x) => c._f_swipe(x);
const shows = c._votesShow(true), look = c._votesCheck(), [own, later] = polls.splice(0);
later({ cards: [{ ...cards(1)[0], fits_not: true }] }); await look; own({ cards: cards(1) }); await shows;
console.log(JSON.stringify([c.dialog.querySelector(".w-warnings").children.length, polls.length]));
""")
        self.assertEqual(r, [1, 0])

    def test_an_open_window_asks_again_when_there_was_no_answer(self):
        """Three times, soon after each other; without a window the next look is early enough."""
        r = go(VOTES + SLOW + r"""
const soon = [], later = globalThis.setTimeout, off = globalThis.clearTimeout; let down = true, asked = 0;
globalThis.setTimeout = (f, ms) => { if (ms !== 3e3) return later(f, ms); soon.push(f); return f; };
globalThis.clearTimeout = (x) => { if (soon.includes(x)) soon.splice(soon.indexOf(x), 1); else off(x); };
const c = open({ _api: async () => { asked++; if (down) throw new Error("down"); return { cards: [], others: [] }; } });
const look = async () => {
  await c._votesCheck(); while (soon.length) { soon.shift()(); await wait(1); } return asked;
};
const seen = [await look()]; c._votesWindow = { ids: () => "1", marks() {} }; seen.push(await look());
down = false; seen.push(await look()); down = true; seen.push(await look());
for (const n of [1, 2]) { c._marksChanged(); await wait(1); }           // each change: three times again
while (soon.length) { soon.shift()(); await wait(1); } seen.push(asked);
c._marksChanged(); await wait(1); document.hidden = true;
for (const n of [1, 2, 3, 4, 5]) { soon.shift()(); await wait(1); } seen.push(asked, soon.length);
document.hidden = false; down = false; soon.shift()(); await wait(1); seen.push(asked, soon.length);
console.log(JSON.stringify(seen));
""")
        self.assertEqual(r, [1, 5, 6, 10, 15, 16, 1, 17, 0])

    def test_no_answer_soon_after_a_change(self):
        """The dishes say that they cannot be checked, until an answer comes; a warning that stood there stays."""
        r = go(VOTES + SLOW + r"""
const soon = [], later = globalThis.setTimeout, off = globalThis.clearTimeout;
globalThis.setTimeout = (f, ms) => { if (ms !== 2e3) return later(f, ms); soon.push(f); return f; };
globalThis.clearTimeout = (x) => { if (soon.includes(x)) soon.splice(soon.indexOf(x), 1); else off(x); };
const c = open({ _api: slow, _rcache: {}, _load() {} }); top.append(c.dialog); c._show = (kind, x) => c._f_swipe(x);
const marked = (more) => ({ cards: [{ ...cards(1)[0], ...more }], others: [] }), seen = [];
const texts = () => seen.push(c.dialog.querySelector(".w-warnings").children.map((x) => x.textContent));
const shows = c._votesShow(true); polls.shift()(marked({ fits_not: true })); await shows; texts();
c._marksChanged(); c._marksChanged(); seen.push(soon.length); soon.shift()(); texts();
for (const n of [1, 2]) { polls.shift()(marked({ read_partly: true })); await wait(1); }
texts();
c._marksChanged(); polls.shift()(marked({ read_partly: true })); await wait(1); seen.push(soon.length);
const saves = []; c._api = (path, d) => (d ? new Promise((ok) => { saves.push(ok); }) : slow(path));
const save = c._store("preferences", {}); soon.shift()(); seen.push(soon.length); soon.shift()(); texts();   // it hangs
polls.shift()(marked({})); saves.shift()({}); await save; await wait(1); seen.push(soon.length);
console.log(JSON.stringify(seen));
""")
        warning, unknown = r[0][0], r[2][-1]
        partly = r[3][0]
        self.assertEqual(r, [[warning], 1, [warning, unknown], [partly], 0, 1, [unknown, partly], 0])
        self.assertNotIn(partly, (warning, unknown))
        self.assertIn("cannot be fully checked", unknown)

    def test_answers_that_overtake_each_other(self):
        """The one to the later question counts; if that one fails, the earlier one does."""
        r = go(VOTES + r"""
const seen = [];
for (const fails of [false, true]) {
  const asked = [];
  const c = open({ _api: () => new Promise((ok, no) => { asked.push([ok, no]); }) });
  c._votesWindow = { ids: () => "1", marks: (x) => seen.push(x[0].from) };
  const answer = (from) => ({ cards: [{ from }], others: [] });
  const looks = [c._votesLoad(), c._votesLoad()].map((x) => x.catch(() => seen.push("failed")));
  if (fails) asked[0][0](answer("earlier")); else asked[1][0](answer("later"));
  await wait(1);
  if (fails) asked[1][1](new Error("down")); else asked[0][0](answer("earlier"));
  await Promise.all(looks);
}
console.log(JSON.stringify(seen));
""")
        self.assertEqual(r, ["later", "earlier", "failed"])

    def test_a_change_from_another_device(self):
        """The plan or a recipe shows its warning already: the window asks, and says so if no answer comes."""
        r = go(VOTES + SLOW + r"""
const soon = [], later = globalThis.setTimeout, seen = [];
globalThis.setTimeout = (f, ms) => { if (ms !== 2e3) return later(f, ms); soon.push(f); return f; };
const quiet = Object.fromEntries(["_render", "_searchSoon", "_newsCheck", "_tapCheck", "_deviceConfirm",
  "_welcomeCheck"].map((name) => [name, async () => {}]));
const offline = async () => { throw new Error("offline"); };
const never = () => new Promise(() => {});
const looks = [["_load"], ["_load", { _trLoad: never }], ["_load", { _loadFailed: never }, offline], ["_recipeShort"],
  ["_recipeShort", { _recipeForView: offline }]];
for (const ids of ["", "1"]) for (const [look, broken, api] of looks) {
  const marks = [], c = open({ ...quiet, _h: {}, _days: () => 7, _load: Card.prototype._load,
    classList: { toggle() {} }, _trLoad: async () => {}, _recipeForView: async () => null,
    _api: (p) => (p.startsWith("poll") ? slow(p) : api ? api() : Promise.resolve({ days: [] })), ...broken });
  c._votesWindow = { ids: () => ids, marks: (...x) => marks.push(x) };
  const go = () => Promise.race([c[look](1, el("button")), wait(1)]).catch((e) => { if (!broken) throw e; });
  await go(); await wait(1); for (const f of soon.splice(0)) f();
  const asked = polls.splice(0); seen.push([look, asked.length, [...marks]]);
  for (const answer of asked) answer({ cards: [] });
  await wait(1); c._loading = false; const late = c._votesCheck(); await go();       // an older question is on its way
  for (const answer of polls.splice(0)) answer({ cards: [] });
  await wait(1); seen.at(-1).push(polls.length); for (const answer of polls.splice(0)) answer({ cards: [] });
  await late; soon.length = 0;
}
console.log(JSON.stringify(seen));
""")
        unchecked = [[[], True]]
        plan, recipe = ["_load", 1, unchecked, 1], ["_recipeShort", 1, unchecked, 1]
        closed = ["_recipeShort", 0, [], 0]
        # as it should be; the plan is there, but its language is not; no plan; the same with a recipe
        self.assertEqual(r, [["_load", 1, [], 0], ["_load", 0, [], 0], ["_load", 0, [], 0], closed, closed,
                             plan, plan, plan, recipe, recipe])

    def test_a_change_while_the_window_opens(self):
        """The answer that opens it is from before the plan with the warning: asked again, unless nothing changed."""
        r = go(VOTES + SLOW + r"""
const nothing = Object.fromEntries(["_render", "_searchSoon", "_deviceConfirm"].map((name) => [name, async () => {}]));
let allergies = "a";
const c = open({ ...nothing, _h: {}, _days: () => 7, _load: Card.prototype._load, classList: { toggle() {} },
  _trLoad: () => new Promise(() => {}),
  _api: (p) => (p.startsWith("poll") ? slow(p) : Promise.resolve({ days: [], allergies })) });
c._load(); await wait(1);
const seen = [];
for (allergies of ["a", "b"]) {
  const opens = c._votesLoad(); c._load(); await wait(1);
  polls.shift()({ cards: [] }); await wait(1); seen.push(polls.length);
  for (const answer of polls.splice(0)) answer({ cards: [] });
  await opens;
}
console.log(JSON.stringify(seen));
""")
        self.assertEqual(r, [0, 1])

    def test_a_window_put_back_on_the_page_asks(self):
        """Also on a wall tablet, which asks for nothing otherwise."""
        r = go(VOTES + r"""
globalThis.window.addEventListener = () => {}; globalThis.setInterval = () => 0;
const nothing = Object.fromEntries(["_cookResume", "_searchSoon", "_tapWatch", "_fitLater", "_snapForget"]
  .map((name) => [name, () => {}]));
const seen = [];
for (const [ids, wall] of [["", false], ["1", false], ["", true], ["1", true]]) {
  const c = open({ ...nothing, _snapSource: () => "x", _kiosk: () => wall });
  c._votesWindow = { ids: () => ids, marks() {} };
  c.connectedCallback(); await wait(1); const back = c.asked;
  await c._votesCheck(); seen.push([back, c.asked - back]);
}
console.log(JSON.stringify(seen));
""")
        self.assertEqual(r, [[0, 1], [1, 1], [0, 0], [1, 1]])

    def test_a_window_that_opens_while_the_votes_are_asked_for(self):
        """The answer does not know which dishes the window holds: one withdrawn since would keep its old marks."""
        r = go(VOTES + SLOW + r"""
const paths = [], c = open({ _api: (path, d) => {
  paths.push(path.split("&shown=")[1] || ""); return slow(path, d);
} });
top.append(c.dialog); c._show = (kind, x) => c._f_swipe(x);
const shows = c._votesShow(true), look = c._votesCheck(), [first, second] = polls.splice(0);
first({ cards: cards(1) }); await shows;
second({ cards: [], others: [] }); await wait(1);
polls.shift()({ cards: [], others: [] }); await look;
const warning = c.dialog.querySelector(".w-warnings").children[0]?.textContent || "";
console.log(JSON.stringify([paths, warning, polls.length]));
""")
        self.assertEqual(r[0], ["", "", "1"])
        self.assertIn("Allergies cannot be fully checked right now", r[1])
        self.assertEqual(r[2], 0)

    def test_a_change_reaches_a_window_open_on_another_card(self):
        """Also one whose answer got lost: it may be stored. A card without a window waits for its next look."""
        r = go(VOTES + SLOW + r"""
const lost = async () => { throw new Error("no response"); };
const c = open({ _api: lost, _rcache: {}, _load() {} }), other = open({ _api: slow }), third = open({ _api: slow });
c._timerPage = () => ({ cards: new Set([c, other, third]) });
other._votesWindow = { ids: () => "1", marks() {} }; third._votesWindow = { ids: () => "" };
const seen = [];
for (const change of [() => c._recipeStored({ id: 7 }), () => c._prefsChanged({ owned: [] }),
  () => c._store("recipe/7/edit", {})]) {
  await change(); seen.push(polls.length); polls.shift()?.({ cards: [], others: [] }); await wait(1);
}
console.log(JSON.stringify([seen, polls.length]));
""")
        self.assertEqual(r, [[1, 1, 1], 0])

    def test_a_vote_at_a_day_or_a_dish_added_reaches_the_other_cards(self):
        r = go(VOTES + SLOW + r"""
const c = open({ _api: slow, _load() {} }), other = open();
c._timerPage = () => ({ cards: new Set([c, other]) });
const dish = { id: 1, votes: [], for_it: [], must: [], against: [], title: "Pasta" };
c._kept = (k, x) => x; c._before = (n) => n;
const yes = c._details({ suggestions: [dish] }).querySelectorAll("button").find((b) => b.textContent.startsWith("👍"));
const look = c._votesCheck(), [old] = polls.splice(0); await yes.on.click();
const asked = [other.asked]; old({ cards: cards(2) }); await wait(1); const again = polls.length;
polls[0]({ cards: cards(1) }); await look;
refuse = true; await yes.on.click(); asked.push(other.asked, polls.length);  // refused or no answer: look all the same
await c._run(async () => 1, false); asked.push(other.asked);                 // nothing was changed
polls[1]({ cards: cards(1) });
console.log(JSON.stringify([votes, asked, again, c._votes.length, c.said]));
""")
        self.assertEqual(r, [[[1, "yes"], [1, "yes"]], [1, 2, 2, 2], 1, 1, [["no"]]])

    def test_the_cards_ask_one_at_a_time_and_only_after_the_plan(self):
        r = go(VOTES + SLOW + r"""
const c = open(), other = open({ _api: slow }), order = [];
c._timerPage = () => ({ cards: new Set([c, other]) });
let loaded; c._load = () => { order.push("plan"); return new Promise((ok) => { loaded = ok; }); };
const run = c._run(async () => 1); await wait(1); order.push(polls.length + c.asked);
loaded(); await run; order.push(polls.length, c.asked);                      // it asks, too: its plan may have failed
for (let i = 0; i < 14; i++) c._votesChanged();                              // votes faster than the answers
const fast = polls.length; polls.shift()({ cards: cards(2) }); await wait(1); const again = polls.length;
c._votesChanged(); polls.shift()({}); await wait(1);                         // failed, but a change came meanwhile
polls.shift()({ cards: cards(1) }); await wait(1); const idle = [polls.length, hint(other)];
c._votesChanged(); polls.shift()({}); await wait(1); idle.push(polls.length);     // failed: not again at once
const real = setTimeout; globalThis.setTimeout = (f, ms) => real(f, ms === 60e3 ? 1 : ms);
c._votesChanged(); const never = polls.splice(0).length; await wait(9);      // no answer: the next check asks again
c._votesChanged(); console.log(JSON.stringify([order, fast, again, idle, never, polls.length]));
""")
        self.assertEqual(r, [["plan", 0, 1, 1], 1, 1, [0, "Vote (1)", 0], 1, 1])

    def test_a_tap_on_the_hint_opens_nothing_once_the_person_went_on(self):
        r = go(VOTES + SLOW + r"""
const out = []; let active = null;
const c = open({ _api: slow, _show: Card.prototype._show,
  _f_swipe: () => { c._windows = (c._windows || 0) + 1; level.append(el("div")); },
  _f_other() {}, _placed: (x) => x });
const level = top.querySelector(".level"); Object.defineProperty(c.shadowRoot, "activeElement", { get: () => active });
const tap = async (meanwhile, tapped) => {
  active = c.shadowRoot.querySelector(".votes-hint"); c._opener = null; level.replaceChildren();
  const shows = c._votesShow(tapped); active = el("button", "", "next"); await meanwhile();   // Tab while it loads
  for (const give of polls.splice(0)) give({ cards: cards(1) });
  await shows; out.push([level.children.length, c._opener ? c._opener.className || c._opener.textContent : null]);
};
await tap(() => {});
await tap(() => c._show("other"));                                           // another view, open or closed again
await tap(() => { c._cookRun = 5; });
let recipe, cooks; const cooked = []; c._recipeFresh = () => new Promise((ok) => { recipe = ok; });
c._cached = () => null; c._cooking_mode = (r) => cooked.push(r.id); c._tapLater = () => {};
await tap(() => { cooks = c._cookFromPlan(7, ""); });                       // cooking mode, its recipe still loading
recipe({ id: 7, steps: ["Stir."] }); await cooks;
await tap(() => { c._cookElsewhere = () => true; }); c._cookElsewhere = () => false;
await tap(() => c._show("other"), true);                                     // a notification still comes
c._viewsLoading = 1; await tap(() => {});                                    // a recipe that loads gives way to the tap
console.log(JSON.stringify([out, cooked]));
""")
        nothing = [0, None]
        self.assertEqual(r, [[[1, "votes-hint"], *[nothing] * 4, [1, "next"], [1, "votes-hint"]], [7]])


if __name__ == "__main__":
    unittest.main()
