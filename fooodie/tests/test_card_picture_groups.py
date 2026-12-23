# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: “New AI image” behind “Change picture”, and group headings of the ingredients that stay inside their list."""
import re
import unittest

from tests.test_card_startup import CARD, NODE, run

FIELD = r"""
const result = [];
const node = (tag, cls, text) => ({ tag, cls: cls || "", text: text || "", kids: [], value: "",
  append(...x) { this.kids.push(...x); }, prepend(...x) { this.kids.unshift(...x); },
  replaceChildren(...x) { this.kids = x; }, addEventListener(kind, f) { this[kind] = f; }, setAttribute() {}, focus() { focused = this.text; } });
const all = (n) => n.kids.flatMap((k) => [k, ...all(k)]);
let focused = null; globalThis.confirm = (t) => { asked.push(t); return yes; };
let asked = [], yes = true;
const words = (n, hidden = false) => n.kids.flatMap((k) => [
  ...(k.tag === "button" || k.cls === "small" ? [[k.text, hidden || !!k.hidden]] : []), ...words(k, hidden || !!k.hidden)]);
for (const [r, status] of [[{ id: 1, image: 0 }, null], [{ id: 1, image: 3 }, { ai_images: true }], [{ id: 1, image: 3 }, { ai_images: false }]]) {
  const calls = [], sent = [], loads = [];
  const c = card({ _status: status, _dataState: "same as before", _rcache: {},
    _el: node, _load() { loads.push(c._dataState); }, _message: (t) => calls.push(t), _run: (f) => f(),
    _api: async (p, d) => {
      calls.push(p); sent.push(d);
      const away = "providers";
      return d.preview ? { preview: "data:image/jpeg;base64,NEW" + sent.length, away } : { image: p.endsWith("remove") ? 0 : 9, away };
    },
    _button: (t, f, cls) => {
      const b = node("button", cls, t); b.press = f; b.click = f;
      Object.defineProperty(b, "textContent", { get: () => b.text, set: (v) => { b.text = v; } });
      return b;
    } });
  const field = c._imageField(r, () => calls.push("drawn")), shown = words(field).filter(([t]) => t);
  const button = (t) => all(field).find((n) => n.tag === "button" && n.text.includes(t)), had = r.image, steps = [];
  const step = () => { steps.push([calls.splice(0), sent.splice(0), r.image]); };
  if (button("AI image")) { await button("AI image").press(); step(); }
  if (had && status.ai_images) {
    const wish = all(field).find((n) => /^Wish/.test(n.placeholder || "")), box = all(field).find((n) => n.cls === "ai-proposal");
    steps.push([box.hidden, all(box).filter((n) => n.tag === "img").map((n) => n.src)]);
    button("Keep the old one").press(); steps.push([box.hidden, box.kids.length, focused, r.image]);
    wish.value = " more noodles "; wish.keydown({ key: "x" }); await wish.keydown({ key: "Enter" }); await 0; await 0; await 0; step();
    button("Use this picture").press(); await 0; await 0; await 0; await 0; step();
  }
  if (had && status.ai_images) {                       // closed while it is painted: nothing opens any more, nothing is said
    const form = all(field).find((n) => n.cls === "image-shape"), box = all(field).find((n) => n.cls === "ai-proposal");
    box.replaceChildren(); form.isConnected = false; await button("New AI image").press(); step(); steps.push(box.kids.length); form.isConnected = true;
  }
  if (had) { yes = false; await button("Delete").press(); step(); yes = true; await button("Delete").press(); step(); }
  result.push({ shown, steps, asked: asked.splice(0), loads });
}
console.log(JSON.stringify(result));
"""


class Groups(unittest.TestCase):
    @unittest.skipUnless(NODE, "node not installed")
    def test_new_ai_image(self):
        none, there, off = run(FIELD)
        self.assertIn(["✨ AI image", False], none["shown"])
        self.assertIn(["✨ New AI image", True], there["shown"])                  # only after a tap on “Change picture”
        self.assertIn(["🗑 Delete picture", True], there["shown"])
        self.assertEqual(none["steps"], [[["recipe/1/ai_image", "AI image saved", "drawn"], [{}], 9]])       # nothing there: taken at once
        self.assertFalse([t for t, _hidden in none["shown"] if "Delete" in t])
        self.assertFalse([t for t, _hidden in off["shown"] if "AI" in t])         # switched off in the settings
        self.assertIn(["🗑 Delete picture", True], off["shown"])

    @unittest.skipUnless(NODE, "node not installed")
    def test_the_old_picture_stays_until_the_new_one_is_taken(self):
        ready = "The new picture is ready – use it or keep the old one"
        with_ai = run(FIELD)[1]
        first, box, kept, again, taken, closed, nothing, refused, away = with_ai["steps"]
        self.assertEqual(first, [["recipe/1/ai_image", ready], [{"preview": True, "wish": ""}], 3])
        self.assertEqual(box, [False, ["data:image/jpeg;base64,NEW1"]])
        self.assertEqual(kept, [True, 0, "✨ New AI image", 3])
        self.assertEqual(again, [["recipe/1/ai_image", ready], [{"preview": True, "wish": "more noodles"}], 3])
        self.assertEqual(taken, [["recipe/1/image", "Picture saved", "drawn"], [{"data": "data:image/jpeg;base64,NEW1", "asked": 3}], 9])
        self.assertEqual((closed[0], nothing), (["recipe/1/ai_image"], 0))
        self.assertEqual(with_ai["loads"], [None, None])                         # drawn anew even if plan and counts look the same
        self.assertEqual(refused, [[], [], 9])                                    # “no” to the question: nothing is sent
        self.assertEqual(away, [["recipe/1/image_remove", "Picture deleted", "drawn"], [{}], 0])

    def test_headings_stay_inside_the_list(self):
        with open(CARD, encoding="utf-8") as f:
            rules = re.findall(r"^[^\n{]*li\.i-group \{[^}]*\}", f.read(), re.M)
        self.assertEqual(len(rules), 3)
        for rule in rules:
            self.assertNotRegex(rule, r"(?:margin|left)[^;]*-\d")
            self.assertNotRegex(rule, r"padding:\d+px [1-9]")                    # flush with the tiles below


if __name__ == "__main__":
    unittest.main()
