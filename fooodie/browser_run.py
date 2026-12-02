"""Import-Browser als eigener Prozess ohne Root-Rechte (gestartet von rezeptimport.seite_laden als pwuser).
Liest {url, schritte, still, nur_seite, sprache} von stdin, schreibt das Ergebnis als JSON (Bilder base64) nach stdout,
den Fortschritt als „##<prozent> <text>“ nach stderr. Keine Zugangsdaten, kein Zugriff auf /data."""
import base64
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recipe_import  # noqa: E402


def _b64(x):
    return base64.b64encode(x).decode() if isinstance(x, (bytes, bytearray)) else None


def main():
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
