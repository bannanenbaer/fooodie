# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Online demo of Fooodie (GitHub Pages): panel.html and card.js unchanged, plus a mock layer that answers the API in the browser.

  python tools/demo.py build [_site]      build the static demo into _site/ (default)
  python tools/demo.py record en          (internal) one language: run the real app on a temporary database, print its answers

The demo data (demo/recipes.json) is made up: the family Alex, Sam, Robin and Kim, recipes written for Fooodie and pictures
drawn here with Pillow. The real app code computes the recipe details, filters, pantry and shopping list once at build time;
demo/mock.js serves them and keeps votes, suggestions and ratings in memory – reloading the page starts from scratch.
No Home Assistant, no network.
"""
import datetime as dt
import hashlib
import io
import json
from unittest import mock
import os
import random
import re
import shutil
import subprocess  # runs this script itself for each language
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "fooodie")
DEMO = os.path.join(ROOT, "demo")
LANGUAGES = ("en", "de")
INSTALL = "https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie"


def data():
    with io.open(os.path.join(DEMO, "recipes.json"), encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- recording (runs in its own process per language)
def record(lang):
    """Seed a temporary database with the demo data and return what the real app answers (JSON-able dict)."""
    d = data()
    tmp = tempfile.mkdtemp(prefix="fooodie-demo-")
    os.environ.update(FOOODIE_DB=os.path.join(tmp, "fooodie.db"), FOOODIE_VOTERS=",".join(d["people"]), ADMINS=",".join(d["admins"]),
                      FOOODIE_LANGUAGE=lang, FOOODIE_LANGUAGES=tmp, FOOODIE_SETTINGS=os.path.join(tmp, "settings.json"),
                      FOOODIE_PANTRY="true", FOOODIE_LOCAL_TEST="1", OLLAMA_BUSY_FILE=os.path.join(tmp, "busy"), SUPERVISOR_TOKEN="",
                      # pictures in the temporary folder too: the files of another run (or of /data/images) must not
                      # count – picture file names reserve recipe ids (db._image_ids), the demo's would start elsewhere
                      FOOODIE_IMAGES=os.path.join(tmp, "images"), FOOODIE_NAS="")
    sys.path.insert(0, APP)
    from unittest import mock

    import ai
    import activities
    import db
    import pantry
    import plan
    import preferences
    import server
    import shopping

    with mock.patch.object(ai, "question_json", side_effect=RuntimeError("no AI in the demo")), \
            mock.patch("urllib.request.urlopen", side_effect=OSError("no network in the demo")):
        db.con()
        pantry.setup()
        ids = {}
        for r in d["recipes"]:
            t = r[lang]
            ids[r["key"]] = db.save_recipe({"title": t["title"], "ingredients": t["ingredients"], "steps": t["steps"],
                                            "servings": r["servings"], "minutes": r["minutes"], "image": 1})
        activities.setup()
        today = plan.today()
        def on(n):
            return (today + dt.timedelta(days=n)).isoformat()

        for day in d["plan"]:
            for s in day["suggestions"]:
                vid = plan.suggest(on(day["day"]), ids[s["recipe"]], s["author"], source=s.get("source", "manual"), ballot=False) \
                    if day["day"] >= 0 else db.run("INSERT INTO suggestions (date, recipe_id, author, ts, source) VALUES (?,?,?,0,'manual')",
                                                   on(day["day"]), ids[s["recipe"]], s["author"])
                for who, value in s["votes"].items():
                    db.run("INSERT OR REPLACE INTO votes (suggestion_id, who, value, ts) VALUES (?,?,?,0)", vid, who, value)
                if s.get("fixed"):
                    plan.fix(vid, s["fixed"])
            for c in day.get("courses", []):
                plan.course_add(on(day["day"]), c["kind"], d["who"], ids[c["recipe"]])
            for who, stars in day.get("stars", {}).items():
                preferences.rate(ids[day["suggestions"][0]["recipe"]], who, on(day["day"]), stars)
        for s in d["stock"]:
            pantry.check_in({"name": s[lang], "ingredient": s["ingredient"][lang], "amount": s["amount"], "unit": s["unit"],
                             "expiry": on(s["days"]), "count": s.get("count", 1)}, d["who"])
        for name in d["staples"][lang]:
            shopping.pantry_set(name, True)

        import threading
        import urllib.error
        import urllib.request
        srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d/api/" % srv.server_address[1]
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def get(path, body=None):
            req = urllib.request.Request(base + path, json.dumps(body).encode() if body is not None else None,
                                         {"Content-Type": "application/json", "X-Language": lang})
            with opener.open(req, timeout=60) as r:   # local test server only (127.0.0.1)
                return json.loads(r.read().decode())

        import keys
        device = "fp_demo_device_key_of_the_family"            # the plan as the confirmed device of d["who"] sees it (own stars)
        db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES (?,?,?,?,?,?)",
               "Demo", keys.key_hash(device), d["who"], "person", time.time(), keys.fast_hash(device))
        with mock.patch("urllib.request.urlopen", side_effect=lambda *a, **k: opener.open(*a, **k)):
            out = {"lang": lang, "built": today.isoformat(), "ids": ids, "who": d["who"], "people": d["people"], "admins": d["admins"],
                   "status": get("status"), "recipes": get("recipes")["recipes"], "filter": get("filter"), "activities": get("activities"),
                   "sides": get("sides"),
                   "pantry": get("pantry")["pantry"], "stock": get("stock"), "plan": get("plan?days=7&key=" + device)}
            out["recipe"] = {str(i): get("recipe/%d" % i) for i in sorted({r["id"] for r in out["recipes"]})}
            out["settings"] = demo_settings(d)
            out["shopping"] = shopping.compute([], days=7, remember=False)
        srv.shutdown()
        srv.server_close()
    db.reconnect(":memory:")                 # closes the database: on Windows an open file keeps the folder from going
    shutil.rmtree(tmp, ignore_errors=True)
    return out


def demo_settings(d):
    """The settings dialog as the real app builds it – with made-up choices instead of the ones from Home Assistant."""
    import settings
    people = list(d["people"])
    fake = {"people": lambda: people,
            "todo": lambda: [["todo.shopping_list", "Shopping list"], ["todo.groceries", "Groceries"]],
            "phones": lambda: [["mobile_app_%s" % p.lower(), "%s's phone" % p] for p in people[:3]],
            "ha_ai": lambda: [["ai_task.google_ai_task", "Google AI Task"]],
            "storage_place": lambda: [["/share/nas/fooodie", "nas"]],
            "model": list}
    entities = {"media_player": [["media_player.living_room_tv", "Living room TV"], ["media_player.kitchen_display", "Kitchen display"]],
                "script": [["script.print_shopping_list", "Print shopping list"], ["script.tv_on", "Switch TV on"]],
                "switch": [["switch.tv_power", "TV power"]], "remote": []}
    with mock.patch.dict(settings.SOURCES, fake), \
            mock.patch.object(settings, "_entities", lambda ds: sorted((e for x in ds for e in entities.get(x, [])), key=lambda e: e[1])):
        s = settings.form()
    s["values"].update(voters=people, admins=list(d["admins"]), notify=["%s=mobile_app_%s" % (p, p.lower()) for p in people[:2]])
    for f in s["fields"]:                  # the push list knows who has a phone, as the app does from the stored setting
        if f.get("field_type") == "push_people":
            f["phones"] = sorted(people[:2])
    return s


def recorded(lang, d=None):
    """record() in a process of its own (the app reads its settings from the environment once) plus the plan for the mock."""
    d = d or data()
    res = subprocess.run([sys.executable, os.path.abspath(__file__), "record", lang], capture_output=True, text=True,  # this script itself
                         encoding="utf-8", check=False, timeout=600)
    if res.returncode:
        raise SystemExit("recording %s failed: %s" % (lang, res.stderr[-4000:]))
    rec = json.loads([z for z in res.stdout.splitlines() if z.startswith("{")][-1])    # the app may log to stdout before
    # the pictures are named 1.jpg … in the order of recipes.json (pictures()): the recording must use the same ids
    if [rec["ids"][r["key"]] for r in d["recipes"]] != list(range(1, len(d["recipes"]) + 1)):
        raise SystemExit("recording %s: recipe ids %s, not 1 … %d in the order of recipes.json" % (lang, rec["ids"], len(d["recipes"])))
    rec["plan_seed"] = [dict(day, suggestions=[dict(s, recipe=rec["ids"][s["recipe"]]) for s in day["suggestions"]],
                             courses=[dict(c, recipe=rec["ids"][c["recipe"]]) for c in day.get("courses", [])])
                        for day in d["plan"]]
    return rec


# ---------------------------------------------------------------- pictures: drawn here, no photos from anywhere
STYLES = {   # sauce/base colour, colours of the pieces, kind of pieces
    "pasta": ("#c0392b", ["#f4d27a", "#e8c25e", "#f7dc8f"], "strands"),
    "curry": ("#e1a12b", ["#f6f1e4", "#7fb069", "#d35400", "#f5e6b3"], "curry"),
    "soup": ("#d64531", ["#f6efe6", "#4f8a3c"], "soup"),
    "chicken": ("#f6ecd3", ["#a85d1e", "#f2d16b", "#4f7a28", "#f7e463"], "roast"),
    "pizza": ("#e9c27a", ["#c0392b", "#fbf7ef", "#3d8b37"], "pizza"),
    "pancakes": ("#e8b766", ["#5b2a86", "#c0392b", "#2c3e91"], "stack"),
    "chili": ("#9e2a1a", ["#5d1d12", "#f4d03f", "#f6efe6"], "pieces"),
    "salmon": ("#f6ecd3", ["#f08a5d", "#4f8a3c", "#f2d16b"], "fish"),
    "risotto": ("#efe3c2", ["#8d6e4f", "#a1887f", "#f6f1e4"], "pieces"),
    "dal": ("#e8a33d", ["#c46a1b", "#3d8b37", "#f6efe6"], "soup"),
    "salad": ("#9ccc65", ["#c0392b", "#f6f6f0", "#2e2a2a", "#7cb342", "#8e44ad"], "pieces"),
    "gratin": ("#f0c76b", ["#c98b2f", "#f7e3a3"], "gratin"),
    "crumble": ("#c98b4a", ["#b5651d", "#f3d9a4", "#e5b567"], "crumble"),
}


def picture(style, seed, size=(960, 640)):
    """A drawn plate seen from above (always drawn at 960×640, then scaled)."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 960, 640
    base, colors, kind = STYLES[style]
    rnd = random.Random(int(hashlib.sha256(seed.encode()).hexdigest()[:8], 16))
    img = Image.new("RGB", (w, h), "#d9c4a5")
    dr = ImageDraw.Draw(img)
    for left in range(0, w, 48):                  # wooden table
        dr.rectangle([left, 0, left + 46, h], fill=rnd.choice(["#d3b892", "#ccb08a", "#d8bf9a", "#c9ab83"]))
    cx, cy, r = w // 2, h // 2, int(h * .42)
    shadow = Image.new("L", (w, h), 0)
    ImageDraw.Draw(shadow).ellipse([cx - r + 14, cy - r + 22, cx + r + 14, cy + r + 22], fill=110)
    img.paste((70, 50, 30), (0, 0), shadow.filter(ImageFilter.GaussianBlur(18)))
    dr = ImageDraw.Draw(img)
    plate = "#2f6f8f" if kind in ("soup",) else "#fbfaf7"
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=plate)
    dr.ellipse([cx - r + 10, cy - r + 10, cx + r - 10, cy + r - 10], outline="#e9e6df" if plate != "#2f6f8f" else "#285d78", width=4)
    fr = int(r * .72)

    def blob(x, y, s, c):
        dr.ellipse([x - s, y - s * rnd.uniform(.6, 1), x + s, y + s * rnd.uniform(.6, 1)], fill=c)

    def inside(m: float = 1.0) -> tuple[float, float]:
        a, d = rnd.uniform(0, 6.283), fr * m * rnd.random() ** .5
        return cx + d * __import__("math").cos(a), cy + d * __import__("math").sin(a)

    if kind == "pizza":
        dr.ellipse([cx - fr - 18, cy - fr - 18, cx + fr + 18, cy + fr + 18], fill=base)
        dr.ellipse([cx - fr, cy - fr, cx + fr, cy + fr], fill=colors[0])
        for _i in range(9):
            blob(*inside(.8), rnd.randint(22, 34), colors[1])
        for _i in range(7):
            blob(*inside(.85), rnd.randint(9, 14), colors[2])
    elif kind == "stack":
        for i in range(4):
            dr.ellipse([cx - fr + i * 6, cy - fr * .8 - i * 14, cx + fr - i * 6, cy + fr * .8 - i * 14], fill=["#d99a45", base, "#f0c06a", base][i])
        for _i in range(16):
            blob(*inside(.6), rnd.randint(10, 16), rnd.choice(colors))
    else:
        if kind in ("soup", "curry", "pieces", "fish", "gratin", "crumble", "strands", "roast"):
            dr.ellipse([cx - fr, cy - fr, cx + fr, cy + fr], fill=base)
        if kind == "strands":
            for _i in range(70):
                x, y = inside(.95)
                dr.arc([x - 40, y - 30, x + 40, y + 30], rnd.uniform(0, 360), rnd.uniform(0, 360) + 160, fill=rnd.choice(colors), width=6)
            for _i in range(14):
                blob(*inside(.5), rnd.randint(14, 24), "#9e2a1a")
        elif kind == "curry":
            blob(cx - fr * .35, cy, fr * .45, colors[0])
            for _i in range(26):
                blob(*inside(.9), rnd.randint(8, 16), rnd.choice(colors[1:]))
        elif kind == "soup":
            for _i in range(6):
                blob(*inside(.5), rnd.randint(6, 12), colors[0])
            for _i in range(8):
                blob(*inside(.6), rnd.randint(6, 10), colors[1])
        elif kind == "fish":
            dr.rounded_rectangle([cx - fr * .55, cy - fr * .35, cx + fr * .35, cy + fr * .1], 30, fill=colors[0])
            for _i in range(5):
                x = cx - fr * .45 + _i * fr * .16
                dr.line([x, cy - fr * .3, x + 18, cy + fr * .05], fill="#f6b48f", width=5)
            for _i in range(18):
                x, y = cx + rnd.uniform(-fr * .6, fr * .6), cy + fr * rnd.uniform(.25, .6)
                dr.line([x, y, x + rnd.uniform(-40, 40), y + rnd.uniform(-12, 12)], fill=colors[1], width=9)
            blob(cx + fr * .55, cy - fr * .3, 28, colors[2])
        elif kind == "roast":
            for _i in range(10):                          # potatoes
                blob(*inside(.9), rnd.randint(26, 36), colors[1])
            for k in range(3):                            # chicken legs with a bit of bone
                x, y = cx + (k - 1) * fr * .5, cy + rnd.uniform(-fr * .25, fr * .25)
                dr.ellipse([x - 62, y - 42, x + 62, y + 42], fill=colors[0])
                dr.ellipse([x - 40, y - 26, x + 30, y + 20], fill="#c27a35")
                dr.line([x + 50, y - 10, x + 96, y - 34], fill="#f3eadb", width=14)
            for _i in range(4):                           # lemon slices
                x, y = inside(.85)
                dr.ellipse([x - 24, y - 24, x + 24, y + 24], fill=colors[3], outline="#fdfbe8", width=4)
            for _i in range(10):                          # rosemary
                x, y = inside(.9)
                dr.line([x, y, x + rnd.uniform(-34, 34), y + rnd.uniform(-34, 34)], fill=colors[2], width=5)
        elif kind in ("gratin", "crumble"):
            for _i in range(160):
                blob(*inside(.95), rnd.randint(6, 14), rnd.choice(colors))
        else:
            for _i in range(40):
                blob(*inside(.9), rnd.randint(10, 22), rnd.choice(colors))
    return img if size == (w, h) else img.resize(size)


def pictures(out, d):
    folder = os.path.join(out, "image")
    os.makedirs(folder, exist_ok=True)
    for i, r in enumerate(d["recipes"], 1):
        img = picture(r["style"], r["key"])
        img.save(os.path.join(folder, "%d.jpg" % i), quality=86)
        img.resize((360, 240)).save(os.path.join(folder, "%d_small.jpg" % i), quality=82)


# ---------------------------------------------------------------- page
# Only the demo's own files: the browser itself refuses anything else (e.g. the barcode library card.js would load from unpkg
# when the camera cannot read barcodes on its own) – the demo never reaches out to another server.
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "media-src 'self' data: blob:; connect-src 'self'; "
       "font-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'")


def page(panel):
    """panel.html with the mock layer in front of card.js (the file itself stays unchanged in the repository)."""
    tag, head = '<script src="card.js', '<meta charset="utf-8">'
    if tag not in panel or head not in panel:
        raise SystemExit("panel.html: <meta charset> or <script src=\"card.js…\"> not found")
    panel = panel.replace(head, head + '\n<meta http-equiv="Content-Security-Policy" content="%s">' % CSP, 1)
    return panel.replace(tag, '<script src="mock.js"></script>\n' + tag, 1).replace("<title>Fooodie</title>", "<title>Fooodie – demo</title>", 1)


def build(out):
    d = data()
    for old in os.listdir(out) if os.path.isdir(out) else []:      # empty it (the folder itself may be open in a local web server)
        p = os.path.join(out, old)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    os.makedirs(os.path.join(out, "data"))
    for lang in LANGUAGES:
        with io.open(os.path.join(out, "data", lang + ".json"), "w", encoding="utf-8", newline="") as f:
            json.dump(recorded(lang, d), f, ensure_ascii=False, separators=(",", ":"))
    texts = {}
    for name in sorted(os.listdir(os.path.join(APP, "languages"))):
        if re.fullmatch(r"[a-z]{2,3}\.json", name):
            with io.open(os.path.join(APP, "languages", name), encoding="utf-8") as f:
                texts[name[:-5]] = json.load(f)
    with io.open(os.path.join(out, "data", "texts.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(texts, f, ensure_ascii=False, separators=(",", ":"))
    pictures(out, d)
    shutil.copy(os.path.join(APP, "card.js"), os.path.join(out, "card.js"))
    shutil.copy(os.path.join(DEMO, "mock.js"), os.path.join(out, "mock.js"))
    for n in ("icon.png", "logo.png"):
        shutil.copy(os.path.join(APP, n), os.path.join(out, n))
    with io.open(os.path.join(APP, "panel.html"), encoding="utf-8") as f:
        html = page(f.read())
    with io.open(os.path.join(out, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print("Demo built in %s" % out)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["record"] and len(argv) == 2 and argv[1] in LANGUAGES:
        rec = record(argv[1])
        sys.stdout.flush()
        sys.stdout.buffer.write(("\n" + json.dumps(rec, ensure_ascii=False) + "\n").encode("utf-8"))
        sys.stdout.buffer.flush()
        os._exit(0)          # background threads of the app (classification, filters) need not finish
    if argv[:1] == ["build"]:
        build(os.path.abspath(argv[1] if len(argv) > 1 else os.path.join(ROOT, "_site")))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
