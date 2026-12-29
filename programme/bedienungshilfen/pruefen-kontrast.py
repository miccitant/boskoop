#!/usr/bin/python3 -I
"""Prueft „Kontrast erhöhen“ ohne Fenster und ohne die Sitzung: eigenes HOME, nachgebildetes Thema und xfconf.
   python3 -I programme/bedienungshilfen/pruefen-kontrast.py"""
import importlib.machinery
import importlib.util
import os
import shutil
import sys
import tempfile

H = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(tempfile.mkdtemp(), "Zu Hause Ä")      # Leerzeichen und Umlaut im Pfad
os.makedirs(T)
os.environ["HOME"] = T
os.environ.pop("XDG_CONFIG_HOME", None)
sys.dont_write_bytecode = True
lader = importlib.machinery.SourceFileLoader("hilfen", os.path.join(H, "boskoop-hilfen"))
h = importlib.util.module_from_spec(importlib.util.spec_from_loader("hilfen", lader))
lader.exec_module(h)
FEHLER = 0


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


werte = {"/Net/ThemeName": "Boskoop-Test"}
gsettings = {}
h.xget = lambda _k, e: werte.get(e)
h.xset = lambda _k, e, _t, v: werte.__setitem__(e, v)


def ok(*cmd, **_kw):
    if cmd[:2] == ("gsettings", "set"):
        gsettings[cmd[2:4]] = cmd[4]
    return True


h.ok = ok
THEMEN = os.path.join(T, ".local/share/themes")
for t in ("Boskoop-Test", "Boskoop-Test-dark"):
    os.makedirs(os.path.join(THEMEN, t, "gtk-3.0"))
    os.makedirs(os.path.join(THEMEN, t, "xfwm4"))
    for e in ("gtk.css", "gtk-dark.css"):
        with open(os.path.join(THEMEN, t, "gtk-3.0", e), "w") as f:
            f.write("a { color: red; }\n")
os.makedirs(os.path.dirname(h.GTK_CSS))
with open(h.GTK_CSS, "w", encoding="utf-8") as f:
    f.write("#eigen { color: red; }\n\n" + h.KONTRAST_ANFANG + "\nbutton { border: 1px; }\n" + h.KONTRAST_ENDE + "\n")

h.setzen("kontrast", "1")
z = os.path.join(THEMEN, "Boskoop-Test-kontrast")
css = open(os.path.join(z, "gtk-3.0/gtk.css"), encoding="utf-8").read()
pruef("an: Thema wechselt den Namen, offene Fenster zeichnen sich neu", werte["/Net/ThemeName"] == "Boskoop-Test-kontrast")
pruef("Zusatz-Thema baut auf dem laufenden auf", "Boskoop-Test/gtk-3.0/gtk.css" in css and h.KONTRAST_DATEI in css)
pruef("Pfad mit Leerzeichen und Umlaut ist eine gueltige Adresse", "Zu%20Hause%20%C3%84" in css)
pruef("auch die dunkle Fassung", os.path.isfile(os.path.join(z, "gtk-3.0/gtk-dark.css")))
pruef("Fensterrahmen sind verlinkt", os.path.isdir(os.path.join(z, "xfwm4")))
pruef("alte Regel ist aus gtk.css verschwunden, Eigenes bleibt",
      open(h.GTK_CSS, encoding="utf-8").read() == "#eigen { color: red; }\n\n")
pruef("Portal meldet hohen Kontrast (Firefox, Chrome)", gsettings.get(("org.x.apps.portal", "high-contrast")) == "true")
h.setzen("kontrast", "1")
pruef("zweimal an bleibt gleich", werte["/Net/ThemeName"] == "Boskoop-Test-kontrast")
pruef("Hell/Dunkel: anderes Thema bekommt auch Kontrast",
      h.kontrast_thema("Boskoop-Test-dark") == "Boskoop-Test-dark-kontrast")
h.setzen("kontrast", "0")
pruef("aus: wieder das normale Thema", werte["/Net/ThemeName"] == "Boskoop-Test")
pruef("aus: Zusatz-Themen sind weg, die echten bleiben", sorted(os.listdir(THEMEN)) == ["Boskoop-Test", "Boskoop-Test-dark"])
pruef("aus: Portal meldet normal", gsettings.get(("org.x.apps.portal", "high-contrast")) == "false")
werte["/Net/ThemeName"] = "Gibt-Es-Nicht"
h.setzen("kontrast", "1")
pruef("unbekanntes Thema bleibt, wie es ist", werte["/Net/ThemeName"] == "Gibt-Es-Nicht")
shutil.rmtree(os.path.dirname(T), ignore_errors=True)
sys.exit(FEHLER)
