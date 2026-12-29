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

# Fensterbrett: gewaehlte Taste erkennen, belegte weglassen, selbst festgelegte zeigen
B = "/commands/custom/"
for liste, soll in (
        ("", (["<Alt>XF86LaunchA", "<Alt>XF86LaunchB", "F12", "keine"], "keine")),
        (B + "<Alt>XF86LaunchA   boskoop-mission-control fensterbrett\n" + B + "XF86LaunchA  boskoop-mission-control fenster",
         (["<Alt>XF86LaunchA", "<Alt>XF86LaunchB", "F12", "keine"], "<Alt>XF86LaunchA")),
        (B + "<Super>w  boskoop-fensterbrett\n" + B + "F12  guake\n/xfwm4/custom/<Alt>XF86LaunchB  close_window_key",
         (["<Super>w", "<Alt>XF86LaunchA", "keine"], "<Super>w"))):
    e.run = lambda *a, w=liste, **k: w + "\n"
    tasten, taste = e.fensterbrett_tasten()
    ok = ([t for t, _n in tasten], taste) == soll
    print(("  ok      " if ok else "  FEHLER  ") + "Taste fuer das Fensterbrett: %s" % taste)
    FEHLER |= not ok

print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
