# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Print sheet -> PDF with Chromium as its own process without root rights (started by recipe_print as pwuser).
Reads {"html"} from stdin, writes {"pdf": base64} or {"error"} to stdout. No credentials, no access to /data."""
import base64
import json
import os
import signal
import sys


def _stop(_signum, _frame):
    """SIGTERM (the sheet took too long, recipe_import.browser_end): end like an error – Playwright closes the browser."""
    raise SystemExit(1)


def main():
    signal.signal(signal.SIGTERM, _stop)
    # started with python -I (isolated mode): the app's folder is not on the import path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import recipe_print
    from playwright.sync_api import Error as PlaywrightError

    a = json.loads(sys.stdin.read() or "{}")
    try:
        print(json.dumps({"pdf": base64.b64encode(recipe_print.render_pdf(a["html"])).decode()}))
    except (PlaywrightError, OSError, KeyError) as e:      # Chromium errors, missing input
        print(json.dumps({"error": str(e)[:1000]}))


main()
