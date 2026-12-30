# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Limits and checks of the services: AI servers, translations, the voice assistant, kitchen timers, the plan, the
card's links and saved plans, the image workflow."""
import contextlib
import datetime as dt
import http.client
import http.server
import io
import json
import os
import re
import socket
import threading
import time
import unittest
import urllib.error
import urllib.request
from unittest import mock

import ai
import announce
import api
import assist
import assist_sentences
import db
import ha
import i18n
import image_ai
import ingredients
import net
import plan
import providers
import recipe_import
import recipe_translate
import settings
import timers
import translation
from tests.test_card_snapshot import run as run_card
from tests.test_card_startup import NODE

P, SECOND = os.environ["FOOODIE_VOTERS"].split(",")[:2]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
RECIPE = {"title": "Soup", "ingredients": ["1 onion"], "steps": ["Cook."]}


def day_in(n):
    return (plan.today() + dt.timedelta(days=n)).isoformat()


class Answers(http.server.BaseHTTPRequestHandler):
    """A stand-in AI server: the path says how it behaves."""
    seen: list[tuple[str, str | None]] = []

    def do_GET(self):
        self.seen.append((self.path, self.headers.get("Authorization")))
        if self.path == "/away":
            self.send_response(302)
            self.send_header("Location", "http://localhost:%d/stolen" % self.server.server_port)      # another host name
            self.end_headers()
            return
        if self.path in ("/here", "/large"):
            self.send_response(302)
            self.send_header("Location", "/ok")
            self.send_header("Content-Length", "5000" if self.path == "/large" else "0")
            self.end_headers()
            return                              # /large: its body never comes, waiting for it would end in an error
        body = b"x" * 5000 if self.path in ("/big", "/broken") else b'{"a": 1}'
        self.send_response(500 if self.path == "/broken" else 200)
        self.send_header("Content-Length", str(100 if self.path in ("/drip", "/short") else len(body)))
        self.end_headers()
        if self.path == "/drip":
            with contextlib.suppress(OSError):
                for _n in range(100):
                    self.wfile.write(b"x")
                    self.wfile.flush()
                    time.sleep(0.1)
            return
        with contextlib.suppress(OSError):
            self.wfile.write(body)

    def log_message(self, *a):
        pass


class Services(unittest.TestCase):
    """Every answer of an AI server is limited in size and time, and a redirect takes no key away."""

    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Answers)
        cls.server.daemon_threads = True
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def ask(self, path, timeout=5, **kw):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.server.server_port, path), headers={"Authorization": "Bearer k"})
        return net.service(req, timeout, **kw)

    def test_a_normal_answer_and_a_redirect_on_the_same_server(self):
        self.assertEqual(self.ask("/ok"), b'{"a": 1}')
        self.assertEqual(self.ask("/here"), b'{"a": 1}')
        self.assertEqual(self.ask("/large", timeout=2), b'{"a": 1}')           # the body of a redirect is not read

    def test_too_large_or_cut_off(self):
        self.assertEqual(len(self.ask("/big")), 5000)
        with self.assertRaisesRegex(ValueError, "too large"):
            self.ask("/big", max_bytes=100)
        with self.assertRaises(http.client.HTTPException) as e:
            self.ask("/short")
        self.assertIsInstance(e.exception, http.client.IncompleteRead)

    def test_a_dripping_answer_ends(self):
        start = time.monotonic()
        with mock.patch.object(net, "SERVICE_DEADLINE", 0.1), self.assertRaisesRegex(TimeoutError, "too long"):
            self.ask("/drip")                                   # 0.5 s in all; each byte alone comes in time
        self.assertLess(time.monotonic() - start, 4)

    def test_a_stalled_tls_handshake_ends(self):
        s = socket.create_server(("127.0.0.1", 0))              # accepts and says nothing
        self.addCleanup(s.close)
        start = time.monotonic()
        # 0.3 s in all, 60 s for a single read
        with mock.patch.object(net, "SERVICE_DEADLINE", 0.005), self.assertRaisesRegex(TimeoutError, "too long"):
            net.service(urllib.request.Request("https://127.0.0.1:%d/" % s.getsockname()[1]), 60)
        self.assertLess(time.monotonic() - start, 30)           # far from both: a busy machine may take a while

    def test_the_sockets_own_limit_is_the_deadline_too(self):
        """It may end a hair before the watchdog: the message is the same."""
        def almost(*_a):
            time.sleep(0.25)                                    # of 0.3 s
            raise TimeoutError("timed out")
        with mock.patch.object(net, "SERVICE_DEADLINE", 0.005), mock.patch.object(net, "_look_up", almost), \
                self.assertRaisesRegex(TimeoutError, "too long"):
            net.service(urllib.request.Request("http://ai.example/"), 60)
        with mock.patch.object(net, "_look_up", side_effect=TimeoutError("timed out")), \
                self.assertRaisesRegex(urllib.error.URLError, "timed out"):          # long before it: as it was
            net.service(urllib.request.Request("http://ai.example/"), 60)

    def test_another_error_just_before_the_deadline_keeps_its_reason(self):
        clock, watchdog = mock.Mock(**{"monotonic.return_value": 0.0}), mock.Mock()

        def unknown(*_a):
            clock.monotonic.return_value = 29.95                # of 30 s
            raise socket.gaierror("unknown name")

        def cut(*_a):                                           # the watchdog came a moment early
            watchdog.call_args.args[1]()
            clock.monotonic.return_value = 29.95
            raise ConnectionResetError("reset")
        for look_up, error, said in ((unknown, urllib.error.URLError, "unknown name"), (cut, TimeoutError, "too long")):
            with self.subTest(said), mock.patch.object(net, "SERVICE_DEADLINE", 0.5), \
                    mock.patch.object(net, "time", clock), mock.patch.object(net.threading, "Timer", watchdog), \
                    mock.patch.object(net, "_look_up", look_up), self.assertRaisesRegex(error, said):
                clock.monotonic.return_value = 0.0
                net.service(urllib.request.Request("http://ai.example/"), 60)

    def test_an_error_answer_just_before_the_deadline_stays_one(self):
        clock = mock.Mock()
        for now, error, said in ((29.95, urllib.error.HTTPError, "slow down"),
                                 (30.0, TimeoutError, "too long")):               # its body was still being read
            def refused(*_a, now=now, **_kw):
                clock.monotonic.return_value = now              # of 30 s
                raise urllib.error.HTTPError("http://ai.example/", 429, "slow down", {}, io.BytesIO(b"later"))
            clock.monotonic.return_value = 0.0
            with self.subTest(said), mock.patch.object(net, "SERVICE_DEADLINE", 0.5), \
                    mock.patch.object(net, "time", clock), \
                    mock.patch.object(urllib.request.OpenerDirector, "open", refused), \
                    self.assertRaisesRegex(error, said):
                net.service(urllib.request.Request("http://ai.example/"), 60)

    def test_a_name_lookup_that_hangs_ends(self):
        go_on = threading.Event()
        self.addCleanup(go_on.set)
        start = time.monotonic()
        with mock.patch.object(net, "SERVICE_DEADLINE", 0.1), \
                mock.patch("socket.getaddrinfo", side_effect=lambda *a, **kw: [go_on.wait(20)][:0]), \
                self.assertRaises(OSError):
            net.service(urllib.request.Request("http://ai.example/"), 5)
        self.assertLess(time.monotonic() - start, 15)
        with mock.patch("socket.getaddrinfo", side_effect=socket.gaierror("unknown")), \
                self.assertRaisesRegex(urllib.error.URLError, "unknown"):
            net.service(urllib.request.Request("http://ai.example/"), 5)

    def test_a_name_lookup_of_a_page_that_hangs_ends(self):
        go_on = threading.Event()
        self.addCleanup(go_on.set)
        start = time.monotonic()
        with mock.patch("socket.getaddrinfo", side_effect=lambda *a, **kw: [go_on.wait(20)][:0]):
            with self.assertRaises(TimeoutError):                      # the import's own end: no word about the address
                net.request("https://slow.example/", until=time.monotonic() + 0.1)
            with mock.patch.object(net, "LOOKUP_WAIT", 0.1):
                net._silent.update(map(str, range(2001)))              # so many are not kept
                self.assertTrue(net.internal("https://slow.example/"))
        self.assertLess(time.monotonic() - start, 4)
        self.assertTrue(net.unanswered("https://slow.example/"))
        self.assertEqual(str(recipe_import._refused("https://slow.example/")), str(recipe_import.not_loaded()))
        self.assertNotEqual(str(recipe_import._refused("https://192.168.1.2/")), str(recipe_import.not_loaded()))
        self.assertEqual(net._silent, {"slow.example"})
        self.assertFalse(net.unanswered("http://[bad/"))
        for answer, said in ((socket.gaierror("unknown"), True), ([(2, 1, 6, "", ("192.168.1.2", 0))], False)):
            with self.subTest(said=said), mock.patch("socket.getaddrinfo", side_effect=[answer]):
                self.assertTrue(net.internal(f"https://named-{said}.example/"))       # nothing is fetched either way
                self.assertEqual(net.unanswered(f"https://named-{said}.example/"), said)
        net._silent.clear()                                            # too many names meanwhile
        self.assertTrue(net.internal("https://named-True.example/"))   # known from the last lookup, not asked again
        self.assertTrue(net.unanswered("https://named-true.example/"))
        self.assertNotIn("slow.example", net._cache)                   # the next try may get an answer

    def test_hanging_name_lookups_do_not_pile_up(self):
        go_on = threading.Event()
        self.addCleanup(go_on.set)
        asked = []

        def hang(*_a, **_kw):
            asked.append(1)
            go_on.wait(20)
            return []
        with mock.patch.object(net, "_lookups", threading.BoundedSemaphore(2)) as places, \
                mock.patch("socket.getaddrinfo", hang):
            for _n in range(4):
                with self.assertRaises(TimeoutError):
                    net._look_up("ai.example", 80, time.monotonic() + 0.1)
            self.assertEqual(len(asked), 2)
            self.assertEqual(net._look_up("192.0.2.1", 80, time.monotonic()), ["192.0.2.1"])      # needs no lookup
            go_on.set()
            self.assertTrue(places.acquire(timeout=5) and places.acquire(timeout=5))      # free again once they return

    def test_a_lookup_that_cannot_start_frees_its_place(self):
        with mock.patch.object(net, "_lookups", threading.BoundedSemaphore(1)) as places, \
                mock.patch.object(threading.Thread, "start", side_effect=RuntimeError("can't start new thread")):
            with self.assertRaises(RuntimeError):
                net._look_up("ai.example", 80, time.monotonic() + 5)
            self.assertTrue(places.acquire(blocking=False))

    def test_a_lookup_that_fails_in_any_way_says_so_at_once(self):
        """Not after the whole wait: an import on its way would hold up the end of Fooodie."""
        start = time.monotonic()
        self.enterContext(mock.patch.object(threading, "excepthook"))        # it is reported on its thread, too
        with mock.patch("socket.getaddrinfo", side_effect=ValueError("no lookups here")), \
                self.assertRaisesRegex(RuntimeError, "the name lookup failed"):
            net._look_up("ai.example", 80, start + 5)
        self.assertLess(time.monotonic() - start, 4)

    def test_only_http_and_https(self):
        for url in ("ftp://127.0.0.1/x", "file:///etc/hostname"):
            with self.assertRaisesRegex(ValueError, "only http"):
                net.service(urllib.request.Request(url), 5)

    def test_a_link_local_address_keeps_its_interface(self):
        found = [(0, 0, 0, "", a) for a in (("fe80::1", 80, 0, 2), ("fe80::1", 80, 0, 3), ("fe80::1", 80, 0, 2),
                                            ("2001:db8::1", 80, 0, 0), ("192.0.2.1", 80))]
        with mock.patch("socket.getaddrinfo", return_value=found):
            self.assertEqual(net._look_up("ai.lan", 80, time.monotonic() + 5),
                             ["fe80::1%2", "fe80::1%3", "2001:db8::1", "192.0.2.1"])

    def test_connecting_takes_no_longer_than_is_left(self):
        with mock.patch("socket.create_connection") as connect:
            net._open("192.0.2.1", 80, 5, time.monotonic() + 0.2)
            self.assertLessEqual(connect.call_args[0][1], 0.2)
            with self.assertRaises(TimeoutError):
                net._open("192.0.2.1", 80, 5, time.monotonic())

    def test_every_address_of_a_name_is_tried(self):
        # many addresses of a family that has no route here come first
        found = [(0, 0, 0, "", ("2001:db8::%d" % n, 0)) for n in range(4)] + [(0, 0, 0, "", ("127.0.0.1", 0))]

        def connect(address, *_a, **_kw):
            if ":" in address[0]:
                raise OSError("no route")
            s = socket.socket()
            s.connect(address)
            return s
        with mock.patch("socket.getaddrinfo", return_value=found), mock.patch("socket.create_connection", connect):
            answer = net.service(urllib.request.Request("http://ai.example:%d/ok" % self.server.server_port), 5)
        self.assertEqual(answer, b'{"a": 1}')

    def test_a_proxy_that_drips_its_answer_ends(self):
        s = socket.create_server(("127.0.0.1", 0))
        self.addCleanup(s.close)

        def drip():
            with contextlib.suppress(OSError):
                c = s.accept()[0]
                with c:
                    for _n in range(100):
                        c.sendall(b"H")
                        time.sleep(0.1)
        threading.Thread(target=drip, daemon=True).start()
        req = urllib.request.Request("https://ai.example/")
        req.set_proxy("127.0.0.1:%d" % s.getsockname()[1], "https")
        start = time.monotonic()
        with mock.patch.object(net, "SERVICE_DEADLINE", 0.1), self.assertRaisesRegex(TimeoutError, "too long"):
            net.service(req, 5)
        self.assertLess(time.monotonic() - start, 4)

    def test_the_key_never_follows_a_redirect_to_another_host(self):
        Answers.seen.clear()
        with self.assertRaises(urllib.error.HTTPError):
            self.ask("/away")
        self.assertEqual([p for p, _key in Answers.seen], ["/away"])

    def test_an_error_keeps_only_the_start_of_its_body(self):
        with self.assertRaises(urllib.error.HTTPError) as e:
            self.ask("/broken")
        self.assertTrue(e.exception.__context__.fp.isclosed())  # the rest is not left waiting on an open connection
        self.assertEqual((e.exception.code, len(e.exception.read())), (500, 2000))

    def test_all_ai_answers_go_through_it(self):
        base = "http://127.0.0.1:%d" % self.server.server_port
        with mock.patch.object(net, "service", return_value=b'{"models": [{"name": "m"}]}') as one:
            self.assertEqual(providers.models(base), ["m"])
            providers._post(base, {})
            ai._post(base, {})
            with mock.patch.dict(os.environ, {"OLLAMA_URL": base + "/"}):
                self.assertEqual(settings._ollama_models(), [["m", "m"]])         # the list in the settings
        self.assertEqual(one.call_count, 4)
        with mock.patch.object(net, "service", return_value=b'{"images": ["aGFsbG8="]}') as one, \
                mock.patch.dict(os.environ, {"IMAGE_SERVER": base, "IMAGE_SERVER_KIND": "a1111"}):
            image_ai._own_server("soup")
        one.assert_called_once()

    def test_a_socket_closed_already_does_not_stop_the_watchdog(self):
        class Gone(socket.socket):
            def shutdown(self, how):
                raise OSError("closed")

            def setsockopt(self, *a):
                pass

        def request(connection, *a, **kw):
            connection.connect()
            time.sleep(0.5)
        gone = Gone()
        self.addCleanup(gone.close)
        with mock.patch.object(net, "SERVICE_DEADLINE", 0.04), mock.patch("socket.create_connection", return_value=gone), \
                mock.patch.object(net.http.client.HTTPConnection, "request", request), \
                self.assertRaises(TimeoutError):
            net.service(urllib.request.Request("http://127.0.0.1/"), 5)

    def test_the_question_before_does_not_block_for_ever(self):
        self.assertGreaterEqual(ai.LOCK_WAIT, 600 + net.SERVICE_DEADLINE * 300)
        with ai._lock, mock.patch.object(ai, "LOCK_WAIT", 0.05), self.assertRaises(RuntimeError), ai.BusyLock():
            pass

    def test_the_home_assistant_token_stays_with_home_assistant(self):
        asked = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                asked.append((self.headers["Host"].split(":")[0], self.path, self.headers["Authorization"]))
                self.send_response(302 if self.path == "/moved" else 200)
                if self.path == "/moved":
                    self.send_header("Location", "http://localhost:%d/taken" % self.server.server_port)
                self.end_headers()
                self.wfile.write(b"jpg")

            def log_message(self, *_a):
                pass
        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        here = "http://127.0.0.1:%d" % server.server_port

        def picture(url):
            with mock.patch.object(ha, "URL", here + "/api"), mock.patch("ha.token", return_value="t"), \
                    mock.patch("ha.available", return_value=True), mock.patch.dict(os.environ, {"AI_IMAGE_ENTITY": "ai_task.x"}), \
                    mock.patch("ha.call", return_value={"service_response": {"url": url}}):
                return image_ai._about_ha("soup")
        self.assertEqual((picture("/own"), picture(here + "/named")), (b"jpg", b"jpg"))
        with self.assertRaises(ha.ERRORS):
            picture("/moved")
        self.assertEqual(asked, [("127.0.0.1", "/own", "Bearer t"), ("127.0.0.1", "/named", None), ("127.0.0.1", "/moved", "Bearer t")])


@unittest.skipUnless(NODE, "node not installed")
class Card(unittest.TestCase):
    def test_a_translation_cannot_change_the_bookmarklet(self):
        # only its two messages are texts to translate
        r = run_card(r"""
const inside = eval(require("fs").readFileSync(process.argv[2], "utf8")
  + "\n;({ mark: () => fooodieBookmark(), keys: Object.keys(FOOODIE_DE), say: (f) => { T = f; } });");
const plain = inside.mark();
inside.say((s) => "x');alert('own%22 \"\n" + s.length);
const evil = inside.mark();
new Function(decodeURIComponent(evil.slice("javascript:".length)));          // still one valid script
new Function(decodeURIComponent(plain.slice("javascript:".length)));
const strings = decodeURIComponent(evil).replace(/"(?:[^"\\]|\\.)*"/g, '""'), same = decodeURIComponent(plain).replace(/"(?:[^"\\]|\\.)*"/g, '""');
console.log(JSON.stringify({ same: strings === same, key: inside.keys.some((k) => k.startsWith("javascript:")) }));
""")
        self.assertEqual(r, {"same": True, "key": False})
        for code in ("es", "fr", "it", "nl"):
            self.assertFalse([k for k in translation.bundled(code) if k.startswith("javascript:")], code)

    def test_a_login_that_ended_takes_the_saved_plans_along(self):
        # Home Assistant empties localStorage on “Log out” only
        r = run_card(r"""
let told = null, listeners = 0;
const connection = { addEventListener: (name, f) => { if (name === "reconnect-error") { told = f; listeners++; } } };
const left = () => Object.keys(store).filter((k) => k.startsWith("fooodie")).sort();
localStorage.setItem("fooodie_snapshot:A:x:7", "1"); localStorage.setItem("fooodie_snapshot:B:x:7", "1"); localStorage.setItem("fooodie_other", "1");
fooodieLoginWatch(undefined); fooodieLoginWatch({}); fooodieLoginWatch(connection); fooodieLoginWatch(connection);
told(connection, 1); const lost = left();                         // only the connection is gone: the copy is for that
told(connection, 2);
console.log(JSON.stringify({ listeners, lost, after: left() }));
""")
        self.assertEqual(r, {"listeners": 1, "lost": ["fooodie_other", "fooodie_snapshot:A:x:7", "fooodie_snapshot:B:x:7"],
                             "after": ["fooodie_other"]})


class Keys(unittest.TestCase):
    def test_the_warning_stands_where_keys_are_explained(self):
        # the documentation says who can use the key of a rest_command
        for name in ("README.md", "README.de.md", "README.es.md", "README.fr.md", "README.it.md", "README.nl.md"):
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                text = f.read().replace("\n> ", " ")
            # and what such a key still shows
            self.assertRegex(text, r"/api/shopping/fill`\) [^:]*`\{\{ path \}\}` ?: ", name)
        with open(os.path.join(ROOT, "fooodie", "DOCS.md"), encoding="utf-8") as f:
            self.assertIn("A key in a `rest_command` is shared with everyone", f.read())


class Workflow(unittest.TestCase):
    def test_a_pull_request_builds_with_read_only_rights(self):
        # a pull request's job may only read
        with open(os.path.join(ROOT, ".github", "workflows", "images.yml"), encoding="utf-8") as f:
            text = f.read()
        jobs = dict(re.findall(r"^  (\w+):\n((?:    .*\n|\n|  #.*\n)+)", text[text.index("\njobs:"):], re.M))
        self.assertEqual(set(jobs), {"init", "build", "publish"})
        self.assertNotIn(": write", jobs["init"] + jobs["build"])
        self.assertIn('push: "false"', jobs["build"])
        self.assertIn("name: Build ${{ matrix.arch }} image", jobs["build"])             # the check's name on a pull request
        self.assertIn("if: github.event_name != 'pull_request' && github.ref == 'refs/heads/main'\n", jobs["publish"])


class Translations(unittest.TestCase):
    def test_placeholders_of_a_translation(self):
        # a width or flag is no plain placeholder
        same = translation._same_placeholders
        for en, tr in (("Not found: %s", "Nicht da: %s"), ("- %s (%.1f★, %d ratings)", "- %s (%.1f★, %d Noten)"),
                       ("%(a)s and %(b)d", "%(b)d und %(a)s"), ("UHT milk 3.5 %", "H-Milch 3,5 %"), ("%d %% done", "%d %% fertig")):
            self.assertTrue(same(en, tr), tr)
        for en, tr in (("Not found: %s", "%%s %999999999s"), ("Not found: %s", "%999999999s"), ("%d of %s", "%s von %d"),
                       ("Not found: %s", "%s 100 %"), ("Not found: %s", "%s %s"), ("%(a)s", "%(a)999s"), ("%.1f", "%.999999f")):
            self.assertFalse(same(en, tr), tr)

    def test_a_translation_adds_no_link_or_picture(self):
        # the texts also go into Home Assistant's notifications, which show Markdown
        for tr in ("[Klick](https://x.example)", "![](https://x.example/a.png)", "[a][b]", "[a]: x", "https://x.example", "www.x.example",
                   "javascript:x", "[a] (x)"):
            self.assertFalse(translation._usable("Shopping list", tr), tr)
            self.assertEqual(translation.verify("es", "Shopping list", tr), ["markup"])
        self.assertTrue(translation._usable("See https://a.example", "Siehe https://a.example"))
        self.assertIn("placeholder", translation.verify("es", "Not found: %s", "No está: %5s"))

    def test_every_shipped_text_stays_usable(self):
        for code in ("es", "fr", "it", "nl"):
            for en, tr in translation.bundled(code).items():
                self.assertTrue(translation._usable(en, tr), (code, en))

    def test_long_texts_are_checked_at_once(self):
        start = time.thread_time()
        for x in ("%", "]", "] ", "%(a", "%0", "% ", "!["):
            translation._usable("%s", x * 20000)
        self.assertLess(time.thread_time() - start, 2)


class RecipeTranslation(unittest.TestCase):
    """Each question to the AI may cost money."""

    def setUp(self):
        self.addCleanup(recipe_translate._count.update, dict(recipe_translate._count))
        recipe_translate._count.update(day="", n=0)

    def test_a_number_per_day_second_tries_included(self):
        asked = []
        wrong = dict(RECIPE, steps=[])
        with mock.patch.object(recipe_translate, "PER_DAY", 3):
            with self.assertRaises(recipe_translate.Error):
                recipe_translate.translate(RECIPE, "es", question=lambda p: asked.append(p) or wrong)          # asked twice
            with self.assertRaisesRegex(recipe_translate.Error, "3"):
                recipe_translate.translate(RECIPE, "es", question=lambda p: asked.append(p) or wrong)
            self.assertEqual(len(asked), 3)
            recipe_translate._count["day"] = "2026-01-01"                         # a new day
            recipe_translate.translate(RECIPE, "es", question=lambda p: {"title": "Sopa", "ingredients": ["1 cebolla"], "steps": ["Cocer."]})

    def test_a_question_no_ai_answered_does_not_count(self):
        def nobody(_prompt):
            raise recipe_translate.ai.NoAnswer("none reachable")

        def midnight(_prompt):
            recipe_translate._count.update(day="2026-01-01", n=5)
            nobody(_prompt)
        with mock.patch.object(recipe_translate, "PER_DAY", 1):
            for _ in range(3):
                with self.assertRaisesRegex(recipe_translate.Error, "none reachable"):
                    recipe_translate.translate(RECIPE, "es", question=nobody)
            self.assertEqual(recipe_translate._count["n"], 0)
            with self.assertRaises(recipe_translate.Error):
                recipe_translate.translate(RECIPE, "es", question=midnight)
        self.assertEqual(recipe_translate._count["n"], 5)               # the count of another day is not touched

    def test_a_huge_recipe_is_not_sent(self):
        with self.assertRaisesRegex(recipe_translate.Error, "30000"):
            recipe_translate.translate(dict(RECIPE, steps=["x" * 31000]), "es", question=lambda p: self.fail("asked"))


class Plan(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.rid = db.save_recipe(dict(RECIPE))

    def recipes(self, n):
        return [db.save_recipe(dict(RECIPE, title="Dish %d" % i)) for i in range(n)]

    def test_a_day_takes_a_limited_number_of_suggestions(self):
        ids = self.recipes(plan.SUGGESTIONS_MAX + 1)
        for r in ids[:-1]:
            plan.suggest(day_in(1), r, P)
        plan.suggest(day_in(1), ids[0], SECOND)                                   # one that is there: a vote, as before
        with self.assertRaisesRegex(plan.Error, str(plan.SUGGESTIONS_MAX)):
            plan.suggest(day_in(1), ids[-1], P)
        plan.suggest(day_in(2), ids[-1], P)
        with self.assertRaisesRegex(plan.Error, str(plan.SUGGESTIONS_MAX)):
            plan.ai_plan(P, day_in(1), 1, do_search=False, replace=[day_in(1)])
        made = plan.ai_plan(P, day_in(1), 3, do_search=False, replace=[day_in(1)])  # the full day is left out, the free one is filled
        said = [h for h in made["hints"] if h["days"] == [day_in(1)]]               # … and that is said
        self.assertIn(str(plan.SUGGESTIONS_MAX), said[0]["text"])
        self.assertEqual(db.one("SELECT COUNT(*) n FROM suggestions WHERE date=?", day_in(1))["n"], plan.SUGGESTIONS_MAX)
        self.assertTrue(db.one("SELECT 1 FROM suggestions WHERE date=?", day_in(3)))

    def test_a_day_filled_while_the_ai_plans_stays_as_it_is(self):
        ids = self.recipes(3)
        real = plan.suggest

        def others_first(date, chosen, *a, **kw):
            if date == day_in(1):
                for r in [x for x in ids if x != chosen][:2]:
                    db.run("INSERT INTO suggestions (date, recipe_id, author, ts, source) VALUES (?,?,?,0,'manual')",
                           date, r, P)
            return real(date, chosen, *a, **kw)
        for days in (2, 1):
            db.run("DELETE FROM suggestions")
            plans = db.one("SELECT COUNT(*) n FROM plans")["n"]
            with mock.patch.object(plan, "SUGGESTIONS_MAX", 2), mock.patch.object(plan, "suggest", others_first):
                made = plan.ai_plan(P, day_in(1), days, do_search=False)
            self.assertIn([day_in(1)], [h["days"] for h in made["hints"]])
            self.assertEqual(db.one("SELECT COUNT(*) n FROM suggestions WHERE date=?", day_in(1))["n"], 2)
            self.assertEqual([t["date"] for t in made["days"]], [day_in(2)][:days - 1])
            self.assertEqual(db.one("SELECT COUNT(*) n FROM plans")["n"] - plans, days - 1)     # no plan without a day

    def test_a_full_day_is_said_when_nothing_is_planned_either(self):
        side = db.save_recipe({"title": "Bratkartoffeln", "ingredients": ["500 g Kartoffeln"], "steps": ["Braten."]})
        db.run("UPDATE recipes SET kind='side' WHERE id=?", side)
        plan.suggest(day_in(2), self.rid, P)                                       # the only dish is there already
        for r in (self.rid, side):
            plan.suggest(day_in(1), r, P)
        with mock.patch.object(plan, "SUGGESTIONS_MAX", 2):
            made = plan.ai_plan(P, day_in(1), 2, do_search=False, replace=[day_in(1), day_in(2)])
        self.assertEqual((made["id"], [h["days"] for h in made["hints"]]), (None, [[day_in(1)], [day_in(2)]]))

    def test_allergies_are_checked_once_per_recipe(self):
        # the same dish on many days
        import preferences
        for n in range(5):
            plan.suggest(day_in(n), self.rid, P)
        entries = [{"who": P, "kind": "allergy", "value": "onion"}]
        with mock.patch.object(plan, "allergy_entries", return_value=entries), \
                mock.patch.object(preferences, "hits", return_value={"allergy": [P], "dislike": []}) as hits:
            shown = plan.overview(day_in(0), 5)
        hits.assert_called_once()
        self.assertEqual([v["fits_not"] for t in shown["days"] for v in t["suggestions"]], [True] * 5)

    def test_the_ai_plan_classifies_a_planned_dish_once(self):
        # a planned side dish or activity was classified again at every step of the search
        side = db.save_recipe({"title": "Bratkartoffeln", "ingredients": ["500 g Kartoffeln"], "steps": ["Braten."], "kind": "side"})
        db.run("UPDATE recipes SET kind='side' WHERE id=?", side)
        monday = 7 - plan.today().weekday()
        for i in range(20):
            db.save_recipe({"title": "Dish %d" % i, "ingredients": ["500 g Rindfleisch"], "steps": ["Braten."]})
        db.run("UPDATE suggestions SET fixed=? WHERE id=?", P, plan.suggest(day_in(monday + 1), side, P))
        old = settings.value
        with mock.patch.object(settings, "value", side_effect=lambda k: 1 if k == "max_meat_days" else old(k)), \
                mock.patch.object(plan, "classification", wraps=plan.classification) as one:      # only meat: every try fails
            plan.ai_plan(P, day_in(monday), 7, do_search=False)
        asked = [c.args[0]["id"] for c in one.call_args_list]
        self.assertLessEqual(max(map(asked.count, asked)), 5)                      # the activities of the week, too: once per try before

    def test_two_ai_plans_at_a_time(self):
        me = api.Caller(sidebar_who=P, sidebar_id="a", admin=True)
        day = {"date": plan.today().isoformat()}
        with mock.patch.object(api, "FILL_WAIT", 0.01), mock.patch.object(plan, "ai_plan", return_value={"ok": True}) as made, \
                mock.patch.object(plan, "ai_day", return_value={"ok": True}) as one:
            for path, body in (("/plan/ai", {}), ("/plan/ai_day", day)):
                for holders in ((P,), ("x", "y")):                                # one at a time for a person, two in all
                    for who in holders:
                        self.assertTrue(api._AI_PLANS.acquire(who))
                    self.assertEqual(api.handle(me, "POST", path, {}, body)[0], 503)
                    for who in holders:
                        api._AI_PLANS.release(who)
            made.assert_not_called()
            one.assert_not_called()
            api._AI_PLANS.acquire("x")                                            # someone else's: no reason to wait
            for path, body in (("/plan/ai", {}), ("/plan/ai_day", day)):
                self.assertEqual(api.handle(me, "POST", path, {}, body)[0], 200)
            api._AI_PLANS.release("x")

    def test_a_plan_is_fixed_as_one(self):
        # a day exchanged between two steps lost its mark
        ids = self.recipes(3)
        with mock.patch.object(plan, "is_admin", return_value=True), mock.patch.object(plan, "check_admin"):
            made = plan.ai_plan(P, day_in(1), 3, do_search=False)
            pid = db.one("SELECT id FROM plans ORDER BY id DESC")["id"]
            real, held = db.transaction, []

            @contextlib.contextmanager
            def once():
                held.append(1)
                with real():
                    yield
            with mock.patch.object(db, "transaction", once):
                plan.for_all_approve(pid, P)
            self.assertTrue(held)
            self.assertTrue(made and ids)
            self.assertEqual(db.one("SELECT COUNT(*) n FROM suggestions WHERE fixed=?", P)["n"], 3)
            with self.assertRaises(plan.Error):
                plan.for_all_approve(99999, P)

    def test_approving_for_everyone_waits_for_the_plan_lock(self):
        # never while days change places
        held = []

        @contextlib.contextmanager
        def lock():
            held.append(True)
            yield
            held.append(False)
        me = api.Caller(sidebar_who=P, sidebar_id="a", admin=True)
        with mock.patch.object(api, "_plan_lock", lock), \
                mock.patch.object(plan, "for_all_approve", side_effect=lambda pid, who: {"held": list(held)}):
            code, r = api.handle(me, "POST", "/plan/for_all", {}, {"plan_id": 1})
        self.assertEqual((code, r["held"], held), (200, [True], [True, False]))

    def test_a_fixed_day_moves_only_for_an_admin(self):
        vid = plan.suggest(day_in(1), self.rid, P)
        db.run("UPDATE suggestions SET fixed=? WHERE id=?", P, vid)
        with mock.patch.object(plan, "is_admin", return_value=False), self.assertRaises(plan.Error):
            plan.move(day_in(1), day_in(2), SECOND)
        self.assertEqual(db.one("SELECT date FROM suggestions WHERE id=?", vid)["date"], day_in(1))


class Access(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_status_without_access_tells_nothing(self):
        db.save_recipe(dict(RECIPE))
        guest = api.Caller(sidebar_who="Nobody Known", sidebar_id="n", admin=False)
        with mock.patch.dict(os.environ, {"FOOODIE_ONLY_LISTED_USERS": "true"}), \
                mock.patch.dict(api._round, {"active": True, "who": P, "start": day_in(0)}):
            code, r = api.handle(guest, "GET", "/status", {}, {})
            mine = api.handle(api.Caller(sidebar_who=P, sidebar_id="a", admin=False), "GET", "/status", {}, {})[1]
        self.assertEqual((code, r["access"]), (200, "none"))
        self.assertNotIn(P, json.dumps(r))
        self.assertEqual((r["voters"], r["recipes"], r["round"]), ([], 0, {"active": False, "who": None}))
        self.assertEqual(set(r), set(mine))
        self.assertIn(P, mine["voters"])
        self.assertEqual(mine["recipes"], 1)

    def test_the_placeholder_of_an_activity_belongs_to_the_admins(self):
        rid = db.save_recipe(dict(RECIPE))
        db.run("UPDATE recipes SET status='activity' WHERE id=?", rid)
        guest = api.Caller(sidebar_who=P, sidebar_id="a", admin=False)
        code, r = api.handle(guest, "POST", "/recipe/%d/edit" % rid, {}, {"title": "Mine"})
        self.assertEqual(code, 400)
        self.assertIn("Home", r["error"])
        self.assertEqual(db.recipe(rid)["title"], "Soup")
        self.assertEqual(api.handle(guest, "POST", "/recipes/classification", {}, {"id": rid, "kind": "main"})[0], 400)
        self.assertIsNone(db.one("SELECT classification FROM recipes WHERE id=?", rid)["classification"])
        admin = api.Caller(sidebar_who=P, sidebar_id="a", admin=True)
        self.assertEqual(api.handle(admin, "POST", "/recipe/%d/edit" % rid, {}, {"title": "Leftovers"})[0], 200)


class Voice(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.rid = db.save_recipe(dict(RECIPE, steps=["One.", "Two.", "Three."]))
        assist._cook.clear()
        self.addCleanup(assist._cook.clear)
        self.addCleanup(i18n.apply, None)
        view = mock.patch.dict(os.environ, {"FOOODIE_READ_ONLY": "Guest"})
        view.start()
        self.addCleanup(view.stop)

    def cook(self, device, who):
        return assist.cook(device, "Soup", None, "en", who)

    def session(self, who, ts=None):
        return {"recipe_id": self.rid, "step": 0, "ts": ts or time.time(), "who": who}

    def test_a_viewer_moves_only_their_own_session(self):
        # the session of the household's speaker
        assist._cook["kitchen", None] = self.session(None)
        assist._cook["guest", "Guest"] = self.session("Guest")
        self.assertEqual([k for k, _v in assist._voice_sessions(self.rid, "Guest", False)], [("guest", "Guest")])
        self.assertEqual([k for k, _v in assist._voice_sessions(self.rid, P, True)], [("kitchen", None)])
        self.assertEqual([k for k, _v in assist._voice_sessions(self.rid, None, True)], [("kitchen", None)])

    def say(self, intent, who=None):
        speaker = ("read", who) if who == "Guest" else ("person", who) if who else ("household", None)
        return assist.answer({"intent": intent, "device": "kitchen", "language": "en"}, lambda date: {}, speaker=speaker)["answer"]

    def test_the_speaker_keeps_up_with_a_viewers_page(self):
        # the kitchen speaker cooks, a view-only tablet shows the same recipe: its page leads, the speaker's session follows
        self.cook("kitchen", None)
        assist._cook["bath", None] = self.session(None)
        assist._cook["sam", SECOND] = self.session(SECOND)
        assist.ui_cooking("Guest", {"action": "open", "recipe_id": self.rid, "step": 0})
        self.assertIn("Step 2 of 3", self.say("next"))
        self.assertEqual({k: v["step"] for k, v in assist._cook.items()},
                         {("kitchen", None): 1, ("bath", None): 1, ("sam", SECOND): 0, "ui:Guest": 1})
        assist.ui_cooking("Guest", {"action": "close", "recipe_id": self.rid, "step": 1})
        self.assertIn("Step 3 of 3", self.say("next"))
        assist.ui_cooking("Guest", {"action": "open", "recipe_id": self.rid, "step": 0})
        self.assertEqual(assist._cook["kitchen", None]["step"], 2)      # the tablet's own taps move no speaker
        self.assertIn("Step 2 of 3", self.say("next"))
        self.assertIn("Step 3 of 3", self.say("next"))
        self.assertIn("last step", self.say("next"))                                # all of them are done
        self.assertEqual(list(assist._cook), [("sam", SECOND)])

    def test_the_end_said_to_the_speaker_ends_a_viewers_page(self):
        self.cook("kitchen", None)
        assist._cook["bath", None] = self.session(None)
        assist.ui_cooking("Guest", {"action": "open", "recipe_id": self.rid, "step": 1})
        self.assertIn("Enjoy", self.say("end"))
        self.assertEqual(assist._cook, {})

    def test_a_viewers_voice_leaves_the_households_sessions(self):
        self.cook("kitchen", None)
        assist.ui_cooking("Guest", {"action": "open", "recipe_id": self.rid, "step": 0})
        for intent in ("next", "end"):
            self.say(intent, "Guest")
        self.assertEqual({k: v["step"] for k, v in assist._cook.items()}, {("kitchen", None): 0})

    def test_a_session_past_its_hours_is_not_woken_up(self):
        old = time.time() - assist.COOK_APPLIES - 60
        self.cook("kitchen", None)
        assist._cook["bath", None] = self.session(None, old)
        assist.ui_cooking(P, {"action": "open", "recipe_id": self.rid, "step": 0})
        self.say("next")
        self.assertEqual((assist._cook["bath", None]["ts"], assist._cook["bath", None]["step"]), (old, 0))
        assist._cook["ui:" + P]["ts"] = assist._cook["kitchen", None]["ts"] = old
        self.assertIn("Nothing is being cooked", self.say("next"))

    def test_the_device_comes_from_the_run_and_is_no_page(self):
        run = {"user_id": None, "intent": "cook", "slots": {"dish": "Soup"}, "device": "ui:" + P}
        with mock.patch("ha_users.run", return_value=run):
            assist.answer({"intent": "cook", "dish": "Soup", "device": "another", "language": "en"}, lambda date: {})
        self.assertEqual(list(assist._cook), [("ui:" + P, None)])

    def test_sentences_from_the_ai(self):
        check = assist_sentences.check_sentence
        for bad, why in (("[a] {dish}", "no word"), ("{dish}", "no word"), ("(a|[b]) {dish}", "no word"), ("(|a) {dish}", "no word"),
                         ("cook {dish};now", "syntax"), ("cook <rule>", "syntax"), ("[a]" * 13 + " cook", "groups")):
            self.assertIn(why, check(bad), bad)
        for good in ("cook {dish}", "(cook|make) {dish}", "[please] cook {dish}", "¿qué hay de comer {day}?", "आज क्या है"):
            self.assertEqual(check(good), [], good)
        start = time.thread_time()
        check("(" * 100 + ")" * 100)
        check("[(" * 60)
        self.assertLess(time.thread_time() - start, 1)

    def test_the_punctuation_of_other_languages_is_taken_off(self):
        # a stored sentence with it was left out, and with it the whole command
        plain, check = assist_sentences.plain, assist_sentences.check_sentence
        for given, wanted in (("ماذا نأكل {day}؟", "ماذا نأكل {day}"), ("{day}、何を食べる？", "{day} 何を食べる"), ("今天吃什么。", "今天吃什么"),
                              ("आज क्या है।", "आज क्या है"), ("wat eten/koken we {day}", "wat eten koken we {day}")):
            self.assertIn("syntax", check(given))
            self.assertEqual(plain(given), wanted)
            self.assertEqual(check(plain(given)), [], given)
        for bad in ("cook {dish};now", "cook <rule>", "cook {list:dish}", "。{dish}？"):       # never made valid by it
            self.assertTrue(check(plain(bad)), bad)
        for language in assist_sentences.SENTENCES.values():
            for x in (x for items in language.values() for x in items):
                self.assertEqual(plain(x), x)
        with mock.patch.object(assist, "sentences", return_value={"meal": ["ماذا نأكل {day}؟", 7]}):      # stored
            self.assertEqual(assist.triggers(["ar"]), {"meal": ["ماذا نأكل {day}"]})
        for stored, lacks in (({}, True), ({"meal": ["[was] {day}"]}, True), ({"meal": ["was essen wir {day}", "{day}"]}, False),
                              ({"meal": ["was essen wir {day}"], "cook": []}, False)):
            with mock.patch.object(assist, "sentences", return_value=stored):                       # asked for anew
                self.assertEqual(assist._lacks("pl"), lacks, stored)
        with mock.patch.object(assist_sentences, "INTENTS", ["meal"]):                              # fresh from the AI
            self.assertEqual(assist._sentences({"sentences": {"meal": ["ماذا نأكل {day}؟"]}, "days": assist_sentences.DAYS["en"]}),
                             {"meal": ["ماذا نأكل {day}"]})

    def test_the_slots_of_one_template(self):
        # “{dish}” and “{day}” from two templates of an intent do not make a sentence of their own
        with mock.patch.object(assist_sentences, "INTENTS", ["meal"]), \
                mock.patch.dict(assist_sentences.SENTENCES["en"], {"meal": ["what is on {day}", "is there {dish}"]}):
            good = assist._sentences({"sentences": {"meal": ["was gibt es {day}", "gibt es {dish}", "gibt es {dish} am {day}"]},
                                      "days": assist_sentences.DAYS["de"]})
        self.assertEqual(good["meal"], ["was gibt es {day}", "gibt es {dish}"])


class Timers(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.addCleanup(announce._waiting.clear)
        announce._waiting.clear()

    def test_started_and_stopped_in_a_loop(self):
        now = time.time()
        with mock.patch.object(timers, "MAX_PER_MINUTE", 3):
            for _n in range(3):
                timers.start(P, 60)
                db.run("UPDATE timers SET stopped=?", now)
            with self.assertRaises(plan.Error):
                timers.start(P, 60)
            timers.start(SECOND, 60)                                              # everyone else still can
            db.run("UPDATE timers SET created=created-61")
            timers.start(P, 60)

    def test_a_speaker_has_a_short_queue_and_skips_what_was_answered(self):
        # only a few announcements wait for a speaker
        waiting, spoken, failed = [], [], []

        class Later:
            def __init__(self, f):
                waiting.append(f)

            def result(self, timeout):
                pass
        with mock.patch.object(announce, "jobs", return_value=[("media_player.kitchen", lambda: spoken.append(1))]), \
                mock.patch.object(announce, "reachable", return_value=True), mock.patch("builtins.print"), \
                mock.patch.object(timers, "answered", side_effect=lambda tid: tid == 1):
            for i in range(announce.WAITING_AT_MOST + 2):
                announce.rung({"id": i}, start=Later, failed=failed, wait=0)
            self.assertEqual(len(waiting), announce.WAITING_AT_MOST)
            self.assertIn("media_player.kitchen", failed)
            for f in waiting:
                f()
            self.assertEqual(len(spoken), announce.WAITING_AT_MOST - 1)            # number 1 was answered meanwhile
            announce.rung({"id": 50}, start=Later, wait=0)                         # the queue is free again
            self.assertEqual(len(waiting), announce.WAITING_AT_MOST + 1)
            for _n in range(announce.WAITING_AT_MOST):                             # full, and nobody asks what failed
                announce.rung({"id": 60}, start=Later, wait=0)

    def test_a_job_that_cannot_be_started_keeps_no_place(self):
        spoken, kept, failed = [], [], []

        def none_to_be_had(f):
            kept.append(f)                                                         # the pool has it already when the thread fails
            raise RuntimeError("can't start new thread")
        both = [("media_player.kitchen", lambda: spoken.append(1)), (P, lambda: spoken.append(2))]
        with mock.patch.object(announce, "jobs", return_value=both), mock.patch.object(announce, "reachable", return_value=True), \
                mock.patch.object(timers, "answered", return_value=False), mock.patch("traceback.print_exc"):
            for i in range(announce.WAITING_AT_MOST + 2):
                announce.rung({"id": i}, start=none_to_be_had)
            self.assertEqual(announce.rung({"id": 90}, start=none_to_be_had, failed=failed, wait=0), [])
            self.assertEqual(failed, ["media_player.kitchen", P])                  # the second one was tried, too
            for f in kept:
                f()
            self.assertEqual((spoken, set(announce._waiting.values())), ([], {0}))
            self.assertEqual(announce.rung({"id": 91}, start=lambda f: f()), ["media_player.kitchen", P])
            self.assertEqual(spoken, [1, 2])

            def one_had_it_already(f):                                             # a worker that was just free
                f()
                raise RuntimeError("can't start new thread")
            failed = []
            self.assertEqual(announce.rung({"id": 92}, start=one_had_it_already, failed=failed, wait=0), ["media_player.kitchen", P])
            self.assertEqual((spoken, failed, set(announce._waiting.values())), ([1, 2, 1, 2], [], {0}))

    def test_answered(self):
        tid = timers.start(P, 60)
        tid = tid["id"] if isinstance(tid, dict) else tid
        self.assertFalse(timers.answered(tid))
        db.run("UPDATE timers SET stopped=1 WHERE id=?", tid)
        self.assertTrue(timers.answered(tid))
        self.assertFalse(timers.answered(None))
        with mock.patch.object(timers, "answered", side_effect=OSError("locked")), mock.patch("builtins.print"), \
                mock.patch("traceback.print_exc"):
            self.assertFalse(announce._answered({"id": tid}))

    def test_the_push_of_a_viewers_timer_never_carries_their_text(self):
        # the timer of a view-only kitchen tablet still rings on the phones – the words are Fooodie's own
        rid = db.save_recipe(dict(RECIPE))
        values = {"timer_announce": True, "timer_speakers": ["media_player.kitchen=50"], "timer_script": "", "timer_push": [P + "=80"], "timer_tts": "tts.x"}
        sent = []
        with mock.patch.dict(os.environ, {"FOOODIE_READ_ONLY": "Tablet"}), mock.patch("ha.available", return_value=True), \
                mock.patch("api.phones", return_value={P: ["phone"], SECOND: ["other"]}), \
                mock.patch("ha.call_service", side_effect=lambda d, s, data: sent.append(data)), \
                mock.patch.object(settings, "value", side_effect=lambda k: values.get(k)):
            def pushed(**t):
                sent.clear()
                for name, job in announce.jobs(dict({"id": 1, "label": "Call 0900 now"}, **t)):
                    if not name.startswith("media_player."):
                        job()
                self.assertTrue(sent)
                self.assertTrue(all(x["data"]["push"]["sound"]["critical"] == 1 for x in sent))
                return [x["message"] for x in sent]
            neutral = announce.text({})
            self.assertEqual(pushed(who="Tablet"), [neutral])
            self.assertEqual(pushed(who="Tablet", remind=[SECOND]), [neutral] * 2)
            self.assertEqual(pushed(who="Tablet", recipe_id=rid, step=0), [announce.text({"label": "Soup"})])
            self.assertEqual(pushed(who="Tablet", recipe_id=rid, step=7), [neutral])       # no such step
            long = " ".join("Die Zwiebeln schälen, fein würfeln und in der Pfanne %d Minuten braten." % n for n in range(3, 12))
            split = db.save_recipe({"title": "Lasagne", "ingredients": ["2 Zwiebeln"], "steps": [long]})
            shown = len(ingredients.view_steps([long]))
            self.assertGreater(shown, 1)                                                   # the card counts the steps it shows
            self.assertEqual(pushed(who="Tablet", recipe_id=split, step=shown - 1), [announce.text({"label": "Lasagne"})])
            self.assertEqual(pushed(who="Tablet", recipe_id=rid), [neutral])
            self.assertEqual(pushed(who="Tablet", recipe_id=rid + 99, step=0), [neutral])
            self.assertEqual(pushed(who=P), [announce.text({"label": "Call 0900 now"})])    # who may plan: as before
            self.assertEqual(pushed(), [announce.text({"label": "Call 0900 now"})])         # “Try” in the settings


if __name__ == "__main__":
    unittest.main()
