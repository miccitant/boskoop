#!/usr/bin/python3 -I
"""Prueft die Freigaben im Heimnetz ohne Systemrechte:  python3 -I programme/heimnetz/pruefen.py
Ist Samba da (testparm), liest es die geschriebene Konfiguration probeweise."""
import importlib.machinery
import os
import shutil
import subprocess
import sys
import tempfile

H = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
h = importlib.machinery.SourceFileLoader("heimnetz", os.path.join(H, "boskoop-heimnetz")).load_module()
FEHLER = 0


def pruefe(name, ist, soll):
    global FEHLER
    FEHLER |= ist != soll
    print("  %s %s%s" % ("ok     " if ist == soll else "FEHLER ", name, "" if ist == soll else ": %r statt %r" % (ist, soll)))


for p, soll in (("/home/a/Für alle", True), ("/home/a/x\ny = z", False), ("/home/a/%H", False), ("/home/a/x\\", False),
                ('/home/a/"x"', False), ("home/a", False), ("/home/a/x ", False)):
    pruefe("Pfad %r" % p, h.pfad_gueltig(p), soll)
d = {"ordner": [{"pfad": "/home/a/Für alle", "nutzer": "a", "schreiben": True},
                {"pfad": "/home/b/Für alle", "nutzer": "b", "schreiben": False},
                {"pfad": "/home/a/global", "nutzer": "a", "schreiben": False},
                {"pfad": "/home/a/[x]", "nutzer": "a", "schreiben": False}], "konten": ["a", "b"], "drucker": False}
pruefe("Namen", list(h.freigabe_namen(d["ordner"])), ["Für alle", "Für alle 2", "global a", "x"])
t = h.smb_conf(d)
pruefe("kein Gastzugang", ("map to guest = never" in t, "guest ok = yes" in t), (True, False))
pruefe("jede Freigabe hat ihr Konto", t.count("valid users = "), 4)
pruefe("nur eine beschreibbar", t.count("read only = no"), 1)
for uri, soll in (("usb://HP/LaserJet", False), ("hp:/usb/HP_X", False), ("hp:/net/HP_X", True), ("ipp://x/y", True),
                  ("implicitclass://x", True), ("socket://10.0.0.2", True)):
    pruefe("Netzdrucker %s" % uri, bool(h.NETZDRUCKER.match(uri)), soll)
if shutil.which("testparm"):
    with tempfile.NamedTemporaryFile("w", suffix=".conf", encoding="utf-8") as f:
        f.write(t)
        f.flush()
        r = subprocess.run(["testparm", "-s", f.name], capture_output=True, text=True)
        pruefe("Samba versteht es", (r.returncode, "Unknown" in r.stderr, "Ignoring" in r.stderr), (0, False, False))
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
