#!/usr/bin/python3
"""Schreibt schrift.h aus den gemeinfreien X11-Schriften "misc-fixed" (Paket xfonts-base). Nur noetig, wenn eine
andere Schriftgroesse dazukommen soll:  ./schrift-machen.py > schrift.h     (braucht python3-pil)"""
import gzip
import io

from PIL import PcfFontFile

SCHRIFTEN = [("KLEIN", "5x8", 5, 8, 7), ("MITTEL", "6x10", 6, 10, 8), ("NORMAL", "6x13", 6, 13, 11),
             ("FETT", "7x13B", 7, 13, 11), ("GROSS", "10x20", 10, 20, 16)]

print("/* Erzeugt von schrift-machen.py aus misc-fixed (gemeinfrei). Zeichen 32 bis 255 (Latin-1), je Zeile ein Wert,\n"
      "   das linke Pixel ist Bit 0. */")
for name, datei, b, h, oben in SCHRIFTEN:
    with gzip.open("/usr/share/fonts/X11/misc/%s-ISO8859-1.pcf.gz" % datei) as f:
        schrift = PcfFontFile.PcfFontFile(io.BytesIO(f.read()))
    print("static const unsigned short BITS_%s[224][%d] = {" % (name, h))
    for z in range(32, 256):
        zeilen = [0] * h
        if schrift.glyph[z]:
            _, (links, y0, _r, _u), _q, bild = schrift.glyph[z]
            for y in range(bild.size[1]):
                for x in range(bild.size[0]):
                    if bild.getpixel((x, y)) and 0 <= oben + y0 + y < h and 0 <= links + x < b:
                        zeilen[oben + y0 + y] |= 1 << (links + x)
        print("{" + ",".join(map(str, zeilen)) + "},")
    print("};")
print("static const Schrift " + ",\n    ".join("%s = {%d, %d, &BITS_%s[0][0]}" % (n, b, h, n) for n, _d, b, h, _o in SCHRIFTEN) + ";")
