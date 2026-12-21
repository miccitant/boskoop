#!/usr/bin/python3 -I
"""Prueft: Wird das Pflücker-Fenster geschlossen, waehrend ein Programm entfernt wird, laeuft das Entfernen zu Ende
   (sonst stirbt der Helfer, der als root in die Leitung des Fensters schreibt, mittendrin).
   Ohne root, ohne Paketverwaltung, eigenes Xvfb im eigenen Netz-Namensraum:
   python3 -I programme/pfluecker/pruefen-schliessen.py"""
import importlib.machinery
import os
import shutil
import subprocess
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
if not os.environ.get("PFLUECKER_IM_NAMENSRAUM"):
    if not (shutil.which("Xvfb") and shutil.which("unshare") and shutil.which("xprop")):
        print("Braucht Xvfb, unshare und xprop.")
        sys.exit(2)
    os.environ["PFLUECKER_IM_NAMENSRAUM"] = "1"
    os.execvp("unshare", ["unshare", "-rn", sys.executable, "-I", os.path.abspath(__file__)])

T = tempfile.mkdtemp()
x = subprocess.Popen(["Xvfb", ":87", "-screen", "0", "800x600x24", "-nolisten", "tcp", "-noreset"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.environ.update(DISPLAY=":87", HOME=T, XDG_RUNTIME_DIR=T, NO_AT_BRIDGE="1", LANGUAGE="de")
for _ in range(50):
    if subprocess.run(["xprop", "-root"], capture_output=True).returncode == 0:
        break
    time.sleep(0.1)
sys.argv = ["boskoop-pfluecker"]
p = importlib.machinery.SourceFileLoader("pfluecker", os.path.join(H, "boskoop-pfluecker")).load_module()
import gi  # noqa: E402
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

stand = {"fertig": False, "geschlossen_bei": None}
p.kern.register = lambda: {"sl": {"art": "apt", "kennung": "sl", "titel": "SL", "desktop": ""}}
Gtk.MessageDialog.run = lambda self: Gtk.ResponseType.OK      # "Entfernen" bestaetigt


def langsam(k, *a, **kw):   # Ersatz fuer das echte Entfernen: dauert, Ende wird gemerkt
    time.sleep(2)
    stand["fertig"] = True


p.laden.entfernen = langsam


def schliessen():
    for w in Gtk.Window.list_toplevels():
        if w.get_title() == "Pflücker" or isinstance(w.get_titlebar(), Gtk.HeaderBar):
            w.close()       # wie Klick auf den Schliessen-Knopf
    stand["geschlossen_bei"] = time.time()
    return False


GLib.timeout_add(800, schliessen)
GLib.timeout_add(8000, Gtk.main_quit)    # Notbremse
try:
    p.fenster(entfernen_schluessel="sl")
finally:
    x.terminate()
    shutil.rmtree(T, ignore_errors=True)

ok = stand["geschlossen_bei"] is not None and stand["fertig"]
print(("  ok      " if ok else "  FEHLER  ") + "Fenster schliessen beim Entfernen: Entfernen laeuft zu Ende")
print("Alles in Ordnung." if ok else "Es gab Fehler.")
sys.exit(0 if ok else 1)
