#!/usr/bin/python3 -I
"""Prueft die Schalter im Willkommen-Fenster: Klappt das Umschalten nicht (Passwort abgebrochen, Fehler), springt
   der Schalter einmal zurueck - und loest dabei nicht erneut ein Umschalten aus (vorher: Passwortfenster nach
   Passwortfenster).  Ohne root, eigenes Xvfb im eigenen Netz-Namensraum, pkexec ist eine Attrappe:
   python3 -I programme/willkommen/pruefen-schalter.py"""
import importlib.machinery
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
if not os.environ.get("WILLKOMMEN_IM_NAMENSRAUM"):
    if not (shutil.which("Xvfb") and shutil.which("unshare") and shutil.which("xprop")):
        print("Braucht Xvfb, unshare und xprop.")
        sys.exit(2)
    os.environ["WILLKOMMEN_IM_NAMENSRAUM"] = "1"
    os.execvp("unshare", ["unshare", "-rn", sys.executable, "-I", os.path.abspath(__file__)])

T = tempfile.mkdtemp()
os.makedirs(os.path.join(T, "bin"))
ZAEHLER = os.path.join(T, "pkexec-aufrufe")
with open(os.path.join(T, "bin", "pkexec"), "w") as f:      # Passwortfenster: "Abbrechen"
    f.write("#!/bin/sh\necho x >> %s\nexit 126\n" % ZAEHLER)
with open(os.path.join(T, "bin", "gsettings"), "w") as f:
    f.write("#!/bin/sh\nexit 0\n")
for n in ("pkexec", "gsettings"):
    os.chmod(os.path.join(T, "bin", n), 0o755)
x = subprocess.Popen(["Xvfb", ":88", "-screen", "0", "800x600x24", "-nolisten", "tcp", "-noreset"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.environ.update(DISPLAY=":88", HOME=T, XDG_RUNTIME_DIR=T, NO_AT_BRIDGE="1",
                  PATH=os.path.join(T, "bin") + ":" + os.environ["PATH"])
for _ in range(50):
    if subprocess.run(["xprop", "-root"], capture_output=True).returncode == 0:
        break
    time.sleep(0.1)
sys.argv = ["willkommen"]
lader = importlib.machinery.SourceFileLoader("willkommen", os.path.join(H, "willkommen"))
spec = importlib.util.spec_from_loader("willkommen", lader)
w = importlib.util.module_from_spec(spec)
lader.exec_module(w)
from gi.repository import GLib, Gtk  # noqa: E402

FEHLER = 0


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


def laufen(sekunden):
    GLib.timeout_add(int(sekunden * 1000), lambda: (Gtk.main_quit(), False)[1])
    Gtk.main()


def schalter(widget):
    if isinstance(widget, Gtk.Switch):
        return [widget]
    if isinstance(widget, Gtk.Container):
        return [s for c in widget.get_children() for s in schalter(c)]
    return []


# 1. Automatische Updates: Passwort abgebrochen
karte = w.auto_updates_karte(True)
fenster = Gtk.Window()
fenster.add(karte)
fenster.show_all()
sw = schalter(karte)[0]
vorher = sw.get_active()
sw.set_active(not vorher)
laufen(3)
n = len(open(ZAEHLER).read().split()) if os.path.exists(ZAEHLER) else 0
pruef("Updates: Passwort abgebrochen fragt genau einmal (%d mal gefragt)" % n, n == 1)
pruef("Updates: Schalter steht wieder wie vorher", sw.get_active() == vorher)

# 2. Extras: Umschalten scheitert
aufrufe = []
w.set_extra = lambda key, an: aufrufe.append((key, an)) and False
Gtk.MessageDialog.run = lambda self: Gtk.ResponseType.OK
seite = w.ExtrasPage(live=True)
fenster2 = Gtk.Window()
fenster2.add(seite)
fenster2.show_all()
sw = schalter(seite)[0]
vorher = sw.get_active()
sw.set_active(not vorher)
laufen(2)
pruef("Extras: Fehlschlag schaltet genau einmal (%d mal)" % len(aufrufe), len(aufrufe) == 1)
pruef("Extras: Schalter steht wieder wie vorher", sw.get_active() == vorher)

# 3. Extras: Ausnahme beim Umschalten -> Schalter wieder bedienbar
w.set_extra = lambda key, an: (_ for _ in ()).throw(OSError("Platte voll"))
sw.set_active(not vorher)
laufen(2)
pruef("Extras: Ausnahme laesst den Schalter nicht grau stehen", sw.get_sensitive())

x.terminate()
shutil.rmtree(T, ignore_errors=True)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
