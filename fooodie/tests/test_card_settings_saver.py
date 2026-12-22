# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the settings saver – what the dialog shows after a save that failed (run in node with stand-ins)."""
import unittest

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


if __name__ == "__main__":
    unittest.main()
