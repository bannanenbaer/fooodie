# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: choosing a dish – every recipe can be reached, in the same order as on the recipes page (run in node)."""
import unittest

from tests.test_card_startup import NODE
from tests.test_card_timer_sheet import go

STAGE = r"""
El.prototype.replaceChildren = function (...k) { for (const x of [...this.children]) x.remove(); this.append(...k); };
El.prototype.closest = function (sel) { return this.matches(sel) ? this : this.parent && this.parent.closest(sel); };
globalThis.requestAnimationFrame = () => {};
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
// 124 recipes, sorted by name as the server sends them; every fourth without meat
const recipes = Array.from({ length: 124 }, (_, i) => ({ id: i, title: `Dish ${String(i).padStart(3, "0")}`, zt: "",
  meat: i % 4 ? "meat" : null, f: i % 4 ? [] : ["light"], created: i === 90 ? 999 : i, times: i === 100 ? 9 : 0,
  last_used: i === 110 ? null : `2026-01-${10 + (i % 20)}` }));
const byName = JSON.stringify(recipes);
const stage = (o = {}) => {
  const dialog = el("div", "f-content"); top.replaceChildren(dialog);
  const c = timers(Object.assign({
    dialog, sent: [], kept: [], _rsort: "az", _manual: { choice: {} },
    _dayName: () => ["Friday", "1.1."], _plan: { days: [{ date: "d", suggestions: [] }] },
    _button: (text, act, cls) => { const b = el("button", cls, text); b.act = act; return b; },
    _window: () => dialog, _imageBox: () => el("div", "mini"), _mem(k, v) { this.kept.push([k, v]); },
    _message() {}, _to() {}, _render() {},
    _show(...what) { this.shown = what; },
    _api: async function (path, data) { if (path === "activities") return { activities: [] };
      this.sent.push([path, data]); return { id: 1 }; },
    _recipes: async () => recipes,
    _tile: (r) => { const k = el("div", "tile"); k.append(el("div"), el("div", "", r.title)); return k; },
    _filterLoad: async () => [{ id: "light", name: "Light" }],
    _searchLeft: (_terms, off) => Object.assign(el("div", "nothing"), { off }),
  }, o));
  Object.assign(c.shadowRoot, { querySelector: (s) => top.querySelector(s),
    querySelectorAll: (s) => top.querySelectorAll(s) });
  c._levelOpen = () => true;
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
console.log(JSON.stringify([all.length, all.at(-1), hint, c.sent,
  tiles(m, ".small-grid").length, m._manual.choice.d.id, m.shown]));
""")
        self.assertEqual(r, [124, "Dish 123", "124 Recipes", [
            ["suggestion", {"date": "d", "recipe_id": 123, "change": False, "note": None}]], 124, 123, ["manual"]])

    def test_the_order_of_the_recipes_page(self):
        r = go(STAGE + r"""
const res = {};
for (const [name, open, box] of [["choose", "_f_choose", ".choice-grid"],
                                 ["manual", "_f_manual_choice", ".small-grid"]]) {
  const c = stage({ _rsort: "new" }); await c[open]({ date: "d" });
  res[name] = [titles(c, box).slice(0, 2)]; res.on = c.dialog.querySelector(".on").dataset.w;
  // the remembered order arrives late: the open bar and its list follow, the search stays
  field(c).value = "dish 10"; window.__fooodieRemembered = { sorting: "often", language: "en" };
  tiles(c, box)[5].focus(); c._rememberApply();
  res.focus = root.activeElement && root.activeElement.dataset.w;
  res.late = [c.kept.length, titles(c, box)[0], tiles(c, box).length,
    c.dialog.querySelector(".on").dataset.w, field(c).value];
  field(c).focus(); c._rsort = "az"; c._rememberApply(); res.typing = root.activeElement === field(c);
  field(c).value = ""; seg(c, "new"); c.kept.length = 0;
  for (const w of ["often", "long", "az"]) { seg(c, w); res[name].push(titles(c, box).slice(0, 2)); }
  res.kept = c.kept;
}
res.untouched = JSON.stringify(recipes) === byName;
console.log(JSON.stringify(res));
""")
        orders = [["Dish 090", "Dish 123"], ["Dish 100", "Dish 000"], ["Dish 110", "Dish 000"],
                  ["Dish 000", "Dish 001"]]
        self.assertEqual(r["choose"], orders)
        self.assertEqual(r["manual"], orders)
        self.assertEqual([r["focus"], r["typing"]], ["often", True])       # the tile is gone, the field is not
        self.assertEqual([r["on"], r["late"], r["untouched"]], ["new", [0, "Dish 100", 12, "often", "dish 10"], True])
        self.assertEqual(r["kept"], [["sorting", "often"], ["sorting", "long"], ["sorting", "az"]])

    def test_search_filter_and_order_together(self):
        r = go(STAGE + r"""
const c = stage({ _rsort: "new" }); await c._f_choose({ date: "d" });
c.dialog.querySelector(".filter-chip").act();
const light = titles(c, ".choice-grid");
field(c).value = "dish 12"; field(c).on.input(); await wait(200);
const both = titles(c, ".choice-grid");
field(c).value = "nothing like it"; field(c).on.input(); await wait(200);
console.log(JSON.stringify([light.length, light[0], both, c.dialog.querySelector(".choice-grid").children[0].className,
  (c.dialog.querySelector(".nothing").off(), [field(c).value, tiles(c, ".choice-grid").length, c.kept])]));
""")
        self.assertEqual(r[:2], [31, "Dish 120"])
        self.assertEqual(r[2], ["Dish 120", "Dish 112", "Dish 012"])
        self.assertEqual(r[3:], ["nothing", ["", 124, []]])          # “Reset filters” empties the search, too

    def test_filters_chosen_in_advance_and_a_slow_list(self):
        r = go(STAGE + r"""
let arrive; const slow = new Promise((ok) => { arrive = ok; });
const o = { _filterLoad: async () => [{ id: "light", name: "Light", preselected: true }], _recipes: () => slow };
const c = stage(o), open = c._f_choose({ date: "d" }); await wait(5);
const before = c.dialog.querySelector(".choice-grid").children.length;
arrive(recipes); await open;
// Home Assistant takes the card out for a moment: the dialog is still open in it
const away = stage({ ...o, _filterLoad: async () => [] }), drawn = away._f_choose({ date: "d" });
Object.defineProperty(away.dialog, "isConnected", { value: false }); await drawn;
const closed = stage(o), late = closed._f_choose({ date: "d" }); top.replaceChildren(); await late;
console.log(JSON.stringify([before, tiles(c, ".choice-grid").length, tiles(away, ".choice-grid").length,
  tiles(closed, ".choice-grid").length]));
""")
        self.assertEqual(r, [0, 31, 124, 0])       # nothing said before they are there, nothing drawn once it is closed

    def test_the_recipes_page_asks_again_after_too_many_requests(self):
        r = go(STAGE + r"""
const res = [], real = setTimeout; setTimeout = (f, ms) => real(f, ms === 3e3 ? 1 : ms);
for (const [status, answers] of [[429, 2], [429, 9], [500, 1]]) {
  let asked = 0; const c = stage({ _recipes: async () => {
    if (asked++ < answers) throw Object.assign(new Error("busy"), { status });
    return recipes; } });
  const page = c._recipesView(); c.dialog.append(page); await wait(0);
  c.dialog.replaceChildren(); await wait(60); c.dialog.append(page);          // taken out meanwhile, then put back
  res.push([asked, tiles(c, ".raster").filter((t) => t.children.length).length]);
}
console.log(JSON.stringify(res));
""")
        self.assertEqual(r, [[3, 124], [4, 0], [1, 0]])                  # three times again, and only after a 429

    def test_the_keyboard_stays_on_its_recipe_when_the_page_asks_again(self):
        r = go(STAGE + r"""
const res = [], real = setTimeout; let again; setTimeout = (f, ms) => (ms === 3e3 ? (again = f, 0) : real(f, ms));
const at = () => { const e = root.activeElement, t = e.closest(".tile");
  return t && t.isConnected ? [t.dataset.recipe, e.className] : e.dataset.w; };
for (const [then, part] of [[recipes, ".tile-button"], [recipes, ".c-plus"], [recipes.slice(9), ".c-plus"],
                            [null, ".tile-button"]]) {
  let first = true; const c = stage({ _tile: Card.prototype._tile, _rz: recipes,
    _plan: { voters: ["Ann"] }, _h: { user: { name: "Ann" } }, _icon: () => el("i"),
    _recipes: async () => {
      if (first || !then) { first = false; throw Object.assign(new Error("busy"), { status: 429 }); }
      return then; } });
  c.dialog.append(c._recipesView()); await wait(5);
  field(c).focus(); seg(c, "new"); seg(c, "az");                             // the list kept from before is shown
  tiles(c, ".raster")[7].querySelector(part).focus(); await again(); await wait(5); res.push(at());
}
console.log(JSON.stringify(res));
""")
        self.assertEqual(r, [[7, "tile-button"], [7, "c-plus"], "az", "az"])    # gone: the order bar has it

    def test_the_recipes_page_sorts_as_well(self):
        r = go(STAGE + r"""
const c = stage({ _rsort: "often", _rz: recipes }); c.dialog.append(c._recipesView()); await wait(5);
const res = [titles(c, ".raster").slice(0, 2)];
for (const w of ["new", "long", "az"]) { seg(c, w); res.push(titles(c, ".raster").slice(0, 2)); }
console.log(JSON.stringify(res));
""")
        self.assertEqual(r, [["Dish 100", "Dish 000"], ["Dish 090", "Dish 123"], ["Dish 110", "Dish 000"],
                             ["Dish 000", "Dish 001"]])


if __name__ == "__main__":
    unittest.main()
