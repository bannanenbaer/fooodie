# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""A recipe is changed while the card still waits for an older answer about it: the change stays, and so does the
warning at what was added."""
import json
import unittest

from tests.test_card_cook_reconnect import PAGE
from tests.test_card_startup import NODE, run

# the server's recipe, and answers that are held back until go()
SLOW = """
  let stored = { id: 7, title: "Nudeln", ingredients: ["200 g Nudeln"], steps: ["Kochen."],
    allergy: { ingredients: [] } };
  const newer = { ...stored, ingredients: ["200 g Nudeln", "1 Kiwi"], allergy: { ingredients: [1] } };
  let waiting = [], asked = 0;
  const anna = (c) => Object.assign(c, { _h: { user: { name: "Anna" } }, _c: { direct: true },     // may do everything
    _plan: { voters: ["Anna"], admins: ["Anna"], days: [] } });
  const answer = (path) => {
    const now = stored; asked += path === "recipe/7";
    return new Promise((ok, no) => waiting.push([() => ok(now), no])); };
  const go = async () => { for (const [ok] of waiting.splice(0)) ok(); await new Promise((ok) => setImmediate(ok)); };
"""


@unittest.skipUnless(NODE, "node not installed")
class LateAnswer(unittest.TestCase):
    maxDiff = None

    def read(self, change):
        """The view reads, the change comes, the old answer arrives -> [ingredients the view gets, kept ones, asked]."""
        return run(SLOW + """const c = card({ _rcache: {}, _load: () => {}, _api: answer });
          const view = c._recipeFresh(7); %s
          await go(); await go(); await go(); const got = await view;
          console.log(JSON.stringify([got.ingredients.length, c._rcache[7].ingredients.length, asked]));""" % change)

    def test_nothing_changed(self):
        self.assertEqual(self.read(""), [1, 1, 1])

    def test_a_change_made_meanwhile_stays(self):
        for name, change in {
                "saved": "stored = newer; c._recipeStored(newer);",
                "saved, its notes not readable":
                    "stored = newer; c._recipeStored({ ...newer, view_incomplete: true });",
                "dropped from what is kept": "stored = newer; c._recipeChanged(7);",
                "another language": "stored = newer; c._rcache = {};"}.items():
            with self.subTest(name):
                self.assertEqual(self.read(change), [2, 2, 2])

    def test_out_of_reach_when_asked_again(self):
        """The recipe saved here is shown, and that its marks may be old."""
        got = run(SLOW + """const c = card({ _rcache: {}, _load: () => {}, _api: answer });
          const view = c._recipeFresh(7); c._recipeStored(newer); await go();
          waiting[0][1](new Error("no network")); const r = await view;
          console.log(JSON.stringify([r.ingredients.length, r.allergy.unknown, asked]));""")
        self.assertEqual(got, [2, True, 2])

    def test_cooking_starts_with_the_recipe_as_changed(self):
        got = run(PAGE + SLOW + """const c = make("cook", { _api: answer, _vl: [], _load: () => {} });
          const begun = c._cooking_mode({ id: 7 }, "2026-12-26", null);
          stored = newer; c._recipeStored(newer); await go(); await go(); await begun; await settle();
          await tap(c, "All ingredients");
          const shown = c.tree.querySelector(".cook").all().some((x) => x.textContent === "1 Kiwi");
          console.log(JSON.stringify([shown, asked])); c._cookCleanup(); process.exit(0);""")
        self.assertEqual(got, [True, 2])

    def test_cooking_starts_out_of_reach_after_a_change(self):
        """The first answer is too old, the second does not come: cooked as saved here, not as the view had it."""
        got = run(PAGE + SLOW + """const c = make("cook", { _api: answer, _vl: [], _load: () => {} });
          const old = stored, begun = c._cooking_mode(old, "2026-12-26", null);
          c._recipeStored(newer); await go();
          for (const [, no] of waiting.splice(0)) no(new Error("no network"));
          await begun; await tap(c, "All ingredients");
          console.log(JSON.stringify(c.tree.querySelector(".cook").all().some((x) => x.textContent === "1 Kiwi")));
          c._cookCleanup(); process.exit(0);""")
        self.assertTrue(got)

    def test_cooking_starts_out_of_reach_from_a_newer_view(self):
        """The view that starts it has the recipe newer than what is kept here: cooked as the view had it."""
        got = run(PAGE + SLOW + """const c = make("cook", { _rcache: { 7: stored }, _api: answer, _vl: [],
            _load: () => {} });
          const begun = c._cooking_mode(newer, "2026-12-26", null);
          for (const [, no] of waiting.splice(0)) no(new Error("no network"));
          await begun; await tap(c, "All ingredients");
          console.log(JSON.stringify(c.tree.querySelector(".cook").all().some((x) => x.textContent === "1 Kiwi")));
          c._cookCleanup(); process.exit(0);""")
        self.assertTrue(got)

    def test_cooking_goes_on_with_a_change_when_the_answer_takes_too_long(self):
        got = run(PAGE + SLOW + """const c = make("cook", { _api: answer, _vl: [], _load: () => {} });
          const began = Date.now(), kept = { recipe: stored, began, at: began, step: 0, timers: [] };
          const begun = c._cooking_mode(stored, "2026-12-26", null, kept);
          c._recipeStored(newer); await go(); await pass(4001); await begun; await tap(c, "All ingredients");
          console.log(JSON.stringify([asked,
            c.tree.querySelector(".cook").all().some((x) => x.textContent === "1 Kiwi")]));
          c._cookCleanup(); process.exit(0);""")
        self.assertEqual(got, [2, True])

    def test_of_two_tapped_in_a_row_the_later_one_opens(self):
        got = run(PAGE + """const res = {};
          const tapped = {
            review: (c, id) => c.level.all().filter((x) => x.className === "line")[id - 1].on.click(),
            short: (c, id) => c._recipeShort(id, c.level),
            recipe: (c, id) => { c._show("recipe", { id }); },
          };
          for (const view of Object.keys(tapped)) for (const first of [1, 2]) {
            const held = {}, shown = [];
            const c = make(view, { _focus() {}, _dialogRole() {}, _scrollLock() {},
              _recipeView: (_, r) => shown.push(r.id), _preview: (_, r) => shown.push(r.id),
              _api: (path) => path.startsWith("recipe/") ? new Promise((ok) => { held[path] = ok; })
                : Promise.resolve({ recipes: [{ id: 1, title: "A" }, { id: 2, title: "B" }] }) });
            c.level = c.tree.querySelector(".level"); await c._f_review();
            tapped[view](c, 1); tapped[view](c, 2);
            for (const id of [first, 3 - first]) { held["recipe/" + id]({ id, title: "x" }); await settle(); }
            (res[view] = res[view] || []).push(shown); }
          console.log(JSON.stringify(res)); process.exit(0);""")
        self.assertEqual(got, dict.fromkeys(["review", "short", "recipe"], [[2], [2]]))

    def test_a_view_left_meanwhile_opens_nothing(self):
        """The recipe comes late: shown only if the view that asked for it is still the open one."""
        got = run(PAGE + SLOW + """const res = {};
          const views = {
            recipe: (c) => c._show("recipe", { id: 7 }),
            short: (c, from) => c._recipeShort(7, from),
            review: async (c) => { await c._f_review(); c.level.all().find((x) => x.className === "line").on.click(); },
          };
          const left = {
            stays: () => {},
            closed: (c) => Card.prototype._to.call(c),
            replaced: (c) => c._window("Another one"),
            "another one asked for": (c) => { c._f_nothing = () => {}; c._show("nothing"); },
            "cooking mode begun": (c) => { c._cookRun = (c._cookRun || 0) + 1; },
            voted: (c, from) => from.remove(),
          };
          for (const view of Object.keys(views)) for (const way of Object.keys(left)) {
            const c = make(view, { _trap() {}, _focus() {}, _dialogRole() {}, _scrollLock() {},
              _recipeView: () => { shown += 1; }, _preview: () => { shown += 1; },
              _api: (path) => path === "recipe/7" ? answer(path) : Promise.resolve({ recipes: [stored] }) });
            let shown = 0; c.level = c.tree.querySelector(".level");
            const from = el("button"); c._window("Cards").append(from);
            views[view](c, from); await settle(); left[way](c, from); await go(); await settle();
            (res[way] = res[way] || {})[view] = shown; }
          console.log(JSON.stringify(res)); process.exit(0);""")
        none = {"recipe": 0, "short": 0, "review": 0}
        self.assertEqual(got, {
            "stays": {"recipe": 1, "short": 1, "review": 1}, "closed": none, "replaced": none,
            "another one asked for": none, "cooking mode begun": none, "voted": {"recipe": 1, "short": 0, "review": 1}})

    def test_what_opens_by_itself_waits_for_the_recipe_asked_for(self):
        """The vote does not take the place of the recipe that was tapped, also if that one does not come."""
        got = run(PAGE + SLOW + """const res = [], cards = [{ suggestion_id: 1 }];
          for (const comes of [true, false]) {
            const c = make("view", { _focus() {}, _dialogRole() {}, _scrollLock() {},
              _tapLater: Card.prototype._tapLater, _recipeView() {},
              _f_swipe() { this._window("Vote"); },
              _api: (path) => path === "recipe/7" ? answer(path) : Promise.resolve({ cards }) });
            dash.append(c); anna(c)._c.size = "large"; await settle();
            const names = () => c.tree.querySelector(".level").all().filter((x) => x.tagName === "b")
              .map((x) => x.textContent);
            location.href = "http://ha/?fooodie=vote"; globalThis.history = { replaceState() {} };
            const view = c._show("recipe", { id: 7 }); await c._tapCheck(); const during = names();
            if (comes) await go(); else waiting.pop()[1](new Error("no network"));
            await view; await pass(500); res.push([during, names()]); }
          console.log(JSON.stringify(res)); process.exit(0);""")
        self.assertEqual(got, [[[], ["Nudeln"]], [[], ["Vote"]]])

    def test_the_first_setup_waits_for_the_recipe_asked_for(self):
        got = run("""const shown = [];
          const c = card({ _h: {}, _c: { direct: true }, _viewsLoading: 1, _levelOpen: () => false, _days: () => 7,
            _render() {}, _deviceConfirm: async () => {}, _trLoad: async () => {}, _welcomeCheck: async () => {},
            _newsCheck() {}, _tapCheck() {}, _votesCheck() {},
  classList: { toggle() {} }, _show: (kind) => shown.push(kind),
            _api: async (path) => path === "status" ? { setup: true, pantry: false } : {} });
          await c._load(); const during = [...shown]; c._viewsLoading = 0; await c._load();
          console.log(JSON.stringify([during, shown]));""")
        self.assertEqual(got, [[], ["setup"]])

    def test_a_cooking_start_before_another_view_opens_nothing(self):
        """Cooking mode is tapped, then a recipe or a side dish: that is shown, whichever answer comes first."""
        got = run(PAGE + SLOW + """const res = [], dish = { ...stored, id: 8 };
          for (const start of ["_cookFromPlan(8, '2026-12-27')", "_cooking_mode(dish, '2026-12-27')"])
            for (const [first, side] of [[8, false], [7, false], [8, true]]) {
              const held = {}; let shown = 0;
              const c = make("view", { _focus() {}, _dialogRole() {}, _scrollLock() {}, _vl: [], _run: (f) => f(),
                _recipeView: () => { shown += 1; }, _courseDay: () => { shown += 1; return "today"; },
                _api: (path) => new Promise((ok) => { (held[path] = held[path] || []).push(ok); }) });
              const come = async (id) => { for (let n = 0; n < 3; n++) {
                for (const ok of (held["recipe/" + id] || []).splice(0)) ok({ ...stored, id }); await settle(); } };
              eval("c." + start); await settle();
              if (side) c._courseChoose({ date: "2026-12-27" }, "side"); else c._show("recipe", { id: 7 });
              await settle();
              await come(first); await come(15 - first);
              res.push([shown, !!c.tree.querySelector(".cook")]); }
          console.log(JSON.stringify(res)); process.exit(0);""")
        self.assertEqual(got, [[1, False]] * 6)

    def test_views_opened_during_a_change(self):
        for view in ("_f_recipe({ id: 7 })", "_recipeShort(7, c.tree)"):
            with self.subTest(view):
                got = run(PAGE + SLOW + """let shown; const c = make("view", { _api: answer, _focus() {}, _trap() {},
                    _window: () => el("div"), _recipeView: (box, r) => { shown = r.ingredients.length; } });
                  const opened = c.%s; stored = newer; c._recipeStored(newer);
                  await go(); await go(); await opened;
                  console.log(JSON.stringify([shown, asked])); process.exit(0);""" % view)
                self.assertEqual(got, [2, 2])

    def test_every_control_that_changes_a_recipe(self):
        """Pressed while the recipe is read: asked again. What is kept has the new picture and the new notes."""
        got = run(PAGE + SLOW + """const res = {}; El.prototype.replaceWith = El.prototype.prepend = () => {};
          const noted = { id: 7, comments: [{ id: 5, who: "Anna", text: "Mild", ts: 1 }] };
          const controls = {
            rating: (c) => c._stars(7, "2026-12-26", 0),
            classification: (c) => c._classification({ id: 7, kind: "main" }),
            filter: (c) => c._filterTags({ id: 7, filter_tags: {} }),
            picture: (c) => c._imageField({ id: 7, image: 3 }, () => {}),
            "note added": (c) => c._notes({ id: 7, comments: [] }, null, () => {}, el("textarea")),
            "note removed": (c) => c._notes(noted, null, () => {}),
          };
          const press = {
            rating: (b) => b.find((x) => x.act).act(),
            classification: (b) => b.find((x) => x.on.change).on.change(),
            filter: (b) => b.find((x) => x.act).act(),
            picture: async (b) => { const away = b.find((x) => x.act && x.textContent.includes("Delete picture"));
              await away.act(); await away.act(); },
            "note added": async (b) => { b.find((x) => x.tagName === "textarea").value = "Scharf";
              await b.find((x) => x.textContent === "Save note").act(); },
            "note removed": (b) => b.find((x) => x.textContent === "delete").act(),
          };
          for (const name of Object.keys(controls)) {
            asked = 0; waiting = [];
            const before = { ...stored, image: 3, comments: [...noted.comments, { id: 6, who: "Ben", ts: 2 }] };
            const c = make(name, { _rcache: { 7: before }, _iso: () => "2026-12-26",
              _run: (f) => f(), _notes: Card.prototype._notes,
              _filterLoad: async () => [{ id: 1, name: "Vegan", ai: true }],
              _api: (path) => path === "recipe/7" ? answer(path)
                : Promise.resolve({ id: path.endsWith("/comment") ? 9 : 7, image: 0, tags: {} }) });
            anna(c);
            const read = c._recipeFresh(7), box = controls[name](c); await settle();
            await press[name]([box, ...box.all()]); await settle();
            const kept = c._rcache[7] || {}; await go(); await go(); await read;
            res[name] = [asked, kept.image, kept.comments && kept.comments.map((x) => x.id)]; }
          console.log(JSON.stringify(res)); process.exit(0);""")
        gone = [2, None, None]
        self.assertEqual(got, {"rating": gone, "classification": gone, "filter": gone,
                               "picture": [2, 0, [5, 6]], "note added": [2, 3, [5, 6, 9]], "note removed": [2, 3, [6]]})

    def test_a_note_that_was_read_already_is_not_kept_twice(self):
        """Another view reads the recipe between the saving of the note and the answer to it."""
        got = run(PAGE + SLOW + """const res = [], ids = (r) => r.comments.map((x) => x.id);
          for (const same of [false, true]) {
            const c = make("note", { _run: (f) => f(), _notes: Card.prototype._notes, _api: answer }); anna(c);
            const view = { ...stored, comments: [{ id: 4 }] }, field = el("textarea");
            c._rcache = { 7: view }; field.value = "Scharf";
            const save = c._notes(view, null, () => {}, field).all().find((x) => x.textContent === "Save note").act();
            if (!same) c._rcache[7] = { ...stored, comments: [{ id: 5 }, { id: 7, text: "Scharf" }] };
            await go(); await save; res.push([ids(view), ids(c._rcache[7])]); }
          console.log(JSON.stringify(res)); process.exit(0);""")
        self.assertEqual(got, [[[4, 7], [5, 7]], [[4, 7], [4, 7]]])

    def test_a_recipe_removed_here_is_not_kept(self):
        """Deleted, discarded as a preview, or merged with another one."""
        got = run(PAGE + SLOW + """const res = {}; globalThis.confirm = () => true;
          El.prototype.replaceWith = El.prototype.prepend = El.prototype.after = () => {};
          const press = async (box, text) => { box.all().find((x) => x.act && x.textContent.includes(text)).act();
            await settle(); };
          const ways = {
            deleted: async (c, box) => { c._recipeView(box, { ...stored, comments: [] }); await settle();
              await press(box, "Delete"); await press(box, "Really delete?"); },
            discarded: async (c, box) => { c._preview(box, { ...stored, status: "preview" }); await settle();
              await press(box, "Discard"); },
            merged: async (c, box) => { c._window = () => box; await c._f_duplicates(); await settle();
              await press(box, "Keep"); },
          };
          const one = { id: 7, title: "A" }, two = { id: 8, title: "B" };
          for (const [name, way] of Object.entries(ways)) {
            const c = make(name, { _vl: [], _rcache: { 7: stored, 8: stored, 9: stored }, _run: (f) => f(),
              _api: async () => ({ duplicates: [{ a: one, b: two, reason: "" }] }) });
            anna(c);
            await way(c, el("div")); res[name] = Object.keys(c._rcache); }
          console.log(JSON.stringify(res)); process.exit(0);""")
        self.assertEqual(got, {"deleted": ["8", "9"], "discarded": ["8", "9"], "merged": ["9"]})

    def test_a_recipe_that_is_gone_does_not_come_back(self):
        """Two reads are on their way, the later one says that it was deleted: the other one asks again."""
        for later in ("_recipeFresh", "_recipeForView"):
            with self.subTest(later):
                got = run(SLOW + """const c = card({ _rcache: {}, _api: answer, _tapLater() {},
                    shadowRoot: { querySelector: () => ({}) } });
                  const said = () => Object.assign(new Error("gone"), { status: 404, own: true });
                  const first = c._recipeForView(7).catch(() => "gone"), second = c.%s(7).catch(() => "gone");
                  waiting.pop()[1](said()); await second; await go(); waiting.pop()[1](said());
                  console.log(JSON.stringify([await first, 7 in c._rcache]));""" % later)
                self.assertEqual(got, ["gone", False])

    def test_the_answer_to_the_later_question_counts(self):
        """The recipe was changed on another device between the two: both views get it as it is now."""
        for first in (0, 1):
            with self.subTest(answered_first=first):
                got = run(SLOW + """const c = card({ _rcache: {}, _api: answer });
                  const views = [c._recipeFresh(7)]; stored = newer; views.push(c._recipeFresh(7));
                  const [early] = waiting.splice(%d, 1); early[0](); await views[%d]; await go();
                  const got = (await Promise.all(views)).map((r) => r.ingredients.length);
                  console.log(JSON.stringify([...got, c._rcache[7].ingredients.length, asked]));""" % (first, first))
                self.assertEqual(got, [2 if first else 1, 2, 2, 2])

    def test_a_refusal_that_was_overtaken_does_not_count(self):
        """An old question is refused after the recipe was read, or saved here: what is kept stays, the view gets it."""
        for name, meanwhile in {"read": "const later = c._recipeFresh(7); waiting.pop()[0](); await later;",
                                "saved": "c._recipeStored(newer);"}.items():
            with self.subTest(name):
                got = run(SLOW + """const c = card({ _rcache: {}, _load: () => {}, _api: answer, _tapLater() {},
                    shadowRoot: { querySelector: () => ({}) } });
                  const view = c._recipeForView(7);
                  stored = newer; const [old] = waiting.splice(0); %s
                  old[1](Object.assign(new Error("gone"), { status: 404, own: true })); await go(); await go();
                  const r = await view.catch(() => null);
                  console.log(JSON.stringify([r && r.ingredients.length, 7 in c._rcache, asked]));""" % meanwhile)
                self.assertEqual(got, [2, True, 2])

    def test_an_overtaken_answer_after_a_change_asks_again(self):
        """The later question was answered, but its recipe was dropped here, or is in the language of before."""
        for name, change in {"dropped": "c._recipeChanged(7);", "another language": "c._rcache = {};"}.items():
            with self.subTest(name):
                got = run(SLOW + """const c = card({ _rcache: {}, _api: answer });
                  const view = c._recipeFresh(7), [old] = waiting.splice(0), later = c._recipeFresh(7);
                  await go(); await later; stored = newer; %s
                  old[0](); await go(); await go(); const r = await view;
                  console.log(JSON.stringify([r && r.ingredients.length, asked]));""" % change)
                self.assertEqual(got, [2, 3])

    def test_a_failure_after_a_change_that_was_read_since(self):
        """Saved here, read again, and only then the question from before fails: the view gets what was read."""
        for error in ('new Error("no network")', 'Object.assign(new Error("no session"), { status: 401 })'):
            with self.subTest(error):
                got = run(SLOW + """const c = card({ _rcache: {}, _load: () => {}, _api: answer, _tapLater() {},
                    shadowRoot: { querySelector: () => ({}) } });
                  const view = c._recipeForView(7), [old] = waiting.splice(0);
                  stored = newer; c._recipeStored({ ...newer });
                  const later = c._recipeFresh(7); await go(); await later;
                  old[1](%s); const r = await view.catch(() => null);
                  console.log(JSON.stringify([r && r.ingredients.length, r && !!r.allergy.unknown, asked]));""" % error)
                self.assertEqual(got, [2, False, 2])

    def test_asked_again_after_a_change(self):
        """Another view asked after the change and has its answer. The new question brings none: this view gets that
        one. It brings the recipe, changed on another device since: that is the latest."""
        for name, end, expected in (("no network", 'again[1](new Error("no network"))', [2, False, 2, 3]),
                                    ("no session", 'again[1](Object.assign(new Error("x"), { status: 401 }))',
                                     [2, False, 2, 3]),
                                    ("answered", "again[0]()", [3, False, 3, 3])):
            with self.subTest(name):
                got = run(SLOW + """const c = card({ _rcache: {}, _load: () => {}, _api: answer, _tapLater() {},
                    shadowRoot: { querySelector: () => ({}) } });
                  const view = c._recipeForView(7), [early] = waiting.splice(0);
                  stored = newer; c._recipeStored({ ...newer });
                  const later = c._recipeFresh(7), [other] = waiting.splice(0);
                  stored = { ...newer, ingredients: [...newer.ingredients, "Salz"] };
                  early[0](); await new Promise((ok) => setImmediate(ok)); const [again] = waiting.splice(0);
                  other[0](); await later; %s; const r = await view.catch(() => null);
                  console.log(JSON.stringify([r && r.ingredients.length, r && !!r.allergy.unknown,
                    c._rcache[7].ingredients.length, asked]));""" % end)
                self.assertEqual(got, expected)

    def test_a_failure_that_was_overtaken_does_not_count(self):
        """No answer, no session or no recipe to the older question: every view gets what the later one brought."""
        got = run(PAGE + SLOW + """const res = {};
          const fails = { network: (w) => w[1](new Error("no network")), "no recipe": (w) => w[2](),
            session: (w) => w[1](Object.assign(new Error("no session"), { status: 401 })) };
          const views = { fresh: (c) => c._recipeFresh(7), view: (c) => c._recipeForView(7),
            cooking: async (c) => { const at = Date.now();
              await c._cooking_mode(stored, "2026-12-26", null, { recipe: stored, began: at, at, step: 0, timers: [] });
              await tap(c, "All ingredients");
              const shown = c.tree.querySelector(".cook").all().map((x) => x.textContent);
              return { ingredients: shown.filter((x) => /^(200 g|1 Kiwi)/.test(x)), allergy: {} }; } };
          const old = stored;
          for (const how of Object.keys(fails)) for (const view of Object.keys(views)) {
            stored = old; waiting = [];
            const c = make(view, { _vl: [], _load: () => {}, _api: (path) => {
              const now = stored; return new Promise((ok, no) => waiting.push([() => ok(now), no, () => ok({})])); } });
            const first = views[view](c); await settle(); stored = newer;
            const [failing] = waiting.splice(0), later = c._recipeFresh(7); await go(); await later;
            fails[how](failing); const r = await first.catch(() => null);
            (res[how] = res[how] || []).push(r && [r.ingredients.length, !!r.allergy.unknown]);
            if (c._cookCleanup) c._cookCleanup(); }
          console.log(JSON.stringify(res)); process.exit(0);""")
        self.assertEqual(got, dict.fromkeys(["network", "no recipe", "session"], [[2, False]] * 3))

    def test_a_recipe_that_is_gone_is_forgotten_while_another_one_changes(self):
        """The change of another recipe is no reason to ask again: the connection may be gone by then."""
        got = run(SLOW + """const c = card({ _rcache: { 7: stored }, _load: () => {}, _api: answer });
          const view = c._recipeFresh(7).catch(() => "gone"); c._recipeStored({ ...stored, id: 8 });
          waiting.pop()[1](Object.assign(new Error("gone"), { status: 404, own: true }));
          console.log(JSON.stringify([await view, Object.keys(c._rcache), asked]));""")
        self.assertEqual(got, ["gone", ["8"], 1])

    def test_a_picture_set_here_is_not_replaced_by_an_older_answer(self):
        """The first change is refused, as somebody else was faster; the question for theirs is answered late."""
        for own, shown in ((True, 6), (False, 5)):
            with self.subTest(own=own):
                got = run(PAGE + SLOW + """let sent = 0; stored = { ...stored, image: 5 };
                  El.prototype.prepend = () => {};
                  const c = make("picture", { _run: (f) => f(), _load: () => {},
                    _api: (path) => path === "recipe/7" ? answer(path)
                      : Promise.resolve(sent++ ? { image: 6 } : null) });
                  const r = { ...stored, image: 3 }, all = c._imageField(r, () => {}).all();
                  const set = async () => { all.find((x) => x.type === "url").value = "https://example.org/a.jpg";
                    all.find((x) => x.textContent === "Accept").act(); await settle(); };
                  await set(); if (%s) await set(); await go(); await settle();
                  console.log(JSON.stringify([r.image, asked])); process.exit(0);""" % json.dumps(own))
                self.assertEqual(got, [shown, 1])

    def test_a_recipe_deleted_elsewhere_can_be_cooked_but_is_not_kept(self):
        got = run(PAGE + SLOW + """const c = make("cook", { _rcache: { 7: stored }, _api: answer, _vl: [],
            _load: () => {} });
          const begun = c._cooking_mode(newer, "2026-12-26", null);
          waiting.pop()[1](Object.assign(new Error("gone"), { status: 404, own: true }));
          await begun; await tap(c, "All ingredients");
          const shown = c.tree.querySelector(".cook").all().some((x) => x.textContent === "1 Kiwi");
          console.log(JSON.stringify([shown, 7 in c._rcache])); c._cookCleanup(); process.exit(0);""")
        self.assertEqual(got, [True, False])


if __name__ == "__main__":
    unittest.main()
