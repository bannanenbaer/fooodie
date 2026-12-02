"""Import-Browser als eigener Prozess ohne Root-Rechte (gestartet von rezeptimport.seite_laden als pwuser).
Liest {url, schritte, still, nur_seite, sprache} von stdin, schreibt das Ergebnis als JSON (Bilder base64) nach stdout,
den Fortschritt als „##<prozent> <text>“ nach stderr. Keine Zugangsdaten, kein Zugriff auf /data."""
import base64
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rezeptimport  # noqa: E402


def _b64(x):
    return base64.b64encode(x).decode() if isinstance(x, (bytes, bytearray)) else None


def main():
    a = json.loads(sys.stdin.read() or "{}")
    try:
        import i18n
        i18n.setzen(a.get("sprache"))
    except Exception:  # noqa: BLE001
        pass
    rezeptimport.melde = lambda p, t: print("##%d %s" % (p, t), file=sys.stderr, flush=True)
    try:
        r = dict(rezeptimport._seite_laden_direkt(a["url"], a.get("schritte"), a.get("still", False), a.get("nur_seite", False)))
        if "bild" in r:
            r["bild"] = _b64(r["bild"])
        if r.get("schritt_bilder"):
            r["schritt_bilder"] = [_b64(x) for x in r["schritt_bilder"]]
        print(json.dumps({"ok": r}))
    except rezeptimport.Gesperrt as e:
        print(json.dumps({"gesperrt": str(e)}))
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"fehler": str(e)[:1000]}))


main()
