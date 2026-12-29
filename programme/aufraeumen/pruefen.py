#!/usr/bin/python3 -I
"""Prueft das Aufraeumen in einem Wegwerf-Benutzerordner:  python3 -I programme/aufraeumen/pruefen.py"""
import datetime
import importlib.machinery
import json
import os
import shutil
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
# unter dem echten Benutzerordner, weil "gio trash" in /tmp nichts weglegt
T = os.path.realpath(tempfile.mkdtemp(dir=os.path.expanduser("~")))
os.environ.update(HOME=T, LANG="de_DE.UTF-8", LANGUAGE="de", XDG_CONFIG_HOME=T + "/.config", XDG_DATA_HOME=T + "/.local/share")
sys.dont_write_bytecode = True
a = importlib.machinery.SourceFileLoader("aufraeumen", os.path.join(H, "boskoop-aufraeumen")).load_module()
FEHLER = 0


def pruefe(name, ist, soll):
    global FEHLER
    FEHLER |= ist != soll
    print("  %s %s%s" % ("ok     " if ist == soll else "FEHLER ", name, "" if ist == soll else ": %r statt %r" % (ist, soll)))


def lege(pfad):
    p = os.path.join(T, pfad)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").close()
    return p


try:
    D = T + "/Downloads"
    for n in ("a.JPG", "b.pdf", "c.zip", "d.xyz", ".versteckt.jpg", "e.mkv", "e.mkv.part", "f.crdownload", "g.desktop", "h.mp3"):
        lege("Downloads/" + n)
    lege("Downloads/Bilder/a.JPG")
    lege("Downloads/Projekt/x.jpg")
    os.symlink(D + "/b.pdf", D + "/link.pdf")
    pruefe("frisch bleibt liegen", a.sortieren(D, set()), 0)
    offen = open(D + "/h.mp3")
    pruefe("sortiert", a.sortieren(D, a.offene_dateien(), True), 3)
    offen.close()
    pruefe("Reste", sorted(os.listdir(D)), sorted(["Archive", "Bilder", "Dokumente", "Projekt", ".versteckt.jpg", "d.xyz", "e.mkv",
                                                   "e.mkv.part", "f.crdownload", "g.desktop", "h.mp3", "link.pdf"]))
    pruefe("nichts ueberschrieben", sorted(os.listdir(D + "/Bilder")), ["a 2.JPG", "a.JPG"])
    pruefe("Ordner unangetastet", os.listdir(D + "/Projekt"), ["x.jpg"])

    pruefe("nichts alt", a.alte_weglegen(D, 60, set()), 0)
    echt = time.time
    a.time.time = lambda: echt() + 61 * 86400
    pruefe("alt", a.alte_weglegen(D, 60, set()), 7)    # 2 Bilder, b.pdf, c.zip, d.xyz, h.mp3, Projekt
    a.time.time = echt
    pruefe("Unterordner bleiben", sorted(os.listdir(D)), sorted(["Archive", "Bilder", "Dokumente", ".versteckt.jpg", "e.mkv",
                                                                 "e.mkv.part", "f.crdownload", "g.desktop", "link.pdf"]))
    pruefe("liegt im Papierkorb", len(os.listdir(a.TRASH + "/files")), 7)

    pruefe("Papierkorb: frisch bleibt", a.papierkorb_leeren(), 0)
    ziel = lege("Dokumente/wichtig.txt")
    for name, tage in (("alt", 31), ("jung", 29)):
        os.makedirs(a.TRASH + "/files/%s/tief" % name)
        os.symlink(os.path.dirname(ziel), a.TRASH + "/files/%s/verweis" % name)
        os.chmod(a.TRASH + "/files/%s/tief" % name, 0o500)
        with open(a.TRASH + "/info/%s.trashinfo" % name, "w") as f:
            f.write("[Trash Info]\nPath=/x\nDeletionDate=%s\n" % (
                datetime.datetime.now() - datetime.timedelta(days=tage)).strftime("%Y-%m-%dT%H:%M:%S"))
    with open(a.TRASH + "/info/uhr.trashinfo", "w") as f:
        f.write("[Trash Info]\nPath=/x\nDeletionDate=2001-01-01T00:00:00\n")
    pruefe("Papierkorb: nur das alte", a.papierkorb_leeren(), 1)
    pruefe("jung noch da", (os.path.exists(a.TRASH + "/files/jung"), os.path.exists(a.TRASH + "/files/alt")), (True, False))
    pruefe("Uhr falsch gestellt: nichts geloescht", os.path.exists(a.TRASH + "/info/uhr.trashinfo"), True)
    pruefe("Verweise nicht verfolgt", os.path.exists(ziel), True)

    pruefe("Benutzerordner selbst nie", a.erlaubt(T), False)
    pruefe("versteckte Ordner nie", a.erlaubt(T + "/.config"), False)
    pruefe("ausserhalb nie", a.erlaubt("/usr"), False)
    os.symlink("/usr", T + "/schleichweg")
    pruefe("auch nicht ueber einen Verweis", a.erlaubt(T + "/schleichweg"), False)
    os.makedirs(T + "/.config/boskoop", exist_ok=True)
    with open(a.KONF, "w") as f:
        json.dump({"papierkorb": 1, "tage": "0", "ordner": {"DOWNLOAD": "sortieren", "/x": "loeschen"}}, f)
    pruefe("unsinnige Einstellungen", a.lesen(), {"papierkorb": False, "tage": 60, "ordner": {"DOWNLOAD": "sortieren"}})
    with open(T + "/.config/user-dirs.dirs", "w") as f:
        f.write('XDG_DOWNLOAD_DIR="$HOME/"\n')
    pruefe("Downloads gleich Benutzerordner", a.ordner_pfad("DOWNLOAD"), None)
finally:
    for w, _d, _f in os.walk(T):
        os.chmod(w, 0o700)
    shutil.rmtree(T)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
