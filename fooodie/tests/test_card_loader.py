# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""fooodie-loader.js (dashboard card for app-only installs), run in node with stand-ins for the browser and Home Assistant."""
import json
import os
import shutil
import subprocess  # nosec B404 – runs node on our own loader
import tempfile
import unittest

LOADER = os.path.join(os.path.dirname(__file__), "..", "fooodie-loader.js")
NODE = shutil.which("node")

SCRIPT = r"""
const cfg = %s;
const calls = [];
const defined = new Set(cfg.defined ? ["fooodie-card"] : []);
globalThis.window = globalThis;
globalThis.location = { origin: "http://ha.local:8123", protocol: cfg.https ? "https:" : "http:" };
globalThis.customElements = { get: (n) => defined.has(n) };
let cookie = "";
const panels = !cfg.panel ? { other: { component_name: "lovelace" } } : cfg.custom
  ? { app: { component_name: "custom", config: { ingress: cfg.panel } } } : { app: { component_name: "app", config: { addon: cfg.panel } } };
const hass = { panels, callWS: async (m) => {
  calls.push(m);
  if (cfg.hang && m.type === cfg.hang) return new Promise(() => {});
  if (m.type.startsWith("supervisor/ingress/") && cfg.older) throw new Error("Unknown command.");
  if (m.type === "supervisor/ingress/info") return { ingress_url: cfg.url };
  if (m.type === "supervisor/ingress/session") return { session: "s1" };
  if (m.type === "supervisor/api" && cfg.denied) throw new Error("Unauthorized");
  if (m.type === "supervisor/api" && m.endpoint === "/addons/" + cfg.panel + "/info") return { ingress_url: cfg.url };
  if (m.type === "supervisor/api" && m.endpoint === "/ingress/session") return { session: "s0" };
  throw new Error("unknown " + m.type);
} };
globalThis.document = { querySelector: () => (cfg.noHass ? null : { hass }) };
Object.defineProperty(document, "cookie", { set: (v) => { cookie = v; }, get: () => cookie });
const warned = [];
console.warn = (...a) => warned.push(a.join(" "));
if (cfg.fastTimers) { const st = setTimeout; globalThis.setTimeout = (f, ms) => st(f, Math.min(ms, 5)); }
const src = require("fs").readFileSync(process.argv[2], "utf8")
  .replace(/await import\(/, "await (async (u) => { calls.push({ import: u }); })(");   // node cannot import over HTTP
eval(src);
if (cfg.twice) eval(src);
(async () => {
  await window.__fooodieLoaded;
  process.stdout.write(JSON.stringify({ calls, cookie, warned, state: window.__fooodieIngress || null, again: window.__fooodieLoader }));
})();
"""


def run(**cfg):
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(SCRIPT % json.dumps(cfg))
    try:
        out = subprocess.run([NODE, f.name, LOADER], capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)  # nosec B603
    finally:
        os.remove(f.name)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


URL = "/api/hassio_ingress/abc/"


@unittest.skipUnless(NODE, "node not installed")
class Loader(unittest.TestCase):
    def test_opens_a_session_and_loads_the_card_of_the_app(self):
        r = run(panel="6f55c9f0_fooodie", url=URL)
        self.assertEqual(r["calls"][:2], [{"type": "supervisor/ingress/info", "slug": "6f55c9f0_fooodie"},
                                          {"type": "supervisor/ingress/session", "slug": "6f55c9f0_fooodie"}])
        self.assertEqual(r["calls"][2], {"import": "http://ha.local:8123" + URL + "card.js"})        # absolute address
        self.assertEqual(r["cookie"], "ingress_session=s1;path=/api/hassio_ingress/;SameSite=Strict")
        self.assertEqual((r["state"]["base"], r["state"]["session"], r["state"]["pending"]), (URL, "s1", None))
        self.assertEqual(r["warned"], [])

    def test_secure_cookie_on_https(self):
        self.assertTrue(run(panel="local_fooodie", url=URL, https=True)["cookie"].endswith(";Secure"))

    def test_card_already_there_loads_nothing(self):
        r = run(panel="6f55c9f0_fooodie", url=URL, defined=True)
        self.assertEqual((r["calls"], r["cookie"]), ([], ""))

    def test_loaded_once_per_page(self):
        r = run(panel="6f55c9f0_fooodie", url=URL, twice=True)
        self.assertEqual(sum(1 for c in r["calls"] if "import" in c), 1)

    def test_without_fooodie_panel_it_warns_and_tries_again_later(self):
        r = run(panel=None, url=URL)
        self.assertEqual(r["calls"], [])
        self.assertIn("no Fooodie app panel", r["warned"][0])
        self.assertFalse(r["again"])

    def test_another_app_named_like_fooodie_does_not_count(self):
        self.assertIn("no Fooodie app panel", run(panel="x_notfooodie", url=URL)["warned"][0])

    def test_a_strange_ingress_address_is_refused(self):
        r = run(panel="6f55c9f0_fooodie", url="https://evil.example/x/")
        self.assertIn("no Ingress address", r["warned"][0])
        self.assertFalse(any("import" in c for c in r["calls"]))
        self.assertEqual(r["cookie"], "")

    def test_an_unanswered_call_is_tried_the_older_way(self):
        r = run(panel="6f55c9f0_fooodie", url=URL, hang="supervisor/ingress/session", fastTimers=True)
        self.assertEqual(r["calls"][2], {"type": "supervisor/api", "endpoint": "/ingress/session", "method": "post"})
        self.assertEqual((r["state"]["session"], r["warned"]), ("s0", []))

    def test_when_both_ways_are_refused_it_warns(self):
        r = run(panel="6f55c9f0_fooodie", url=URL, older=True, denied=True)
        self.assertIn("Unauthorized", r["warned"][0])
        self.assertFalse(any("import" in c for c in r["calls"]))

    def test_without_home_assistant_it_gives_up(self):
        r = run(panel="6f55c9f0_fooodie", url=URL, noHass=True, fastTimers=True)
        self.assertIn("Home Assistant is not ready", r["warned"][0])
        self.assertEqual(r["calls"], [])

    def test_before_home_assistant_2026_11_the_older_calls_are_used(self):
        r = run(panel="6f55c9f0_fooodie", url=URL, older=True)
        self.assertEqual([c.get("type") or "import" for c in r["calls"]],
                         ["supervisor/ingress/info", "supervisor/api", "supervisor/ingress/session", "supervisor/api", "import"])
        self.assertEqual(r["calls"][1], {"type": "supervisor/api", "endpoint": "/addons/6f55c9f0_fooodie/info", "method": "get"})
        self.assertEqual(r["calls"][3], {"type": "supervisor/api", "endpoint": "/ingress/session", "method": "post"})
        self.assertEqual(r["state"]["session"], "s0")

    def test_the_panel_format_before_home_assistant_2026_2_is_found(self):
        r = run(panel="6f55c9f0_fooodie", url=URL, custom=True, older=True)
        self.assertEqual(r["calls"][0], {"type": "supervisor/ingress/info", "slug": "6f55c9f0_fooodie"})
        self.assertEqual((r["state"]["session"], r["warned"]), ("s0", []))
