#!/usr/bin/python3 -I
"""Prueft nacheinander(): schnelles Verstellen (Ladelimit, Energiemodus, Helligkeit) startet die root-Aufrufe nicht
   gleichzeitig, und am Ende gilt der zuletzt gewaehlte Wert.  Ohne Fenster:
   python3 -I programme/systemeinstellungen/pruefen-nacheinander.py"""
import importlib.machinery
import os
import sys
import tempfile
import threading
import time

H = os.path.dirname(os.path.abspath(__file__))
os.environ["HOME"] = tempfile.mkdtemp()
os.environ.pop("DISPLAY", None)
sys.argv = ["boskoop-einstellungen"]
e = importlib.machinery.SourceFileLoader("einstellungen", os.path.join(H, "boskoop-einstellungen")).load_module()
from gi.repository import GLib  # noqa: E402

FEHLER = 0
lauf, hoechst, gesetzt, gemeldet = {}, {}, [], []
sperre = threading.Lock()


def befehl(reihe, wert, dauer):
    """steht fuer einen root-Aufruf (Passwortabfrage und Setzen), der eine Weile dauert"""
    def f():
        with sperre:
            lauf[reihe] = lauf.get(reihe, 0) + 1
            hoechst[reihe] = max(hoechst.get(reihe, 0), lauf[reihe])
        time.sleep(dauer)
        with sperre:
            lauf[reihe] -= 1
            gesetzt.append(wert)
        return True
    return f


def warten(sek):
    ende = time.time() + sek
    while time.time() < ende:
        GLib.MainContext.default().iteration(False)
        time.sleep(0.005)


# Ladelimit schnell 70 -> 75 -> 90 verstellt, der erste Aufruf dauert (Passwort)
for w, d in ((70, 0.4), (75, 0.05), (90, 0.05)):
    e.nacheinander("akku-limit", "limit", befehl("akku-limit", w, d), lambda erg, w=w: gemeldet.append(w))
    warten(0.05)
# Energiemodus und Akkubetrieb: verschiedene Arten, beide muessen ankommen
e.nacheinander("leise", "netz", befehl("leise", "netz=leise", 0.1), lambda erg: None)
e.nacheinander("leise", "akku", befehl("leise", "akku=power", 0.1), lambda erg: None)
warten(1.5)


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


pruef("nie zwei Aufrufe einer Reihe gleichzeitig (%s)" % hoechst, set(hoechst.values()) == {1})
lim = [w for w in gesetzt if isinstance(w, int)]
pruef("Ladelimit: am Ende gilt der zuletzt gewaehlte Wert (%s)" % lim, lim and lim[-1] == 90 and 75 not in lim)
pruef("Meldung nur fuer den gueltigen Wert (%s)" % gemeldet, gemeldet == [90])
pruef("verschiedene Einstellungen derselben Reihe kommen beide an",
      "netz=leise" in gesetzt and "akku=power" in gesetzt)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
