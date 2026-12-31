#!/usr/bin/python3
"""Prueft, was im Obstkorb als Programm steht: Bildschirmschoner-Motive nirgends, Einstellungsfenster und
Terminal-Befehle nur in der Suche.   python3 programme/obstkorb/pruefen-liste.py   (braucht python3-gi, kein Fenster)
ORDNER=/pfad/zu/share  zeigt stattdessen, wie die .desktop-Dateien dort einsortiert werden."""
import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
LUPE = os.path.join(HIER, "..", "mac-gewohnheiten", "spotlight", "boskoop-spotlight")
# Datei: (Zeilen, wo er stehen muss)
FAELLE = {
    "firefox": ("Categories=Network;WebBrowser;", "oben"),
    "ohne-kategorie": ("", "oben"),
    "gparted": ("Categories=GNOME;System;Filesystem;", "andere"),
    "pavucontrol": ("Categories=AudioVideo;Audio;Mixer;Settings;", "andere"),
    "boskoop-akku-limit": ("Categories=Settings;", "oben"),
    "boskoop-ecken-einstellen": ("Categories=Settings;DesktopSettings;", "suche"),
    "xfce-mouse-settings": ("Categories=XFCE;Settings;X-XFCE-SettingsDialog;X-XFCE-HardwareSettings;", "suche"),
    "htop": ("Categories=System;Monitor;\nTerminal=true", "suche"),
    "xfce4-web-browser": ("Categories=Network;X-XFCE;X-Xfce-Toplevel;", "suche"),
    "org.kde.kdeconnect.nonplasma": ("Categories=Qt;KDE;Network;", "suche"),
    "screensavers/farbquadrate": ("Categories=Screensaver;", "weg"),
}


def laden(name, pfad):
    lader = importlib.machinery.SourceFileLoader(name, pfad)
    modul = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, lader))
    lader.exec_module(modul)
    return modul


def wo(p):
    return "suche" if p.nur_suche else "andere" if p.andere else "oben"


def innen():
    sys.dont_write_bytecode = True
    korb = {p.id: wo(p) for p in laden("obstkorb", os.path.join(HIER, "boskoop-obstkorb")).programme_laden()}
    if os.environ.get("ORDNER"):
        for i, w in sorted(korb.items(), key=lambda x: (x[1], x[0])):
            print("%-7s %s" % (w, i))
        return 0
    lupe = {(a.get_id() or "")[:-8] for a, *_ in laden("lupe", LUPE).programme_laden()}
    fehler = 0
    for name, (_z, soll) in FAELLE.items():
        i = name.replace("/", "-")
        ist = korb.get(i, "weg")
        gut = ist == soll and (i in lupe) == (soll != "weg")
        print("  %s  %s: %s, Lupe %s" % ("ok    " if gut else "FEHLER", i, ist, "ja" if i in lupe else "nein"))
        fehler |= not gut
    return fehler


if os.environ.get("PRUEFEN_INNEN"):
    sys.exit(innen())
with tempfile.TemporaryDirectory() as t:
    for name, (zeilen, _soll) in FAELLE.items():
        pfad = os.path.join(t, "applications", name + ".desktop")
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        with open(pfad, "w", encoding="utf-8") as f:
            f.write("[Desktop Entry]\nType=Application\nName=%s\nExec=true\n%s\n" % (name, zeilen))
    um = dict(os.environ, PRUEFEN_INNEN="1", HOME=t, XDG_DATA_HOME=t + "/leer", XDG_CONFIG_HOME=t + "/konf",
              XDG_CACHE_HOME=t + "/cache", XDG_CURRENT_DESKTOP="XFCE", XDG_DATA_DIRS=os.environ.get("ORDNER") or t)
    sys.exit(subprocess.run([sys.executable, os.path.abspath(__file__)], env=um).returncode)
