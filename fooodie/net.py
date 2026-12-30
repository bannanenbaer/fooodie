# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Network guard: addresses in the local network (HA, Supervisor, other apps, home network, the app itself) are never fetched
during recipe import – otherwise a crafted recipe page could reach the internal API through the import browser.

holen(): every hop (each redirect too) is checked, and the connection goes to exactly the checked address – re-pointing the
name (DNS rebinding) between check and fetch does not help an attacker."""
import email.message
import http.client
import io
import ipaddress
import queue
import re
import socket
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
_NAMES = ("localhost", "supervisor", "homeassistant")
_END = (".local", ".internal", ".hass.io", ".lan", ".home", ".localhost", ".home.arpa", ".fritz.box", ".intranet", ".corp")
_CACHE_S = 60                                   # short: a name can point to another address later
_cache: dict[str, tuple[float, list[str]]] = {}
_lock = threading.Lock()


class TooLarge(ValueError):
    """The answer is larger than max_bytes."""


class Internal(ValueError):
    """Target is in the local network, is not http(s) or cannot be resolved."""


_NAT64 = ipaddress.ip_network("64:ff9b::/96")          # a NAT64 gateway forwards to the IPv4 address in the last 32 bits
_REFUSED = (ipaddress.ip_network("fec0::/10"),          # site-local: obsolete, but still routed inside some networks
            ipaddress.ip_network("::/96"),              # IPv4-compatible: a tunnel to the IPv4 address inside
            ipaddress.ip_network("2002::/16"))          # 6to4: the packet goes to whatever relay routes it – the IPv4
            # address inside says nothing about where it really ends up, so no public 6to4 address is trusted either
_own: set = set()
_own_at = 0.0
_own_lock = threading.Lock()       # two lookups at once: the second adds to the first, never stores over it
_own_job: "_Lookup | None" = None                 # the latest lookup
_own_job_at = 0.0
_own_naming: "_Lookup | None" = None              # the lookup that asks DNS for the machine's name
OWN_S = 300                        # looked up again after this long: an address the machine got later counts too
OWN_WAIT = 2.0                     # longest a check waits for a lookup
IF_INET6 = "/proc/net/if_inet6"
FIB_TRIE = "/proc/net/fib_trie"            # Linux: every IPv4 address of the interfaces (“/32 host LOCAL”)


def _add(found, at=None):
    """Addresses found by a lookup, added to _own – never replacing it: a lookup that finds only part must not drop an
    address the machine still has. A new set: a check running meanwhile keeps a whole one. at: when the lookup that
    makes the list complete began – the list counts as of then (a late answer must not make an older reading look
    new); also for a lookup that found nothing (with nothing known at all, `not _own` still asks at once)."""
    global _own, _own_at
    found_now = set()
    for a in found:
        try:
            found_now.add(str(ipaddress.ip_address(str(a).split("%")[0])))
        except ValueError:                              # a line of the interface list that is no address
            pass
    with _own_lock:
        _own = _own | found_now
        if at is not None:
            _own_at = max(_own_at, at)


def _discover(quick, name):
    """One lookup of the machine's own addresses. First what cannot hang – the address each family leaves by (a UDP
    connect sends nothing) and every IPv4 and IPv6 address of the interfaces (Linux) – then quick is set; then, if name,
    the addresses of the machine's name, which can hang in DNS for a long time and add only what a host without these
    lists has."""
    began = time.monotonic()
    found = set()
    for family, probe in ((socket.AF_INET, "192.0.2.1"), (socket.AF_INET6, "2001:db8::1")):   # documentation addresses
        try:
            with socket.socket(family, socket.SOCK_DGRAM) as s:
                s.connect((probe, 9))
                found.add(s.getsockname()[0])
        except OSError:
            pass
    lists = 0                                        # interface lists read: without both, the name lookup is needed
    try:
        with open(IF_INET6, encoding="ascii", errors="replace") as f:                 # 32 hex digits, then index, prefix, scope, flags, name
            found.update(":".join(x[0][i:i + 4] for i in range(0, 32, 4)) for x in (z.split() for z in f) if x)
        lists += 1
    except OSError:
        pass
    try:
        with open(FIB_TRIE, encoding="ascii", errors="replace") as f:
            last = None
            for line in f:                               # “|-- 192.0.2.7” then “/32 host LOCAL”: an own address
                words = line.replace("|--", " ").split()
                if len(words) == 1:
                    last = words[0]
                elif last and words[:3] == ["/32", "host", "LOCAL"]:
                    found.add(last)
        lists += 1
    except OSError:
        pass
    _add(found, began if lists == 2 else None)       # without both lists the probes are not the whole picture
    if lists == 2:
        quick.set()                                  # the interfaces are known: checks go on
    if name:
        try:
            named = socket.gethostbyname_ex(socket.gethostname())[2]
        except (OSError, UnicodeError):
            named = []
        _add(named, began if lists < 2 else None)   # without both lists the name completes it – as of when it began
        quick.set()                                  # without interface lists: only once the name has answered


def _own_addresses():
    """The addresses of this machine itself (a public one too, IPv4 and IPv6): a page must not reach the app through
    them. Looked up again every OWN_S seconds, and what is new is added (an address the machine got later); nothing
    known is dropped. The lookup runs on its own thread, and a check waits at most OWN_WAIT seconds for its quick part
    (interfaces and outgoing addresses); until that part is done, nothing counts as known – every address is internal.
    The name lookup runs after it and adds what it finds whenever it answers; while one hangs, later lookups skip it, so
    a hanging DNS answer neither holds a check nor keeps the list from being refreshed."""
    global _own_job, _own_job_at, _own_naming
    if _own and time.monotonic() - _own_at < OWN_S:
        return _own
    with _own_lock:
        job = _own_job
        # a new lookup unless one is under way: its quick part not done yet, and not longer than OWN_WAIT ago (a name
        # lookup that hangs without interface lists would otherwise block every later one)
        if job is None or job.quick.is_set() or not job.is_alive() or time.monotonic() - _own_job_at > OWN_WAIT:
            job = _own_job = _Lookup(_own_naming is None or not _own_naming.is_alive())
            _own_job_at = time.monotonic()
            if job.name_lookup:
                _own_naming = job
            job.start()
    done = job.quick.wait(max(0.0, _own_job_at + OWN_WAIT - time.monotonic()))
    return _own if done else set()


class _Lookup(threading.Thread):
    """One lookup of the machine's own addresses (_discover); quick is set once checks may go on."""
    def __init__(self, name_lookup):
        self.quick, self.name_lookup = threading.Event(), name_lookup
        super().__init__(target=_discover, args=(self.quick, name_lookup), name="own-addresses", daemon=True)


def _ip_internal(a):
    ip = ipaddress.ip_address(str(a).split("%")[0])
    own = _own_addresses()
    if not own or str(ip) in own:
        return True                                     # unknown own addresses: refuse rather than reach the machine itself
    if ip.version == 6:
        if any(ip in n for n in _REFUSED):
            return True
        inner = ip.ipv4_mapped or (ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF) if ip in _NAT64 else None)
        if inner is not None:                           # the IPv4 address the packet really goes to (F20)
            ip = inner
    if str(ip) in own:
        return True                                     # an own IPv4 address inside a tunnel address
    # only addresses reachable worldwide: no private network, loopback, link-local, CGNAT/Tailscale (100.64/10), reserved …
    return not ip.is_global or ip.is_multicast


def resolve(host, end=None):
    """Public addresses of a name. Internal if even one address is internal or the name cannot be resolved – also not
    within LOOKUP_WAIT seconds or until end (time.monotonic()): a hanging name lookup holds nobody."""
    host = (host or "").strip("[]").lower().rstrip(".")
    if not host or host in _NAMES or host.endswith(_END) or "." not in host and ":" not in host:
        raise Internal(host)
    now = time.time()
    with _lock:
        c = _cache.get(host)
    if c and now - c[0] < _CACHE_S:
        addresses = c[1]
    else:
        latest = time.monotonic() + LOOKUP_WAIT
        try:
            addresses = sorted(_look_up(host, None, latest if end is None else min(end, latest), _page_lookups))
        except (TimeoutError, RuntimeError):       # no answer in time, or no thread to be had for the question
            _no_address(host)
            raise Internal(host) from None         # not remembered as internal: the next try may get an answer
        except (OSError, UnicodeError):
            addresses = []
        with _lock:
            if len(_cache) > 2000:
                _cache.clear()
            _cache[host] = (now, addresses)
    if addresses:
        _silent.discard(host)
    else:
        _no_address(host)                          # there is no such name (known from the last lookup, too)
    if not addresses or any(_ip_internal(a) for a in addresses):
        raise Internal(host)                       # not resolvable counts as internal (Chromium resolves e.g. *.localhost itself)
    # IPv4 only: in a home network with native IPv6 every device has a worldwide address of the home's prefix, which
    # looks public (F11) – recipe pages are reached over IPv4; a name with IPv6 addresses only is not fetched
    v4 = [a for a in addresses if ":" not in a]
    if not v4:
        raise Internal(host)
    return v4


def _no_address(host: str) -> None:
    if len(_silent) > 2000:
        _silent.clear()
    _silent.add(host)


def _host_internal(host, end=None):
    try:
        resolve(host, end)
        return False
    except Internal:
        return True


def unanswered(place: str) -> bool:
    """Did the last lookup of this name (or of an address's name) give no address – no answer, or no such name? Then
    internal says nothing about where it leads."""
    try:
        name = urllib.parse.urlsplit(place).hostname if "://" in place else place
    except ValueError:                             # no address at all
        return False
    return (name or "").rstrip(".") in _silent


def internal(url, end=None):
    """True if the address is not a public http(s) target (file://, data:, local network, not resolvable …). end: the
    name is not waited for any longer (time.monotonic())."""
    try:
        u = urllib.parse.urlsplit(str(url or ""))
        if u.scheme not in ("http", "https"):
            return True
        return _host_internal(u.hostname, end)
    except ValueError:
        return True


TRY_ADDRESSES = 4               # a name with IPv6 and IPv4: one family may be unreachable here – the next is tried


def _open(ips, port, timeout, end=None, most: int | None = TRY_ADDRESSES):
    """A connection to the first checked address that answers (at most `most` of them, none after end)."""
    error: OSError = OSError("no address")
    for ip in ([ips] if isinstance(ips, str) else list(ips))[:most]:
        left = timeout if end is None else min(timeout, end - time.monotonic())
        if left <= 0:
            raise TimeoutError("request took too long")
        try:
            return socket.create_connection((ip, port), left)
        except OSError as e:
            error = e
    raise error


class _FixedHTTP(http.client.HTTPConnection):
    def __init__(self, host, ip, end=None, **kw):
        super().__init__(host, **kw)
        self._ip, self._end = ip, end
        self.cut_sock: socket.socket | None = None

    def connect(self):
        self.sock = self.cut_sock = _open(self._ip, self.port, self.timeout, self._end)
        _in_time(self._end)


def _in_time(end):
    """A connection that only came about after the deadline is not used: the request's watchdog has already run
    while there was no socket to cut, so nothing would end a slow answer any more."""
    if end is not None and time.monotonic() >= end:
        raise TimeoutError("request took too long")


class _FixedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, ip, end=None, **kw):
        super().__init__(host, context=ssl.create_default_context(), **kw)
        self._ip, self._end = ip, end
        self.cut_sock: socket.socket | None = None

    def connect(self):
        raw = _open(self._ip, self.port, self.timeout, self._end)
        # certificate for the name, not the address. The TLS socket is the connection's own before its handshake
        # starts: the request's watchdog (_cut) can break off a handshake that stalls past the deadline
        self.sock = self._context.wrap_socket(raw, server_hostname=self.host,  # type: ignore[attr-defined]  # private stdlib attribute, missing in typeshed
                                              do_handshake_on_connect=False)
        self.cut_sock = self.sock
        _in_time(self._end)
        self.sock.do_handshake()
        _in_time(self._end)


def _cut(c):
    """Deadline reached: break off the connection (also a read that is waiting right now). Not c.sock: http.client sets
    that to None as soon as the headers of an answer with “Connection: close” are read, while its body still comes."""
    try:
        if c.cut_sock is not None:
            c.cut_sock.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass


def request(url, header=None, timeout=20, max_bytes=10 * 1024 * 1024, method="GET", data=None, deadline=None, until=None):
    """A single request without redirect, bound firmly to the checked address. -> (status, headers, bytes)
    timeout applies to every single read; deadline (default 3 × timeout, at least 60 s) to the whole request –
    a server that drips one byte every few seconds must not hold an import worker for ever. until: an absolute end
    (time.monotonic()) that the name lookup counts against too – what is left after it bounds connection and answer."""
    u = urllib.parse.urlsplit(str(url))
    if u.scheme not in ("http", "https") or not u.hostname:
        raise Internal(url)
    end = time.monotonic() + (deadline or max(60, 3 * (timeout or 20)))
    if until is not None:
        end = min(end, until)
    try:
        ips = resolve(u.hostname, end)            # every address is checked; tried in order until one answers
    except Internal:
        if time.monotonic() >= end - 0.05:        # no answer in time says nothing about the address
            raise TimeoutError("request took too long") from None
        raise
    total = end - time.monotonic()
    if total <= 0:
        raise TimeoutError("request took too long")
    kind = _FixedHTTPS if u.scheme == "https" else _FixedHTTP
    c = kind(u.hostname, ips, end=end, port=u.port or (443 if u.scheme == "https" else 80), timeout=min(timeout or 20, max(0.5, total)))
    watch = threading.Timer(total, _cut, (c,))
    watch.daemon = True
    watch.start()
    try:
        # an empty query (“/r?”) is sent as it is: urlsplit keeps no trace of the “?”, the server may tell them apart
        empty_query = not u.query and str(url).split("#", 1)[0].endswith("?")
        c.request(method, (u.path or "/") + ("?" + u.query if u.query or empty_query else ""), body=data,
                  headers={"User-Agent": UA, "Accept": "*/*", **(header or {})})
        r = c.getresponse()
        announced = getattr(r, "length", None)                # counted here: not every Python counts it down in read1
        content = bytearray()                 # one buffer: a list of 2-byte chunks took 28 times their size
        while True:
            if time.monotonic() > end:
                raise TimeoutError("request took too long")
            b = r.read1(min(65536, max_bytes + 1 - len(content)))     # read1: what is there, not wait for the full block
            if not b and announced and len(content) < announced:     # cut off before the length it had announced: half a page or picture
                raise http.client.IncompleteRead(bytes(content), announced - len(content))
            if not b:
                break
            content += b
            if len(content) > max_bytes:
                raise TooLarge("response too large")
            if announced and len(content) >= announced:               # all there: do not wait for the server to hang up
                break
        if time.monotonic() > end:
            raise TimeoutError("request took too long")
        return r.status, r.getheaders(), bytes(content)
    except (OSError, http.client.HTTPException):
        if time.monotonic() > end:
            raise TimeoutError("request took too long") from None
        raise
    finally:
        watch.cancel()
        c.close()


def fetch(url, header=None, timeout=20, max_bytes=10 * 1024 * 1024, redirects=5, until=None):
    """GET with a check of every hop (also redirects). -> (bytes, content_type, end_url). Errors: Internal, HTTPError …
    One deadline for all hops together (3 × timeout, at least 60 s), and never later than `until` (time.monotonic()
    value: the end of a whole import) – a server that redirects slowly from hop to hop gets no fresh time per hop."""
    end = time.monotonic() + max(60, 3 * (timeout or 20))
    if until is not None:
        end = min(end, until)
    for _ in range(redirects + 1):
        left = end - time.monotonic()
        if left <= 0:
            raise TimeoutError("request took too long")
        # the connection too: never longer than the time left (the watchdog cannot cut a socket not yet open)
        status, abbr, content = request(url, header, min(timeout or 20, max(1.0, left)), max_bytes, until=end)
        k = {a.lower(): b for a, b in abbr}
        if status in (301, 302, 303, 307, 308):
            if not k.get("location"):
                raise urllib.error.HTTPError(url, status, "redirect without location", email.message.Message(), None)
            url = urllib.parse.urljoin(url, k["location"])
            scheme, colon, rest = url.partition(":")
            url = scheme.lower() + colon + rest           # “HTTPS://…” is allowed, but not every reader of the end address knows it
            continue
        if not 200 <= status < 300:              # (300 “multiple choices” is no page either)
            raise urllib.error.HTTPError(url, status, "HTTP %d" % status, email.message.Message(), None)
        return content, k.get("content-type") or "", url
    raise urllib.error.HTTPError(url, 310, "too many redirects", email.message.Message(), None)


class _OnlySameHost(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if (old.scheme, old.hostname, old.port) != (new.scheme, new.hostname, new.port):
            raise urllib.error.HTTPError(newurl, code, "redirect to another host refused", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

    def http_error_302(self, req, fp, code, msg, headers):
        fp.close()                      # Python would read the body of the redirect whole, however large it is
        return super().http_error_302(req, fp, code, msg, headers)
    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


def opener_same_host():
    """For services in the local network entered by an admin (Mealie): redirects only to the same server."""
    return urllib.request.build_opener(_OnlySameHost())


SERVICE_MAX = 32 * 1024 * 1024      # bytes of one answer of an AI or image server (a large picture as base64 fits)
SERVICE_DEADLINE = 4                # the whole request may take this many times its timeout: a model that thinks for minutes
                                    # sends nothing meanwhile (timeout), but a server that drips bytes must end some time


LOOKUP_WAIT = 10                                # seconds for the name of a web page, picture …
_silent: set[str] = set()                       # names whose last lookup gave no address (no answer or no such name)
_lookups = threading.BoundedSemaphore(8)        # name lookups of services running at once, given up ones too
_page_lookups = threading.BoundedSemaphore(8)   # those of web pages: names that hang do not hold up the services


def _look_up(host, port, end, places=None):
    """The addresses of a name. The system's lookup knows no time limit: it runs on a thread of its own, and
    nobody waits for it longer than until end. One that hangs keeps its place until it returns."""
    try:
        ipaddress.ip_address(host)
        return [host]                           # an address already: it must not wait behind names that hang
    except ValueError:
        pass
    found: queue.SimpleQueue = queue.SimpleQueue()
    places = places or _lookups

    def look():
        answer: list | Exception = RuntimeError("the name lookup failed")  # said at once however it ends
        try:
            answer = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except (OSError, UnicodeError) as e:
            answer = e
        finally:
            places.release()
            found.put(answer)
    if not places.acquire(timeout=max(0.0, end - time.monotonic())):
        raise TimeoutError("request took too long")
    try:
        threading.Thread(target=look, name="service-address", daemon=True).start()
    except RuntimeError:                        # no thread to be had: look() will not free the place
        places.release()
        raise
    try:
        answer = found.get(timeout=max(0.0, end - time.monotonic()))
    except queue.Empty:
        raise TimeoutError("request took too long") from None
    if isinstance(answer, Exception):
        raise answer
    # a link-local IPv6 address is reached only with its interface (“%2”), which Python gives beside it
    return list(dict.fromkeys("%s%%%d" % (a[0], a[3]) if len(a) == 4 and a[3] else str(a[0])
                              for *_kind, a in answer))


def service(req, timeout, max_bytes=SERVICE_MAX):
    """The answer of a service an administrator entered (AI provider, own image server, Home Assistant) -> bytes.
    It may stand in the home network, so its address is not checked – but redirects only lead to the same server (they
    would take the key along), and the answer is limited in size and in time (timeout: each single wait). An HTTP error
    keeps the start of its body."""
    if req.type not in ("http", "https"):
        raise ValueError("only http and https")         # Python would open ftp:// and file:// too, without these limits
    end = time.monotonic() + SERVICE_DEADLINE * timeout
    socks: list[socket.socket] = []
    broken_off = threading.Event()

    def cut():
        broken_off.set()
        for s in socks:
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:                 # closed already
                pass

    def reach(address, wait, _source=None):
        """In place of socket.create_connection: the watchdog knows the socket before a proxy is asked for anything."""
        host, port = address
        sock = _open(_look_up(host, port, end), port, wait, end, most=None)
        socks.append(sock)
        _in_time(end)
        return sock

    class Plain(http.client.HTTPConnection):
        def connect(self):
            self._create_connection = reach
            super().connect()

    class Secure(http.client.HTTPSConnection):
        def connect(self):
            self._create_connection = reach
            http.client.HTTPConnection.connect(self)
            # as in _FixedHTTPS: the watchdog can also break off a handshake that stalls
            self.sock = self._context.wrap_socket(self.sock, server_hostname=self._tunnel_host or self.host,  # type: ignore[attr-defined]
                                                  do_handshake_on_connect=False)
            socks.append(self.sock)
            _in_time(end)
            self.sock.do_handshake()

    class OpenPlain(urllib.request.HTTPHandler):
        def http_open(self, req):
            return self.do_open(Plain, req)

    class OpenSecure(urllib.request.HTTPSHandler):
        def https_open(self, req):
            return self.do_open(Secure, req)
    watch = threading.Timer(end - time.monotonic(), cut)
    watch.daemon = True
    watch.start()
    try:
        try:
            with urllib.request.build_opener(_OnlySameHost(), OpenPlain(), OpenSecure()).open(req, timeout=timeout) as r:
                body = r.read(max_bytes + 1)
                if len(body) <= max_bytes and getattr(r, "length", None):       # cut off before the length it had announced
                    raise http.client.IncompleteRead(body, r.length)
        except urllib.error.HTTPError as e:
            try:
                start = io.BytesIO(e.read(2000))
            finally:
                e.close()
            raise urllib.error.HTTPError(e.url, e.code, e.msg, e.headers, start) from None
    except (OSError, http.client.HTTPException) as e:
        # broken off by the watchdog, or by the socket's own limit, which is what was left until end: say so. Either may
        # come a moment early; any other error, also an answer with one, keeps its reason until then
        timed_out = broken_off.is_set() or isinstance(getattr(e, "reason", e), TimeoutError)
        _in_time(end - 0.1 if timed_out else end)
        raise
    finally:
        watch.cancel()
        for s in socks:
            s.close()
    _in_time(end)
    if len(body) > max_bytes:
        raise ValueError("response too large")
    return body


_LOCAL_END = (".local", ".lan", ".home", ".home.arpa", ".internal", ".fritz.box", ".localhost", ".intranet")


def host_local(host_header, more=()):
    """Direct port: only requests to an IP, a name without a dot, a home network name or a registered
    HA name – a foreign domain rebound to the home network (DNS rebinding) does not get through."""
    h = (host_header or "").strip().lower()
    h = h[1:].split("]")[0] if h.startswith("[") else h.rsplit(":", 1)[0] if h.count(":") == 1 else h
    h = h.rstrip(".")
    if not h:
        return True                     # HTTP/1.0 without a Host header (no browser)
    try:
        ipaddress.ip_address(h)
        return True
    except ValueError:
        pass
    return "." not in h or h.endswith(_LOCAL_END) or h in {w.lower() for w in more if w}


def md_text(t, length=120):
    """Put foreign text (e.g. a recipe title from the web) safely into an HA notification (HA shows it as Markdown):
    no links, images, HTML or emphasis."""
    t = re.sub(r"[<>\[\]()!*_`#|\\~{}%]", " ", str(t or ""))     # {} %: HA renders it as a template
    # bare URLs and e-mail addresses: GFM makes them links by itself (scan 2026-12-19 F21). An @ between two words
    # only (“Pasta @ home” stays as it is); “www.” anywhere, not only after a word boundary: GFM links “1www.evil.example”
    t = re.sub(r"(?i)www\.", "www ", re.sub(r"(?<=\S)@(?=\S)", " @ ", re.sub(r"://", " ", t)))
    return re.sub(r"\s+", " ", t).strip()[:length]


def shortened(t: str, length: int) -> str:
    """At most length characters; the sign at the end says that something is missing."""
    return t if len(t) <= length else t[:length - 1] + "…"


def md_code(t, length=200):
    """A web address shown as it is, to copy, but never as a link: an inline code span (Markdown makes nothing of its
    content). Backticks, braces (HA templates) and line breaks are taken out. A long one ends with “…”."""
    t = shortened(re.sub(r"\s+", " ", re.sub(r"[`{}]", " ", str(t or ""))).strip(), length)
    return "`%s`" % t if t else ""
