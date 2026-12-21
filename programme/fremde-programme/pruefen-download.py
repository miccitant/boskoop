#!/usr/bin/python3 -I
"""Prueft die Download-Wache (boskoop-installieren --neu-geladen) mit einem Firefox-Download: Firefox legt zuerst eine
   leere NAME.deb an und schreibt in NAME.deb.part. Die leere Datei darf nicht angeboten (und gemerkt) werden; die
   fertige muss danach kommen.  Ohne Fenster, eigenes HOME:  python3 -I programme/fremde-programme/pruefen-download.py"""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import time
import types

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ["HOME"] = T
os.environ.pop("DISPLAY", None)
lader = importlib.machinery.SourceFileLoader("installieren", os.path.join(H, "boskoop-installieren"))
spec = importlib.util.spec_from_loader("installieren", lader)
m = importlib.util.module_from_spec(spec)
lader.exec_module(m)
FEHLER = 0


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


D = os.path.join(T, "Downloads")
os.makedirs(D)
m.downloads_ordner = lambda: D
angeboten = []
m.oeffnen = lambda p, nach_download=False: angeboten.append((p, os.path.getsize(p)))
m.time = types.SimpleNamespace(time=time.time, sleep=lambda s: None)

deb = os.path.join(D, "programm.deb")
open(deb, "w").close()                       # Firefox: leerer Platzhalter ...
open(deb + ".part", "wb").write(b"x" * 1000)  # ... und der eigentliche Download
m.neu_geladen()
pruef("Download laeuft noch: nichts angeboten", angeboten == [])

os.replace(deb + ".part", deb)                # fertig: Firefox benennt um
m.neu_geladen()
pruef("Download fertig: die fertige Datei wird angeboten", angeboten == [(deb, 1000)])

print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
