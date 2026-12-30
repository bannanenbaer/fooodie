# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: “New AI image” behind “Change picture”, and group headings of the ingredients that stay inside their list."""
import re
import unittest

from tests.test_card_startup import CARD, NODE, run

FIELD = r"""
const result = [];
const node = (tag, cls, text) => ({ tag, cls: cls || "", text: text || "", kids: [], value: "", isConnected: true,
  append(...x) { this.kids.push(...x); }, prepend(...x) { this.kids.unshift(...x); }, contains(x) { return all(this).includes(x); },
  replaceChildren(...x) { this.kids = x; }, addEventListener(kind, f) { this[kind] = f; }, setAttribute() {}, focus() { focused = this.text; },
  classList: { add() {}, remove() {} } });
const all = (n) => n.kids.flatMap((k) => [k, ...all(k)]);
let focused = null; globalThis.setTimeout = (f) => { later = f; return 1; }; globalThis.clearTimeout = () => {};
globalThis.document = { body: "body", activeElement: "body" };
let later = null, during = null, refuse = false, theirs = 0;
const words = (n, hidden = false) => n.kids.flatMap((k) => [
  ...(k.tag === "button" || k.cls === "small" ? [[k.text, hidden || !!k.hidden]] : []), ...words(k, hidden || !!k.hidden)]);
for (const [r, status] of [[{ id: 1, image: 0 }, null], [{ id: 1, image: 3 }, { ai_images: true }], [{ id: 1, image: 3 }, { ai_images: false }]]) {
  const calls = [], sent = [], loads = [];
  const c = card({ _status: status, _dataState: "same as before", _rcache: { 1: { image: r.image } }, shadowRoot: { activeElement: null },
    _el: node, _load() { loads.push(c._dataState); }, _message: (t) => calls.push(t), _run: (f) => f().catch((e) => { calls.push(e.message); return null; }),
    _api: async (p, d) => {
      calls.push(p); sent.push(d);
      if (during) during();
      if (refuse && d) throw new Error("refused");
      if (!d) return { image: theirs };                                    // the recipe, read again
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
  if (had) {                                            // the second tap deletes; one that comes too late is a first one again
    const away = button("Delete picture"), said = [];
    await away.press(); said.push(away.text); later(); said.push(away.text); step();
    await away.press(); said.push(away.text); step(); await away.press(); said.push(away.text); step(); steps.push(said);
  }
  const switched = all(field).filter((n) => /AI image|^Wish/.test(n.text + (n.placeholder || ""))).map((n) => n.cls);
  const groups = all(field).filter((n) => n.cls.includes("new-ai") || n.cls === "ai-proposal")
    .map((n) => [n.cls, words(n).some(([t]) => t.includes("Delete"))]);
  result.push({ shown, steps, switched, groups, loads: loads.slice(), cached: c._rcache[1].image });
}
// while something is sent, and when it is refused
for (const what of ["Use this picture", "Delete"]) {
  const r = { id: 1, image: 3 }, calls = [], inert = [], c = card({ _status: null, _rcache: {}, _el: node, _load() {}, _message: (t) => calls.push(t),
    shadowRoot: { activeElement: null }, _run: (f) => f().catch((e) => { calls.push(e.message); return null; }),
    _button: (t, f, cls) => Object.assign(node("button", cls, t), { press: f, click: f }),
    _api: async (p, d) => {
      inert.push([p, !!form.inert, status.text || status.textContent]);
      if (d && d.preview) return { preview: "data:NEW", away: "x" };
      if (refuse && d) throw new Error("refused");
      if (d) return { image: 7 };
      if (theirs === null) throw new Error("away");
      return { image: theirs };
    } });
  const field = c._imageField(r, () => calls.push("drawn"));
  const form = all(field).find((n) => n.cls === "image-shape"), status = field.kids.find((n) => n.cls === "small");
  const place = { querySelector: () => ({ focus: () => calls.push("focus on the new button") }) }; field.parentNode = place;
  const button = (t) => all(field).find((n) => n.tag === "button" && n.text.includes(t));
  await button("New AI image").press();
  const box = all(field).find((n) => n.cls === "ai-proposal"), press = async (elsewhere = "body") => {
    calls.length = inert.length = 0; focused = null; const b = button(what); c.shadowRoot.activeElement = b;
    b.focus = () => { focused = b.text; c.shadowRoot.activeElement = b; };
    if (what === "Delete") await b.press();
    const sending = b.press(); c.shadowRoot.activeElement = null; document.activeElement = elsewhere;
    await sending; document.activeElement = "body"; return [calls.slice(), inert.slice(), !!form.inert, status.textContent, focused, r.image, box.kids.length];
  };
  refuse = true;
  const out = [];
  for (theirs of [null, 3, 5]) out.push(await press());                   // not to be read; not the reason; someone's new one
  theirs = 5; out.push(await press("a note"));                             // the person writes elsewhere meanwhile: stays there
  refuse = false; out.push(await press()); out.push(await press("a note"));
  result.push(out);
}
// keys in the wish field; the picture refused because there is one meanwhile; the frame of the proposal
{
  const calls = [], r = { id: 1, image: 3 }; let release;
  const c = card({ _status: null, _rcache: {}, _el: node, _load() {}, _message() {}, shadowRoot: { activeElement: null }, _run: (f) => f(),
    _button: (t, f, cls) => Object.assign(node("button", cls, t), { press: f, click: f }),
    _api: async (p, d) => { calls.push(d); await new Promise((ok) => { release = ok; }); return { preview: "data:NEW", away: "x" }; } });
  const field = c._imageField(r, () => {}), wish = all(field).find((n) => /^Wish/.test(n.placeholder || ""));
  wish.keydown({ key: "Enter", isComposing: true }); const composing = calls.length;
  wish.keydown({ key: "Enter" }); wish.keydown({ key: "Enter" }); const once = calls.length;
  release(); for (let i = 0; i < 9; i++) await 0;
  result.push([composing, once, all(field).filter((n) => n.tag === "img").map((n) => n.alt)]);
  calls.length = 0; field.kids[0].press();                                 // painted by keys: on to “Use this picture”, unless …
  for (const elsewhere of [null, "body", "a field somewhere"]) {
    const ai = all(field).find((n) => n.tag === "button" && n.text.includes("AI image"));
    focused = null; c.shadowRoot.activeElement = ai; const painted = ai.press();
    c.shadowRoot.activeElement = null; document.activeElement = elsewhere; release(); await painted; result.push(focused);
  }
  const none = { id: 1, image: 0 }, drawn = [];
  const d = card({ _status: null, _rcache: {}, _el: node, _load() {}, _message() {}, shadowRoot: { activeElement: null },
    _run: (f) => f().catch(() => null), _button: (t, f, cls) => Object.assign(node("button", cls, t), { press: f, click: f }),
    _api: async (p, data) => { if (data) throw new Error("refused"); return { image: 8 }; } });
  const empty = d._imageField(none, () => drawn.push(none.image)), paint = all(empty).find((n) => n.text.includes("AI image"));
  await paint.press();
  result.push(drawn);
  // an upload for a recipe without a picture: no AI picture is ordered meanwhile
  let state = []; d._api = async () => { state.push(paint.disabled); return { image: 9 }; };
  all(empty).find((n) => n.type === "url").value = "https://x.example/a.jpg";
  await all(empty).find((n) => n.text === "Accept").press(); await 0; await 0; await 0; await 0; state.push(paint.disabled);
  result.push(state);
}
console.log(JSON.stringify(result));
"""


class Groups(unittest.TestCase):
    @unittest.skipUnless(NODE, "node not installed")
    def test_new_ai_image(self):
        none, there, off = run(FIELD)[:3]
        self.assertIn(["✨ AI image", False], none["shown"])
        self.assertIn(["✨ New AI image", True], there["shown"])                  # only after a tap on “Change picture”
        self.assertIn(["🗑 Delete picture", True], there["shown"])
        self.assertEqual(none["steps"], [[["recipe/1/ai_image", "AI image saved", "drawn"], [{"asked": 0}], 9]])       # nothing there: taken at once
        self.assertFalse([t for t, _hidden in none["shown"] if "Delete" in t])
        self.assertIn(["🗑 Delete picture", True], off["shown"])

    @unittest.skipUnless(NODE, "node not installed")
    def test_ai_images_switched_on_while_a_recipe_is_open(self):
        """The controls are always there; a class of the card hides them, so they appear without opening it again."""
        for field in run(FIELD)[:3]:
            self.assertIn("button ai ai-image", field["switched"])
        states = run("""const marks = {}, seen = []; let on = false;
          const c = card({ _h: {}, _c: { direct: true }, _levelOpen: () => true, _days: () => 7, _render() {},
            _deviceConfirm: async () => {}, _trLoad: async () => {}, _welcomeCheck: async () => {}, _newsCheck() {},
            _tapCheck() {}, _votesCheck() {}, classList: { toggle(name, there) { marks[name] = there; } },
            _api: async (path) => path === "status" ? { ai: true, ai_images: on, pantry: false } : {} });
          for (on of [false, true]) { c._ts = 0; await c._load(); seen.push(marks["no-ai-images"]); }
          console.log(JSON.stringify(seen));""")
        self.assertEqual(states, [True, False])
        with open(CARD, encoding="utf-8") as f:
            hidden = re.search(r"^:host\(\.no-ai-images\)[^{]*{ display:none !important; }$", f.read(), re.M)
        rules = hidden.group().split("{")[0].split(",")
        classes = {c for rule in rules for c in re.findall(r"\.([\w-]+)", rule.split()[1])}
        for name, kept in run(FIELD)[2]["groups"]:
            self.assertEqual(bool(classes & set(name.split())), not kept, name)      # deleting a picture stays possible

    @unittest.skipUnless(NODE, "node not installed")
    def test_ai_images_switched_off_under_the_keyboard(self):
        """The focus goes on to a button of the same field that is still shown; anything else keeps it."""
        got = run("""const at = [];
          // a stand-in for an element: the classes and attributes on its way up to the field
          const el = (name, way, field) => ({ name, focus() { at.push(name); },
            closest: (s) => s === ".image-field" ? field : s.split(", ").some((x) => way.includes(x)) || null });
          for (const open of [true, false]) {
            const field = {}, form = open ? [] : ["[hidden]"];
            const wish = el("wish", [".ai-wish", ...form], field), ai = el("ai", [".ai-image", ...form], field);
            const photo = el("photo", form, field), change = el("change", open ? ["[hidden]"] : [], field);
            field.querySelectorAll = () => [change, ai, photo];
            for (const [now, on] of [[wish, false], [ai, false], [photo, false], [wish, true], [null, false]]) {
              at.push(open ? "open" : "closed");
              const root = { activeElement: now };
              card({ _status: { ai_images: on }, shadowRoot: root, classList: { toggle() {} } })._aiImagesMark();
            }
          }
          console.log(JSON.stringify(at));""")
        self.assertEqual(got, ["open", "photo", "open", "photo", "open", "open", "open",
                               "closed", "change", "closed", "change", "closed", "closed", "closed"])

    @unittest.skipUnless(NODE, "node not installed")
    def test_the_old_picture_stays_until_the_new_one_is_taken(self):
        ready = "The new picture is ready – use it or keep the old one"
        with_ai = run(FIELD)[1]
        first, box, kept, again, taken, closed, nothing, late, first_tap, away, said = with_ai["steps"]
        self.assertEqual(first, [["recipe/1/ai_image", ready], [{"preview": True, "wish": "", "asked": 3}], 3])
        self.assertEqual(box, [False, ["data:image/jpeg;base64,NEW1"]])
        self.assertEqual(kept, [True, 0, "✨ New AI image", 3])
        self.assertEqual(again, [["recipe/1/ai_image", ready], [{"preview": True, "wish": "more noodles", "asked": 3}], 3])
        self.assertEqual(taken, [["recipe/1/image", "Picture saved", "drawn"], [{"data": "data:image/jpeg;base64,NEW1", "asked": 3}], 9])
        self.assertEqual((closed[0], nothing), (["recipe/1/ai_image"], 0))
        self.assertEqual(with_ai["loads"], [None, None])                         # drawn anew even if plan and counts look the same
        self.assertEqual((late, first_tap), ([[], [], 9], [[], [], 9]))           # one tap: nothing is sent
        self.assertEqual(said, ["Really delete?", "🗑 Delete picture", "Really delete?", "🗑 Delete picture"])
        self.assertEqual(away, [["recipe/1/image_remove", "Picture deleted", "drawn"], [{"asked": 9}], 0])
        self.assertEqual(with_ai["cached"], 0)                                    # opened again, the recipe shows the same

    @unittest.skipUnless(NODE, "node not installed")
    def test_one_change_at_a_time_and_a_refused_one(self):
        take, delete, keys, focus, on_the_body, elsewhere, refused, upload = run(FIELD)[3:]
        self.assertEqual((focus, on_the_body, elsewhere, upload), ("Use this picture", "Use this picture", None, [True, False]))
        for steps, path, note, done in ((take, "image", "Loading picture …", "Picture saved"), (delete, "image_remove", "", "Picture deleted")):
            sent = ["recipe/1/" + path, True, note]                                # nothing can be pressed meanwhile
            button = "Use this picture" if path == "image" else "🗑 Delete picture"
            again = [sent, ["recipe/1", False, ""]]
            # refused: the picture is looked at again; the proposal stays, and so does the focus
            self.assertEqual(steps[0], [["refused"], again, False, "", button, 3, 2])
            self.assertEqual(steps[1], [["refused"], again, False, "", button, 3, 2])
            # someone else's picture is there: it is shown, the next try is about that one
            self.assertEqual(steps[2][0], ["refused", "drawn", "focus on the new button"])
            self.assertEqual(steps[2][5], 5)
            self.assertEqual((steps[3][0], steps[3][4]), (["refused"], None))      # the focus stays where the person went on
            self.assertEqual(steps[4][0], [done, "drawn", "focus on the new button"])
            self.assertEqual(steps[5][0], [done, "drawn"])
        self.assertEqual(keys, [0, 1, ["New picture"]])                            # not while a word is being composed, not twice
        self.assertEqual(refused, [8, 9])                                         # their picture, then the upload

    def test_headings_stay_inside_the_list(self):
        with open(CARD, encoding="utf-8") as f:
            rules = re.findall(r"^[^\n{]*li\.i-group \{[^}]*\}", f.read(), re.M)
        self.assertEqual(len(rules), 3)
        for rule in rules:
            self.assertNotRegex(rule, r"(?:margin|left)[^;]*-\d")
            self.assertNotRegex(rule, r"padding:\d+px [1-9]")                    # flush with the tiles below


if __name__ == "__main__":
    unittest.main()
