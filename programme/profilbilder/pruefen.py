#!/usr/bin/python3 -I
"""Prueft die Profilbilder: jede Datei hat einen Namen in den Systemeinstellungen und umgekehrt, alle lassen sich
laden, ein gewaehltes Bild landet als ~/.face und der Ausschnitt bleibt anpassbar. Ohne Fenster.
   python3 -I programme/profilbilder/pruefen.py"""
import importlib.machinery
import json
import os
import sys
import tempfile

H = os.path.dirname(os.path.abspath(__file__))
PROBE = tempfile.TemporaryDirectory()      # Probe-Konto, raeumt sich selbst weg
T = PROBE.name
os.environ["HOME"] = T
os.environ["BOSKOOP_PROFILBILDER"] = os.path.join(H, "bilder")
os.environ.pop("DISPLAY", None)
sys.argv = ["boskoop-einstellungen"]
sys.dont_write_bytecode = True
e = importlib.machinery.SourceFileLoader("einstellungen", os.path.join(
    H, "..", "systemeinstellungen", "boskoop-einstellungen")).load_module()
e.HINTERGRUND_KLEIN = os.path.join(H, "..", "hintergruende", "bilder", "1280x800")
FEHLER = 0


def pruefe(gut, text):
    global FEHLER
    print(("  ok      " if gut else "  FEHLER  ") + text)
    FEHLER |= not gut


namen = [n for _t, bilder in e.PROFILBILDER for n, _x in bilder]
dateien = {f[:-4] for f in os.listdir(os.path.join(H, "bilder"))}
pruefe(len(namen) == len(set(namen)), "%d Bilder, keines doppelt" % len(namen))
pruefe({n for n in namen if n[0] != "@"} == dateien, "Dateien und Namen passen zusammen")
kaputt = []
for n in namen:
    try:
        pb = e._profilbild_quelle_laden(e.profilbild_pfad(n))
        if min(pb.get_width(), pb.get_height()) < 512:
            kaputt.append(n)
    except Exception as x:  # noqa: BLE001
        kaputt.append("%s (%s)" % (n, x))
pruefe(not kaputt, "alle laden mit mindestens 512 Pixeln " + ", ".join(kaputt))

pruefe(e.profilbild_vorlage() == "", "ohne Bild ist nichts ausgewaehlt")
e.profilbild_sichern(e._profilbild_quelle_laden(e.profilbild_pfad("fuchs")), vorlage="fuchs")
face = e.GdkPixbuf.Pixbuf.new_from_file(os.path.join(T, ".face"))
pruefe((face.get_width(), face.get_height()) == (512, 512), "gewaehltes Bild liegt als ~/.face mit 512 x 512")
pruefe(e.profilbild_vorlage() == "fuchs", "die Auswahl merkt sich den Fuchs")
orig = os.path.join(e.PROFILBILD_ORDNER, "original")
gross = e._profilbild_quelle_laden(orig)
pruefe(gross.get_width() == 1024, "Original fuer den Ausschnitt gemerkt")
e.profilbild_sichern(gross, 2.0, 0.1, 0.9, original=False)
with open(os.path.join(e.PROFILBILD_ORDNER, "ausschnitt.json"), encoding="utf-8") as f:
    m = json.load(f)
pruefe(m == {"zoom": 2.0, "cx": 0.1, "cy": 0.9}, "eigener Ausschnitt: gemerkt, keine Vorlage mehr markiert")
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
