# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Import browser as its own process without root rights (started by recipe_import.page_load as pwuser).
Reads {url, steps, still, only_page, language} from stdin, writes the result as JSON (images base64) to stdout,
the progress as “##<percent> <text>” to stderr. No credentials, no access to /data."""
import base64
import json
import os
import sys


def _b64(x):
    return base64.b64encode(x).decode() if isinstance(x, (bytes, bytearray)) else None


def main():
    # started with python -I (isolated mode): the app's folder is not on the import path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import recipe_import

    a = json.loads(sys.stdin.read() or "{}")
    try:
        import i18n
        i18n.apply(a.get("language"))
    except Exception:  # noqa: BLE001
        pass
    recipe_import.report = lambda p, t: print("##%d %s" % (p, t), file=sys.stderr, flush=True)
    try:
        r = dict(recipe_import._page_load_direct(a["url"], a.get("steps"), a.get("still", False), a.get("only_page", False)))
        if "image" in r:
            r["image"] = _b64(r["image"])
        if r.get("step_images"):
            r["step_images"] = [_b64(x) for x in r["step_images"]]
        print(json.dumps({"ok": r}))
    except recipe_import.Locked as e:
        print(json.dumps({"locked": str(e)}))
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"error": str(e)[:1000]}))


main()
