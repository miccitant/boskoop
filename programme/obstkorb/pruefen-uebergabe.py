#!/usr/bin/python3 -I
"""Prueft die Uebergabe "Programm im Dock auf den Papierkorb gezogen, Obstkorb ist offen":
genau einer darf fragen, der Obstkorb oder boskoop-programm-entfernen - nie beide.
Ohne Bildschirm, ohne root, geloescht wird nichts.   python3 programme/obstkorb/pruefen-uebergabe.py"""
import importlib.machinery
import importlib.util
import os
import signal
import sys
import tempfile
import threading
import time
import types

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ["XDG_RUNTIME_DIR"] = T


def laden(name, datei):
    lader = importlib.machinery.SourceFileLoader(name, os.path.join(H, datei))
    spec = importlib.util.spec_from_loader(name, lader)
    m = importlib.util.module_from_spec(spec)
    lader.exec_module(m)
    return m


entfernen = laden("entfernen", "boskoop-programm-entfernen")
obstkorb = laden("obstkorb", "boskoop-obstkorb")
entfernen.LAUFZEIT = T
obstkorb.LOESCHEN_DATEI = os.path.join(T, "boskoop-obstkorb-loeschen")
open(os.path.join(T, "boskoop-obstkorb-offen"), "w").close()
# diese Datei liegt unter .../obstkorb/, also steht "obstkorb" in unserer Befehlszeile
open(os.path.join(T, "boskoop-obstkorb.pid"), "w").write(str(os.getpid()))

signal_da = []
signal.signal(signal.SIGUSR2, lambda *_a: signal_da.append(1))
FEHLER = 0


def fall(name, einlesen_dauer):
    """Der Obstkorb braucht einlesen_dauer Sekunden, um seine Programme neu einzulesen."""
    global FEHLER
    signal_da.clear()
    fragen = []
    korb = types.SimpleNamespace(
        offen=True, alle=[types.SimpleNamespace(datei="/x/spiel.desktop")],
        daten=lambda: time.sleep(einlesen_dauer), wackeln_an=lambda: None, zeit=lambda: 0,
        present_with_time=lambda _z: None, frage_zeigen=lambda p: fragen.append(p),
        schliessen=lambda sofort=False: None)
    erg = {}
    t = threading.Thread(target=lambda: erg.setdefault("uebernommen", entfernen.an_den_obstkorb("/x/spiel.desktop")))
    t.start()
    for _n in range(300):
        if signal_da:
            break
        time.sleep(0.01)
    obstkorb.Fenster.loeschen_von_aussen(korb)
    t.join()
    selbst = not erg["uebernommen"]           # boskoop-programm-entfernen zeigt dann sein eigenes Fenster
    anzahl = len(fragen) + (1 if selbst else 0)
    if anzahl == 1:
        print("  ok      %s: genau eine Rückfrage (%s)" % (name, "Programm-entfernen" if selbst else "Obstkorb"))
    else:
        print("  FEHLER  %s: %d Rückfragen" % (name, anzahl))
        FEHLER = 1


fall("Obstkorb schnell", 0.0)
fall("Obstkorb braucht 1 s zum Einlesen", 1.0)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
