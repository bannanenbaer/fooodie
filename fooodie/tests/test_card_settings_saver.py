# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the settings saver – what the dialog shows after a save that failed (run in node with stand-ins)."""
import unittest

from tests.test_card_negated_wish import ELEMENT
from tests.test_card_startup import NODE, run


@unittest.skipUnless(NODE, "node not installed")
class SettingsSaver(unittest.TestCase):
    def test_a_save_after_a_failed_one_draws_the_dialog_again(self):
        r = run(r"""
let online = false, drawn = 0;
const quiet = async (fn) => { try { return await fn(); } catch (e) { return null; } };
const c = card({ _run: quiet, _message: () => {},
  _api: async (p, body) => { if (!online) throw new Error("offline"); return { saved: true, values: { days: 5 } }; } });
const values = { days: 3 };
const mem = c._settSaver(values, { textContent: "" }, () => { drawn++; });
mem("days", 4, true);
const failed = await mem.now();                       // the save fails, and so does the read back: shown may be wrong
const afterFail = drawn;
const emptyTry = await mem.now();                     // nothing new to save, still offline: not ready
online = true;
mem("days", 5, true);
const ok = await mem.now();                           // saved now: drawn again with what is stored
console.log(JSON.stringify({ failed, afterFail, emptyTry, ok, drawn, days: values.days }));
""")
        self.assertEqual(r, {"failed": False, "afterFail": 1, "emptyTry": False, "ok": True, "drawn": 2, "days": 5})

    def test_what_was_refused_is_handed_on(self):
        """The dialog keeps a typed key of it; what was changed again meanwhile is saved next and is not handed on."""
        r = run(r"""
const lost = []; let again = false;
let mem;
const c = card({ _run: async (fn) => { try { return await fn(); } catch (e) { return null; } }, _message: () => {},
  _api: async (p, body) => { if (body && body.values.ok) return { saved: true, values: {} };
    if (body) { if (!again) { again = true; mem("days", 5); } throw new Error("refused"); }
    return { values: { days: 3, list: [] } }; } });
mem = c._settSaver({}, { textContent: "" }, (...x) => lost.push(x));
mem("ok", 1); await mem.now();                       // this one goes through
mem("days", 4); mem("list", ["a"]);
await mem.now();
console.log(JSON.stringify([...(lost[0] || []), mem.sent]));
""")
        self.assertEqual(r, [{"list": ["a"]}, {"ok": 1}, {"ok": 1, "days": 5, "list": ["a"]}])

    def test_a_save_without_an_earlier_failure_draws_nothing(self):
        r = run(r"""
let drawn = 0;
const c = card({ _run: async (fn) => fn(), _message: () => {}, _api: async () => ({ saved: true, values: { days: 5 } }) });
const mem = c._settSaver({}, { textContent: "" }, () => { drawn++; });
mem("days", 5, true);
console.log(JSON.stringify({ ok: await mem.now(), drawn }));
""")
        self.assertEqual(r, {"ok": True, "drawn": 0})

    def test_another_shopping_list_changes_the_lists_offered_for_retailers(self):
        r = run(r"""
let offered = [["todo.b", "B"]];
const field = { key: "retailer_todo", field_type: "todo", text: "List" };
const c = card({ _run: async (fn) => fn(), _message: () => {},
  _api: async (p, body) => body ? { saved: true, values: {} } : { fields: [{ ...field, classify: offered }] } });
const el = (text) => ({ text, kids: [], dataset: {}, classList: { add(k) { this.has = k; } }, addEventListener() {},
  append(...x) { this.kids.push(...x); }, get firstChild() { return this.kids[0]; } });
c._el = (_tag, _cls, text) => el(text);
c._gselect = () => Object.assign(el(), { _options(items, chosen) { this.kids = items; this.value = chosen; } });
const fd = { ...field, classify: offered };
let box, list;
const draw = () => { box = c._settField(fd, "todo.b", {}, () => {}).kids[1]; list = box.kids[0]; };
const shown = () => list.kids.map((o) => o.value);
c.shadowRoot = { querySelectorAll: (s) => (box && s === "." + box.classList.has ? [box] : []) };
draw();
const before = shown();
offered = [["todo.a", "A"], ["todo.b", "B"]];
const mem = c._settSaver({}, { textContent: "" });
mem.listChanged = () => c._newDestinations([fd]);
mem("days", 5, true); await mem.now(); await new Promise((x) => setTimeout(x, 5));
const other = shown();
mem("shopping_list", "todo.c", true); await mem.now(); await new Promise((x) => setTimeout(x, 5));
const after = shown(), answers = [];
c._api = () => new Promise((done) => answers.push((id) => done({ fields: [{ ...field, classify: [[id, id]] }] })));
const both = [mem.listChanged(), mem.listChanged()];
answers[1]("todo.last"); answers[0]("todo.first");       // the older question is answered last
await Promise.all(both);
const chosen = list.value, last = shown(), anew = mem.listChanged();
draw();                                                  // “More settings” while the answer is on its way
answers[2]("todo.anew"); await anew;
const drawn = shown();
box = null;                                              // no retailer switched on yet: the field is not shown
const hidden = mem.listChanged(); answers[3]("todo.hidden"); await hidden;
draw();
const later = shown(), closed = c._newDestinations([{ ...fd }]), open = c._newDestinations([fd]);
answers[5]("todo.open"); answers[4]("todo.closed");      // a dialog closed since is answered last
await Promise.all([closed, open]);
await c._newDestinations([]);                            // an app without that field asks nothing
const reopened = shown(), asked = answers.length;
console.log(JSON.stringify({ before, other, after, chosen, last, drawn, later, reopened, asked }));
""")
        self.assertEqual(r, {"before": ["", "todo.b"], "other": ["", "todo.b"], "after": ["", "todo.a", "todo.b"],
                             "chosen": "todo.b", "last": ["", "todo.last", "todo.b"],
                             "drawn": ["", "todo.anew", "todo.b"], "later": ["", "todo.hidden", "todo.b"],
                             "reopened": ["", "todo.open", "todo.b"], "asked": 6})

    def test_the_real_dialog_asks_for_the_lists_anew_when_another_shopping_list_is_chosen(self):
        r = run(ELEMENT + r"""
const window_ = new El({}), offered = { todo: [["todo.b", "B"]] };
const field = (key, classify) => ({ key, category: "Shopping", field_type: "todo", text: key, classify });
let asked = 0;
const c = card({ _status: {}, _c: {}, _window: () => window_, _message: () => {}, _load: () => {},
  shadowRoot: new El({}), _run: async (go) => go(), _button: (text, tap) => new El({ tag: "button", text, tap }),
  _el: (tag, cls, text) => new El({ tag, cls, text }),
  _gselect: () => new El({ tag: "select", _options(items, chosen) { this.kids = items; this.value = chosen; } }),
  _api: async (path, body) => {
    if (body) return { saved: true, values: {} };
    asked++;
    return { values: { shopping_list: "todo.a", retailer_todo: "" }, categories: [["Shopping", "Shopping"]],
      fields: [field("shopping_list", [["todo.a", "A"], ["todo.b", "B"]]),
        field("retailer_todo", offered.todo)] }; } });
const wait = () => new Promise((ok) => setTimeout(ok, 80));
await c._f_settings({ category: "Shopping" });
const list = () => window_.all().filter((e) => e.tag === "select");
const before = asked;
offered.todo = [["todo.a", "A"]];
list()[0].value = "todo.b"; list()[0].on.change(); await wait();
console.log(JSON.stringify({ lists: list().length, before, after: asked }));
""")
        self.assertEqual(r, {"lists": 2, "before": 1, "after": 2})


if __name__ == "__main__":
    unittest.main()
