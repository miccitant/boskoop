#!/usr/bin/python3 -I
"""Prueft Melder und Suche des Softwareupdates ohne root, ohne Netz und ohne Paketverwaltung.
   python3 -I programme/softwareupdate/pruefen-suche.py"""
import importlib.machinery
import os
import subprocess
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ["XDG_CACHE_HOME"] = T
FEHLER = 0


def laden(name, datei):
    return importlib.machinery.SourceFileLoader(name, os.path.join(H, datei)).load_module()


def pruef(name, ok):
    global FEHLER
    print(("  ok      " if ok else "  FEHLER  ") + name)
    FEHLER |= not ok


# ---- Melder: liegengebliebene "laeuft"-Marke darf ihn nicht fuer immer stumm schalten
melder = laden("melder", "boskoop-softwareupdate")
marke = os.path.join(melder.CACHE, "softwareupdate-laeuft")
os.makedirs(melder.CACHE, exist_ok=True)


def marke_setzen(inhalt, alter=0):
    with open(marke, "w") as f:
        f.write(inhalt)
    t = time.time() - alter
    os.utime(marke, (t, t))


tot = subprocess.Popen(["true"])
tot.wait()
marke_setzen(str(tot.pid))
pruef("Marke eines beendeten Prozesses gilt nicht", not melder.laeuft_gerade())
pruef("... und wird weggeraeumt", not os.path.exists(marke))
marke_setzen(str(os.getpid()))
pruef("Marke eines laufenden Prozesses gilt", melder.laeuft_gerade())
marke_setzen("")
pruef("alte Marke ohne Nummer, frisch: gilt", melder.laeuft_gerade())
marke_setzen("", alter=2 * 3600)
pruef("alte Marke ohne Nummer, 2 h alt: gilt nicht", not melder.laeuft_gerade())
os.path.exists(marke) and os.remove(marke)
pruef("keine Marke: laeuft nicht", not melder.laeuft_gerade())

# ---- Suche: haengt die Firmware-Auffrischung, liefert die Suche trotzdem ein Ergebnis
akt = laden("aktualisieren", "boskoop-aktualisieren")


def haengt(cmd, **kw):
    raise subprocess.TimeoutExpired(cmd, kw.get("timeout", 60))


akt.shutil.which = lambda n: "/usr/bin/" + n
akt.os.getuid = lambda: 0
akt.subprocess.run = haengt
try:
    pruef("Firmware haengt: keine Firmware-Updates, kein Absturz", akt.firmware_updates(True) == [])
except Exception as e:  # noqa: BLE001
    pruef("Firmware haengt: keine Firmware-Updates, kein Absturz (%s)" % type(e).__name__, False)

print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
