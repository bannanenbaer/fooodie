# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the five stars in the opened recipe – your last rating, changed or taken back there, and the average of all."""
import unittest

from tests.test_card_startup import NODE, run

RATE = r"""
const node = (tag, cls, text) => ({ tag, cls: cls || "", text: text || "", kids: [], attr: {},
  append(...x) { x.forEach((k) => { k.parent = this; }); this.kids.push(...x); }, setAttribute(k, v) { this.attr[k] = v; },
  replaceWith(x) { x.parent = this.parent; this.parent.kids = this.parent.kids.map((k) => (k === this ? x : k)); },
  contains(x) { return all(this).includes(x); }, focus() { root.activeElement = this; },
  querySelectorAll() { return all(this).filter((k) => k.tag === "button"); },
  set textContent(v) { this.text = v; }, set className(v) { this.cls = v; } });
const all = (n) => n.kids.flatMap((k) => [k, ...all(k)]);
const root = { activeElement: null };
const make = (may, answer) => {
  const log = [];
  const c = card({ _rcache: { 7: "kept" }, _rz: "kept", _dataState: "kept", shadowRoot: root, _el: node, _iso: () => "2026-12-23",
    _message: (t) => log.push(t), _run: async (f) => { try { return await f(); } catch { return null; } },
    _button: (t, f, cls) => { const b = node("button", cls, t); b.press = f; return b; },
    _api: async (p, d) => { log.push([p, d.date, d.stars]); await 0; if (!answer) throw new Error("refused"); return answer; } });
  Object.defineProperty(c, "_may", { value: may });
  return { c, log, kept: () => [c._rz, c._dataState, 7 in c._rcache] };
};
const look = (n) => all(n).filter((k) => !k.kids.length && k.tag !== "button").map((k) => k.text)
  .concat(all(n).filter((k) => k.tag === "button").map((k) => k.text).join(""));
const out = {};
const mine = { average: 3.5, count: 2, mine: { stars: 4, date: "2026-12-01" } };
const show = (may, r) => { const x = make(may, null).c._rating(r); return x && look(x); };
out.shown = [show(true, { id: 7, rating: mine }), show(true, { id: 7, rating: { average: 4, count: 1, mine: mine.mine } }),
  show(true, { id: 7, rating: { average: null, count: 0, mine: null } }), show(false, { id: 7, rating: mine })];
out.none = [show(false, { id: 7, rating: { average: null, count: 0, mine: null } }), show(true, { id: 7 }),
  show(true, { rating: mine }), show(true, { id: 7, status: "preview", rating: mine })];
for (const [name, rating, star, answer] of [
  ["changed", mine, 2, { average: 2.5, count: 2, mine: { stars: 2, date: "2026-12-01" } }],
  ["taken back", mine, 4, { average: 3, count: 1, mine: null }],
  ["first", { average: null, count: 0, mine: null }, 5, { average: 5, count: 1, mine: { stars: 5, date: "2026-12-23" } }],
  ["refused", mine, 2, null]]) {
  const { c, log, kept } = make(true, answer), r = { id: 7, rating }, box = node("div"), row = c._rating(r);
  box.append(row);
  const stars = row.querySelectorAll(), b = stars[star - 1];
  if (name !== "first") b.focus(); else root.activeElement = null;
  await Promise.all([b.press(), stars[0].press()]);                 // the second tap comes while the first is being saved
  const now = box.querySelectorAll();
  out[name] = [log, look(box), kept(), now.indexOf(root.activeElement), now.map((k) => k.attr["aria-pressed"]).indexOf("true"), r.rating === (answer || mine)];
}
out.label = make(true, null).c._stars(7, "2026-12-23", 0).kids[2].attr["aria-label"];
console.log(JSON.stringify(out));"""


@unittest.skipUnless(NODE, "Node.js needed")
class RatingInTheRecipe(unittest.TestCase):
    def test_shown_changed_and_taken_back(self):
        r = run(RATE)
        self.assertEqual(r["shown"], [["Your rating", "Average: 3.5 ★ (2)", "★★★★☆"],
                                      ["Your rating", "★★★★☆"],                        # only yours: the average would repeat it
                                      ["Your rating", "☆☆☆☆☆"],
                                      ["Average: 3.5 ★ (2)", ""]])                          # who may only look sees the average
        self.assertEqual(r["none"], [None] * 4)            # nothing to show, an older server, not stored, a preview
        gone = [None, None, False]                         # lists and the kept recipe are read again
        self.assertEqual(r["changed"], [[["rating", "2026-12-01", 2], "2 ★ saved"],
                                        ["Your rating", "Average: 2.5 ★ (2)", "★★☆☆☆"], gone, 1, 1, True])
        self.assertEqual(r["taken back"], [[["rating", "2026-12-01", 0], "Rating removed"],
                                           ["Your rating", "Average: 3 ★ (1)", "☆☆☆☆☆"], gone, 3, -1, True])
        self.assertEqual(r["first"], [[["rating", "2026-12-23", 5], "5 ★ saved"], ["Your rating", "★★★★★"], gone, -1, 4, True])
        self.assertEqual(r["refused"], [[["rating", "2026-12-01", 2]], ["Your rating", "Average: 3.5 ★ (2)", "★★★★☆"],
                                        ["kept", "kept", True], 1, 3, True])
        self.assertEqual(r["label"], "3 of 5 stars")


if __name__ == "__main__":
    unittest.main()
