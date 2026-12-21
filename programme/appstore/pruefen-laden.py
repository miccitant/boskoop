#!/usr/bin/python3 -I
"""Prueft "Laden" im App Store: Das Paketwerkzeug (hier eine Attrappe, die viel auf stderr schreibt) muss zu Ende
   laufen - auch wenn es mehr schreibt, als eine Leitung fasst, und auch wenn das Fenster mittendrin zugeht.
   Ohne root, ohne Paketverwaltung, eigenes Xvfb im eigenen Netz-Namensraum:
   python3 -I programme/appstore/pruefen-laden.py"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
if not os.environ.get("APPSTORE_IM_NAMENSRAUM"):
    if not (shutil.which("Xvfb") and shutil.which("unshare") and shutil.which("xprop")):
        print("Braucht Xvfb, unshare und xprop.")
        sys.exit(2)
    os.environ["APPSTORE_IM_NAMENSRAUM"] = "1"
    os.execvp("unshare", ["unshare", "-rn", sys.executable, "-I", os.path.abspath(__file__)])

T = tempfile.mkdtemp()
x = subprocess.Popen(["Xvfb", ":90", "-screen", "0", "1024x768x24", "-nolisten", "tcp", "-noreset"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.environ.update(DISPLAY=":90", HOME=T, XDG_RUNTIME_DIR=T, NO_AT_BRIDGE="1", LANGUAGE="de")
for _ in range(50):
    if subprocess.run(["xprop", "-root"], capture_output=True).returncode == 0:
        break
    time.sleep(0.1)

# Attrappe fuer "pkexec apt-get install": schreibt 300 KB auf stderr (mehr als eine Leitung fasst), dann fertig
MARKE = os.path.join(T, "fertig")
ersatz = os.path.join(T, "installieren")
with open(ersatz, "w") as f:
    f.write("#!/bin/sh\nsleep 0.5\ni=0; while [ $i -lt 3000 ]; do echo \"debconf: Zeile $i %s\" >&2; i=$((i+1)); done\n"
            "touch %s\n" % ("x" * 80, MARKE))
os.chmod(ersatz, 0o755)

# Fenster in eigenem Prozess: "Laden" druecken, nach 0,3 s Fenster zu, Prozess endet
FENSTER = r'''
import importlib.machinery, importlib.util, sys
lader = importlib.machinery.SourceFileLoader("appstore", sys.argv[1])
spec = importlib.util.spec_from_loader("appstore", lader); a = importlib.util.module_from_spec(spec); lader.exec_module(a)
a.KATALOG[:] = [("entdecken", "Testprogramm", "apt", "testprogramm", "", "Nur ein Test")]
a.installiert = lambda e: False
a.befehl_laden = lambda e: [sys.argv[2]]
import gi; gi.require_version("Gtk", "3.0"); from gi.repository import GLib, Gtk
def knoepfe(w):
    if isinstance(w, Gtk.Button) and w.get_label() == "Laden":
        yield w
    if isinstance(w, Gtk.Container):
        for c in w.get_children():
            yield from knoepfe(c)
def los():
    for fenster in Gtk.Window.list_toplevels():
        for k in knoepfe(fenster):
            k.clicked(); print("geklickt", flush=True)
            GLib.timeout_add(300, lambda: [f.destroy() for f in Gtk.Window.list_toplevels() if f.get_title()] and False)
            return False
    return True
GLib.timeout_add(500, los)
GLib.timeout_add(8000, Gtk.main_quit)
a.fenster()
'''
r = subprocess.run([sys.executable, "-I", "-c", FENSTER, os.path.join(H, "boskoop-appstore"), ersatz],
                   capture_output=True, text=True, timeout=30)
geklickt = "geklickt" in r.stdout
for _ in range(50):
    if os.path.exists(MARKE):
        break
    time.sleep(0.1)
FEHLER = 0
for text, ja in (("\"Laden\" gedrueckt", geklickt),
                 ("Fenster mittendrin zu: das Paketwerkzeug laeuft trotzdem zu Ende", os.path.exists(MARKE))):
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja
if not geklickt:
    print(r.stderr[-800:])
x.terminate()
shutil.rmtree(T, ignore_errors=True)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
