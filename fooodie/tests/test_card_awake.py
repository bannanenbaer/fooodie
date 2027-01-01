# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the display stays on in cooking mode (run in node with stand-ins for the browser). What an iPhone makes of
it can only be tried there; here: what Safari needs for it (WebKit, HTMLMediaElement::shouldDisableSleep)."""
import unittest

from tests.test_card_startup import NODE, run

PAGE = r"""
const on = {}, videos = [], said = [], locks = [], tap = {}; let tapping = false, jobs = [], no = 0;
globalThis.setTimeout = (f) => { jobs.push([++no, f]); return no; };
globalThis.clearTimeout = (n) => { jobs = jobs.filter((j) => j[0] !== n); };
const settle = async () => { for (let n = 0; n < 4; n++) await new Promise((ok) => setImmediate(ok)); };
const later = async () => { const all = jobs; jobs = []; all.forEach((j) => j[1]()); await settle(); };
const listen = (o) => {
  o.addEventListener = (n, f) => { on[n] = f; };
  o.removeEventListener = (n) => { delete on[n]; }; };
// as Safari has it: a video with sound starts only in a tap, and after that on its own as well
const video = () => {
  const v = { paused: true, muted: false, currentTime: 0, style: {}, on: {}, isConnected: false, free: false,
    setAttribute() {},
    addEventListener: (n, f) => { v.on[n] = f; }, remove() { v.isConnected = false; },
    play: async () => {
      v.free = v.free || tapping;
      if (!v.free && !v.muted) throw new Error("NotAllowedError"); v.paused = false; },
    pause() { if (!v.paused) { v.paused = true; v.on.pause(); } } };
  videos.push(v); return v; };
globalThis.document = { visibilityState: "visible", createElement: video }; listen(document); listen(globalThis);
const see = async (state) => {
  document.visibilityState = state;
  on.visibilitychange({ type: "visibilitychange" }); await settle(); };
const wakeLock = { request: async () => {
  const l = { released: false, release: async () => { l.released = true; } }; locks.push(l); return l; } };
const device = (o) => Object.defineProperty(globalThis, "navigator", { configurable: true, value: o });
const iPhone = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) Home Assistant/2026.12.0";
// only what listens before the buttons hears their taps (they stop the event)
const root = { append: (v) => { v.isConnected = true; }, addEventListener: (n, f, first) => { if (first) tap[n] = f; },
  removeEventListener: (n, f, first) => { if (first) delete tap[n]; } };
const c = card({ shadowRoot: root, _message: (t) => said.push(t) });
const start = async () => { c._awakeOn(); await settle(); };
const touch = async (f) => { tapping = true; f(); tapping = false; await settle(); };
const click = () => touch(() => tap.click({ type: "click" }));
const state = () => videos.map((v) => [v.isConnected, v.paused, v.muted]);
"""
HINT = "Fooodie cannot keep the display on here. Set a longer time in the settings of your device."
TAP = "Tap the screen once so that the display stays on."


@unittest.skipUnless(NODE, "node not installed")
class Awake(unittest.TestCase):
    def test_an_iphone_without_https_plays_beside_the_music(self):
        r = run(PAGE + r"""
const sound = { type: "auto" }; device({ userAgent: iPhone, audioSession: sound });
await touch(() => c._awakeTap()); const out = { early: [state(), sound.type] };      // then the recipe loads
await start(); const v = videos[0]; Object.assign(out, { on: state(), loop: !!v.loop, sound: sound.type });
v.currentTime = 19; v.on.timeupdate(); out.goes = v.currentTime;
v.currentTime = 21; v.on.timeupdate(); out.back = v.currentTime;
await see("hidden"); out.locked = [state(), sound.type]; await see("visible"); out.again = [state(), sound.type];
on.pagehide({}); out.gone = [state(), sound.type]; on.pageshow({}); await settle(); out.back_again = state();
c._awakeOff(); await later(); out.off = [state(), sound.type, Object.keys(on), Object.keys(tap)];
await start(); await later(); out.second = state();
console.log(JSON.stringify({ ...out, said }));
""")
        playing, resting = [[True, False, False]], [[True, True, True]]
        self.assertEqual(r, {
            "early": [[[False, True, True]], "auto"], "on": playing, "loop": False, "sound": "ambient",
            "goes": 19, "back": 0,
            "locked": [resting, "auto"], "again": [playing, "ambient"], "gone": [resting, "auto"],
            "back_again": playing,
            "off": [[[False, True, True]], "auto", [], []], "second": playing, "said": []})

    def test_without_a_tap_or_after_a_call_it_asks_for_one(self):
        r = run(PAGE + r"""
device({ userAgent: iPhone, wakeLock, audioSession: { type: "auto" } }); const out = [];
await start(); out.push(said.length); await later(); out.push([...said], state());                 // after a reload
await click(); await later(); out.push(said.length, state());
videos[0].pause(); await later(); out.push(said.length); await click(); await later(); out.push(said.length, state());
console.log(JSON.stringify([...out, locks.length]));
""")
        playing = [[True, False, False]]
        self.assertEqual(r, [0, [TAP], [[True, True, False]], 1, playing, 2, 2, playing, 1])

    def test_the_hint_comes_once_where_a_tap_does_not_help(self):
        r = run(PAGE + r"""
device({ userAgent: iPhone, audioSession: { type: "auto" } }); await start();
videos[0].play = async () => { throw new Error("no"); };
await click(); await later(); await click(); await later(); console.log(JSON.stringify(said));
""")
        self.assertEqual(r, [HINT])

    def test_a_video_that_cannot_be_read_does_not_count(self):
        r = run(PAGE + r"""
device({ userAgent: iPhone, audioSession: { type: "auto" } }); await start(); const v = videos[0];
v.error = {}; v.play = async () => { v.paused = false; throw new Error("NotSupportedError"); };
await click(); await later(); console.log(JSON.stringify(said));
""")
        self.assertEqual(r, [HINT])

    def test_without_a_way_beside_the_music_there_is_no_video(self):
        for sound in ("", ", audioSession: { get type() { return 'auto'; }, set type(x) {} }",
                      ", audioSession: { type: 'play-and-record' }"):
            with self.subTest(sound):
                r = run(PAGE + "device({ userAgent: iPhone%s }); await start(); await later();" % sound
                        + "console.log(JSON.stringify([videos.length, said]));")
                self.assertEqual(r, [0, [HINT]])

    def test_the_sound_of_the_page_is_set_back_as_soon_as_the_video_rests(self):
        r = run(PAGE + r"""
const sound = { type: "auto" }; device({ userAgent: iPhone, audioSession: sound }); const out = [];
await start(); out.push(sound.type);                                                // refused: no tap after a reload
await click(); out.push(sound.type); videos[0].pause(); out.push(sound.type);       // a call
await click(); out.push(sound.type); console.log(JSON.stringify(out));
""")
        self.assertEqual(r, ["auto", "ambient", "auto", "ambient"])

    def test_after_siri_the_video_goes_on_beside_the_music(self):
        r = run(PAGE + r"""
const sound = { type: "auto" }; device({ userAgent: iPhone, audioSession: sound }); const out = [];
await start(); await click(); const v = videos[0]; v.pause(); out.push(state(), sound.type);
v.paused = false; v.on.play(); await settle(); await later(); out.push(state(), sound.type);
console.log(JSON.stringify([...out, said]));
""")
        self.assertEqual(r, [[[True, True, True]], "auto", [[True, False, False]], "ambient", []])

    def test_no_tap_is_asked_for_while_another_part_of_the_page_uses_the_sound(self):
        r = run(PAGE + r"""
const sound = { type: "auto" }; device({ userAgent: iPhone, audioSession: sound });
await start(); await click(); sound.type = "play-and-record"; videos[0].pause(); await later();
console.log(JSON.stringify([said, sound.type]));
""")
        self.assertEqual(r, [[HINT], "play-and-record"])

    def test_the_sound_another_part_of_the_page_has_chosen_stays(self):
        r = run(PAGE + r"""
const sound = { type: "auto" }; device({ userAgent: iPhone, audioSession: sound }); const out = [];
await start(); await click(); sound.type = "play-and-record"; await click(); out.push(state(), sound.type);
await click(); out.push(state(), sound.type); sound.type = "auto"; await click(); out.push(state(), sound.type);
sound.type = "playback"; c._awakeOff(); out.push(sound.type); console.log(JSON.stringify(out));
""")
        resting = [[True, True, True]]
        self.assertEqual(r, [resting, "play-and-record", resting, "play-and-record", [[True, False, False]], "ambient",
                             "playback"])

    def test_other_devices_use_the_lock_of_the_browser(self):
        r = run(PAGE + r"""
device({ userAgent: "Android", wakeLock }); c._awakeTap(); await start(); const out = [locks.length];
await see("visible"); out.push(locks.length); locks[0].released = true; await see("visible"); out.push(locks.length);
c._awakeOff(); out.push(locks[1].released); c._awakeOn(); c._awakeOff(); await settle(); await later();
out.push(locks[2].released, videos.length, said.length); device({ userAgent: "Android" }); await start(); await later();
console.log(JSON.stringify([...out, videos.length, said]));
""")
        self.assertEqual(r, [1, 1, 2, True, True, 0, 0, 0, [HINT]])

    def test_a_refusal_that_comes_late_says_nothing_while_the_display_is_held(self):
        r = run(PAGE + r"""
let refuse; const late = { request: () => new Promise((ok, no) => { refuse = no; }) };
const o = { userAgent: "Android", wakeLock: late }; device(o); await start(); o.wakeLock = wakeLock;
await see("visible"); refuse(new Error("no")); await settle(); await later();
console.log(JSON.stringify([locks.length, locks[0].released, said]));
""")
        self.assertEqual(r, [1, False, []])

    def test_a_lock_the_browser_gives_back_is_asked_for_again(self):
        r = run(PAGE + r"""
const o = { userAgent: "Android", wakeLock }; device(o); await start(); const out = [];
const back = async (l) => { l.released = true; l.onrelease(); await later(); await settle(); await later(); };
await back(locks[0]); out.push(locks.length, said.length);
o.wakeLock = { request: async () => { throw new Error("battery"); } };
await back(locks[1]); out.push(locks.length, said.length);
o.wakeLock = wakeLock; await see("visible"); c._awakeOff(); await back(locks[2]); out.push(locks.length);
console.log(JSON.stringify([...out, said]));
""")
        self.assertEqual(r, [2, 0, 2, 1, 3, [HINT]])

    def test_a_lock_given_back_leaves_the_resting_video_alone(self):
        r = run(PAGE + r"""
device({ userAgent: iPhone, wakeLock, audioSession: { type: "auto" } }); await start(); await click();
videos[0].pause(); await later(); const before = [state(), said.length];
locks[0].released = true; locks[0].onrelease(); await later(); await settle(); await later();
console.log(JSON.stringify([before, [state(), said.length], locks.length]));
""")
        self.assertEqual(r[0], r[1])
        self.assertEqual(r[2], 2)

    def test_firefox_without_https_plays_it_muted(self):
        r = run(PAGE + r"""
device({ userAgent: "Mozilla/5.0 (Android 16; Mobile; rv:150.0) Gecko/150.0 Firefox/150.0" });
await start(); await later();
console.log(JSON.stringify([state(), said]));
""")
        self.assertEqual(r, [[[True, False, True]], []])


if __name__ == "__main__":
    unittest.main()
