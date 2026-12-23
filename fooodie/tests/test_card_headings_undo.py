# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: “Ingredients as before” in the recipe editor takes the fetched subheadings away and nothing else – what was
typed stays, and the editor stays open (independent review, 22.12.2026)."""
import unittest

from tests.test_card_startup import NODE, run


@unittest.skipUnless(NODE, "node not installed")
class HeadingsUndo(unittest.TestCase):
    def test_what_was_typed_stays(self):
        r = run(r"""
class N {
  constructor(tag, cls, text) { Object.assign(this, { tag, text, children: [], value: "", title: "" }); }
  append(...a) { for (const x of a) if (x && typeof x === "object") { x.parentElement = this; this.children.push(x); } }
  after(x) { const p = this.parentElement; x.parentElement = p; p.children.splice(p.children.indexOf(this) + 1, 0, x); }
  replaceChildren(...a) { this.children = []; this.append(...a); }
  remove() { const p = this.parentElement; if (p) p.children = p.children.filter((x) => x !== this); }
  addEventListener() {}
  focus() { focused = this.value; }
  all() { return this.children.flatMap((c) => [c, ...c.all()]); }
  querySelectorAll(tag) { return this.all().filter((c) => c.tag === tag); }
  querySelector(tag) { return this.querySelectorAll(tag)[0]; }
}
let focused = null;
const NOW = ["## M", "a", "b", "## B", "c"], BEFORE = ["a", "b", "c"], out = {};
for (const mode of ["same", "typed", "refused"]) {
  const target = new N("div"); let sent, closed = 0;
  const card = Object.assign(Object.create(Card.prototype), {
    _el: (tag, cls, text) => new N(tag, cls, text), _button: (text, click) => Object.assign(new N("button", null, text), { click }),
    _rcache: {}, _message() {}, _run: async (f) => { try { return await f(); } catch (e) { return null; } },
    _api: async (path, data) => {
      if (!path.endsWith("headings_undo")) { sent = data; return { id: 1 }; }
      if (mode === "refused") throw new Error("changed since");
      return { id: 1, title: "T", ingredients: BEFORE, steps: ["s"], headings_undo: false };
    } });
  card._recipeEditor(target, { id: 1, title: "T", ingredients: NOW, steps: ["s"], headings_undo: true }, () => { closed += 1; });
  const inputs = target.querySelectorAll("input"), button = (t) => target.querySelectorAll("button").find((b) => String(b.text).includes(t));
  inputs[0].value = "New"; target.querySelector("textarea").value = "my step";
  if (mode === "typed") { inputs.find((i) => i.value === "a").value = "2 a"; inputs.find((i) => i.value === "## B").value = "## Mine"; }
  focused = null;
  await button("as before").click();
  const state = [closed, !!button("as before"), focused];
  await button("Save").click();
  out[mode] = [...state, sent.title, sent.steps, sent.ingredients];
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, {"same": [0, False, "a", "New", ["my step"], ["a", "b", "c"]],
                             "typed": [0, False, "2 a", "New", ["my step"], ["2 a", "b", "## Mine", "c"]],
                             "refused": [0, True, None, "New", ["my step"], ["## M", "a", "b", "## B", "c"]]})


if __name__ == "__main__":
    unittest.main()
