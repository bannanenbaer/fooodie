# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Setting “Design”: the sidebar page takes over the Home Assistant theme (default) or keeps Fooodie's own look.

The theme script of panel.html runs in node against a small stand-in for HA's page (same origin, other origin, theme
switched live, light/dark), and the server remembers the choice per person like the language."""
import io
import json
import os
import shutil
import subprocess  # nosec B404 – runs node on our own panel.html
import unittest

from tests.test_http_api import A, Base

PANEL = os.path.join(os.path.dirname(__file__), "..", "panel.html")
CARD = os.path.join(os.path.dirname(__file__), "..", "card.js")
NODE = shutil.which("node")

# a stand-in for the browser: the page's <html>, the surrounding HA page, localStorage, timers
HARNESS = r"""
const mkEl = () => { const st = new Map(), cl = new Set();
  return { st, cl, dataset: {}, style: { setProperty: (n, v) => st.set(n, v), removeProperty: (n) => st.delete(n) },
           classList: { toggle: (c, on) => (on ? cl.add(c) : cl.delete(c)) } }; };
const mql = (dark) => ({ matches: dark, fns: [], addEventListener(_, f) { this.fns.push(f); } });
const S = JSON.parse(process.argv[1]);
const root = mkEl(), sys = mql(S.systemDark), haMql = mql(false), store = new Map(Object.entries(S.storage || {}));
const haVars = S.ha || {}, observers = [], onload = [];
const parent = { document: { documentElement: {}, body: {} }, matchMedia: () => haMql,
  getComputedStyle: () => ({ getPropertyValue: (n) => haVars[n.slice(2)] || "" }) };
globalThis.window = { matchMedia: () => sys, addEventListener: (e, f) => onload.push(f) };
Object.defineProperty(window, "parent", { get() { if (S.otherOrigin) return { get document() { throw new Error("cross-origin"); } };
  return S.alone ? window : parent; } });
globalThis.document = { documentElement: root };
Object.defineProperty(globalThis, "localStorage", { configurable: true, value: {
  getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => { if (S.storageFull) throw new Error("full"); store.set(k, v); } } });
globalThis.MutationObserver = class { constructor(f) { this.f = f; this.on = []; observers.push(this); }
  observe(e, o) { this.on.push(o.attributeFilter.join()); } };
globalThis.setTimeout = (f) => { f(); return 1; };
globalThis.clearTimeout = () => {};
const state = () => ({ vars: Object.fromEntries(root.st), classes: [...root.cl].sort(), design: root.dataset.design,
  observed: observers.map((o) => o.on), stored: store.get("fooodie_design") || null });
const out = {};
eval(require("fs").readFileSync(S.panel, "utf8").match(/<script>\s*\/\/ Design \(setting[\s\S]*?<\/script>/)[0].slice(8, -9));
out.start = state();
onload.forEach((f) => f());
for (const step of S.steps || []) {
  if (step.ha) { Object.assign(haVars, step.ha); for (const k in step.ha) if (step.ha[k] === null) delete haVars[k]; observers.forEach((o) => o.f()); }
  if (step.haDark !== undefined) haMql.fns.forEach((f) => f());
  if (step.systemDark !== undefined) { sys.matches = step.systemDark; sys.fns.forEach((f) => f()); }
  if (step.design) out["set_" + step.design] = window.fooodieDesign(step.design);
  if (step.ask) out.asked = window.fooodieDesign();
  out[step.name] = state();
}
console.log(JSON.stringify(out));
"""

HA_LIGHT = {"primary-color": "#03a9f4", "accent-color": "#ff9800", "primary-text-color": "#212121",
            "secondary-text-color": "#727272", "primary-background-color": "#fafafa", "card-background-color": "#ffffff",
            "divider-color": "rgba(0, 0, 0, 0.12)", "ha-card-border-radius": "12px",
            "ha-card-box-shadow": "none", "paper-font-body1_-_font-family": "Roboto, Noto, sans-serif"}
HA_DARK = {"primary-background-color": "#111111", "primary-text-color": "#e1e1e1", "card-background-color": "#1c1c1c"}


def theme(**scenario):
    scenario.setdefault("systemDark", False)
    scenario["panel"] = PANEL
    out = subprocess.run([NODE, "-e", HARNESS, json.dumps(scenario)], capture_output=True, text=True,  # nosec B603
                         encoding="utf-8", timeout=30, check=True)
    return json.loads(out.stdout)


@unittest.skipUnless(NODE, "node not installed")
class HaTheme(unittest.TestCase):
    def test_takes_over_the_ha_theme_by_default(self):
        s = theme(ha=HA_LIGHT)["start"]
        self.assertEqual(s["design"], "ha")
        v = s["vars"]
        for name in ("primary-color", "primary-text-color", "secondary-text-color", "primary-background-color",
                     "card-background-color", "divider-color", "ha-card-border-radius", "ha-card-box-shadow"):
            self.assertEqual(v["--" + name], HA_LIGHT[name])
        self.assertEqual(v["--fooodie-accent"], "#ff9800")
        self.assertEqual(v["--fooodie-font"], "Roboto, Noto, sans-serif")
        # a plain HA theme: HA's background instead of Fooodie's gradient, no kitchen light
        self.assertEqual(v["--apple-hg-neutral"], "#fafafa")
        self.assertEqual(s["classes"], ["ha-plain", "ha-theme", "light"])
        self.assertEqual(s["observed"], [["style,class", "style,class"]])      # <html> and <body> of HA's page

    def test_newer_font_variable_and_glass_theme(self):
        ha = dict(HA_LIGHT, **{"apple-hg-neutral": "linear-gradient(#123, #456)"})
        del ha["paper-font-body1_-_font-family"]
        ha["ha-font-family-body"] = "Figtree, sans-serif"
        s = theme(ha=ha)["start"]
        self.assertEqual(s["vars"]["--fooodie-font"], "Figtree, sans-serif")
        self.assertEqual(s["vars"]["--apple-hg-neutral"], "linear-gradient(#123, #456)")   # theme with Fooodie glass keeps it
        self.assertEqual(s["classes"], ["ha-theme", "light"])

    def test_follows_theme_and_dark_mode_live(self):
        r = theme(ha=HA_LIGHT, steps=[{"name": "dark", "ha": HA_DARK},
                                      {"name": "rgb", "ha": {"primary-background-color": "rgb(250, 250, 250)"}},
                                      {"name": "short", "ha": {"primary-background-color": "#222"}},
                                      {"name": "odd", "ha": {"primary-background-color": "var(--x)"}, "haDark": True}])
        self.assertEqual(r["dark"]["vars"]["--primary-background-color"], "#111111")
        self.assertEqual(r["dark"]["vars"]["--card-background-color"], "#1c1c1c")
        self.assertIn("dark", r["dark"]["classes"])
        self.assertIn("light", r["rgb"]["classes"])
        self.assertIn("dark", r["short"]["classes"])
        self.assertIn("light", r["odd"]["classes"])        # not a plain colour: the system (light here) decides

    def test_ha_theme_removed_variables_go_away(self):
        r = theme(ha=HA_LIGHT, steps=[{"name": "less", "ha": {"accent-color": None}}])
        self.assertNotIn("--fooodie-accent", r["less"]["vars"])

    def test_own_design_and_switching(self):
        r = theme(ha=HA_LIGHT, systemDark=True, storage={"fooodie_design": '"own"'},
                  steps=[{"name": "own_light", "systemDark": False, "ask": True},
                         {"name": "ha", "design": "ha"}, {"name": "back", "design": "own"}])
        self.assertEqual((r["start"]["design"], r["start"]["vars"], r["start"]["classes"]), ("own", {}, ["dark"]))
        self.assertEqual((r["own_light"]["classes"], r["asked"]), (["light"], "own"))
        self.assertEqual(r["set_ha"], "ha")
        self.assertEqual((r["ha"]["vars"]["--primary-color"], r["ha"]["stored"]), ("#03a9f4", '"ha"'))
        self.assertEqual((r["back"]["vars"], r["back"]["classes"], r["back"]["stored"]), ({}, ["light"], '"own"'))

    def test_unknown_or_broken_stored_value_means_ha(self):
        self.assertEqual(theme(ha=HA_LIGHT, storage={"fooodie_design": "{nope"})["start"]["design"], "ha")
        r = theme(ha=HA_LIGHT, storageFull=True, steps=[{"name": "x", "design": "anything"}])
        self.assertEqual((r["set_anything"], r["x"]["design"]), ("ha", "ha"))

    def test_without_ha_page_system_colours(self):
        for where in ({"otherOrigin": True}, {"alone": True}):
            r = theme(systemDark=True, steps=[{"name": "light", "systemDark": False}], **where)
            self.assertEqual((r["start"]["vars"], r["start"]["classes"], r["start"]["observed"]), ({}, ["dark"], []))
            self.assertEqual(r["light"]["classes"], ["light"])


class DesignSetting(Base):
    def test_remembered_per_person_only_known_values(self):
        self.assertEqual(self.as_device(A, "/api/remember", {"name": "design", "value": "dark-red"})[0], 400)
        self.assertEqual(self.as_device(A, "/api/remember", {"name": "design", "value": "own"})[0], 200)
        self.assertEqual(self.as_device(A, "/api/remember")[1], {"design": "own"})

    def test_card_offers_it_only_on_the_sidebar_page(self):
        with io.open(CARD, encoding="utf-8") as f:
            js = f.read()
        self.assertIn('if (typeof window.fooodieDesign === "function")', js)
        self.assertIn('this._mem("design", s.value)', js)
        # the browser-wide value is only shown until the person's own choice arrives – never saved for another person
        self.assertIn('window.fooodieDesign(s.design || "ha")', js)
        start = js.index("First time: take over what was only remembered locally")
        migrated = js[start:js.index(") {", js.index("for (const n of", start))]
        self.assertIn('"servings"', migrated)
        self.assertNotIn('"design"', migrated)
        self.assertIn("--ef-today: var(--fooodie-accent, #FF9F0A)", js)
        self.assertIn("--ef-font: var(--fooodie-font,", js)
