#!/usr/bin/python3
"""Schreibt schrift.h aus den Bitmap-Schriften, mit denen X11 seit 1989 ausgeliefert wird: Helvetica, Times und New
Century Schoolbook von Adobe (Paket xfonts-75dpi, frei verwendbar, siehe THIRD-PARTY.md) und misc-fixed (Paket
xfonts-base, gemeinfrei). Nur noetig, wenn eine andere Schrift dazukommen soll:

    ./schrift-machen.py [Ordner mit usr/share/fonts/X11] > schrift.h          (braucht python3-pil)"""
import gzip
import io
import sys

from PIL import PcfFontFile

ORDNER = (sys.argv[1] if len(sys.argv) > 1 else "") + "/usr/share/fonts/X11/"
SCHRIFTEN = [   # Name, Datei, Zeilen ueber der Grundlinie, Zeilenhoehe
    ("KLEIN", "75dpi/helvR08", 8, 10), ("NORMAL", "75dpi/helvR10", 10, 13), ("GROESSER_", "75dpi/helvR12", 12, 15),
    ("FETT", "75dpi/helvB10", 10, 13), ("TITEL_", "75dpi/helvB12", 12, 15),
    ("ZIFFERN", "75dpi/helvB18", 18, 22), ("KARTE", "75dpi/timB14", 13, 16),
    ("SORTE_M", "75dpi/ncenB14", 14, 18), ("KURSIV", "75dpi/ncenI12", 12, 15), ("SORTE_S", "75dpi/ncenB12", 12, 15),
    ("FEST", "misc/6x13", 11, 13),
]
ZEICHEN = [*range(32, 127), *map(ord, "°·«»×ÄÖÜßäåæéèöøü")]

print("/* Erzeugt von schrift-machen.py aus den Bitmap-Schriften von X11. Je Zeichen: Vorschub, links, oben (von der Oberkante\n"
      "   der Zeile), Zeilen, erste Zeile in ZEILEN; das linke Pixel ist Bit 0.\n\n"
      "   Helvetica, Times, New Century Schoolbook: Copyright 1984-1989, 1994 Adobe Systems Incorporated. Copyright 1988, 1994\n"
      "   Digital Equipment Corporation. Der volle Wortlaut steht in THIRD-PARTY.md. misc-fixed ist gemeinfrei. */")
zeilen, tafeln = [], []
for name, datei, oben, hoehe in SCHRIFTEN:
    with gzip.open(ORDNER + datei + "-ISO8859-1.pcf.gz") as f:
        schrift = PcfFontFile.PcfFontFile(io.BytesIO(f.read()))
    z_ = []
    for z in ZEICHEN:
        (vor, _), (links, y0, _r, _u), _q, bild = schrift.glyph[z]
        if name == "KLEIN" and z == ord("r"):
            vor += 1            # sonst liest sich "rn" wie "m"
        reihen = [sum(1 << x for x in range(bild.size[0]) if bild.getpixel((x, y))) for y in range(bild.size[1])]
        while reihen and not reihen[0]:
            reihen.pop(0)
            y0 += 1
        while reihen and not reihen[-1]:
            reihen.pop()
        z_.append("{%d,%d,%d,%d,%d}" % (vor, links, oben + y0, len(reihen), len(zeilen)))
        zeilen += reihen
    tafeln.append("    [%s] = {%d, {%s}}," % (name, hoehe, ",".join(z_)))
print("enum { %s, SCHRIFTEN };" % ", ".join(s[0] for s in SCHRIFTEN))
print("static const unsigned char ZEICHEN[] = {%s};" % ",".join(map(str, ZEICHEN)))
print("static const unsigned ZEILEN[] = {")
for i in range(0, len(zeilen), 40):
    print(",".join(map(str, zeilen[i:i + 40])) + ",")
print("};\ntypedef struct { signed char vor, links, oben, h; unsigned short ab; } Glyphe;")
print("static const struct { int h; Glyphe g[%d]; } SCHRIFT[SCHRIFTEN] = {\n%s\n};" % (len(ZEICHEN), "\n".join(tafeln)))
