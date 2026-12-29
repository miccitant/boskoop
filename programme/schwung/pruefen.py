#!/usr/bin/python3 -I
"""Prueft Schwung ohne Trackpad und ohne /dev/uinput: Verschwindet das Trackpad (Aufwachen) und taucht es zuerst
   nur fuer root lesbar wieder auf, muss Schwung warten und weiterlaufen, statt zu enden. Dazu: Komma in der
   Einstellung, und das alte Trackpad appletouch (Aufloesung, Tempo trotz Glaettung).  Alles nachgebildet, eigenes HOME:   python3 -I programme/schwung/pruefen.py"""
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

# 1b. appletouch (MacBooks bis Anfang 2008): Aufloesung wie libinput, Tempo trotz Glaettung im Treiber
echt_absinfo = s.absinfo
s.absinfo = lambda fd, achse: (0, 0, 1215 if achse == s.ABS_X else 575, 16, 0, 0)
s.ALT = True
rx, ry = s.punkte_pro_mm(0, s.ABS_X), s.punkte_pro_mm(0, s.ABS_Y)
pruef("appletouch: Aufloesung %d x %d wie libinput" % (rx, ry), (rx, ry) == (11, 7))


def wisch(hz, dauer, mm_s):
    """wie der Treiber: glaetten mit 7/8, ganze Zahlen, die erste Messung setzt nur den Anfang"""
    alt, aus = None, []
    for i in range(int(dauer * hz) + 1):
        roh = int(80 + mm_s * ry * i / hz)
        if alt is not None:
            alt = (alt * 7 + roh) >> 3
            aus.append((i / hz, 600, alt))
        else:
            alt = roh
    return aus, dauer + 1 / hz


for hz in (60, 100, 125):
    for dauer in (0.12, 0.2, 0.4):
        proben, ende = wisch(hz, dauer, 300 if dauer < 0.3 else 150)
        soll = 300 if dauer < 0.3 else 150
        v = s.tempo(proben, ende, rx, ry)[1]
        pruef("appletouch %d Hz, Wisch %.2f s: %d statt %d mm/s" % (hz, dauer, v, soll), 0.8 * soll < v < 1.2 * soll)
s.ALT = False
pruef("bcm5974 ohne Aufloesung: wie bisher 92", s.punkte_pro_mm(0, s.ABS_X) == 92)
s.absinfo = echt_absinfo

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

# 3. Ganzer Ablauf mit appletouch: Zwei-Finger-Wisch laeuft nach, ein liegen gebliebener Finger nicht
import struct     # noqa: E402
import threading  # noqa: E402
import time       # noqa: E402

s.os, s.time, s.ALT = os, time, True
s.absinfo = lambda fd, achse: (0, 0, 1215 if achse == s.ABS_X else 575, 16, 0, 0)
gescrollt = []


class Rad(Attrappe):
    def scroll(self, dv, dh):
        gescrollt.append(dv)


s.Rad = Rad
fifo = os.path.join(T, "appletouch")
os.mkfifo(fifo)
schreib = os.open(fifo, os.O_RDWR | os.O_NONBLOCK)
s.finde_trackpad = lambda: fifo
threading.Thread(target=s.main, daemon=True).start()
time.sleep(0.2)


def melden(*ereignisse):
    t = time.time()
    os.write(schreib, b"".join(struct.pack(s.EVFMT, int(t), int(t % 1 * 1e6), *e)
                               for e in ereignisse + ((s.EV_SYN, 0, 0),)))


def finger(pause):
    gescrollt.clear()
    melden((s.EV_KEY, s.BTN_TOUCH, 1), (s.EV_KEY, s.BTN_TOOL_DOUBLETAP, 1))
    for _hz, _x, wert in wisch(100, 0.2, 300)[0]:
        time.sleep(0.01)
        melden((s.EV_ABS, s.ABS_X, 600), (s.EV_ABS, s.ABS_Y, wert))
    time.sleep(0.01)
    if pause:
        melden((s.EV_KEY, s.BTN_TOOL_DOUBLETAP, 0))
        time.sleep(pause)
    melden((s.EV_KEY, s.BTN_TOUCH, 0), (s.EV_KEY, s.BTN_TOOL_DOUBLETAP, 0))
    time.sleep(1.2)
    return sum(gescrollt)


weg = finger(0)
pruef("appletouch: Seite laeuft nach dem Loslassen nach (%d Einheiten)" % weg, weg > 300)
pruef("appletouch: ein Finger bleibt liegen, kein Nachlaufen", finger(0.3) == 0)

print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
