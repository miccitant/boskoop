#!/usr/bin/python3 -I
"""Prueft pfluecker_laden.entfernen() ohne root und ohne echte Paketverwaltung (Befehle werden nur gemerkt).
   python3 -I programme/pfluecker/pruefen.py"""
import os
import sys
import tempfile

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ["HOME"] = T
sys.path.insert(0, H)
import pfluecker_kern as kern  # noqa: E402
import pfluecker_laden as laden  # noqa: E402

FEHLER = 0


def pruef(name, ok):
    global FEHLER
    print(("  ok      " if ok else "  FEHLER  ") + name)
    FEHLER |= not ok


helfer = os.path.join(T, "helfer")
open(helfer, "w").write("#!/bin/sh\n")
os.chmod(helfer, 0o755)
laden.ENTFERNEN_HELFER = helfer
os.makedirs(laden.DOCK, exist_ok=True)
dock = os.path.join(laden.DOCK, "sl.dockitem")
desktop = os.path.join(T, "sl.desktop")
register = {}
kern.register = lambda: dict(register)
kern.register_setzen = lambda k, e: register.pop(k) if e is None else register.__setitem__(k, e)
befehle = []


def lauf(rc, zeilen):
    def _laufen(befehl, melden, abbruch, auswerten=None, text=""):
        befehle.append(befehl)
        return rc, zeilen
    return _laufen


def neu():
    register.clear()
    register["sl"] = {"art": "deb", "kennung": "sl", "desktop": desktop}
    open(dock, "w").write("[PlankDockItemPreferences]\nLauncher=file://%s\n" % desktop)
    befehle.clear()


# 1. Der Helfer verweigert (Code 3: Systempaket fiele mit weg)
neu()
laden._laufen = lauf(3, ["geschützt: mint-meta-xfce"])
try:
    laden.entfernen("sl")
    pruef("Verweigern wird als Fehler gemeldet", False)
except kern.Fehler as f:
    pruef("Verweigern wird als Fehler gemeldet", f.art == "entfernen")
pruef("geht nur ueber den pruefenden Helfer", len(befehle) == 1 and befehle[0][1:] == [helfer, "sl"])
pruef("Dock-Symbol bleibt, wenn nichts entfernt wurde", os.path.exists(dock))
pruef("Eintrag bleibt im Register", "sl" in register)

# 2. Passwort abgebrochen
neu()
laden._laufen = lauf(126, [])
try:
    laden.entfernen("sl")
except kern.Fehler as f:
    pruef("Passwort abgebrochen: Fehler 'passwort'", f.art == "passwort")
pruef("Passwort abgebrochen: Dock-Symbol bleibt", os.path.exists(dock))

# 3. Geklappt
neu()
laden._laufen = lauf(0, [])
laden.entfernen("sl")
pruef("Erfolg: Dock-Symbol weg", not os.path.exists(dock))
pruef("Erfolg: Register-Eintrag weg", "sl" not in register)

print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
