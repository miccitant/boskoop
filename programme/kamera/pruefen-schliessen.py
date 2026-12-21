#!/usr/bin/python3 -I
"""Prueft das Kamera-Fenster: Waehrend die Kamera eingerichtet wird (Helfer laeuft als root und schreibt in die
   Leitung des Fensters), darf Schliessen das Fenster nicht zumachen - sonst stirbt der Helfer mittendrin.
   Ohne root, Helfer und pkexec sind Attrappen, eigenes Xvfb im eigenen Netz-Namensraum:
   python3 -I programme/kamera/pruefen-schliessen.py"""
import importlib.machinery
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
if not os.environ.get("KAMERA_IM_NAMENSRAUM"):
    if not (shutil.which("Xvfb") and shutil.which("unshare") and shutil.which("xprop")):
        print("Braucht Xvfb, unshare und xprop.")
        sys.exit(2)
    os.environ["KAMERA_IM_NAMENSRAUM"] = "1"
    os.execvp("unshare", ["unshare", "-rn", sys.executable, "-I", os.path.abspath(__file__)])

T = tempfile.mkdtemp()
MARKE = os.path.join(T, "fertig")
os.makedirs(os.path.join(T, "bin"))
with open(os.path.join(T, "bin", "pkexec"), "w") as f:
    f.write('#!/bin/sh\nexec "$@"\n')
with open(os.path.join(T, "kamera"), "w") as f:
    f.write('#!/bin/sh\ncase "$1" in\n  status) echo fehlt;;\n'
            '  *) i=0; while [ $i -lt 20 ]; do echo "Schritt $i"; i=$((i+1)); sleep 0.1; done; touch %s;;\nesac\n' % MARKE)
for n in ("bin/pkexec", "kamera"):
    os.chmod(os.path.join(T, n), 0o755)
x = subprocess.Popen(["Xvfb", ":92", "-screen", "0", "800x600x24", "-nolisten", "tcp", "-noreset"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.environ.update(DISPLAY=":92", HOME=T, XDG_RUNTIME_DIR=T, NO_AT_BRIDGE="1", LANGUAGE="de",
                  BOSKOOP_KAMERA=os.path.join(T, "kamera"), PATH=os.path.join(T, "bin") + ":" + os.environ["PATH"])
for _ in range(50):
    if subprocess.run(["xprop", "-root"], capture_output=True).returncode == 0:
        break
    time.sleep(0.1)
# Fenster in eigenem Prozess (endet, wenn es zugeht - wie das echte Programm)
FENSTER = r'''
import importlib.machinery, importlib.util, sys
lader = importlib.machinery.SourceFileLoader("kamera", sys.argv[1])
spec = importlib.util.spec_from_loader("kamera", lader); k = importlib.util.module_from_spec(spec); lader.exec_module(k)
import gi; gi.require_version("Gtk", "3.0"); from gi.repository import GLib, Gtk
def los():
    for w in Gtk.Window.list_toplevels():
        if hasattr(w, "los"):
            w.los("einrichten")
            GLib.timeout_add(400, lambda: (w.close(), False)[1])
            return False
    return True
GLib.timeout_add(300, los)
GLib.timeout_add(10000, Gtk.main_quit)
k.fenster()
'''
r = subprocess.run([sys.executable, "-I", "-c", FENSTER, os.path.join(H, "boskoop-kamera-fenster")],
                   capture_output=True, text=True, timeout=30)
for _ in range(40):
    if os.path.exists(MARKE):
        break
    time.sleep(0.1)
ok = os.path.exists(MARKE)
print(("  ok      " if ok else "  FEHLER  ") + "Schliessen beim Einrichten: der Helfer laeuft zu Ende")
x.terminate()
shutil.rmtree(T, ignore_errors=True)
print("Alles in Ordnung." if ok else "Es gab Fehler.")
sys.exit(0 if ok else 1)
