# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Get text from photos (recipe book) and PDFs – locally, without a cloud.

Photos: Tesseract (German) after a short preparation (rotate by EXIF, greyscale, contrast, enlarge if needed).
PDFs: embedded text first (pdftotext); if there is hardly any text (scan), the pages are rendered as images and recognised.
Without these programs (Home Assistant integration) PDFs are read with pypdf (pure Python): the embedded text, and for
scans the embedded page images, which then go to the image model of the AI – photos go to the AI directly.
"""
import base64
import collections
import contextlib
import contextvars
import functools
import glob
import io
import os
import re
import struct
import subprocess
import tempfile
import threading
import time
import typing

import pathlib
import recipe_text
import runtime
from i18n import _

MAX_PAGES = 6


class OutputTooLarge(RuntimeError):
    """A helper program printed more than _run takes."""


class ToolFailed(RuntimeError):
    """A helper program ended with an error of its own (for the log, not for the person)."""


class TooSlow(subprocess.TimeoutExpired):
    """A helper program was stopped at its time limit: says so without the command and its paths."""

    def __str__(self):
        return _('Reading took too long – please try a smaller file or fewer pages.')


def _run(command, timeout=180, max_output=2 * 1024 * 1024):
    """Helper program with a time limit and a cap on what it prints (a crafted PDF can make pdfimages -list
    print hundreds of MB – that must not end up in the memory of the server)."""
    import shutil
    import threading
    if shutil.which("prlimit"):        # helper programs: at most 1.5 GB of memory and 200 MB per written file
        command = ["prlimit", "--as=1610612736", "--fsize=209715200", "--"] + list(command)
    with tempfile.TemporaryFile() as err:
        pr = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=err)  # fixed helper programs, list arguments, no shell
        out = typing.cast(typing.IO[bytes], pr.stdout)      # stdout=PIPE: always set
        late: list[int] = []

        def expire():
            late.append(1)
            pr.kill()
        timer = threading.Timer(timeout, expire)
        timer.start()
        parts, size, too_much = [], 0, False
        try:
            while True:
                b = out.read(65536)
                if not b:
                    break
                size += len(b)
                if size > max_output:
                    too_much = True
                    pr.kill()
                    break
                parts.append(b)
            out.close()
            code = pr.wait()
        finally:
            timer.cancel()
            if pr.poll() is None:
                pr.kill()
                pr.wait()
        if too_much:
            raise OutputTooLarge("%s: output too large" % command[0])
        if late:
            raise TooSlow(command, timeout)
        if code != 0:
            err.seek(0)
            raise ToolFailed("%s: %s" % (command[0], err.read(300).decode(errors="replace")))
        return b"".join(parts)


FULL_DECODE_PIXELS = 20_000_000    # pictures decoded at full size (not JPEG): 80 MB as RGBA at most
JPEG_PIXELS = 60_000_000           # JPEG is read already scaled down (draft)
# What a multi-scan (progressive) JPEG needs whatever draft() asks for: libjpeg keeps the coefficients of the whole
# picture, two bytes a sample – 50 MP as cameras and sites save it (4:2:0), 25 MP with full colour (4:4:4)
JPEG_COEFFICIENTS = 150_000_000
JPEG_SCANS = 100                   # real progressive files have about 10; every scan walks the whole picture once more
JPEG_SEGMENTS = 5_000              # tables, metadata and scans of one file
# what phones, browsers and recipe sites use. Not TIFF, ICO, ICNS …: what they unpack to is not what their header says
PICTURE_FORMATS = ("JPEG", "PNG", "WEBP", "GIF", "AVIF", "BMP")
_JPEG_MARKER = re.compile(rb"\xff([^\x00\xff\xd0-\xd7])", re.S)       # not a stuffed FF 00, a fill byte or a restart marker


def jpeg_check(data):
    """ValueError for a JPEG whose decoding would cost far more than its size says (memory for the coefficients of a
    multi-scan picture, time for thousands of scans). Walks the markers only, nothing is decoded; other data: nothing."""
    if not data.startswith(b"\xff\xd8"):
        return
    pos, segments, scans, samples, parts, several = 2, 0, 0, 0.0, 0, False
    while m := _JPEG_MARKER.search(data, pos):
        code, pos = m.group(1)[0], m.end()
        segments += 1
        if segments > JPEG_SEGMENTS:
            raise ValueError("image too large")
        if code == 0xD9:                                  # end of the picture: what follows (a phone's video) is not read
            break
        if code < 0xC0 or code == 0xD8:                   # these have no length
            continue
        body = data[pos + 2:pos + 32]
        if 0xC0 <= code <= 0xCF and code not in (0xC4, 0xC8, 0xCC) and len(body) == 30:      # the frame: size and colours
            sampling = [(b >> 4, b & 15) for b in body[7:7 + 3 * min(body[5], 4):3]]
            most = max([h for h, _v in sampling] + [1]) * max([v for _h, v in sampling] + [1])
            samples = max(samples, int.from_bytes(body[1:3], "big") * int.from_bytes(body[3:5], "big")
                          * sum(h * v for h, v in sampling) / most)
            parts, several = body[5], several or code in (0xC2, 0xC6, 0xCA, 0xCE)
        elif code == 0xDA:
            scans += 1
            several = several or body[:1] < bytes([parts])        # a scan without all colours: more follow
        if scans > JPEG_SCANS or several and 2 * samples > JPEG_COEFFICIENTS:
            raise ValueError("image too large")
        pos += max(2, int.from_bytes(data[pos:pos + 2], "big"))


@contextlib.contextmanager
def damaged():
    """Pillow has no single error for damaged data: AVIF ends in a RuntimeError or a SyntaxError. All become an OSError, as
    for the other formats, so the callers can tell a picture that cannot be read from a program that failed."""
    try:
        yield
    except (RuntimeError, SyntaxError) as e:
        raise OSError("damaged picture: %s" % e) from e


def upright(in_):
    """The decoded picture turned as its EXIF data says, itself if there is nothing to turn. Only the orientation is read:
    ImageOps.exif_transpose also writes the rest anew, and broken EXIF data ended there in errors of many kinds. A picture
    whose orientation cannot be read stays as it is – its pixels are fine."""
    from PIL import Image
    turn = Image.Transpose
    try:
        how = {2: turn.FLIP_LEFT_RIGHT, 3: turn.ROTATE_180, 4: turn.FLIP_TOP_BOTTOM, 5: turn.TRANSPOSE, 6: turn.ROTATE_270,
               7: turn.TRANSVERSE, 8: turn.ROTATE_90}.get(in_.getexif().get(0x0112))
    except (SyntaxError, struct.error, LookupError, ValueError, TypeError, AttributeError, OSError):
        return in_
    return in_ if how is None else in_.transpose(how)


def open_picture(data, most=None, formats=PICTURE_FORMATS):
    """Open a picture from outside (bytes or a path) – the one way for all of them. Only formats that decode to the size
    their header states; JPEG up to JPEG_PIXELS, anything else up to `most` (FULL_DECODE_PIXELS), and see jpeg_check.
    ValueError: too large, OSError: not a picture (of these formats)."""
    from PIL import Image
    raw = bytes(data) if isinstance(data, (bytes, bytearray)) else pathlib.Path(data).read_bytes()
    jpeg_check(raw)
    try:
        with damaged():
            in_: Image.Image = Image.open(io.BytesIO(raw), formats=formats)
    except Image.DecompressionBombError:
        raise ValueError("image too large") from None
    # MPO: a JPEG with further pictures behind the first one (phones)
    if in_.width * in_.height > (JPEG_PIXELS if in_.format in ("JPEG", "MPO") else most or FULL_DECODE_PIXELS):
        in_.close()
        raise ValueError("image too large")
    return in_


def _prepare(path, target):
    from PIL import ImageOps
    in_ = open_picture(path, 60_000_000)
    in_.draft("L", draft_size(in_, 4000))
    # what is decoded in full: one byte a pixel ("1" and "P" too, and convert("L") stays at one) up to 60 MP, anything
    # else (RGB PNG, CMYK, ...) only up to FULL_DECODE_PIXELS – a 60 MP PNG was half a GB (scan 2026-12-19 F19)
    if in_.width * in_.height > (60_000_000 if in_.mode in ("1", "L", "P") else FULL_DECODE_PIXELS):
        in_.close()
        raise ValueError("image too large")
    with damaged():
        in_.load()
    in_ = upright(in_)                               # no second full copy of one that needs no turning (F19)
    in_ = in_.convert("L")
    if max(in_.size) < 1800:                         # enlarge small photos, Tesseract likes ~300 dpi
        f = 1800 / max(in_.size)
        in_ = in_.resize((int(in_.width * f), int(in_.height * f)))
    if max(in_.size) > 4000:
        in_.thumbnail((4000, 4000))
    ImageOps.autocontrast(in_, cutoff=1).save(target)


def ocr_available():
    """Tesseract and the poppler tools come with the app image – the integration has none of them."""
    import runtime
    return not runtime.integration()


def ocr_image(path):
    with tempfile.TemporaryDirectory() as t:
        png = os.path.join(t, "page.png")
        _prepare(path, png)
        return _run(["tesseract", png, "stdout", "-l", "eng+deu", "--psm", "3"]).decode("utf-8", "replace")


def too_much_text(most=recipe_text.TEXT_LIMIT):
    """The error for a text no recipe has – said, not cut: a part left out could be the one with the allergen."""
    return RuntimeError(_("This is too much text for one recipe (more than %d characters) – please give only the recipe itself.") % most)


def _for_one_recipe(text):
    """The text of a PDF, refused when it is more than one recipe has (the blanks that keep its columns apart do not count)."""
    if len(re.sub(r"[ \t]{2,}", " ", text)) > recipe_text.TEXT_LIMIT:
        raise too_much_text()
    return text


class PdfText(str):
    """The text of a PDF; whole: False when it has more pages than were read (MAX_PAGES), or one of them may hold more
    than was read: it could not be read, or it is a picture among pages with text."""
    whole = True

    @classmethod
    def of(cls, text, whole):
        t = cls(text)
        t.whole = whole
        return t


PAGE_TEXT_MIN = 120                 # characters: a page with fewer has a heading, its number, the line of an app
PICTURE_MIN = 100_000               # pixels: smaller pictures on a page with little text are logos, no page of a book


def _little(text):
    """Too little text for the page (or PDF) to be made of text; the blanks that keep columns apart do not count."""
    return len(" ".join((text or "").split())) < PAGE_TEXT_MIN


def _pypdf_errors():
    """What pypdf raises for a PDF it cannot read; nothing if it is not there."""
    try:
        from pypdf.errors import PyPdfError
    except ImportError:
        return ()
    return (PyPdfError,)


def pdf_text(path):
    """-> (PdfText, page_images[]) – page images only for scanned PDFs (for the image model and the recipe picture)."""
    try:
        return _pdf_text(path) if ocr_available() else _pdf_text_pure(path)
    except (ToolFailed, *_pypdf_errors()) as e:
        print("PDF: %s" % e, flush=True)
        if type(e).__name__ == "LimitReachedError":            # (of pypdf: too large, not broken)
            raise too_much_text() from e
        raise RuntimeError(_('This PDF cannot be read – it is damaged or protected with a password.')) from e


def _pdf_text(path):
    """With poppler; a scan is read by text recognition."""
    try:          # one page more than is read: is there one? pdftotext ends each page with a form feed
        printed = _run(["pdftotext", "-layout", "-l", str(MAX_PAGES + 1), path, "-"]).decode("utf-8", "replace").split("\f")
    except OutputTooLarge:
        raise too_much_text() from None
    text, whole = "\n".join(printed[:MAX_PAGES]), len(printed) <= MAX_PAGES + 1
    if not _little(text):
        printed = printed[:-1][:MAX_PAGES]
        short = {n for n, page in enumerate(printed, 1) if _little(page)}
        scanned = short and short & _picture_pages(path, short)
        if not scanned or len(short) < len(printed):          # (else a scan with a printed line on each page)
            return PdfText.of(_for_one_recipe(text), whole and not scanned), []
    import shutil
    folder = tempfile.mkdtemp(prefix="pdf_")
    done = False
    try:          # fixed pixel size instead of dpi: a huge page is not rendered huge
        _run(["pdftoppm", "-scale-to", "2400", "-l", str(MAX_PAGES), "-png", path, os.path.join(folder, "s")])
        pages = sorted(glob.glob(os.path.join(folder, "s*.png")))
        texts = [ocr_image(s) for s in pages]
        whole = whole and all(t.strip() or _blank(s) for s, t in zip(pages, texts, strict=True))
        text = _for_one_recipe("\n\n".join(texts))
        done = True
    finally:
        if not done:
            shutil.rmtree(folder, ignore_errors=True)
    return PdfText.of(text, whole), pages        # the caller deletes the folder (_from_files)


def _blank(path):
    """A scanned page with nothing on it, such as the back of a sheet (its edges may have shadows)."""
    from PIL import Image
    with Image.open(path, formats=("PNG",)) as in_:
        small = in_.convert("L").resize((100, 100), Image.Resampling.BOX).crop((5, 5, 95, 95))
    shades = [shade for shade, count in enumerate(small.histogram()) if count]
    return shades[-1] - shades[0] < 16


def _picture_pages(path, default):
    """The numbers of the pages whose pictures may hold words (poppler); default if that cannot be found out."""
    try:
        printed = _run(["pdfimages", "-list", "-l", str(MAX_PAGES), path], timeout=60)
    except (RuntimeError, OSError, subprocess.SubprocessError):
        return default
    pixels: collections.Counter[int] = collections.Counter()
    for line in printed.decode("utf-8", "replace").splitlines()[2:]:
        number, _no, kind, width, height = (line.split() + [""] * 5)[:5]
        if number.isdigit() and kind != "smask":              # (the transparency of the picture before it)
            pixels[int(number)] += int(width) * int(height) if width.isdigit() and height.isdigit() else PICTURE_MIN
    return {number for number, size in pixels.items() if size >= PICTURE_MIN}


def pdf_image(path):
    """Largest embedded photo of the PDF (e.g. the recipe photo) -> path or None.
    Small images (logos, icons) and very narrow strips are skipped."""
    import shutil
    from PIL import Image
    folder = tempfile.mkdtemp(prefix="pdfimage_")
    try:
        best = _pdf_image(path, folder, Image) if ocr_available() else _pdf_images_pure(path, folder, Image, best_only=True)
        if not best:
            return None
        fd, target = tempfile.mkstemp(prefix="pdf_photo_", suffix=".png")     # rescue it from the folder that is about to be deleted
        os.close(fd)
        shutil.copyfile(best, target)
        return target
    finally:
        shutil.rmtree(folder, ignore_errors=True)       # pdfimages can write very many images – leave nothing behind


PHOTO_LOOKS = 5000          # so many pictures (and forms) of a PDF are looked at for one the size of a photo
PHOTO_FAILS = 20            # and so many of them (or pages) may be broken


def pdf_photo_left(path: str) -> bool:
    """pdf_image() found nothing to take: does the PDF have a picture the size of a photo all the same? Only what the
    PDF states about its pictures is read, none is decoded."""
    with runtime.keep_going():
        return _photo_listed(path) if ocr_available() else _photo_stated(path)
    return False


def _photo_sized(w: int, h: int) -> bool:
    """No logo, no icon, no narrow strip."""
    return w >= 300 and h >= 200 and 0.4 <= w / h <= 2.6


def _pdf_list(path: str, most: int = 202) -> list[list[str]]:
    """The pictures of the PDF as pdfimages lists them: page, number, type, width, height, colour, parts, bits …"""
    items = _run(["pdfimages", "-list", "-l", str(MAX_PAGES), path], timeout=60,
                 max_output=most * 325).decode("utf-8", "replace").splitlines()[2:]    # (a line: about 100 bytes)
    return [z.split() for z in items[:most] if z.strip()]


def _photo_listed(path: str) -> bool:
    return any(len(z) > 7 and z[2] == "image" and z[7] != "1" and z[3].isdigit() and z[4].isdigit()
               and _photo_sized(int(z[3]), int(z[4])) for z in _pdf_list(path, PHOTO_LOOKS))


def _pdf_image(path, folder, Image):
    try:          # look first: too many or huge images -> do not unpack at all
        lines = _pdf_list(path)
        sizes = [int(z[3]) * int(z[4]) for z in lines if len(z) > 4 and z[3].isdigit() and z[4].isdigit()]
        # count, single image and total: pdfimages -png must not fill the disk with one image drawn 200 times
        if len(lines) > 200 or any(x > 40_000_000 for x in sizes) or sum(sizes) > 150_000_000:
            return None
        _run(["pdfimages", "-png", "-l", str(MAX_PAGES), path, os.path.join(folder, "b")], timeout=120)
    except (RuntimeError, OSError, subprocess.SubprocessError):
        return None
    best, area = None, 0
    for b in glob.glob(os.path.join(folder, "b*.png")):
        try:
            with Image.open(b, formats=("PNG",)) as in_:
                w, h = in_.size
                if not _photo_sized(w, h) or in_.mode == "1":
                    continue
                if w * h > area:
                    best, area = b, w * h
        except (OSError, Image.DecompressionBombError):
            continue
    return best


def draft_size(in_, size, least=0):
    """What to ask a JPEG's draft() for: its own shape at most `size` px long. draft() scales by the side that shrinks
    least, so (size, size) left a 12000 x 3000 panorama at full size. No side below `least` (a caller's own minimum)."""
    r = size / max(in_.size)
    return max(1, least, int(in_.width * r)), max(1, least, int(in_.height * r))


def jpeg_b64(path, size=1600):
    """Image for the image model: JPEG, max. 1600 px, base64."""
    in_ = open_picture(path)
    in_.draft("RGB", draft_size(in_, size))
    if in_.width * in_.height > FULL_DECODE_PIXELS:        # draft() makes a JPEG at most 8 times smaller (F16)
        in_.close()
        raise ValueError("image too large")
    with damaged():
        in_.load()
    if in_.mode in ("1", "P"):
        # Pillow shrinks these modes with nearest neighbour: thin strokes of a scanned page would vanish. Converted
        # first (at most FULL_DECODE_PIXELS – JPEG never has these modes), the shrink averages them into gray
        src, in_ = in_, in_.convert("L" if in_.mode == "1" else "RGB")
        src.close()
    in_.thumbnail((size, size))                  # shrink first, then turn and convert the small picture: no full copies
    in_ = upright(in_).convert("RGB")
    b = io.BytesIO()
    in_.save(b, "JPEG", quality=85)
    return base64.b64encode(b.getvalue()).decode()


def is_pdf(path):
    with open(path, "rb") as f:
        return f.read(5) == b"%PDF-"


# pypdf runs inside Home Assistant (integration), where a thread cannot be stopped: tighter limits than its own
# defaults for what one PDF of the first pages may cost (scan 2026-12-19 F12). A recipe page has a few thousand
# content operators and one small page tree.
_PYPDF_LIMITS = {"stream_parsing_work_maximum_count": 500_000, "stream_decoding_work_maximum_length": 100_000_000,
                 "page_tree_maximum_entries": 5_000, "page_tree_maximum_page_entries": 100_000,
                 "xform_maximum_invocations_per_extraction": 500, "zlib_maximum_recovery_input_length": 1_000_000}


PAGE_CODES = 100_000               # character codes shown on one page; a page full of small print has about 10,000


PDF_UNPACKED = 30_000_000          # bytes that a PDF may unpack to, all together and without the pictures taken from it


UNPACK_SECONDS = 15                 # and so long it may take: damaged data costs much time and gives next to nothing
PICTURE_SECONDS = 60                # the same for the pictures taken from it and their masks


_FILTERS = ("zlib", "lzw", "run_length", "jbig2", "brotli", "ascii85")       # each has a limit of its own in pypdf


_TEXT_FILTERS = {"/ASCII85Decode", "/A85", "/ASCIIHexDecode", "/AHx"}         # these hardly make anything larger


class _Total:
    """How much of PDF_UNPACKED (in all and for the step under way) and of UNPACK_SECONDS is left, and the parts that do
    not count: a picture and its mask (_pdf_picture_cost)."""

    def __init__(self, most: int) -> None:
        self.left, self.seconds, self.picture_seconds = most, float(UNPACK_SECONDS), float(PICTURE_SECONDS)
        self.free: list[typing.Any] = []
        self.floor = 0              # the step under way leaves so much for the others
        self._charged = 0.0

    def most(self) -> int:
        return self.left - self.floor

    @contextlib.contextmanager
    def one_step(self) -> typing.Iterator[None]:
        """One reading of the pages (text, pictures …): no more than PDF_UNPACKED, whatever is left in all."""
        before = self.floor
        self.floor = max(before, self.left - PDF_UNPACKED)      # (one within another is part of that)
        try:
            yield
        finally:
            self.floor = before

    @contextlib.contextmanager
    def clock(self, budget: str) -> typing.Iterator[None]:
        """The time this takes, without what a part unpacked on the way has been charged already."""
        began, before = time.monotonic(), self._charged
        try:
            yield
        finally:
            own = time.monotonic() - began - (self._charged - before)
            setattr(self, budget, getattr(self, budget) - own)
            self._charged += own


_total: contextvars.ContextVar[_Total | None] = contextvars.ContextVar("pdf_total", default=None)     # None: no total
_COUNTING = threading.Lock()


def _count_unpacked() -> None:
    """pypdf limits each part of a PDF (text, font, packed objects) only on its own, and keeps what it unpacked for as
    long as the PDF is open. Its decoder is wrapped once so that all parts count together (_total); for anybody else in
    Home Assistant who uses pypdf nothing changes."""
    try:
        from pypdf import apply_configuration, filters, get_configuration
        from pypdf.errors import LimitReachedError
    except ImportError:
        return
    with _COUNTING:
        plain = filters.decode_stream_data
        if hasattr(plain, "counts_together"):
            return

        @functools.wraps(plain)
        def counted(stream: typing.Any) -> bytes:
            total = _total.get()
            if total is None:
                return plain(stream)
            if any(stream is x for x in total.free):
                if total.picture_seconds <= 0:
                    raise LimitReachedError("the pictures of the PDF take too long")
                with total.clock("picture_seconds"):
                    return plain(stream)
            with total.clock("seconds"):
                return within(total, stream)

        def within(total: _Total, stream: typing.Any) -> bytes:
            kind = stream.get("/Filter")          # (to look it up may unpack another part: before what is left is read)
            kind = kind.get_object() if hasattr(kind, "get_object") else kind
            chain = isinstance(kind, list) and len(kind) > 1
            if (most := total.most()) <= 0 or total.seconds <= 0:
                raise LimitReachedError("the PDF unpacks to too much")
            # a part that fails: the others still have a chance – unless a filter before the last one may have unpacked
            # all that was left
            large = chain and any(str(x) not in _TEXT_FILTERS for x in kind[:-1])
            cost = most if large else PDF_UNPACKED // 4
            known = get_configuration()
            limits = {k: most for f in _FILTERS if hasattr(known, k := f + "_maximum_output_length")}
            try:
                with apply_configuration(stream_decoding_work_maximum_length=2 * most, **limits):
                    data = plain(stream)
                if len(data) > total.most():        # a filter without a limit, or its parameters unpacked another part
                    raise LimitReachedError("the PDF unpacks to too much")
                cost = max(len(data), 100_000 if chain else 0)      # several filters may do much work for few bytes
            except NotImplementedError:           # a filter pypdf does not know: alone it did nothing
                cost = cost if chain else 0
                raise
            finally:
                total.left -= cost
            return data
        counted.counts_together = True  # type: ignore[attr-defined]
        filters.decode_stream_data = counted


@contextlib.contextmanager
def one_total(steps: float = 1) -> typing.Iterator[_Total]:
    """What is unpacked in here counts together, also over functions within each other. steps: so many times
    PDF_UNPACKED, as each step unpacks the pages anew."""
    total = _total.get() or _Total(int(PDF_UNPACKED * steps))
    token = _total.set(total)
    try:
        yield total
    finally:
        _total.reset(token)


def _pypdf_limited(fn):
    """Run fn under _PYPDF_LIMITS and PDF_UNPACKED (pypdf 7.2+; an older pypdf keeps its own limits)."""
    @functools.wraps(fn)
    def run(*args, **kwargs):
        try:
            from pypdf import apply_configuration, get_configuration
        except ImportError:
            limits: contextlib.AbstractContextManager[typing.Any] = contextlib.nullcontext()
        else:            # only the limits this pypdf knows: a renamed one must not stop every PDF
            known = get_configuration()
            limits = apply_configuration(**{k: v for k, v in _PYPDF_LIMITS.items() if hasattr(known, k)})
        _count_unpacked()
        with limits, one_total() as total, total.one_step():
            return fn(*args, **kwargs)
    return run


def _stated_photo(x: typing.Any) -> bool:
    """Does the picture state the size of a photo? No mask and no scan in black and white (JPEG 2000 need not state its
    bits). A picture inside a page's content may use the short names."""
    def stated(name: str, short: str) -> typing.Any:
        return x[name] if name in x else x.get(short)
    mask, packed = stated("/ImageMask", "/IM"), stated("/Filter", "/F")
    fax = {"/CCF", "/CCITTFaxDecode"} & {str(x) for x in (packed if isinstance(packed, list) else [packed])}
    if getattr(mask, "value", mask) or fax or stated("/BitsPerComponent", "/BPC") == 1:   # (pypdf's false is true)
        return False
    return _photo_sized(int(stated("/Width", "/W")), int(stated("/Height", "/H")))


INLINE_CONTENT = 4_000_000          # bytes of a page's content that is parsed for a photo in it
INLINE_SECONDS = 5                  # no further one is parsed after that: it is only for a hint


def _inline_stated(part: typing.Any) -> list[typing.Any]:
    """What the pictures written into the content of this page or form state. pypdf's parser finds where each begins and
    ends – not in a content above INLINE_CONTENT, which takes too long."""
    if hasattr(part, "get_contents"):
        content = part.get_contents()
    else:
        from pypdf.generic import ContentStream
        content = ContentStream(part, None)
    if len(content.get_data()) > INLINE_CONTENT:
        return []
    return [operands["settings"] for operands, operator in content.operations if operator == b"INLINE IMAGE"]


@_pypdf_limited
def _photo_stated(path: str) -> bool:
    """As _photo_listed, without poppler: the pictures of each page and of the forms on it, by the size they state."""
    from pypdf import PdfReader
    left, failed = PHOTO_LOOKS, 0
    inline_left = PHOTO_LOOKS                     # a count of their own: thousands of tiny strips hide no photo
    todo: list[typing.Any] = list(PdfReader(path).pages[:MAX_PAGES])
    until = time.monotonic() + INLINE_SECONDS
    forms: list[typing.Any] = []                 # each is looked at once (a form may hold itself)
    # broken or not there: the next one – but only a few times, a picture that fails may cost as much as a whole page
    errors = (KeyError, TypeError, ValueError, AttributeError, *_pypdf_errors())
    while todo and failed < PHOTO_FAILS:
        held: typing.Any = None
        inline: list[typing.Any] = []
        part = todo.pop(0)
        try:
            if time.monotonic() < until and _inline_pictures(part, 0):
                inline = _inline_stated(part)[:inline_left]
                inline_left -= len(inline)
        except errors:
            failed += 1
        try:
            held = part["/Resources"]["/XObject"]
        except KeyError:
            pass                                 # a page or form without pictures of its own
        except errors:
            failed += 1
        named = held if isinstance(held, dict) else {}
        for name, stated in [*((x, None) for x in named), *((None, x) for x in inline)]:
            left -= stated is None
            if left < 0 or failed >= PHOTO_FAILS:
                return False
            try:
                x = named[name] if stated is None else stated
                if stated is None and x["/Subtype"] == "/Form":
                    if not any(x is form for form in forms):
                        forms.append(x)
                        todo.append(x)
                elif _stated_photo(x):
                    return True
            except errors:
                failed += 1
    return False


def _page_text(page):
    """A page's text; None for a page past _PYPDF_LIMITS – the other pages are still read (an expected limit: no traceback).
    A font may make 256 letters of each character code, which no limit of pypdf counts: the codes are counted before they
    are turned into text, and a page with more than PAGE_CODES of them is refused (too_much_text)."""
    shown = 0

    def count(_operator, operands, _cm, _tm):
        nonlocal shown
        for x in operands or ():
            shown += sum(len(y) for y in (x if isinstance(x, list) else [x]) if isinstance(y, (str, bytes)))
        if shown > PAGE_CODES:
            raise too_much_text()
    try:
        from pypdf.errors import LimitReachedError
    except ImportError:              # an older pypdf: its own limits, raised as errors of the whole PDF
        skip: tuple[type[Exception], ...] = ()
    else:
        skip = (LimitReachedError,)
    try:
        text = page.extract_text(visitor_operand_before=count) or ""
    except skip:
        return None
    if shown > PAGE_CODES or len(text) > recipe_text.TEXT_LIMIT:      # (pypdf goes on after an error inside a form)
        raise too_much_text()
    return text


@_pypdf_limited
def _pdf_text_pure(path):
    """Without poppler: text with pypdf; for scans (hardly any text) the embedded page images – the caller deletes them."""
    import shutil

    from PIL import Image
    from pypdf import PdfReader
    reader = PdfReader(path)
    pages = reader.pages
    texts = [_page_text(p) for p in pages[:MAX_PAGES]]
    text = _for_one_recipe("\n\n".join(t or "" for t in texts))           # refused before a folder is made
    whole = len(pages) <= MAX_PAGES and None not in texts
    if not _little(text):
        short = [p for p, t in zip(pages, texts, strict=False) if t is not None and _little(t)]
        scanned = any(_has_picture(p) for p in short)
        if not scanned or len(short) < len(texts):            # (else a scan with a printed line on each page)
            return PdfText.of(text, whole and not scanned), []
    folder = tempfile.mkdtemp(prefix="pdf_")
    images = None
    given: set[int] = set()
    try:
        found = _pdf_images_pure(reader, folder, Image, given=given)      # the same reader: the file is parsed once
        # nobody gets the few words beside the pictures; a page that gave no picture is no loss if it is blank
        whole = whole and not any(found and _words(t) or n not in given and _has_picture(pages[n])
                                  for n, t in enumerate(texts))
        images = found
    finally:
        if not images:                     # failed, or a scan without a picture: nobody else would delete it
            shutil.rmtree(folder, ignore_errors=True)
    # enough text for a recipe with a photo on every page: it goes along, the text is tried first
    return PdfText.of("" if images and _little(text) else text, whole), images


# a page number, the line of a scanner app
_PAGE_LINE = re.compile(r"\W*(?:(?:seite|page|p\.|s\.)?\W*\d{1,3}(?:\W*(?:von|of|/)\W*\d{1,3})?|"
                        r"(?:scanned|gescannt|digitalisiert|escaneado|numérisé|scansionato|gescand) (?:with|by|mit|von|con|avec|met) "
                        r"\w+(?: scan(?:ner)?)?)\W*", re.I)


def _words(text):
    """Does a page with little text say anything of the recipe?"""
    lines = (" ".join(z.split()) for z in text.splitlines())
    return any(z and not _PAGE_LINE.fullmatch(z) for z in lines)


def _xobject(page, name):
    """An embedded picture's own dictionary, or None.
    name: "/Im1", or a picture inside a form: ("/Fm1", "/Im1") or "/Fm1/Im1" – followed through each form's resources."""
    if not isinstance(name, (tuple, list)):
        try:                       # the exact name first: “/Photo#2FMain” is one name “/Photo/Main”, not a form path
            return page["/Resources"]["/XObject"][name]
        except (KeyError, TypeError, ValueError, AttributeError):
            pass
    parts = list(name) if isinstance(name, (tuple, list)) else ["/" + p for p in str(name).split("/") if p]
    try:
        x = page
        for part in parts:
            x = x["/Resources"]["/XObject"][part]
        return x
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def _has_picture(page):
    """May this page show a picture that holds words (PICTURE_MIN)? In doubt yes. No picture is decoded: the page's
    content is asked whether it draws one (one only at hand does not count), its pictures for the size they state."""
    with runtime.keep_going():                    # a broken page
        contents = page.get_contents()
        if contents is None or not _DRAWS.search(contents.get_data()):
            return False
        if _inline_pictures(page, 0):
            return True
        sizes = [_stated_pixels(_xobject(page, name)) for name in page.images.keys()]
        return None in sizes or sum(size or 0 for size in sizes) >= PICTURE_MIN
    return True


def _wholly_given(page, names, taken):
    """Is the picture taken from this page (its name) all of it? Not when what was left out is as large as a scan, a half
    of one or its strips together."""
    with runtime.keep_going():                    # a broken page
        pictures = [_xobject(page, name) for name in names]
        sizes = [_stated_pixels(x) for x in pictures]
        if None in sizes:
            return False
        different = {id(x): size or 0 for x, size in zip(pictures, sizes, strict=True)}       # one picture, many names
        return sum(different.values()) - (sizes[names.index(taken)] or 0) < SCAN_PIXELS
    return False


def _stated_pixels(x):
    """Width × height that a picture's dictionary states, read without decoding it; None if unknown."""
    try:
        return int(x["/Width"]) * int(x["/Height"])
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def _forget_unpacked(x):
    """pypdf keeps what it unpacked (up to 75 MB for a picture, the same for its mask) as long as the PDF is open."""
    for part in _with_mask(x):
        if getattr(part, "decoded_self", None) is not None:
            part.decoded_self = None


def _with_mask(x: typing.Any) -> list[typing.Any]:
    """An embedded picture and its soft mask, as far as there are any."""
    parts = (x, x.get("/SMask")) if x is not None else ()
    return [p.get_object() if hasattr(p, "get_object") else p for p in parts if p is not None]


SCAN_PIXELS = 400_000              # half a page at 100 dpi: less is a logo or an ornament
PDF_PIXEL = 40_000_000             # one picture of a PDF
PDF_PIXELS = MAX_PAGES * PDF_PIXEL   # all pictures of a PDF together, each counted once: a full-page scan on every page


def _pdf_picture_cost(x):
    """Pixels that decoding an embedded picture costs together with its soft mask, which pypdf decodes along with it;
    None: not to be decoded (no size stated, too large, a mask with a mask of its own – no real file has a chain of them
    –, or data that unpacks to more than it says). Only the PDF's own filters are undone for this, no picture is decoded."""
    cost = 0
    mask = x.get("/SMask")
    mask = mask.get_object() if hasattr(mask, "get_object") else mask
    for part in (x, mask) if mask is not None else (x,):
        stated = _stated_pixels(part)
        if stated is None or stated > PDF_PIXEL or part is mask and part.get("/SMask") is not None:
            return None
        cost += stated
    for part in (x, mask):
        if hasattr(part, "get_data"):
            raw = part.get_data()
            if raw[:4] in (b"II*\0", b"MM\0*", b"II+\0", b"MM\0+") and "/CCITTFaxDecode" not in str(part.get("/Filter")):
                return None                      # a TIFF file as the data: see PICTURE_FORMATS (pypdf wraps fax data itself)
            try:
                jpeg_check(raw)
            except ValueError:
                return None
            cost = max(cost, len(raw) // 4)
    return cost


# PDF content streams: what separates one token from the next
_DELIM = rb"\0\t\n\f\r ()<>\[\]{}/%"
_DRAWS = re.compile(rb"(?<![^" + _DELIM + rb"])(?:BI|Do)(?=[" + _DELIM + rb"]|\Z)")      # a picture, inline or by its name
_INLINE = re.compile(rb"(?<![^" + _DELIM + rb"])BI(?=[" + _DELIM + rb"]|\Z)")


def _inline_pictures(page, stop=None):
    """How many pictures the page's own content may hold: every BI operator, counted in its bytes without building
    them. On purpose also a “BI” in a comment, a string or picture data – a scanner that skips those can be led to
    skip real pictures, so it never counts fewer than pypdf builds. With stop: counting ends once there are more."""
    get = getattr(page, "get_contents", None)           # pypdf: the page's content stream, or None without content
    contents = get() if get else page if hasattr(page, "get_data") else None             # (a form is its own content)
    count = 0
    for _bi in _INLINE.finditer(contents.get_data() if contents is not None else b""):
        count += 1
        if stop is not None and count > stop:
            break
    return count


@_pypdf_limited
def _pdf_images_pure(path, folder, Image, best_only=False, given=None):
    """Embedded images of the first pages, saved as PNG in folder (at most 2 per page, no huge or tiny ones).
    path: a file or an open PdfReader. -> paths (largest per page), or with best_only the largest photo overall.
    given: gets the number (from 0) of each page whose picture is all there is on it.
    Pictures are decoded one at a time, and only those whose stated size passes the limit (F7: twenty large pictures
    of a page were decoded at once inside Home Assistant before any size check)."""
    from pypdf import PdfReader
    res: list[str] = []
    best, area = None, 0
    left = PDF_PIXELS
    # id of a picture -> the picture (kept, so that its id stays its own), its file (None: not needed so far) and its
    # pixels (0: not usable)
    seen: dict[int, tuple[typing.Any, str | None, int]] = {}
    reader = PdfReader(path) if isinstance(path, (str, os.PathLike)) else path
    for n, page in enumerate(reader.pages[:MAX_PAGES]):
        page_best, page_area, taken = None, 0, None
        names = None
        with runtime.keep_going():          # broken image data: next page
            # pypdf builds every picture inside the page's own content (BI … EI) at full size as soon as the names are
            # asked for, and how large they are can be written so that only a full PDF parser reads it right: a page
            # with such pictures gives none (recipe photos are pictures of their own, XObjects, checked below)
            if _inline_pictures(page, 0):
                continue
            # only the first 20 names – list(page.images) would decode every image first (thousands of names
            # pointing to the same picture cost minutes and gigabytes inside Home Assistant)
            images = page.images
            every = list(images.keys())
            names = every[:20]
        if names is None:
            continue
        for i, k in enumerate(names):
            with runtime.keep_going():           # a broken picture (even its stated size) skips only this picture
                x = _xobject(page, k)
                # a picture inside the page's own content (pypdf names it "~0~") has no /XObject entry: its data is
                # already part of the page and is checked after opening, as before
                if x is None and not str(k).startswith("~"):
                    continue                     # not stated what it is: never decoded
                # the same picture again (a background on every page, one picture under many names): decoded once
                _x, target, pixels = seen.get(id(x), (None, None, None)) if x is not None else (None, None, None)
                largest = area if best_only else page_area
                # not seen before, or counted already and only now the largest: opened once more for its file
                if pixels is None or (target is None and pixels > largest):
                    seen[id(x)] = (x, None, 0)
                    total = typing.cast(_Total, _total.get())
                    total.free = _with_mask(x)
                    try:                         # (what the check unpacks is let go, too, when the picture is not taken)
                        cost = _pdf_picture_cost(x) if x is not None and pixels is None else 0
                        if cost is None or cost > left:
                            continue
                        left -= cost
                        with Image.open(io.BytesIO(images[k].data), formats=(*PICTURE_FORMATS, "JPEG2000", "TIFF")) as in_:
                            w, h = in_.size
                            if w * h > PDF_PIXEL or not _photo_sized(w, h) or in_.mode == "1":
                                continue
                            pixels = w * h
                            if pixels <= largest:
                                seen[id(x)] = (x, None, pixels)      # perhaps the largest of a later page
                                continue
                            target = os.path.join(folder, "p%02d_%02d.png" % (n, i))
                            in_.draft("RGB", draft_size(in_, 4000))
                            out = in_.convert("RGB")
                            out.thumbnail((4000, 4000))     # at most 16 MP: jpeg_b64 must take it for the image model
                            out.save(target)
                    finally:
                        total.free = []
                        _forget_unpacked(x)
                    seen[id(x)] = (x, target, pixels)
                if target and pixels > page_area:
                    page_best, page_area, taken = target, pixels, k
                if target and pixels > area:
                    best, area = target, pixels
        if page_best and given is not None and len(every) == len(names) and _wholly_given(page, names, taken):
            given.add(n)
        if page_best and page_best not in res:
            res.append(page_best)
    return best if best_only else res
