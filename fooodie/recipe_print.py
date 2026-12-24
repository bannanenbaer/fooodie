# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Print sheets made on the server (0.9.2.2): the recipe as an A4 PDF and as page pictures for printers without PDF.

The Home Assistant app on iPhone/iPad does not print from a web page (window.print() does nothing there), so the card
asks the server: the PDF is made by the Chromium of the recipe import (page.pdf, the same layout as the old print sheet);
without it (HACS integration, browser busy or failing) the pages are drawn with Pillow and put into a PDF.
Page pictures (Pillow) also feed printers that only take raster formats (printer.py: PWG raster, Apple URF).
"""
import base64
import io
import json
import os
import re
import subprocess
import sys
import tempfile

from i18n import _
import db
import ingredients
import runtime

A4_PT = (595.28, 841.89)
MARGIN_PT = (42.5, 45.4)            # 15 mm left/right, 16 mm top/bottom – as the @page rule of the sheet
MAX_PAGES = 30                      # drawn pages at most – a real sheet has a few (scan 2026-12-19 F1)
# bytes of the drawn pages of one sheet (Pillow keeps an RGB pixel in 4 bytes): 11 A4 pages in colour at 300 dpi (35 MB
# each), 30 at 150 dpi, never fewer than 4 (600 dpi: 0.56 GB). api._RENDER draws two sheets at once: 0.8 GB, at 600 dpi 1.1 GB
PAGE_MEMORY = 400_000_000
NEED_TEXT = 4000                    # characters of the ingredients above one step, and NEEDS_TEXT above all steps together: a
NEEDS_TEXT = 300_000                # long step has many parts, each named them all again – 3 MB made 1.4 GB (scan 2026-12-24 F5)
LIST_TEXT = 300                     # characters of one shopping-list entry or note that are drawn, wrapped to the column (F38)


# ---------------------------------------------------------------- servings (the same rules as _scale in card.js)
_FRACTIONS = {"½": 0.5, "⅓": 1 / 3, "⅔": 2 / 3, "¼": 0.25, "¾": 0.75, "⅛": 0.125}
_NUMBER = r"(\d+\s+\d+\s*/\s*\d+|\d+[.,]\d+|\d+\s*/\s*\d+|\d+\s*[½⅓⅔¼¾⅛]|\d+|[½⅓⅔¼¾⅛])"
_AMOUNT = re.compile(r"^(\s*(?:ca\.|circa|etwa|ungefähr|ggf\.)?\s*)" + _NUMBER + r"(?:\s*(?:-|–|bis)\s*" + _NUMBER + ")?", re.I)


def _value(t):
    t = t.strip()
    if re.match(r"^\d{1,3}\.\d{3}$", t):
        t = t.replace(".", "")                       # “1.000 g” = a thousand
    t = t.replace(",", ".")
    m = re.match(r"^(\d+)\s*([½⅓⅔¼¾⅛])$", t)
    if m:
        return int(m.group(1)) + _FRACTIONS[m.group(2)]
    m = re.match(r"^(\d+)\s+(\d+)\s*/\s*(\d+)$", t)
    if m:
        return int(m.group(1)) + int(m.group(2)) / max(1, int(m.group(3)))
    if t in _FRACTIONS:
        return _FRACTIONS[t]
    if "/" in t:
        a, b = t.split("/")
        return float(a) / max(1.0, float(b))
    return float(t)


def _format(x):
    if x >= 20:
        return str(round(x))
    quarter, third = round(x * 4) / 4, round(x * 3)
    if x < 3 and third % 3 and abs(x - third / 3) < 0.02:
        return (str(third // 3) if third // 3 else "") + ("⅓" if third % 3 == 1 else "⅔")
    if abs(x - quarter) > 0.06:
        return str(round(x * 10) / 10).replace(".", ",")
    whole = int(quarter)
    rest = {0.25: "¼", 0.5: "½", 0.75: "¾"}.get(round(quarter - whole, 2), "")
    return ((str(whole) if whole else "") + rest) or "0"


def scale(line, f):
    """“2 EL Öl” at factor 1.5 -> “3 EL Öl”; only the amount at the start of the line changes."""
    line = str(line)
    same = not f or abs(f - 1) < 1e-9
    if same and not re.match(r"^\s*(?:ca\.\s*)?\d+\.\d", line, re.I):
        return line
    f = 1 if same else f
    m = _AMOUNT.match(line)
    if not m:
        return line
    try:
        fresh = m.group(1) + _format(_value(m.group(2)) * f)
        if m.group(3):
            fresh += "–" + _format(_value(m.group(3)) * f)
    except (ValueError, ZeroDivisionError, OverflowError):     # e.g. an absurdly long number
        return line
    return fresh + line[m.end():]


def _needed(mapping, scaled):
    """The ingredients each step needs, as text lines; what is too much for a sheet ends with “…” (the full list stands
    beside the steps)."""
    needs: list[list[str]] = []
    left = NEEDS_TEXT
    for m in mapping:
        lines: list[str] = []
        room = min(NEED_TEXT, left)
        for text in (t for t in (scaled[i] for i in m if i < len(scaled)) if t):
            if len(text) > room:
                lines.append("…")
                break
            lines.append(text)
            room -= len(text)
            left -= len(text)
        needs.append(lines)
    return needs


def sheet(r, servings=None, image=None, step_images=None):
    """Recipe (db.recipe) + chosen servings -> what is printed. image: JPEG bytes or None; step_images: per stored step
    JPEG bytes or None (the pictures of the steps are printed below their step)."""
    base = r.get("servings") or 4
    try:
        n = max(1, min(40, int(servings))) if servings not in (None, "") else base
    except (TypeError, ValueError):
        n = base
    f = n / base
    items = []
    scaled: list[str | None] = []
    for z in r.get("ingredients") or []:
        if ingredients.is_heading(z):
            items.append(("heading", str(z).lstrip("# ").strip()))
            scaled.append(None)
        else:
            items.append(("item", scale(z, f)))
            scaled.append(items[-1][1])
    # the steps as in the cooking mode: long ones split into parts, above each the ingredients it needs;
    # the picture of a stored step goes below its last part
    # a step with a picture stays a step (also a “Tipp:” one) – by the stored flags, as card and voice, even if reading
    # the picture failed now; pictures handed over directly count too
    keep = db.step_keep(r) | {i for i, v in enumerate(step_images or []) if v}
    view = ingredients.view_steps([str(x) for x in r.get("steps") or []], keep)
    texts = [t for t, _o in view]
    origin = [o for _t, o in view]
    mapped = ingredients.mapped_view([str(x) for x in r.get("steps") or []], keep)
    mapping = ingredients.step_mapping(r.get("ingredients") or [], mapped, r.get("title") or "") if texts else []
    needs = _needed(mapping, scaled)
    pictures = step_images or []
    step_pics = [pictures[o] if o < len(pictures) and (k + 1 == len(origin) or origin[k + 1] != o) else None
                 for k, o in enumerate(origin)]
    meta = [_("%d servings") % n]
    if r.get("minutes"):
        meta.append(_("%d min") % int(r["minutes"]))
    return {"title": str(r.get("title") or ""), "meta": " · ".join(meta), "servings": n, "ingredients": items,
            "steps": texts, "step_needs": needs, "source": str(r.get("source") or ""), "image": image, "step_images": step_pics,
            "info": ingredients.view_info([str(x) for x in r.get("steps") or []], keep),
            "tips": ingredients.view_tips([str(x) for x in r.get("steps") or []], keep)}


def _esc(t):
    return str(t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def html(s, language="de"):
    """The print sheet as HTML – the layout of the former print sheet of the card (fixed markup, only escaped text)."""
    image = ""
    if s.get("image"):
        image = '<img class="photo" src="data:image/jpeg;base64,%s">' % base64.b64encode(s["image"]).decode()
    items = "".join('<li class="g">%s</li>' % _esc(t) if kind == "heading" else "<li>%s</li>" % _esc(t)
                    for kind, t in s["ingredients"])
    n = len(s["steps"])

    def step(t, b, need, tips):
        above = '<div class="need">%s</div>' % _esc(_("For this: ") + " · ".join(need)) if need else ""
        below = '<img class="step" src="data:image/jpeg;base64,%s">' % base64.b64encode(b).decode() if b else ""
        hints = "".join('<div class="need">%s</div>' % _esc(_("Tip: ") + x) for x in tips)     # the tip under its step
        return '<li>%s<span class="txt">%s</span>%s%s</li>' % (above, _esc(t), hints, below)
    steps = "".join(step(t, b, need, tips) for t, b, need, tips in zip(s["steps"], s.get("step_images") or [None] * n,
                                                                       s.get("step_needs") or [[]] * n,
                                                                       s.get("tips") or [[]] * n, strict=False))
    info = "".join('<p class="info">%s</p>' % _esc(t) for t in s.get("info") or [])     # trivia below the steps
    footer = (_esc(_("Source: ")) + _esc(s["source"]) + " · " if s["source"] else "") + "Fooodie"
    return """<!doctype html><html lang="%s"><head><meta charset="utf-8"><title>%s</title><style>
  @page { size: A4; margin: 16mm 15mm; }
  html, body { background:#fff; }
  body { font: 11pt/1.45 "Liberation Sans", "DejaVu Sans", Arial, sans-serif; color:#111; margin:0; }
  h1 { font-size: 20pt; margin: 0 0 4pt; } .meta { color:#555; font-size: 9.5pt; margin-bottom: 10pt; }
  .photo { width: 100%%; max-height: 70mm; object-fit: cover; border-radius: 6pt; margin: 4pt 0 10pt; }
  .columns { display: grid; grid-template-columns: 34%% 1fr; gap: 14pt; }
  h2 { font-size: 12pt; margin: 0 0 6pt; border-bottom: 1px solid #ccc; padding-bottom: 3pt; }
  ul { padding-left: 14pt; margin: 0; } li { margin: 0 0 3pt; break-inside: avoid; }
  li.g { list-style: none; margin: 7pt 0 2pt -14pt; font-weight: 700; break-after: avoid; } li.g:first-child { margin-top: 0; }
  ol { list-style: none; padding-left: 16pt; margin: 0; counter-reset: st; } ol li { margin-bottom: 6pt; counter-increment: st; }
  .txt { display: block; position: relative; } .txt::before { content: counter(st) "."; position: absolute; left: -16pt; }
  .need { color:#555; font-size: 8.5pt; margin-bottom: 1pt; }
  .step { display: block; max-width: 100%%; max-height: 60mm; border-radius: 4pt; margin: 4pt 0 2pt; break-inside: avoid; }
  .info { color:#555; font-size: 9.5pt; margin: 6pt 0 0; }
  .footer { margin-top: 14pt; font-size: 8.5pt; color:#777; }
</style></head><body>
  <h1>%s</h1><div class="meta">%s</div>%s
  <div class="columns"><div><h2>%s</h2><ul>%s</ul></div><div><h2>%s</h2><ol>%s</ol>%s</div></div>
  <div class="footer">%s</div>
</body></html>""" % (_esc(language), _esc(s["title"]), _esc(s["title"]), _esc(s["meta"]), image, _esc(_("Ingredients")), items,
                     _esc(_("Method")), steps, info, footer)


def pdf(s, language="de"):
    """The sheet as an A4 PDF: Chromium in the app, otherwise the drawn pages."""
    if not runtime.integration():
        try:
            return _chromium_pdf(html(s, language))
        except (*_CHROMIUM_FAILS, *_playwright_error()) as e:          # the drawn pages are the fallback
            print("Print sheet: Chromium not usable (%s) – drawn pages instead" % str(e)[:200], flush=True)
    return images_pdf(pages(s, 150), 150)


# busy or no PDF, process start/timeout, broken answer, Playwright missing (direct mode)
_CHROMIUM_FAILS = (RuntimeError, OSError, ValueError, ImportError, subprocess.SubprocessError)


def _playwright_error():
    try:
        from playwright.sync_api import Error
    except ImportError:
        return ()
    return (Error,)


def _chromium_pdf(text):
    import recipe_import
    if not recipe_import.BROWSER.acquire(timeout=30):       # an import is running: do not wait for minutes
        raise RuntimeError("browser busy")
    try:
        if recipe_import.separated():
            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": "/home/pwuser", "LANG": "C.UTF-8",
                   "PLAYWRIGHT_BROWSERS_PATH": os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "/ms-playwright"),
                   "WS_NO_BUFFER_UTIL": "1", "WS_NO_UTF_8_VALIDATE": "1"}
            # our own script without a shell, as pwuser like the import browser; the temporary folder is its working folder
            with subprocess.Popen([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "print_run.py")],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=tempfile.gettempdir(),
                                  env=env, user="pwuser", group="pwuser", extra_groups=[],
                                  start_new_session=True) as p:      # its own group, ended with driver and browser like an import's
                try:
                    out, said = p.communicate(json.dumps({"html": text}), timeout=90)
                except BaseException:
                    recipe_import.browser_end(p)
                    raise
            a = json.loads(out or "{}")
            if "pdf" not in a:
                raise RuntimeError(a.get("error") or (said or "")[-300:] or "no PDF")
            return base64.b64decode(a["pdf"])
        return render_pdf(text)
    finally:
        recipe_import.BROWSER.release()


def render_pdf(text):
    """HTML -> PDF with Chromium (print_run.py or directly). The page loads nothing: the picture is inside as data: URL."""
    from playwright.sync_api import sync_playwright
    without = ("SUPERVISOR_TOKEN", "HASSIO_TOKEN", "GEMINI_KEY", "CLAUDE_KEY", "FOOODIE_PREFERENCES_KEY")
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--disable-gpu"], env={k: v for k, v in os.environ.items() if k not in without})
        try:
            ctx = b.new_context(java_script_enabled=False, service_workers="block", accept_downloads=False)      # F8: no downloads
            ctx.route("**/*", lambda route: route.abort() if not route.request.url.startswith("data:") else route.continue_())
            page = ctx.new_page()
            page.set_content(text, wait_until="load", timeout=30000)
            return page.pdf(format="A4", print_background=True, prefer_css_page_size=True)
        finally:
            b.close()


def images_pdf(images, dpi):
    """Page pictures -> a PDF (one JPEG per A4 page)."""
    objs = []

    def add(body):
        objs.append(body)
        return len(objs)

    pages_id = add(b"")
    kids = []
    for im in images:
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "JPEG", quality=82)
        data = buf.getvalue()
        w, h = im.size
        pic = add(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB /BitsPerComponent 8"
                  b" /Filter /DCTDecode /Length %d >>\nstream\n" % (w, h, len(data)) + data + b"\nendstream")
        draw = b"q %.2f 0 0 %.2f 0 0 cm /P Do Q" % (w * 72 / dpi, h * 72 / dpi)
        content = add(b"<< /Length %d >>\nstream\n" % len(draw) + draw + b"\nendstream")
        kids.append(add(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %.2f %.2f] /Resources << /XObject << /P %d 0 R >> >>"
                        b" /Contents %d 0 R >>" % (pages_id, w * 72 / dpi, h * 72 / dpi, pic, content)))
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


# ---------------------------------------------------------------- drawn pages (Pillow)
_FONT_FILES = {False: ["LiberationSans-Regular.ttf", "DejaVuSans.ttf", "NotoSans-Regular.ttf", "Arial.ttf", "arial.ttf"],
               True: ["LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf", "NotoSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"]}
_FONT_DIRS = ["/usr/share/fonts", "/usr/local/share/fonts", "C:/Windows/Fonts", "/Library/Fonts", "/System/Library/Fonts"]
_font_paths: dict[bool, str | None] = {}


def _font_path(bold):
    if bold not in _font_paths:
        found = None
        for d in _FONT_DIRS:
            for root, _dirs, files in os.walk(d) if os.path.isdir(d) else ():
                for name in _FONT_FILES[bold]:
                    if name in files:
                        found = found or os.path.join(root, name)
            if found:
                break
        _font_paths[bold] = found
    return _font_paths[bold]


def _font(size_px, bold=False):
    from PIL import ImageFont
    path = _font_path(bold)
    if path:
        try:
            return ImageFont.truetype(path, size_px)
        except OSError:
            pass
    return ImageFont.load_default(size_px)          # Pillow's own scalable font


class _Full(Exception):
    """The page limit is reached: nothing more is drawn."""


class _Pages:
    """A4 pages drawn at dpi; text in points like the HTML sheet. At most `most` pages: past them the drawing stops
    and `cut` is set (F1: a text of thousands of line breaks took a 6.5 MB page each until memory ran out)."""

    def __init__(self, dpi):
        from PIL import Image
        if not 0 < dpi <= 600:              # A4 at 600 dpi is 35 MP; more is never a real printer (F5)
            raise ValueError("dpi %r" % dpi)
        self._image = Image
        self.dpi = dpi
        self.size = (round(A4_PT[0] * dpi / 72), round(A4_PT[1] * dpi / 72))
        self.left, self.top = self.px(MARGIN_PT[0]), self.px(MARGIN_PT[1])
        self.right, self.bottom = self.size[0] - self.left, self.size[1] - self.top
        self.list = []
        self.most = max(4, min(MAX_PAGES, PAGE_MEMORY // (self.size[0] * self.size[1] * 4)))     # RGB: Pillow keeps 4 bytes a pixel
        self.cut = False
        self.new()

    def px(self, pt):
        return round(pt * self.dpi / 72)

    def new(self):
        from PIL import ImageDraw
        im = self._image.new("RGB", self.size, "white")
        self.list.append((im, ImageDraw.Draw(im)))
        return len(self.list) - 1

    def draw(self, n):
        if n >= self.most:
            self.cut = True
            raise _Full()
        while n >= len(self.list):
            self.new()
        return self.list[n][1]

    def images(self):
        """The pages; a cut sheet ends with “...” at the foot of its last page."""
        if self.cut:
            self.list[-1][1].text((self.right - self.px(12), self.bottom), "...", font=_font(self.px(11)), fill="#555555")
        return [im for im, _d in self.list]

    @staticmethod
    def _most(line, font, width):
        """More characters of this line than can ever fit the width: its narrowest character decides, with room
        for kerning, so that a check never has to measure the whole rest of a very long word (F2)."""
        narrow = min(font.getlength(c) for c in set(line))
        return int(width / max(narrow, 1.0) * 1.25) + 2

    @staticmethod
    def _cut(line, font, width, most):
        """How many characters of a too long word fit: searched in halves, and never among more than `most`
        characters – one word of 20000 letters took hours one character at a time (F2)."""
        lo, hi = 1, min(len(line) - 1, most)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if font.getlength(line[:mid]) <= width:
                lo = mid
            else:
                hi = mid - 1
        return lo

    def wrap(self, text, font, width):
        lines = []
        text = re.sub(r"\n(?:[^\S\n]*\n)+", "\n\n", str(text))       # runs of empty lines: one (as HTML shows them; F1)
        for para in text.split("\n"):
            line = ""
            for word in para.split(" "):
                probe = (line + " " + word) if line else word
                if font.getlength(probe) <= width or not line:
                    line = probe
                    most = 0                    # once known: only a piece of the rest is measured, never all of it
                    while len(line) > 1 and font.getlength(line[:most + 1] if most else line) > width:
                        most = most or self._most(line, font, width)          # one very long word: cut it
                        cut = self._cut(line, font, width, most)
                        lines.append(line[:cut])
                        line = line[cut:]
                else:
                    lines.append(line)
                    line = word
            lines.append(line)
        return lines


_Block = tuple[str | bytes, float, bool, str | None, float, float, float, str | None]


def _column(p, pos, x, width, blocks):
    """Place blocks [(text, size_pt, bold, color, indent_pt, before_pt, after_pt, marker)] from pos=(page, y) on;
    past the page limit the column ends there (the rest is not drawn)."""
    try:
        return _place(p, pos, x, width, blocks)
    except _Full:
        return p.most - 1, p.bottom


def _place(p, pos, x, width, blocks):
    page, y = pos
    for text, size, bold, color, indent, before, after, marker in blocks:
        if marker == "image":                    # a step picture below its step: at most column wide and 60 mm high
            pic = None                           # a broken picture: the step goes without
            with runtime.keep_going():
                import recipe_import             # pixel limits and draft() as at import: a stored file may be any picture (F26)
                in_ = recipe_import.image_small(text, 1600)
                in_.thumbnail((width - p.px(indent), p.px(170)))
                pic = in_
            if pic is None:
                continue
            y += p.px(before)
            if y + pic.height > p.bottom:
                page, y = page + 1, p.top
            p.draw(page)
            p.list[page][0].paste(pic, (x + p.px(indent), y))
            y += pic.height + p.px(after)
            continue
        font = _font(p.px(size), bold)
        step = p.px(size * 1.45)
        lines = p.wrap(text, font, width - p.px(indent))
        y += p.px(before)
        if y + step * min(2, len(lines)) > p.bottom:          # never a lone first line at the page end
            page, y = page + 1, p.top
        for i, line in enumerate(lines):
            if y + step > p.bottom:
                page, y = page + 1, p.top
            d = p.draw(page)
            if i == 0 and marker == "box":                    # check box of the shopping list
                b = p.px(size * 0.75)
                d.rectangle((x, y + p.px(size * 0.3), x + b, y + p.px(size * 0.3) + b), outline=color, width=max(1, p.px(0.6)))
            elif i == 0 and marker:
                d.text((x, y), marker, font=font, fill=color)
            d.text((x + p.px(indent), y), line, font=font, fill=color)
            y += step
        y += p.px(after)
    return page, y


def pages(s, dpi=150):
    """The sheet drawn on A4 pages (Pillow images): title, meta, picture, ingredients | steps, source."""
    p = _Pages(dpi)
    width = p.right - p.left
    page, y = _column(p, (0, p.top), p.left, width, [(s["title"], 20, True, "#111111", 0, 0, 4, None),
                                                      (s["meta"], 9.5, False, "#555555", 0, 0, 10, None)])
    if s.get("image"):
        with runtime.keep_going():               # a broken picture: the sheet without it
            from PIL import ImageOps
            import recipe_import                 # pixel limits and draft() as at import (F26, F51)
            pic = recipe_import.image_small(s["image"], 1600)
            box = (width, min(p.px(198), round(width * pic.height / max(1, pic.width))))      # at most 70 mm high
            pic = ImageOps.fit(pic, box)
            at, top = (page + 1, p.top) if y + box[1] > p.bottom else (page, y)
            try:
                p.draw(at)
            except _Full:                        # past the page limit: the sheet goes on without the picture (no traceback)
                pass
            else:
                p.list[at][0].paste(pic, (p.left, top + p.px(4)))
                page, y = at, top + box[1] + p.px(14)
    gap = p.px(14)
    left_w = round((width - gap) * 0.34)
    right_x, right_w = p.left + left_w + gap, width - left_w - gap
    def head(t):
        return [(t, 12, True, "#111111", 0, 0, 6, None)]

    items: list[_Block] = [(t, 11, True, "#111111", 0, 7 if i else 0, 2, None) if kind == "heading" else (t, 11, False, "#111111", 14, 0, 3, "•")
             for i, (kind, t) in enumerate(s["ingredients"])]
    steps: list[_Block] = []
    n = len(s["steps"])
    for i, (t, b, need, tips) in enumerate(zip(s["steps"], s.get("step_images") or [None] * n, s.get("step_needs") or [[]] * n,
                                               s.get("tips") or [[]] * n, strict=False)):
        if need:                                 # what this step needs, small above it (as in the cooking mode)
            steps.append((_("For this: ") + " · ".join(need), 8.5, False, "#555555", 16, 0, 1, None))
        steps.append((t, 11, False, "#111111", 16, 0, 2 if b or tips else 6, "%d." % (i + 1)))
        for k, x in enumerate(tips):             # the tip small under its step
            steps.append((_("Tip: ") + x, 9.5, False, "#555555", 16, 0, 2 if b or k + 1 < len(tips) else 6, None))
        if b:
            steps.append((b, 0, False, None, 16, 2, 8, "image"))
    for t in s.get("info") or []:               # trivia below the steps
        steps.append((t, 9.5, False, "#555555", 16, 4, 4, None))
    end_left = _column(p, (page, y), p.left, left_w, head(_("Ingredients")) + items)
    end_right = _column(p, (page, y), right_x, right_w, head(_("Method")) + steps)
    for x, w in ((p.left, left_w), (right_x, right_w)):        # the line under both headings
        p.draw(page).line((x, y + p.px(16), x + w, y + p.px(16)), fill="#cccccc", width=max(1, p.px(0.75)))
    page, y = max(end_left, end_right)
    footer = (_("Source: ") + s["source"] + " · " if s["source"] else "") + "Fooodie"
    if y + p.px(8 + 8.5 * 1.45) <= p.bottom:                     # no extra sheet just for the source line
        _column(p, (page, y), p.left, width, [(footer, 8.5, False, "#777777", 0, 8, 0, None)])
    return p.images()


def list_pages(title, items, date_text="", dpi=150):
    """The shopping list drawn on A4 pages: title, date, one box per entry with its note below."""
    p = _Pages(dpi)
    width = p.right - p.left
    page, y = _column(p, (0, p.top), p.left, width, [(title, 22, True, "#111111", 0, 0, 2, None),
                                                      (date_text, 10, False, "#555555", 0, 0, 12, None)])
    blocks: list[_Block] = []
    for text, note in items:
        text, note = (re.sub(r"\s+", " ", str(t or ""))[:LIST_TEXT] for t in (text, note))   # no line breaks, 300 characters: a few lines, not a book (F38)
        blocks.append((text, 13, False, "#111111", 20, 0, 0 if note else 6, "box"))
        if note:
            blocks.append((note, 8, False, "#777777", 20, 0, 6, None))
    _column(p, (page, y), p.left, width, blocks)
    return p.images()


__all__ = ["scale", "sheet", "html", "pdf", "pages", "list_pages", "images_pdf", "render_pdf"]
