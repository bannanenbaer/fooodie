# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Online demo (tools/demo.py, demo/mock.js): the mock layer answers like the real app, keeps nothing and sends nothing."""
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock as umock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
NODE = shutil.which("node")
spec = importlib.util.spec_from_file_location("demo_build", os.path.join(ROOT, "tools", "demo.py"))
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


def node(script, **values):
    """Run a script with the mock layer loaded as `Demo` and the given values as JSON constants; -> what it prints (JSON)."""
    head = "const Demo = require(%s);\n" % json.dumps(os.path.join(ROOT, "demo", "mock.js"))
    head += "".join("const %s = %s;\n" % (k, json.dumps(v, ensure_ascii=False)) for k, v in values.items())
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(head + script)
    try:
        out = subprocess.run([NODE, f.name], capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)
    finally:
        os.remove(f.name)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


def normal(plan):
    """Without what differs by nature (time stamps; votes in a different order)."""
    for t in plan["days"]:
        for v in t["suggestions"]:
            v.pop("ts", None)
            v["votes"] = sorted(v["votes"], key=lambda x: x["who"])
            for k in ("for_it", "against", "must"):
                v[k] = sorted(v[k])
        for c in t["courses"]:
            c.pop("ts", None)
            c.pop("id", None)
    return plan


class Recording(unittest.TestCase):
    def test_ids_out_of_order_stop_the_build(self):
        # the pictures are named by position in recipes.json: a recording whose ids moved (pictures of another run counted)
        # would show the wrong ones – it stops instead
        d = demo.data()
        ids = {r["key"]: i + 20 for i, r in enumerate(d["recipes"])}
        answer = umock.Mock(returncode=0, stdout=json.dumps({"ids": ids}))
        with umock.patch.object(demo.subprocess, "run", return_value=answer), self.assertRaisesRegex(SystemExit, "recipe ids"):
            demo.recorded("en", d)


@unittest.skipUnless(NODE, "node not installed")
class Mock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.en = demo.recorded("en")
        cls.texts = {"fr": {"Plan": "Plan"}}

    def run_js(self, script, **values):
        return node("const d = new Demo({en: rec}, texts, new Date(rec.built + 'T12:00'));\n" + script, rec=self.en, texts=self.texts, **values)

    def test_plan_like_the_real_app(self):
        mock = self.run_js("console.log(JSON.stringify(d.handle('GET', 'plan?days=7&who=Alex', null, 'en')[1]));")
        self.assertEqual(normal(mock), normal(json.loads(json.dumps(self.en["plan"]))))
        self.assertEqual([t["status"] for t in mock["days"]], ["majority", "fixed", "listed", "pending", "pending", "majority", "empty"])

    def test_the_sign_of_a_side_in_any_case(self):
        r = self.run_js("""
const seen = [];
for (const text of ['Rice', 'rice', 'Dumplings']) {
  const c = d.handle('POST', 'course', {date: rec.built, kind: 'side', text}, 'en')[1];
  seen.push(c.courses.find((x) => x.id === c.id).emoji);
}
console.log(JSON.stringify(seen));""")
        self.assertEqual(r, ["🍚", "🍚", "🍽️"])

    def test_the_sign_of_a_side_added_in_another_language(self):
        r = self.run_js("""
const de = {...rec, sides: {...rec.sides, sides: [{emoji: '🍚', name: 'Reis', amount: '75 g'}]}};
const two = new Demo({en: rec, de}, texts, new Date(rec.built + 'T12:00'));
const id = two.handle('POST', 'course', {date: rec.built, kind: 'side', text: 'Reis'}, 'de')[1].id;
const day = two.handle('GET', 'plan?days=1', null, 'en')[1].days[0];
console.log(JSON.stringify(day.courses.find((x) => x.id === id).emoji));""")
        self.assertEqual(r, "🍚")

    def test_vote_poll_and_reload(self):
        r = self.run_js("""
const day = d.handle('GET', 'plan?days=7', null, 'en')[1].days[3];
const before = d.handle('GET', 'poll?who=Alex', null, 'en')[1].cards.length;
d.handle('POST', 'poll', {start: day.date, days: 7}, 'en');
const cards = d.handle('GET', 'poll?who=Alex', null, 'en')[1].cards;
const v = d.handle('POST', 'vote', {suggestion_id: day.suggestions[1].id, value: 'yes'}, 'en')[1];
const again = new Demo({en: rec}, texts, new Date(rec.built + 'T12:00'));     // reloading the page
console.log(JSON.stringify({before, cards: cards.map((c) => c.title), status: v.day.status, missing: v.day.missing,
  fresh: again.handle('GET', 'plan?days=7', null, 'en')[1].days[3].status}));""")
        self.assertEqual(r["before"], 0)
        self.assertEqual(r["cards"], ["Vegetable curry with rice", "Mushroom risotto", "Tomato soup", "Chili sin carne", "Salmon with green beans"])
        self.assertEqual((r["status"], r["missing"]), ("drawn", []))
        self.assertEqual(r["fresh"], "pending")

    def test_suggest_rate_comment(self):
        r = self.run_js("""
const today = rec.built;
const one = rec.ids.bolognese, pancakes = rec.ids.pancakes;      // ids as recorded – never fixed numbers
const s = d.handle('POST', 'suggestion', {date: today, recipe_id: pancakes}, 'en')[1];
const rating = d.handle('POST', 'rating', {recipe_id: one, date: today, stars: 5}, 'en')[1];
const day = d.handle('GET', 'plan?days=1&who=Alex', null, 'en')[1].days[0];
d.handle('POST', `recipe/${one}/comment`, {text: 'More garlic', step: 1}, 'en');
const r1 = d.handle('GET', `recipe/${one}`, null, 'en')[1];
const empty = d.handle('POST', `recipe/${one}/comment`, {text: ' '}, 'de');
console.log(JSON.stringify({id: s.id, titles: day.suggestions.map((v) => v.title), mine: day.my_stars, rating,
  comments: r1.comments.map((c) => [c.who, c.text, c.step]), empty}));""")
        self.assertEqual(r["titles"], ["Spaghetti Bolognese", "Pancakes with berries"])
        self.assertEqual(r["mine"], {str(self.en["ids"]["bolognese"]): 5})
        self.assertEqual({k: r["rating"][k] for k in ("average", "count")}, {"average": 5, "count": 1})
        self.assertEqual(r["rating"]["mine"]["stars"], 5)
        self.assertEqual(r["comments"], [["Alex", "More garlic", 1]])
        self.assertEqual(r["empty"], [400, {"error": "Die Notiz ist leer."}])

    def test_kitchen_timers_in_memory(self):
        r = self.run_js("""
const a = d.handle('POST', 'timers', {seconds: 600, label: 'Pizza', recipe_id: 1, step: 2}, 'en')[1];
const again = d.handle('POST', 'timers', {seconds: 600, label: 'Pizza', recipe_id: 1, step: 2}, 'en')[1];
const list = d.handle('GET', 'timers', null, 'en')[1].timers;
const stop = () => d.handle('POST', 'timers/' + a.timer.id + '/stop', {}, 'en')[1];
const first = stop(), stopped = first.timers;
if (first.stopped.join() !== String(a.timer.id) || stop().stopped.length) throw new Error('ids of the stop');
console.log(JSON.stringify({same: again.timer.id === a.timer.id, n: list.length, rest: list[0].rest, label: list[0].label, stopped}));""")
        self.assertEqual((r["same"], r["n"], r["label"], r["stopped"]), (True, 1, "Pizza", []))
        self.assertTrue(598 <= r["rest"] <= 600)

    def test_kitchen_timers_counted_in_the_status_and_checked_like_the_app(self):
        r = self.run_js("""
const count = () => d.handle('GET', 'status', null, 'en')[1].timers;
const none = count();
d.handle('POST', 'timers', {seconds: 60, label: 'Tee'}, 'en');
const one = count();
const bad = [0, -5, 'x', undefined, 8 * 86400].map((seconds) => d.handle('POST', 'timers', {seconds, label: 'X'}, 'en')[0]);
console.log(JSON.stringify({none, one, bad, still: count()}));""")
        self.assertEqual(r, {"none": 0, "one": 1, "bad": [400, 400, 400, 400, 400], "still": 1})

    def test_ai_and_import_not_available(self):
        r = self.run_js("""
console.log(JSON.stringify(['plan/ai', 'import', 'recipe/3/translate', 'setup', 'key'].map((p) => d.handle('POST', p, {}, 'de'))
  .concat([d.handle('POST', 'import', {url: 'https://example.org'}, 'en'), d.handle('GET', 'mealie', null, 'en')])));""")
        self.assertEqual(r[0], [400, {"error": "In der Demo nicht verfügbar – KI und Rezept-Import brauchen Fooodie in Home Assistant."}])
        self.assertEqual(r[1], r[0])
        self.assertEqual(r[2], r[0])
        self.assertEqual(r[3], [400, {"error": "In der Demo nicht verfügbar."}])
        self.assertEqual(r[4], r[3])
        self.assertEqual(r[5][0], 400)
        self.assertIn("AI and recipe import", r[5][1]["error"])
        self.assertEqual(r[6], [400, {"error": "Not available in the demo."}])

    def test_status_languages_and_texts(self):
        r = self.run_js("""
console.log(JSON.stringify([d.handle('GET', 'status', null, 'en')[1], d.handle('GET', 'language/fr', null, 'en')[1],
  d.handle('GET', 'me', null, 'en')[1], d.handle('GET', 'recipes?status=preview,without_source,import_error', null, 'en')[1]]));""")
        status, fr, me, review = r
        self.assertEqual((status["configure"], status["setup"], status["languages"], status["recipes"]), (True, False, ["fr"], 13))
        self.assertEqual(fr, {"code": "fr", "texts": {"Plan": "Plan"}})
        self.assertEqual(me, {"who": "Alex"})
        self.assertEqual(review, {"recipes": []})

    def test_settings_shown_and_changed_only_in_memory(self):
        r = self.run_js("""
const s = d.handle('GET', 'settings', null, 'en')[1];
const ok = d.handle('POST', 'settings', {values: {days: 5, tv_cast: 'media_player.living_room_tv'}}, 'en')[1];
const lang = d.handle('POST', 'settings', {values: {language: 'de'}}, 'en');
const after = d.handle('GET', 'settings', null, 'en')[1].values;
const fresh = new Demo({en: rec}, texts, new Date(rec.built + 'T12:00')).handle('GET', 'settings', null, 'en')[1].values;
const db = d.handle('GET', 'db', null, 'en')[1];
console.log(JSON.stringify({cats: s.categories.map((c) => c[0]), tv: s.fields.find((f) => f.key === 'tv_cast'), voters: s.values.voters,
  ok: [ok.saved, ok.values.days], lang, after: [after.days, after.tv_cast], fresh: fresh.days, db: typeof db.free_mb}));""")
        self.assertIn("Storage & security", r["cats"])
        self.assertEqual((r["tv"]["field_type"], r["tv"]["domains"]), ("entity", ["media_player"]))
        self.assertEqual([x[1] for x in r["tv"]["classify"]], ["Kitchen display", "Living room TV"])    # made-up names, no HA
        self.assertEqual(r["voters"], ["Alex", "Sam", "Robin", "Kim"])
        self.assertEqual(r["ok"], [False, 5])                    # never saved for real
        self.assertEqual(r["lang"][0], 400)                       # the demo switches language with its own button
        self.assertEqual(r["after"], [5, "media_player.living_room_tv"])
        self.assertEqual(r["fresh"], 7)                           # reloading starts from scratch
        self.assertEqual(r["db"], "number")

    def test_dates_follow_today(self):
        r = self.run_js("""
const later = new Date(rec.built + 'T12:00'); later.setDate(later.getDate() + 10);
const e = new Demo({en: rec}, texts, later);
const p = e.handle('GET', 'plan?days=7', null, 'en')[1];
const st = e.handle('GET', 'stock', null, 'en')[1];
const pk = st.pantry[0].packages[0];
console.log(JSON.stringify({first: p.days[0].date, status: p.days[0].status, expiry: pk.expiry, days: pk.days}));""")
        import datetime as dt
        built = dt.date.fromisoformat(self.en["built"])
        self.assertEqual(r["first"], (built + dt.timedelta(days=10)).isoformat())
        self.assertEqual(r["status"], "majority")
        first = self.en["stock"]["pantry"][0]["packages"][0]
        self.assertEqual(r["expiry"], (dt.date.fromisoformat(first["expiry"]) + dt.timedelta(days=10)).isoformat())
        self.assertEqual(r["days"], first["days"])

    def test_shopping_and_pantry(self):
        r = self.run_js("""
const step1 = d.handle('POST', 'shopping', {only_days: true, days: 7}, 'en')[1];
const one = d.handle('POST', 'shopping/preview', {days: 7, days_choice: [rec.built]}, 'en')[1];
const pre = d.handle('GET', 'shopping/preview/' + one.job, null, 'en')[1];
const fill = d.handle('POST', 'shopping/fill', {days: 7, classify: ['carrot'], days_choice: [rec.built]}, 'en')[1];
const step1b = d.handle('POST', 'shopping', {only_days: true, days: 7}, 'en')[1];
const pantry = d.handle('POST', 'pantry', {name: 'salt', staple: false}, 'en')[1];
const st = d.handle('GET', 'stock', null, 'en')[1];
const out = d.handle('POST', 'stock/out', {id: st.pantry[0].packages[0].id}, 'en')[1];
const ean = d.handle('POST', 'stock/out', {ean: '4006381333931'}, 'en');
console.log(JSON.stringify({step1: step1.days.map((t) => t.title), recipes: [...new Set(pre.result.sections.flatMap((g) => g.post.flatMap((e) => e.recipes)))],
  fill: [fill.entries, fill.days.map((t) => t.title)], already: step1b.already.map((t) => t.title), pantry: pantry.pantry.map((x) => x.name), out, ean}));""")
        self.assertEqual(r["step1"][:3], ["+ Greek salad with feta", "Spaghetti Bolognese", "Pizza Margherita"])   # menu first, like the app
        self.assertEqual(set(r["recipes"]), {"Spaghetti Bolognese", "Greek salad with feta"})
        self.assertEqual(r["fill"], [1, ["+ Greek salad with feta", "Spaghetti Bolognese"]])
        self.assertEqual(r["already"], ["+ Greek salad with feta", "Spaghetti Bolognese"])     # the side too, like the server
        self.assertNotIn("salt", r["pantry"])
        self.assertTrue(r["out"]["ingredient"])
        self.assertEqual(r["ean"], [400, {"error": "Not available in the demo."}])     # no fake success for a scanned package

    def test_the_list_worked_out_again(self):
        """Another dish chosen since: offered, and the old one is forgotten with it; another period has nothing."""
        r = self.run_js("""
const step1 = (o) => d.handle('POST', 'shopping', {only_days: true, days: 7, ...o}, 'en')[1];
const was = step1().again;
d.shopped.add(rec.built + '|999');
const changed = step1().again, later = step1({start: '2999-01-01'}).again;
d.handle('POST', 'shopping/fill', {days: 7, classify: [], days_choice: [rec.built], new: true}, 'en');
console.log(JSON.stringify([was, changed, later, d.shopped.has(rec.built + '|999'), step1().again]));""")
        self.assertEqual(r, [False, True, False, False, True])

    def test_no_network_in_the_mock(self):
        js = pathlib.Path(os.path.join(ROOT, "demo", "mock.js")).read_text(encoding="utf-8")
        urls = set(re.findall(r"https?://[^\s\"'`)>]+", js)) - {"https://github.com/bannanenbaer/fooodie"}   # minus the SPDX head
        install = ("https://my.home-assistant.io/redirect/supervisor_add_addon_repository/"
                   "?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie")
        self.assertEqual(urls, {install})      # only the link in the banner
        self.assertEqual(re.findall(r"realFetch\(([^)]*)\)", js), ["new URL(f, here", "input, init"])
        self.assertNotIn("XMLHttpRequest", js)
        self.assertNotIn("sendBeacon", js)


class Data(unittest.TestCase):
    def test_made_up_family_and_recipes(self):
        d = demo.data()
        self.assertEqual(d["people"], ["Alex", "Sam", "Robin", "Kim"])
        self.assertTrue(10 <= len(d["recipes"]) <= 15)
        for r in d["recipes"]:
            self.assertEqual(set(r) & {"en", "de"}, {"en", "de"})
            self.assertIn(r["style"], demo.STYLES)
            for lang in ("en", "de"):
                self.assertTrue(r[lang]["title"] and r[lang]["ingredients"] and r[lang]["steps"])
        text = json.dumps(d)
        self.assertNotRegex(text, r"https?://|\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b|@")
        for s in d["plan"]:
            for v in s["suggestions"]:
                self.assertTrue(set(v["votes"]) <= set(d["people"]))

    def test_page_keeps_panel_and_adds_the_mock(self):
        panel = pathlib.Path(os.path.join(ROOT, "fooodie", "panel.html")).read_text(encoding="utf-8")
        page = demo.page(panel)
        self.assertLess(page.index('<script src="mock.js">'), page.index('<script src="card.js'))
        csp = re.search(r'\n<meta http-equiv="Content-Security-Policy" content="([^"]+)">', page)
        self.assertNotRegex(csp.group(1), r"https?:|\*|unpkg")       # no other server, also not card.js' barcode library
        for rule in ("default-src 'self'", "connect-src 'self'", "script-src 'self' 'unsafe-inline';"):
            with self.subTest(rule):
                self.assertIn(rule, csp.group(1))
        page = page.replace(csp.group(0), "")
        self.assertEqual(page.replace('<script src="mock.js"></script>\n', "").replace("Fooodie – demo", "Fooodie"), panel)
        with self.assertRaises(SystemExit):
            demo.page("<html></html>")

    def test_pictures_drawn_here(self):
        if importlib.util.find_spec("PIL") is None:
            self.skipTest("Pillow not installed")
        a, b = demo.picture("pizza", "pizza", (120, 80)), demo.picture("pizza", "pizza", (120, 80))
        self.assertEqual(a.size, (120, 80))
        self.assertEqual(a.tobytes(), b.tobytes())          # the same picture on every build
        for style in demo.STYLES:
            with self.subTest(style):
                self.assertEqual(demo.picture(style, style).size, (960, 640))

    def test_main_without_command(self):
        with umock.patch("builtins.print"):
            self.assertEqual(demo.main([]), 2)


if __name__ == "__main__":
    unittest.main()
