# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""recipe_import: loading a page in the import browser (Playwright is replaced by a small fake), the separate
browser process (browser_run.py), the network guard for every request of the page, step pictures, photos/PDFs and
the AI as a reader. Nothing is fetched from the internet."""
import io
import json
import os
import pathlib
import runpy
import shutil
import subprocess
import signal
import sys
import tempfile
import threading
import time
import types
import unittest
import urllib.parse
from unittest import mock

import recipe_import

RECIPE = {"@context": "https://schema.org", "@type": "Recipe", "name": "Linsen-Dal", "recipeYield": "4",
          "image": "https://img.example/dal.jpg", "totalTime": "PT40M",
          "recipeIngredient": ["200 g rote Linsen", "1 Zwiebel", "400 ml Kokosmilch"],
          "recipeInstructions": [{"@type": "HowToStep", "text": "Die Zwiebel fein würfeln und in Öl glasig dünsten.",
                                  "image": "https://img.example/s1.jpg"},
                                 {"@type": "HowToStep", "text": "Linsen und Kokosmilch zugeben und zwanzig Minuten köcheln lassen."}]}
PAGE = {"title": "Linsen-Dal", "ingredients": ["Für den Dal", "200 g rote Linsen", "1 Zwiebel"], "steps": ["Kochen."]}


def jpeg(width=400, height=300):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (width, height), (200, 150, 30)).save(b, "JPEG")
    return b.getvalue()


class PlaywrightError(Exception):
    """Stands in for playwright.sync_api.Error (Playwright is not installed in the CI)."""


class PlaywrightTimeout(PlaywrightError):
    """Stands in for playwright.sync_api.TimeoutError, a subclass of its Error."""


class FakePage:
    def __init__(self, status=200, title="Linsen-Dal | Kochseite", text="Rezept " * 50, blocks=None, page=PAGE,
                 goto_errors=()):
        self.status, self._title, self.text, self.page = status, title, text, page
        self.blocks = [json.dumps(RECIPE)] if blocks is None else blocks
        self.goto_errors = list(goto_errors)
        self.url = "https://www.example.org/dal"

    def goto(self, url, **kw):
        if self.goto_errors:
            raise self.goto_errors.pop(0)
        return types.SimpleNamespace(status=self.status) if self.status else None

    def wait_for_load_state(self, *a, **kw):
        raise PlaywrightTimeout("still loading")

    def title(self):
        return self._title

    def eval_on_selector_all(self, selector, _js):
        return [self.url, self.blocks] if "ld+json" in selector else ["https://img.example/og.jpg"]

    def evaluate(self, js, arg=None):
        if js == recipe_import.PAGE_TEXT_JS:
            return self.text
        if js.startswith("window.scrollTo"):
            return None
        if arg is not None:                          # STEP_IMAGE_JS
            return json.dumps(["https://img.example/dom-%d.jpg" % i for i, _s in enumerate(arg)])
        if self.page is None:
            raise PlaywrightError("js error")
        return json.dumps(self.page)

    def wait_for_timeout(self, _ms):
        pass


class FakeBrowser:
    def __init__(self, page):
        self.page, self.closed, self.routes = page, False, []

    def new_context(self, **kw):
        return self

    def route(self, pattern, handler):
        self.routes.append(handler)

    def route_web_socket(self, pattern, handler):
        pass

    def add_init_script(self, s):
        self.init = s

    def new_page(self):
        return self.page

    def close(self):
        self.closed = True


def fake_playwright(page, launch_error=False):
    browser = FakeBrowser(page)
    calls = []

    def launch(**kw):
        calls.append(kw)
        if launch_error and kw.get("chromium_sandbox"):
            raise PlaywrightError("no user namespaces")
        return browser

    pw = types.SimpleNamespace(chromium=types.SimpleNamespace(launch=launch))

    class Ctx:
        def __enter__(self):
            return pw

        def __exit__(self, *a):
            return False
    module = types.ModuleType("playwright.sync_api")
    module.sync_playwright = Ctx
    module.Error = PlaywrightError
    package = types.ModuleType("playwright")
    package.sync_api = module
    return mock.patch.dict(sys.modules, {"playwright": package, "playwright.sync_api": module}), browser, calls


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_ri_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        for p in (mock.patch.object(recipe_import, "IMAGES", os.path.join(self.tmp, "images")),
                  mock.patch.dict(os.environ, {"FOOODIE_NAS": ""}),
                  mock.patch("net.internal", side_effect=lambda u, end=None: "192.168." in u or "localhost" in u)):
            p.start()
            self.addCleanup(p.stop)

    def load(self, page, **kw):
        patch, browser, calls = fake_playwright(page, kw.pop("launch_error", False))
        with patch, mock.patch("net.fetch", return_value=(jpeg(), "image/jpeg", "")):
            r = recipe_import.page_load_direct("https://www.example.org/dal", **kw)
        self.assertTrue(browser.closed)
        return r, browser, calls


class DirectBrowser(Base):
    def test_recipe_with_pictures(self):
        r, browser, _calls = self.load(FakePage())
        self.assertEqual(r["recipe"]["title"], "Linsen-Dal")
        self.assertEqual(r["page"]["ingredients"][0], "Für den Dal")
        self.assertEqual(len(r["step_images"]), 2)
        self.assertTrue(r["image"])
        self.assertEqual(len(browser.routes), 1)
        self.assertIn("delete window.SharedWorker", browser.init)          # its requests are not routed (F9)

    def test_the_page_text_only_from_the_page_whose_data_was_read(self):
        class GoesOn(FakePage):
            def eval_on_selector_all(self, selector, js):
                res = super().eval_on_selector_all(selector, js)
                if "og:image" in selector:
                    self.url = "https://www.example.org/elsewhere"   # navigates right after the recipe data was read
                return res
        r, _b, _c = self.load(GoesOn(), only_page=True)
        self.assertEqual(r, {"page": {}})                       # not the other page's text

    def test_step_pictures_only_from_the_page_that_was_read(self):
        class Moving(FakePage):
            asked = []

            def wait_for_timeout(self, _ms):
                self.url = "https://www.example.org/elsewhere"     # the page went on while it was scrolled

            def evaluate(self, js, arg=None):
                if arg is not None:
                    self.asked.append(js)
                return super().evaluate(js, arg)
        page = Moving()
        self.load(page)
        self.assertEqual(page.asked, [])                       # no pictures read from the other page

        class Scrolled(Moving):
            asked = []

            def wait_for_timeout(self, _ms):
                self.url = "https://www.example.org/dal#step-2"     # only its own fragment changed
        page = Scrolled()
        self.load(page)
        self.assertEqual(len(page.asked), 1)                   # the same page: its pictures are read

    def test_still_only_page_and_net_retry(self):
        r, _b, _c = self.load(FakePage(goto_errors=[PlaywrightError("net::ERR_NETWORK_CHANGED")]), still=True,
                              steps=["Die Zwiebel fein würfeln und in Öl glasig dünsten."])
        self.assertEqual(set(r), {"step_images", "steps_base"})
        with mock.patch("time.sleep"):
            r, _b, _c = self.load(FakePage(page=None), only_page=True)
        self.assertEqual(r, {"page": {}})

    def test_blocked_missing_and_local(self):
        self.assertRaises(recipe_import.Locked, self.load, FakePage(status=403))
        self.assertRaises(recipe_import.Locked, self.load, FakePage(title="Just a moment..."))
        self.assertRaisesRegex(RuntimeError, "404", self.load, FakePage(status=404))
        self.assertRaises(PlaywrightError, self.load, FakePage(goto_errors=[PlaywrightError("other")]))
        patch, _b, _c = fake_playwright(FakePage())
        with patch:
            self.assertRaises(RuntimeError, recipe_import.page_load_direct, "http://192.168.1.2/x")

    def test_a_redirecting_page_is_opened_step_by_step_by_the_import(self):
        class Redirecting(FakePage):
            browser = None
            later = None
            chain = {"https://www.example.org/dal": "https://short.example/2#steps", "https://short.example/2": "https://site.example/dal"}

            def _arrive(self, url):
                self.url = url
                bare = url.split("#")[0]
                if bare in self.chain:                  # the routed answer: _awake records the checked next step
                    with mock.patch("net.request", return_value=(302, [("Location", self.chain.pop(bare))], b"")):
                        routed = Route(bare)
                        routed.request.frame.page = self        # the import page itself
                        self.browser.routes[0](routed)

            def evaluate(self, js, arg=None):
                if js.startswith("([t, b])"):           # the browser resolves the Location (checked in Chrome)
                    t, b = arg
                    joined = urllib.parse.urljoin(b, t)
                    for mark in "?#":                      # urljoin drops an empty ? or #, the browser keeps it
                        if t.endswith(mark) and not joined.endswith(mark):
                            joined += mark
                    return joined
                return super().evaluate(js, arg)

            def reload(self, **kw):
                self.reloads = getattr(self, "reloads", 0) + 1
                self._arrive(self.url)
                return FakePage.goto(self, self.url)

            def goto(self, url, **kw):
                before = self.url.split("#")[0]
                self._arrive(url)
                if "#" in url and url.split("#")[0] == before:
                    return None                         # Playwright: only the #fragment changed, nothing was asked
                return super().goto(url, **kw)

            def wait_for_load_state(self, *a, **kw):
                if self.later:                          # the page itself goes on to an address that redirects
                    self._arrive(self.later.pop(0))
                raise PlaywrightTimeout("still loading")
        page = Redirecting()
        patch, browser, _c = fake_playwright(page)
        page.browser = browser
        with patch, mock.patch("net.fetch", return_value=(jpeg(), "image/jpeg", "")):
            r = recipe_import.page_load_direct("https://www.example.org/dal")
        self.assertEqual(page.url, "https://site.example/dal#steps")            # the final page, the #fragment kept
        self.assertEqual(r["recipe"]["title"], "Linsen-Dal")
        page = Redirecting()
        page.chain = {"https://site.example/gate": "https://site.example/dal"}
        page.later = ["https://site.example/gate"]
        patch, browser, _c = fake_playwright(page)
        page.browser = browser
        with patch, mock.patch("net.fetch", return_value=(jpeg(), "image/jpeg", "")):
            recipe_import.page_load_direct("https://www.example.org/dal")
        self.assertEqual(page.url, "https://site.example/dal")                  # opened after the wait as well
        page = Redirecting()
        page.chain = {"https://site.example/g1": "https://site.example/a", "https://site.example/g2": "https://site.example/b"}
        page.later = ["https://site.example/g1", "https://site.example/g2"]
        patch, browser, _c = fake_playwright(page)
        page.browser = browser
        with patch, mock.patch("net.fetch", return_value=(jpeg(), "image/jpeg", "")):
            recipe_import.page_load_direct("https://www.example.org/dal")
        self.assertEqual(page.url, "https://site.example/b")                    # every page shown gets its wait
        page = Redirecting()
        page.chain = {"https://site.example/g%d" % i: "https://site.example/p%d" % i for i in range(recipe_import.ROUNDS + 1)}
        page.later = ["https://site.example/g%d" % i for i in range(recipe_import.ROUNDS + 1)]
        patch, browser, _c = fake_playwright(page)
        page.browser = browser
        with patch, mock.patch("net.fetch", return_value=(jpeg(), "image/jpeg", "")):
            recipe_import.page_load_direct("https://www.example.org/dal")    # every chain short, but they keep coming
        self.assertEqual(page.url, "https://site.example/p%d" % (recipe_import.ROUNDS - 1))   # read after ROUNDS
        page = Redirecting()
        page.chain = {"https://www.example.org/dal": "https://site.example/r?", "https://site.example/r?": "https://site.example/dal"}
        patch, browser, _c = fake_playwright(page)
        page.browser = browser
        with patch, mock.patch("net.fetch", return_value=(jpeg(), "image/jpeg", "")):
            recipe_import.page_load_direct("https://www.example.org/dal#steps")
        self.assertEqual(page.url, "https://site.example/dal#steps")            # the empty ? did not hide the next step
        page = Redirecting()
        page.chain = {"https://www.example.org/dal": "https://www.example.org/dal#steps"}    # a cookie gate to itself
        patch, browser, _c = fake_playwright(page)
        page.browser = browser
        with patch, mock.patch("net.fetch", return_value=(jpeg(), "image/jpeg", "")):
            r = recipe_import.page_load_direct("https://www.example.org/dal")
        self.assertEqual((page.url, page.reloads), ("https://www.example.org/dal#steps", 1))   # loaded anew, not scrolled
        page = Redirecting()
        page.chain = {"https://www.example.org/dal": "https://site.example/", "https://site.example/": "https://site.example/b#"}
        patch, browser, _c = fake_playwright(page)
        page.browser = browser
        with patch, mock.patch("net.fetch", return_value=(jpeg(), "image/jpeg", "")):
            recipe_import.page_load_direct("https://www.example.org/dal#/recipe/42")
        self.assertEqual(page.url, "https://site.example/b#")                   # kept once, an explicit empty one wins
        self.assertEqual(r["recipe"]["title"], "Linsen-Dal")
        page = Redirecting()
        page.chain = {"https://www.example.org/dal": "https://www.example.org/dal"}     # to itself: goto asks again
        patch, browser, _c = fake_playwright(page)
        page.browser = browser
        with patch, mock.patch("net.fetch", return_value=(jpeg(), "image/jpeg", "")):
            recipe_import.page_load_direct("https://www.example.org/dal")
        self.assertFalse(hasattr(page, "reloads"))                              # no second request on top
        page = Redirecting()
        page.chain = {"https://www.example.org/dal": "https://loop.example/0"}
        page.chain.update({"https://loop.example/%d" % i: "https://loop.example/%d" % (i + 1) for i in range(recipe_import.REDIRECTS + 1)})
        patch, browser, _c = fake_playwright(page)
        page.browser = browser
        with patch, self.assertRaisesRegex(RuntimeError, "zu oft"):
            recipe_import.page_load_direct("https://www.example.org/dal")
        page = Redirecting()
        page.chain = {"https://www.example.org/dal": "https://site.example/x"}
        page.evaluate = lambda js, arg=None: "http://192.168.178.10:8123/"     # the browser resolves it otherwise
        patch, browser, _c = fake_playwright(page)
        page.browser = browser
        with patch, self.assertRaisesRegex(RuntimeError, "eigenen Netz"):
            recipe_import.page_load_direct("https://www.example.org/dal")
        self.assertEqual(page.url, "https://www.example.org/dal")               # never opened

    def test_the_browser_itself_reaches_nothing(self):
        # F5: what the page loads is answered through ctx.route; anything Chromium would open itself (a WebSocket from a
        # worker) goes to a proxy where nothing listens – loopback included (<-loopback>)
        _r, _b, calls = self.load(FakePage(blocks=[], status=0))
        self.assertEqual(calls[0]["proxy"], {"server": "http://127.0.0.1:9", "bypass": "<-loopback>"})
        self.assertIn("--disable-quic", calls[0]["args"])

    def test_without_root_uses_the_sandbox(self):
        with mock.patch("os.name", "posix"), mock.patch("os.geteuid", create=True, return_value=1000):
            _r, _b, calls = self.load(FakePage(blocks=[], status=0))
            self.assertTrue(calls[0]["chromium_sandbox"])
            _r, _b, calls = self.load(FakePage(), launch_error=True)
            self.assertEqual(len(calls), 2)


class Route:
    def __init__(self, url, method="GET", resource_type="document", location=None):
        sent = {"Accept": "*/*", "X-Secret": "no", "Cookie": "session=1"}      # all_headers(): with the browser's cookies
        self.request = types.SimpleNamespace(url=url, method=method, resource_type=resource_type,
                                             headers={"Accept": "*/*", "X-Secret": "no"}, all_headers=lambda: sent,
                                             is_navigation_request=lambda: resource_type == "document",
                                             frame=types.SimpleNamespace(parent_frame=None, page=None))
        self.location, self.did = location, []

    def continue_(self):
        self.did.append("continue")

    def abort(self):
        self.did.append("abort")
        if self.location == "abort fails":
            raise PlaywrightError("route closed")

    def fetch(self, **kw):
        return types.SimpleNamespace(headers={"location": self.location} if self.location else {})

    def fulfill(self, **kw):
        self.did.append(("fulfill", kw))


class NetworkGuard(Base):
    def setUp(self):
        super().setUp()
        patch = fake_playwright(FakePage())[0]
        patch.start()
        self.addCleanup(patch.stop)

    def test_redirects_are_never_handed_to_the_browser(self):
        """Chromium followed a redirect handed to it on its own: the next step never came back to the check."""
        moved = {"https://site.example/r": "https://old.example/"}            # an older answer for the same address
        with mock.patch("net.request", return_value=(301, [("Location", " /dal/\t"), ("Set-Cookie", "seen=1"),
                                                           ("Content-Length", "0")], b"")):
            r = Route("https://site.example/r")
            recipe_import._awake(r, None, moved)                                # the page itself
        self.assertEqual(r.did, [("fulfill", {"status": 200, "body": b"",
                                              "headers": {"set-cookie": "seen=1", "content-type": "text/html"}})])
        self.assertEqual(moved, {"https://site.example/r": "/dal/"})            # the import resolves and opens it next
        with mock.patch("net.request", return_value=(200, [], b"<p>now a page</p>")):
            recipe_import._awake(Route("https://site.example/r"), None, moved)
        self.assertEqual(moved, {})                                             # no stale next step stays behind
        for name, route, where in (("a script", Route("https://a.example/boot.js", resource_type="script"), {}),
                                   ("a frame", Route("https://a.example/f", resource_type="document"), {}),
                                   ("no record wanted", Route("https://a.example/x"), None),
                                   ("into the home network", Route("https://evil.example/go"), {}),
                                   ("not http", Route("https://evil.example/file"), {})):
            if name == "a frame":
                route.request.frame = types.SimpleNamespace(parent_frame=object())
            target = {"into the home network": "http://192.168.178.10:8123/", "not http": "file:///etc/passwd"}.get(name, "/next")
            with self.subTest(name), mock.patch("net.request", return_value=(302, [("Location", target)], b"")):
                recipe_import._awake(route, None, where)
            self.assertEqual(route.did, ["abort"])
            self.assertEqual(where or {}, {})
        other = recipe_import.Moves()
        other.page = object()                                                   # the import page
        popup = Route("https://a.example/p")                                    # the main frame of another page
        with mock.patch("net.request", return_value=(302, [("Location", "/next")], b"")):
            recipe_import._awake(popup, None, other)
        self.assertEqual((popup.did, dict(other)), (["abort"], {}))             # it puts no step for the import page
        frameless = Route("https://a.example/x", resource_type="image")
        frameless.request.is_navigation_request = mock.Mock(side_effect=PlaywrightError("service worker"))
        with mock.patch("net.request", return_value=(200, [], b"ok")):
            recipe_import._awake(frameless, None, moved)
        self.assertEqual(frameless.did[0][1]["body"], b"ok")

    def test_every_request_is_checked(self):
        r = Route("data:image/png;base64,xx")
        recipe_import._awake(r)
        self.assertEqual(r.did, ["continue"])
        for name, r in (("font", Route("https://cdn.example/f.woff", resource_type="font")), ("home network", Route("http://192.168.1.1/")),
                        ("POST", Route("http://cdn.example/x", method="POST"))):
            with self.subTest(name):
                recipe_import._awake(r)
                self.assertEqual(r.did, ["abort"], r.request.url)
        with mock.patch("net.request", return_value=(302, [("Location", "http://localhost/")], b"")):
            r = Route("https://cdn.example/x")
            recipe_import._awake(r)
        self.assertEqual(r.did, ["abort"])                                   # a redirect to localhost is not followed
        for url in ("http://cdn.example/x", "https://cdn.example/x"):   # https too: limited, never unpacked (F6)
            with self.subTest(url), mock.patch("net.request", return_value=(200, [("Content-Length", "3"), ("X-A", "b"),
                                                                                  ("Content-Encoding", "identity")], b"abc")) as req:
                r = Route(url)
                recipe_import._awake(r)
            self.assertEqual(r.did[0][1]["headers"], {"x-a": "b"})
            self.assertEqual(r.did[0][1]["body"], b"abc")
            self.assertNotIn("X-Secret", req.call_args[0][1])
            self.assertEqual(req.call_args[0][1]["Cookie"], "session=1")        # the page's session goes along
            self.assertEqual(req.call_args[1]["max_bytes"], 20 * 1024 * 1024)
        with self.subTest("POST over https"):
            r = Route("https://cdn.example/x", method="POST")
            recipe_import._awake(r)
            self.assertEqual(r.did, ["abort"])
        with mock.patch("net.request", side_effect=OSError("connection refused")):
            r = Route("http://cdn.example/x", location="abort fails")
            recipe_import._awake(r)
        self.assertEqual(r.did, ["abort"])

    def test_answers_keep_cookies_and_are_unpacked_within_limits(self):
        import gzip
        import zlib
        page = b"<html>" + b"x" * 100 + b"</html>"
        raw = zlib.compressobj(wbits=-15)
        cases = [("gzip", gzip.compress(page)), ("deflate", zlib.compress(page)), ("x-gzip", gzip.compress(page)),
                 ("deflate", raw.compress(page) + raw.flush())]                  # the last without its zlib header
        for kind, body in cases:
            with self.subTest(kind), mock.patch("net.request", return_value=(200, [
                    ("Set-Cookie", "session=a"), ("set-cookie", "pref=b"), ("Vary", "x"), ("VARY", "y"),
                    ("Content-Encoding", kind)], body)):
                r = Route("https://cdn.example/x")
                recipe_import._awake(r)
            self.assertEqual(r.did[0][1]["body"], page)
            # names differing only in case are one field (Playwright lowercases them: the later would win)
            self.assertEqual(r.did[0][1]["headers"], {"set-cookie": "session=a\npref=b", "vary": "x, y"})
        for kind, body in (("br", b"x"), ("gzip", b"not gzip"), ("deflate", b"not deflate"),
                           ("gzip", gzip.compress(b"0" * (21 * 1024 * 1024)))):          # unknown, broken, a bomb
            with self.subTest(kind), mock.patch("net.request", return_value=(200, [("Content-Encoding", kind)], body)):
                r = Route("https://cdn.example/x")
                recipe_import._awake(r)
            self.assertEqual(r.did, ["abort"])

    def test_browser_requests_end_with_the_import(self):
        with mock.patch("net.request") as req:
            r = Route("https://cdn.example/x")
            recipe_import._awake(r, time.monotonic() - 1)
        self.assertEqual(r.did, ["abort"])
        req.assert_not_called()
        until = time.monotonic() + 5
        with mock.patch("net.request", return_value=(200, [], b"ok")) as req:
            recipe_import._awake(Route("https://cdn.example/x"), until)
        self.assertLessEqual(req.call_args[1]["timeout"], 5)
        self.assertEqual(req.call_args[1]["until"], until)

    def test_small_and_as_json(self):
        self.assertEqual(recipe_import._small('{"a": 1}'), {"a": 1})
        self.assertIsNone(recipe_import._small("{"))
        self.assertIsNone(recipe_import._small(None))
        self.assertIn("(a)", recipe_import._as_json("f", True))


class StepPictures(Base):
    def test_load_large_first_and_limits(self):
        def fetch(u, header=None, timeout=None, max_bytes=None, until=None):
            if u.endswith("bild.jpg"):
                raise OSError("404")
            return (b"x" * 2000, "image/jpeg", "")
        with mock.patch("net.fetch", side_effect=fetch) as f:
            res = recipe_import._step_images_load(None, ["https://a.example/bild-225x150.jpg", None], "https://a.example/")
        self.assertEqual([bool(x) for x in res], [True, False])
        self.assertEqual(f.call_args_list[0][0][0], "https://a.example/bild.jpg")
        with mock.patch("net.fetch", return_value=(b"x" * (9 * 1024 * 1024), "image/jpeg", "")):
            res = recipe_import._step_images_load(None, ["https://a.example/%d.jpg" % i for i in range(6)], "r")
        self.assertEqual(res[-1], None)

    def test_save_skips_tiny_and_broken(self):
        small = recipe_import.step_images_small([jpeg(), None, jpeg(50, 50), b"broken"])
        res = recipe_import.step_images_save(7, small)
        self.assertEqual([bool(x) for x in res], [True, False, False, False])
        self.assertTrue(os.path.exists(os.path.join(recipe_import.IMAGES, "7_s0.jpg")))

    def test_by_page(self):
        with mock.patch.object(recipe_import, "page_load", return_value={}):
            self.assertEqual(recipe_import.step_images_by_page("u", ["a", "b"]), [None, None])
        with mock.patch.object(recipe_import, "page_load", return_value={"page": {"ingredients": ["Teig:", "200 g Mehl"]}}):
            self.assertIsInstance(recipe_import.groups_by_page("u", ["200 g Mehl"]), list)


class SeparateProcess(Base):
    def popen(self, stdout, stderr=(), hang=False):
        p = mock.Mock(pid=4242)
        p.stdin = io.StringIO()
        p.stdin.close = lambda: None
        stderr_done = threading.Event()
        p.stalled = []

        def errors():
            yield from stderr
            stderr_done.set()

        class Out(io.StringIO):
            def read(self, *a):
                # like the real process: the progress lines come before the result
                if not stderr_done.wait(5):
                    p.stalled.append(True)          # this thread's error is only a crash to page_load: see separated
                    raise AssertionError("the progress lines were not read")
                return super().read(*a)
        p.stdout = Out(stdout)
        lines = errors()
        p.stderr = mock.Mock(readline=lambda _most: next(lines, ""))
        if hang:
            p.wait.side_effect = subprocess.TimeoutExpired("x", 300)
        return mock.patch("subprocess.Popen", return_value=p), p

    def separated(self, stdout, stderr=(), hang=False, **kw):
        patch, p = self.popen(stdout, stderr, hang)
        # the group is gone at once; never the real killpg: 4242 may be a process of this machine
        with patch, mock.patch.object(recipe_import, "separated", return_value=True), \
                mock.patch("os.killpg", side_effect=ProcessLookupError, create=True), \
                mock.patch("signal.SIGKILL", 9, create=True), \
                mock.patch.object(recipe_import, "report") as rep:
            try:
                return recipe_import.page_load("https://www.example.org/dal", **kw), rep, p
            finally:
                self.assertEqual(p.stalled, [], "the progress lines were not read")

    def test_result_progress_and_pictures(self):
        import base64
        ok = {"ok": {"recipe": None, "image": base64.b64encode(b"img").decode(), "step_images": [None, base64.b64encode(b"s").decode()]}}
        with mock.patch.object(recipe_import, "_BROWSER_INFO", []):
            r, rep, _p = self.separated(json.dumps(ok), ["#I sandbox=1\n", "##40 Lese\n", "##x\n", "Warnung\n"])
        self.assertEqual((r["image"], r["step_images"]), (b"img", [None, b"s"]))
        rep.assert_called_once_with(40, "Lese")

    def test_errors(self):
        self.assertRaises(recipe_import.Locked, self.separated, json.dumps({"locked": "bot"}))
        with mock.patch("builtins.print"):
            self.assertRaisesRegex(RuntimeError, "crash|abgestürzt", self.separated, "kaputt", ["Traceback\n"])
        self.assertRaisesRegex(RuntimeError, "weg", self.separated, json.dumps({"error": "weg"}))
        self.assertRaises(RuntimeError, self.separated, "", hang=True)

    def test_separated_only_as_root_with_pwuser(self):
        self.assertFalse(recipe_import.separated() and os.name != "posix")
        with mock.patch("os.name", "posix"), mock.patch("os.geteuid", create=True, return_value=0), \
                mock.patch.dict(os.environ, {"FOOODIE_BROWSER_DIRECT": ""}):
            pwd = types.ModuleType("pwd")
            pwd.getpwnam = lambda n: object()
            with mock.patch.dict(sys.modules, {"pwd": pwd}):
                self.assertTrue(recipe_import.separated())
            pwd.getpwnam = mock.Mock(side_effect=KeyError())
            with mock.patch.dict(sys.modules, {"pwd": pwd}):
                self.assertFalse(recipe_import.separated())

    def test_browser_run_script(self):
        def run(stdin, result=None, error=None):
            out = io.StringIO()
            load = mock.patch.object(recipe_import, "page_load_direct", return_value=result, side_effect=error)
            with load, fake_playwright(FakePage())[0], mock.patch("sys.stdin", io.StringIO(stdin)), mock.patch("sys.stdout", out), \
                    mock.patch("sys.stderr", io.StringIO()), mock.patch.object(recipe_import, "report"), \
                    mock.patch("signal.signal") as sig:     # neither the handler nor its report stays in this test process
                runpy.run_path(os.path.join(os.path.dirname(recipe_import.__file__), "browser_run.py"))
            # SIGTERM (the import took too long) ends it like an error: Playwright closes the browser on the way out
            self.assertEqual(sig.call_args[0][0], signal.SIGTERM)          # what the time limit sends
            self.assertRaises(SystemExit, sig.call_args[0][1], 15, None)
            return json.loads(out.getvalue())
        a = run(json.dumps({"url": "u", "language": "en"}), {"image": b"i", "step_images": [b"s", None]})
        self.assertEqual(a["ok"]["step_images"][1], None)
        self.assertIn("locked", run(json.dumps({"url": "u"}), error=recipe_import.Locked("bot")))
        self.assertIn("error", run("", error=RuntimeError("x")))


class Readers(Base):
    def test_import_recipe_from_page_data(self):
        s = {"recipe": None, "page": {"title": "Rösti", "ingredients": ["500 g Kartoffeln", "1 Ei", "Salz"],
                                      "steps": ["Reiben.", "Braten."]}, "title": "T", "text": "", "image": None}
        with mock.patch.object(recipe_import, "page_load", return_value=s):
            r = recipe_import.import_recipe("https://www.example.org/r")
        self.assertEqual((r["title"], r["source"]), ("Rösti", "https://www.example.org/r"))
        s = {"recipe": None, "page": {}, "title": "T", "text": "kurz", "image": None}
        with mock.patch.object(recipe_import, "page_load", return_value=s):
            self.assertRaises(RuntimeError, recipe_import.import_recipe, "https://www.example.org/r")

    def test_ai_reads_text(self):
        text = "Zutaten: 200 g Linsen, 1 Zwiebel, 400 ml Kokosmilch. Zubereitung: alles kochen. " * 4
        good = {"recipe_found": True, "title": "Dal", "ingredients": ["200 g Linsen", "1 Zwiebel"], "steps": ["Kochen."], "servings": "4"}
        with mock.patch("ai.question_json", return_value=(good, "ollama")):
            r, hint = recipe_import._off_source({"title": "Mein Dal"}, text, None)
        self.assertEqual((r["title"], r["servings"]), ("Mein Dal", 4))
        self.assertIn("Ollama", hint)
        with mock.patch("ai.question_json", return_value=({"recipe_found": False}, "x")):
            self.assertRaises(RuntimeError, recipe_import._off_source, None, text, None)
        with mock.patch("ai.question_json", return_value=(dict(good, ingredients=["3 Trüffel", "1 Hummer"]), "x")):
            self.assertRaises(RuntimeError, recipe_import._off_source, None, text, None)
        with mock.patch("ai.question_json", return_value=(dict(good, steps=[]), "x")):
            self.assertRaises(RuntimeError, recipe_import._off_source, None, text, None)
        long_text = "x" * 3000 + " Ingredients " + text
        with mock.patch("ai.question_json", return_value=(good, "o")) as q:
            recipe_import.off_text_with_ai(long_text)
        self.assertLess(len(q.call_args[0][0]), 9000 + len(recipe_import.AI_PROMPT) + 1)

    def test_short_pasted_text_says_why(self):
        with self.assertRaisesRegex(RuntimeError, "150"):      # read by the AI only: the reason, not just “too little”
            recipe_import.off_pasted("Salat\nZutaten:\n1 Gurke\nZubereitung:\nschneiden")

    def test_pasted_bookmarklet_with_pictures(self):
        data = dict(RECIPE, url="https://www.example.org/dal")
        with mock.patch.object(recipe_import, "image_load", return_value=jpeg()):
            r = recipe_import.off_pasted(json.dumps(data))
        self.assertEqual(r["source"], "https://www.example.org/dal")
        self.assertTrue(r["image"])
        self.assertTrue(r.get("step_images"))

    def test_image_load(self):
        with mock.patch("net.fetch", side_effect=OSError("unreachable")):
            self.assertIsNone(recipe_import.image_load("https://img.example/x.jpg"))
        with mock.patch("net.fetch", return_value=(b"", "", "")):
            self.assertIsNone(recipe_import.image_load("https://img.example/x.jpg"))

    def test_files_photo_pdf_and_image_model(self):
        photo = os.path.join(self.tmp, "foto.jpg")
        pathlib.Path(photo).write_bytes(jpeg())
        pdf = os.path.join(self.tmp, "r.pdf")
        pathlib.Path(pdf).write_bytes(b"%PDF-1.4")
        pages = os.path.join(self.tmp, "pages")
        os.makedirs(pages)
        page = os.path.join(pages, "s-1.png")
        pathlib.Path(page).write_bytes(jpeg())
        pdf_photo = os.path.join(self.tmp, "pdf_photo.png")
        pathlib.Path(pdf_photo).write_bytes(b"photo")
        ocr = "Dal\nZutaten\n200 g Linsen\n1 Zwiebel\n2ELÖl\nZubereitung: alles zusammen kochen und würzen. " * 3
        good = {"recipe_found": True, "title": "Dal", "ingredients": ["200 g Linsen", "1 Zwiebel", "2ELÖl"], "steps": ["Kochen."]}
        with mock.patch("read.ocr_image", return_value=ocr), mock.patch("read.pdf_text", return_value=(ocr, [page])), \
                mock.patch("read.pdf_image", return_value=pdf_photo), mock.patch("ai.question_json", return_value=(good, "o")):
            r = recipe_import.off_files([pdf, photo], "https://www.example.org/buch")
        self.assertIn("2 EL Öl", r["ingredients"])
        with open(photo, "rb") as f:
            self.assertEqual(r["image"], f.read())
        self.assertFalse(os.path.exists(pages) or os.path.exists(pdf_photo))
        # too little text: the image model reads the photo
        with mock.patch("read.ocr_image", return_value="unleserlich"), mock.patch("read.jpeg_b64", return_value="b64"), \
                mock.patch("ai.question_json", return_value=(good, "gemini")):
            r = recipe_import.off_files([photo])
        self.assertIn("Gemini", r["hint"])
        with mock.patch("read.ocr_image", return_value="x"), mock.patch("read.jpeg_b64", return_value="b64"), \
                mock.patch("ai.question_json", return_value=({"recipe_found": False}, "o")):
            self.assertRaises(RuntimeError, recipe_import.off_files, [photo])
        with mock.patch("read.ocr_image", return_value="x"), mock.patch("read.jpeg_b64", return_value="b64"), \
                mock.patch("ai.question_json", return_value=(dict(good, steps=[]), "o")):
            self.assertRaises(RuntimeError, recipe_import.off_files, [photo])
        with mock.patch("read.pdf_text", return_value=("x", [])), mock.patch("read.pdf_image", return_value=None):
            self.assertRaisesRegex(RuntimeError, "PDF", recipe_import.off_files, [pdf])


if __name__ == "__main__":
    unittest.main()
