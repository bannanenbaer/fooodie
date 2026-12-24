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
import contextlib
import functools
import glob
import io
import os
import re
import subprocess
import tempfile
import typing

import runtime

MAX_PAGES = 6


def _run(command, timeout=180, max_output=50 * 1024 * 1024):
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
            raise RuntimeError("%s: output too large" % command[0])
        if late:
            raise subprocess.TimeoutExpired(command, timeout)
        if code != 0:
            err.seek(0)
            raise RuntimeError("%s: %s" % (command[0], err.read(300).decode(errors="replace")))
        return b"".join(parts)


def _prepare(path, target):
    from PIL import Image, ImageOps
    in_: Image.Image = Image.open(path)
    if in_.width * in_.height > 60_000_000:
        in_.close()
        raise ValueError("image too large")
    in_.draft("L", draft_size(in_, 4000))
    # what is decoded in full: one byte a pixel ("1" and "P" too, and convert("L") stays at one) up to 60 MP, anything
    # else (RGB PNG, CMYK, ...) only up to FULL_DECODE_PIXELS – a 60 MP PNG was half a GB (scan 2026-12-19 F19)
    if in_.width * in_.height > (60_000_000 if in_.mode in ("1", "L", "P") else FULL_DECODE_PIXELS):
        in_.close()
        raise ValueError("image too large")
    ImageOps.exif_transpose(in_, in_place=True)      # turned in place: no second full copy (F19)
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


def pdf_text(path):
    """-> (text, page_images[]) – page images only for scanned PDFs (for the image model and the recipe picture)."""
    if not ocr_available():
        return _pdf_text_pure(path)
    text = _run(["pdftotext", "-layout", "-l", str(MAX_PAGES), path, "-"]).decode("utf-8", "replace")
    if len(text.strip()) >= 120:
        return text, []
    import shutil
    folder = tempfile.mkdtemp(prefix="pdf_")
    done = False
    try:          # fixed pixel size instead of dpi: a huge page is not rendered huge
        _run(["pdftoppm", "-scale-to", "2400", "-l", str(MAX_PAGES), "-png", path, os.path.join(folder, "s")])
        pages = sorted(glob.glob(os.path.join(folder, "s*.png")))
        text = "\n\n".join(ocr_image(s) for s in pages)
        done = True
    finally:
        if not done:
            shutil.rmtree(folder, ignore_errors=True)
    return text, pages        # the caller deletes the folder (_from_files)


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


def _pdf_image(path, folder, Image):
    try:          # look first: too many or huge images -> do not unpack at all
        # 202 lines of about 100 bytes – more output means too many images anyway
        items = _run(["pdfimages", "-list", "-l", str(MAX_PAGES), path], timeout=60,
                     max_output=64 * 1024).decode("utf-8", "replace").splitlines()[2:]
        lines = [z.split() for z in items[:202] if z.strip()]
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
            with Image.open(b) as in_:
                w, h = in_.size
                if w < 300 or h < 200 or not 0.4 <= w / h <= 2.6 or in_.mode in ("1",):
                    continue
                if w * h > area:
                    best, area = b, w * h
        except (OSError, Image.DecompressionBombError):
            continue
    return best


FULL_DECODE_PIXELS = 20_000_000    # pictures decoded at full size (not JPEG): 80 MB as RGBA at most


def draft_size(in_, size, least=0):
    """What to ask a JPEG's draft() for: its own shape at most `size` px long. draft() scales by the side that shrinks
    least, so (size, size) left a 12000 x 3000 panorama at full size. No side below `least` (a caller's own minimum)."""
    r = size / max(in_.size)
    return max(1, least, int(in_.width * r)), max(1, least, int(in_.height * r))


def jpeg_b64(path, size=1600):
    """Image for the image model: JPEG, max. 1600 px, base64."""
    from PIL import Image, ImageOps
    in_: Image.Image = Image.open(path)
    # JPEG is read already scaled down (draft); PNG/TIFF/GIF are decoded in full, so they may be much smaller (F31)
    limit = 60_000_000 if in_.format == "JPEG" else FULL_DECODE_PIXELS
    if in_.width * in_.height > limit:
        in_.close()
        raise ValueError("image too large")
    in_.draft("RGB", draft_size(in_, size))
    if in_.width * in_.height > FULL_DECODE_PIXELS:        # draft() makes a JPEG at most 8 times smaller (F16)
        in_.close()
        raise ValueError("image too large")
    if in_.mode in ("1", "P"):
        # Pillow shrinks these modes with nearest neighbour: thin strokes of a scanned page would vanish. Converted
        # first (at most FULL_DECODE_PIXELS – JPEG never has these modes), the shrink averages them into gray
        src, in_ = in_, in_.convert("L" if in_.mode == "1" else "RGB")
        src.close()
    in_.thumbnail((size, size))                  # shrink first, then turn and convert the small picture: no full copies
    in_ = ImageOps.exif_transpose(in_).convert("RGB")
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
                 "xform_maximum_invocations_per_extraction": 500}


def _pypdf_limited(fn):
    """Run fn under _PYPDF_LIMITS (pypdf 7.2+: apply_configuration; an older pypdf keeps its own limits)."""
    @functools.wraps(fn)
    def run(*args, **kwargs):
        try:
            from pypdf import apply_configuration, get_configuration
        except ImportError:
            limits: contextlib.AbstractContextManager[typing.Any] = contextlib.nullcontext()
        else:            # only the limits this pypdf knows: a renamed one must not stop every PDF
            known = get_configuration()
            limits = apply_configuration(**{k: v for k, v in _PYPDF_LIMITS.items() if hasattr(known, k)})
        with limits:
            return fn(*args, **kwargs)
    return run


def _page_text(page):
    """A page's text; "" for a page past _PYPDF_LIMITS – the other pages are still read (an expected limit: no traceback)."""
    try:
        from pypdf.errors import LimitReachedError
    except ImportError:              # an older pypdf: its own limits, raised as errors of the whole PDF
        skip: tuple[type[Exception], ...] = ()
    else:
        skip = (LimitReachedError,)
    try:
        return page.extract_text() or ""
    except skip:
        return ""


@_pypdf_limited
def _pdf_text_pure(path):
    """Without poppler: text with pypdf; for scans (hardly any text) the embedded page images – the caller deletes them."""
    import shutil

    from PIL import Image
    from pypdf import PdfReader
    reader = PdfReader(path)
    text = "\n\n".join(_page_text(p) for p in reader.pages[:MAX_PAGES])
    if len(text.strip()) >= 120:
        return text, []
    folder = tempfile.mkdtemp(prefix="pdf_")
    images = None
    try:
        images = _pdf_images_pure(reader, folder, Image)          # the same reader: the file is parsed once
    finally:
        if not images:                     # failed, or a scan without a picture: nobody else would delete it
            shutil.rmtree(folder, ignore_errors=True)
    return "", images


def _xobject_pixels(page, name):
    """Width × height that an embedded picture's own dictionary states, read without decoding it; None if unknown.
    name: "/Im1", or a picture inside a form: ("/Fm1", "/Im1") or "/Fm1/Im1" – followed through each form's resources."""
    if not isinstance(name, (tuple, list)):
        try:                       # the exact name first: “/Photo#2FMain” is one name “/Photo/Main”, not a form path
            x = page["/Resources"]["/XObject"][name]
            return int(x["/Width"]) * int(x["/Height"])
        except (KeyError, TypeError, ValueError, AttributeError):
            pass
    parts = list(name) if isinstance(name, (tuple, list)) else ["/" + p for p in str(name).split("/") if p]
    try:
        x = page
        for part in parts:
            x = x["/Resources"]["/XObject"][part]
        return int(x["/Width"]) * int(x["/Height"])
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


# PDF content streams: what separates one token from the next
_DELIM = rb"\0\t\n\f\r ()<>\[\]{}/%"
_INLINE = re.compile(rb"(?<![^" + _DELIM + rb"])BI(?=[" + _DELIM + rb"]|\Z)")


def _inline_pictures(page, stop=None):
    """How many pictures the page's own content may hold: every BI operator, counted in its bytes without building
    them. On purpose also a “BI” in a comment, a string or picture data – a scanner that skips those can be led to
    skip real pictures, so it never counts fewer than pypdf builds. With stop: counting ends once there are more."""
    get = getattr(page, "get_contents", None)           # pypdf: the page's content stream, or None without content
    contents = get() if get else None
    count = 0
    for _ in _INLINE.finditer(contents.get_data() if contents is not None else b""):
        count += 1
        if stop is not None and count > stop:
            break
    return count


@_pypdf_limited
def _pdf_images_pure(path, folder, Image, best_only=False):
    """Embedded images of the first pages, saved as PNG in folder (at most 2 per page, no huge or tiny ones).
    path: a file or an open PdfReader. -> paths (largest per page), or with best_only the largest photo overall.
    Pictures are decoded one at a time, and only those whose stated size passes the limit (F7: twenty large pictures
    of a page were decoded at once inside Home Assistant before any size check)."""
    from pypdf import PdfReader
    res, best, area = [], None, 0
    reader = PdfReader(path) if isinstance(path, (str, os.PathLike)) else path
    for n, page in enumerate(reader.pages[:MAX_PAGES]):
        page_best, page_area = None, 0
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
            names = list(images.keys())[:20]
        if names is None:
            continue
        for i, k in enumerate(names):
            saved = False
            with runtime.keep_going():           # a broken picture (even its stated size) skips only this picture
                stated = _xobject_pixels(page, k)
                # a picture inside the page's own content (pypdf names it "~0~") has no /XObject entry: its data is
                # already part of the page and is checked after opening, as before
                inline = str(k).startswith("~")
                if (stated is None and not inline) or (stated or 0) > 40_000_000:
                    continue                     # no stated size, or too large: never decoded
                img = images[k]
                with Image.open(io.BytesIO(img.data)) as in_:
                    w, h = in_.size
                    if w * h > 40_000_000 or w < 300 or h < 200 or not 0.4 <= w / h <= 2.6 or in_.mode == "1":
                        continue
                    target = os.path.join(folder, "p%02d_%02d.png" % (n, i))
                    out = in_.convert("RGB")
                    out.thumbnail((4000, 4000))     # at most 16 MP: jpeg_b64 must take it for the image model
                    out.save(target)
                    saved = True
            if not saved:
                continue
            if w * h > page_area:
                page_best, page_area = target, w * h
            if w * h > area:
                best, area = target, w * h
        if page_best:
            res.append(page_best)
    return best if best_only else res
