#!/usr/bin/env python3
"""Zeichnet das Blatt fuer den Bildschirmschoner "Alte Sorten": rund dreissig Fenster im Stil der Linux-Oberflaechen
der Neunziger, auf drei erfundenen Schirmen nebeneinander. Alles hier selbst gezeichnet, einfarbig.
Der Schoner schneidet die Fenster aus, stellt sie bei jedem Lauf neu zusammen und fuellt sie mit Leben.

    python3 machen.py        # schreibt alte-sorten.png, alte-sorten-teile.png und alte-sorten.json neben dieses Skript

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
B, H = 2 * 800 + 1060 + 4 * RAND, 720 + 2 * RAND     # drei Schirme nebeneinander
X2 = 800 + 2 * RAND                              # Ursprung des zweiten Schirms (Klassiker)
X3 = 2 * 800 + 3 * RAND                          # Ursprung des dritten Schirms (Schaustuecke)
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
FB = F                              # Titel bewusst nicht fett: gerundet liefen m, w und N zu Klecksen zusammen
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
    """Fenster werfen ihren (weichen) Schatten erst im Schoner; hier wird nur ihr Platz auf dem Blatt gemerkt."""
    RAHMEN.append([x, y, w, h])


def glatt(malen, x, y, w, h):
    """Rundes in achtfacher Groesse zeichnen und verkleinern: die Grautoene ergeben im Schoner saubere Boegen."""
    k = 8
    g = Image.new("L", (w * k, h * k), 0)
    malen(ImageDraw.Draw(g), k)
    g = g.resize((w, h), Image.BOX)
    bild.paste(255, (x, y), g)


def ring(mx, my, rx, ry, dick=1.2):
    """Ellipse mit Mittelpunkt mx, my."""
    x, y, w, h = int(mx - rx) - 2, int(my - ry) - 2, int(2 * rx) + 5, int(2 * ry) + 5
    glatt(lambda g, k: g.ellipse([(mx - x - rx) * k, (my - y - ry) * k, (mx - x + rx) * k, (my - y + ry) * k], outline=255,
                                 width=int(dick * k)), x, y, w, h)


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
RAHMEN = []                     # Aussenmass des zuletzt gezeichneten Fensters
AUSSEN = {}                     # Aussenmass je Fenstertitel: so schneidet der Schoner sie aus
FENSTER = {}                    # Innenflaeche je Fenstertitel, fuer die lebenden Teile im Schoner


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
    AUSSEN[titel] = [x, y, w, h]
    FENSTER[titel] = [x + 1, y + 19, w - 2, h - 20]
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
    AUSSEN[titel] = [x, y, w, h]
    FENSTER[titel] = [x + 5, y + 23, w - 10, h - 28]
    return x + 5, y + 23, w - 10, h - 28


def zeilen(x, y, zl, f=F):
    for i, s in enumerate(zl):
        if s.startswith("\x01"):                   # \x01 = ganze Zeile invers
            invers(x, y + i * 13, s[1:], f)
        else:
            text(x, y + i * 13, s, f)


O = RAND                                            # Ursprung des Schirms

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

# ------------------------------------------------------------------ 2 Uhr mit Zeigern (Zeiger malt der Schoner live)
x, y, w, h = fenster_twm(O + 356, O + 8, 136, 156, "xclock")
ucx, ucy, ur = x + w // 2, y + h // 2, 58
ring(ucx + 0.5, ucy + 0.5, ur, ur, 1.8)


def striche(g, k):
    for i in range(60):
        a, r0 = math.radians(i * 6), ur - (10 if i % 5 == 0 else 5)
        p = [((ur + 1 + q * math.sin(a)) * k, (ur + 1 - q * math.cos(a)) * k) for q in (r0, ur - 3)]
        g.line(p[0] + p[1], fill=255, width=int((1.8 if i % 5 == 0 else 1.0) * k))


glatt(striche, ucx - ur, ucy - ur, 2 * ur + 2, 2 * ur + 2)

# ------------------------------------------------------------------ 3 Augen, die zur Maus schauen
x, y, w, h = fenster_twm(O + 506, O + 12, 132, 98, "xeyes")
for i in (0, 1):
    ring(x + 8 + i * 60 + 27, y + (h - 2) / 2.0, 27, (h - 14) / 2.0, 2.0)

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

# ------------------------------------------------------------------ 10 Startmeldungen (Konsole)
x, y, w, h = fenster_twm(O + 8, O + 490, 172, 130, "console")
zeilen(x + 3, y + 2, ["LILO boot: linux", "Loading linux..........", "Console: colour VGA+ 80x25",
                      "Calibrating delay loop..", "ok - 39.83 BogoMIPS", "Memory: 14780k/16384k",
                      "VFS: Mounted root (ext2)", "INIT: version 2.4 booting"], F)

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
ring(x + 24.5, y + 20.5, 12, 12)
text(x + 20, y + 13, "?", FG)
text(x + 50, y + 8, "Save changes to apfel.c", F)
text(x + 50, y + 21, "before closing?", F)
knopf(x + 50, y + 46, "Yes", 56, FB, dick=True)
knopf(x + 116, y + 46, "No", 56, F, dick=True)
knopf(x + 182, y + 46, "Cancel", 62, F, dick=True)

# ================================================================== zweiter Schirm: Klassiker, die jeder kennt
# Alles selbst gezeichnet, angelehnt an freie Programme (GPL) und allgemein bekannte Arten von Fenstern.
# Keine Grafik aus Windows oder Mac OS. Inhalte malt der Schoner live (siehe boskoop-alte-sorten, Leben).
P = X2                                              # Ursprung zweiter Schirm (x); y wie Schirm 1 (O)

FARBEN_KARTE = {"s": 0, "h": 1, "d": 1, "c": 0}     # Pik/Kreuz schwarz, Herz/Karo rot (hier: hohl)
SYMBOLE = {  # 7x7 Kartenzeichen, eigene Zeichnung
    "s": ["...#...", "..###..", ".#####.", "#######", "#######", "..#.#..", ".#####."],
    "h": [".##.##.", "#######", "#######", "#######", ".#####.", "..###..", "...#..."],
    "d": ["...#...", "..###..", ".#####.", "#######", ".#####.", "..###..", "...#..."],
    "c": ["..###..", "..###..", "##.#.##", "#######", "##.#.##", "...#...", ".#####."],
}


def symbol(x, y, f):
    for j, zeile_ in enumerate(SYMBOLE[f]):
        for i, c in enumerate(zeile_):
            if c == "#":
                bild.putpixel((x + i, y + j), EIN)


# ------------------------------------------------------------------ A Musikspieler (wie xmms)
x, y, w, h = fenster_twm(P + 8, O + 8, 275, 120, "xmms")
rahmen(x + 4, y + 4, 96, 44)                         # Anzeige
rahmen(x + 104, y + 4, w - 110, 16)                  # Lauftext
rahmen(x + 104, y + 24, w - 110, 24)                 # Kenndaten
text(x + 108, y + 29, "128 kbps  44 kHz  stereo", FK)
rahmen(x + 4, y + 54, w - 10, 9)                     # Spulbalken
for i, s_ in enumerate(["|<", ">", "||", "[]", ">|"]):
    knopf(x + 4 + i * 30, y + 68, s_, 27)
knopf(x + w - 52, y + 68, "EQ", 22)
knopf(x + w - 28, y + 68, "PL", 22)

# ------------------------------------------------------------------ B Minensuche (wie xdemineur / gnomine)
x, y, w, h = fenster_twm(P + 298, O + 8, 186, 236, "Minen")
rahmen(x + 6, y + 6, 44, 21)
rahmen(x + w - 52, y + 6, 44, 21)
knopf(x + (w - 46) // 2, y + 8, "Neu", 46)
MINEN_FELD = [x + 12, y + 40, 18]                    # links, oben, Zellengroesse (9x9)
for j in range(9):
    for i in range(9):
        zx, zy = x + 12 + i * 18, y + 40 + j * 18
        rahmen(zx, zy, 17, 17)
        wl(zx + 1, zy + 16, 16)
        sl(zx + 16, zy + 1, 16)

# ------------------------------------------------------------------ C Fallende Steine (wie xtris)
x, y, w, h = fenster_twm(P + 498, O + 8, 150, 300, "Steine")
rahmen(x + 6, y + 6, 10 * 12 + 4, 18 * 12 + 4)
text(x + 8, y + 228, "Punkte", F)
text(x + 8, y + 242, "Reihen", F)
STEINE_FELD = [x + 8, y + 8, 12]

# ------------------------------------------------------------------ D Schlange
x, y, w, h = fenster_twm(P + 662, O + 8, 138, 176, "Schlange")
rahmen(x + 4, y + 4, 14 * 9 + 4, 14 * 9 + 4)
text(x + 6, y + h - 16, "Länge", F)
SCHLANGE_FELD = [x + 6, y + 6, 9]

# ------------------------------------------------------------------ E Patience
x, y, w, h = fenster_twm(P + 8, O + 142, 276, 248, "Patience")
for i in range(4):                                   # Ablagen oben rechts
    rahmen(x + 112 + i * 36, y + 6, 30, 42)
rahmen(x + 6, y + 6, 30, 42)                         # Stapel (verdeckt)
for yy in range(y + 8, y + 46, 2):
    for xx in range(x + 8 + (yy // 2 % 2), x + 34, 2):
        bild.putpixel((xx, yy), EIN)
PATIENCE = [x, y]

# ------------------------------------------------------------------ F Kopieren mit Fortschrittsbalken
x, y, w, h = fenster_twm(P + 662, O + 190, 138, 120, "Kopieren")
for fx in (x + 6, x + w - 30):                       # zwei Ordner
    z.polygon([(fx, y + 6), (fx + 8, y + 6), (fx + 10, y + 9), (fx + 23, y + 9), (fx + 23, y + 24), (fx, y + 24)],
              outline=EIN)
rahmen(x + 6, y + 52, w - 12, 12)
knopf(x + (w - 54) // 2, y + h - 21, "Stop", 54)

# ------------------------------------------------------------------ G Malprogramm (wie xpaint)
x, y, w, h = fenster_twm(P + 8, O + 404, 362, 248, "Malen")
for i in range(16):                                  # Werkzeugkasten
    rahmen(x + 4 + (i % 2) * 20, y + 4 + (i // 2) * 20, 19, 19)
WERKZEUGE = ["stift", "pinsel", "spray", "radier", "linie", "rechteck", "kreis", "eimer", "text", "auswahl",
             "lasso", "lupe", "hand", "vieleck", "bogen", "pipette"]
# kleine Werkzeug-Zeichen (eigene, sehr einfache Formen)
for i, wz in enumerate(WERKZEUGE):
    bx, by = x + 4 + (i % 2) * 20 + 4, y + 4 + (i // 2) * 20 + 4
    if wz == "stift":
        z.line([bx + 2, by + 10, bx + 10, by + 2], fill=EIN)
    elif wz == "pinsel":
        z.line([bx + 3, by + 9, bx + 9, by + 3], fill=EIN, width=2)
    elif wz == "spray":
        for p_ in ((2, 3), (5, 2), (8, 4), (3, 7), (7, 8), (5, 5), (9, 9), (2, 10)):
            bild.putpixel((bx + p_[0], by + p_[1]), EIN)
    elif wz == "radier":
        rahmen(bx + 1, by + 4, 10, 5)
    elif wz == "linie":
        z.line([bx + 1, by + 10, bx + 10, by + 1], fill=EIN)
    elif wz == "rechteck":
        rahmen(bx + 1, by + 2, 10, 8)
    elif wz == "kreis":
        z.ellipse([bx + 1, by + 1, bx + 10, by + 10], outline=EIN)
    elif wz == "eimer":
        z.polygon([(bx + 2, by + 4), (bx + 9, by + 4), (bx + 8, by + 10), (bx + 3, by + 10)], outline=EIN)
    elif wz == "text":
        text(bx + 3, by - 1, "A", FB)
    elif wz == "auswahl":
        for k in range(0, 10, 2):
            bild.putpixel((bx + 1 + k, by + 1), EIN)
            bild.putpixel((bx + 1 + k, by + 10), EIN)
            bild.putpixel((bx + 1, by + 1 + k), EIN)
            bild.putpixel((bx + 10, by + 1 + k), EIN)
    elif wz == "lasso":
        z.ellipse([bx + 1, by + 2, bx + 10, by + 8], outline=EIN)
        sl(bx + 3, by + 8, 3)
    elif wz == "lupe":
        z.ellipse([bx + 1, by + 1, bx + 7, by + 7], outline=EIN)
        z.line([bx + 7, by + 7, bx + 10, by + 10], fill=EIN)
    elif wz == "hand":
        rahmen(bx + 2, by + 4, 8, 7)
        for k in range(4):
            sl(bx + 3 + k * 2, by + 1, 3)
    elif wz == "vieleck":
        z.polygon([(bx + 1, by + 9), (bx + 4, by + 1), (bx + 10, by + 4), (bx + 8, by + 10)], outline=EIN)
    elif wz == "bogen":
        z.arc([bx + 1, by + 1, bx + 12, by + 14], 180, 270, fill=EIN)
    elif wz == "pipette":
        z.line([bx + 2, by + 10, bx + 8, by + 4], fill=EIN)
        flaeche(bx + 8, by + 1, 3, 3)
rahmen(x + 48, y + 4, w - 52, h - 40)                # Leinwand
for i in range(18):                                  # Muster-Leiste
    px_, py_ = x + 48 + i * 17, y + h - 32
    rahmen(px_, py_, 16, 14)
    for yy in range(py_ + 1, py_ + 13):
        for xx in range(px_ + 1, px_ + 15):
            m = i % 9
            an = (m == 0) or (m == 1 and (xx + yy) % 2 == 0) or (m == 2 and xx % 2 == 0 and yy % 2 == 0) or \
                 (m == 3 and yy % 3 == 0) or (m == 4 and xx % 3 == 0) or (m == 5 and (xx + yy) % 4 == 0) or \
                 (m == 6 and (xx - yy) % 4 == 0) or (m == 7 and (xx % 4 == 0 or yy % 4 == 0)) or \
                 (m == 8 and (xx * yy) % 5 == 0)
            if (i >= 9) != an:
                bild.putpixel((xx, yy), EIN)
MALEN = [x, y, w, h]

# ------------------------------------------------------------------ H Festplatte aufraeumen
x, y, w, h = fenster_motif(P + 382, O + 320, 274, 206, "Festplatte aufräumen")
rahmen(x + 6, y + 6, 26 * 9 + 2, 15 * 9 + 2)
rahmen(x + 6, y + 150, 180, 12)
knopf(x + 192, y + 148, "Pause", 48)
text(x + 6, y + 166, "Laufwerk /dev/hda1", F)
AUFRAEUMEN = [x + 7, y + 7, 9, 26, 15]

# ------------------------------------------------------------------ I Plaudern (wie ircII)
x, y, w, h = fenster_twm(P + 382, O + 540, 418, 172, "irc: #boskoop")
invers(x + 3, y + 2, " #boskoop: Willkommen im Obstgarten! Alte Rechner, neue Kraft.", F, w - 6)
wl(x, y + h - 17, w)
# ------------------------------------------------------------------ J Mischpult
x, y, w, h = fenster_twm(P + 670, O + 330, 130, 196, "Mischpult")
for i, s_ in enumerate(["Ges", "Bas", "Höh", "Ein", "CD"]):
    sx_ = x + 8 + i * 24
    sl(sx_ + 6, y + 8, 128)
    text(sx_, y + h - 30, s_, FK)
MISCHPULT = [x, y]


# ================================================================== dritter Schirm: Schaustuecke
# Was es in den Neunzigern sonst noch zu sehen gab. Nur Rahmen und feste Teile; alles Bewegte malt der Schoner.
Q = X3

# ------------------------------------------------------------------ K Sortenbuch: alte Apfelsorten zum Blaettern
x, y, w, h = fenster_motif(Q + 8, O + 8, 336, 236, "Sortenbuch")
rahmen(x + 6, y + 6, 126, h - 38)
rahmen(x + 138, y + 6, w - 144, h - 38)
knopf(x + 6, y + h - 25, "Zurück", 60)
knopf(x + 72, y + h - 25, "Weiter", 60)

# ------------------------------------------------------------------ L Regler: Knoepfe, Schalter, Schieber, Reiter
x, y, w, h = fenster_motif(Q + 356, O + 8, 286, 236, "Regler")

# ------------------------------------------------------------------ M Kalender (zeigt den echten Monat)
x, y, w, h = fenster_twm(Q + 654, O + 8, 146, 150, "Kalender")

# ------------------------------------------------------------------ N Schiebepuzzle
x, y, w, h = fenster_twm(Q + 654, O + 170, 146, 150, "Puzzle")
rahmen(x + 13, y + 6, 118, 118)

# ------------------------------------------------------------------ O Netz: ein frueher Browser
x, y, w, h = fenster_twm(Q + 8, O + 256, 320, 260, "Netz")
bx = x + 4
for s in ("<", ">", "Neu", "Halt"):
    bx += knopf(bx, y + 4, s, max(20, len(s) * 6 + 8)) + 4
rahmen(bx, y + 4, w - (bx - x) - 5, 17)
wl(x, y + 26, w)
wl(x, y + h - 16, w)

# ------------------------------------------------------------------ P Leben (Conways Spiel des Lebens)
x, y, w, h = fenster_twm(Q + 340, O + 256, 300, 214, "Leben")
wl(x, y + h - 17, w)

# ------------------------------------------------------------------ Q Menue, das sich auffaechert
x, y, w, h = AUSSEN["Menü"] = FENSTER["Menü"] = [Q + 654, O + 332, 146, 158]

# ------------------------------------------------------------------ R Notenrolle (Tracker mit vier Spuren)
x, y, w, h = fenster_twm(Q + 8, O + 528, 296, 184, "Tracker")
wl(x, y + 19, w)
for i in range(4):
    sl(x + 25 + i * 67, y, h)

# ------------------------------------------------------------------ S Drahtgitter
x, y, w, h = fenster_twm(Q + 340, O + 482, 160, 214, "Drahtgitter")

# ------------------------------------------------------------------ T Dateien mit Symbolen
x, y, w, h = fenster_motif(Q + 508, O + 544, 292, 168, "Dateien")

# ------------------------------------------------------------------ U Fraktal, zeilenweise gerechnet
x, y, w, h = fenster_twm(Q + 812, O + 8, 240, 236, "Fraktal")
wl(x, y + h - 17, w)

# ------------------------------------------------------------------ V Wellen (Oszilloskop)
x, y, w, h = fenster_twm(Q + 812, O + 256, 240, 196, "Wellen")

# ------------------------------------------------------------------ W Klaviatur
x, y, w, h = fenster_twm(Q + 812, O + 464, 240, 130, "Klavier")

# ------------------------------------------------------------------ X Notizzettel
x, y, w, h = fenster_twm(Q + 812, O + 606, 200, 106, "Notiz")

# ------------------------------------------------------------------ was durch die Luft fliegt, je nach Jahreszeit
FLUG = {
    "flocke": ["....#....", ".#..#..#.", "..#.#.#..", "...###...", "#########", "...###...", "..#.#.#..", ".#..#..#.",
               "....#...."],
    "bluete": ["..##.##..", ".#######.", ".###.###.", "..#...#..", "###...###", "####.####", ".##.#.##.", "...###...",
               "...##...."],
    "blatt": [".......##", "....####.", "..######.", ".###.###.", ".##.####.", "##.####..", "#.####...", "#.##.....",
              "#........"],
    "samen": ["..#..", ".###.", ".###.", "#####", "#####", "#####", ".###.", "..#.."],
}

# ------------------------------------------------------------------ Schriften und Mauszeiger fuer den Schoner
# Der Schoner schreibt und zeichnet in die Fenster selbst (tippen, scrollen, klicken). Dafuer bekommt er die
# drei Schriften als Zeichenblatt und den klassischen X-Mauszeiger (Umriss und Fuellung getrennt).
FENSTER["leiste"] = AUSSEN["leiste"] = [lx, ly, lw, lh]
ZEICHEN = "".join(chr(c) for c in range(32, 127)) + "ÄÖÜäöüß°"
blatt = Image.new("L", (len(ZEICHEN) * 9, 13 + 13 + 15 + 8 + 80), 0)
schriften, yy = {}, 0
for name, f, (zb, zh) in (("F", F, (6, 13)), ("FB", FB, (6, 13)), ("FG", FG, (9, 15)), ("FK", FK, (5, 8))):
    d = ImageDraw.Draw(blatt)
    d.fontmode = "1"
    for i, c in enumerate(ZEICHEN):
        g = Image.new("L", (zb, zh), 0)
        gd = ImageDraw.Draw(g)
        gd.fontmode = "1"
        gd.text((0, 0), c, font=f, fill=255)
        blatt.paste(g, (i * zb, yy))
    schriften[name] = {"y": yy, "b": zb, "h": zh}
    yy += zh
ZEIGER = [  # klassischer Pfeil: # = Umriss (Tinte), o = Fuellung (Grundfarbe)
    "#.........",
    "##........",
    "#o#.......",
    "#oo#......",
    "#ooo#.....",
    "#oooo#....",
    "#ooooo#...",
    "#oooooo#..",
    "#ooooooo#.",
    "#oooo#####",
    "#oo#o#....",
    "#o#.#o#...",
    "##..#o#...",
    "#....#o#..",
    ".....#o#..",
    "......##..",
]
for j, zeile_ in enumerate(ZEIGER):
    for i, c in enumerate(zeile_):
        if c == "#":
            blatt.putpixel((i, yy + j), 255)
        elif c == "o":
            blatt.putpixel((12 + i, yy + j), 255)
zeiger = {"umriss": [0, yy], "fuellung": [12, yy], "b": 10, "h": 16}
symbole = {}
for i, f_ in enumerate("shdc"):
    for j, zeile_ in enumerate(SYMBOLE[f_]):
        for k, c_ in enumerate(zeile_):
            if c_ == "#":
                blatt.putpixel((160 + i * 8 + k, yy + j), 255)
    symbole[f_] = [160 + i * 8, yy]
# Mauszeiger und Flocken/Blaetter/Blueten auch aufs grosse Blatt: von dort holt sie die Grafikkarte
flug = {}
for i, (name, muster) in enumerate(FLUG.items()):
    ax_, ay_ = 20 + i * 40, 20
    for j, zeile_ in enumerate(muster):
        for k, c_ in enumerate(zeile_):
            if c_ == "#":
                bild.putpixel((ax_ + k, ay_ + j), EIN)
    flug[name] = [ax_, ay_, max(len(q) for q in muster), len(muster)]
for j, zeile_ in enumerate(ZEIGER):
    for i, c in enumerate(zeile_):
        if c == "#":
            bild.putpixel((400 + i, 20 + j), EIN)
        if c in "#o":
            bild.putpixel((440 + i, 20 + j), EIN)
flug["zeiger"], flug["zeiger_voll"] = [400, 20, 10, 16], [440, 20, 10, 16]
teile = Image.new("LA", blatt.size, 0)
teile.putalpha(blatt)
teile.save(os.path.join(HIER, "alte-sorten-teile.png"), optimize=True)

# ------------------------------------------------------------------ speichern: Tinte = Deckkraft
aus = Image.new("LA", (B, H), 0)
aus.putalpha(bild)
aus.save(os.path.join(HIER, "alte-sorten.png"), optimize=True)
json.dump({"breite": B, "hoehe": H, "uhr": {"x": ucx, "y": ucy, "r": ur - 12}, "digital": dig,
           "fenster": FENSTER, "aussen": AUSSEN, "zeichen": ZEICHEN, "schriften": schriften, "flug": flug,
           "menue": MENUE, "mc": MC[2], "apfel": APFEL,
           "minen": MINEN_FELD, "steine": STEINE_FELD, "schlange": SCHLANGE_FELD, "patience": PATIENCE,
           "malen": MALEN, "aufraeumen": AUFRAEUMEN, "mischpult": MISCHPULT, "symbole": symbole},
          open(os.path.join(HIER, "alte-sorten.json"), "w"), indent=1, ensure_ascii=False)
print("alte-sorten.png %dx%d, %d Fenster" % (B, H, len(AUSSEN)))
