#!/usr/bin/python3 -I
"""Prueft Rechner und Umrechner des Fensterbretts, ohne Fenster:  python3 -I programme/fensterbrett/pruefen.py"""
import importlib.machinery
import os
import sys

os.environ["LANG"] = "de_AT.UTF-8"
sys.dont_write_bytecode = True
f = importlib.machinery.SourceFileLoader("brett", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                               "boskoop-fensterbrett")).load_module()
FEHLER = 0


def pruefe(name, ist, soll):
    global FEHLER
    FEHLER |= ist != soll
    print("  %s %s%s" % ("ok     " if ist == soll else "FEHLER ", name, "" if ist == soll else ": %r statt %r" % (ist, soll)))


for tasten, soll in (("12+3=", "15"), ("0.1+0.2=", "0.3"), ("2+3*4=", "20"), ("10/4=", "2.5"), ("1/3=", "0.333333333333"),
                     ("5/0=", "?"), ("200+10%=", "220"), ("50%", "0.5"), ("7=", "7"), ("5+=", "5"), ("3*4=+1=", "13"),
                     ("99999999999999*99999999=", "1.000000e+22"), ("8-8=", "0"), ("..5+1=", "1.5"), ("5/0=3+4=", "7")):
    w = f.Rechenwerk()
    for t in tasten:
        a = w.taste(t)
    pruefe(tasten, a, soll)
w = f.Rechenwerk()
for t in ("7", "pm", "+", "2", "="):
    a = w.taste(t)
pruefe("-7+2=", a, "-5")
pruefe("1 Zoll in cm", f.zahl_text(f.umrechnen(1, .0254, .01)), "2,54")
pruefe("100 °C in °F", f.zahl_text(f.umrechnen(100, "c", "f")), "212")
pruefe("-40 °F in °C", f.zahl_text(f.umrechnen(-40, "f", "c")), "-40")
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
