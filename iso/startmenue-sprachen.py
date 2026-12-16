#!/usr/bin/env python3
"""Live-Stick: den ersten Start-Eintrag im GRUB-Menue doppeln, oben "Deutsch" (Standard), darunter "English".
Aufruf: python3 -I startmenue-sprachen.py grub.cfg  (aendert die Datei; laeuft sie zweimal, aendert sich nichts)."""
import re
import sys

p = sys.argv[1]
t = open(p, encoding="utf-8").read()
if "locale=de_DE.UTF-8" in t:
    sys.exit(0)
if "menuentry" not in t:
    # Mints loopback.cfg ist nur "source /boot/grub/grub.cfg": hat damit Deutsch/English schon
    sys.exit(0)
m = re.search(r'^menuentry "([^"]*)"[^\n]*\{\n.*?^\}\n', t, re.S | re.M)
if not m or "boot=casper" not in m.group(0):
    print("HINWEIS: kein Live-Eintrag fuer Deutsch/English in", p)
    sys.exit(0)
block, titel = m.group(0), m.group(1)
de = block.replace('"%s"' % titel, '"%s - Deutsch"' % titel, 1).replace("boot=casper", "boot=casper locale=de_DE.UTF-8", 1)
en = block.replace('"%s"' % titel, '"%s - English"' % titel, 1)
open(p, "w", encoding="utf-8").write(t[:m.start()] + de + en + t[m.end():])
