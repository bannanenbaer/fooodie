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
import datetime
import decimal
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable
from typing import Any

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
NEEDS_TEXT = 300_000                # long step has many parts, and each would name all of them again
LIST_TEXT = 300                     # characters of one shopping-list entry or note that are drawn, wrapped to the column (F38)


# ---------------------------------------------------------------- servings (the same rules as _scale in card.js)
_FRACTIONS = {"½": 0.5, "⅓": 1 / 3, "⅔": 2 / 3, "¼": 0.25, "¾": 0.75, "⅛": 0.125}
_NUMBER = "(" + ingredients.MIXED + r"|\d+[.,]\d+|\d+\s*/\s*\d+|\d+\s*[½⅓⅔¼¾⅛]|\d+|[½⅓⅔¼¾⅛])"
_AMOUNT = re.compile(r"^(\s*(?:ca\.|circa|etwa|ungefähr|ggf\.)?\s*)" + _NUMBER
                     + r"(?:(\s*(?:[-–‑‒−]|bis|to|oder|or|o|ou)\s*)" + _NUMBER + ")?", re.I)


def _value(t: str, small: bool) -> float:
    """small: the unit after it is a small one – “1.000 g” is a thousand, “1.250 kg” one and a quarter."""
    t = t.strip()
    if small and re.match(r"^[1-9]\d{0,2}\.\d{3}$", t):
        t = t.replace(".", "")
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


def _round(x: float) -> int:
    """A half goes up, as in the card: half of 45 g is 23 g on both (Python's round makes it 22)."""
    return math.floor(x + 0.5)


def _format(x: float) -> str:
    if x >= 20:
        return str(_round(x))
    if 0 < x < 0.2:                                  # half of 0.1 g saffron: not “0”
        digits = decimal.Context(prec=1 if x < 0.01 else 2, rounding=decimal.ROUND_HALF_UP)
        return format(digits.create_decimal_from_float(x), "f").rstrip("0").replace(".", ",")
    quarter, third = _round(x * 4) / 4, _round(x * 3)
    if x < 3 and third % 3 and abs(x - third / 3) < 0.02:
        return (str(third // 3) if third // 3 else "") + ("⅓" if third % 3 == 1 else "⅔")
    if abs(x - quarter) > 0.06:
        return ("%g" % (_round(x * 10) / 10)).replace(".", ",")
    whole = int(quarter)
    rest = {0.25: "¼", 0.5: "½", 0.75: "¾"}.get(round(quarter - whole, 2), "")
    return ((str(whole) if whole else "") + rest) or "0"


def _exact(x: float) -> str:
    """The amount to buy: “0,2”, where a cook reads “¼”."""
    if 0 < x < 0.01:                                 # three places would make it “0”
        return format(decimal.Context(prec=3).create_decimal_from_float(x), "f").rstrip("0").replace(".", ",")
    return ("%.3f" % x).rstrip("0").rstrip(".").replace(".", ",")


def scale(line: str, f: float | None, number: Callable[[float], str] = _format) -> str:
    """“2 EL Öl” at factor 1.5 -> “3 EL Öl”; only the amount at the start of the line changes, written by number."""
    line = str(line)
    same = not f or abs(f - 1) < 1e-9
    if same and not re.match(r"^\s*(?:ca\.\s*)?\d+\.\d", line, re.I):
        return line
    factor = 1.0 if same or f is None else f
    m = _AMOUNT.match(line)
    if not m:
        return line
    small = not ingredients.LARGE_UNIT.match(line[m.end():])
    try:
        fresh = m.group(1) + number(_value(m.group(2), small) * factor)
        if m.group(4):                 # a range keeps its dash, a choice its word: “2 or 4 eggs” → “4 or 8”
            between = m.group(3)
            fresh += "–" if re.fullmatch(r"\s*(?:[-–‑‒−]|bis|to)\s*", between, re.I) else between
            fresh += number(_value(m.group(4), small) * factor)
    except (ValueError, ZeroDivisionError, OverflowError):     # e.g. an absurdly long number
        return line
    return fresh + line[m.end():]


def to_buy(line: str, f: float) -> str:
    """The line at this factor for the shopping list: not rounded as for cooking."""
    return scale(line, f, _exact)


def _needed(mapping: list[list[int]], scaled: list[Any], marks: list[str]) -> list[list[str]]:
    """The ingredients each step needs, as text lines; what is too much for a sheet ends with “…” (the full list stands
    beside the steps). marks: the allergy mark of each ingredient, or "" – “…” has it for one that is left out."""
    needs: list[list[str]] = []
    left = NEEDS_TEXT
    for m in mapping:
        lines: list[str] = []
        room = min(NEED_TEXT, left)
        named = [i for i in m if i < len(scaled) and scaled[i]]
        for k, i in enumerate(named):
            text = str(scaled[i]) + marks[i]
            if len(text) > room:
                lines.append("…" + next((marks[j] for j in named[k:] if marks[j]), ""))
                break
            lines.append(text)
            room -= len(text)
            left -= len(text)
        needs.append(lines)
    return needs


def _allergy_mark(marked: dict[str, Any], part: str, i: int) -> str:
    """“ ⚠ allergy” behind a line somebody in the family must not eat, else nothing. The sign stays with its word."""
    return _(" ⚠ allergy").replace("⚠ ", "⚠\u00a0") if i in marked[part] else ""


def _allergy_notes(marks: dict[str, Any]) -> list[tuple[str, bool]]:
    """The lines under the title about allergies, and whether they are warnings (bold). Always with the date: a sheet
    without a mark is not safe for ever."""
    notes = []
    if marks.get("read_partly"):
        notes.append((_("⚠ The ingredients were not read completely – please compare them with the original."), True))
    if marks.get("more"):
        notes.append((_("⚠ not suitable for everyone (allergy)"), True))
    if marks.get("unknown"):
        unchecked = _("⚠ Allergies cannot be fully checked right now – please check the ingredients yourself.")
        notes.append((unchecked, True))
    today = datetime.date.today().strftime("%d.%m.%Y")
    # each one key of the language files, so in one piece
    named = any(marks.get(part) for part in ingredients.MARKED_PARTS)
    explained = ("⚠ allergy: someone in the family must not eat this. As of %s – allergies can change, "
                 "always check the ingredients yourself.") if named else \
        "Allergies as of %s – they can change, always check the ingredients yourself."
    return [*notes, (_(explained) % today, False)]


def sheet(r, servings=None, image=None, step_images=None):
    """Recipe (db.recipe) + chosen servings -> what is printed. image: JPEG bytes or None; step_images: per stored step
    JPEG bytes or None (the pictures of the steps are printed below their step). r["allergy"]: preferences.marks."""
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
    stored = [str(x) for x in r.get("steps") or []]
    view = ingredients.view_fields(stored, keep)
    texts, origin = view["view_steps"], view["view_origin"]
    mapped = ingredients.mapped_view(stored, keep)
    mapping = ingredients.step_mapping(r.get("ingredients") or [], mapped, r.get("title") or "") if texts else []
    marks = r.get("allergy") or {"unknown": True}
    marked = {part: marks.get(part) or [] for part in ingredients.MARKED_PARTS}
    needs = _needed(mapping, scaled, [_allergy_mark(marked, "ingredients", i) for i in range(len(scaled))])
    pictures = step_images or []
    step_pics = [pictures[o] if o < len(pictures) and (k + 1 == len(origin) or origin[k + 1] != o) else None
                 for k, o in enumerate(origin)]
    meta = [_("%d servings") % n]
    if r.get("minutes"):
        meta.append(_("%d min") % int(r["minutes"]))
    return {"title": str(r.get("title") or ""), "meta": " · ".join(meta), "servings": n, "ingredients": items,
            # the printed footer is escaped text, never a link, so it shows the source as typed (a web address or plain words)
            "steps": texts, "step_needs": needs, "source": str(r.get("source_text") or r.get("source") or ""), "image": image, "step_images": step_pics,
            "info": view["view_info"], "tips": view["view_tips"],
            "marked": marked, "allergy_notes": _allergy_notes(marks)}


def _esc(t):
    return str(t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


# drawn, not written: a font without the sign prints an empty box, and the warning must not depend on the fonts
_SIGN = ('<svg viewBox="0 0 20 18"><path d="M10 1.5 19 17H1zM10 7v5m0 1.5v1.5" fill="none" '
         'stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>')


def _with_sign(text: str) -> str:
    """Escaped, with the sign drawn. It keeps its word on the line: a line may end at a picture, whatever follows it."""
    parts = re.split(r"⚠(\s?\S{0,20})", text)               # every second one stands behind a sign
    return "".join('<span class="sign">%s%s</span>' % (_SIGN, _esc(part)) if i % 2 else _esc(part)
                   for i, part in enumerate(parts))


def html(s, language="de"):
    """The print sheet as HTML – the layout of the former print sheet of the card (fixed markup, only escaped text)."""
    image = ""
    if s.get("image"):
        image = '<img class="photo" src="data:image/jpeg;base64,%s">' % base64.b64encode(s["image"]).decode()

    def mark(part: str, i: int) -> str:
        return "<b>%s</b>" % _with_sign(_allergy_mark(s["marked"], part, i)) if i in s["marked"][part] else ""
    items = "".join('<li%s>%s%s</li>' % (' class="g"' if kind == "heading" else "", _esc(t), mark("ingredients", i))
                    for i, (kind, t) in enumerate(s["ingredients"]))
    n = len(s["steps"])

    def step(i: int, text: str, image: bytes | None, need: list[str], tips: list[str]) -> str:
        above = '<div class="need">%s</div>' % _with_sign(_("For this: ") + " · ".join(need)) if need else ""
        below = '<img class="step" src="data:image/jpeg;base64,%s">' % base64.b64encode(image).decode() if image else ""
        hints = "".join('<div class="need">%s</div>' % _esc(_("Tip: ") + x) for x in tips)     # the tip under its step
        return '<li>%s<span class="txt">%s%s</span>%s%s</li>' % (above, _esc(text), mark("steps", i), hints, below)
    parts = zip(s["steps"], s.get("step_images") or [None] * n, s.get("step_needs") or [[]] * n,
                s.get("tips") or [[]] * n, strict=False)
    steps = "".join(step(i, *part) for i, part in enumerate(parts))
    info = "".join('<p class="info">%s%s</p>' % (_esc(line), mark("info", i))      # trivia below the steps
                   for i, line in enumerate(s.get("info") or []))
    notes = "".join('<div class="meta">%s</div>' % ("<b>%s</b>" if warns else "%s") % _with_sign(note)
                    for note, warns in s["allergy_notes"])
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
  .sign { white-space: nowrap; } .sign svg { height: .8em; vertical-align: -.05em; }
  .footer { margin-top: 14pt; font-size: 8.5pt; color:#777; }
</style></head><body>
  <h1>%s</h1><div class="meta">%s</div>%s%s
  <div class="columns"><div><h2>%s</h2><ul>%s</ul></div><div><h2>%s</h2><ol>%s</ol>%s</div></div>
  <div class="footer">%s</div>
</body></html>""" % (_esc(language), _esc(s["title"]), _esc(s["title"]), _esc(s["meta"]), notes, image,
                     _esc(_("Ingredients")), items,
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


def _write(draw: Any, x: float, y: float, text: str, font: Any, color: str | None) -> None:
    """One line of text; the warning sign is drawn, as the fonts of a system often lack it (an empty box in print)."""
    for i, part in enumerate(text.split("⚠")):
        if i:
            wide = font.getlength("⚠")               # as wide as the line was measured with it
            middle, top, foot = x + wide / 2, y + font.size * 0.25, y + font.size * 0.95
            stroke = max(1, round(font.size / 14))
            # a line, no polygon: for the outline of one Pillow makes a mask of the whole page, for each sign
            corners = ((x + wide * 0.92, foot), (middle, top), (x + wide * 0.08, foot))
            draw.line(((middle, foot), *corners, (middle, foot)), fill=color, width=stroke, joint="curve")
            for start, end in ((0.25, 0.48), (0.55, 0.6)):          # the stroke and the dot of the “!”
                draw.line((middle, top + font.size * start, middle, top + font.size * end), fill=color, width=stroke)
            x += wide
        part = part.replace("\u00a0", " ")            # not in every font either; the line is already wrapped
        draw.text((x, y), part, font=font, fill=color)
        x += font.getlength(part)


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
            _write(d, x + p.px(indent), y, line, font, color)
            y += step
        y += p.px(after)
    return page, y


def pages(s, dpi=150):
    """The sheet drawn on A4 pages (Pillow images): title, meta, picture, ingredients | steps, source."""
    p = _Pages(dpi)
    width = p.right - p.left
    page, y = _column(p, (0, p.top), p.left, width, [(s["title"], 20, True, "#111111", 0, 0, 4, None),
                                                      (s["meta"], 9.5, False, "#555555", 0, 0, 4, None),
                                                      *((note, 9.5, warns, "#555555", 0, 0, 4, None)
                                                        for note, warns in s["allergy_notes"])])
    y += p.px(6)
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

    marked = s["marked"]
    items: list[_Block] = []
    for i, (kind, line) in enumerate(s["ingredients"]):
        allergy = _allergy_mark(marked, "ingredients", i)
        items.append((line + allergy, 11, True, "#111111", 0, 7 if i else 0, 2, None) if kind == "heading" else
                     (line + allergy, 11, bool(allergy), "#111111", 14, 0, 3, "•"))
    steps: list[_Block] = []
    n = len(s["steps"])
    for i, (t, b, need, tips) in enumerate(zip(s["steps"], s.get("step_images") or [None] * n, s.get("step_needs") or [[]] * n,
                                               s.get("tips") or [[]] * n, strict=False)):
        if need:                                 # what this step needs, small above it (as in the cooking mode)
            steps.append((_("For this: ") + " · ".join(need), 8.5, False, "#555555", 16, 0, 1, None))
        text = t + _allergy_mark(marked, "steps", i)
        steps.append((text, 11, False, "#111111", 16, 0, 2 if b or tips else 6, "%d." % (i + 1)))
        for k, x in enumerate(tips):             # the tip small under its step
            steps.append((_("Tip: ") + x, 9.5, False, "#555555", 16, 0, 2 if b or k + 1 < len(tips) else 6, None))
        if b:
            steps.append((b, 0, False, None, 16, 2, 8, "image"))
    for i, t in enumerate(s.get("info") or []):  # trivia below the steps
        steps.append((t + _allergy_mark(marked, "info", i), 9.5, False, "#555555", 16, 4, 4, None))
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
