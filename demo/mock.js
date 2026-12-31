// SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
//
// SPDX-License-Identifier: AGPL-3.0-or-later

// Online demo: answers the API of the Fooodie app in the browser, so panel.html and card.js run unchanged without
// Home Assistant. Recipes, filters, pantry and shopping list were computed by the real app at build time (data/<lang>.json,
// tools/demo.py); votes, suggestions, ratings and notes live in memory here – reloading the page starts from scratch.
// Nothing is sent anywhere: the only requests are the demo's own static files.
(function (root) {
  "use strict";
  const DAY = 864e5;
  const NOT_AI = {
    en: "Not available in the demo – AI and recipe import need Fooodie in Home Assistant.",
    de: "In der Demo nicht verfügbar – KI und Rezept-Import brauchen Fooodie in Home Assistant.",
  };
  const NOT = {
    en: "Not available in the demo.",
    de: "In der Demo nicht verfügbar.",
  };
  const AI_PATHS = /^(plan\/ai|plan\/ai_day|import|import\/batch|import\/\d+|recipe\/new|recipe\/\d+\/(translate|ai_image|image|image_remove)|ai\/.*|language\/[a-z]+\/(translate|change|check|items|state)|mealie|recipes\/classification|filter\/mapping|print|round|product\/.*|products\/unknown|min|duplicates.*|key.*|setup|reminders\/test|learning|assist.*|image64\/.*)$/;
  const AI_ONLY = /^(plan\/ai|plan\/ai_day|import|import\/batch|import\/\d+|recipe\/new|recipe\/\d+\/(translate|ai_image|image|image_remove)|ai\/.*|language\/[a-z]+\/translate)$/;

  const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const parse = (s) => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d, 12); };
  const clone = (x) => JSON.parse(JSON.stringify(x));

  class Demo {
    // data: {en: recorded, de: recorded}, texts: {es: {...}, ...}; today: Date (for tests)
    constructor(data, texts, today) {
      this.data = data; this.texts = texts || {};
      this.today = new Date((today || new Date()).getFullYear(), (today || new Date()).getMonth(), (today || new Date()).getDate(), 12);
      const first = data.en || Object.values(data)[0];
      this.people = first.people; this.who = first.who; this.admins = first.admins;
      // the recorded answers carry the build date – move every date by the days since then
      this.byLang = {};
      for (const [l, rec] of Object.entries(data)) this.byLang[l] = this._shift(clone(rec), Math.round((this.today - parse(rec.built)) / DAY));
      this.reset();
    }
    reset() {
      const seed = (this.data.en || Object.values(this.data)[0]).plan_seed;
      this.suggestions = []; this.courses = []; this.ratings = {}; this.comments = {}; this.remembered = {}; this.settings = {};
      this.poll = null; this.shopped = new Set(); this.owned = []; this.ts = 0;
      this.timers = [];
      this.nextS = 1; this.next = 1000;      // suggestions are numbered on their own (like their table in the app)
      for (const day of seed) {
        const date = this.on(day.day);
        for (const s of day.suggestions) {
          this.suggestions.push({ id: this.nextS++, date, recipe_id: s.recipe, author: s.author, ts: ++this.ts, source: s.source || "manual",
            plan_id: null, note: null, fixed: s.fixed || null, votes: Object.entries(s.votes).map(([who, value]) => ({ who, value, ts: ++this.ts })) });
        }
        for (const c of day.courses || []) this.courses.push({ id: this.next++, date, kind: c.kind, recipe_id: c.recipe, text: null, who: this.who, ts: ++this.ts });
        for (const [who, stars] of Object.entries(day.stars || {})) this.ratings[`${day.suggestions[0].recipe}|${date}|${who}`] = stars;
      }
      this.stock = {}; this.pantry = {};
      for (const [l, rec] of Object.entries(this.byLang)) { this.stock[l] = clone(rec.stock); this.pantry[l] = clone(rec.pantry); }
    }
    _shift(x, days) {
      if (!days) return x;
      const walk = (v) => {
        if (typeof v === "string" && /^\d{4}-\d{2}-\d{2}$/.test(v)) { const d = parse(v); d.setDate(d.getDate() + days); return iso(d); }
        if (Array.isArray(v)) return v.map(walk);
        if (v && typeof v === "object") { for (const k of Object.keys(v)) v[k] = walk(v[k]); return v; }
        return v;
      };
      return walk(x);
    }
    on(n) { const d = new Date(this.today); d.setDate(d.getDate() + n); return iso(d); }
    rec(lang) { return this.byLang[lang] || this.byLang.en; }
    recipe(lang, id) {
      const r = this.rec(lang);
      const full = r.recipe[String(id)];
      if (full) return full;
      const a = (r.activities.activities || []).find((x) => x.recipe_id === Number(id));
      return a ? { id: a.recipe_id, title: a.name, image: 0, minutes: null, status: "activity", emoji: a.emoji, ingredients: [], steps: [] } : null;
    }
    average(id) {
      const s = Object.entries(this.ratings).filter(([k]) => k.startsWith(id + "|")).map(([, v]) => v);
      return s.length ? Math.round((s.reduce((a, b) => a + b, 0) / s.length) * 10) / 10 : null;
    }

    // average, count and one's own last rating, like preferences.rating() in the app (the mock keeps no time: the latest day)
    rating(id, who) {
      const all = Object.entries(this.ratings).map(([k, stars]) => [...k.split("|"), stars]).filter(([x]) => x === String(id));
      const mine = all.filter(([, , w]) => w === who).sort((a, b) => (a[1] < b[1] ? 1 : -1))[0];
      return { average: this.average(id), count: all.length, mine: mine ? { stars: mine[3], date: mine[1] } : null };
    }

    // ---- the plan: same rules as plan.day() in the app (decision by majority, lots drawn a day before)
    day(lang, date) {
      const W = this.people, half = W.length / 2;
      const vs = this.suggestions.filter((s) => s.date === date).sort((a, b) => a.ts - b.ts || a.id - b.id).map((s) => {
        const r = this.recipe(lang, s.recipe_id) || {};
        const votes = s.votes.filter((v) => W.includes(v.who)).sort((a, b) => a.ts - b.ts).map((v) => ({ who: v.who, value: v.value }));
        return { id: s.id, date: s.date, recipe_id: s.recipe_id, author: s.author, ts: s.ts, source: s.source, plan_id: null, note: s.note,
          fixed: s.fixed, title: r.title || "?", image: r.image || 0, minutes: r.minutes || null,
          activity: r.status === "activity" ? 1 : 0, emoji: r.emoji || null, votes,
          for_it: votes.filter((v) => v.value === "yes" || v.value === "must").map((v) => v.who),
          against: votes.filter((v) => v.value === "no").map((v) => v.who), must: votes.filter((v) => v.value === "must").map((v) => v.who) };
      });
      const voted = new Set(vs.flatMap((v) => v.votes.map((x) => x.who)));
      const res = { date, suggestions: vs, winner: null, status: "empty", missing: W.filter((w) => !voted.has(w)), courses: this.dayCourses(lang, date), at_home: false };
      const fixed = vs.find((v) => v.fixed);
      if (fixed) { res.winner = fixed.id; res.status = "fixed"; res.fixed_by = fixed.fixed; return res; }
      const cand = vs.filter((v) => v.against.length <= half);
      if (!cand.length) { if (vs.length) res.status = "rejected"; return res; }
      const majority = cand.filter((v) => v.for_it.length > half);
      if (majority.length) { res.winner = majority[0].id; res.status = "majority"; return res; }
      if (cand.length === 1) { res.winner = cand[0].id; res.status = "listed"; return res; }
      const most = Math.max(...cand.map((v) => v.for_it.length));
      const top = cand.filter((v) => v.for_it.length === most);
      if (top.length === 1 && !res.missing.length) { res.winner = top[0].id; res.status = "most"; return res; }
      if (!res.missing.length || date <= this.on(1)) {
        const key = date + "|" + top.map((v) => v.id).join(",");
        let h = 0; for (const c of key) h = (h * 31 + c.charCodeAt(0)) >>> 0;
        res.winner = top[h % top.length].id; res.status = "drawn"; res.draw_unter = top.map((v) => v.id); return res;
      }
      res.winner = top[0].id; res.status = "pending";
      return res;
    }
    dayCourses(lang, date) {
      const order = ["starter", "side", "dessert"], signs = { starter: "🥗", side: "🍽️", dessert: "🍰" };
      // in any language: the side may have been added before the language was changed
      const ready = (text) => [lang, ...Object.keys(this.byLang)].flatMap((l) => this.rec(l).sides.sides)
        .find((s) => s.name.toLowerCase() === text.toLowerCase());
      return this.courses.filter((c) => c.date === date).sort((a, b) => a.ts - b.ts).map((c) => {
        const r = c.recipe_id ? this.recipe(lang, c.recipe_id) : null;
        const side = c.kind === "side" && c.text ? ready(c.text) : null;
        return { emoji: (side && side.emoji) || signs[c.kind], id: c.id, date: c.date, kind: c.kind,
          recipe_id: c.recipe_id, text: c.text, who: c.who, ts: c.ts,
          title: (r && r.title) || c.text, image: r ? r.image : null };
      }).sort((a, b) => order.indexOf(a.kind) - order.indexOf(b.kind));
    }
    plan(lang, q) {
      const days = Math.max(1, Math.min(Number(q.get("days")) || 7, 31));
      const start = q.get("start") ? parse(q.get("start")) : new Date(this.today);
      const who = q.get("who"), out = [];
      for (let i = 0; i < days; i++) {
        const d = new Date(start); d.setDate(d.getDate() + i);
        const t = this.day(lang, iso(d));
        if (t.winner) t.recipe_id = t.suggestions.find((v) => v.id === t.winner).recipe_id;
        for (const v of t.suggestions) v.stars = this.average(v.recipe_id);
        if (who && t.date <= this.on(0)) {
          t.my_stars = {};
          for (const [k, s] of Object.entries(this.ratings)) { const [rid, dd, w] = k.split("|"); if (dd === t.date && w === who) t.my_stars[rid] = s; }
        }
        out.push(t);
      }
      return { days: out, plans: [], hints: [], voters: this.people, admins: this.admins,
        allergies: this.rec(lang).plan.allergies,
        utc_offset: -new Date().getTimezoneOffset() };       // the demo runs where its visitor is
    }
    cards(lang, who) {
      if (!this.poll || !this.people.includes(who)) return { cards: [] };
      const cards = [];
      for (let d = new Date(Math.max(parse(this.poll.start), this.today)); iso(d) <= this.poll.end; d.setDate(d.getDate() + 1)) {
        const t = this.day(lang, iso(d));
        if (t.status === "fixed") continue;
        // in favour of one dish that is not rejected: the older others of the day are done
        const half = this.people.length / 2;
        const rejected = new Set(t.suggestions.filter((v) => v.against.length > half).map((v) => v.id));
        const chosen = this.suggestions.filter((s) => s.date === iso(d) && !rejected.has(s.id)).flatMap((s) => s.votes)
          .filter((s) => s.who === who && s.value !== "no");
        const since = Math.max(0, ...chosen.map((s) => s.ts));
        for (const v of t.suggestions) {
          if (v.ts <= since || rejected.has(v.id) || v.votes.some((s) => s.who === who)) continue;
          cards.push({ suggestion_id: v.id, date: v.date, recipe_id: v.recipe_id, title: v.title, image: v.image, minutes: v.minutes, author: v.author,
            source: v.source, note: v.note, for_it: v.for_it, against: v.against, other: t.suggestions.length - 1 });
        }
      }
      return { cards, author: this.poll.author };
    }
    vote(who, id, value) {
      const s = this.suggestions.find((x) => x.id === id);
      if (!s) throw new Error("Suggestion does not exist.");
      s.votes = s.votes.filter((v) => v.who !== who);
      if (!value || value === "away") return s;
      if (value === "yes" || value === "must") {      // everybody is for only one dish per day
        for (const o of this.suggestions) if (o.date === s.date && o.id !== id) o.votes = o.votes.filter((v) => !(v.who === who && v.value !== "no"));
      }
      s.votes.push({ who, value, ts: ++this.ts });
      return s;
    }
    suggest(who, date, recipeId) {
      let s = this.suggestions.find((x) => x.date === date && x.recipe_id === recipeId);
      if (!s) { s = { id: this.nextS++, date, recipe_id: recipeId, author: who, ts: ++this.ts, source: "manual", plan_id: null, note: null, fixed: null, votes: [] }; this.suggestions.push(s); }
      this.vote(who, s.id, "yes");
      return s.id;
    }
    // like shopping.compute(only_days): which dishes are candidates; what went on the list once only comes again when chosen
    shoppingDays(lang, q, choice) {
      const days = Number(q.days) || 7, start = q.start ? parse(q.start) : new Date(this.today), out = [], already = [], keys = [];
      const picked = (date, key) => !!choice && (choice.includes(date) || choice.includes(`${date}|${key}`));   // a meal or a whole day
      for (let i = 0; i < days; i++) {
        const d = new Date(start); d.setDate(d.getDate() + i);
        const t = this.day(lang, iso(d));
        for (const c of t.courses) {
          if (this.shopped.has("c" + c.id) && !picked(t.date, -c.id)) { already.push({ date: t.date, key: -c.id, title: "+ " + c.title, course: c.kind }); continue; }
          if (choice && !picked(t.date, -c.id)) continue;
          out.push({ date: t.date, key: -c.id, title: "+ " + c.title, course: c.kind }); keys.push("c" + c.id);
        }
        const w = t.winner && t.suggestions.find((v) => v.id === t.winner);
        if (!w || w.activity) continue;                       // leftovers, eating out …: nothing to buy
        const key = t.date + "|" + w.recipe_id;
        if (this.shopped.has(key) && !picked(t.date, w.recipe_id)) { already.push({ date: t.date, key: w.recipe_id, title: w.title }); continue; }
        if (choice && !picked(t.date, w.recipe_id)) continue;
        out.push({ date: t.date, key: w.recipe_id, title: w.title }); keys.push(key);
      }
      return { days: out, already, keys };
    }
    dishesShopped(q) {                       // main dishes of the period on the list, also those no longer planned
      const first = q.start ? parse(q.start) : new Date(this.today), end = new Date(first);
      end.setDate(end.getDate() + (Number(q.days) || 7));
      return [...this.shopped].filter((k) => k.includes("|") && k >= iso(first) && k < iso(end));
    }
    shoppingPreview(lang, choice) {
      const r = clone(this.rec(lang).shopping);
      if (!choice) return r;
      const titles = new Set(this.shoppingDays(lang, {}, choice).days.map((t) => t.title.replace(/^\+ /, "")));
      const keep = (e) => !(e.recipes || []).length || e.recipes.some((x) => titles.has(x));
      for (const g of r.sections) {           // (amounts stay those of the whole week – it is a demo)
        g.post = g.post.filter(keep);
        for (const e of g.post) if ((e.recipes || []).length) e.recipes = e.recipes.filter((x) => titles.has(x));
        g.entries = g.post.map((e) => e.text);
      }
      r.sections = r.sections.filter((g) => g.post.length);
      r.items = r.sections.flatMap((g) => g.entries);
      return r;
    }

    timerShown(t) {
      const rest = Math.max(0, Math.ceil((t.end - Date.now()) / 1000));
      return { id: t.id, label: t.label, recipe_id: t.recipe_id, step: t.step, seconds: t.seconds, rest, ringing: rest <= 0 };
    }
    timerList() { return this.timers.filter((t) => !t.stopped).sort((a, b) => a.end - b.end).map((t) => this.timerShown(t)); }

    // ---- one API call -> [status, body]
    handle(method, path, body, lang) {
      lang = lang || "en";
      const l2 = lang === "de" ? "de" : "en";
      const [p, qs] = path.split("?");
      const q = new URLSearchParams(qs || "");
      const d = body || {};
      const who = this.who;
      const rec = this.rec(lang);
      const fail = (text) => [400, { error: text }];
      try {
        if (method === "GET") {
          if (p === "me") return [200, { who }];
          if (p === "status") return [200, Object.assign(clone(rec.status), { language: "auto", configure: true, setup: false, ai_images: false, tv: false, pantry: true,
            recipes: rec.recipes.length, without_source: 0, preview: 0, languages: Object.keys(this.texts).sort(), demo: true,
            timers: this.timerList().length })];       // like the app: how many run now (the card shows the bar from it)
          if (p === "plan") return [200, this.plan(lang, q)];
          if (p === "recipes") {
            if ((q.get("status") || "").includes("preview")) return [200, { recipes: [] }];
            return [200, { recipes: rec.recipes.map((r) => Object.assign(clone(r), { stars: this.average(r.id) })) }];
          }
          let m = p.match(/^recipe\/(\d+)$/);
          if (m) {
            const r = rec.recipe[m[1]];
            if (!r) return [404, { error: "Recipe does not exist." }];
            return [200, Object.assign(clone(r), { comments: clone(this.comments[m[1]] || []), rating: this.rating(m[1], who) })];
          }
          if (p === "filter") return [200, clone(rec.filter)];
          if (p === "activities") return [200, clone(rec.activities)];
          if (p === "sides") return [200, clone(rec.sides)];
          if (p === "pantry") return [200, { pantry: clone(this.pantry[l2]) }];
          if (p === "stock") return [200, clone(this.stock[l2])];
          if (p === "poll") return [200, this.cards(lang, q.get("who") || who)];
          if (p === "remember") return [200, clone(this.remembered)];
          if (p === "news") return [200, { version: null, title: "", items: [], language: lang }];    // no "what's new" in the demo
          if (p === "settings") {           // the dialog as recorded at build time, changes only in memory
            const s = clone(rec.settings || { fields: [], values: {}, categories: [] });
            Object.assign(s.values, clone(this.settings));
            return [200, s];
          }
          if (p === "db") return [200, { free_mb: 14336, db_mb: 0.5, images_vm_mb: 12, images_nas_mb: 0, nas: false, nas_folder: null,
            nas_active: false, mode: "if_full", from_mb: 1024, last_backup: null }];
          if (p === "preferences") return [200, { owned: clone(this.owned) }];
          if (p === "languages") { const c = Object.keys(this.texts).sort(); return [200, { present: c, ha: "en", names: {}, bundled: c }]; }
          m = p.match(/^language\/([a-z]{2,3})$/);
          if (m) return [200, { code: m[1], texts: clone(this.texts[m[1]] || {}) }];
          if (p === "import") return [200, { imports: [], running: [] }];
          if (p === "timers") return [200, { timers: this.timerList() }];
          if (p === "shopping/missing") {   // what the shopping reminder names – “I still have it” takes it off
            const t = new Date(Date.now() + 864e5).toISOString().slice(0, 10), have = this.have || new Set();
            const all = [["Kokosmilch", "kokosmilch"], ["Rote Currypaste", "rote currypaste"], ["Hähnchenbrust", "hähnchenbrust"]]
              .filter(([, n]) => !have.has(n));
            return [200, { missing: all.length ? [{ date: t, title: "Thai-Curry", kind: "not_on_list", ingredients: all.map((x) => x[0]), names: all.map((x) => x[1]), prep: null }] : [] }];
          }
          m = p.match(/^recipes_with\/(.+)$/);
          if (m) { const z = decodeURIComponent(m[1]).toLowerCase(); return [200, { recipes: rec.recipes.filter((r) => (r.zt || "").includes(z)).map((r) => ({ id: r.id, title: r.title, image: r.image })) }]; }
          m = p.match(/^shopping\/preview\/(\w+)$/);
          if (m) return [200, { progress: 100, step: "", done: true, error: null, result: this.shoppingPreview(lang, this._choice) }];
        } else {
          if (p === "device") return [200, {}];
          if (p === "bought") { this.have = this.have || new Set(); for (const n of d.names || []) this.have.add(String(n).toLowerCase()); return [200, { names: d.names || [] }]; }
          if (p === "timers") {             // kitchen timers: kept in memory like the app keeps them in its database
            const seconds = Number(d.seconds);   // like the app: at least 1 second, at most a week
            if (!(seconds >= 1 && seconds <= 7 * 86400)) return fail("A timer runs at least 1 second and at most a week.");
            const same = this.timers.find((t) => !t.stopped && t.recipe_id === d.recipe_id && t.step === d.step && d.step !== undefined);
            const t = same || { id: this.next++, label: String(d.label || ""), recipe_id: d.recipe_id, step: d.step, seconds,
              end: Date.now() + seconds * 1000, stopped: false };
            if (!same) this.timers.push(t);
            return [200, { timer: this.timerShown(t), timers: this.timerList() }];
          }
          const stop = p.match(/^timers\/(\d+)\/stop$/);
          if (stop) {
            const open = this.timers.filter((t) => !t.stopped && t.id === Number(stop[1]));
            for (const t of open) t.stopped = true;
            return [200, { timers: this.timerList(), stopped: open.map((t) => t.id) }];
          }
          if (p === "remember") { this.remembered[d.name] = d.value; return [200, { ok: true }]; }
          if (p === "settings") {
            if ((d.values || {}).language !== undefined) return fail(NOT[l2]);     // the demo switches language with its own button
            Object.assign(this.settings, clone(d.values || {}));
            const s = clone(rec.settings || { values: {} });
            return [200, { ok: true, saved: false, values: Object.assign(s.values, clone(this.settings)) }];
          }
          if (p === "vote") {
            const s = this.vote(who, Number(d.suggestion_id), d.value);
            return [200, { ok: true, day: this.day(lang, s.date) }];
          }
          if (p === "suggestion") {
            if (!rec.recipe[String(d.recipe_id)] && !this.recipe(lang, d.recipe_id)) return fail("Recipe does not exist.");
            if (d.change) { for (const s of this.suggestions) if (s.date === d.date) s.fixed = null; }
            return [200, { id: this.suggest(who, d.date, Number(d.recipe_id)) }];
          }
          if (p === "suggestion/away" || p === "suggestion/delete") {
            const s = this.suggestions.find((x) => x.id === Number(d.id));
            if (!s) return fail("Suggestion does not exist.");
            if (!this.admins.includes(who) || p === "suggestion/away") {
              if (s.author !== who) return fail(lang === "de" ? "Nur eigene Vorschläge lassen sich zurückziehen." : "Only your own suggestions can be withdrawn.");
              if (s.votes.some((v) => v.who !== who && v.value !== "no")) return fail(lang === "de" ? "Andere sind schon dafür – bitte nicht mehr zurückziehen." : "Others are already in favour – please don't withdraw it any more.");
            }
            this.suggestions = this.suggestions.filter((x) => x !== s);
            return [200, p === "suggestion/away" ? { ok: true } : this.day(lang, s.date)];
          }
          if (p === "suggestion/fixed") {
            const s = this.suggestions.find((x) => x.id === Number(d.id));
            if (!s) return fail("Suggestion does not exist.");
            for (const o of this.suggestions) if (o.date === s.date) o.fixed = null;
            if (d.fixed !== false) s.fixed = who;
            return [200, this.day(lang, s.date)];
          }
          if (p === "day/empty") { this.suggestions = this.suggestions.filter((s) => s.date !== d.date); this.courses = this.courses.filter((c) => c.date !== d.date); return [200, this.day(lang, d.date)]; }
          if (p === "poll") {
            const start = d.start || this.on(0), end = new Date(parse(start)); end.setDate(end.getDate() + (Number(d.days) || 7) - 1);
            this.poll = { start, end: iso(end), author: who };
            return [200, { notified: [], poll: true }];
          }
          if (p === "rating") {
            const k = `${Number(d.recipe_id)}|${d.date || this.on(0)}|${who}`;
            if (Number(d.stars)) this.ratings[k] = Number(d.stars); else delete this.ratings[k];
            return [200, this.rating(Number(d.recipe_id), who)];
          }
          let m = p.match(/^recipe\/(\d+)\/(comment|comment_away)$/);
          if (m) {
            const list = (this.comments[m[1]] = this.comments[m[1]] || []);
            if (m[2] === "comment") {
              const text = String(d.text || "").trim();
              if (!text) return fail(lang === "de" ? "Die Notiz ist leer." : "The note is empty.");
              const c = { id: this.next++, who, text: text.slice(0, 2000), step: d.step === undefined || d.step === null ? null : Number(d.step), ts: Date.now() / 1000 };
              list.push(c);
              return [200, { id: c.id }];
            }
            this.comments[m[1]] = list.filter((c) => !(c.id === Number(d.id) && c.who === who));
            return [200, { ok: true }];
          }
          if (p === "course") {
            if (d.kind !== "side") this.courses = this.courses.filter((c) => !(c.date === d.date && c.kind === d.kind));
            const c = { id: this.next++, date: d.date, kind: d.kind, recipe_id: d.recipe_id ? Number(d.recipe_id) : null, text: d.recipe_id ? null : String(d.text || "").slice(0, 80), who, ts: ++this.ts };
            this.courses.push(c);
            return [200, { id: c.id, courses: this.dayCourses(lang, d.date) }];
          }
          if (p === "course/away") { this.courses = this.courses.filter((c) => c.id !== Number(d.id)); return [200, { ok: true }]; }
          if (p === "cooked") {
            const st = this.stock[l2];
            if (!st.cooked.includes(d.date)) st.cooked.push(d.date);
            return [200, { deducted: [], refilled: [] }];
          }
          if (p === "stock/out") {
            if (!d.id && !d.ingredient) return fail(NOT[l2]);        // by barcode: there are no barcodes in the demo
            const st = this.stock[l2];
            let name = null;
            for (const g of st.pantry) {
              const i = g.packages.findIndex((x) => x.id === Number(d.id) || (!d.id && g.ingredient === d.ingredient));
              if (i >= 0) { name = g.ingredient; g.packages.splice(i, 1); g.total = g.packages.length ? { amount: g.packages.reduce((a, x) => a + x.amount, 0), unit: g.packages[0].unit } : null; }
            }
            st.pantry = st.pantry.filter((g) => g.packages.length);
            st.soon = st.soon.filter((x) => x.id !== Number(d.id));
            return [200, { ingredient: name, refilled: [] }];
          }
          if (p === "pantry") {
            const list = this.pantry[l2];
            if (d.all) { const x = list.find((e) => e.name === d.name); if (x) x.all = true; }
            else if (d.staple === false) this.pantry[l2] = list.filter((e) => e.name !== d.name);
            else if (d.staple && !list.some((e) => e.name === d.name)) list.push({ name: d.name, display: d.name[0].toUpperCase() + d.name.slice(1), all: false });
            return [200, { pantry: clone(this.pantry[l2]) }];
          }
          if (p === "shopping") {
            if (!d.only_days) return [200, this.shoppingPreview(lang, d.days_choice)];
            const r = this.shoppingDays(lang, d, d.days_choice || null);
            const again = r.already.length > 0 || this.dishesShopped(d).length > 0;
            return [200, { days: r.days, already: r.already, again }];
          }
          if (p === "shopping/preview") { this._choice = d.days_choice || null; return [200, { job: "demo" }]; }
          if (p === "shopping/fill") {
            const r = this.shoppingDays(lang, d, d.days_choice || null);
            if (d.new) for (const k of this.dishesShopped(d)) this.shopped.delete(k);
            for (const k of r.keys) this.shopped.add(k);
            return [200, { entries: (d.classify || []).length, days: r.days, list: null }];
          }
          if (p === "preferences" || p === "preferences/away") {
            if (p === "preferences") { const v = String(d.value || "").trim(); if (!v) return fail(lang === "de" ? "Bitte etwas eintragen." : "Please enter something."); this.owned.push({ id: this.next++, kind: d.kind, value: v }); }
            else this.owned = this.owned.filter((e) => e.id !== Number(d.id));
            return [200, { owned: clone(this.owned) }];
          }
        }
        if (AI_ONLY.test(p)) return fail(NOT_AI[l2]);
        if (AI_PATHS.test(p)) return fail(NOT[l2]);
        return fail(NOT[l2]);
      } catch (e) {
        return fail(String((e && e.message) || e));
      }
    }
  }
  root.FooodieDemo = Demo;
  if (typeof module !== "undefined" && module.exports) module.exports = Demo;
  if (typeof document === "undefined" || typeof fetch === "undefined") return;

  // ---- in the browser: intercept fetch("./api/…"), show the banner
  const here = new URL(".", document.currentScript ? document.currentScript.src : location.href);
  const realFetch = root.fetch.bind(root);
  const ready = Promise.all(["data/en.json", "data/de.json", "data/texts.json"].map((f) => realFetch(new URL(f, here)).then((r) => r.json())))
    .then(([en, de, texts]) => new Demo({ en, de }, texts));
  root.__fooodieDemo = ready;           // for the screenshots and for looking around in the console
  // ?lang=de opens the demo in German (the language button in the app switches it, too)
  const wish = new URLSearchParams(location.search).get("lang");
  if (/^[a-z]{2}$/.test(wish || "")) root.FOOODIE_LANGUAGE = wish;
  let shown = null;
  root.fetch = async function (input, init) {
    const url = new URL(typeof input === "string" ? input : input.url, location.href);
    const rel = url.pathname.startsWith(here.pathname) ? url.pathname.slice(here.pathname.length) : null;
    if (rel === null || !rel.startsWith("api/")) return realFetch(input, init);
    const demo = await ready;
    const method = ((init && init.method) || "GET").toUpperCase();
    const headers = (init && init.headers) || {};
    let body = null;
    try { body = init && init.body ? JSON.parse(init.body) : null; } catch (e) { body = null; }
    const lang = headers["X-Language"] || root.FOOODIE_LANGUAGE || "en";
    if (lang !== shown) banner(lang);
    const [status, answer] = demo.handle(method, rel.slice(4) + url.search, body, lang);
    return new Response(JSON.stringify(answer), { status, headers: { "Content-Type": "application/json" } });
  };
  // banner in the language the app shows right now (follows the language button)
  function banner(lang) {
    if (!document.body) return;
    shown = lang;
    const de = lang === "de";
    const b = document.getElementById("demo-banner") || document.createElement("div");
    b.replaceChildren();
    b.id = "demo-banner";
    b.setAttribute("role", "note");
    b.style.cssText = "position:relative;z-index:5;display:flex;gap:12px;align-items:center;justify-content:center;flex-wrap:wrap;"
      + "padding:8px 14px;font:600 14px/1.3 system-ui,-apple-system,Segoe UI,sans-serif;color:#3a2600;background:#FFD60A;";
    const t = document.createElement("span");
    t.textContent = de ? "Demo – Daten werden nicht gespeichert" : "Demo – nothing you change is saved";
    const a = document.createElement("a");
    a.href = "https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie"; a.target = "_blank"; a.rel = "noopener";
    a.style.cssText = "color:#3a2600;text-decoration:underline";
    a.textContent = de ? "Fooodie in Home Assistant installieren" : "Install Fooodie in Home Assistant";
    b.append(t, a);
    if (!b.isConnected) document.body.prepend(b);
    // banner on top, the app below it fills the rest of the window
    Object.assign(document.body.style, { display: "flex", flexDirection: "column" });
    const frame = document.querySelector(".frame");
    if (frame) Object.assign(frame.style, { flex: "1 1 auto", minHeight: "0", height: "auto" });
  }
  const first = () => banner(root.FOOODIE_LANGUAGE || ((navigator.language || "en").slice(0, 2) === "de" ? "de" : "en"));
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", first); else first();
})(typeof window !== "undefined" ? window : globalThis);
