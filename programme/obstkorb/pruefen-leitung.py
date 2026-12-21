#!/usr/bin/python3 -I
"""Prueft: Wird das Fenster mitten im Loeschen/Installieren geschlossen (oder "Abbrechen" gedrueckt, waehrend das
   Paketwerkzeug schon als root laeuft), laeuft es trotzdem sauber zu Ende, statt mittendrin zu sterben (dann bliebe
   dpkg halb eingerichtet).  Ohne root, ein kleines Ersatzprogramm spielt das Paketwerkzeug:
   python3 -I programme/obstkorb/pruefen-leitung.py"""
import importlib.machinery
import os
import subprocess
import sys
import tempfile

H = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(os.path.dirname(H), "pfluecker")
T = tempfile.mkdtemp()
FEHLER = 0
FERTIG = os.path.join(T, "fertig")
# schreibt Fortschritt wie das Paketwerkzeug mit Status-Fd=1, etwas laenger, und vermerkt am Ende, dass es fertig wurde
ERSATZ = ["sh", "-c", 'i=0; while [ $i -lt 60 ]; do echo "pmstatus:paket:$i:Entferne"; i=$((i+1)); sleep 0.02; done; '
          'touch "%s"' % FERTIG]


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


# 1. Loesch-Helfer (Obstkorb, Papierkorb im Dock, Pfluecker-Entfernen): Fenster geht mittendrin zu
code = ("import importlib.machinery, sys; h = importlib.machinery.SourceFileLoader('h', sys.argv[1]).load_module(); "
        "sys.exit(h.laufen(sys.argv[2:]))")
p = subprocess.Popen([sys.executable, "-I", "-c", code, os.path.join(H, "boskoop-programm-entfernen-helfer")] + ERSATZ,
                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
p.stdout.readline()
p.stdout.close()            # Fenster geschlossen: keiner liest mehr
rc = p.wait(timeout=20)
pruef("Loeschen: Fenster mittendrin zu, das Paketwerkzeug laeuft trotzdem zu Ende (Code %s)" % rc,
      rc == 0 and os.path.exists(FERTIG))

# 2. Pfluecker: "Abbrechen", waehrend das Paketwerkzeug schon als root laeuft (Signal nicht erlaubt)
if os.path.exists(FERTIG):
    os.remove(FERTIG)
sys.path.insert(0, P)
pl = importlib.machinery.SourceFileLoader("pfluecker_laden", os.path.join(P, "pfluecker_laden.py")).load_module()


class RootPopen(subprocess.Popen):
    def terminate(self):
        raise PermissionError(1, "Operation not permitted")


pl.subprocess = type(sys)("ersatz")
pl.subprocess.__dict__.update(subprocess.__dict__)
pl.subprocess.Popen = RootPopen
try:
    erg = pl._laufen(ERSATZ, lambda *_a: None, lambda: True)
    pruef("Pfluecker: Abbrechen waehrend root-Installation stuerzt nicht ab, Installation laeuft zu Ende",
          erg[0] == 0 and os.path.exists(FERTIG))
except Exception as f:  # noqa: BLE001
    pruef("Pfluecker: Abbrechen waehrend root-Installation (%s: %s)" % (type(f).__name__, f), False)

# 3. Pfluecker-Fenster: laesst sich nicht schliessen, solange installiert wird
q = open(os.path.join(P, "boskoop-pfluecker"), encoding="utf-8").read()
pruef("Pfluecker: Fenster bleibt offen, solange installiert wird",
      'w.connect("delete-event", lambda *_a: zustand["laeuft"])' in q and 'not zustand["laeuft"] and w.destroy()' in q)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
