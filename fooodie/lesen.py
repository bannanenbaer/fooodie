"""Text aus Fotos (Rezeptbuch) und PDFs holen – lokal, ohne Cloud.

Fotos: Tesseract (Deutsch) nach kurzer Aufbereitung (drehen nach EXIF, Graustufen, Kontrast, ggf. vergrößern).
PDFs: erst eingebetteter Text (pdftotext); ist kaum Text drin (Scan), werden die Seiten als Bild gerendert und erkannt.
"""
import base64
import glob
import io
import os
import subprocess
import tempfile

MAX_SEITEN = 6


def _lauf(befehl, timeout=180):
    import shutil
    if shutil.which("prlimit"):        # Hilfsprogramme: höchstens 1,5 GB Speicher und 200 MB je geschriebener Datei
        befehl = ["prlimit", "--as=1610612736", "--fsize=209715200", "--"] + list(befehl)
    r = subprocess.run(befehl, capture_output=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError("%s: %s" % (befehl[0], r.stderr.decode(errors="replace")[:300]))
    return r.stdout


def _aufbereiten(pfad, ziel):
    from PIL import Image, ImageOps
    im = Image.open(pfad)
    if im.width * im.height > 60_000_000:
        raise ValueError("image too large")
    im.draft("L", (4000, 4000))
    im = ImageOps.exif_transpose(im).convert("L")
    if max(im.size) < 1800:                         # kleine Fotos vergrößern, Tesseract mag ~300 dpi
        f = 1800 / max(im.size)
        im = im.resize((int(im.width * f), int(im.height * f)))
    if max(im.size) > 4000:
        im.thumbnail((4000, 4000))
    ImageOps.autocontrast(im, cutoff=1).save(ziel)


def ocr_bild(pfad):
    with tempfile.TemporaryDirectory() as t:
        png = os.path.join(t, "seite.png")
        _aufbereiten(pfad, png)
        return _lauf(["tesseract", png, "stdout", "-l", "eng+deu", "--psm", "3"]).decode("utf-8", "replace")


def pdf_text(pfad):
    """-> (text, seitenbilder[]) – seitenbilder nur bei gescannten PDFs (für Bildmodell und Rezeptbild)."""
    text = _lauf(["pdftotext", "-layout", "-l", str(MAX_SEITEN), pfad, "-"]).decode("utf-8", "replace")
    if len(text.strip()) >= 120:
        return text, []
    import shutil
    ordner = tempfile.mkdtemp(prefix="pdf_")
    try:          # feste Pixelgröße statt dpi: eine riesige Seite wird nicht riesig gerendert
        _lauf(["pdftoppm", "-scale-to", "2400", "-l", str(MAX_SEITEN), "-png", pfad, os.path.join(ordner, "s")])
        seiten = sorted(glob.glob(os.path.join(ordner, "s*.png")))
        return "\n\n".join(ocr_bild(s) for s in seiten), seiten        # Ordner löscht der Aufrufer (aus_dateien)
    except BaseException:
        shutil.rmtree(ordner, ignore_errors=True)
        raise


def pdf_bild(pfad):
    """Größtes eingebettetes Foto aus dem PDF (z. B. das Rezeptfoto) -> Pfad oder None.
    Kleine Bildchen (Logos, Symbole) und sehr schmale Streifen werden übergangen."""
    import shutil
    from PIL import Image
    ordner = tempfile.mkdtemp(prefix="pdfbild_")
    try:
        bestes = _pdf_bild(pfad, ordner, Image)
        if not bestes:
            return None
        fd, ziel = tempfile.mkstemp(prefix="pdffoto_", suffix=".png")     # aus dem Ordner retten, der gleich gelöscht wird
        os.close(fd)
        shutil.copyfile(bestes, ziel)
        return ziel
    finally:
        shutil.rmtree(ordner, ignore_errors=True)       # pdfimages kann sehr viele Bilder schreiben – nichts liegen lassen


def _pdf_bild(pfad, ordner, Image):
    try:          # erst nachsehen: zu viele oder riesige Bilder -> gar nicht auspacken
        liste = _lauf(["pdfimages", "-list", "-l", str(MAX_SEITEN), pfad], timeout=60).decode("utf-8", "replace").splitlines()[2:]
        zeilen = [z.split() for z in liste if z.strip()]
        if len(zeilen) > 200 or any(len(z) > 4 and z[3].isdigit() and z[4].isdigit() and int(z[3]) * int(z[4]) > 40_000_000
                                    for z in zeilen):
            return None
        _lauf(["pdfimages", "-png", "-l", str(MAX_SEITEN), pfad, os.path.join(ordner, "b")], timeout=120)
    except Exception:  # noqa: BLE001
        return None
    bestes, flaeche = None, 0
    for b in glob.glob(os.path.join(ordner, "b*.png")):
        try:
            with Image.open(b) as im:
                w, h = im.size
                if w < 300 or h < 200 or not 0.4 <= w / h <= 2.6 or im.mode in ("1",):
                    continue
                if w * h > flaeche:
                    bestes, flaeche = b, w * h
        except Exception:  # noqa: BLE001
            continue
    return bestes


def jpeg_b64(pfad, groesse=1600):
    """Bild für das Bildmodell: JPEG, max. 1600 px, base64."""
    from PIL import Image, ImageOps
    im = Image.open(pfad)
    if im.width * im.height > 60_000_000:
        raise ValueError("image too large")
    im.draft("RGB", (groesse, groesse))
    im = ImageOps.exif_transpose(im).convert("RGB")
    im.thumbnail((groesse, groesse))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=85)
    return base64.b64encode(b.getvalue()).decode()


def ist_pdf(pfad):
    with open(pfad, "rb") as f:
        return f.read(5) == b"%PDF-"
