# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: “Ingredients as before” in the recipe editor takes the fetched subheadings away and nothing else – what was
typed stays, and the editor stays open (independent review, 22.12.2026)."""
import unittest

from tests.test_card_startup import NODE, run

# elements the recipe editor draws into
NODES = r"""class N {
  constructor(tag, cls, text) { Object.assign(this, { tag, text, children: [], value: "", title: "" }); }
  append(...a) { for (const x of a) if (x && typeof x === "object") { x.parentElement = this; this.children.push(x); } }
  after(x) { const p = this.parentElement; x.parentElement = p; p.children.splice(p.children.indexOf(this) + 1, 0, x); }
  replaceChildren(...a) { this.children = []; this.append(...a); }
  remove() { const p = this.parentElement; if (p) p.children = p.children.filter((x) => x !== this); }
  addEventListener(_kind, f) { this.listener = f; }
  focus(how) { focused = [this.value, !!how && how.preventScroll]; card.shadowRoot.activeElement = this; }
  scrollIntoView() { this.scrolled = true; }
  contains(x) { return this === x || this.all().includes(x); }
  all() { return this.children.flatMap((c) => [c, ...c.all()]); }
  querySelectorAll(tag) { return this.all().filter((c) => c.tag === tag); }
  querySelector(tag) { return this.querySelectorAll(tag)[0]; }
}
let focused = null, card = null;
"""


@unittest.skipUnless(NODE, "node not installed")
class HeadingsUndo(unittest.TestCase):
    def test_what_was_typed_stays(self):
        r = run(NODES + r"""
const NOW = ["## M", "a", "b", "## B", "c"], BEFORE = ["a", "b", "c"], out = {};
for (const mode of ["same", "typed", "own twice", "in title", "in field", "refused", "translated", "cancel", "again"]) {
  const target = new N("div"); let sent, closed = 0, kept = null, drawn = null, held = false;
  card = Object.assign(Object.create(Card.prototype), {
    _el: (tag, cls, text) => new N(tag, cls, text), _button: (text, click) => Object.assign(new N("button", null, text), { click }),
    _rcache: {}, _dataState: "old", shadowRoot: { activeElement: null }, _message() {},
    _run: async (f, afterwards = true) => {
      if (afterwards) throw new Error("loaded before the recipe was kept");
      try { return await f(); } catch (e) { return null; }
    },
    _load() { kept = [card._rcache[1] && card._rcache[1].ingredients, card._dataState]; },
    _api: async (path, data) => {
      if (path.endsWith("edit")) { sent = data; if (mode === "refused") held = button("as before").parentElement.inert; return { id: 1 }; }
      if (path.endsWith("translate")) return { title: "T2", ingredients: ["## M", "x"], steps: ["s"] };
      if (mode === "refused") throw new Error("changed since");
      return { id: 1, title: "T", ingredients: BEFORE, steps: ["s"], headings_undo: false };
    } });
  card._recipeEditor(target, { id: 1, title: "T", ingredients: NOW, steps: ["s"], headings_undo: true }, (x) => { closed += 1; drawn = x.ingredients; });
  const inputs = target.querySelectorAll("input"), button = (t) => target.querySelectorAll("button").find((b) => String(b.text).includes(t));
  inputs[0].value = "New"; target.querySelector("textarea").value = "my step";
  if (mode === "typed") { inputs.find((i) => i.value === "a").value = "2 a"; inputs.find((i) => i.value === "## B").value = "## Mine"; }
  const at = (v) => target.querySelectorAll("input").find((i) => i.value === v);
  if (mode === "own twice") {
    const row = new N("div"), own = new N("input"); own.value = "## B"; row.append(own); at("a").parentElement.parentElement.children.unshift(row);
  }
  card.shadowRoot.activeElement = mode === "in title" ? inputs[0] : mode === "in field" ? at("b") : button("as before");
  focused = null;
  if (mode === "translated") { await button("Translate").listener(); out[mode] = !!button("as before"); continue; }
  if (mode === "cancel") { const u = button("as before").click(); await button("Cancel").click(); await u; out[mode] = [closed, drawn]; continue; }
  await button("as before").click();
  if (mode === "again") {                      // the fetched headings typed in once more after the undo
    const list = target.querySelectorAll("input").filter((i) => ["a", "b", "c"].includes(i.value)).map((i) => i.parentElement);
    for (const [row, x] of [[list[0], "## M"], [list[2], "## B"]]) {
      const own = new N("div"), field = new N("input"), all = row.parentElement; field.value = x; own.append(field); own.parentElement = all;
      all.children.splice(all.children.indexOf(row), 0, own);
    }
    await button("Save").click(); out[mode] = [sent.ingredients, sent.ingredients_seen]; continue;
  }
  const state = [closed, !!button("as before"), focused, kept];
  await button("Save").click();
  out[mode] = [...state, sent.title, sent.steps, sent.ingredients || null, held];
}
console.log(JSON.stringify(out));
""")
        drawn = [["a", "b", "c"], None]                     # the cache has the old list before everything is drawn anew
        self.assertEqual(r, {"same": [0, False, ["a", True], drawn, "New", ["my step"], None, False],            # as stored after the undo: not sent
                             "typed": [0, False, ["2 a", True], drawn, "New", ["my step"], ["2 a", "b", "## Mine", "c"], False],
                             "own twice": [0, False, ["## B", True], drawn, "New", ["my step"], ["## B", "a", "b", "c"], False],
                             "in title": [0, False, None, drawn, "New", ["my step"], None, False],
                             "in field": [0, False, ["b", True], drawn, "New", ["my step"], None, False],
                             "refused": [0, True, None, None, "New", ["my step"], None, True],      # not changed: not sent
                             "translated": False, "cancel": [1, ["a", "b", "c"]],
                             "again": [["## M", "a", "b", "## B", "c"], ["a", "b", "c"]]})

    def test_no_answer_to_a_save(self):
        """It may be stored all the same: open voting windows ask for their warnings again."""
        r = run(NODES + r"""
const out = []; let asks = 0;
for (const label of ["Save", "as before"]) {
  const target = new N("div");
  card = Object.assign(Object.create(Card.prototype), {
    _el: (tag, cls, text) => new N(tag, cls, text),
    _button: (text, click) => Object.assign(new N("button", null, text), { click }),
    _rcache: {}, shadowRoot: { activeElement: null }, _message() {}, _load() {}, _marksChanged() { asks += 1; },
    _run: async () => null, _api: async () => null });
  const recipe = { id: 1, title: "T", ingredients: ["## M", "a"], steps: ["s"], headings_undo: true };
  card._recipeEditor(target, recipe, () => {});
  await target.querySelectorAll("button").find((b) => String(b.text).includes(label)).click(); out.push(asks);
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [1, 2])


if __name__ == "__main__":
    unittest.main()
