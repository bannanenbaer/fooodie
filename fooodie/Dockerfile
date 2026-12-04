# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

# Fooodie as a Home Assistant app. Chromium (Playwright) for importing recipes from web pages.
# Reproducible build (docs/reproducible-build.md): base image by digest, Ubuntu packages from a fixed archive
# snapshot, Python packages with hashes, timestamps from SOURCE_DATE_EPOCH.
FROM mcr.microsoft.com/playwright/python:v1.65.3-noble@sha256:480ed4660a817474a498c4d4f8cd58871a6d4354e57aa048d8ed53c3f2cc17f6
# Time of the last commit (CI passes it); used for file timestamps and for the checked-hash .pyc files of pip
ARG SOURCE_DATE_EPOCH=0
# Ubuntu archive as it was at this moment (snapshot.ubuntu.com) – the same package versions on every build
ARG UBUNTU_SNAPSHOT=20261201T000000Z
# Ubuntu 24.04 (Python 3.12): its system Python is marked as externally managed; the image is ours alone, so pip may install into it
ENV PIP_BREAK_SYSTEM_PACKAGES=1
# Python packages with fixed versions and checksums (requirements.txt); Playwright must match the base image
COPY requirements.txt /tmp/requirements.txt
# Text recognition (Tesseract, English + German) and PDF tools (pdftotext, pdftoppm) for photo/PDF import.
# Package sources on amd64: only the archive snapshot (fixed package versions). snapshot.ubuntu.com does not serve
# ubuntu-ports, so arm64 keeps the sources of the base image (current versions of Ubuntu 24.04) – docs/reproducible-build.md.
# Afterwards remove what records the time of the build (apt/dpkg logs and caches, ldconfig cache, backup files).
RUN if [ "$(dpkg --print-architecture)" = "amd64" ]; then \
      rm -f /etc/apt/sources.list /etc/apt/sources.list.d/* \
      && printf 'Types: deb\nURIs: https://snapshot.ubuntu.com/ubuntu/%s/\nSuites: noble noble-updates noble-security\nComponents: main universe\nSigned-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg\n' \
           "${UBUNTU_SNAPSHOT}" > /etc/apt/sources.list.d/ubuntu.sources; \
    fi \
 && for attempt in 1 2 3 4 5; do \
      apt-get -o Acquire::Retries=3 update \
      && apt-get -o Acquire::Retries=3 install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tesseract-ocr-deu poppler-utils \
      && break; \
      if [ "$attempt" -eq 5 ]; then exit 1; fi; \
      sleep "$((attempt * 5))"; \
    done \
 && rm -rf /var/lib/apt/lists/* /var/cache/apt/*.bin /var/log/apt/* /var/log/dpkg.log /var/log/alternatives.log \
           /var/cache/ldconfig/aux-cache /var/cache/debconf/*-old /var/lib/dpkg/*-old \
 && pip install --no-cache-dir --require-hashes -r /tmp/requirements.txt \
 && PYTHONDONTWRITEBYTECODE=1 python3 -c "import os; from playwright.sync_api import sync_playwright; p = sync_playwright().start(); assert os.path.exists(p.chromium.executable_path), 'Playwright package does not match the browsers of the base image'; p.stop()" \
 && rm -rf /root/.cache /tmp/requirements.txt
WORKDIR /app
COPY *.py card.js panel.html de.json /app/
COPY languages /app/languages
COPY CHANGELOG.md /app/CHANGELOG.md
COPY changelog /app/changelog
EXPOSE 8098
CMD ["python3", "-u", "/app/server.py"]
