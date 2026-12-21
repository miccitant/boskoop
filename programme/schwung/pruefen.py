#!/usr/bin/python3 -I
"""Prueft Schwung ohne Trackpad und ohne /dev/uinput: Verschwindet das Trackpad (Aufwachen) und taucht es zuerst
   nur fuer root lesbar wieder auf, muss Schwung warten und weiterlaufen, statt zu enden. Dazu: Komma in der
   Einstellung.  Alles nachgebildet, eigenes HOME:   python3 -I programme/schwung/pruefen.py"""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import types

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ["HOME"] = T
lader = importlib.machinery.SourceFileLoader("schwung", os.path.join(H, "schwung"))
spec = importlib.util.spec_from_loader("schwung", lader)
s = importlib.util.module_from_spec(spec)
lader.exec_module(s)
FEHLER = 0


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


# 1. Komma in der Einstellung
os.makedirs(os.path.join(T, ".config"))
open(os.path.join(T, ".config/schwung.conf"), "w").write("reibung = 0,998\nstaerke = viel\n")
try:
    c = s.lade_conf()
    pruef("Einstellung \"0,998\" wird gelesen, Tippfehler ignoriert", c["reibung"] == 0.998 and c["staerke"] == 1.0)
except ValueError as x:
    pruef("Einstellung mit Komma (%s)" % x, False)

# 2. Trackpad weg, taucht zuerst gesperrt wieder auf, dann lesbar
os.remove(os.path.join(T, ".config/schwung.conf"))
geraete = []
for n in ("vorher", "nachher"):
    p = os.path.join(T, n)
    os.mkfifo(p)
    geraete.append((p, os.open(p, os.O_RDWR | os.O_NONBLOCK)))   # Schreibende halten, damit select meldet
    os.write(geraete[-1][1], b"x")
gesperrt = os.path.join(T, "gesperrt")
open(gesperrt, "w").close()
os.chmod(gesperrt, 0)
folge = [geraete[0][0], None, gesperrt, geraete[1][0]]     # Start, dann: weg, gesperrt, wieder da
s.finde_trackpad = lambda: folge.pop(0) if folge else geraete[1][0]
s.setze_grundtempo = lambda c: None
s.absinfo = lambda fd, achse: [0] * 6


class Attrappe:
    def __init__(self):
        self.knopf_unten = []

    def __getattr__(self, name):
        return lambda *a, **k: None

    def knopf(self, unten):
        self.knopf_unten.append(unten)


s.Rad = Attrappe
s.Tasten = Attrappe
s.subprocess = types.SimpleNamespace(run=lambda *a, **k: (_ for _ in ()).throw(OSError("keine Sitzung")))


class Fertig(BaseException):
    pass


lesen = {"n": 0}
echt = os


class Os:
    def __getattr__(self, name):
        return getattr(echt, name)

    def read(self, fd, n):
        lesen["n"] += 1
        if lesen["n"] == 1:
            raise OSError(19, "No such device")      # Trackpad weg
        raise Fertig()                                # wieder gelesen: angekommen


s.os = Os()
s.time = types.SimpleNamespace(sleep=lambda t: None, monotonic=__import__("time").monotonic)
try:
    s.main()
    pruef("Trackpad kommt gesperrt wieder: Schwung laeuft weiter", False)
except Fertig:
    pruef("Trackpad kommt gesperrt wieder: Schwung wartet und liest dann weiter", lesen["n"] == 2)
except Exception as x:  # noqa: BLE001
    pruef("Trackpad kommt gesperrt wieder: Schwung endet (%s: %s)" % (type(x).__name__, x), False)

print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
