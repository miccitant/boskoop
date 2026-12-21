#!/usr/bin/python3 -I
"""Prueft, dass die Systemeinstellungen ihre Konfigurationsdateien sicher schreiben: Geht beim Schreiben etwas
   schief (Absturz, volle Platte), bleibt die alte Datei stehen statt einer leeren oder halben.  Ohne Fenster:
   python3 -I programme/systemeinstellungen/pruefen-dateien.py"""
import importlib.machinery
import os
import stat
import sys
import tempfile

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ["HOME"] = T
os.environ.pop("DISPLAY", None)
sys.argv = ["boskoop-einstellungen"]
e = importlib.machinery.SourceFileLoader("einstellungen", os.path.join(H, "boskoop-einstellungen")).load_module()
FEHLER = 0


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


class Kaputt:
    """ein Eintrag, bei dem das Schreiben mittendrin scheitert (steht fuer Absturz oder volle Platte)"""
    def strip(self):
        raise OSError(28, "No space left on device")


# die eigene Textersetzung (Kuerzel -> Ersatz) darf ein Fehler beim Speichern nicht loeschen
e.TIPP_LISTE = os.path.join(T, "textersetzung.tsv")
e.textersetzung_schreiben([("mfg", "Mit freundlichen Grüßen"), ("adr", "Hauptstraße 1")])
vorher = open(e.TIPP_LISTE, encoding="utf-8").read()
try:
    e.textersetzung_schreiben([("mfg", "Mit freundlichen Grüßen"), (Kaputt(), "x")])
except OSError:
    pass
nachher = open(e.TIPP_LISTE, encoding="utf-8").read()
pruef("Textersetzung: Fehler mitten im Speichern laesst die alte Liste stehen", nachher == vorher and "adr" in nachher)
pruef("keine Nebendatei liegen geblieben", not os.path.exists(e.TIPP_LISTE + ".neu"))

# Rechte und Verknuepfung bleiben erhalten
p = os.path.join(T, "echt.conf")
v = os.path.join(T, "verknuepfung.conf")
with open(p, "w") as f:
    f.write("alt\n")
os.chmod(p, 0o600)
os.symlink(p, v)
with e.sicher_schreiben(v) as f:
    f.write("neu\n")
pruef("Verknuepfung bleibt Verknuepfung, Ziel hat den neuen Inhalt",
      os.path.islink(v) and open(p).read() == "neu\n")
pruef("Rechte der Datei bleiben (0600)", stat.S_IMODE(os.stat(p).st_mode) == 0o600)

print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
