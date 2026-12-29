#!/usr/bin/env python3
"""Malt alle Widgets (oder die genannten) mit Beispieldaten auf ein Blatt:
  python3 vorschau.py ZIEL.png [--dunkel] [--en] [uhr mond ...]"""
import os
import sys

if "--en" in sys.argv:
    os.environ["LANGUAGE"] = "en"
elif not os.environ.get("LANGUAGE"):
    os.environ["LANGUAGE"] = "de"
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cairo  # noqa: E402
from fensterbrett import widgets  # noqa: E402
from fensterbrett.basis import ALLE  # noqa: E402
from fensterbrett.kern import GROESSEN, RAND  # noqa: E402
from fensterbrett.kachel import karte_malen  # noqa: E402
from fensterbrett.maler import Farben  # noqa: E402

arg = [a for a in sys.argv[1:] if not a.startswith("--")]
dunkel, nur = "--dunkel" in sys.argv, arg[1:]
B, S = 1500, 2 if "--fein" in sys.argv else 1
x = y = 20
zeile, plan = 0, []
for cls in ALLE:
    if nur and cls.art not in nur:
        continue
    for g in cls.groessen:
        b, h = GROESSEN[g]
        if x + b > B - 20:
            x, y, zeile = 20, y + zeile + 24, 0
        plan.append((cls, g, x, y))
        x += b + 24
        zeile = max(zeile, h)
fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, B * S, (y + zeile + 20) * S)
cr = cairo.Context(fl)
cr.scale(S, S)
v = cairo.LinearGradient(0, 0, B, y + zeile)
for i, f in enumerate(((.16, .2, .3), (.3, .2, .3)) if dunkel else ((.62, .74, .86), (.9, .78, .7))):
    v.add_color_stop_rgb(i, *f)
cr.set_source(v)
cr.paint()
for cls, g, x, y in plan:
    w = cls({}, g, probe=True)
    cr.save()
    cr.translate(x - RAND, y - RAND)
    karte_malen(cr, w, Farben(dunkel if w.hell is None or not w.eigener_grund else not w.hell))
    cr.restore()
fl.write_to_png(arg[0])
