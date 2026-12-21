#!/usr/bin/python3 -I
"""Prueft den Wechsel Hell/Dunkel, wie ihn der Zeitgeber (Anmeldung, 7 und 19 Uhr) macht, ohne Fenster und ohne
   die Sitzung: eigenes HOME, nachgebildetes Grund-Thema.   python3 -I programme/systemeinstellungen/pruefen-modus.py"""
import configparser
import importlib.machinery
import os
import stat
import sys
import tempfile
import threading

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


# Grund-Thema nachgebildet
Q = os.path.join(T, "grund")
os.makedirs(os.path.join(Q, "gtk-3.0"))
os.makedirs(os.path.join(Q, "gtk-2.0"))
open(os.path.join(Q, "index.theme"), "w").write("[Desktop Entry]\nName=Grund\n")
open(os.path.join(Q, "gtk-3.0", "gtk.css"), "w").write("a { color: %s; }\n" % e.AKZENT_BASIS)
open(os.path.join(Q, "gtk-3.0", "bild.png"), "w").write("x")
e.thema_ordner = lambda _b: Q
akzent = [k for k, _n, _f in e.AKZENTE if k != "blau"][0]
THEMEN = os.path.join(T, ".local/share/themes")

# 1. Zweiter Lauf ohne Aenderung laesst das laufende Thema stehen (keine Luecke beim Anmelden)
name = e.akzent_thema("Grund", akzent)
css = os.path.join(THEMEN, name, "gtk-3.0", "gtk.css")
offen = os.open(css, os.O_RDONLY) if os.path.exists(css) else None
pruef("Akzent-Thema wird angelegt (%s)" % name, name != "Grund" and offen is not None)
pruef("zweiter Lauf: Thema bleibt unberuehrt (nicht geloescht und neu gebaut)",
      e.akzent_thema("Grund", akzent) == name and os.fstat(offen).st_nlink == 1)

# 2. Zwei Laeufe zugleich (Zeitgeber und offene Einstellungen) liefern beide das Akzent-Thema, keine Reste
erg = []
bremse = threading.Barrier(2)


def lauf(farbe):
    bremse.wait()
    for _ in range(30):
        erg.append(e.akzent_thema("Grund", farbe) == "Grund-" + farbe)
        open(css, "a").write("/* geaendert */\n") if os.path.exists(css) else None   # erzwingt Neubau


th = [threading.Thread(target=lauf, args=(akzent,)) for _ in range(2)]
for t in th:
    t.start()
for t in th:
    t.join()
pruef("zwei Laeufe zugleich: immer das Akzent-Thema (%d von %d)" % (sum(erg), len(erg)), all(erg))
pruef("zwei Laeufe zugleich: keine halben Ordner liegen", sorted(os.listdir(THEMEN)) == [name]
      and os.path.isfile(os.path.join(THEMEN, name, "index.theme")))

# 3. KeePassXC-Einstellung nicht schreibbar: der Wechsel bricht nicht ab
K = os.path.join(T, ".config/keepassxc")
os.makedirs(K)
open(os.path.join(K, "keepassxc.ini"), "w").write("[GUI]\n")
os.chmod(K, stat.S_IRUSR | stat.S_IXUSR)
try:
    e.keepass_leiste("hell")
    ok = True
except OSError as x:
    ok = False
    print("      ", type(x).__name__, x)
os.chmod(K, stat.S_IRWXU)
pruef("KeePassXC-Einstellung schreibgeschuetzt: kein Abbruch", ok)

# 4. Zeitgeber-Dienst: der im Hintergrund gestartete Neustart des Toshy-Symbols darf das Ende des Laufs ueberleben
u = configparser.ConfigParser(strict=False)
u.read(os.path.join(H, "boskoop-modus.service"))
pruef("Zeitgeber-Dienst laesst das Toshy-Symbol weiterlaufen (KillMode=process)",
      u.get("Service", "KillMode", fallback="") == "process")

print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
