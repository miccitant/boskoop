#!/usr/bin/python3 -I
"""Prueft das Installieren aus einem Archiv mit einem nachgebauten Tor Browser (Startskript statt Programm hinter Exec=).
   python3 -I programme/pfluecker/pruefen-archiv.py [echtes-archiv.tar.xz]"""
import importlib.machinery
import importlib.util
import os
import sys
import tarfile
import tempfile

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ["HOME"] = T
os.environ["LANGUAGE"] = "de"
sys.path.insert(0, H)
lader = importlib.machinery.SourceFileLoader(
    "installieren", os.path.join(H, "..", "fremde-programme", "boskoop-installieren"))
bi = importlib.util.module_from_spec(importlib.util.spec_from_loader("installieren", lader))
sys.dont_write_bytecode = True
lader.exec_module(bi)

FEHLER = 0


def pruef(name, ok):
    global FEHLER
    print(("  ok      " if ok else "  FEHLER  ") + name)
    FEHLER |= not ok


def nachbauen(ziel):
    w = os.path.join(T, "bau", "tor-browser")
    bilder = os.path.join(w, "Browser/browser/chrome/icons/default")
    os.makedirs(bilder)
    with open(os.path.join(w, "start-tor-browser.desktop"), "w") as f:
        f.write("#!/usr/bin/env ./Browser/execdesktop\n[Desktop Entry]\nType=Application\nName=Tor Browser Setup\n"
                "Categories=Network;WebBrowser;Security;\n"
                "Exec=sh -c '\"$(dirname \"$*\")\"/Browser/start-tor-browser || ([ ! -x \"$(dirname \"$*\")\""
                "/Browser/start-tor-browser ] && \"$(dirname \"$*\")\"/start-tor-browser --detach)' dummy %k\n"
                "Icon=web-browser\nStartupWMClass=Tor Browser\n")
    with open(os.path.join(bilder, "default128.png"), "wb") as f:
        f.write(b"\x89PNG" + b"0" * 500)
    for n in ("execdesktop", "start-tor-browser"):
        p = os.path.join(w, "Browser", n)
        with open(p, "w") as f:
            f.write("#!/bin/sh\n")
        os.chmod(p, 0o755)
    with open("/bin/true", "rb") as q, open(os.path.join(w, "Browser/firefox"), "wb") as f:
        f.write(q.read())
    os.chmod(os.path.join(w, "Browser/firefox"), 0o755)
    with tarfile.open(ziel, "w:xz") as t:
        t.add(w, "tor-browser")
    return ziel


datei = sys.argv[1] if len(sys.argv) > 1 else nachbauen(os.path.join(T, "tor-browser-linux-x86_64-16.0.4.tar.xz"))
pruef("Archiv wird als Programm erkannt", bi.archiv_mit_programm(datei, schnell=True))
d = bi.lesen(datei)
pruef("Fenster nennt „Tor Browser“", d["name"] == "Tor Browser")
pruef("Fenster hat sein Symbol", d["symbol"].endswith("default128.png"))
e = bi.installieren(d, lambda t, a: None, lambda: False)
eintrag = open(e["desktop"], encoding="utf-8").read()
start = os.path.join(e["kennung"], "tor-browser/Browser/start-tor-browser")
pruef("startet start-tor-browser", 'Exec="%s" %%U\n' % start in eintrag and os.access(start, os.X_OK))
pruef("heisst Tor Browser", e["titel"] == "Tor Browser")
pruef("Symbol gefunden", "/default128.png\n" in eintrag)
pruef("Fenster gehoert zum Dock-Symbol", "StartupWMClass=Tor Browser\n" in eintrag)
pruef("liegt im Dock", e["dock"])
pruef("Download bleibt liegen", os.path.exists(datei))

lesezeichen = os.path.join(os.path.dirname(start), "lesezeichen")
open(lesezeichen, "w").close()
bi.installieren(d, lambda t, a: None, lambda: False)
pruef("zweites Installieren behaelt Lesezeichen", os.path.exists(lesezeichen))

kaputt = os.path.join(T, "kaputt-linux.tar.xz")
with open(datei, "rb") as q, open(kaputt, "wb") as f:
    f.write(q.read(os.path.getsize(datei) // 2))
kern, laden = bi.pfluecker_module()
try:
    laden.archiv({"datei": kaputt}, lambda t, a: None, lambda: False, "datei:kaputt", "Kaputt")
    pruef("halbe Datei wird als beschaedigt gemeldet", False)
except kern.Fehler as f:
    pruef("halbe Datei wird als beschaedigt gemeldet", f.art == "kaputt")
sys.exit(1 if FEHLER else 0)
