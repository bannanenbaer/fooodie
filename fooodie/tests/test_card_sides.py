# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the ready side dishes – as buttons when a side is added, in the settings, their signs in the menu
(in node)."""
import unittest

from tests.test_card_dish_choice import STAGE
from tests.test_card_startup import NODE
from tests.test_card_timer_sheet import go

SIDES = STAGE + r"""
El.prototype.addEventListener = function (ev, fn) {         // several listeners of one field
  const before = this.on[ev]; this.on[ev] = before ? (e) => { before(e); fn(e); } : fn;
};
Object.defineProperty(El.prototype, "parentNode", { get() { return this.parent; } });
let active = null;        // like a browser: nothing switched off or taken out has the focus
Object.defineProperty(root, "activeElement", {
  get: () => (active && !active.disabled && active.isConnected ? active : null),
  set(x) { if (!x.disabled) active = x; } });
// every focus of the card that may move the page, and what it brings into view on purpose
const moved = [], inView = [], focus = El.prototype.focus;
El.prototype.focus = function (o) { if (!o || !o.preventScroll) moved.push(this); return focus.call(this, o); };
El.prototype.scrollIntoView = function (o) { inView.push(o.block); };
const list = () => ({ revision: "1", sides: [
  { emoji: "🍚", name: "Rice", amount: "75 g" }, { emoji: "", name: "Salad", amount: "" },
  { emoji: "🥔", name: "Potatoes", amount: "250 g" }] });
const open = (o = {}) => {
  const c = stage({ _courseDay: (d) => d, said: [], _message(m, red) { this.said.push([m, !!red]); },
    _run: (act) => act().catch(() => null), answer: () => ({}),
    _api: async function (path, data) { if (!data) { if (this.down) throw new Error("down"); return list(); }
      this.sent.push([path, JSON.parse(JSON.stringify(data))]); return this.answer(data); }, ...o });
  const level = el("div", "level"); level.append(c.dialog); top.append(level);
  return c;
};
const texts = (c, box) => c.dialog.querySelector(box).children.map((x) => x.textContent);
const type = (x, value) => { x.value = value; x.on.input(); };
const names = (c) => c.dialog.querySelectorAll(".act-name").map((x) => x.value);
const press = (c, text, n = 0) => c.dialog.querySelectorAll("button").filter((b) => b.textContent === text)[n].act();
const settle = () => wait(5);
"""


@unittest.skipUnless(NODE, "node not installed")
class CardSides(unittest.TestCase):
    def test_buttons_between_search_and_recipes(self):
        r = go(SIDES + r"""
const c = open(); await c._courseChoose({ date: "d" }, "side"); await settle();
const all = texts(c, ".ready-sides"), shown = c.dialog.querySelector(".course-list").children.length;
const hint = c.dialog.querySelector(".filter-hint").textContent;
type(c.dialog.querySelector("input"), "SAL"); const some = texts(c, ".ready-sides");
c.dialog.querySelector(".ready-sides").children[0].act(); await settle();
press(c, "✓ Add as text"); await settle();
const starter = open(); await starter._courseChoose({ date: "d" }, "starter");
const off = open({ down: true }); await off._courseChoose({ date: "d" }, "side"); await settle();
console.log(JSON.stringify([all, some, shown, hint, c.sent, !!starter.dialog.querySelector(".ready-sides"),
  texts(off, ".ready-sides"), off.dialog.querySelector(".course-list").children.length]));
""")
        self.assertEqual(r[:4], [["🍚 Rice", "🍽️ Salad", "🥔 Potatoes"], ["🍽️ Salad"], 124, "124 Recipes"])
        self.assertEqual(r[4], [["course", {"date": "d", "kind": "side", "text": "Salad"}],
                                ["course", {"date": "d", "kind": "side", "text": "SAL"}]])
        self.assertEqual(r[5:], [False, [], 124])

    def test_one_side_for_two_taps(self):
        """Also on two different buttons – and a window opened while the first is under way stays open."""
        r = go(SIDES + r"""
const res = []; let done;
for (const other of [false, true]) {
  const c = open({ closed: 0, _to() { this.closed += 1; },
    answer: () => new Promise((ok) => { done = () => ok({}); }) });
  await c._courseChoose({ date: "d" }, "side"); await settle();
  type(c.dialog.querySelector("input"), " "); const nothing = press(c, "✓ Add as text");
  type(c.dialog.querySelector("input"), "Rice"); const first = press(c, "✓ Add as text");
  press(c, "✓ Add as text"); c.dialog.querySelector(".ready-sides").children[0].act();
  await settle();
  if (other) top.querySelector(".level").replaceChildren(el("div", "f-content"));
  done(); await first; res.push([!!nothing, typeof first.then, c.sent.length, c.closed]);
}
const c = open({ answer: () => { throw new Error("away"); } });
await c._courseChoose({ date: "d" }, "side"); await settle();
for (let i = 0; i < 2; i++) await c.dialog.querySelector(".ready-sides").children[0].act();
console.log(JSON.stringify([...res, c.sent.length]));
""")
        self.assertEqual(r, [[False, "function", 1, 1], [False, "function", 1, 0], 2])     # failed: may be tried again

    def test_the_editor(self):
        r = go(SIDES + r"""
const res = {}, c = open(); await c._sidesConfigure(c.dialog);
press(c, "↓"); press(c, "✕", 2); press(c, "＋ Side"); res.names = names(c);
type(c.dialog.querySelectorAll(".act-name")[2], "Corn");
// drawn again before it was saved: nothing typed is lost
c.dialog.replaceChildren(); await c._sidesConfigure(c.dialog); res.kept = names(c);
c.answer = () => { throw new Error("no name"); }; press(c, "Save"); await settle();
res.failed = [names(c), !!c._sidesDraft];
c.answer = (d) => ({ ...d, revision: "2" }); press(c, "Save"); await settle();
res.saved = [c.sent.at(-1)[1].sides.map((s) => s.name), [...c.said], c._sidesDraft];
// typed on while the save is under way: that stays, and goes out with the new revision
type(c.dialog.querySelectorAll(".act-name")[0], "Kale"); press(c, "Save");
type(c.dialog.querySelectorAll(".act-name")[0], "Kales"); await settle();
res.typed = [names(c)[0], c._sidesDraft.revision];
c.answer = () => ({ ...list(), conflict: true }); press(c, "Save"); await settle();
res.conflict = [names(c), c.said.at(-1), c._sidesDraft];
console.log(JSON.stringify(res));
""")
        self.assertEqual(r["names"], ["Salad", "Rice", ""])
        self.assertEqual(r["kept"], ["Salad", "Rice", "Corn"])
        self.assertEqual(r["failed"], [["Salad", "Rice", "Corn"], True])
        self.assertEqual(r["saved"], [["Salad", "Rice", "Corn"], [["Saved", False]], None])
        self.assertEqual(r["typed"], ["Kales", "2"])
        self.assertEqual(r["conflict"], [["Rice", "Salad", "Potatoes"],
                                         ["Changed by someone else meanwhile – shown again.", True], None])

    def test_one_save_after_the_other(self):
        """Edited and saved, or drawn again, while a save is under way: everything arrives, with the
        revision it needs."""
        r = go(SIDES + r"""
const res = {}, c = open(); let done;
c.answer = (d) => new Promise((ok) => { done = () => ok({ ...d, revision: d.revision + "+" }); });
await c._sidesConfigure(c.dialog);
const save = () => c.dialog.querySelectorAll("button").find((b) => b.textContent === "Save");
type(c.dialog.querySelectorAll(".act-name")[0], "Kale"); press(c, "Save"); await settle();
type(c.dialog.querySelectorAll(".act-name")[1], "Corn"); res.off = save().disabled;
c.dialog.replaceChildren(); const again = c._sidesConfigure(c.dialog); await settle(); res.waits = names(c);
done(); await again; await settle(); res.shown = [names(c), save().disabled];
press(c, "Save"); await settle(); done(); await settle();
res.sent = c.sent.map(([, d]) => [d.revision, d.sides.map((s) => s.name)]); res.said = c.said;
console.log(JSON.stringify(res));
""")
        self.assertEqual(r["off"], True)
        self.assertEqual(r["waits"], [])
        self.assertEqual(r["shown"], [["Kale", "Corn", "Potatoes"], False])
        self.assertEqual(r["sent"], [["1", ["Kale", "Salad", "Potatoes"]], ["1+", ["Kale", "Corn", "Potatoes"]]])
        self.assertEqual(r["said"], [["Saved", False]])

    def test_the_focus_stays_with_the_side(self):
        r = go(SIDES + r"""
const c = open(), seen = []; await c._sidesConfigure(c.dialog);
const on = () => seen.push(root.activeElement.attrs["aria-label"] || root.activeElement.textContent);
press(c, "↓", 0); on(); root.activeElement.act(); on();
press(c, "✕", 0); on(); press(c, "✕", 1); on(); press(c, "✕", 0); on();
console.log(JSON.stringify([seen, names(c), moved.length, [...new Set(inView)]]));
""")
        # at the end “down” has nowhere to go: the button beside it; the last row removed: “＋ Side”
        self.assertEqual(r, [["Move down: Rice", "Move up: Rice", "Remove: Potatoes", "Remove: Potatoes",
                              "＋ Side"], [], 0, ["nearest"]])

    def test_the_focus_stays_when_the_list_comes_back(self):
        r = go(SIDES + r"""
El.prototype.setSelectionRange = function (...at) { this.at = at; };
let still = 0; const seen = [], c = open({ loads: 0, _load() { this.loads += 1; } }); await c._sidesConfigure(c.dialog);
const on = () => { const a = root.activeElement; seen.push([a.attrs["aria-label"] || a.textContent, a.value,
  a.at || null, a.isConnected]); };
const back = async (sides, conflict) => {
  c.answer = () => ({ revision: "2", sides, conflict }); moved.length = 0; press(c, "Save"); await settle(); on();
  still += moved.length; };
const third = c.dialog.querySelectorAll(".act-name")[2];
Object.assign(third, { selectionStart: 2, selectionEnd: 3 }).focus();
await back(list().sides); await back(list().sides.slice(0, 2), true); await back([], true);
const save = c.dialog.querySelectorAll("button").find((b) => b.textContent === "Save");
save.disabled = false; save.focus(); await back(list().sides);                            // saved: “Save” is off
save.disabled = false; save.focus(); c.answer = () => { throw new Error("away"); };
press(c, "Save"); await settle(); on();
c.dialog.querySelectorAll("button").filter((b) => b.textContent === "↓")[1].focus();      // off in the last row
await back(list().sides.slice(0, 2), true);
// somebody who has gone on to a field, or tapped “Save” without a focus, is not taken away from there
const first = c.dialog.querySelectorAll(".act-name")[0], kept = []; let done;
c.answer = () => new Promise((ok) => { done = () => ok({ conflict: true, ...list() }); });
for (const start of [save, null]) {
  active = null; save.disabled = false; if (start) start.focus();
  press(c, "Save"); if (start) first.focus(); done(); await settle();
  const a = root.activeElement; kept.push(a && (a.attrs["aria-label"] || a.textContent));
}
console.log(JSON.stringify([seen, c.loads, kept, still]));
""")
        self.assertEqual(r[0], [["Name", "Potatoes", [2, 3], True], ["Name", "Salad", [None, None], True],
                                ["＋ Side", "", [None, None], True], ["＋ Side", "", [None, None], True],
                                ["Save", "", None, True], ["Move up: Salad", "", [None, None], True]])
        self.assertEqual(r[2], ["Name", None])
        self.assertEqual(r[3], 0)            # nothing scrolls when an answer comes in
        self.assertEqual(r[1], 5 + 2)        # the plan with the signs comes anew after every save that worked

    def test_the_editor_without_the_list(self):
        r = go(SIDES + r"""
const c = open({ down: true }); await c._sidesConfigure(c.dialog);
console.log(JSON.stringify([c.dialog.querySelector(".act-list").children[0].textContent, names(c)]));
""")
        self.assertEqual(r, ["Could not load the side dishes.", []])

    def test_signs_in_the_menu(self):
        r = go(SIDES + r"""
const seen = [], _imageBox = (g) => { seen.push(g.emoji); return el("div", "mini"); };
const c = Object.defineProperty(open({ _imageBox }), "_may", { value: true });
const [menu] = c._menu({ date: "d", suggestions: [],
  courses: [{ id: 1, kind: "side", title: "Rice", emoji: "🍚" }] }, true);
console.log(JSON.stringify([seen, menu.querySelector(".g-name").textContent,
  menu.querySelector(".course-buttons").children.map((b) => b.textContent)]));
""")
        self.assertEqual(r, [["🍚"], "Side: Rice", ["＋ 🥗 Starter", "＋ 🍽️ Side", "＋ 🍰 Dessert"]])

    def test_courses_can_go_from_any_day(self):
        r = go(SIDES + r"""
const side = { id: 1, kind: "side", title: "Rice" }, dish = (activity) => ({ id: 5, recipe_id: 9,
  title: "Leftovers", activity, votes: [], for_it: [], against: [], must: [] });
const out = {};
for (const [name, suggestions] of [["leftovers", [dish(true)]], ["dish", [dish(false)]], ["courses only", []]]) {
  const c = open({ _imageBox: () => el("div", "mini"), _dayName: () => ["Friday", ""],
    _iso: () => "2026-12-30", _before: (x) => x });
  Object.defineProperty(c, "_may", { value: true }); Object.defineProperty(c, "_admin", { value: true });
  c.dialog.append(c._details({ date: "2026-12-31", winner: suggestions.length ? 5 : null, suggestions,
    courses: [side] }));
  const button = (start) => c.dialog.querySelectorAll("button").find((b) => b.textContent.startsWith(start));
  const more = !!c.dialog.querySelector(".course-buttons"), clear = button("🗑 Remove from plan");
  clear.act(); const asked = clear.textContent; clear.act(); await settle();
  c.dialog.querySelector(".g-away").act(); await settle();
  out[name] = [more, !!button("📅"), asked, c.sent];
}
console.log(JSON.stringify(out));
""")
        sent = [["day/empty", {"date": "2026-12-31"}], ["course/away", {"id": 1}]]
        self.assertEqual(r, {"leftovers": [False, True, "Really remove everything from Friday? Leftovers, Rice", sent],
                             "dish": [True, True, "Really remove everything from Friday? Leftovers, Rice", sent],
                             "courses only": [True, True, "Really remove everything from Friday? Rice", sent]})

    def test_a_day_of_leftovers_with_a_side_does_not_say_that_nothing_is_bought(self):
        r = go(SIDES + r"""
const dish = { id: 5, recipe_id: 9, title: "Leftovers", activity: true, for_it: [], must: [], votes: [] };
const c = open({ _imageBox: () => el("div"), _dayName: () => ["Friday", ""], _dayWarning: () => [],
  _avatars: () => el("div"), _details: () => el("div") });
const says = (courses) => c._detailColumn({ date: "d", winner: 5, status: "fixed", suggestions: [dish], courses,
  missing: [] })
  .querySelector(".none-yet").textContent;
console.log(JSON.stringify([says([{ id: 1, kind: "side", title: "Rice" }]), says([])]));
""")
        self.assertEqual(r, ["No cooking on this day", "No cooking on this day – nothing to buy."])

    def test_a_day_of_courses_only_can_be_moved_and_swapped(self):
        r = go(SIDES + r"""
const c = open({ _imageBox: () => el("div", "mini"), _dayName: (d) => [d, ""], _window: () => c.dialog });
Object.defineProperty(c, "_may", { value: true });
const day = (date, suggestions, courses) => ({ date, winner: null, suggestions, courses });
const rice = { id: 1, kind: "side", title: "Rice" }, rejected = { id: 5, title: "Liver" };
c._plan = { days: [day("mon", [], [rice]), day("tue", [], []), day("wed", [], [rice]),
  day("thu", [rejected], [rice])] };
await c._f_move({ date: "mon" });
const lines = c.dialog.querySelectorAll(".meta").map((x) => x.textContent), drag = {};
for (const t of c._plan.days.slice(0, 2)) {
  const box = el("div"); c._draggable(box, t); drag[t.date] = !!box.draggable;
}
console.log(JSON.stringify([lines, drag]));
""")
        self.assertEqual(r, [["still free", "swap with: Rice", "swap with: Liver, Rice"], {"mon": True, "tue": False}])


if __name__ == "__main__":
    unittest.main()
