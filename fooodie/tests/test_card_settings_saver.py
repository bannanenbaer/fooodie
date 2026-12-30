# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the settings saver – what the dialog shows after a save that failed (run in node with stand-ins)."""
import unittest

from tests.test_card_negated_wish import ELEMENT
from tests.test_card_startup import NODE, run

# the real settings with two lists: a server that keeps the shopping list and answers a save only when told to
DIALOG = ELEMENT + r"""
let window_ = new El({}), stored = "todo.a", asked = 0, read = null, setupRead = null, hold = null;
const all = [["todo.a", "A"], ["todo.b", "B"]], answers = [];
const field = (key, classify) => ({ key, category: "Shopping", field_type: "todo", text: key, classify });
const c = card({ _status: {}, _c: {}, _window: () => window_, _message: () => {}, _load: () => {},
  shadowRoot: new El({}), _run: async (go) => go(), _button: (text, tap) => new El({ tag: "button", text, tap }),
  _el: (tag, cls, text) => new El({ tag, cls, text }),
  _gselect: () => new El({ tag: "select", _options(items, chosen) { this.kids = items; this.value = chosen; } }),
  _api: async (path, body) => {
    if (path === "setup") { setupRead = stored; return {}; }
    if (body) {
      await new Promise((ok) => answers.push(ok));
      stored = body.values.shopping_list;
      return { saved: true, values: {} };
    }
    asked++; read = stored;
    if (hold) await hold;
    return { values: { shopping_list: stored, retailer_todo: "" }, categories: [["Shopping", "Shopping"]],
      fields: [field("shopping_list", all), field("retailer_todo", all.filter(([id]) => id !== stored))] }; } });
const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
const lists = () => window_.all().filter((e) => e.tag === "select");
const choose = (id) => { lists()[0].value = id; lists()[0].on.change(); };
"""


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
const dialog = { querySelectorAll: (s) => (box && s === "." + box.classList.has ? [box] : []) };
draw();
const before = shown();
offered = [["todo.a", "A"], ["todo.b", "B"]];
const mem = c._settSaver({}, { textContent: "" });
mem.listChanged = () => c._newDestinations(dialog, [fd]);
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
await c._newDestinations(dialog, []);                    // an app without that field asks nothing
const asked = answers.length;
console.log(JSON.stringify({ before, other, after, chosen, last, drawn, later: shown(), asked }));
""")
        self.assertEqual(r, {"before": ["", "todo.b"], "other": ["", "todo.b"], "after": ["", "todo.a", "todo.b"],
                             "chosen": "todo.b", "last": ["", "todo.last", "todo.b"],
                             "drawn": ["", "todo.anew", "todo.b"], "later": ["", "todo.hidden", "todo.b"], "asked": 4})

    def test_the_real_dialog_asks_for_the_lists_anew_when_another_shopping_list_is_chosen(self):
        r = run(DIALOG + r"""
await c._f_settings({ category: "Shopping" });
const first = asked;
choose("todo.b"); await wait(80); answers.shift()(); await wait(5);
console.log(JSON.stringify({ lists: lists().length, first, then: asked }));
""")
        self.assertEqual(r, {"lists": 2, "first": 1, "then": 2})

    def test_settings_opened_while_a_change_is_on_its_way_show_the_new_state(self):
        for opened in ("settings", "setup"):
            with self.subTest(opened=opened):
                r = run(DIALOG + r"""
await c._f_settings({ category: "Shopping" });
choose("todo.b");                                        // closed and opened again before the change is even sent
c._window = () => (window_ = new El({}));
const opened = "OPENED", again = c["_f_" + opened]({ category: "Shopping" });
await wait(80);
const early = asked, sent = answers.length;
answers.shift()(); await again;
if (opened === "setup") read = setupRead;
console.log(JSON.stringify({ early, sent, read, chosen: lists().map((l) => l.value) }));
""".replace("OPENED", opened))
                self.assertEqual(r, {"early": 1, "sent": 1, "read": "todo.b",
                                     "chosen": ["todo.b", ""] if opened == "settings" else []})

    def test_settings_closed_while_they_load_draw_and_save_nothing(self):
        r = run(DIALOG + r"""
const close = () => { const closed = window_; closed.isConnected = false; window_ = new El({}); return closed; };
let release;
hold = new Promise((ok) => { release = ok; });
const slow = [c._f_settings({ category: "Shopping" })], closed = [close()];
slow.push(c._f_setup()); closed.push(close());
hold = null;
await c._f_settings({ category: "Shopping" });
release(); await Promise.all(slow);                      // answered after the settings that are open now
choose("todo.b"); close();
const again = c._f_settings({ category: "Shopping" });
await wait(80); answers.shift()(); await again;
console.log(JSON.stringify({ drawn: closed.map((f) => f.kids.length), chosen: lists().map((l) => l.value) }));
""")
        self.assertEqual(r, {"drawn": [0, 0], "chosen": ["todo.b", ""]})

    def test_settings_open_although_a_save_is_never_answered(self):
        r = run(DIALOG + r"""
await c._f_settings({ category: "Shopping" });
choose("todo.b"); await wait(80);
const later = globalThis.setTimeout, waits = [];
globalThis.setTimeout = (go, ms) => (waits.push(ms), later(go, 1));
await c._f_settings({ category: "Shopping" });
console.log(JSON.stringify({ asked, unanswered: answers.length, waited: waits.includes(10000) }));
""")
        self.assertEqual(r, {"asked": 2, "unanswered": 1, "waited": True})


if __name__ == "__main__":
    unittest.main()
