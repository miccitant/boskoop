#!/usr/bin/python3 -I
"""Prueft das Installieren von Flatpak-Dateien mit einem nachgemachten flatpak-Befehl: echter Fortschritt, Fehler,
   nur ein Fenster je Programm (Downloads-Wache + Doppelklick) und Abbrechen waehrend des Ladens.
   Ohne root, eigenes Xvfb im eigenen Netz-Namensraum:  python3 -I programme/fremde-programme/pruefen-flatpak.py"""
import importlib.machinery
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.join(H, "boskoop-flatpak")
if not os.environ.get("FLATPAK_IM_NAMENSRAUM"):
    if not (shutil.which("Xvfb") and shutil.which("unshare") and shutil.which("xdotool")):
        print("Braucht Xvfb, unshare und xdotool.")
        sys.exit(2)
    os.environ["FLATPAK_IM_NAMENSRAUM"] = "1"
    os.execvp("unshare", ["unshare", "-rn", sys.executable, "-I", os.path.abspath(__file__)])

T = tempfile.mkdtemp()
ZAEHLER = os.path.join(T, "laeufe")
FALSCH = r'''#!/bin/sh
[ "$1" = install ] || exit 1
echo x >> "%s"
[ -e "%s/fehler" ] && { echo 'error: While fetching https://x: Could not connect'; exit 1; }
printf ' 1.     org.test.Platform    1         i     q   < 300.0\302\240MB\r\n 2.     org.test.Spiel  stable  i  q  < 100.0\302\240MB\r\n'
printf '\033[6n\rInstalling 1/2… \033[2m██\033[22m      50%%%%  1.0\302\240MB/s'
if [ -e "%s/lang" ]; then exec sleep 60; fi
printf '\033[6n\rInstalling 2/2… \033[2m██\033[22m      50%%%%\r\n'
''' % (ZAEHLER, T, T)
os.makedirs(os.path.join(T, "bin"))
with open(os.path.join(T, "bin/flatpak"), "w", encoding="utf-8") as f:
    f.write(FALSCH)
os.chmod(os.path.join(T, "bin/flatpak"), 0o755)
os.environ.update(DISPLAY=":86", HOME=T, XDG_RUNTIME_DIR=T, NO_AT_BRIDGE="1", LANGUAGE="de",
                  PATH=os.path.join(T, "bin") + ":" + os.environ["PATH"])
ref = os.path.join(T, "Spiel.flatpakref")
with open(ref, "w") as f:
    f.write("[Flatpak Ref]\nTitle=Spiel\nName=org.test.Spiel\nBranch=stable\nUrl=http://x/\nIsRuntime=false\n")
sys.dont_write_bytecode = True
lader = importlib.machinery.SourceFileLoader("bf", PROG)
bf = importlib.util.module_from_spec(importlib.util.spec_from_loader("bf", lader))
lader.exec_module(bf)
FEHLER = 0


def pruef(name, ok):
    global FEHLER
    print(("  ok      " if ok else "  FEHLER  ") + name)
    FEHLER |= not ok


def warten(was, sekunden=10):
    ende = time.time() + sekunden
    while time.time() < ende:
        if was():
            return True
        time.sleep(0.1)
    return False


def laeufe():
    return len(open(ZAEHLER).read().split()) if os.path.exists(ZAEHLER) else 0


gemeldet = []
erfolg, grund, _z = bf.ausfuehren(ref, bf.lesen(ref), lambda t, a: gemeldet.append((t, a)))
pruef("installiert", erfolg)
pruef("Fortschritt nach Groesse gewichtet", [a for _t, a in gemeldet] == [0.375, 0.875])
pruef("nennt die MB", gemeldet[0][0] == "Wird geladen … 150 von 400 MB")
open(os.path.join(T, "fehler"), "w").close()
erfolg, grund, zeile = bf.ausfuehren(ref, bf.lesen(ref))
pruef("kein Netz wird erkannt", not erfolg and grund == "netz" and zeile.startswith("While fetching"))
os.remove(os.path.join(T, "fehler"))

open(os.path.join(T, "lang"), "w").close()
x = subprocess.Popen(["Xvfb", ":86", "-screen", "0", "800x600x24", "-nolisten", "tcp", "-noreset"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    warten(lambda: subprocess.run(["xdotool", "getdisplaygeometry"], capture_output=True).returncode == 0)

    def fenster():
        return subprocess.run(["xdotool", "search", "--onlyvisible", "--name", "^boskoop$"], capture_output=True,
                              text=True).stdout.split()
    vorher = laeufe()
    erstes = subprocess.Popen([sys.executable, "-I", PROG, ref])
    pruef("Fenster geht auf", warten(lambda: len(fenster()) == 1))
    zweites = subprocess.Popen([sys.executable, "-I", PROG, ref])
    pruef("zweiter Doppelklick: kein zweites Fenster", warten(lambda: zweites.poll() is not None)
          and len(fenster()) == 1 and erstes.poll() is None)
    time.sleep(1.2)                                   # in der ersten Sekunde gelten keine Tasten
    subprocess.run(["xdotool", "windowfocus", "--sync", fenster()[0], "key", "Return"])
    pruef("Installieren laeuft", warten(lambda: laeufe() == vorher + 1))
    time.sleep(1)
    if os.environ.get("BILD"):               # Bildschirmfoto zum Ansehen
        subprocess.run(["import", "-window", "root", os.environ["BILD"]])
    subprocess.run(["xdotool", "key", "Escape"])
    pruef("Abbrechen schliesst das Fenster", warten(lambda: erstes.poll() is not None))
    pruef("und beendet das Laden", warten(lambda: subprocess.run(["pgrep", "-f", "^sleep 60$"],
                                                                 capture_output=True).returncode != 0))
finally:
    x.terminate()
sys.exit(1 if FEHLER else 0)
