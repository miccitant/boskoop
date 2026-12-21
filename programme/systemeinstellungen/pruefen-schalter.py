#!/usr/bin/python3 -I
"""Prueft Schalter, deren Umschalten im Hintergrund laeuft (Firewall, Strom sparen, Luefter, automatische Updates):
   Klappt es nicht (Fehler, Passwort abgebrochen), muss der Schalter zurueckspringen, statt "an" zu zeigen.
   Ohne root, eigenes Xvfb im eigenen Netz-Namensraum:  python3 -I programme/systemeinstellungen/pruefen-schalter.py"""
import importlib.machinery
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
if not os.environ.get("SCHALTER_IM_NAMENSRAUM"):
    if not (shutil.which("Xvfb") and shutil.which("unshare")):
        print("Braucht Xvfb und unshare.")
        sys.exit(2)
    os.environ["SCHALTER_IM_NAMENSRAUM"] = "1"
    os.execvp("unshare", ["unshare", "-rn", sys.executable, "-I", os.path.abspath(__file__)])

T = tempfile.mkdtemp()
x = subprocess.Popen(["Xvfb", ":84", "-screen", "0", "800x600x24", "-nolisten", "tcp", "-noreset"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.environ.update(DISPLAY=":84", HOME=T, XDG_RUNTIME_DIR=T, NO_AT_BRIDGE="1")
for _ in range(50):
    if subprocess.run(["xprop", "-root"], capture_output=True).returncode == 0:
        break
    time.sleep(0.1)
sys.argv = ["boskoop-einstellungen"]
e = importlib.machinery.SourceFileLoader("einstellungen", os.path.join(H, "boskoop-einstellungen")).load_module()
from gi.repository import GLib  # noqa: E402

FEHLER = 0


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


def warten(bis, sek=3):
    ende = time.time() + sek
    ctx = GLib.MainContext.default()
    while time.time() < ende and not bis():
        ctx.iteration(False)
        time.sleep(0.01)


# 1. die Hilfsfunktion selbst
for geklappt in (False, True):
    rufe = []

    def aendern(w, fertig, g=geklappt):
        rufe.append(w)
        e.im_hintergrund(lambda: g, lambda erg: fertig(erg) or None)
    zeile = e.schalter_zurueck("Probe", False, aendern)
    zeile.schalter.set_active(True)
    gesperrt = not zeile.schalter.get_sensitive()
    warten(lambda: zeile.schalter.get_sensitive())
    soll = geklappt
    pruef("Umschalten %s: Schalter danach %s, waehrenddessen gesperrt, nur ein Aufruf"
          % ("klappt" if geklappt else "scheitert", "an" if soll else "wieder aus"),
          zeile.schalter.get_active() == soll and gesperrt and rufe == [True])

# 2. die Stellen in den Einstellungen benutzen sie (sonst zeigten sie nach einem Fehlschlag weiter "an")
q = open(os.path.join(H, "boskoop-einstellungen"), encoding="utf-8").read()
for name in ('_("Firewall")', '_("Automatisch aktualisieren")', '_("Neue Lüftersteuerung (Klima)")',
             "titel, an, lambda w, z, n=name"):
    pruef("%s springt bei Fehlschlag zurueck" % name, re.search(r"schalter_zurueck\(" + re.escape(name), q) is not None)

x.terminate()
shutil.rmtree(T, ignore_errors=True)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
