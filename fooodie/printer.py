# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Printing the shopping list on a network printer – without a print server or extra packages.

Two ways, tried in this order:
- IPP (port 631, AirPrint / IPP Everywhere – almost every network printer): a PDF, or PostScript if the printer
  only takes that;
- raw printing on port 9100 (JetDirect): PostScript.
find() looks for printers in the home network (the /24 network Home Assistant is in) by trying these two ports.
"""
import concurrent.futures
import datetime
import ipaddress
import re
import socket
import struct
import time
import urllib.request

IPP_PORT, RAW_PORT = 631, 9100
_HOST = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")


class Error(Exception):
    pass


# ---------------------------------------------------------------- address
def parse(address):
    """'192.168.1.20', 'drucker.local:9100' or 'ipp://192.168.1.20/ipp/print' -> (host, port or None, path or None)."""
    a = (address or "").strip()
    m = re.match(r"^(?:ipps?://)?\[?([^\]/:\s]+)\]?(?::(\d{1,5}))?(/[\w./-]*)?$", a)
    if not m or not _HOST.match(m.group(1)):
        raise Error("invalid printer address")
    port = int(m.group(2)) if m.group(2) else None
    if port is not None and port not in (IPP_PORT, RAW_PORT):        # only printer ports – no probe of other services (F33)
        raise Error("only the printer ports 631 and 9100 are allowed")
    return m.group(1), port, m.group(3)


_HASSIO = ipaddress.ip_network("172.30.32.0/23")


def _private(host):
    """Only printers in the home network: the address must resolve to a private or link-local address."""
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError as e:
        raise Error("printer not found: %s" % host) from e
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        # never 0.0.0.0 (reaches the own container) and never the HA-internal app network (Supervisor, HA, other apps)
        if not (ip.is_private or ip.is_link_local) or ip.is_loopback or ip.is_unspecified or ip in _HASSIO:
            raise Error("only printers in the home network")
    return infos[0][4][0]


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


def _ipp_request(op, uri, extra=b"", fmt=None):
    a = _attr(0x47, "attributes-charset", "utf-8") + _attr(0x48, "attributes-natural-language", "en")
    a += _attr(0x45, "printer-uri", uri) + _attr(0x42, "requesting-user-name", "Fooodie")
    if fmt:
        a += _attr(0x42, "job-name", "Fooodie") + _attr(0x49, "document-format", fmt)
    return struct.pack(">BBHI", 1, 1, op, 1) + b"\x01" + a + extra + b"\x03"


def _ipp_parse(body):
    """-> (status, {name: [values as str]}) – enough for printer-make-and-model and document-format-supported."""
    if len(body) < 8:
        raise Error("no IPP answer")
    status = struct.unpack(">H", body[2:4])[0]
    attrs, i, last = {}, 8, None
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
        if last and tag >= 0x40:
            attrs.setdefault(last, []).append(value.decode("utf-8", "replace"))
    return status, attrs


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None              # a printer never redirects – a "printer" that does wants to send us elsewhere


_OPENER = urllib.request.build_opener(_NoRedirect)
MAX_ANSWER = 256 * 1024


def _ipp(host, port, path, data, timeout=20):
    url = "http://%s:%d%s" % (host if ":" not in host else "[%s]" % host, port, path)
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/ipp"}, method="POST")
    deadline = time.monotonic() + timeout * 2
    with _OPENER.open(req, timeout=timeout) as r:                                 # noqa: S310 – home-network printer
        buf = b""
        while len(buf) <= MAX_ANSWER:          # a fake printer must not stream gigabytes or trickle forever
            if time.monotonic() > deadline:
                raise Error("printer answer too slow or too long")
            part = r.read(16384)
            if not part:
                return _ipp_parse(buf)
            buf += part
        raise Error("printer answer too slow or too long")


def _ipp_paths(path):
    return [path] if path else ["/ipp/print", "/ipp", "/"]


def ipp_info(host, port=IPP_PORT, path=None, timeout=4):
    """Name and accepted formats of an IPP printer -> {"name", "formats", "path"} or None."""
    want = _attr(0x44, "requested-attributes", "printer-make-and-model")
    for extra in ("document-format-supported", "printer-name"):
        want += struct.pack(">BH", 0x44, 0) + struct.pack(">H", len(extra)) + extra.encode()
    for p in _ipp_paths(path):
        try:
            status, attrs = _ipp(host, port, p, _ipp_request(0x000B, "ipp://%s:%d%s" % (host, port, p), want), timeout)
        except Exception:  # noqa: BLE001 – next path
            continue
        if status < 0x0100:
            name = (attrs.get("printer-make-and-model") or attrs.get("printer-name") or [""])[0]
            return {"name": name, "formats": attrs.get("document-format-supported") or [], "path": p}
    return None


def _send_raw(host, port, data, timeout=20):
    with socket.create_connection((host, port), timeout=timeout) as s:
        s.sendall(data)


# ---------------------------------------------------------------- print
def print_list(address, title, items, date_text=None):
    """Print the list on the printer at address. -> how it was sent ("ipp-pdf", "ipp-ps" or "raw-ps")."""
    host, port, path = parse(address)
    _private(host)
    date_text = date_text if date_text is not None else datetime.date.today().strftime("%d.%m.%Y")
    if port != RAW_PORT:
        info = ipp_info(host, port or IPP_PORT, path)
        if info:
            fmts = info["formats"]
            fmt = "application/pdf" if not fmts or "application/pdf" in fmts else \
                "application/postscript" if "application/postscript" in fmts else None
            if fmt:
                doc = pdf(title, items, date_text) if fmt == "application/pdf" else postscript(title, items, date_text)
                p = info["path"]
                status, _ = _ipp(host, port or IPP_PORT, p, _ipp_request(0x0002, "ipp://%s:%d%s" % (host, port or IPP_PORT, p), fmt=fmt) + doc)
                if status >= 0x0100:
                    raise Error("printer refused the job (IPP status 0x%04x)" % status)
                return "ipp-pdf" if fmt == "application/pdf" else "ipp-ps"
        if port:                              # an explicit IPP port that does not answer
            raise Error("printer does not answer on port %d" % port)
    try:
        _send_raw(host, RAW_PORT, postscript(title, items, date_text))
    except OSError as e:
        raise Error("printer does not answer (IPP 631 / port 9100)") from e
    return "raw-ps"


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


def find(own=None, timeout=0.6):
    """Printers in the home network -> [{"address", "name", "ports"}] (IPP first, then port 9100)."""
    hosts = [str(h) for net in _networks(own) for h in net.hosts()]
    found = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=64) as ex:
        jobs = {ex.submit(_open, h, p, timeout): (h, p) for h in hosts for p in (IPP_PORT, RAW_PORT)}
        for job in concurrent.futures.as_completed(jobs):
            h, p = jobs[job]
            if job.result():
                found.setdefault(h, []).append(p)
    res = []
    for h, ports in sorted(found.items(), key=lambda x: ipaddress.ip_address(x[0])):
        info = ipp_info(h) if IPP_PORT in ports else None
        if IPP_PORT in ports and not info and RAW_PORT not in ports:
            continue                          # port 631 open, but no printer (e.g. a CUPS-less server)
        res.append({"address": h, "name": (info or {}).get("name") or "", "ports": sorted(ports)})
    return res


def supervisor_addresses(call):
    """IPv4 addresses of the Home Assistant host from the Supervisor network info (call = function returning JSON)."""
    try:
        data = call() or {}
    except Exception:  # noqa: BLE001
        return []
    data = data.get("data", data) if isinstance(data, dict) else {}
    out = []
    for iface in data.get("interfaces") or []:
        out += ((iface.get("ipv4") or {}).get("address") or [])
    return out


__all__ = ["Error", "find", "print_list", "pdf", "postscript", "parse", "ipp_info", "supervisor_addresses"]
