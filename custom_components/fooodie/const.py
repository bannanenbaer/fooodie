# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Constants of the Fooodie integration."""

from datetime import timedelta
import re

DOMAIN = "fooodie"
TITLE = "Fooodie"
STATIC_URL = "/fooodie_static"            # panel.html and card.js, served by Home Assistant
API_URL = "/api/fooodie"                  # the Fooodie API (same paths as the app's /api/…)
PANEL_PATH = "fooodie"                    # sidebar: /fooodie
PANEL_ICON = "mdi:silverware-fork-knife"
DATA_FOLDER = "fooodie"                   # /config/fooodie: database, pictures, settings, languages

# Background work runs in a small pool of its own, never in the event loop and never in endless threads
WORKERS = 3
IMPORT_EVERY = timedelta(seconds=20)       # waiting imports (POST /import also starts one right away)
REMINDERS_EVERY = timedelta(minutes=1)
TIMERS_EVERY = timedelta(seconds=5)          # kitchen timers: rung within a few seconds of their end
STEP_IMAGES_EVERY = timedelta(minutes=5)   # step pictures from the source, a few recipes per round
STEP_IMAGES_PER_ROUND = 5
AI_ROUND_EVERY = timedelta(hours=6)        # AI classification and AI filters (or earlier when triggered)
AI_TRIGGER_CHECK = timedelta(minutes=1)

MAX_BODY = 4 * 1024 * 1024                 # normal requests
MAX_UPLOAD = 64 * 1024 * 1024              # photos/PDFs (base64) – smaller than in the app: it is held in HA's memory
UPLOAD_PATH = re.compile(r"^/(?:import|recipe/\d+/image)$")
PARSE_IN_EXECUTOR = 256 * 1024             # larger JSON bodies are parsed outside the event loop

# The app on the same Home Assistant: its slug ends in "fooodie" (store: <hash>_fooodie, local copy: local_fooodie)
APP_SLUG = re.compile(r"(?:^|_)fooodie$")
ISSUE_APP_RUNNING = "app_and_integration"
