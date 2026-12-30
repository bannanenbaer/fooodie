# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""README screenshots from the online demo (English, made-up data, no Home Assistant around it).

  python tools/screenshots.py                      build the demo, take the pictures into images/screenshots/
  python tools/screenshots.py --channel msedge     use an installed browser instead of Playwright's Chromium
  python tools/screenshots.py --no-build           use the demo already built in _site/
  python tools/screenshots.py --settings DIR       instead: the settings dialog (some categories, desktop and phone) into DIR

Week plan, voting, cooking mode and shopping list – each on a desktop (1280×800) and a phone (390×844) – plus a short GIF:
plan → vote → cooking mode. Needs Playwright (pip install playwright; python -m playwright install chromium) and Pillow.
"""
import argparse
import functools
import http.server
import importlib.util
import io
import os
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "images", "screenshots")
SITE = os.path.join(ROOT, "_site")
VIEWS = {"desktop": {"viewport": {"width": 1280, "height": 800}, "device_scale_factor": 1},
         "phone": {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True}}
SHOTS = ("plan", "vote", "cooking", "shopping")
SETTINGS = ("People", "Planning", "Reminders", "Shopping", "AI", "Storage & security")


def serve(folder):
    """The built demo on a free local port (only 127.0.0.1) -> (server, address)."""
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    handler = functools.partial(Quiet, directory=folder)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/" % srv.server_address[1]


class Tour:
    """Walks through the demo like a visitor; every step leaves the page in the state for its picture."""

    def __init__(self, page, url):
        self.page, self.url = page, url
        page.on("dialog", lambda d: d.accept())          # “Send the plan out for a vote?”

    FIND = """(text) => { const all = (r) => [...r.querySelectorAll("button")].concat(...[...r.querySelectorAll("*")]
        .filter((e) => e.shadowRoot).map((e) => all(e.shadowRoot)));
      return all(document).find((b) => b.offsetWidth && b.textContent.includes(text)) || null; }"""

    def press(self, text, timeout=15000):
        """Tap the visible button with this text (on the phone the labels of the tool bar are hidden, so not by its name)."""
        self.page.wait_for_function("(t) => (%s)(t)" % self.FIND, arg=text, timeout=timeout)
        self.page.evaluate("(t) => (%s)(t).click()" % self.FIND, text)

    def has(self, text):
        return self.page.evaluate("(t) => !!(%s)(t)" % self.FIND, text)

    def settle(self, ms=700):
        self.page.wait_for_timeout(ms)

    def plan(self):
        self.page.goto(self.url + "?lang=en")
        self.page.wait_for_function("() => { const c = document.querySelector('fooodie-card');"
                                    " return c && c.shadowRoot && c.shadowRoot.querySelector('.tool') && c._plan; }")
        self.page.evaluate("() => { const b = document.getElementById('demo-banner'); if (b) b.remove(); }")   # only the app
        self.settle(1200)
        if self.has("I have no allergies"):           # the welcome of a first start – not part of the pictures
            self.press("I have no allergies")
            self.settle(500)

    def vote(self):
        self.press("Send for vote")
        self.page.locator("fooodie-card .votes-hint").click()
        self.page.locator("fooodie-card .w-button.yes").first.wait_for()
        self.settle(900)
        self.page.evaluate("() => document.querySelector('fooodie-card').shadowRoot.querySelectorAll('.toast').forEach((t) => t.remove())")

    def vote_yes(self):
        self.page.locator("fooodie-card .w-button.yes").first.click()
        self.settle(900)

    def close(self):
        self.page.locator("fooodie-card .level .closed").first.click()
        self.settle(500)

    def cooking(self):
        if not self.has("Cooking mode"):                 # phone: open today's dish first
            self.page.locator("fooodie-card").get_by_text("Spaghetti Bolognese").first.click()
            self.settle(800)
        self.press("Cooking mode")
        self.page.wait_for_function("(t) => (%s)(t)" % self.FIND, arg="Next ›")
        self.settle(1200)

    def next_step(self):
        self.press("Next ›")
        self.settle(700)

    def shopping(self):
        self.press("Shopping")
        self.press("Next →")
        self.page.locator("fooodie-card").get_by_text("always at home").first.wait_for()
        self.settle(900)


def take(browser, url, view):
    """The four pictures for one device -> {name: png bytes}."""
    ctx = browser.new_context(locale="en-GB", color_scheme="dark", reduced_motion="reduce", **VIEWS[view])
    page = ctx.new_page()
    t, out = Tour(page, url), {}
    t.plan()
    out["plan"] = page.screenshot()
    t.vote()
    out["vote"] = page.screenshot()
    t.close()
    t.cooking()
    t.next_step()
    out["cooking"] = page.screenshot()
    t.close()
    t.shopping()
    out["shopping"] = page.screenshot()
    ctx.close()
    return out


def gif(browser, url, width=800):
    """Short loop: the plan, sending it out for a vote, swiping, the cooking mode -> GIF bytes."""
    from PIL import Image
    ctx = browser.new_context(locale="en-GB", color_scheme="dark", reduced_motion="reduce", **VIEWS["desktop"])
    page = ctx.new_page()
    t, frames = Tour(page, url), []

    def frame(ms):
        img = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
        frames.append((img.resize((width, round(img.height * width / img.width)), Image.Resampling.LANCZOS), ms))

    t.plan()
    frame(2200)
    t.vote()
    frame(1800)
    t.vote_yes()
    frame(1200)
    t.vote_yes()
    frame(1400)
    t.close()
    frame(900)
    t.cooking()
    frame(2000)
    t.next_step()
    frame(2000)
    t.next_step()
    frame(2400)
    ctx.close()
    images = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f, _ms in frames]
    buf = io.BytesIO()
    images[0].save(buf, "GIF", save_all=True, append_images=images[1:], duration=[ms for _f, ms in frames], loop=0, optimize=True)
    return buf.getvalue()


def settings(browser, url, view):
    """The settings dialog, one picture per category -> {name: png bytes}."""
    ctx = browser.new_context(locale="en-GB", color_scheme="dark", reduced_motion="reduce", **VIEWS[view])
    page = ctx.new_page()
    t, out = Tour(page, url), {}
    t.plan()
    for k in SETTINGS:
        page.evaluate("(k) => document.querySelector('fooodie-card')._show('settings', {category: k})", k)
        t.settle(1200)
        out["settings-" + k.split(" ")[0].lower()] = page.screenshot()
    ctx.close()
    return out


def write(name, data, folder=None):
    os.makedirs(folder or OUT, exist_ok=True)
    with open(os.path.join(folder or OUT, name), "wb") as f:
        f.write(data)
    print("  %-22s %4d KB" % (name, len(data) // 1024))


def png(data):
    """Smaller PNG with the same pixels (Pillow's optimizer)."""
    from PIL import Image
    buf = io.BytesIO()
    Image.open(io.BytesIO(data)).convert("RGB").save(buf, "PNG", optimize=True)
    return buf.getvalue()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--no-build", action="store_true", help="use the demo already built in _site/")
    ap.add_argument("--channel", help="installed browser, e.g. chrome or msedge (default: Playwright's Chromium)")
    ap.add_argument("--settings", metavar="DIR", help="only the settings dialog, into DIR (for before/after pictures)")
    args = ap.parse_args(argv)
    if not args.no_build:
        spec = importlib.util.spec_from_file_location("demo_build", os.path.join(ROOT, "tools", "demo.py"))
        if spec is None or spec.loader is None:
            raise ImportError("tools/demo.py not loadable")
        demo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(demo)
        demo.build(SITE)
    from playwright.sync_api import sync_playwright
    srv, url = serve(SITE)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel=args.channel) if args.channel else p.chromium.launch()
            if args.settings:
                for view in VIEWS:
                    for name, data in settings(browser, url, view).items():
                        write("%s-%s.png" % (name, view), png(data), args.settings)
            else:
                for view in VIEWS:
                    for name, data in take(browser, url, view).items():
                        write("%s-%s.png" % (name, view), png(data))
                write("demo.gif", gif(browser, url))
            browser.close()
    finally:
        srv.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
