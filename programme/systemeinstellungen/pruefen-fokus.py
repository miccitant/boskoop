#!/usr/bin/python3 -I
"""Prueft den Zeitplan fuer "Nicht stoeren" (fokus_plan_anwenden) ohne Sitzung: xfconf wird nur nachgebildet.
   python3 -I programme/systemeinstellungen/pruefen-fokus.py"""
import importlib.machinery
import os
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ["HOME"] = T
os.environ["XDG_CACHE_HOME"] = os.path.join(T, ".cache")
os.environ.pop("DISPLAY", None)
sys.argv = ["boskoop-einstellungen"]
e = importlib.machinery.SourceFileLoader("einstellungen", os.path.join(H, "boskoop-einstellungen")).load_module()

FEHLER = 0
dnd = {"wert": None}
e.xset = lambda kanal, eig, typ, wert: dnd.__setitem__("wert", wert) if eig == "/do-not-disturb" else None
e.fokus_plan_lesen = lambda: ("22:00", "07:00")


def um(stunde, minute, beim_start=True):
    e.time.localtime = lambda *a: time.struct_time((2026, 12, 21, stunde, minute, 0, 0, 355, 0))
    e.fokus_plan_anwenden(beim_start=beim_start)


def pruef(name, soll):
    global FEHLER
    ok = dnd["wert"] == soll
    print(("  ok      " if ok else "  FEHLER  ") + name + ("" if ok else " (ist %r, soll %r)" % (dnd["wert"], soll)))
    FEHLER |= not ok


um(22, 0)
pruef("22:00 im Zeitplan: an", True)
dnd["wert"] = None
um(8, 15)
pruef("Mac schlief ueber 7:00 hinaus, Timer laeuft beim Aufwachen um 8:15: aus", False)

dnd["wert"] = True      # von Hand eingeschaltet (der Zeitplan war es nicht)
um(9, 0)
pruef("von Hand eingeschaltet, Start um 9:00: bleibt an", True)

um(23, 0)
dnd["wert"] = None
um(7, 2)
pruef("7:02 kurz nach dem Ende: aus", False)

print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
