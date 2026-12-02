# Fooodie as a Home Assistant app. Chromium (Playwright) for importing recipes from web pages.
FROM mcr.microsoft.com/playwright/python:v1.65.2-jammy
# Text recognition (Tesseract, English + German) and PDF tools (pdftotext, pdftoppm) for photo/PDF import
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tesseract-ocr-deu poppler-utils \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir playwright==1.65.2 pillow==11.3.0 cryptography==43.0.3
WORKDIR /app
COPY *.py card.js panel.html de.json /app/
COPY languages /app/languages
EXPOSE 8098
CMD ["python3", "-u", "/app/server.py"]
