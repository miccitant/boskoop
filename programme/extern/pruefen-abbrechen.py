#!/usr/bin/python3 -I
"""Prueft "Auf externe Platte installieren": Waehrend die anderen Platten ausgeblendet werden ("Weiter"), duerfen
   Abbrechen und Schliessen das Fenster nicht zumachen (sonst raeumt niemand auf, die eingebaute Platte bliebe bis
   zum Neustart unsichtbar). Und: haengt "sudo -n", wird der Helfer nicht noch einmal per pkexec gestartet.
   Ohne root, Helfer nachgebildet, eigenes Xvfb im eigenen Netz-Namensraum:
   python3 -I programme/extern/pruefen-abbrechen.py"""
import importlib.machinery
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
if not os.environ.get("EXTERN_IM_NAMENSRAUM"):
    if not (shutil.which("Xvfb") and shutil.which("unshare") and shutil.which("xprop")):
        print("Braucht Xvfb, unshare und xprop.")
        sys.exit(2)
    os.environ["EXTERN_IM_NAMENSRAUM"] = "1"
    os.execvp("unshare", ["unshare", "-rn", sys.executable, "-I", os.path.abspath(__file__)])

T = tempfile.mkdtemp()
x = subprocess.Popen(["Xvfb", ":91", "-screen", "0", "1024x768x24", "-nolisten", "tcp", "-noreset"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.environ.update(DISPLAY=":91", HOME=T, XDG_RUNTIME_DIR=T, NO_AT_BRIDGE="1", LANGUAGE="de", BOSKOOP_EXTERN_TEST="1")
for _ in range(50):
    if subprocess.run(["xprop", "-root"], capture_output=True).returncode == 0:
        break
    time.sleep(0.1)
lader = importlib.machinery.SourceFileLoader("extern", os.path.join(H, "boskoop-extern-fenster"))
spec = importlib.util.spec_from_loader("extern", lader)
e = importlib.util.module_from_spec(spec)
lader.exec_module(e)
FEHLER = 0


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


# 1. haengendes "sudo -n": kein zweiter Start per pkexec
aufrufe = []


def run(befehl, **_k):
    aufrufe.append(befehl[0])
    raise subprocess.TimeoutExpired(befehl, 180)


echt_run = e.subprocess.run
e.subprocess.run = run
ok, _text = e.als_root("vorbereiten", "sdx")
e.subprocess.run = echt_run
pruef("sudo haengt: Helfer nicht ein zweites Mal gestartet (%s)" % aufrufe, aufrufe == ["sudo"] and not ok)

# 2. Fenster: "Weiter", dann sofort Abbrechen/Schliessen
e.platten = lambda: [{"name": "sdx", "bytes": 64 << 30, "verbindung": "usb3", "passt": True, "modell": "Test",
                      "groesse": "64 GB", "text": "Test"}]
e.als_root = lambda *a: (time.sleep(1.5), (True, ""))[1]
import gi  # noqa: E402
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402
stand = {}


def los():
    w = [f for f in Gtk.Window.list_toplevels() if hasattr(f, "vorbereiten")]
    if not w:
        return True
    w = w[0]
    w.auswahl = "sdx"
    w.vorbereiten()
    stand["abbrechen_bedienbar"] = w.abbrechen.get_sensitive() if hasattr(w, "abbrechen") else True
    w.close()                                # Schliessen-Knopf
    GLib.timeout_add(500, lambda: (stand.__setitem__("offen", w.get_visible()), Gtk.main_quit(), False)[2])
    return False


GLib.timeout_add(300, los)
GLib.timeout_add(8000, Gtk.main_quit)
try:
    e.fenster()
except SystemExit:
    pass
pruef("waehrend des Ausblendens: Abbrechen gesperrt", stand.get("abbrechen_bedienbar") is False)
pruef("waehrend des Ausblendens: Schliessen macht das Fenster nicht zu", stand.get("offen") is True)
x.terminate()
shutil.rmtree(T, ignore_errors=True)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
