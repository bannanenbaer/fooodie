# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: “New AI image” behind “Change picture”, and group headings of the ingredients that stay inside their list."""
import re
import unittest

from tests.test_card_startup import CARD, NODE, run

FIELD = r"""
const result = [];
const node = (tag, cls, text) => ({ tag, cls: cls || "", text: text || "", kids: [], append(...x) { this.kids.push(...x); }, addEventListener() {} });
const words = (n, hidden = false) => n.kids.flatMap((k) => [
  ...(k.tag === "button" || k.cls === "small" ? [[k.text, hidden || !!k.hidden]] : []), ...words(k, hidden || !!k.hidden)]);
for (const [r, status] of [[{ id: 1, image: 0 }, null], [{ id: 1, image: 3 }, { ai_images: true }], [{ id: 1, image: 3 }, { ai_images: false }]]) {
  let press; const calls = [];
  const c = card({ _status: status, _rcache: {}, _el: node, _load() {}, _message: (t) => calls.push(t), _run: (f) => f(),
    _api: async (p) => { calls.push(p); return { image: 9, away: "providers" }; },
    _button: (t, f, cls) => {
      const b = node("button", cls, t); if (/AI/.test(t)) press = f;
      Object.defineProperty(b, "textContent", { get: () => b.text, set: (v) => { b.text = v; } });
      return b;
    } });
  const shown = words(c._imageField(r, () => calls.push("drawn"))).filter(([t]) => t);
  if (press) await press();
  result.push({ shown, calls, image: r.image });
}
console.log(JSON.stringify(result));
"""


class Groups(unittest.TestCase):
    @unittest.skipUnless(NODE, "node not installed")
    def test_new_ai_image(self):
        none, there, off = run(FIELD)
        self.assertIn(["✨ AI image", False], none["shown"])
        self.assertIn(["✨ New AI image", True], there["shown"])                  # only after a tap on “Change picture”
        self.assertIn(["Replaces the picture shown now.", True], there["shown"])
        self.assertEqual((there["calls"], there["image"]), (["recipe/1/ai_image", "AI image saved", "drawn"], 9))
        self.assertFalse([t for t, _hidden in off["shown"] if "AI" in t])         # switched off in the settings

    def test_headings_stay_inside_the_list(self):
        with open(CARD, encoding="utf-8") as f:
            rules = re.findall(r"^[^\n{]*li\.i-group \{[^}]*\}", f.read(), re.M)
        self.assertEqual(len(rules), 3)
        for rule in rules:
            self.assertNotRegex(rule, r"(?:margin|left)[^;]*-\d")
            self.assertNotRegex(rule, r"padding:\d+px [1-9]")                    # flush with the tiles below


if __name__ == "__main__":
    unittest.main()
