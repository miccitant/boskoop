#!/usr/bin/env python3
"""Zeichnet die Pixelgrafik fuer den Bildschirmschoner "Alte Sorten": ein erfundener Linux-Schreibtisch
von ungefaehr 1996 in 800x720 (xterm, Uhr, Augen, Kernel-Menue, Zweispalten-Dateimanager, Editor,
Bitmap-Editor mit dem boskoop-Apfel, Taschenrechner, alte Leiste). Alles hier selbst gezeichnet, einfarbig.

    python3 machen.py        # schreibt alte-sorten.png und alte-sorten.json neben dieses Skript

Braucht nur zum Zeichnen (nicht auf dem Zielgeraet): python3-pil und xfonts-base. Die Schrift ist die
gemeinfreie X11-Schrift "fixed" (misc-fixed, public domain).
"""
import gzip
import json
import math
import os
import tempfile

from PIL import Image, ImageDraw, ImageFont, PcfFontFile

HIER = os.path.dirname(os.path.abspath(__file__))
RAND = 110                      # Rand um den 800x600-Schirm, damit die schraege Kamera nie ins Leere schaut
B, H = 800 + 2 * RAND, 720 + 2 * RAND
bild = Image.new("L", (B, H), 0)
z = ImageDraw.Draw(bild)
z.fontmode = "1"
EIN, AUS = 255, 0


def schrift(name):
    with gzip.open("/usr/share/fonts/X11/misc/%s.pcf.gz" % name) as f:
        p = PcfFontFile.PcfFontFile(f)
        d = tempfile.mkdtemp()
        p.save(os.path.join(d, name))
        return ImageFont.load(os.path.join(d, name + ".pil"))


F = schrift("6x13-ISO8859-1")       # 6 breit, 13 hoch
FB = schrift("6x13B-ISO8859-1")
FK = schrift("5x8-ISO8859-1")
FG = schrift("9x15B-ISO8859-1")


# ------------------------------------------------------------------ Grundformen
def flaeche(x, y, w, h, f=EIN):
    z.rectangle([x, y, x + w - 1, y + h - 1], fill=f)


def leer(x, y, w, h):
    flaeche(x, y, w, h, AUS)


def rahmen(x, y, w, h, f=EIN):
    z.rectangle([x, y, x + w - 1, y + h - 1], outline=f)


def wl(x, y, w, f=EIN):
    z.line([x, y, x + w - 1, y], fill=f)


def sl(x, y, h, f=EIN):
    z.line([x, y, x, y + h - 1], fill=f)


def text(x, y, s, f=F, farbe=EIN):
    z.text((x, y), s, font=f, fill=farbe)


def invers(x, y, s, f=F, breite=None):
    w = breite or len(s) * 6
    flaeche(x - 1, y, w + 2, 13)
    text(x, y, s, f, AUS)


def raster(x, y, w, h, schritt=2, versatz=0):
    """Gepunktete Flaeche: ein Punkt je schritt x schritt, zeilenweise versetzt."""
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            if (yy - y) % schritt == 0 and (xx - x + ((yy - y) // schritt % 2) * versatz) % schritt == 0:
                bild.putpixel((xx, yy), EIN)


def schatten(x, y, w, h):
    """Schlagschatten rechts und unten (2 Pixel)."""
    flaeche(x + 2, y + h, w, 2)
    flaeche(x + w, y + 2, 2, h)


def knopf(x, y, s, w=None, f=F, dick=False):
    w = w or len(s) * 6 + 10
    leer(x, y, w, 17)
    rahmen(x, y, w, 17)
    if dick:
        wl(x + 1, y + 16, w - 1)
        wl(x + 2, y + 17, w - 1)
        sl(x + w, y + 2, 16)
    text(x + (w - len(s) * 6) // 2, y + 2, s, f)
    return w


def rollbalken(x, y, h, von=0.1, bis=0.45):
    rahmen(x, y, 11, h)
    a, b = y + 1 + int((h - 2) * von), y + 1 + int((h - 2) * bis)
    raster(x + 1, a, 9, b - a, 2, 1)
    wl(x + 1, a, 9)
    wl(x + 1, b, 9)


# ------------------------------------------------------------------ Fensterrahmen
def fenster_twm(x, y, w, h, titel):
    """Schlichter Rahmen mit Titelleiste: Knopf links, Titel, Streifen, Groessenknopf rechts."""
    schatten(x, y, w, h)
    leer(x, y, w, h)
    rahmen(x, y, w, h)
    wl(x, y + 18, w)
    rahmen(x + 3, y + 3, 13, 13)                   # links: verkleinern (Punkt)
    flaeche(x + 8, y + 8, 3, 3)
    tw = len(titel) * 6
    text(x + 22, y + 3, titel, FB)
    rahmen(x + w - 16, y + 3, 13, 13)              # rechts: Groesse (verschachtelte Ecken)
    rahmen(x + w - 16, y + 3, 6, 6)
    rahmen(x + w - 16, y + 3, 10, 10)
    for yy in range(y + 5, y + 15, 2):             # Streifen = Fenster hat den Fokus
        wl(x + 28 + tw, yy, w - 48 - tw)
    return x + 1, y + 19, w - 2, h - 20


def fenster_motif(x, y, w, h, titel):
    """Dicker Doppelrahmen mit Eckgriffen, Titel mittig, Menueknopf links, zwei Knoepfe rechts."""
    schatten(x, y, w, h)
    leer(x, y, w, h)
    rahmen(x, y, w, h)
    rahmen(x + 4, y + 4, w - 8, h - 8)
    for dx in (22, w - 23):                        # Eckgriffe
        sl(x + dx, y, 5)
        sl(x + dx, y + h - 5, 5)
    for dy in (22, h - 23):
        wl(x, y + dy, 5)
        wl(x + w - 5, y + dy, 5)
    wl(x + 4, y + 22, w - 8)
    sl(x + 22, y + 4, 18)                          # Menueknopf: liegender Balken
    rahmen(x + 9, y + 11, 9, 4)
    sl(x + w - 23, y + 4, 18)                      # maximieren: grosses Quadrat
    rahmen(x + w - 19, y + 8, 11, 11)
    sl(x + w - 41, y + 4, 18)                      # verkleinern: kleines Quadrat
    rahmen(x + w - 34, y + 12, 5, 5)
    text(x + (w - len(titel) * 6) // 2, y + 7, titel, FB)
    return x + 5, y + 23, w - 10, h - 28


def zeilen(x, y, zl, f=F):
    for i, s in enumerate(zl):
        if s.startswith("\x01"):                   # \x01 = ganze Zeile invers
            invers(x, y + i * 13, s[1:], f)
        else:
            text(x, y + i * 13, s, f)


# ------------------------------------------------------------------ Hintergrund: sparsames Punktmuster
# Bewusst kein dichtes Schachbrett: grosse, kontrastreiche Muster in Bewegung waeren unruhig.
for yy in range(0, H, 4):
    for xx in range((yy // 4 % 2) * 2, B, 4):
        bild.putpixel((xx, yy), EIN)

O = RAND                                            # Ursprung des Schirms
fahrten = []
LANGSAM = 2.6                   # Fahrten so viel langsamer als in der ersten Fassung


def fahrt(x0, y0, x1, y1, winkel, dauer=None):
    """Kamerafahrt: Mittelpunkt des Bildausschnitts von (x0,y0) nach (x1,y1), Schirm-Koordinaten."""
    lang = math.hypot(x1 - x0, y1 - y0)
    # gemaechlich wie im Vorbild: rund 3,5 Grafik-Pixel je Sekunde
    fahrten.append({"von": [O + x0, O + y0], "nach": [O + x1, O + y1], "winkel": winkel,
                    "dauer": round(LANGSAM * (dauer or max(14.0, lang / 9.0)), 1)})


# ------------------------------------------------------------------ 1 xterm: Anmelden und erstes Programm
x, y, w, h = fenster_twm(O + 8, O + 8, 334, 230, "xterm")
rollbalken(x + 1, y + 1, h - 2, 0.55, 0.97)
zeilen(x + 16, y + 2, [
    "boskoop login: tux",
    "Password:",
    "Linux 1.2.13 (tty1)",
    "",
    "tux@boskoop:~$ ls",
    "Mail  News  apfel.c  bin  src",
    "tux@boskoop:~$ cc -O2 -o apfel apfel.c",
    "tux@boskoop:~$ ./apfel",
    "Hello, world!",
    "tux@boskoop:~$ uptime",
    " 9:41pm  up 212 days, 3:07,  1 user",
    "tux@boskoop:~$ fortune",
    "An apple a day keeps the reboot away.",
    "tux@boskoop:~$ startx",
])
flaeche(x + 16 + 21 * 6, y + 2 + 13 * 13, 6, 13)    # Schreibmarke (steht still, blinkt nicht)
XTERM = (x, y)
fahrt(95, 45, 215, 95, -11)
fahrt(110, 130, 240, 205, 9)

# ------------------------------------------------------------------ 2 Uhr mit Zeigern (Zeiger malt der Schoner live)
x, y, w, h = fenster_twm(O + 356, O + 8, 136, 156, "xclock")
ucx, ucy, ur = x + w // 2, y + h // 2, 58
z.ellipse([ucx - ur, ucy - ur, ucx + ur, ucy + ur], outline=EIN, width=2)
for i in range(60):
    a = math.radians(i * 6)
    r0 = ur - (9 if i % 5 == 0 else 3)
    z.line([round(ucx + r0 * math.sin(a)), round(ucy - r0 * math.cos(a)),
            round(ucx + (ur - 2) * math.sin(a)), round(ucy - (ur - 2) * math.cos(a))], fill=EIN)
fahrt(395, 40, 455, 135, 13, 16)

# ------------------------------------------------------------------ 3 Augen, die zur Maus schauen
x, y, w, h = fenster_twm(O + 506, O + 12, 132, 98, "xeyes")
for i in (0, 1):
    ex = x + 8 + i * 60
    z.ellipse([ex, y + 6, ex + 54, y + h - 8], outline=EIN)
    z.ellipse([ex + 1, y + 7, ex + 53, y + h - 9], outline=EIN)
    z.ellipse([ex + 30, y + 40, ex + 43, y + 58], fill=EIN)
XEYES = (x, y)

# ------------------------------------------------------------------ 4 Auslastung
x, y, w, h = fenster_twm(O + 652, O + 8, 140, 102, "xload")
text(x + 4, y + 2, "boskoop", F)
# Verlauf mit 48 Spalten Periode: der Schoner laesst ihn spaltenweise nach links wandern, ohne Sprung
KURVE = [3, 4, 4, 6, 9, 14, 22, 30, 26, 19, 15, 12, 18, 27, 38, 44, 40, 31, 24, 18, 13, 10, 8, 7, 9, 12, 11, 8, 6,
         5, 5, 7, 12, 20, 33, 47, 52, 45, 36, 28, 22, 17, 13, 10, 8, 6, 5, 4]
XLOAD = (x, y, w, h)


def xload_kurve(schritt):
    x, y, w, h = XLOAD
    leer(x, y + 16, w, h - 16)
    for i in range(68):
        v = KURVE[(i + schritt) % len(KURVE)]
        sl(x + 2 + i * 2, y + h - 2 - v, v)
        sl(x + 3 + i * 2, y + h - 2 - v, v)
    for yy in (y + h - 22, y + h - 42):
        for xx in range(x + 1, x + w - 1, 3):
            bild.putpixel((xx, yy), AUS if bild.getpixel((xx, yy)) else EIN)


xload_kurve(0)
fahrt(545, 45, 730, 70, -7, 22)

# ------------------------------------------------------------------ 5 Kernel einrichten (blaues Menue im Textmodus)
x, y, w, h = fenster_motif(O + 352, O + 176, 440, 250, "Linux Kernel v2.0.36 Configuration")
kx, ky = x + 10, y + 6
rahmen(kx, ky + 6, w - 20, h - 16)
rahmen(kx + 2, ky + 8, w - 24, h - 20)
leer(kx + 16, ky, 66, 14)
text(kx + 19, ky, "Main Menu", FB)
zeilen(kx + 12, ky + 20, [
    "Arrow keys navigate the menu.  <Enter> selects",
    "submenus --->.  Press <Esc><Esc> to exit.",
])
rahmen(kx + 12, ky + 52, w - 44, 122)
MENUE = ["Code maturity level options  --->", "Loadable module support  --->", "General setup  --->",
         "Floppy, IDE, and other block devices  --->", "Networking options  --->", "SCSI support  --->",
         "Filesystems  --->", "Character devices  --->", "Sound  --->"]
KERNEL = (kx, ky, w)


def kernel_menue(k):
    kx, ky, w = KERNEL
    leer(kx + 13, ky + 53, w - 57, 120)
    zeilen(kx + 24, ky + 56, [("\x01" + s.ljust(43)) if i == k else s for i, s in enumerate(MENUE)])


kernel_menue(2)
rollbalken(kx + w - 43, ky + 53, 120, 0.05, 0.5)
invers(kx + 110, ky + 182, "<Select>", FB)
text(kx + 190, ky + 182, "< Exit >", F)
text(kx + 270, ky + 182, "< Help >", F)
fahrt(445, 245, 640, 275, -9)
fahrt(470, 300, 600, 385, 8)

# ------------------------------------------------------------------ 6 Zweispalten-Dateimanager im Textmodus
def mc_liste(px, y, liste, auswahl):
    for j, (n, g) in enumerate(liste):
        yy = y + 45 + j * 13
        if j == auswahl:
            flaeche(px + 1, yy, 97, 13)
            flaeche(px + 99, yy, 63, 13)
            text(px + 4, yy, n, F, AUS)
            text(px + 160 - len(g) * 6, yy, g, F, AUS)
        else:
            text(px + 4, yy, n, F)
            text(px + 160 - len(g) * 6, yy, g, F)


def mc_auswahl(j):
    px, y, liste = MC
    leer(px + 1, y + 45, 161, 117)
    sl(px + 98, y + 45, 117)
    mc_liste(px, y, liste, j)


x, y, w, h = fenster_twm(O + 8, O + 252, 334, 226, "xterm: mc")
invers(x + 3, y + 2, " Left    File    Command    Options    Right        ", F, 326)
for i in (0, 1):
    px = x + 2 + i * 165
    rahmen(px, y + 22, 163, 142)
    leer(px + 8, y + 16, 56 if i == 0 else 38, 13)
    text(px + 10, y + 16, " /home/tux" if i == 0 else " /usr", F)
    sl(px + 98, y + 23, 140)
    text(px + 34, y + 30, "Name", FB)
    text(px + 116, y + 30, "Size", FB)
    liste = ([("/..", "UP--DIR"), ("/Mail", "1024"), ("/News", "1024"), ("/bin", "1024"), ("/src", "2048"),
              (" apfel", "13312"), (" apfel.c", "74"), (" .xinitrc", "212"), (" .twmrc", "1987")]
             if i == 0 else
             [("/..", "UP--DIR"), ("/X11R6", "1024"), ("/bin", "8192"), ("/doc", "2048"), ("/games", "1024"),
              ("/include", "4096"), ("/lib", "4096"), ("/local", "1024"), ("/man", "1024")])
    if i == 0:
        MC = (px, y, liste)
    mc_liste(px, y, liste, 6 if i == 0 else None)
text(x + 4, y + 172, "tux@boskoop:~$ ls -l apfel.c", F)
for i, s in enumerate(["Help", "Menu", "View", "Edit", "Copy", "Move", "Mkdir"]):
    bx = x + 3 + i * 47
    text(bx, y + h - 13, str(i + 1), F)
    invers(bx + 8, y + h - 13, s, F, 30)
fahrt(75, 300, 250, 330, 10)
fahrt(95, 365, 235, 440, -8)

# ------------------------------------------------------------------ 7 Editor mit dem ersten C-Programm
x, y, w, h = fenster_twm(O + 188, O + 490, 292, 142, "xedit")
bx = x + 3
for s in ("Quit", "Save", "Load"):
    bx += knopf(bx, y + 3, s) + 3
rahmen(bx + 2, y + 3, x + w - bx - 6, 17)
text(bx + 6, y + 5, "apfel.c", F)
wl(x, y + 23, w)
rollbalken(x + 1, y + 25, h - 27, 0.0, 0.8)
zeilen(x + 16, y + 26, [
    "#include <stdio.h>",
    "",
    "int main(void)",
    "{",
    "    printf(\"Hello, world!\\n\");",
    "    return 0;",
    "}",
])
fahrt(255, 525, 385, 585, -10)

# ------------------------------------------------------------------ 8 Bitmap-Editor mit dem boskoop-Apfel
x, y, w, h = fenster_twm(O + 610, O + 438, 182, 152, "bitmap")
by = y + 4
for s in ("Clear", "Invert", "Fill", "Line", "Circle", "Undo"):
    knopf(x + 4, by, s, 46)
    by += 20
gx, gy, zelle = x + 54, y + 4, 11
APFEL = [  # der Pixel-Apfel aus dem boskoop-Zeichen, 11x11 Zellen
    "...#.......",
    "....#.###..",
    ".....##....",
    ".##..##.#..",
    "#########..",
    "##########.",
    "#########..",
    ".########..",
    ".########..",
    "..###.##...",
    "...........",
]
for j, zeile_ in enumerate(APFEL):
    for i, c in enumerate(zeile_):
        if c == "#":
            flaeche(gx + i * zelle + 1, gy + j * zelle + 1, zelle - 1, zelle - 1)
for i in range(12):
    sl(gx + i * zelle, gy, 11 * zelle + 1)
    wl(gx, gy + i * zelle, 11 * zelle + 1)
fahrt(655, 480, 745, 545, 12, 16)

# ------------------------------------------------------------------ 9 Taschenrechner
x, y, w, h = fenster_twm(O + 488, O + 438, 114, 152, "xcalc")
rahmen(x + 5, y + 5, w - 10, 22)
XCALC = (x, y, w)


def xcalc_anzeige(s):
    x, y, w = XCALC
    leer(x + 6, y + 6, w - 12, 20)
    text(x + w - 12 - len(s) * 9, y + 8, s, FG)


xcalc_anzeige("3.14159")
tasten = ["7 8 9 /", "4 5 6 *", "1 2 3 -", "0 . = +"]
for j, reihe in enumerate(tasten):
    for i, t in enumerate(reihe.split()):
        tx, ty = x + 5 + i * 26, y + 34 + j * 24
        rahmen(tx, ty, 23, 20)
        wl(tx + 1, ty + 20, 23)
        sl(tx + 23, ty + 1, 20)
        text(tx + 9, ty + 4, t, FB)
fahrt(515, 470, 580, 560, -12, 16)

# ------------------------------------------------------------------ 10 Startmeldungen (Konsole)
x, y, w, h = fenster_twm(O + 8, O + 490, 172, 130, "console")
zeilen(x + 3, y + 2, ["LILO boot: linux", "Loading linux..........", "Console: colour VGA+ 80x25",
                      "Calibrating delay loop..", "ok - 39.83 BogoMIPS", "Memory: 14780k/16384k",
                      "VFS: Mounted root (ext2)", "INIT: version 2.4 booting"], F)
fahrt(60, 520, 130, 600, 11, 16)

# ------------------------------------------------------------------ 11 Leiste unten, wie bei den fruehen Xfce-Versionen
lx, ly, lw, lh = O + 100, O + 664, 322, 42
schatten(lx, ly, lw, lh)
leer(lx, ly, lw, lh)
rahmen(lx, ly, lw, lh)
rahmen(lx + 2, ly + 2, lw - 4, lh - 4)


def symbolknopf(x, y):
    rahmen(x, y, 30, 30)
    wl(x + 1, y + 30, 30)
    sl(x + 30, y + 1, 30)
    return x + 4, y + 4


sx, sy = symbolknopf(lx + 8, ly + 6)                # Terminal
rahmen(sx, sy + 2, 22, 17)
text(sx + 3, sy + 4, ">_", FB)
sx, sy = symbolknopf(lx + 44, ly + 6)               # Ordner
z.polygon([(sx, sy + 5), (sx + 8, sy + 5), (sx + 10, sy + 8), (sx + 21, sy + 8), (sx + 21, sy + 20), (sx, sy + 20)],
          outline=EIN)
sx, sy = symbolknopf(lx + 80, ly + 6)               # Brief
rahmen(sx, sy + 4, 22, 15)
z.line([sx, sy + 4, sx + 11, sy + 12, sx + 21, sy + 4], fill=EIN)
LEISTE = (lx, ly)


def arbeitsflaechen(aktiv):
    lx, ly = LEISTE
    leer(lx + 120, ly + 5, 86, 31)
    for i, s in enumerate(["One", "Two", "Three", "Four"]):   # vier Arbeitsflaechen
        bx, by = lx + 120 + (i % 2) * 44, ly + 5 + (i // 2) * 16
        if i == aktiv:
            flaeche(bx, by, 42, 15)
            text(bx + (42 - len(s) * 6) // 2, by + 1, s, F, AUS)
        else:
            rahmen(bx, by, 42, 15)
            text(bx + (42 - len(s) * 6) // 2, by + 1, s, F)


arbeitsflaechen(0)
sx, sy = symbolknopf(lx + 214, ly + 6)              # Hilfe
text(sx + 7, sy + 3, "?", FG)
rahmen(lx + 252, ly + 9, 62, 23)                    # Uhrzeit (Ziffern malt der Schoner live)
dig = {"x": lx + 256 + 9, "y": ly + 13, "breite": 45, "hoehe": 15}
fahrt(160, 672, 370, 690, 6, 22)

# ------------------------------------------------------------------ 12 Fensterliste und Briefkasten oben rechts
x, y, w, h = fenster_twm(O + 652, O + 122, 140, 46, "Icon Mgr")
for i, s in enumerate(["xterm", "xclock", "xedit", "bitmap"]):
    bx, by = x + 2 + (i % 2) * 69, y + 2 + (i // 2) * 12
    rahmen(bx + 2, by + 3, 6, 6)
    text(bx + 12, by, s, F)
x, y, w, h = fenster_twm(O + 506, O + 122, 132, 46, "xbiff")
z.rounded_rectangle([x + 44, y + 3, x + 84, y + 19], radius=7, outline=EIN)   # Briefkasten, Fahne oben
z.arc([x + 44, y + 3, x + 58, y + 19], 270, 90, fill=EIN)
wl(x + 62, y + 11, 14)
flaeche(x + 63, y + 19, 3, 6)
flaeche(x + 87, y + 3, 2, 13)
flaeche(x + 89, y + 3, 8, 6)

# ------------------------------------------------------------------ 13 Rueckfrage im Motif-Stil
x, y, w, h = fenster_motif(O + 500, O + 606, 292, 100, "Question")
z.ellipse([x + 12, y + 8, x + 36, y + 32], outline=EIN)
text(x + 20, y + 13, "?", FG)
text(x + 50, y + 8, "Save changes to apfel.c", F)
text(x + 50, y + 21, "before closing?", F)
knopf(x + 50, y + 46, "Yes", 56, FB, dick=True)
knopf(x + 116, y + 46, "No", 56, F, dick=True)
knopf(x + 182, y + 46, "Cancel", 62, F, dick=True)
fahrt(560, 640, 725, 665, -6, 18)

# ------------------------------------------------------------------ Mauszeiger (klassisches X) zwischen den Fenstern
mx, my = O + 462, O + 640
for d in range(-6, 7):
    for e in (-1, 0, 1):
        bild.putpixel((mx + d + e, my + d), EIN)
        bild.putpixel((mx - d + e, my + d), EIN)

# ------------------------------------------------------------------ Ziffern fuer die Live-Uhr in der Leiste
ziffern = {}
for c in "0123456789:":
    g = Image.new("L", (9, 15), 0)
    ImageDraw.Draw(g).text((0, 0), c, font=FG, fill=255)
    ziffern[c] = ["".join("#" if g.getpixel((i, j)) else "." for i in range(9)) for j in range(15)]

# ------------------------------------------------------------------ Leben: kleine Teile, die sich wie echt bedienen
# Jeder Teil ist ein Ausschnitt mit mehreren Zustaenden (alle hier vorgezeichnet, in alte-sorten-teile.png
# untereinander) und einem Ablauf [Zustand, Sekunden], den der Schoner in einer Schleife abspielt. Nichts blinkt:
# es wandert nur ab und zu eine Auswahl weiter, wird getippt oder schauen die Augen woanders hin.
basis = bild
leben, stuecke = [], []


def teil(rect, zustaende, ablauf):
    global bild, z
    nummern = []
    for zeichnen in zustaende:
        bild = basis.copy()
        z = ImageDraw.Draw(bild)
        z.fontmode = "1"
        zeichnen()
        stuecke.append(bild.crop((rect[0], rect[1], rect[0] + rect[2], rect[1] + rect[3])))
        nummern.append(len(stuecke) - 1)
    leben.append({"rect": list(rect), "stuecke": nummern, "ablauf": [[int(a), float(b)] for a, b in ablauf]})
    bild, z = basis, ImageDraw.Draw(basis)
    z.fontmode = "1"


# Kernel-Menue: der Balken geht langsam die Liste hinunter und wieder hinauf
kx, ky, kw = KERNEL
weg = [2, 3, 4, 5, 6, 7, 8, 7, 6, 5, 4, 3, 2, 1, 0, 1]
teil((kx + 13, ky + 53, kw - 57, 120), [lambda k=k: kernel_menue(k) for k in range(len(MENUE))],
     [(k, 4.0 if k in (2, 6, 0) else 1.6) for k in weg])

# mc: die Auswahl springt durch die Dateien
px, py, _l = MC
weg = [6, 5, 4, 3, 4, 5, 6, 7, 8, 7]
teil((px + 1, py + 45, 161, 117), [lambda j=j: mc_auswahl(j) for j in range(9)],
     [(j, 5.0 if j in (6, 3) else 1.3) for j in weg])

# Leiste: ab und zu auf eine andere Arbeitsflaeche wechseln
lx, ly = LEISTE
teil((lx + 120, ly + 5, 86, 31), [lambda i=i: arbeitsflaechen(i) for i in range(4)],
     [(0, 22), (1, 12), (3, 9), (2, 14)])

# xterm: in der letzten Zeile wird getippt (die Schreibmarke steht still daneben)
xx, xy = XTERM
zeile_y = xy + 2 + 13 * 13
befehle = ["startx", "make apfel", "fortune", "uptime", "xeyes &"]
texte, ablauf = [], []


def eingabe(s):
    leer(xx + 16, zeile_y, 228, 13)
    text(xx + 16, zeile_y, "tux@boskoop:~$ " + s, F)
    flaeche(xx + 16 + (15 + len(s)) * 6, zeile_y, 6, 13)


for b in befehle:
    for n in range(len(b) + 1):
        if b[:n] not in texte:
            texte.append(b[:n])
        ablauf.append((texte.index(b[:n]), 2.5 if n == 0 else 7.0 if n == len(b) else 0.17 + 0.09 * (n % 3)))
teil((xx + 16, zeile_y, 228, 13), [lambda s=s: eingabe(s) for s in texte], ablauf)

# xeyes: die Augen schauen sich um
ex0, ey0 = XEYES
blicke = [(30, 40), (20, 29), (8, 29), (33, 29), (20, 12), (9, 40), (30, 16)]


def augen(ox, oy):
    leer(ex0 + 7, ey0 + 5, 117, 67)
    for i in (0, 1):
        ex = ex0 + 8 + i * 60
        z.ellipse([ex, ey0 + 6, ex + 54, ey0 + 70], outline=EIN)
        z.ellipse([ex + 1, ey0 + 7, ex + 53, ey0 + 69], outline=EIN)
        z.ellipse([ex + ox, ey0 + oy, ex + ox + 13, ey0 + oy + 18], fill=EIN)


teil((ex0 + 7, ey0 + 5, 117, 67), [lambda b=b: augen(*b) for b in blicke],
     [(0, 9), (1, 1.2), (2, 3), (1, 0.8), (6, 4), (0, 7), (5, 2.5), (3, 3), (4, 2), (1, 1.5)])

# xload: die Kurve wandert spaltenweise nach links
lx0, ly0, lw0, lh0 = XLOAD
teil((lx0, ly0 + 16, lw0, lh0 - 16), [lambda k=k: xload_kurve(k) for k in range(len(KURVE))],
     [(k, 2.5) for k in range(len(KURVE))])

# xcalc: jemand rechnet 21 x 2
anzeigen = ["3.14159", "0", "2", "21", "42"]
teil((XCALC[0] + 6, XCALC[1] + 6, XCALC[2] - 12, 20), [lambda s=s: xcalc_anzeige(s) for s in anzeigen],
     [(0, 14), (1, 2), (2, 0.6), (3, 3), (2, 1.5), (4, 9)])

hoehe = sum(s.height for s in stuecke)
blatt = Image.new("L", (max(s.width for s in stuecke), hoehe), 0)
lage, yy = [], 0
for s in stuecke:
    blatt.paste(s, (0, yy))
    lage.append([0, yy])
    yy += s.height
for t in leben:
    t["stuecke"] = [lage[n] for n in t["stuecke"]]
teile = Image.new("LA", blatt.size, 0)
teile.putalpha(blatt)
teile.save(os.path.join(HIER, "alte-sorten-teile.png"), optimize=True)

# ------------------------------------------------------------------ speichern: Tinte = Deckkraft
aus = Image.new("LA", (B, H), 0)
aus.putalpha(bild)
aus.save(os.path.join(HIER, "alte-sorten.png"), optimize=True)
json.dump({"breite": B, "hoehe": H, "sichtbreite": 132,
           "uhr": {"x": ucx, "y": ucy, "r": ur - 12}, "digital": dig, "ziffern": ziffern, "fahrten": fahrten,
           "leben": leben},
          open(os.path.join(HIER, "alte-sorten.json"), "w"), indent=1)
print("alte-sorten.png %dx%d, %d Fahrten, %d bewegte Teile (%d Zustaende)" % (B, H, len(fahrten), len(leben),
                                                                             len(stuecke)))
