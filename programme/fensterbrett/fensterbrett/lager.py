"""Was wo liegt: ~/.config/boskoop/fensterbrett.json. Dieses Modul kommt ohne GTK aus, damit die Anmeldung schnell
entscheiden kann, ob das Programm überhaupt gebraucht wird."""
import json
import os
import sys
import time

KONF = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "boskoop")
DATEI = os.path.join(KONF, "fensterbrett.json")
STILE = ("auto", "hell", "dunkel", "glas")
ZOOM = (.85, 1.0, 1.2)
ALTE_GROESSE = {"uhr": "s", "kalender": "s", "rechner": "s", "umrechner": "m", "zettel": "s"}


def _zahl(v, sonst=None):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) < 1e6 else sonst


class Lager:
    def __init__(self, datei=DATEI):
        self.datei = datei
        self.stil, self.zoom, self.tisch = "auto", 1.0, True
        self.teile, self.weg = [], []
        self.erst = True                # Fensterbrett noch nie geöffnet
        self.nr = 0
        self.uhr = 0
        self.laden()

    def kennung(self):
        self.nr += 1
        return "w%x-%x" % (int(time.time()) & 0xffffff, self.nr)

    # ---- Datei
    def laden(self):
        try:
            with open(self.datei, encoding="utf-8") as f:
                d = json.load(f)
        except FileNotFoundError:
            return
        except (OSError, ValueError) as e:
            print("fensterbrett: %s: %s" % (self.datei, e), file=sys.stderr)
            try:                        # kaputte Datei aufheben, nicht überschreiben
                os.replace(self.datei, self.datei + ".kaputt")
            except OSError:
                pass
            return
        if not isinstance(d, dict):
            return
        self.erst = d.get("fassung") == 2 and not d.get("begruesst")
        if d.get("stil") in STILE:
            self.stil = d["stil"]
        if _zahl(d.get("zoom")):
            self.zoom = min(ZOOM, key=lambda z: abs(z - d["zoom"]))
        self.tisch = d.get("tisch") is not False
        for t in d.get("teile") or []:
            t = self.pruefen(t, d.get("fassung"))
            if t:
                self.teile.append(t)
        self.weg = [t for t in (self.pruefen(t, 2) for t in d.get("weg") or []) if t][:10]

    def pruefen(self, t, fassung):
        if not isinstance(t, dict) or not isinstance(t.get("art"), str):
            return None
        if fassung == 2:
            return {"id": self.kennung(), "art": t["art"], "ort": "tisch" if t.get("ort") == "tisch" else "brett",
                    "groesse": t.get("groesse") if t.get("groesse") in ("s", "m", "l", "xl") else "s",
                    "x": _zahl(t.get("x")), "y": _zahl(t.get("y")), "schirm": t["schirm"] if isinstance(t.get("schirm"), str) else "",
                    "opt": t["opt"] if isinstance(t.get("opt"), dict) else {}}
        # Fensterbrett der ersten Fassung: die Plätze werden neu vergeben, weil die Kacheln andere Größen haben
        opt = {}
        if t["art"] == "zettel":
            opt = {"text": str(t.get("text") or ""), "farbe": t.get("farbe") if t.get("farbe") in ("gelb", "rosa", "blau", "gruen") else "gelb"}
        return {"id": self.kennung(), "art": t["art"], "ort": "brett", "groesse": ALTE_GROESSE.get(t["art"], "s"), "x": _zahl(t.get("x")),
                "y": _zahl(t.get("y")), "schirm": "", "opt": opt, "alt": True}

    def daten(self):
        ohne = lambda t: {k: v for k, v in t.items() if k in ("art", "ort", "groesse", "x", "y", "schirm", "opt")}     # noqa: E731
        return {"fassung": 2, "stil": self.stil, "zoom": self.zoom, "tisch": self.tisch, "begruesst": not self.erst,
                "teile": [ohne(t) for t in self.teile],
                "weg": [ohne(t) for t in self.weg]}

    def merken(self):
        """bald speichern (mehrere Änderungen auf einmal)"""
        from gi.repository import GLib
        if not self.uhr:
            self.uhr = GLib.timeout_add(700, self.sichern)

    def sichern(self):
        if self.uhr:
            from gi.repository import GLib
            GLib.source_remove(self.uhr)
            self.uhr = 0
        try:
            os.makedirs(os.path.dirname(self.datei), mode=0o700, exist_ok=True)
            neu = "%s.%d.neu" % (self.datei, os.getpid())
            with open(os.open(neu, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
                json.dump(self.daten(), f, ensure_ascii=False, indent=1)
            os.replace(neu, self.datei)
        except OSError as e:
            print("fensterbrett: %s" % e, file=sys.stderr)
        return False

    # ---- Teile
    def dazu(self, art, groesse, ort, x=None, y=None, schirm="", opt=None):
        t = {"id": self.kennung(), "art": art, "ort": ort, "groesse": groesse, "x": x, "y": y, "schirm": schirm, "opt": dict(opt or {})}
        self.teile.append(t)
        self.merken()
        return t

    def entfernen(self, t):
        self.teile = [a for a in self.teile if a is not t]
        if t["opt"] or len(self.weg) < 4:           # Leeres nicht ewig aufheben
            self.weg = [t] + self.weg[:9]
        self.merken()

    def zurueckholen(self, t):
        self.weg = [a for a in self.weg if a is not t]
        t["id"] = self.kennung()
        self.teile.append(t)
        self.merken()

    def am(self, ort):
        return [t for t in self.teile if t["ort"] == ort]

    def gebraucht(self, jetzt=None):
        """Muss das Programm bei der Anmeldung starten? Nur für Widgets am Schreibtisch oder einen laufenden Wecker."""
        jetzt = time.time() if jetzt is None else jetzt
        return (self.tisch and any(t["ort"] == "tisch" for t in self.teile)) or \
            any((_zahl(t["opt"].get("ende"), 0) or 0) > jetzt for t in self.teile)
