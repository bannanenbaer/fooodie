# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: choosing a dish – every recipe can be reached, in the same order as on the recipes page (run in node)."""
import unittest

from tests.test_card_startup import NODE
from tests.test_card_timer_sheet import go

STAGE = r"""
El.prototype.replaceChildren = function (...k) { for (const x of [...this.children]) x.remove(); this.append(...k); };
globalThis.requestAnimationFrame = () => {};
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
// 124 recipes, sorted by name as the server sends them; every fourth without meat
const recipes = Array.from({ length: 124 }, (_, i) => ({ id: i, title: `Dish ${String(i).padStart(3, "0")}`, zt: "", meat: i % 4 ? "meat" : null,
  f: i % 4 ? [] : ["light"], created: i === 90 ? 999 : i, times: i === 100 ? 9 : 0, last_used: i === 110 ? null : `2026-01-${10 + (i % 20)}` }));
const stage = (o = {}) => {
  const dialog = el("div", "f-content"); top.replaceChildren(dialog);
  const c = timers(Object.assign({
    dialog, sent: [], kept: [], _rsort: "az", _dayName: () => ["Friday", "1.1."], _plan: { days: [{ date: "d", suggestions: [] }] }, _manual: { choice: {} },
    _button: (text, act, cls) => { const b = el("button", cls, text); b.act = act; return b; },
    _window: () => dialog, _imageBox: () => el("div", "mini"), _mem(k, v) { this.kept.push([k, v]); }, _message() {}, _to() {}, _render() {}, _show() {},
    _api: async function (path, data) { if (path === "activities") return { activities: [] }; this.sent.push([path, data]); return { id: 1 }; },
    _recipes: async () => recipes, _filterLoad: async () => [{ id: "light", name: "Light" }], _searchLeft: () => el("div", "nothing"),
  }, o));
  return c;
};
const tiles = (c, box) => c.dialog.querySelector(box).children;
const titles = (c, box) => tiles(c, box).map((t) => t.children[1].textContent);
const seg = (c, w) => c.dialog.querySelectorAll(".seg").find((b) => b.dataset.w === w).act();
const field = (c) => c.dialog.querySelectorAll("input").find((x) => x.placeholder === "Search recipes …");
"""


@unittest.skipUnless(NODE, "node not installed")
class DishChoice(unittest.TestCase):
    def test_every_recipe_in_both_dialogs(self):
        r = go(STAGE + r"""
const c = stage(); await c._f_choose({ date: "d" });
const all = titles(c, ".choice-grid"), hint = c.dialog.querySelector(".filter-hint").textContent;
await tiles(c, ".choice-grid")[123].on.click();
const m = stage(); await m._f_manual_choice({ date: "d" });
tiles(m, ".small-grid")[123].on.click();
console.log(JSON.stringify([all.length, all.at(-1), hint, c.sent, tiles(m, ".small-grid").length, m._manual.choice.d.id]));
""")
        self.assertEqual(r, [124, "Dish 123", "124 Recipes", [
            ["suggestion", {"date": "d", "recipe_id": 123, "change": False, "note": None}]], 124, 123])

    def test_the_order_of_the_recipes_page(self):
        r = go(STAGE + r"""
const res = {};
for (const [name, open, box] of [["choose", "_f_choose", ".choice-grid"], ["manual", "_f_manual_choice", ".small-grid"]]) {
  const c = stage({ _rsort: "new" }); await c[open]({ date: "d" });
  res[name] = [titles(c, box).slice(0, 2)];
  for (const w of ["often", "long", "az"]) { seg(c, w); res[name].push(titles(c, box).slice(0, 2)); }
  res.kept = c.kept;
}
console.log(JSON.stringify(res));
""")
        orders = [["Dish 090", "Dish 123"], ["Dish 100", "Dish 000"], ["Dish 110", "Dish 000"], ["Dish 000", "Dish 001"]]
        self.assertEqual(r["choose"], orders)
        self.assertEqual(r["manual"], orders)
        self.assertEqual(r["kept"], [["sorting", "often"], ["sorting", "long"], ["sorting", "az"]])

    def test_search_filter_and_order_together(self):
        r = go(STAGE + r"""
const c = stage({ _rsort: "new" }); await c._f_choose({ date: "d" });
c.dialog.querySelector(".filter-chip").act();
const light = titles(c, ".choice-grid");
field(c).value = "dish 12"; field(c).on.input(); await wait(200);
const both = titles(c, ".choice-grid");
field(c).value = "nothing like it"; field(c).on.input(); await wait(200);
console.log(JSON.stringify([light.length, light[0], both, c.dialog.querySelector(".choice-grid").children[0].className]));
""")
        self.assertEqual(r[:2], [31, "Dish 120"])
        self.assertEqual(r[2], ["Dish 120", "Dish 112", "Dish 012"])
        self.assertEqual(r[3], "nothing")


if __name__ == "__main__":
    unittest.main()
