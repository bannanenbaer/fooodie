# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan 2: network guard (redirects, rebinding, CGNAT), identity when changing, limits for amounts, dates, lists."""
import os
import shutil
import socket
import tempfile
import threading
import time
import unittest
from unittest import mock

import db as db
import net
import pantry
import plan
import recipe_import
import server


def no_lists():
    """No interface lists to read (as on Windows; on Linux the real ones would answer)."""
    missing = os.path.join(tempfile.gettempdir(), "no-such-list")
    return mock.patch.multiple(net, IF_INET6=missing, FIB_TRIE=missing)


def reset_own():
    """Nothing known about the machine itself, and no lookup of it still running (it runs on its own thread)."""
    for job in (net._own_job, net._own_naming):
        if job is not None:
            job.join(5)
    net._own, net._own_at = set(), 0.0


class NetGuard(unittest.TestCase):
    def test_internal_targets(self):
        for u in ("http://100.64.1.2/x", "http://10.0.0.1/", "http://[::1]/", "file:///etc/passwd", "http://foo.localhost/",
                  "http://homeassistant:8123/", "http://169.254.169.254/latest", "http://[::ffff:192.168.1.1]/"):
            with self.subTest(u):
                self.assertTrue(net.internal(u), u)

    def test_tunnels_into_the_home_network_are_internal(self):
        own = mock.patch.object(net, "_own_addresses", return_value={"203.0.113.9"})   # only the tunnel rules here
        own.start()
        self.addCleanup(own.stop)
        for a in ("64:ff9b::a00:1", "64:ff9b::c0a8:101", "2002:c0a8:101::1", "2002:808:808::1", "fec0::1", "::a00:1", "::8.8.8.8"):
            with self.subTest(a):
                self.assertTrue(net._ip_internal(a), a)              # F20: NAT64, 6to4, site-local, IPv4-compatible
        for a in ("64:ff9b::808:808", "8.8.8.8", "2a00:1450:4001::1"):
            with self.subTest(a):
                self.assertFalse(net._ip_internal(a), a)             # the public address inside stays public

    def test_this_machines_own_addresses_are_internal(self):
        reset_own()
        self.addCleanup(reset_own)
        with mock.patch("socket.gethostbyname_ex", return_value=("app", [], ["93.184.215.14", "172.30.33.5"])), \
                no_lists():                                             # without the lists the name completes the lookup
            self.assertTrue(net._ip_internal("93.184.215.14"))
            self.assertTrue(net._ip_internal("::ffff:93.184.215.14"))
        self.assertFalse(net._ip_internal("8.8.4.4"))
        reset_own()

        class Probe:
            def __init__(self, family, kind):
                self.family = family

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def connect(self, to):
                pass

            def getsockname(self):
                return ("2a00:1450:4001::77%3", 0, 0, 0) if self.family == socket.AF_INET6 else ("172.30.33.5", 0)
        with mock.patch("socket.gethostbyname_ex", side_effect=OSError("no name")), mock.patch("socket.socket", Probe), \
                no_lists():
            self.assertFalse(net._ip_internal("8.8.4.4"))             # unknown own name: the outgoing address counts
            self.assertTrue(net._ip_internal("2a00:1450:4001::77"))     # this machine's global IPv6 address too
        reset_own()
        with mock.patch("socket.gethostbyname_ex", side_effect=OSError("no name")), \
                mock.patch("socket.socket", side_effect=OSError("no network")), \
                no_lists():
            self.assertTrue(net._ip_internal("93.184.215.14"))          # nothing known about itself: refuse
        with mock.patch("socket.gethostbyname_ex", return_value=("app", [], ["93.184.215.14"])), no_lists():
            self.assertTrue(net._ip_internal("93.184.215.14"))          # asked again after the failure
            self.assertFalse(net._ip_internal("8.8.4.4"))
        self.assertTrue(net._ip_internal("::"))                        # unspecified: internal without the lookup

    def test_every_ipv6_address_of_the_interfaces_is_own(self):
        reset_own()
        self.addCleanup(reset_own)
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        listing = os.path.join(folder, "if_inet6")
        with open(listing, "w", encoding="ascii") as f:
            f.write("2a001450400100000000000000000099 02 40 00 00 eth0\n"
                    "2002080808080000000000000000000a 03 40 00 00 tun6to4\n"
                    "\n"
                    "zz 04 40 00 00 broken\n")
        with mock.patch.object(net, "IF_INET6", listing), \
                mock.patch("socket.gethostbyname_ex", return_value=("app", [], ["172.30.33.5"])):
            self.assertTrue(net._ip_internal("2a00:1450:4001::99"))     # a second global address, not the outgoing one
            self.assertTrue(net._ip_internal("2002:808:808::a"))        # own 6to4 address: checked before unwrapping
            self.assertTrue(net._ip_internal("2002:808:808::1"))        # 6to4 at all: the relay decides where it goes
            self.assertFalse(net._ip_internal("8.8.4.4"))

    def test_own_addresses_are_looked_up_again_after_a_while(self):
        reset_own()
        self.addCleanup(reset_own)
        # a busy machine (tests in parallel) must not run out of the 2-second wait: the lookups here answer at once anyway
        wait = mock.patch.object(net, "OWN_WAIT", 30)
        wait.start()
        self.addCleanup(wait.stop)

        def internal(address):
            """The check, and the lookup it started done before the stand-ins go (no thread outlives its mock)."""
            found = net._ip_internal(address)
            if net._own_job is not None:
                net._own_job.join(5)
            return found
        with mock.patch("socket.gethostbyname_ex", return_value=("app", [], ["93.184.215.14"])), \
                no_lists():
            self.assertFalse(internal("93.184.215.20"))
        with mock.patch("socket.gethostbyname_ex", return_value=("app", [], ["93.184.215.20"])), \
                no_lists():
            self.assertFalse(internal("93.184.215.20"))                 # still the earlier lookup
            with mock.patch("time.monotonic", return_value=time.monotonic() + net.OWN_S):
                self.assertTrue(internal("93.184.215.20"))              # the address it got later counts now
                self.assertTrue(internal("93.184.215.14"))              # and the one found before still does
        with mock.patch("socket.gethostbyname_ex", side_effect=OSError("no name")), \
                mock.patch("socket.socket", side_effect=OSError("no network")), \
                no_lists(), \
                mock.patch("time.monotonic", return_value=time.monotonic() + 3 * net.OWN_S):
            self.assertTrue(net._ip_internal("93.184.215.20"))          # a failed lookup keeps the earlier result
            net._own_job.join(5)
            self.assertTrue(net._ip_internal("93.184.215.20"))
        with mock.patch("socket.gethostbyname_ex", side_effect=OSError("no name")) as asked, \
                mock.patch("socket.socket", side_effect=OSError("no network")), \
                no_lists():
            net._own_at = time.monotonic() - net.OWN_S
            net._ip_internal("8.8.8.8")
            net._own_job.join(5)
            net._ip_internal("8.8.4.4")
        self.assertEqual(asked.call_count, 1)                           # a failed lookup waits its turn too

    def test_a_hanging_name_lookup_holds_no_check_past_its_wait(self):
        reset_own()
        self.addCleanup(reset_own)
        free = threading.Event()
        self.addCleanup(free.set)
        names = []

        asked = threading.Event()

        def hangs(name):
            names.append(name)
            asked.set()                                                 # the lookup really began
            free.wait(5)
            return ("app", [], ["93.184.215.14"])
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        trie, six = os.path.join(folder, "fib_trie"), os.path.join(folder, "if_inet6")
        with open(six, "w", encoding="ascii"):
            pass                                                        # no IPv6 address, but the list is there

        def interfaces(*addresses):
            with open(trie, "w", encoding="ascii") as f:
                f.write("".join("  |-- %s\n     /32 host LOCAL\n" % a for a in addresses))
        with mock.patch("socket.gethostbyname_ex", side_effect=hangs), mock.patch.object(net, "OWN_WAIT", 0.2), \
                mock.patch("socket.socket", side_effect=OSError("no network")), no_lists():
            started = time.monotonic()
            self.assertTrue(net._ip_internal("8.8.8.8"))                # no interface list, the name hangs: refused
            hanging = net._own_naming
            net._own_job_at -= 1                                        # its wait is over (not left to the timer's grain)
            self.assertTrue(net._ip_internal("8.8.4.4"))                # (a system without the lists: fail closed)
            self.assertIsNot(net._own_job, hanging)                     # a new lookup for the quick part …
            self.assertLess(time.monotonic() - started, 1.5)            # both checks within their waits
            self.assertIs(net._own_naming, hanging)                     # … without asking the hanging name again
            net._own_job.join(5)
            before_answer = time.monotonic()
            free.set()
            net._own_naming.join(5)                                     # the name answers late …
            self.assertLessEqual(net._own_at, before_answer)            # … the list counts as of the lookup's start
            free.clear()
            names.clear()
            asked.clear()
            net._own, net._own_at = set(), 0.0
            interfaces("93.184.215.30")
            with mock.patch.multiple(net, FIB_TRIE=trie, IF_INET6=six):   # Linux: both interface lists answer at once
                self.assertTrue(net._ip_internal("93.184.215.30"))
                self.assertFalse(net._ip_internal("8.8.8.8"))
                self.assertTrue(asked.wait(5))                          # (it runs after the quick part)
                self.assertEqual(len(names), 1)                         # the hanging name lookup is not asked twice
                free.set()
                net._own_naming.join(5)
                self.assertTrue(net._ip_internal("93.184.215.14"))      # what the name gives, once it answers
                interfaces("93.184.215.30", "93.184.215.31")            # the machine gets another address …
                net._own_at = time.monotonic() - net.OWN_S + 1          # … one second before the next lookup is due
                free.clear()
                with mock.patch("time.monotonic", return_value=time.monotonic() + 2):
                    self.assertTrue(net._ip_internal("93.184.215.31"))  # due: the interfaces are read again
                    free.set()
                    net._own_naming.join(5)                             # a late name answer …
                    self.assertTrue(net._ip_internal("93.184.215.31"))

    def test_a_check_meanwhile_waits_for_the_running_lookup(self):
        reset_own()
        self.addCleanup(reset_own)
        running = mock.Mock(quick=threading.Event())                   # a lookup whose quick part is not done yet
        now = time.monotonic()
        with mock.patch.object(net, "_own_job", running), mock.patch.object(net, "_own_job_at", now), \
                mock.patch.object(net.time, "monotonic", return_value=now), \
                mock.patch.object(net, "OWN_WAIT", 0.05), mock.patch.object(net, "_Lookup") as started:   # time stands still
            self.assertTrue(net._ip_internal("8.8.8.8"))                # nothing known yet: internal
        started.assert_not_called()                                     # no second lookup started for it

    def test_every_ipv4_address_of_the_interfaces_is_own(self):
        reset_own()
        self.addCleanup(reset_own)
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        trie = os.path.join(folder, "fib_trie")
        with open(trie, "w", encoding="ascii") as f:
            f.write("Main:\n  +-- 0.0.0.0/0 3 0 5\n     |-- 93.184.215.40\n        /32 host LOCAL\n"
                    "     |-- 93.184.215.255\n        /32 link BROADCAST\n     |-- 93.184.215.41\n        /32 host LOCAL\n")
        with no_lists(), mock.patch.object(net, "FIB_TRIE", trie), \
                mock.patch("socket.gethostbyname_ex", side_effect=OSError("no name")), \
                mock.patch("socket.socket", side_effect=OSError("no network")):
            self.assertTrue(net._ip_internal("93.184.215.40"))          # a second public IPv4 address, no DNS needed
            self.assertTrue(net._ip_internal("93.184.215.41"))
            self.assertFalse(net._ip_internal("93.184.215.255"))       # a broadcast entry is no own address

    def test_an_empty_query_is_sent_as_it_is(self):
        for url, target in (("https://a.example/r?", "/r?"), ("https://a.example/r?#steps", "/r?"),
                            ("https://a.example/r", "/r"), ("https://a.example/r?x=1", "/r?x=1"), ("https://a.example", "/")):
            with self.subTest(url), mock.patch.object(net, "resolve", return_value=["93.184.215.14"]), \
                    mock.patch.object(net, "_FixedHTTPS") as c, mock.patch.object(net.threading, "Timer"):
                c.return_value.getresponse.return_value.read1.return_value = b""
                c.return_value.getresponse.return_value.length = 0
                c.return_value.getresponse.return_value.status = 200
                net.request(url)
            self.assertEqual(c.return_value.request.call_args[0][1], target)

    def test_not_resolvable_counts_as_internal(self):
        with mock.patch("socket.getaddrinfo", side_effect=OSError("nx")):
            net._cache.clear()
            self.assertTrue(net.internal("https://gibt-es-nicht.example/"))

    def test_cache_runs_from(self):
        net._cache.clear()
        with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("93.184.216.34", 0))]):
            self.assertFalse(net.internal("https://a.example/"))
        net._cache["a.example"] = (time.time() - 3600, ["93.184.216.34"])
        with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("192.168.1.5", 0))]):
            self.assertTrue(net.internal("https://a.example/"))        # rebound: checked again

    def test_redirect_into_home_network(self):
        answer = [(302, [("Location", "http://192.168.1.20/kamera.jpg")], b""), (200, [("Content-Type", "image/jpeg")], b"GEHEIM")]
        with mock.patch.object(net, "request", side_effect=lambda url, *a, **k: (_ for _ in ()).throw(net.Internal(url))
                               if "192.168." in url else answer[0]):
            with self.assertRaises(net.Internal):
                net.fetch("https://angreifer.example/r")
            self.assertIsNone(recipe_import.image_load("https://angreifer.example/r"))

    def test_connection_on_checked_address(self):
        net._cache.clear()
        seen = {}

        class S:
            def __init__(self, *a, **k):
                pass

        def connect(addr, timeout=None):
            seen["addr"] = addr
            raise OSError("stop")
        with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("93.184.216.34", 0))]), \
                mock.patch("socket.create_connection", side_effect=connect):
            with self.assertRaises(OSError):
                net.request("http://bild.example/a.jpg")
        self.assertEqual(seen["addr"], ("93.184.216.34", 80))

    def test_host_header(self):
        self.assertTrue(net.host_local("192.168.1.10:8098"))
        self.assertTrue(net.host_local("local-familie-essen:8098"))
        self.assertTrue(net.host_local("homeassistant.local:8098"))
        self.assertFalse(net.host_local("rebind.angreifer.example:8098"))
        self.assertTrue(net.host_local("ha.meinedomain.de", ["ha.meinedomain.de"]))

    def test_markdown_away(self):
        self.assertNotIn("](", net.md_text("![x](https://böse.example/p.png) [klick](https://x)"))


class Identity(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.who = plan.voters()[0]
        self.h = server.Handler.__new__(server.Handler)
        self.h._ingress_who = None
        self.h._safe_who = None

    def test_name_send_along_enough_not(self):
        for p, d in (("/plan/approve", {"plan_id": 1}), ("/recipe/new", {"title": "X"}), ("/stock", {"name": "Milch"}),
                     ("/suggestion/delete", {"id": 1}), ("/products/unknown", {"ean": "4001", "name": "X"}), ("/remember", {"name": "view"})):
            with self.subTest(p):
                with self.assertRaises(plan.Error, msg=p):
                    self.h._api("POST", p, {}, dict(d, who=self.who))

    def test_other_name_as_confirmed(self):
        self.h._safe_who = self.who
        with self.assertRaises(plan.Error):
            self.h._api("POST", "/remember", {}, {"who": plan.voters()[1], "name": "view", "value": "x"})

    def test_remember_only_own(self):
        self.assertEqual(self.h._api("GET", "/remember", {"who": self.who}, {}), {})
        self.h._safe_who = self.who
        if "language" not in server.api.REMEMBERABLE:          # German app: no language choice
            return
        with self.assertRaises(plan.Error):
            self.h._api("POST", "/remember", {}, {"name": "language", "value": "__proto__"})
        self.h._api("POST", "/remember", {}, {"name": "language", "value": "fr"})
        self.assertEqual(self.h._api("GET", "/remember", {}, {})["language"], "fr")

    def test_automation_shopping_list_needs_a_key(self):
        """F21: the HA address alone is no proof – an automation sends an API key; a name sent along never counts."""
        with mock.patch.object(server.api, "shopping_fill", return_value={"ok": True}) as f:
            with self.assertRaises(plan.Error):
                self.h._api("POST", "/shopping/fill", {}, {"only_sort": True, "who": "Fremd"})
            f.assert_not_called()
            self.h._safe_who = self.who                     # API key / confirmed device
            self.assertEqual(self.h._api("POST", "/shopping/fill", {}, {"only_sort": True}), {"ok": True})
            f.assert_called_once()


class Limits(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_infinite_amount(self):
        w = plan.voters()[0]
        for m in ("inf", "nan", "1e400", -1):
            with self.subTest(m=m):
                with self.assertRaises(plan.Error):
                    pantry.min_set("milch", m, "ml", w)

    def test_date_far_away(self):
        with self.assertRaises(plan.Error):
            plan.date_near("9999-12-31")
        with self.assertRaises(plan.Error):
            plan.date_near("0001-01-01")
        plan.date_near(plan.today().isoformat())

    def test_step_images_linear(self):
        n = 20000
        t = time.time()
        urls = recipe_import.step_image_urls(["Schritt %d" % i for i in range(n)], dom_urls=["https://b.example/%d.jpg" % (i % 3) for i in range(n)])
        self.assertLess(time.time() - t, 3)
        self.assertEqual(sum(1 for u in urls if u), 3)

    def test_longer_amount_text(self):
        t = time.time()
        pantry._amount_off("1" * 50000 + " x")
        self.assertLess(time.time() - t, 1)


if __name__ == "__main__":
    unittest.main()
