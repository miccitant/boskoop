#!/usr/bin/python3 -I
"""Prueft, wie boskoop Name und Symbol einer AppImage liest (boskoop-appimage innen_lesen, boskoop-installieren):
   nur lesend mit unsquashfs. Die Datei wird dabei nicht gestartet und nicht startbar gemacht.
   Braucht squashfs-tools (mksquashfs baut die Probe-Dateien). Ohne Fenster, eigenes HOME:
       python3 -I programme/fremde-programme/pruefen-appimage.py"""
import importlib.machinery
import importlib.util
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ["HOME"] = os.path.join(T, "heim")
os.environ["LANGUAGE"] = "de"
os.environ.pop("DISPLAY", None)
os.makedirs(os.environ["HOME"])
FEHLER = 0


def modul(name, datei):
    lader = importlib.machinery.SourceFileLoader(name, os.path.join(H, datei))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, lader))
    lader.exec_module(m)
    return m


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


def png():
    def stueck(art, daten):
        return struct.pack(">I", len(daten)) + art + daten + struct.pack(">I", zlib.crc32(art + daten) & 0xffffffff)
    zeilen = b"".join(b"\x00" + b"\xff\x80\x00" * 8 for _ in range(8))
    return (b"\x89PNG\r\n\x1a\n" + stueck(b"IHDR", struct.pack(">IIBBBBB", 8, 8, 8, 2, 0, 0, 0))
            + stueck(b"IDAT", zlib.compress(zeilen)) + stueck(b"IEND", b""))


MARKE = os.path.join(T, "wurde-gestartet")


def bauen(name, inhalt, kennung=True, verweise=()):
    """Probe-AppImage: ein beliebiges Startprogramm (hier /bin/true) und dahinter das Dateisystem.
    Ihr AppRun wuerde beim Start die Datei MARKE anlegen."""
    w = os.path.join(T, "wurzel-" + name)
    os.makedirs(w)
    for pfad, daten in inhalt.items():
        os.makedirs(os.path.dirname(os.path.join(w, pfad)), exist_ok=True)
        with open(os.path.join(w, pfad), "wb") as f:
            f.write(daten)
    for von, nach in verweise:
        os.symlink(nach, os.path.join(w, von))
    with open(os.path.join(w, "AppRun"), "w") as f:
        f.write("#!/bin/sh\ntouch '%s'\n" % MARKE)
    os.chmod(os.path.join(w, "AppRun"), 0o755)
    bild = os.path.join(T, name + ".sqfs")
    subprocess.run(["mksquashfs", w, bild, "-noappend", "-quiet", "-all-root", "-no-progress"], check=True,
                   stdout=subprocess.DEVNULL)
    ziel = os.path.join(T, name + "-1.2-x86_64.AppImage")
    with open("/bin/true", "rb") as f:
        start = bytearray(f.read())
    if kennung:
        start[8:11] = b"AI\x02"
    with open(ziel, "wb") as f, open(bild, "rb") as b:
        f.write(start)
        shutil.copyfileobj(b, f)
    os.chmod(ziel, 0o644)
    return ziel


if not shutil.which("mksquashfs") or not shutil.which("unsquashfs"):
    print("uebersprungen: squashfs-tools fehlt (sudo apt install squashfs-tools)")
    sys.exit(0)

am = modul("boskoop_appimage", "boskoop-appimage")
EINTRAG = ("[Desktop Entry]\nType=Application\nName=Probe Programm\nName[de]=Probe-Programm\nIcon=probe\n"
           "Exec=probe\n\n[Desktop Action Neu]\nName=Falscher Name\n").encode()
SYM = os.path.join(T, "symbole")

# 1. uebliche AppImage: .DirIcon -> probe.png -> usr/share/icons/...
a = bauen("Probe", {"probe.desktop": EINTRAG, "usr/share/icons/hicolor/256x256/apps/probe.png": png()},
          verweise=[("probe.png", "usr/share/icons/hicolor/256x256/apps/probe.png"), (".DirIcon", "probe.png")])
pruef("Dateisystem in der AppImage gefunden", am.squashfs_ab(a) == os.path.getsize("/bin/true"))
name, lokal, symbol = am.innen_lesen(a, symbol_ordner=SYM)
pruef("Name aus dem Abschnitt [Desktop Entry]", (name, lokal) == ("Probe Programm", "Probe-Programm"))
pruef("Symbol gelesen (ueber die Verweise in der AppImage)",
      symbol == os.path.join(SYM, "probe.png") and open(symbol, "rb").read() == png())
pruef("beim Lesen nicht gestartet", not os.path.exists(MARKE))
pruef("beim Lesen nicht startbar gemacht", os.stat(a).st_mode & 0o111 == 0)

# 2. das Installierfenster liest genauso (boskoop-installieren --test)
aus = subprocess.run([sys.executable, "-I", os.path.join(H, "boskoop-installieren"), "--test", a],
                     stdout=subprocess.PIPE, text=True, env=dict(os.environ)).stdout.strip().split("\t")
pruef("Installierfenster: Art und Name", aus[:2] == ["appimage", "Probe-Programm"])
pruef("Installierfenster: Symbol liegt im Zwischenspeicher, nicht bei den Programm-Symbolen",
      len(aus) > 3 and aus[3] == os.path.join(os.environ["HOME"], ".cache/boskoop/installieren/probe.png"))
pruef("Installierfenster: nicht gestartet, nicht startbar gemacht",
      not os.path.exists(MARKE) and os.stat(a).st_mode & 0o111 == 0)

# 3. ohne .DirIcon: das Bild mit dem Namen aus Icon=
b = bauen("Ohne", {"ohne.desktop": EINTRAG, "probe.png": png()})
pruef("ohne .DirIcon: Bild mit dem Symbolnamen", am.innen_lesen(b, symbol_ordner=SYM)[2] == os.path.join(SYM, "ohne.png"))

# 4. ungewoehnlicher Inhalt: Verweise, die aus der AppImage hinauszeigen, werden nicht verfolgt; zu Grosses nicht gelesen
draussen = os.path.join(T, "draussen.png")
with open(draussen, "wb") as f:
    f.write(png())
c = bauen("Schief", {"schief.desktop": b"[Desktop Entry]\nName=" + b"x" * 300 + b"\nIcon=../../etc/hostname\n"},
          verweise=[(".DirIcon", draussen), ("weg.png", "../../../../../../.." + draussen)])
name, lokal, symbol = am.innen_lesen(c, symbol_ordner=SYM)
pruef("Verweis nach draussen: kein Symbol", symbol is None)
pruef("ueberlanger Name wird gekuerzt", name == "x" * 80)
d = bauen("Riesig", {"riesig.desktop": b"[Desktop Entry]\nName=Riesig\n" + b"#" * (300 << 10),
                     ".DirIcon": b"\x89PNG\r\n\x1a\n" + b"\0" * (5 << 20)})
pruef("zu grosser Eintrag und zu grosses Bild: nichts uebernommen", am.innen_lesen(d, symbol_ordner=SYM) == (None, None, None))
e = bauen("Keinbild", {"keinbild.desktop": EINTRAG, ".DirIcon": b"#!/bin/sh\necho kein Bild\n"})
pruef("Symbol, das kein PNG oder SVG ist: nicht uebernommen", am.innen_lesen(e, symbol_ordner=SYM)[2] is None)

# 5. keine AppImage, oder das Lesewerkzeug fehlt: nichts, und auch dann kein Start
f1 = os.path.join(T, "Text.AppImage")
with open(f1, "w") as f:
    f.write("#!/bin/sh\ntouch '%s'\n" % MARKE)
pruef("Datei, die nur so heisst: nichts gelesen", am.innen_lesen(f1, symbol_ordner=SYM) == (None, None, None))
pruef("Datei, die nur so heisst: auch nach der Zustimmung nicht zum Lesen gestartet",
      am.innen_lesen(f1, symbol_ordner=SYM, starten_erlaubt=True) == (None, None, None) and not os.path.exists(MARKE))
pfad = os.environ["PATH"]
os.environ["PATH"] = os.path.join(T, "leer")
pruef("ohne unsquashfs: nichts gelesen, nicht gestartet",
      am.innen_lesen(a, symbol_ordner=SYM) == (None, None, None) and not os.path.exists(MARKE)
      and os.stat(a).st_mode & 0o111 == 0)
os.environ["PATH"] = pfad
pruef("am Ende wurde keine der Probe-Dateien gestartet", not os.path.exists(MARKE))

shutil.rmtree(T, ignore_errors=True)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
