# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Printing on a network printer (shopping list, recipes) – without a print server or extra packages.

- IPP (port 631, AirPrint / IPP Everywhere – almost every network printer). First get-printer-attributes: a PDF if
  the printer takes application/pdf, otherwise PostScript (if the document has it) or page pictures as PWG raster
  (IPP Everywhere) or Apple URF (AirPrint).
- raw printing on port 9100 (JetDirect) only if the address says so (“192.168.1.20:9100”): a printer there must
  understand PostScript or PDF, which Fooodie cannot ask on that port.
find() looks for printers in the home network (the /24 network Home Assistant is in) by trying these two ports.
"""
import concurrent.futures
import datetime
import http.client
import ipaddress
import re
import socket
import struct
import threading
import time
import urllib.error
import urllib.request

IPP_PORT, RAW_PORT = 631, 9100
_HOST = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")


class Error(Exception):
    """kind: "address" (not valid / not in the home network), "off" (no answer), "format", "refused", "unclear" (the job
    went out, the answer broke off – it may be printing) or "" (other)."""

    def __init__(self, text, kind=""):
        super().__init__(text)
        self.kind = kind


def parse(address):
    """'192.168.1.20', 'drucker.local:9100' or 'ipp://192.168.1.20/ipp/print' -> (host, port or None, path or None)."""
    a = (address or "").strip()
    if a[:7].lower() == "ipps://":       # Fooodie only speaks plain IPP: never send the job unencrypted instead
        raise Error("ipps (encrypted IPP) is not supported - use ipp:// or just the address", "address")
    m = re.match(r"^(?:ipp://)?\[?([^\]/:\s]+)\]?(?::(\d{1,5}))?(/[\w./-]*)?$", a)
    if not m or not _HOST.match(m.group(1)):
        raise Error("invalid printer address", "address")
    port = int(m.group(2)) if m.group(2) else None
    if port is not None and port not in (IPP_PORT, RAW_PORT):        # only printer ports – no probe of other services (F33)
        raise Error("only the printer ports 631 and 9100 are allowed", "address")
    return m.group(1), port, m.group(3)


_HASSIO = ipaddress.ip_network("172.30.32.0/23")


def _private(host):
    """Only printers in the home network: the addresses the name resolves to that are private or link-local; public ones
    are skipped (a dual-stack printer with a global IPv6 address), an internal one (loopback, 0.0.0.0, the HA app
    network) refuses the name outright. -> the checked addresses in the resolver's order, each as it is connected to (an IPv4-mapped one as IPv4, a
    link-local IPv6 one with its zone): every connection goes to one of them, the name is never resolved again (F33)."""
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError as e:
        raise Error("printer not found: %s" % host, "address") from e
    out: list[str] = []
    for info in infos:
        raw = str(info[4][0])
        ip = ipaddress.ip_address(raw.split("%")[0])
        if ip.version == 6 and ip.ipv4_mapped:       # ::ffff:172.30.32.2 reaches 172.30.32.2: check that (F34)
            ip = ip.ipv4_mapped
        # never 0.0.0.0 (reaches the own container) and never the HA-internal app network (Supervisor, HA, other apps)
        if ip.is_loopback or ip.is_unspecified or ip in _HASSIO:
            raise Error("only printers in the home network", "address")
        if not (ip.is_private or ip.is_link_local):  # public: never connected to – only the checked addresses are
            continue
        addr = str(ip)
        if ip.version == 6 and "%" in raw:           # the zone as the resolver wrote it (“fe80::1%eth0”)
            addr = raw
        elif ip.version == 6 and len(info[4]) > 3 and info[4][3]:
            addr = "%s%%%d" % (ip, info[4][3])       # the zone as a number (“fe80::1%2”): needed to reach link-local
        if addr not in out:
            out.append(addr)
    if not out:                                      # only public addresses: not a printer in the home network
        raise Error("only printers in the home network", "address")
    return out


def _connect(addrs, port, timeout, deadline=None):
    """A socket to the first checked address that answers – as a name's own lookup tries one after another; with a
    deadline (time.monotonic) no attempt runs past it."""
    error = OSError("printer has no address")
    for addr in addrs:
        left = timeout if deadline is None else min(timeout, deadline - time.monotonic())
        if left <= 0:
            raise TimeoutError("printer answer too slow")
        try:
            return socket.create_connection((addr, port), left)
        except OSError as e:
            error = e
    raise error


# ---------------------------------------------------------------- documents
def _latin(s):
    # no control characters: ESC %-12345X (PJL) or Ctrl-D in a list entry would start a job of its own on port 9100
    s = re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", str(s))
    return s.encode("cp1252", "replace").decode("cp1252")


def _esc(s):
    return _latin(s).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _pages(title, items, per_page=30):
    """items: [(text, note)] -> pages of the same list (title on each page)."""
    items = list(items) or [("", "")]
    return [items[i:i + per_page] for i in range(0, len(items), per_page)]


def pdf(title, items, date_text=""):
    """A plain A4 PDF: title, date, one box per entry with its note in small print below."""
    objs = []

    def add(body):
        objs.append(body)
        return len(objs)

    font = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    bold = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    pages_id = add(b"")                      # filled in below
    kids = []
    pages = _pages(title, items)
    for n, page in enumerate(pages, 1):
        c = ["BT /F2 22 Tf 56 780 Td (%s) Tj ET" % _esc(title)]
        right = date_text + ("   %d/%d" % (n, len(pages)) if len(pages) > 1 else "")
        c.append("BT /F1 10 Tf 400 784 Td (%s) Tj ET" % _esc(right))
        y = 740
        for text, note in page:
            if text:
                c.append("0.6 w 56 %d 10 10 re S" % (y - 1))
                c.append("BT /F1 13 Tf 76 %d Td (%s) Tj ET" % (y, _esc(text)))
            if note:
                c.append("0.45 g BT /F1 8 Tf 76 %d Td (%s) Tj ET 0 g" % (y - 10, _esc(note)))
            y -= 23
        stream = "\n".join(c).encode("cp1252", "replace")
        content = add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        kids.append(add(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 %d 0 R /F2 %d 0 R >> >>"
                        b" /Contents %d 0 R >>" % (pages_id, font, bold, content)))
    objs[pages_id - 1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (b" ".join(b"%d 0 R" % k for k in kids), len(kids))
    catalog = add(b"<< /Type /Catalog /Pages %d 0 R >>" % pages_id)
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, catalog, xref)
    return bytes(out)


def postscript(title, items, date_text=""):
    """The same page as PostScript (for printers on port 9100 or IPP printers without PDF)."""
    reencode = ("/%s findfont dup length dict begin {1 index /FID ne {def} {pop pop} ifelse} forall "
                "/Encoding ISOLatin1Encoding def currentdict end /%s exch definefont pop")
    c = ["%!PS-Adobe-3.0", reencode % ("Helvetica", "F1"), reencode % ("Helvetica-Bold", "F2")]
    pages = _pages(title, items)
    for n, page in enumerate(pages, 1):
        c.append("/F2 findfont 22 scalefont setfont 56 780 moveto (%s) show" % _esc(title))
        right = date_text + ("   %d/%d" % (n, len(pages)) if len(pages) > 1 else "")
        c.append("/F1 findfont 10 scalefont setfont 400 784 moveto (%s) show" % _esc(right))
        y = 740
        for text, note in page:
            if text:
                c.append("0.6 setlinewidth newpath 56 %d 10 10 rectstroke" % (y - 1))
                c.append("/F1 findfont 13 scalefont setfont 76 %d moveto (%s) show" % (y, _esc(text)))
            if note:
                c.append("0.45 setgray /F1 findfont 8 scalefont setfont 76 %d moveto (%s) show 0 setgray" % (y - 10, _esc(note)))
            y -= 23
        c.append("showpage")
    return ("\n".join(c) + "\n").encode("latin-1", "replace")


# ---------------------------------------------------------------- IPP (RFC 8010/8011, only what is needed)
def _attr(tag, name, value):
    v = value.encode("utf-8")
    n = name.encode("ascii")
    return struct.pack(">BH", tag, len(n)) + n + struct.pack(">H", len(v)) + v


def _ipp_request(op, uri, extra=b"", fmt=None, job=None):
    a = _attr(0x47, "attributes-charset", "utf-8") + _attr(0x48, "attributes-natural-language", "en")
    a += _attr(0x45, "printer-uri", uri) + _attr(0x42, "requesting-user-name", "Fooodie")
    if fmt:
        a += _attr(0x42, "job-name", "Fooodie") + _attr(0x49, "document-format", fmt)
    a += extra
    if job:                                  # job template attributes (sides, print-color-mode) – keywords
        a += b"\x02" + b"".join(_attr(0x44, k, v) for k, v in job.items())
    return struct.pack(">BBHI", 1, 1, op, 1) + b"\x01" + a + b"\x03"


def _ipp_parse(body):
    """-> (status, {name: [values as str]}) – enough for printer-make-and-model and document-format-supported."""
    if len(body) < 8:
        raise Error("no IPP answer", "refused")
    status = struct.unpack(">H", body[2:4])[0]
    attrs: dict[str, list[str]] = {}
    i, last = 8, None
    while i < len(body):
        tag = body[i]
        i += 1
        if tag < 0x10:                       # group start or end
            if tag == 0x03:
                break
            continue
        nl = struct.unpack(">H", body[i:i + 2])[0]
        name = body[i + 2:i + 2 + nl].decode("utf-8", "replace")
        i += 2 + nl
        vl = struct.unpack(">H", body[i:i + 2])[0]
        value = body[i + 2:i + 2 + vl]
        i += 2 + vl
        if name:
            last = name
        if last and tag == 0x32 and len(value) == 9:             # resolution: x, y, units (3 = dots per inch)
            x, y, unit = struct.unpack(">iib", value)
            attrs.setdefault(last, []).append("%dx%d%s" % (x, y, "" if unit == 3 else "dpcm"))
        elif last and tag >= 0x40:
            attrs.setdefault(last, []).append(value.decode("utf-8", "replace"))
    return status, attrs


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None              # a printer never redirects – a "printer" that does wants to send us elsewhere


_watched = threading.local()


class _WatchedConnection(http.client.HTTPConnection):
    """Hands its socket to _ipp's watchdog as soon as it is connected. urllib lets go of the connection's socket once
    the headers are in, but the answer goes on reading from it – so the watchdog keeps the socket itself."""
    def connect(self):
        holder = getattr(_watched, "holder", None)
        addrs = holder.get("addrs") if holder is not None else None
        if addrs:                               # the addresses _private checked, not a new lookup of the name (F33)
            self.sock = _connect(addrs, self.port, self.timeout, holder["deadline"] if holder else None)
            try:                                # as super().connect() does: IPP requests are small writes
                self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except OSError:                     # not TCP (or not supported): only slower
                pass
        else:
            super().connect()
        if holder is not None:
            holder["sock"] = self.sock
            if holder.get("cut"):               # the deadline passed while connecting: nothing was sent, not reached
                _cut(holder)
                del holder["sock"]
                raise TimeoutError("printer answer too slow")


class _Watched(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_WatchedConnection, req)


def _cut(holder):
    """Deadline reached: break off the connection – also a read that is waiting right now, headers or body."""
    holder["cut"] = True
    try:
        holder["sock"].shutdown(socket.SHUT_RDWR)
    except (KeyError, OSError):
        pass


def _opener():
    """No proxy, whatever the environment says: the printer is in the home network, and the connection must reach the
    checked address itself."""
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect, _Watched)


_OPENER = _opener()
MAX_ANSWER = 256 * 1024


def _bracket(host):
    return host if ":" not in host else "[%s]" % host


def _ipp(host, port, path, data, timeout=20, addrs=None):
    """addrs: the addresses _private checked – the connection goes there instead of resolving host again (F33); the
    URL and its Host header keep the printer's name."""
    url = "http://%s:%d%s" % (_bracket(host), port, path)
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/ipp"}, method="POST")
    deadline = time.monotonic() + timeout * 2
    # one deadline for the whole answer: a printer that drips one byte at a time is cut off (F27)
    holder: dict = {"addrs": addrs, "deadline": deadline}
    _watched.holder = holder
    watch = threading.Timer(timeout * 2, _cut, (holder,))
    watch.daemon = True
    watch.start()
    try:
        with _OPENER.open(req, timeout=timeout) as r:  # home-network printer
            buf = b""
            while len(buf) <= MAX_ANSWER:          # a fake printer must not stream gigabytes or trickle forever
                if time.monotonic() > deadline:
                    raise Error("printer answer too slow or too long")
                part = r.read1(16384)              # returns after one receive, not only once 16 KB are there
                if not part:
                    if holder.get("cut"):          # the watchdog's cut ends a read with nothing on Linux: no answer
                        raise Error("printer answer too slow or too long")
                    missing = getattr(r, "length", None)       # read1 ends quietly when Content-Length is not reached
                    if missing:
                        raise http.client.IncompleteRead(buf, missing)
                    return _ipp_parse(buf)
                buf += part
            raise Error("printer answer too slow or too long")
    except (OSError, http.client.HTTPException) as e:
        unreached = holder.get("sock") is None and isinstance(e, urllib.error.URLError)      # nothing was sent
        if holder.get("cut") and not unreached:
            raise Error("printer answer too slow or too long") from e
        if not unreached and isinstance(e, urllib.error.URLError) and isinstance(e.reason, OSError):
            # connected, then gone while sending: no “not reached” (urllib wraps both alike)
            raise Error("connection broke off: %s" % e.reason) from e
        raise
    finally:
        watch.cancel()
        _watched.holder = None


def _ipp_paths(path):
    return [path] if path else ["/ipp/print", "/ipp", "/"]


_ASKED = ("document-format-supported", "printer-name", "pwg-raster-document-resolution-supported",
          "pwg-raster-document-type-supported", "urf-supported", "print-color-mode-supported", "sides-supported",
          "pwg-raster-document-sheet-back")


def ipp_info(host, port=IPP_PORT, path=None, timeout=4, addrs=None, refusals=None):
    """Name and accepted formats of an IPP printer -> {"name", "formats", "path", "pwg_resolutions", "pwg_types", "urf"}
    or None. addrs: see _ipp. refusals: a list that takes the errors it answered with (it is on, but refuses)."""
    refusals = [] if refusals is None else refusals
    want = _attr(0x44, "requested-attributes", "printer-make-and-model")
    for extra in _ASKED:
        want += struct.pack(">BH", 0x44, 0) + struct.pack(">H", len(extra)) + extra.encode()
    for p in _ipp_paths(path):
        try:
            status, attrs = _ipp(host, port, p, _ipp_request(0x000B, "ipp://%s:%d%s" % (host, port, p), want), timeout, addrs)
        except urllib.error.HTTPError as e:
            refusals.append("HTTP %s" % e.code)
            continue
        except (Error, OSError) as e:              # no connection, hung up without a word, too slow: next path
            if getattr(e, "kind", ""):
                refusals.append(str(e))
            continue
        except (http.client.HTTPException, struct.error, ValueError):     # it is on, but what it said is no answer
            refusals.append("answer not understood")
            continue
        if status < 0x0100:
            name = (attrs.get("printer-make-and-model") or attrs.get("printer-name") or [""])[0]
            return {"name": name, "formats": attrs.get("document-format-supported") or [], "path": p,
                    "pwg_resolutions": attrs.get("pwg-raster-document-resolution-supported") or [],
                    "pwg_types": attrs.get("pwg-raster-document-type-supported") or [], "urf": attrs.get("urf-supported") or [],
                    "color_modes": attrs.get("print-color-mode-supported") or [], "sides": attrs.get("sides-supported") or [],
                    "sheet_back": (attrs.get("pwg-raster-document-sheet-back") or ["normal"])[0]}
        refusals.append("IPP status 0x%04x" % status)
    return None


UEL = b"\x1b%-12345X"            # PJL "universal exit language": what follows runs as printer commands


def _send_raw(addrs, port, data, timeout=20):
    # on port 9100 the printer reads the document as a byte stream: a UEL inside (e.g. in a picture's comment)
    # would end the document and run what follows as PJL/PostScript (F8)
    if UEL in data:
        raise Error("document contains printer commands", "format")
    try:
        conn = _connect(addrs, port, timeout, deadline=time.monotonic() + timeout)      # all addresses together: one timeout
    except OSError as e:
        raise Error("printer does not answer on port 9100", "off") from e
    with conn as s:
        try:
            s.sendall(data)
        except OSError as e:           # it may print while it receives: pages may be out already
            raise Error("connection broke off while sending: %s" % e, "unclear") from e


# ---------------------------------------------------------------- raster (PWG 5102.4 and Apple URF – the same run coding)
def _runs(row, n):
    """One pixel line -> PackBits-like runs: 0..127 = the next pixel n+1 times, 129..255 = 257-n pixels follow as they are."""
    out = bytearray()
    literal: list[bytes] = []

    def flush():
        while literal:
            part = literal[:128]
            del literal[:128]
            if len(part) == 1:
                out.append(0)
            else:
                out.append(257 - len(part))
            out.extend(b"".join(part))

    for m in re.finditer(b"(.{%d})\\1*" % n, row, re.S):
        count = (m.end() - m.start()) // n
        if count == 1:
            literal.append(m.group(1))
            continue
        flush()
        while count:
            k = min(count, 128)
            out.append(k - 1)
            out.extend(m.group(1))
            count -= k
    flush()
    return bytes(out)


def _page_data(raw, width, height, n):
    """Pixel data of one page -> lines with a repeat count (identical lines once)."""
    out = bytearray()
    line_len = width * n
    y = 0
    while y < height:
        row = raw[y * line_len:(y + 1) * line_len]
        same = 1
        while y + same < height and same < 256 and raw[(y + same) * line_len:(y + same + 1) * line_len] == row:
            same += 1
        out.append(same - 1)
        out.extend(_runs(row, n))
        y += same
    return bytes(out)


def _pixels(im, color, dpi):
    """Pillow page (A4 at any dpi) -> raw pixels at dpi in gray or RGB."""
    w, h = round(8.2677 * dpi), round(11.6929 * dpi)
    if im.size != (w, h):
        im = im.resize((w, h))
    im = im.convert("RGB" if color else "L")
    return im.tobytes(), w, h


def _back_sides(images, duplex, sheet_back):
    """Two-sided: every second page as the printer wants its back side (pwg-raster-document-sheet-back)."""
    if not duplex or sheet_back in ("normal", "manual-tumble"):
        return list(images)
    from PIL import Image
    turn = Image.Transpose.ROTATE_180 if sheet_back == "rotated" else Image.Transpose.FLIP_TOP_BOTTOM
    return [im.transpose(turn) if i % 2 else im for i, im in enumerate(images)]


def pwg_raster(images, dpi=300, color=False, duplex=False, sheet_back="normal"):
    """Pages -> image/pwg-raster (IPP Everywhere)."""
    out = bytearray(b"RaS2")
    for im in _back_sides(images, duplex, sheet_back):
        raw, w, h = _pixels(im, color, dpi)
        n = 3 if color else 1
        head = bytearray(1796)
        head[0:9] = b"PwgRaster"
        struct.pack_into(">I", head, 272, 1 if duplex else 0)               # Duplex (long edge: Tumble stays 0)
        struct.pack_into(">II", head, 276, dpi, dpi)                       # HWResolution
        struct.pack_into(">I", head, 340, 1)                               # NumCopies
        struct.pack_into(">II", head, 352, 595, 842)                       # PageSize in points
        struct.pack_into(">III", head, 372, w, h, 0)                      # Width, Height
        struct.pack_into(">IIIII", head, 384, 8, 8 * n, w * n, 0, 19 if color else 18)   # bits, line bytes, sRGB / sGray
        struct.pack_into(">I", head, 420, n)                               # NumColors
        struct.pack_into(">IIIIIIII", head, 452, len(images), 1, 1, 0, 0, w, h, 0xFFFFFF)
        head[1732:1732 + 14] = b"iso_a4_210x297"
        out += head + _page_data(raw, w, h, n)
    return bytes(out)


def urf_raster(images, dpi=300, color=False, duplex=False):
    """Pages -> image/urf (AirPrint)."""
    out = bytearray(b"UNIRAST\x00" + struct.pack(">I", len(images)))
    for im in images:
        raw, w, h = _pixels(im, color, dpi)
        n = 3 if color else 1
        out += struct.pack(">BBBBIIIIIII", 8 * n, 1 if color else 0, 3 if duplex else 1, 4, 0, 0, w, h, dpi, 0, 0)    # 3 = long edge
        out += _page_data(raw, w, h, n)
    return bytes(out)


DPI_MIN, DPI_MAX = 72, 600


def _dpi(values, keep=(300, 150, 600, 200, 360)):
    """'300x300' / 'RS300-600' -> the resolution to use (300 if offered). Only 72 to 600 dpi: a page drawn at what a
    "printer" claims (50000 dpi) would need a terabyte (F5)."""
    offered = []
    for v in values:
        offered += [int(x) for x in re.findall(r"\d+", v.split("x")[0] if "x" in v else v)[:4]]
    for d in keep:
        if d in offered:
            return d
    usable = [d for d in offered if DPI_MIN <= d <= DPI_MAX]
    if offered and not usable:
        raise Error("resolution offered: %s" % ", ".join(str(d) for d in offered[:6]), "format")
    return min(usable) if usable else 300


def choose_format(info, has_ps=False):
    """What to send to an IPP printer -> (document-format, details) or (None, None) if it takes nothing we can make."""
    fmts = info.get("formats") or []
    if not fmts or "application/pdf" in fmts:
        return "application/pdf", None
    if has_ps and "application/postscript" in fmts:
        return "application/postscript", None
    if "image/pwg-raster" in fmts:
        types = info.get("pwg_types") or []
        try:
            return "image/pwg-raster", {"dpi": _dpi(info.get("pwg_resolutions") or []), "color": "srgb_8" in types}
        except Error:                       # no resolution we can draw: maybe one for AirPrint
            if "image/urf" not in fmts:
                raise
    urf = info.get("urf") or []
    if "image/urf" in fmts:
        res = [v[2:] for v in urf if v.startswith("RS")]
        return "image/urf", {"dpi": _dpi(res), "color": "SRGB24" in urf}
    return None, None


class Document:
    """What is printed: pdf() always, ps() if there is a PostScript form, pages(dpi) as Pillow pictures for raster.
    turn(make): makes the raster data when its turn has come – from drawing the pages until they are encoded, so the big
    page pictures of only a few jobs are in memory at once (F51, F52)."""

    def __init__(self, pdf, pages, ps=None, turn=None):
        self.pdf, self.pages, self.ps = pdf, pages, ps
        self.turn = turn or (lambda make: make())


def send(address, doc):
    """Print doc on the printer at address -> how it was sent ("ipp-pdf", "ipp-ps", "ipp-pwg", "ipp-urf", "raw-ps", "raw-pdf")."""
    host, port, path = parse(address)
    addrs = _private(host)                   # every connection goes to one of these checked addresses (F33)
    if port == RAW_PORT:                     # the address names port 9100: its printer understands PostScript or PDF
        _send_raw(addrs, RAW_PORT, doc.ps() if doc.ps else doc.pdf())
        return "raw-ps" if doc.ps else "raw-pdf"
    port = port or IPP_PORT
    refusals: list[str] = []
    info = ipp_info(host, port, path, addrs=addrs, refusals=refusals)
    if not info and refusals:                # it is on and answered with an error
        raise Error("asked what it can print: %s" % ", ".join(dict.fromkeys(refusals)), "refused")
    if not info:
        raise Error("no answer on IPP port %d" % port, "off")
    fmt, how = choose_format(info, bool(doc.ps))
    job = {}
    if "color" in (info.get("color_modes") or []):            # always in colour when the printer can
        job["print-color-mode"] = "color"
    duplex = "two-sided-long-edge" in (info.get("sides") or [])
    if duplex:                                                 # and on both sides of the sheet
        job["sides"] = "two-sided-long-edge"
    if not fmt:
        raise Error("offered: %s" % ", ".join(info["formats"][:6]), "format")
    if fmt == "application/pdf":
        data, way = doc.pdf(), "ipp-pdf"
    elif fmt == "application/postscript":
        data, way = doc.ps(), "ipp-ps"
    else:
        def raster():
            pictures = doc.pages(how["dpi"])
            if fmt == "image/pwg-raster":
                return pwg_raster(pictures, how["dpi"], how["color"], duplex, info.get("sheet_back") or "normal")
            return urf_raster(pictures, how["dpi"], how["color"], duplex)
        data = doc.turn(raster)
        way = "ipp-pwg" if fmt == "image/pwg-raster" else "ipp-urf"
    p = info["path"]
    request = _ipp_request(0x0002, "ipp://%s:%d%s" % (host, port, p), fmt=fmt, job=job) + data
    try:
        status, _ = _ipp(host, port, p, request, timeout=60, addrs=addrs)
    except urllib.error.HTTPError as e:      # it answered with an HTTP error: refused
        raise Error("HTTP %s" % e.code, "refused") from e
    except urllib.error.URLError as e:       # not connected: off
        raise Error("not reached: %s" % e.reason, "off") from e
    except (Error, OSError, http.client.HTTPException, struct.error, ValueError) as e:
        # the job went out in part (a printer may print while it receives) or whole, the answer broke off, came garbled
        # or too late (closed without a status line, reset, Content-Length not reached, cut by the deadline): it may be
        # printing – said so, never sent again (Codex 22)
        raise Error("answer broke off: %s" % (str(e) or e.__class__.__name__), "unclear") from e
    if status >= 0x0100:
        raise Error("IPP status 0x%04x" % status, "refused")
    return way


def print_list(address, title, items, date_text=None, turn=None):
    """Print the shopping list on the printer at address -> how it was sent (see send). turn: see Document."""
    date_text = date_text if date_text is not None else datetime.date.today().strftime("%d.%m.%Y")

    def pictures(dpi):
        import recipe_print
        return recipe_print.list_pages(title, items, date_text, dpi)
    return send(address, Document(lambda: pdf(title, items, date_text), pictures, lambda: postscript(title, items, date_text),
                                  turn))


# ---------------------------------------------------------------- find printers in the home network
def _networks(own=None):
    """The /24 networks to search: from the Supervisor (the app) or this machine's own address (the integration)."""
    nets = []
    for addr in own or []:
        try:
            iface = ipaddress.ip_interface(addr)
        except ValueError:
            continue
        if iface.version == 4 and iface.ip.is_private and not iface.ip.is_loopback:
            nets.append(ipaddress.ip_network("%s/24" % iface.ip, strict=False))
    if not nets:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("192.0.2.1", 9))           # no packet is sent; only picks the outgoing interface
                ip = ipaddress.ip_address(s.getsockname()[0])
            if ip.is_private and not str(ip).startswith(("172.30.", "172.17.")):   # not the Docker network of the app
                nets.append(ipaddress.ip_network("%s/24" % ip, strict=False))
        except OSError:
            pass
    return list(dict.fromkeys(nets))


def _open(host, port, timeout):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


FIND_TIME = 25               # seconds the printers found may take to say what they are, all together (F29)


def find(own=None, timeout=0.6):
    """Printers in the home network -> [{"address", "name", "ports"}] (IPP first, then port 9100). They are asked side by
    side; one that has not said what it is after FIND_TIME counts as one without an answer."""
    hosts = [str(h) for net in _networks(own) for h in net.hosts()]
    found: dict[str, list[int]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=64) as ex:
        jobs = {ex.submit(_open, h, p, timeout): (h, p) for h in hosts for p in (IPP_PORT, RAW_PORT)}
        for job in concurrent.futures.as_completed(jobs):
            h, p = jobs[job]
            if job.result():
                found.setdefault(h, []).append(p)
    res = []
    ex = concurrent.futures.ThreadPoolExecutor(max_workers=16)
    asked = {h: ex.submit(ipp_info, h) for h, ports in found.items() if IPP_PORT in ports}
    done = concurrent.futures.wait(asked.values(), timeout=FIND_TIME).done
    ex.shutdown(wait=False, cancel_futures=True)       # those still asked end by their own deadline, at most 16 of a search
    for h, ports in sorted(found.items(), key=lambda x: ipaddress.ip_address(x[0])):
        info = asked[h].result() if h in asked and asked[h] in done else None
        if IPP_PORT in ports and not info and RAW_PORT not in ports:
            continue                          # port 631 open, but no printer (e.g. a CUPS-less server)
        res.append({"address": h, "name": (info or {}).get("name") or "", "ports": sorted(ports)})
    return res


def supervisor_addresses(call):
    """IPv4 addresses of the Home Assistant host from the Supervisor network info (call = function returning JSON)."""
    try:
        data = call() or {}
    except (OSError, ValueError, http.client.HTTPException):
        return []
    data = data.get("data", data) if isinstance(data, dict) else {}
    out: list[str] = []
    for iface in data.get("interfaces") or []:
        out += ((iface.get("ipv4") or {}).get("address") or [])
    return out


__all__ = ["Error", "find", "print_list", "send", "Document", "choose_format", "pwg_raster", "urf_raster", "pdf", "postscript",
           "parse", "ipp_info", "supervisor_addresses"]
