#!/usr/bin/python3 -I
"""Prueft: Obstkorb ohne Hintergrunddienst (wenig Arbeitsspeicher), Programm wird geloescht, dann Escape / Klick
   daneben / anderes Programm gestartet. Das Fenster geht zu, aber das Programm darf erst nach dem Loeschen enden,
   und der Loesch-Schritt muss auch ohne Leser zu Ende aufraeumen.
   Ohne Bildschirm, ohne root, geloescht wird nichts:   python3 -I programme/obstkorb/pruefen-schliessen.py"""
import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile
import types

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ["XDG_RUNTIME_DIR"] = T
FEHLER = 0


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


def laden(name, datei):
    lader = importlib.machinery.SourceFileLoader(name, os.path.join(H, datei))
    spec = importlib.util.spec_from_loader(name, lader)
    m = importlib.util.module_from_spec(spec)
    lader.exec_module(m)
    return m


# 1. Obstkorb: Fenster geht waehrend des Loeschens zu -> erst nach dem Loeschen beenden
ok = laden("obstkorb", "boskoop-obstkorb")
ok.DIENST = False
ok.OFFEN_DATEI = os.path.join(T, "offen")
beendet = []
k = types.SimpleNamespace(id="sl", name="SL")
f = types.SimpleNamespace(anim=None, offen=True, hg=None, _seitenbild=None, zieh=None, loeschbar={},
                          loeschen={"sl": {"anteil": None, "k": k, "ende": ["fertig"]}},
                          wackeln_aus=lambda **_a: None, frage_zu=lambda **_a: None, tafel_zu=lambda **_a: None, hide=lambda: None,
                          beenden=lambda: beendet.append(1), ton=lambda: None, kachel_weg=lambda _k: None,
                          is_active=lambda: False, flaeche=types.SimpleNamespace(queue_draw=lambda: None))
ok.Fenster.weg(f)
pruef("Obstkorb: Fenster zu waehrend des Loeschens, Programm laeuft weiter", not beendet)


class Strom:
    def read_line_finish_utf8(self, _res):
        return None, 0          # Leitung zu: Loeschen fertig


ok.Fenster.loesch_zeile(f, Strom(), None, (k, None))
pruef("Obstkorb: nach dem Loeschen endet es", beendet == [1])

# 2. Loesch-Schritt (--entfernen): der Obstkorb liest nicht mehr -> trotzdem zu Ende aufraeumen
FERTIG = os.path.join(T, "fertig")
code = """
import importlib.machinery, importlib.util, sys, time
lader = importlib.machinery.SourceFileLoader("e", sys.argv[1])
spec = importlib.util.spec_from_loader("e", lader); m = importlib.util.module_from_spec(spec); lader.exec_module(m)
def entfernen(pfad, melden):
    for i in range(60):
        melden("Wird geloescht", i / 60); time.sleep(0.01)
    open(sys.argv[2], "w").close()        # steht fuer: Register, Dock-Symbol, Ueberdeckungen aufgeraeumt
m.pe.entfernen = entfernen
sys.exit(m.ohne_fenster("x.desktop"))
"""
p = subprocess.Popen([sys.executable, "-I", "-c", code, os.path.join(H, "boskoop-programm-entfernen"), FERTIG],
                     stdout=subprocess.PIPE, stderr=subprocess.PIPE)
p.stdout.readline()
p.stdout.close()                # Obstkorb weg: keiner liest mehr
rc = p.wait(timeout=20)
fehler = p.stderr.read().decode(errors="replace").strip()
pruef("Loesch-Schritt: ohne Leser trotzdem zu Ende (Code %s%s)" % (rc, ", " + fehler.splitlines()[-1] if fehler else ""),
      rc == 0 and os.path.exists(FERTIG))
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
