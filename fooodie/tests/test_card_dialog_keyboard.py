# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: a dialog that closes gives the keyboard back to what opened it, also on a page drawn anew meanwhile."""
import unittest

from tests.test_card_startup import NODE, run

SCRIPT = r"""
class Node {
  constructor(tag, text = "", kids = [], label = null) {
    Object.assign(this, { tagName: tag, own: text, children: kids, label, parentElement: null, live: false });
    for (const k of kids) k.parentElement = this;
  }
  get textContent() { return this.own + this.children.map((k) => k.textContent).join(""); }
  get isConnected() { return this.live || !!(this.parentElement && this.parentElement.isConnected); }
  getAttribute() { return this.label; }
  all() { return this.children.flatMap((k) => [k, ...k.all()]); }
  contains(x) { return x === this || this.all().includes(x); }
  querySelectorAll(s) { return this.all().filter((k) => (s === "[data-date]" ? k.dataset : k.tagName === s)); }
  replaceChildren(...kids) {
    for (const k of this.children) k.parentElement = null;
    this.children = kids; for (const k of kids) k.parentElement = this;
  }
  focus() { focused = this; }
}
let focused = null;
const button = (text, label) => new Node("BUTTON", text, [], label);
const day = (name, dish) => new Node("DIV", name, [button("Vote"), new Node("SPAN", dish), button(dish)]);
const page = (dishes) => ["Mon", "Tue", "Wed"].map((d, n) => day(d, dishes[n]));
const now = page(["Dal", "Dal", "Soup"]);
const box = new Node("CARD", "", now), level = new Node("LEVEL"); box.live = level.live = true;
const c = card({ _cookCalledOff() {}, _tapLater() {} });
const at = (x) => (x ? [box.children.findIndex((k) => k.contains(x)), x.textContent] : null);
const closed = (from, dishes) => {                              // opened by “from”, drawn anew meanwhile, closed
  c.shadowRoot = { activeElement: level, querySelector: (s) => (s === ".card" ? box : level) };
  c._opener = c._placed(from); if (dishes) box.replaceChildren(...page(dishes));
  focused = null; c._to(); return at(focused);
};
const pick = (n, k) => box.children[n].children[k];
const out = {
  same: closed(pick(1, 2)), redrawn: closed(pick(1, 0), ["Dal", "Dal", "Soup"]),
  second: closed(pick(1, 2), ["Dal", "Dal", "Soup"]),
  renamed: closed(pick(2, 2), ["Dal", "Dal", "Curry"]), shorter: null, nothing: null, elsewhere: null,
};
// a dialog that changed its own row: not the button of another row that is named alike
box.replaceChildren(...page(["Dal", "Dal", "Soup"])); out.changed = closed(pick(1, 2), ["Dal", "Curry", "Soup"]);
box.replaceChildren(...page(["Dal", "Dal", "Soup"])); out.vote = closed(pick(1, 0), ["Dal", "Curry", "Soup"]);
box.replaceChildren(...page(["Dal", "Dal", "Soup"]));
// a hint above the days that comes or goes, while the day was given another dish
const dated = (dishes, hint) => [...(hint ? [new Node("DIV", "1 hint")] : []), ...page(dishes)].map((k) => {
  if (k.own !== "1 hint") k.dataset = { date: k.own };
  return k;
});
box.replaceChildren(...dated(["Dal", "Soup", "Rice"]));
const more = pick(1, 2); c._opener = c._placed(more); box.replaceChildren(...dated(["Dal", "Curry", "Rice"], true));
focused = null; c._to(); out.hint = at(focused);
const less = pick(2, 2); c._opener = c._placed(less); box.replaceChildren(...dated(["Dal", "Pie", "Rice"]));
focused = null; c._to(); out.gone = at(focused);
box.replaceChildren(...page(["Dal", "Dal", "Soup"]));
const last = pick(2, 2); c._opener = c._placed(last); box.replaceChildren(day("Mon", "Dal"));
focused = null; c._to(); out.shorter = at(focused);
c._opener = null; focused = null; c._to(); out.nothing = at(focused);
const window_ = button("In a dialog"); c._placed(window_); out.elsewhere = c._nowThere(window_);
// the hint of the open votes: gone with the last vote
const tab = button("Week"), gone = Object.assign(button("Vote (0)"), { hidden: true }); box.replaceChildren(gone, tab);
c.shadowRoot = { activeElement: level, querySelector: (s) => ({ ".card": box, ".toggle .on": tab })[s] || level };
c._opener = c._placed(gone); focused = null; c._to(); out.hidden = focused && focused.textContent;
console.log(JSON.stringify(out));"""


@unittest.skipUnless(NODE, "Node.js needed")
class KeyboardAfterADialog(unittest.TestCase):
    def test_it_goes_back_to_what_opened_it(self):
        self.assertEqual(run(SCRIPT), {
            "hidden": "Week",
            "same": [1, "Dal"], "redrawn": [1, "Vote"], "second": [1, "Dal"],        # not the one of another day
            "renamed": [2, "Curry"],                                                 # another dish was chosen there
            "changed": [1, "Curry"], "vote": [1, "Vote"],
            "hint": [2, "Curry"], "gone": [1, "Pie"],
            "shorter": None, "nothing": None, "elsewhere": None})
