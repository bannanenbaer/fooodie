# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""A settings file that cannot be read is no new install: it stays as it is, the last good state applies, nothing is
saved, and nobody gets rights that were not given."""
import contextlib
import json
import os
import pathlib
import tempfile
import time
import unittest
from unittest import mock

import api
import assist
import ha_users
import migrate
import options
import plan
import runtime
import settings
from tests.test_card_startup import NODE
from tests.test_card_timer_sheet import go
from tests.test_http_api import OUTSIDER, Base

GOOD = {"voters": ["Quill"], "admins": ["Quill"], "only_listed_users": True, "defaults_version": 2}
BROKEN = ("", "{", "[]", '{"admins": "Quill"}', "[" * 100_000, "\udcff", "{}", '{"voters": [1]}',
          '{"voters": ["Quill"], "defaults_version": "x"}', '{"voters": ["Quill"], "only_listed_users": "x"}',
          '{"voters": ["Quill"], "ai_providers": [{"kind": []}]}')
ADMIN = api.Caller(sidebar_who="Quill", sidebar_id="q", admin=True)


class Damaged(unittest.TestCase):
    def setUp(self):
        self.path = pathlib.Path(tempfile.mkdtemp(), "settings.json")
        self.last = pathlib.Path(str(self.path) + ".last")
        before = dict(settings.current), dict(settings._unsaved)
        settings._unsaved.clear()
        for patch in (mock.patch.object(options, "PATH", str(self.path)),
                      mock.patch.object(settings, "OPTIONS", str(self.path) + ".old"),
                      mock.patch.dict(options._state, {"problem": None}),
                      mock.patch.object(settings, "LOOK_AGAIN", -1),
                      mock.patch.dict(settings._opening, {"problem": None}),
                      mock.patch.dict(os.environ, {"FOOODIE_SETTINGS": str(self.path), "SUPERVISOR_TOKEN": "",
                                                   "FOOODIE_VOTERS": "", "ADMINS": "", "FOOODIE_READ_ONLY": "",
                                                   "FOOODIE_ONLY_LISTED_USERS": "false"})):
            patch.start()
            self.addCleanup(patch.stop)
        self.addCleanup(lambda: (settings.current.clear(), settings.current.update(before[0]),
                                 settings._unsaved.clear(), settings._unsaved.update(before[1])))

    def broken(self, text="{", copy=True):
        """The app started with GOOD once; then the file was damaged and the app started again."""
        self.path.write_text(json.dumps(GOOD), encoding="utf-8")
        settings.export()
        if not copy:
            self.last.unlink()
            for name in ("FOOODIE_VOTERS", "ADMINS"):
                os.environ[name] = ""
        self.path.write_text(text, encoding="utf-8", errors="surrogateescape")
        settings.export()

    def call(self, path, d=None, who=ADMIN):
        return api.handle(who, "GET" if d is None else "POST", "/api" + path, {}, d or {})

    def test_the_last_good_state_applies_and_the_file_stays(self):
        for text in BROKEN:
            with self.subTest(text[:20]):
                self.broken(text)
                as_it_is = self.path.read_bytes()
                self.assertEqual((options.problem(), plan.admins(), plan.access("Mog")), ("copy", ["Quill"], "none"))
                self.assertEqual(settings._unsaved, {})                       # not taken for a new install
                for save in (lambda: settings.apply({"days": 3}), lambda: options.save({"days": 3})):
                    with self.assertRaises(options.Damaged):
                        save()
                self.assertEqual(self.path.read_bytes(), as_it_is)
                self.assertEqual(json.loads(self.last.read_text(encoding="utf-8")), GOOD)

    def test_a_file_that_is_gone_is_no_new_install(self):
        self.broken()
        self.path.unlink()
        settings.export()
        self.assertEqual((options.problem(), plan.admins()), ("copy", ["Quill"]))
        self.last.unlink()
        self.assertEqual((settings.problem(), options.read()), (None, {}))    # neither file: a new one

    def test_damaged_while_it_runs(self):
        self.path.write_text(json.dumps(GOOD), encoding="utf-8")
        settings.export()
        self.path.write_text("{", encoding="utf-8")
        status, answer = self.call("/settings", {"values": {"days": 3}})
        self.assertEqual((status, answer["error"]), (400, str(options.Damaged())))
        self.assertEqual((options.problem(), settings.current.get("days")), ("copy", None))
        self.path.write_text(json.dumps({**GOOD, "fish_friday": True}), encoding="utf-8")
        with self.assertRaises(options.Damaged):       # repaired, but its people and rights do not apply yet
            options.save({"days": 3})
        self.assertTrue(settings.apply({"days": 3})["saved"])
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), {**GOOD, "fish_friday": True, "days": 3})
        self.assertEqual(self.path.read_bytes(), self.last.read_bytes())
        self.path.write_text("{", encoding="utf-8")
        self.last.unlink()
        with self.assertRaises(options.Damaged):
            options.save({"days": 3})
        self.assertEqual(options.problem(), "nothing")

    def test_without_a_copy_it_is_closed_for_everyone(self):
        self.broken(copy=False)
        self.assertEqual((options.problem(), settings._unsaved), ("nothing", {}))
        self.assertTrue(api._setup_done())
        self.assertEqual([plan.access(w) for w in ("Quill", "Mog", None)], ["none"] * 3)
        self.assertFalse(plan.is_admin("Quill"))
        with mock.patch.object(ha_users, "is_ha_admin", return_value=None):          # Home Assistant does not tell
            self.assertFalse(api.may_configure(api.Caller(sidebar_who="Quill", sidebar_id="q")))
        for path, d in (("/plan", None), ("/status", None), ("/setup", {"done": True}), ("/preferences", None),
                        ("/settings", {"values": {"admins": ["Mog"]}}), ("/settings/restore", {})):
            status, answer = self.call(path, d)
            self.assertEqual(status, 503, path)                                # not “no allergies”: no answer at all
            self.assertEqual((set(answer), answer["code"]), ({"error", "code"}, "locked"))
        self.assertEqual(self.call("/card.js")[0], 503)
        self.assertEqual(api.handle(ADMIN, "GET", "/card.js", {}, {})[0], 200)
        with self.assertRaises(options.Damaged):
            settings.restore()
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{")
        self.path.write_text(json.dumps(GOOD), encoding="utf-8")               # repaired: it opens without a restart
        self.assertEqual((plan.access("Quill"), options.problem()), ("full", None))

    def test_only_an_admin_restores(self):
        self.broken()
        status = self.call("/status")[1]
        self.assertEqual((status["settings_damaged"], status["setup"]), (True, False))
        self.assertTrue(self.call("/settings")[1]["damaged"])
        mog = api.Caller(sidebar_who="Mog", sidebar_id="m", admin=False)
        self.assertFalse(api.handle(mog, "GET", "/api/status", {}, {})[1]["settings_damaged"])
        self.assertEqual(self.call("/settings/restore", {}, mog)[0], 403)
        with mock.patch.object(options, "_write", side_effect=OSError("full")), \
                mock.patch.object(os, "chmod", wraps=os.chmod) as rights:
            self.assertEqual(self.call("/settings/restore", {})[0], 400)
        self.assertEqual(options.problem(), "copy")
        self.assertFalse(self.call("/settings/restore", {})[1]["damaged"])
        self.assertIn(0o600, [c.args[1] for c in rights.call_args_list])       # there may be keys in it
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), GOOD)
        aside = list(self.path.parent.glob("*.damaged-*"))
        self.assertEqual([p.read_text(encoding="utf-8") for p in aside], ["{"])
        self.assertTrue(settings.apply({"days": 3})["saved"])
        with mock.patch.object(options, "restore", side_effect=lambda: self.assertTrue(settings._apply_lock.locked())):
            settings.restore()                                                 # nobody saves meanwhile
        settings.restore()                                                     # nothing to do any more
        self.assertEqual(settings.current["days"], 3)

    def test_locked_voice_tells_nothing_and_changes_nothing(self):
        self.broken(copy=False)
        for intent in ("week", "shopping", "swap"):
            with self.subTest(intent):
                said = api.assist_answer({"intent": intent, "language": "en"}, ("household", None))["answer"]
                self.assertEqual(said, plan.locked())
        self.broken()
        said = api.assist_answer({"intent": "week", "language": "en"}, ("household", None))["answer"]
        self.assertNotIn("locked", said)

    def test_nothing_to_restore(self):
        self.broken()
        self.last.write_text("{", encoding="utf-8")
        with mock.patch.object(settings, "LOOK_AGAIN", 60):
            settings._looked["ts"] = time.monotonic()
            status, answer = self.call("/settings/restore", {})
        self.assertEqual((status, answer["error"]), (400, str(options.Damaged())))

    def test_the_copy_cannot_be_written(self):
        self.last.write_text(json.dumps({**GOOD, "admins": ["Quill", "Mog"]}), encoding="utf-8")
        with mock.patch.object(options, "_write", side_effect=OSError("full")), contextlib.redirect_stdout(None):
            options._keep(GOOD)
        self.assertFalse(self.last.exists())                                   # Mog is no admin any more

    def test_nobody_gets_in_while_it_opens_again(self):
        self.broken(copy=False)
        self.path.write_text(json.dumps({**GOOD, "voice_assistant": "on"}), encoding="utf-8")
        seen, started = [], []
        load = settings.load

        def loaded():
            load()
            seen.append((options.problem(), plan.access("Mog"), api._setup_done(), settings._apply_lock.locked()))
        with mock.patch.object(settings, "load", loaded), \
                mock.patch.object(runtime, "spawn", side_effect=lambda f, *a: started.append((f, a))):
            self.assertIsNone(settings.problem())
        self.assertEqual(seen, [(None, "none", True, True)])
        self.assertEqual(plan.access("Mog"), "none")
        self.assertEqual(started, [(assist.setup, (True, False))])             # its switch could not be read before

    def test_read_at_the_start_only_the_second_time(self):
        self.broken(copy=False)
        self.path.write_text(json.dumps(GOOD), encoding="utf-8")
        settings._start()
        self.assertEqual((options.problem(), settings._opening["problem"]), (None, "nothing"))
        self.assertEqual((plan.access("Quill"), plan.access("Mog")), ("full", "none"))

    def test_a_value_that_is_gone_goes_back_to_its_default(self):
        self.path.write_text(json.dumps({**GOOD, "read_only": ["Mog"], "pantry": True}), encoding="utf-8")
        settings.export()
        self.path.write_text(json.dumps(GOOD), encoding="utf-8")
        settings.export()
        self.assertEqual((plan.read_only(), runtime.get("FOOODIE_PANTRY")), ([], "false"))

    def test_the_state_from_before_0_7_1_does_not_come_back(self):
        old = self.path.parent / "einstellungen.json"
        old.write_text(json.dumps({"admins": ["Mog"]}), encoding="utf-8")
        self.last.write_text(json.dumps(GOOD), encoding="utf-8")
        migrate.files(str(self.path.parent))
        self.assertFalse(self.path.exists())
        self.path.write_text('{"waehler": ["Quill"]}', encoding="utf-8")       # old names are understood
        self.assertEqual(options.read()["voters"], ["Quill"])

    def test_empty_values_and_no_moment_without_settings(self):
        class Never(dict):
            def clear(self):
                raise AssertionError("a request meanwhile would see the defaults")
        with mock.patch.object(settings, "current", Never(days=3)):
            self.path.write_text(json.dumps({**GOOD, "defaults_version": None, "admins": None}), encoding="utf-8")
            settings.export()
            self.assertEqual((options.problem(), settings.current.get("days")), (None, None))
            self.assertEqual(settings.current["defaults_version"], settings.DEFAULTS_VERSION)

    def test_on_the_disk_before_it_takes_the_old_ones_place(self):
        steps = []
        with mock.patch.object(os, "fsync", side_effect=lambda fd: steps.append("disk")), \
                mock.patch.object(os, "replace", side_effect=lambda a, b: steps.append("place")):
            options._write(GOOD, str(self.path))
        self.assertEqual(steps, ["disk", "place"])

    def test_a_printer_is_not_remembered_meanwhile(self):
        self.broken()
        api._printer_keep("192.168.1.21")                                      # it prints all the same
        self.assertNotIn("printer", settings.current)


class Http(Base):
    def test_the_sidebar_says_what_is_wrong(self):
        with mock.patch.dict(options._state, {"problem": "nothing"}), \
                mock.patch.dict(settings._looked, {"ts": time.monotonic()}):
            for body in (None, {"x": 1}):
                code, r = self.ingress(OUTSIDER, "/api/vote", body, admin=False)
                self.assertEqual((code, r["code"]), (503, "locked"))           # not “no access – ask an admin”


@unittest.skipUnless(NODE, "node not installed")
class Card(unittest.TestCase):
    def test_the_dialog_offers_the_last_good_state(self):
        r = go(r"""
const out = [];
for (const works of [false, true]) {
  const f = Object.assign(el("div", "f-content"), { closest: () => null });
  const asked = [], said = []; top.replaceChildren(f);
  const c = timers({ _window: () => f, _status: {}, _to() { said.push("closed"); }, _load() { said.push("loaded"); },
    _message(m) { said.push(m); }, _run: async (g) => { const r = await g(); return works ? r : null; },
    _api: async (path, d) => { asked.push([path, !!d]); return { damaged: true, values: {}, fields: [] }; } });
  await c._f_settings();
  const buttons = f.querySelectorAll("button"); await buttons[0].act();
  out.push([buttons.map((b) => b.textContent), f.querySelectorAll("input").length, asked, said]);
}
console.log(JSON.stringify(out));
""")
        asked = [["settings", False], ["settings/restore", True]]
        self.assertEqual(r, [[["Bring back the last good state"], 0, asked, []],
                             [["Bring back the last good state"], 0, asked,
                              ["closed", "loaded", "The settings are back."]]])

    def test_locked_the_card_says_so_instead_of_a_saved_plan(self):
        r = go(r"""
const out = [];
for (const code of ["locked", undefined]) {
  const k = el("div", "card"); top.replaceChildren(k); k.style = {}; let answer = null;
  const keys = ["s7:x:de", "s14:x:de", "scooking:1", "scookend", "other7:x"];
  for (const x of keys) localStorage.setItem("fooodie_snapshot:Ann:" + x, JSON.stringify({ at: Date.now() }));
  const c = timers({ _c: { size: "large" }, _plan: { hints: [], days: [], plans: [] }, _status: {},
    _h: { user: { name: "Ann" } },
    _days: () => 7, _snapKey: () => "fooodie_snapshot:Ann:s7:x:de", _snapSource: () => "fooodie_snapshot:Ann:s",
    _deviceConfirm: async () => {}, _loadSoon() {},
    _searchSoon() {}, _header: () => el("div"), _tsBar() { throw new Error("the plan is drawn"); },
    _api: async () => { if (answer) return answer; throw Object.assign(new Error("It is locked."),
      { status: 503, code }); } });
  c.shadowRoot.querySelector = () => k;
  delete c._load;                              // (the helper replaces it)
  try { await c._load(); } catch (e) { out.push(e.message); continue; }
  out.push([k.all().map((e) => e.textContent).join(""),
    keys.filter((x) => localStorage.getItem("fooodie_snapshot:Ann:" + x))]);
  answer = { days: [] }; c._render = () => {}; c._trLoad = async () => { throw new Error("far enough"); };
  await c._load(); out.push([c._locked, !!c._plan]);
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [["🔒It is locked.", ["scooking:1", "scookend", "other7:x"]], [False, True],
          "the plan is drawn"])

    def test_locked_is_no_restart_of_the_app(self):
        r = go(r"""
const out = [];
for (const code of ["locked", undefined]) {
  let asked = 0;
  const c = timers({ _ingressBase: async () => "/x/",
    _fetchApi: async () => { asked++; throw Object.assign(new Error("no"), { status: 503, code }); } });
  setTimeout = (f) => f();
  try { await c._api("plan"); } catch (e) { out.push([asked, e.code || ""]); }
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r[0], [1, "locked"])
        self.assertGreater(r[1][0], 1)                                       # the app restarts: asked again

    def test_an_open_dialog_says_locked_and_no_programming_error(self):
        r = go(r"""
const out = [];
for (const _locked of [true, false]) {
  const c = timers({ _locked, _error: "It is locked.", _viewAsked() {}, _message: (m) => out.push(m),
    _f_move() { throw new Error("raw"); } });
  c.shadowRoot.querySelector = () => null;
  await c._show("move");
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, ["It is locked.", "raw"])

    def test_the_notice_on_the_card(self):
        r = go(r"""
const out = [];
for (const settings_damaged of [true, false]) {
  const k = el("div", "card"); top.replaceChildren(k); const shown = [];
  k.style = {}; const stop = new Error("enough");
  const c = timers({ _c: { size: "large" }, _status: { settings_damaged }, _plan: { hints: [], days: [], plans: [] },
    _header: () => el("div"), _tsBar() { throw stop; }, _show(x) { shown.push(x); } });
  c.shadowRoot.querySelector = () => k;
  try { c._render(); } catch (e) { if (e !== stop) throw e; }
  const b = k.querySelector(".banner"); if (b) b.querySelector("button").act();
  out.push([!!b, shown]);
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [[True, ["settings"]], [False, []]])


if __name__ == "__main__":
    unittest.main()
