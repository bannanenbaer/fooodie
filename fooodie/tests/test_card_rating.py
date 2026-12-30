# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the five stars in the opened recipe – your last rating, changed or taken back there, and the average of all."""
import unittest

from tests.test_card_startup import NODE, run

NODES = r"""
const node = (tag, cls, text) => ({ tag, cls: cls || "", text: text || "", kids: [], attr: {}, style: {}, classList: { add() {} },
  append(...x) { x.forEach((k) => { k.parent = this; }); this.kids.push(...x); }, setAttribute(k, v) { this.attr[k] = v; },
  replaceChildren(...x) { this.kids = []; this.append(...x); }, addEventListener() {},
  replaceWith(x) { x.parent = this.parent; this.parent.kids = this.parent.kids.map((k) => (k === this ? x : k)); },
  remove() { this.parent.kids = this.parent.kids.filter((k) => k !== this); },
  get children() { return this.kids; }, contains(x) { return all(this).includes(x); }, focus() { root.activeElement = this; },
  querySelectorAll(s) { return all(this).filter((k) => k.cls.split(" ").includes(s.slice(1))); },
  set textContent(v) { this.text = v; }, set className(v) { this.cls = v; } });
const all = (n) => n.kids.flatMap((k) => [k, ...all(k)]);
const root = node("root"); root.activeElement = null;
const settle = async () => { for (let i = 0; i < 40; i++) await 0; };
const stars = (n) => all(n).filter((k) => k.cls.startsWith("star") && k.tag === "button");
const make = (may, answers) => {
  const log = [];
  const c = card({ _rcache: { 7: "kept" }, _rz: "kept", _dataState: "kept", shadowRoot: root, _el: node, _iso: () => "2026-12-23",
    _message: (t) => log.push(t), _load() { log.push("load"); }, _run: async (f) => { try { return await f(); } catch { return null; } },
    _button: (t, f, cls) => Object.assign(node("button", cls, t), { press: f, dataset: {} }),
    _api: async (p, d) => { log.push([p, d.date, d.stars]); await 0; const a = answers.shift(); if (!a) throw new Error("refused"); return a; } });
  c.may = may; Object.defineProperty(c, "_may", { get: () => c.may });
  return { c, log, kept: () => [c._rz, c._dataState, 7 in c._rcache] };
};
const look = (n) => all(n).filter((k) => k.cls === "small").map((k) => k.text).concat(stars(n).map((k) => k.text).join(""));
const mine = { average: 3.5, count: 2, mine: { stars: 4, date: "2026-12-01" } };
"""

RATE = NODES + r"""
const out = {};
const show = (may, r) => { const x = make(may, []).c._rating(r); return x && look(x); };
out.shown = [show(true, { id: 7, rating: mine }), show(true, { id: 7, rating: { average: 4, count: 1, mine: mine.mine } }),
  show(true, { id: 7, rating: { average: null, count: 0, mine: null } }), show(false, { id: 7, rating: mine })];
out.none = [show(false, { id: 7, rating: { average: null, count: 0, mine: null } }), show(true, { id: 7 }),
  show(true, { rating: mine }), show(true, { id: 7, status: "preview", rating: mine })];
const none = { average: null, count: 0, mine: null }, x = (average, count) => ({ average, count, mine: null });
for (const [name, rating, taps, answers, away] of [
  ["changed", mine, [2], [x(2.5, 2)]], ["taken back", mine, [4], [x(3, 1)]], ["first", none, [5], [x(5, 1)]], ["refused", mine, [2], []],
  ["corrected at once", mine, [3, 1, 2], [x(3, 2), x(2.5, 2)]], ["no longer allowed", none, [5], [x(null, 0)], true],
  ["given with two taps", none, [5, 5], [x(5, 1), x(null, 0)]], ["taken back with two taps", mine, [4, 4], [x(3, 1), x(3.5, 2)]]]) {
  const { c, log, kept } = make(true, answers), r = { id: 7, rating }, other = { id: 8, rating: mine };
  root.replaceChildren(); root.append(c._rating(r), c._rating(other));
  const b = stars(root.kids[0]);
  root.activeElement = null; if (name !== "first") b[taps[0] - 1].focus();
  if (away) c.may = false;
  taps.forEach((n) => { if (root.activeElement) b[n - 1].focus(); b[n - 1].press(); }); await settle();
  const now = root.kids.length > 1 ? stars(root.kids[0]) : [];
  out[name] = [log, root.kids.length > 1 ? look(root.kids[0]) : "gone", kept(), now.indexOf(root.activeElement),
    now.map((k) => k.attr["aria-pressed"]).indexOf("true"), (r.rating.mine || {}).date || "", look(root.kids.at(-1)).at(-1)];
}
// taken back, then rated again: the same day, never an older one
const { c, log } = make(true, [x(3, 1), x(4, 2)]);
root.replaceChildren(); root.append(c._rating({ id: 7, rating: mine }));
stars(root)[3].press(); await settle(); stars(root)[4].press(); await settle();
out.again = log.filter((l) => Array.isArray(l));
// given at the end of the cooking mode: the recipe below shows it
root.replaceChildren(); const r = { id: 7, rating: mine }, m = make(true, [x(4.5, 3)]); let told = null;
root.append(m.c._rating(r)); stars(m.c._stars(7, "2026-12-23", 0, (a) => { told = a.count; }))[4].press(); await settle();
out.below = [look(root), r.rating.mine, told];
// the end page of the cooking mode, drawn again after a rating (a step back and forth): what was given stays
const done = { id: 7, rating: mine }, e = make(true, [{ average: 5, count: 3, mine: { stars: 5, date: "2026-12-23" } }]);
const page = () => stars({ kids: [e.c._doneStars(done, null)] }), first = page();
out.done = [first.map((k) => k.text).join("")]; first[4].press(); await settle(); out.done.push(page().map((k) => k.text).join(""));
e.c._plan = { days: [{ date: "2026-12-20", my_stars: { 7: 2 } }] };
out.done.push(stars({ kids: [e.c._doneStars(done, "2026-12-20")] }).map((k) => k.text).join(""));
// a second tap that is refused: its error stays, the first one counts
const f = make(true, [x(3, 2)]); root.replaceChildren(); root.append(f.c._rating({ id: 7, rating: mine }));
const fb = stars(root); fb[2].press(); fb[1].press(); await settle(); out.failed = [f.log, look(root)];
// a second card of the same person has the recipe open, the end of its cooking mode and the plan;
// another person's card stays
const cards = ["Alex", "Alex", "Sam"].map((who) => {
  const tree = node("tree"), y = make(true, [x(4, 2)]); Object.assign(y.c, { _h: {}, shadowRoot: tree });
  Object.defineProperty(y.c, "_who", { value: who });
  Object.defineProperty(y.c, "isConnected", { value: true }); y.c._timerPage().cards.add(y.c);
  const open = { id: 7, rating: mine }; y.c._cookRecipe = { id: 7, rating: mine };
  tree.append(y.c._rating(open), y.c._doneStars(y.c._cookRecipe, "2026-12-01"),
    y.c._stars(7, "2026-12-02", 1), y.c._stars(8, "2026-12-01", 1));
  tree.activeElement = null; return { ...y, tree, open };
});
stars(cards[0].tree)[1].press(); await settle();
out.others = cards.map((y) => [stars(y.tree).map((k) => k.text).join("").match(/.{5}/g),
  y.log.at(-1) || "", y.c._cookRecipe.rating.average]);
for (const y of cards) y.c._timerPage().cards.delete(y.c);
// two cards of one person: the second rating is sent only when the first is answered, so Fooodie keeps the last one
const slow = {}, both = ["first", "second"].map((which) => {
  const tree = node("tree"), y = make(true, []); Object.assign(y.c, { _h: {}, shadowRoot: tree });
  Object.defineProperty(y.c, "isConnected", { value: true }); y.c._timerPage().cards.add(y.c);
  y.c._api = () => new Promise((ok) => { slow[which] = ok; });
  tree.append(y.c._stars(9, "2026-12-03", 0)); tree.activeElement = null; return { ...y, tree };
});
stars(both[0].tree)[1].press(); await settle(); stars(both[1].tree)[4].press(); await settle();
out.waits = Object.keys(slow); slow.first(x(2, 1)); await settle(); slow.second(x(5, 1)); await settle();
out.late = both.map((y) => [stars(y.tree).map((k) => k.text).join(""), y.log.filter((l) => l !== "load")]);
// the second card saves one while the first is busy, whose own is then refused: both show what is saved
out.busy = [];
for (const first of [true, false]) {
  const answers = [];
  for (const y of both) y.c._api = () => new Promise((ok, no) => { answers.push([ok, no]); });
  if (first) { stars(both[0].tree)[0].press(); await settle(); }
  stars(both[0].tree)[2].press(); await settle();
  stars(both[1].tree)[1].press(); await settle(); if (first) { answers[0][0](x(1, 1)); await settle(); }
  if (first) { answers[1][0](x(2, 1)); await settle(); answers[2][1](new Error("no")); }
  else { answers[0][1](new Error("no")); await settle(); answers[1][0](x(2, 1)); }
  await settle();
  out.busy.push(both.map((y) => stars(y.tree).map((k) => k.text).join("")));
}
// one that is never answered holds up the next for a while, not for good
const clock = globalThis.setTimeout, waits = []; globalThis.setTimeout = (f, ms) => { waits.push([f, ms]); return 0; };
const hung = [];
for (const y of both) y.c._api = (p, d) => { hung.push(d.stars); return new Promise(() => {}); };
stars(both[0].tree)[3].press(); await settle(); stars(both[1].tree)[4].press(); await settle(); out.hung = [[...hung]];
waits.find((w) => w[1] === 20000)[0](); await settle(); out.hung.push([...hung]);
// … and when its answer comes after the next one's, the newer stars stay: in both cards, and without a message
const sent = []; for (const y of both) y.log.length = 0;
const rows = both.map((y) => y.c._stars(11, "2026-12-04", 0));
rows.forEach((w, i) => both[i].tree.replaceChildren(w));
for (const y of both) y.c._api = (p, d) => new Promise((ok) => { sent.push([d.order, ok]); });
stars(rows[0])[1].press(); await settle(); stars(rows[1])[4].press(); await settle();
const over = async () => { waits.filter((w) => w[1] === 20000).at(-1)[0](); await settle(); };
await over(); await settle(); sent[1][1]({ ...x(5, 1), stars: 5 }); await settle();
sent[0][1](x(2, 1)); await settle();
out.overtaken = [rows.map((w) => stars(w).map((k) => k.text).join("")),
  both.map((y) => y.log.filter((l) => l !== "load")),
  sent[0][0].page === sent[1][0].page && sent[0][0].number < sent[1][0].number];
// what counts is when a star was tapped, not when its turn came; the card shows the stars Fooodie names
const row = (i, day) => {
  const w = both[i].c._stars(12, day, 0); both[i].tree.replaceChildren(w); both[i].log.length = 0; return w;
};
const text = (...list) => list.map((w) => stars(w).map((k) => k.text).join(""));
let a = row(0, "2026-12-05"), b = row(1, "2026-12-05"); sent.length = 0;
stars(a)[1].press(); await settle(); stars(a)[4].press(); stars(b)[2].press(); await settle();
sent[0][1](x(2, 1)); await settle(); sent[1][1](x(3, 1)); await settle();
sent[2][1]({ ...x(3, 1), stars: 3 }); await settle();
out.tapped = [text(a, b), sent[2][0].number < sent[1][0].number];
// the newer one reached Fooodie, only its answer is missing: the late answer of the older one names its stars
a = row(0, "2026-12-06"); b = row(1, "2026-12-06"); sent.length = 0;
stars(a)[1].press(); await settle(); await over(); stars(b)[4].press(); await settle(); await over();
out.unanswered = [text(a, b), both[0].log.at(-1)];
sent[0][1]({ ...x(5, 1), stars: 5 }); await settle(); out.unanswered.push(text(a, b));
// the same row: a tap waiting behind one that hangs is sent after a while, and its stars stay when that one answers
a = row(0, "2026-12-07"); sent.length = 0;
stars(a)[1].press(); await settle(); stars(a)[4].press(); await settle(); out.row = [sent.length]; await over();
out.row.push(sent.length); sent[0][1](x(2, 1)); await settle(); sent[1][1](x(5, 1)); await settle();
out.row.push(text(a)[0], both[0].log.filter((l) => l !== "load"));
// refused in time: its error is shown; refused after "no answer": nothing more is said
const { _run } = Object.getPrototypeOf(both[0].c); out.refusal = [];
for (const hangs of [false, true]) {
  a = row(0, "2026-12-08"); let refuse; both[0].c._run = _run;
  both[0].c._api = () => new Promise((_, no) => { refuse = no; });
  stars(a)[1].press(); await settle(); if (hangs) await over();
  refuse(new Error("refused")); await settle(); out.refusal.push([...both[0].log]);
}
globalThis.setTimeout = clock;
for (const y of both) y.c._timerPage().cards.delete(y.c);
// a rating saved in one card draws the row of the other anew: the star with the keyboard there keeps it
const two = [0, 1].map(() => {
  const tree = node("tree"), y = make(true, [x(3, 1)]); Object.assign(y.c, { _h: {}, shadowRoot: tree });
  Object.defineProperty(y.c, "isConnected", { value: true }); y.c._timerPage().cards.add(y.c);
  tree.append(y.c._rating({ id: 7, rating: mine })); tree.activeElement = null; return { ...y, tree };
});
two[1].tree.activeElement = stars(two[1].tree)[2]; root.activeElement = null;
all(two[1].tree).forEach((k) => { k.focus = null; });
const focus = []; two[1].c._el = (...a) => { const k = node(...a); k.focus = () => focus.push(k); return k; };
two[1].c._button = (t, f, cls) => Object.assign(node("button", cls, t), {
  press: f, dataset: {}, focus() { focus.push(this); },
});
stars(two[0].tree)[1].press(); await settle();
out.focus = [focus.length, stars(two[1].tree).indexOf(focus[0])];
for (const y of two) y.c._timerPage().cards.delete(y.c);
out.label = make(true, []).c._stars(7, "2026-12-23", 0).kids[2].attr["aria-label"];
console.log(JSON.stringify(out));"""

VIEW = NODES + r"""
const { c } = make(true, []), box = node("div");
Object.assign(c, { _imageBox: () => node("i"), _imageField: () => node("i"), _classification: () => node("i"), _filterTags: () => node("i"),
  _myPreferences: async () => [], _portionsChoice: () => node("i"), _factor: () => 1, _notes: () => node("i") });
c._recipeView(box, { id: 7, title: "Dal", ingredients: [], steps: [], rating: mine });
console.log(JSON.stringify(all(box).filter((k) => k.cls === "row rate").map(look)));"""


@unittest.skipUnless(NODE, "Node.js needed")
class RatingInTheRecipe(unittest.TestCase):
    def test_the_recipe_shows_it(self):
        self.assertEqual(run(VIEW), [["Your rating", "Average: 3.5 ★ (2)", "★★★★☆"]])

    def test_shown_changed_and_taken_back(self):
        r = run(RATE)
        self.assertEqual(r["shown"], [["Your rating", "Average: 3.5 ★ (2)", "★★★★☆"],
                                      ["Your rating", "★★★★☆"],                        # only yours: the average would repeat it
                                      ["Your rating", "☆☆☆☆☆"],
                                      ["Average: 3.5 ★ (2)", ""]])                          # who may only look sees the average
        self.assertEqual(r["none"], [None] * 4)            # nothing to show, an older server, not stored, a preview
        gone, day, other = [None, None, False], "2026-12-01", "★★★★☆"        # lists are read again; another recipe stays as it is
        self.assertEqual(r["changed"], [[["rating", day, 2], "2 ★ saved", "load"], ["Your rating", "Average: 2.5 ★ (2)", "★★☆☆☆"],
                                        gone, 1, 1, day, other])
        self.assertEqual(r["taken back"], [[["rating", day, 0], "Rating removed", "load"], ["Your rating", "Average: 3 ★ (1)", "☆☆☆☆☆"],
                                           gone, 3, -1, day, other])
        self.assertEqual(r["first"], [[["rating", "2026-12-23", 5], "5 ★ saved", "load"], ["Your rating", "★★★★★"], gone, -1, 4,
                                      "2026-12-23", other])
        self.assertEqual(r["refused"], [[["rating", day, 2]], ["Your rating", "Average: 3.5 ★ (2)", "★★★★☆"],
                                        ["kept", "kept", True], 1, 3, day, other])
        # taps while the first one is being saved: the last one counts
        self.assertEqual(r["corrected at once"][0], [["rating", day, 3], ["rating", day, 2], "2 ★ saved", "load"])
        self.assertEqual(r["corrected at once"][1], ["Your rating", "Average: 2.5 ★ (2)", "★★☆☆☆"])
        self.assertEqual(r["corrected at once"][3], 1)                       # the focus stays on the star tapped last
        self.assertEqual(r["no longer allowed"][1], "gone")
        self.assertEqual(r["failed"], [[["rating", day, 3], ["rating", day, 2], "load"],
                                       ["Your rating", "Average: 3 ★ (2)", "★★★☆☆"]])
        self.assertEqual(r["waits"], ["first"])
        self.assertEqual(r["late"], [["★★★★★", ["2 ★ saved"]], ["★★★★★", ["5 ★ saved"]]])
        self.assertEqual(r["focus"], [1, 2])
        self.assertEqual(r["hung"], [[4], [4, 5]])
        five, silent = "★★★★★", "Fooodie gave no answer."
        self.assertEqual(r["overtaken"], [[five] * 2, [[silent], ["5 ★ saved"]], True])
        self.assertEqual(r["tapped"], [["★★★☆☆"] * 2, True])
        self.assertEqual(r["unanswered"], [["☆☆☆☆☆"] * 2, silent, [five] * 2])
        self.assertEqual(r["row"], [1, 2, five, ["5 ★ saved"]])
        self.assertEqual(r["refusal"], [["refused"], [silent]])
        self.assertEqual(r["busy"], [["★★☆☆☆"] * 2, ["☆☆☆☆☆"] * 2])        # (the same star again: taken back)
        two, one, four = "★★☆☆☆", "★☆☆☆☆", "★★★★☆"
        self.assertEqual(r["others"], [[[two, two, one, one], "load", 4], [[two, two, one, one], "load", 4],
                                       [[four, four, one, one], "", 3.5]])
        self.assertEqual(r["given with two taps"][0], [["rating", "2026-12-23", 5], "5 ★ saved", "load"])
        self.assertEqual(r["taken back with two taps"][0], [["rating", day, 0], "Rating removed", "load"])
        self.assertEqual(r["done"], ["☆☆☆☆☆", "★★★★★", "★★☆☆☆"])
        self.assertEqual(r["again"], [["rating", day, 0], ["rating", day, 5]])
        self.assertEqual(r["below"], [["Your rating", "Average: 4.5 ★ (3)", "★★★★★"], {"stars": 5, "date": "2026-12-23"}, 3])
        self.assertEqual(r["label"], "3 of 5 stars")


if __name__ == "__main__":
    unittest.main()
