# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Network guard: addresses in the local network (HA, Supervisor, other apps, home network, the app itself) are never fetched
during recipe import – otherwise a crafted recipe page could reach the internal API through the import browser.

holen(): every hop (each redirect too) is checked, and the connection goes to exactly the checked address – re-pointing the
name (DNS rebinding) between check and fetch does not help an attacker."""
import email.message
import http.client
import ipaddress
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


class Internal(ValueError):
    """Target is in the local network, is not http(s) or cannot be resolved."""


_NAT64 = ipaddress.ip_network("64:ff9b::/96")          # a NAT64 gateway forwards to the IPv4 address in the last 32 bits
_REFUSED = (ipaddress.ip_network("fec0::/10"),          # site-local: obsolete, but still routed inside some networks
            ipaddress.ip_network("::/96"))              # IPv4-compatible: a tunnel to the IPv4 address inside
_own: set = set()
_own_at = 0.0
_own_lock = threading.Lock()       # two lookups at once: the second adds to the first, never stores over it
_own_job: "threading.Thread | None" = None
_own_job_at = 0.0
OWN_S = 300                        # looked up again after this long: an address the machine got later counts too
OWN_WAIT = 2.0                     # longest a check waits for a lookup (the machine's name can hang in DNS)
IF_INET6 = "/proc/net/if_inet6"


def _discover():
    """One lookup of the machine's own addresses, added to _own (see _own_addresses)."""
    global _own, _own_at
    found = set()
    try:
        found.update(socket.gethostbyname_ex(socket.gethostname())[2])
    except (OSError, UnicodeError):
        pass
    for family, probe in ((socket.AF_INET, "192.0.2.1"), (socket.AF_INET6, "2001:db8::1")):   # documentation addresses
        try:
            with socket.socket(family, socket.SOCK_DGRAM) as s:
                s.connect((probe, 9))
                found.add(s.getsockname()[0])
        except OSError:
            pass
    try:
        with open(IF_INET6, encoding="ascii", errors="replace") as f:                 # 32 hex digits, then index, prefix, scope, flags, name
            found.update(":".join(x[0][i:i + 4] for i in range(0, 32, 4)) for x in (z.split() for z in f) if x)
    except OSError:
        pass
    fresh = set()
    for a in found:
        try:
            fresh.add(str(ipaddress.ip_address(str(a).split("%")[0])))
        except ValueError:                              # a line of the interface list that is no address
            pass
    # added, never replaced: a lookup that finds only part (the name fails, the probe works) must not drop an address
    # the machine still has. A new set: a check running meanwhile keeps a whole one. The time is set after every
    # lookup, also one that found nothing, so the next one waits OWN_S (with nothing known, `not _own` asks at once)
    with _own_lock:
        _own, _own_at = _own | fresh, time.monotonic()


def _own_addresses():
    """The addresses of this machine itself (a public one too, IPv4 and IPv6): a page must not reach the app through
    them. From the machine's name, every IPv6 address of its interfaces (Linux), and the address each family leaves by
    (a UDP connect sends nothing). Looked up again every OWN_S seconds, and what is new is added (an address the
    machine got later); nothing known is dropped.
    The lookup runs on its own thread; a check waits for it at most OWN_WAIT seconds from its start. Until it is done
    nothing counts as known (an address the machine got since the last lookup must not pass meanwhile): every address
    is internal. So a hanging name lookup refuses checks for a while, but holds none past OWN_WAIT."""
    global _own_job, _own_job_at
    if _own and time.monotonic() - _own_at < OWN_S:
        return _own
    with _own_lock:
        job = _own_job
        if job is None or not job.is_alive():
            job = _own_job = threading.Thread(target=_discover, name="own-addresses", daemon=True)
            _own_job_at = time.monotonic()
            job.start()
    job.join(max(0.0, _own_job_at + OWN_WAIT - time.monotonic()))
    return set() if job.is_alive() else _own


def _ip_internal(a):
    ip = ipaddress.ip_address(str(a).split("%")[0])
    own = _own_addresses()
    if not own or str(ip) in own:
        return True                                     # unknown own addresses: refuse rather than reach the machine itself
    if ip.version == 6:
        if any(ip in n for n in _REFUSED):
            return True
        inner = ip.ipv4_mapped or ip.sixtofour or (ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF) if ip in _NAT64 else None)
        if inner is not None:                           # the IPv4 address the packet really goes to (F20)
            ip = inner
    if str(ip) in own:
        return True                                     # an own IPv4 address inside a tunnel address
    # only addresses reachable worldwide: no private network, loopback, link-local, CGNAT/Tailscale (100.64/10), reserved …
    return not ip.is_global or ip.is_multicast


def resolve(host):
    """Public addresses of a name. Internal if even one address is internal or the name cannot be resolved."""
    host = (host or "").strip("[]").lower().rstrip(".")
    if not host or host in _NAMES or host.endswith(_END) or "." not in host and ":" not in host:
        raise Internal(host)
    now = time.time()
    with _lock:
        c = _cache.get(host)
    if c and now - c[0] < _CACHE_S:
        addresses = c[1]
    else:
        try:
            addresses = sorted({str(i[4][0]) for i in socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)})
        except (OSError, UnicodeError):
            addresses = []
        with _lock:
            if len(_cache) > 2000:
                _cache.clear()
            _cache[host] = (now, addresses)
    if not addresses or any(_ip_internal(a) for a in addresses):
        raise Internal(host)                       # not resolvable counts as internal (Chromium resolves e.g. *.localhost itself)
    return addresses


def _host_internal(host):
    try:
        resolve(host)
        return False
    except Internal:
        return True


def internal(url):
    """True if the address is not a public http(s) target (file://, data:, local network, not resolvable …)."""
    try:
        u = urllib.parse.urlsplit(str(url or ""))
        if u.scheme not in ("http", "https"):
            return True
        return _host_internal(u.hostname)
    except ValueError:
        return True


TRY_ADDRESSES = 4               # a name with IPv6 and IPv4: one family may be unreachable here – the next is tried


def _open(ips, port, timeout, end=None):
    """A connection to the first checked address that answers (at most TRY_ADDRESSES, none after end)."""
    error: OSError = OSError("no address")
    for ip in ([ips] if isinstance(ips, str) else list(ips))[:TRY_ADDRESSES]:
        if end is not None and time.monotonic() >= end:
            raise TimeoutError("request took too long")
        try:
            return socket.create_connection((ip, port), timeout if end is None else max(0.5, min(timeout, end - time.monotonic())))
        except OSError as e:
            error = e
    raise error


class _FixedHTTP(http.client.HTTPConnection):
    def __init__(self, host, ip, end=None, **kw):
        super().__init__(host, **kw)
        self._ip, self._end = ip, end

    def connect(self):
        self.sock = _open(self._ip, self.port, self.timeout, self._end)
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

    def connect(self):
        raw = _open(self._ip, self.port, self.timeout, self._end)
        # certificate for the name, not the address. The TLS socket is the connection's own before its handshake
        # starts: the request's watchdog (_cut) can break off a handshake that stalls past the deadline
        self.sock = self._context.wrap_socket(raw, server_hostname=self.host,  # type: ignore[attr-defined]  # private stdlib attribute, missing in typeshed
                                              do_handshake_on_connect=False)
        _in_time(self._end)
        self.sock.do_handshake()
        _in_time(self._end)


def _cut(c):
    """Deadline reached: break off the connection (also a read that is waiting right now)."""
    try:
        if c.sock is not None:
            c.sock.shutdown(socket.SHUT_RDWR)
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
    ips = resolve(u.hostname)                     # every address is checked; tried in order until one answers
    total = end - time.monotonic()
    if total <= 0:
        raise TimeoutError("request took too long")
    kind = _FixedHTTPS if u.scheme == "https" else _FixedHTTP
    c = kind(u.hostname, ips, end=end, port=u.port or (443 if u.scheme == "https" else 80), timeout=min(timeout or 20, max(0.5, total)))
    watch = threading.Timer(total, _cut, (c,))
    watch.daemon = True
    watch.start()
    try:
        c.request(method, (u.path or "/") + ("?" + u.query if u.query else ""), body=data,
                  headers={"User-Agent": UA, "Accept": "*/*", **(header or {})})
        r = c.getresponse()
        parts, size = [], 0
        while True:
            if time.monotonic() > end:
                raise TimeoutError("request took too long")
            b = r.read1(min(65536, max_bytes + 1 - size))     # read1: what is there, not wait for the full block
            if not b:
                break
            parts.append(b)
            size += len(b)
            if size > max_bytes:
                raise ValueError("response too large")
        if time.monotonic() > end:
            raise TimeoutError("request took too long")
        return r.status, r.getheaders(), b"".join(parts)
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
            continue
        if status >= 400:
            raise urllib.error.HTTPError(url, status, "HTTP %d" % status, email.message.Message(), None)
        return content, k.get("content-type") or "", url
    raise urllib.error.HTTPError(url, 310, "too many redirects", email.message.Message(), None)


class _OnlySameHost(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if (old.scheme, old.hostname, old.port) != (new.scheme, new.hostname, new.port):
            raise urllib.error.HTTPError(newurl, code, "redirect to another host refused", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def opener_same_host():
    """For services in the local network entered by an admin (Mealie): redirects only to the same server."""
    return urllib.request.build_opener(_OnlySameHost())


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
    return re.sub(r"\s+", " ", t).strip()[:length]
