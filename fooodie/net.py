"""Network guard: addresses in the local network (HA, Supervisor, other apps, home network, the app itself) are never fetched
during recipe import – otherwise a crafted recipe page could reach the internal API through the import browser.

holen(): every hop (each redirect too) is checked, and the connection goes to exactly the checked address – re-pointing the
name (DNS rebinding) between check and fetch does not help an attacker."""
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
_CACHE_S = 60                                   # kurz: ein Name kann später auf eine andere Adresse zeigen
_cache = {}
_lock = threading.Lock()


class Internal(ValueError):
    """Ziel liegt im eigenen Netz, ist kein http(s) oder lässt sich nicht auflösen."""


def _ip_internal(a):
    ip = ipaddress.ip_address(str(a).split("%")[0])
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    # nur weltweit erreichbare Adressen: kein privates Netz, Loopback, Link-Local, CGNAT/Tailscale (100.64/10), reserviert …
    return not ip.is_global or ip.is_multicast


def resolve(host):
    """Öffentliche Adressen eines Namens. Intern, wenn auch nur eine Adresse intern ist oder der Name nicht auflösbar ist."""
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
            addresses = sorted({i[4][0] for i in socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)})
        except (OSError, UnicodeError):
            addresses = []
        with _lock:
            if len(_cache) > 2000:
                _cache.clear()
            _cache[host] = (now, addresses)
    if not addresses or any(_ip_internal(a) for a in addresses):
        raise Internal(host)                       # nicht auflösbar zählt wie intern (Chromium löst z. B. *.localhost selbst auf)
    return addresses


def _host_internal(host):
    try:
        resolve(host)
        return False
    except Internal:
        return True


def internal(url):
    """True, wenn die Adresse kein öffentliches http(s)-Ziel ist (file://, data:, eigenes Netz, nicht auflösbar …)."""
    try:
        u = urllib.parse.urlsplit(str(url or ""))
        if u.scheme not in ("http", "https"):
            return True
        return _host_internal(u.hostname)
    except ValueError:
        return True


class _FixedHTTP(http.client.HTTPConnection):
    def __init__(self, host, ip, **kw):
        super().__init__(host, **kw)
        self._ip = ip

    def connect(self):
        self.sock = socket.create_connection((self._ip, self.port), self.timeout)


class _FixedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, ip, **kw):
        super().__init__(host, context=ssl.create_default_context(), **kw)
        self._ip = ip

    def connect(self):
        raw = socket.create_connection((self._ip, self.port), self.timeout)
        self.sock = self._context.wrap_socket(raw, server_hostname=self.host)    # Zertifikat für den Namen, nicht die Adresse


def request(url, header=None, timeout=20, max_bytes=10 * 1024 * 1024, methode="GET", data=None):
    """Eine einzelne Anfrage ohne Umleitung, fest an die geprüfte Adresse gebunden. -> (status, kopfzeilen, bytes)"""
    u = urllib.parse.urlsplit(str(url))
    if u.scheme not in ("http", "https") or not u.hostname:
        raise Internal(url)
    ip = resolve(u.hostname)[0]
    kind = _FixedHTTPS if u.scheme == "https" else _FixedHTTP
    c = kind(u.hostname, ip, port=u.port or (443 if u.scheme == "https" else 80), timeout=timeout)
    try:
        c.request(methode, (u.path or "/") + ("?" + u.query if u.query else ""), body=data,
                  headers={"User-Agent": UA, "Accept": "*/*", **(header or {})})
        r = c.getresponse()
        content = r.read(max_bytes + 1)
        if len(content) > max_bytes:
            raise ValueError("response too large")
        return r.status, r.getheaders(), content
    finally:
        c.close()


def fetch(url, header=None, timeout=20, max_bytes=10 * 1024 * 1024, redirects=5):
    """GET mit Prüfung jeder Station (auch Umleitungen). -> (bytes, content_type, end_url). Fehler: Intern, HTTPError …"""
    for _ in range(redirects + 1):
        status, abbr, content = request(url, header, timeout, max_bytes)
        k = {a.lower(): b for a, b in abbr}
        if status in (301, 302, 303, 307, 308):
            if not k.get("location"):
                raise urllib.error.HTTPError(url, status, "redirect without location", None, None)
            url = urllib.parse.urljoin(url, k["location"])
            continue
        if status >= 400:
            raise urllib.error.HTTPError(url, status, "HTTP %d" % status, None, None)
        return content, k.get("content-type") or "", url
    raise urllib.error.HTTPError(url, 310, "too many redirects", None, None)


class _OnlySameHost(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if (old.scheme, old.hostname, old.port) != (new.scheme, new.hostname, new.port):
            raise urllib.error.HTTPError(newurl, code, "redirect to another host refused", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def opener_same_host():
    """Für Dienste im eigenen Netz, die ein Admin eingetragen hat (Mealie): Umleitungen nur auf denselben Server."""
    return urllib.request.build_opener(_OnlySameHost())


_LOCAL_END = (".local", ".lan", ".home", ".home.arpa", ".internal", ".fritz.box", ".localhost", ".intranet")


def host_local(host_header, more=()):
    """Direkter Port: nur Aufrufe an eine IP, einen Namen ohne Punkt, einen Heimnetz-Namen oder einen eingetragenen
    HA-Namen – eine fremde Domain, die auf das Heimnetz umgebunden wurde (DNS-Rebinding), kommt nicht durch."""
    h = (host_header or "").strip().lower()
    h = h[1:].split("]")[0] if h.startswith("[") else h.rsplit(":", 1)[0] if h.count(":") == 1 else h
    h = h.rstrip(".")
    if not h:
        return True                     # HTTP/1.0 ohne Host-Kopf (kein Browser)
    try:
        ipaddress.ip_address(h)
        return True
    except ValueError:
        pass
    return "." not in h or h.endswith(_LOCAL_END) or h in {w.lower() for w in more if w}


def md_text(t, length=120):
    """Fremden Text (z. B. Rezepttitel aus dem Netz) sicher in eine HA-Benachrichtigung setzen (HA zeigt sie als Markdown):
    keine Links, Bilder, HTML oder Hervorhebungen."""
    t = re.sub(r"[<>\[\]()!*_`#|\\~]", " ", str(t or ""))
    return re.sub(r"\s+", " ", t).strip()[:length]
