# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fetching the subheadings of stored recipes for real (api.groups_catch_up), for tools/container_check.sh:
    serve <address> <log>   a small recipe site on this address, port 80; every request goes into the log with its time
    seed                    in the app's container: three stored recipes – one as on its page, one whose amount somebody
                            changed, one whose page cannot be reached
    done                    in the container: exit code 0 once the app has looked at all three
    verify                  in the container: what may have changed, and nothing else
    pause <log>             the two pages of the same site were asked for once each, a minute apart"""
import http.server
import json
import sys
import time
from collections.abc import Callable
from typing import Any

SITE = "http://recipes.example"
AWAY = "http://away.example:81/bread"
LINES = {"Für den Teig": ["250 g Mehl", "2 Eier", "1 Prise Salz"], "Für den Belag": ["400 g Tomaten", "200 g Käse", "2 Zwiebeln"]}
PLAIN = [line for part in LINES.values() for line in part]
CHANGED = ["300 g Mehl", *PLAIN[1:]]
STEPS = ["Alles zu einem glatten Teig verkneten und eine halbe Stunde ruhen lassen.", "Belegen und bei 200 Grad backen."]
PAGE = ("<!DOCTYPE html><html lang=de><meta charset=utf-8><title>Pizza</title><h1>Pizza vom Blech</h1><h2>Zutaten</h2>"
        + "".join("<h3>%s</h3><ul>%s</ul>" % (part, "".join("<li>%s</li>" % line for line in lines)) for part, lines in LINES.items())
        + "<h2>Zubereitung</h2><ol>%s</ol></html>" % "".join("<li>%s</li>" % step for step in STEPS)).encode()


def expect(what, found, wanted):
    if found != wanted:
        sys.exit("%s: %r instead of %r" % (what, found, wanted))


def serve(address, log):
    class Site(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            with open(log, "a", encoding="utf-8") as f:
                f.write("%.1f %s\n" % (time.time(), self.path))
            there = self.path in ("/same", "/changed")
            self.send_response(200 if there else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(PAGE if there else b"")

        def log_message(self, *_args):
            pass
    http.server.ThreadingHTTPServer((address, 80), Site).serve_forever()


def seed():
    import db
    # step_images: looked for already – else the job for the step pictures asks for the same pages
    for title, source, lines in (("Same", SITE + "/same", PLAIN), ("Changed", SITE + "/changed", CHANGED), ("Away", AWAY, PLAIN)):
        db.run("INSERT INTO recipes (title, source, image, servings, minutes, ingredients, steps, step_images) VALUES (?,?,3,4,50,?,?,'[]')",
               title, source, json.dumps(lines, ensure_ascii=False), json.dumps(STEPS, ensure_ascii=False))


def done():
    import db
    # (a page being asked for right now counts as a try already: the two that are there are done at 3)
    return bool(db.one("SELECT COUNT(*) n FROM recipes WHERE groups_checked IS NULL OR groups_checked<>3 AND title<>'Away'")["n"])


def verify():
    import db
    whole = [line for part, lines in LINES.items() for line in ("## " + part, *lines)]
    for title, lines, before, mark in (("Same", whole, PLAIN, 3), ("Changed", CHANGED, None, 3), ("Away", PLAIN, None, -1)):
        r = db.one("SELECT * FROM recipes WHERE title=?", title)
        print(title, {k: r[k] for k in ("ingredients", "ingredients_before", "groups_checked", "groups_tried")})
        expect(title, json.loads(r["ingredients"]), lines)
        expect(title + ", kept from before", json.loads(r["ingredients_before"] or "null"), before)
        expect(title + ", mark", r["groups_checked"], mark)
        expect(title + ", tried", r["groups_tried"] is not None, title == "Away")
        expect(title + ", the rest", (r["image"], r["servings"], r["minutes"], json.loads(r["steps"]), r["status"]), (3, 4, 50, STEPS, "ok"))
    expect("recipes", db.one("SELECT COUNT(*) n FROM recipes")["n"], 3)


def pause(log):
    with open(log, encoding="utf-8") as f:
        asked = [line.split() for line in f if "favicon" not in line]
    print("asked for:", asked)
    expect("pages", [path for _at, path in asked], ["/same", "/changed"])
    expect("a minute between them", float(asked[1][0]) - float(asked[0][0]) >= 59, True)


MODES: dict[str, Callable[..., Any]] = {"serve": serve, "seed": seed, "done": done, "verify": verify, "pause": pause}

if __name__ == "__main__":
    sys.exit(MODES[sys.argv[1]](*sys.argv[2:]))
