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

# ---- Flatpak-Pflege des Melders: einmal am Tag, nur am Strom, aktualisieren nur bei "Automatisch"
strom = os.path.join(T, "strom")
os.makedirs(os.path.join(strom, "ADP1"))
os.environ["BOSKOOP_STROM"] = strom


def netzteil(an):
    for n, w in (("type", "Mains"), ("online", "1" if an else "0")):
        with open(os.path.join(strom, "ADP1", n), "w") as f:
            f.write(w + "\n")


rufe = []
automatik = ["true"]


def merken(cmd, **kw):
    if cmd[0] == "gsettings":
        return subprocess.CompletedProcess(cmd, 0, stdout=automatik[0] + "\n")
    rufe.append(cmd[cmd.index("flatpak") + 1])
    return subprocess.CompletedProcess(cmd, 0)


echt_run, echt_which = melder.subprocess.run, melder.shutil.which
melder.subprocess.run, melder.shutil.which = merken, lambda n: "/usr/bin/" + n
netzteil(False)
melder.flatpak_pflege({})
pruef("Flatpak-Pflege: nicht im Akkubetrieb", rufe == [])
netzteil(True)
m = {}
melder.flatpak_pflege(m)
pruef("Flatpak-Pflege: am Strom aufraeumen und aktualisieren", rufe == ["uninstall", "update"])
melder.flatpak_pflege(m)
pruef("... nur einmal am Tag", len(rufe) == 2)
automatik[0], rufe[:] = "false", []
melder.flatpak_pflege({})
pruef("... ohne 'Automatisch aktualisieren' nur aufraeumen", rufe == ["uninstall"])
melder.subprocess.run, melder.shutil.which = echt_run, echt_which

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

# ---- Installieren mit Fehler: kein "alles aktuell" speichern
import io  # noqa: E402
import contextlib  # noqa: E402
akt.STAND = os.path.join(T, "stand.json")
akt.LOG = os.path.join(T, "log")
akt.sprache_setzen = lambda s: None
akt.apt_cache = lambda auffrischen: object()
akt.sperrliste = lambda extra: []
akt.apt_updates = lambda cache, liste: [{"pakete": ["sl"]}]
akt.flatpak_updates = lambda art: []
akt.unfertige = lambda: []
for geklappt in (False, True):
    akt.apt_installieren = lambda pakete, nochmal=(), g=geklappt: g
    os.path.exists(akt.STAND) and os.remove(akt.STAND)
    with contextlib.redirect_stdout(io.StringIO()):
        rc = akt.installieren({"sprache": "", "auslassen": [], "firmware": False})
    if geklappt:
        pruef("Installieren geklappt: Stand 'aktuell' gespeichert", rc == 0 and os.path.exists(akt.STAND))
    else:
        pruef("Installieren gescheitert: kein Stand 'aktuell'", rc == 1 and not os.path.exists(akt.STAND))

# ---- Flatpak haengt: das Installieren (sperrt Ausschalten und Deckel) muss trotzdem enden
ohne_grenze = []


def flatpak_haengt(cmd, **kw):
    if "timeout" not in kw:
        ohne_grenze.append(cmd)       # in echt: wartet fuer immer
        return subprocess.CompletedProcess(cmd, 0)
    raise subprocess.TimeoutExpired(cmd, kw["timeout"])


akt.apt_updates = lambda cache, liste: []
akt.flatpak_updates = lambda art: [{"id": "org.test.App"}]
akt.subprocess.run = flatpak_haengt
aus = io.StringIO()
with contextlib.redirect_stdout(aus):
    rc = akt.installieren({"sprache": "", "auslassen": [], "firmware": False})
pruef("Flatpak haengt: Installieren endet mit Fehler statt ewig zu warten",
      not ohne_grenze and rc == 1 and "flatpak" in aus.getvalue())

print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
