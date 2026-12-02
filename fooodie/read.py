# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Get text from photos (recipe book) and PDFs – locally, without a cloud.

Photos: Tesseract (German) after a short preparation (rotate by EXIF, greyscale, contrast, enlarge if needed).
PDFs: embedded text first (pdftotext); if there is hardly any text (scan), the pages are rendered as images and recognised.
"""
import base64
import glob
import io
import os
import subprocess
import tempfile

MAX_PAGES = 6


def _run(command, timeout=180):
    import shutil
    if shutil.which("prlimit"):        # helper programs: at most 1.5 GB of memory and 200 MB per written file
        command = ["prlimit", "--as=1610612736", "--fsize=209715200", "--"] + list(command)
    r = subprocess.run(command, capture_output=True, timeout=timeout)  # noqa: S603 – fixed helper programs, list arguments, no shell
    if r.returncode != 0:
        raise RuntimeError("%s: %s" % (command[0], r.stderr.decode(errors="replace")[:300]))
    return r.stdout


def _prepare(path, target):
    from PIL import Image, ImageOps
    in_ = Image.open(path)
    if in_.width * in_.height > 60_000_000:
        raise ValueError("image too large")
    in_.draft("L", (4000, 4000))
    in_ = ImageOps.exif_transpose(in_).convert("L")
    if max(in_.size) < 1800:                         # enlarge small photos, Tesseract likes ~300 dpi
        f = 1800 / max(in_.size)
        in_ = in_.resize((int(in_.width * f), int(in_.height * f)))
    if max(in_.size) > 4000:
        in_.thumbnail((4000, 4000))
    ImageOps.autocontrast(in_, cutoff=1).save(target)


def ocr_image(path):
    with tempfile.TemporaryDirectory() as t:
        png = os.path.join(t, "page.png")
        _prepare(path, png)
        return _run(["tesseract", png, "stdout", "-l", "eng+deu", "--psm", "3"]).decode("utf-8", "replace")


def pdf_text(path):
    """-> (text, page_images[]) – page images only for scanned PDFs (for the image model and the recipe picture)."""
    text = _run(["pdftotext", "-layout", "-l", str(MAX_PAGES), path, "-"]).decode("utf-8", "replace")
    if len(text.strip()) >= 120:
        return text, []
    import shutil
    folder = tempfile.mkdtemp(prefix="pdf_")
    try:          # fixed pixel size instead of dpi: a huge page is not rendered huge
        _run(["pdftoppm", "-scale-to", "2400", "-l", str(MAX_PAGES), "-png", path, os.path.join(folder, "s")])
        pages = sorted(glob.glob(os.path.join(folder, "s*.png")))
        return "\n\n".join(ocr_image(s) for s in pages), pages        # the caller deletes the folder (_from_files)
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise


def pdf_image(path):
    """Largest embedded photo of the PDF (e.g. the recipe photo) -> path or None.
    Small images (logos, icons) and very narrow strips are skipped."""
    import shutil
    from PIL import Image
    folder = tempfile.mkdtemp(prefix="pdfimage_")
    try:
        best = _pdf_image(path, folder, Image)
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
        items = _run(["pdfimages", "-list", "-l", str(MAX_PAGES), path], timeout=60).decode("utf-8", "replace").splitlines()[2:]
        lines = [z.split() for z in items if z.strip()]
        if len(lines) > 200 or any(len(z) > 4 and z[3].isdigit() and z[4].isdigit() and int(z[3]) * int(z[4]) > 40_000_000
                                    for z in lines):
            return None
        _run(["pdfimages", "-png", "-l", str(MAX_PAGES), path, os.path.join(folder, "b")], timeout=120)
    except Exception:  # noqa: BLE001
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
        except Exception:  # noqa: BLE001
            continue
    return best


def jpeg_b64(path, size=1600):
    """Image for the image model: JPEG, max. 1600 px, base64."""
    from PIL import Image, ImageOps
    in_ = Image.open(path)
    if in_.width * in_.height > 60_000_000:
        raise ValueError("image too large")
    in_.draft("RGB", (size, size))
    in_ = ImageOps.exif_transpose(in_).convert("RGB")
    in_.thumbnail((size, size))
    b = io.BytesIO()
    in_.save(b, "JPEG", quality=85)
    return base64.b64encode(b.getvalue()).decode()


def is_pdf(path):
    with open(path, "rb") as f:
        return f.read(5) == b"%PDF-"
