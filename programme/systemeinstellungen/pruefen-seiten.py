#!/usr/bin/python3 -I
"""Prueft Teile der Systemeinstellungen, die eine ganze Seite am Laden hindern koennen, ohne Fenster.
   python3 -I programme/systemeinstellungen/pruefen-seiten.py"""
import importlib.machinery
import os
import sys
import tempfile

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ["HOME"] = T
os.environ.pop("DISPLAY", None)
sys.argv = ["boskoop-einstellungen"]
e = importlib.machinery.SourceFileLoader("einstellungen", os.path.join(H, "boskoop-einstellungen")).load_module()
FEHLER = 0

# Xfce: xdg-settings haengt an den Helfernamen nur ".desktop" an; diese Dateien gibt es meist nicht
for wert in ("brave.desktop", "custom-WebBrowser.desktop", "debian-sensible-browser.desktop", ""):
    e.run = lambda *a, w=wert, **k: w + "\n"
    try:
        liste, jetzt = e.browser_liste()
        ok = jetzt == wert
    except Exception as x:  # noqa: BLE001
        ok = False
        wert += " (%s: %s)" % (type(x).__name__, x)
    print(("  ok      " if ok else "  FEHLER  ") + "Standardbrowser %r: Seite \"Schreibtisch & Dock\" laedt" % wert)
    FEHLER |= not ok

print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
