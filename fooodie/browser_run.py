# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Import browser as its own process without root rights (started by recipe_import.page_load as pwuser).
Reads {url, steps, still, only_page, language} from stdin, writes the result as JSON (images base64) to stdout,
the progress as “##<percent> <text>” to stderr. No credentials, no access to /data."""
import base64
import json
import os
import signal
import sys


def _b64(x):
    return base64.b64encode(x).decode() if isinstance(x, (bytes, bytearray)) else None


def _stop(_signum, _frame):
    """SIGTERM (the import took too long, recipe_import.browser_end): end like an error – Playwright closes the browser
    and its driver on the way out instead of leaving them behind when the group is killed."""
    raise SystemExit(1)


def main():
    signal.signal(signal.SIGTERM, _stop)
    # started with python -I (isolated mode): the app's folder is not on the import path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import recipe_import
    import runtime
    from playwright.sync_api import Error as PlaywrightError

    a = json.loads(sys.stdin.read() or "{}")
    with runtime.keep_going():
        import i18n
        i18n.apply(a.get("language"))
    recipe_import.report = lambda p, t: print("##%d %s" % (p, t), file=sys.stderr, flush=True)
    try:
        r = dict(recipe_import.page_load_direct(a["url"], a.get("steps"), a.get("still", False), a.get("only_page", False)))
        if "image" in r:
            r["image"] = _b64(r["image"])
        if r.get("step_images"):
            r["step_images"] = [_b64(x) for x in r["step_images"]]
        print(json.dumps({"ok": r}))
    except recipe_import.Locked as e:
        print(json.dumps({"locked": str(e)}))
    except PlaywrightError as e:             # the browser's own words belong into the log
        print(str(e)[:1000], file=sys.stderr, flush=True)
        print(json.dumps({"error": str(recipe_import.not_loaded())}))
    except (RuntimeError, OSError, KeyError, ValueError) as e:      # own messages, missing or odd input
        print(json.dumps({"error": str(e)[:1000]}))


main()
