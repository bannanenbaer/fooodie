# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The app's tests (run from fooodie/: python -m unittest discover -s tests -t .).

The environment every test expects is set here once, before any test module imports the app: the German texts,
three made-up voters with one admin, requests from 127.0.0.1 count as local, and no Ollama busy file."""
import os

os.environ.setdefault("FOOODIE_LANGUAGE", "de")
os.environ.setdefault("FOOODIE_VOTERS", "Alex Example,Sam Example,Kim Example")
os.environ.setdefault("ADMINS", "Alex Example")
os.environ["FOOODIE_LOCAL_TEST"] = "1"
os.environ["OLLAMA_BUSY_FILE"] = os.path.join(os.path.dirname(__file__), "_gibtsnicht", ".ollama_busy")
