# Fooodie as a Home Assistant app. Chromium (Playwright) for importing recipes from web pages.
FROM mcr.microsoft.com/playwright/python:v1.65.3-jammy@sha256:dd0e555e6e7d17cb709e334fd1007ba61812070ef71928440243ddb74dbf3d2f
# Python packages with fixed versions and checksums (requirements.txt); Playwright must match the base image
COPY requirements.txt /tmp/requirements.txt
# Text recognition (Tesseract, English + German) and PDF tools (pdftotext, pdftoppm) for photo/PDF import
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tesseract-ocr-deu poppler-utils \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir --require-hashes -r /tmp/requirements.txt \
 && python3 -c "import os; from playwright.sync_api import sync_playwright; p = sync_playwright().start(); assert os.path.exists(p.chromium.executable_path), 'Playwright package does not match the browsers of the base image'; p.stop()"
WORKDIR /app
COPY *.py card.js panel.html de.json /app/
COPY languages /app/languages
EXPOSE 8098
CMD ["python3", "-u", "/app/server.py"]
