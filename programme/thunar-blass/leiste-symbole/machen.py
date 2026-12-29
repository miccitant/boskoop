#!/usr/bin/env python3
"""Zeichnet die Symbole der Spuernase-Symbolleiste (boskoop-leiste-*-symbolic.svg).

Die Regeln des Satzes:
  * 20 x 20 Einheiten, eine Strichstaerke (1,5), runde Enden und Ecken, offen gezeichnet statt gefuellt
  * genau ein scharfkantiges Pixel je Symbol, in der Akzentfarbe, und immer dort, wo die Bedeutung sitzt:
    das Loch im Etikett, die Pupille im Auge, der Brief der Taube, das, was beim Teilen hinausfliegt
  * die Pfeile Zurueck und Vor bleiben ohne Pixel
Das Pixel traegt die Klasse "success": GTK faerbt symbolische Bilder um, die Farbe kommt aus
-gtk-icon-palette (siehe thunar-finder-leiste.c). Striche gibt GTK nicht weiter, deshalb werden sie
hier in Flaechen umgerechnet.   Braucht python3-shapely:   python3 machen.py
"""
import math
import os
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

HIER = os.path.dirname(os.path.abspath(__file__))
S = 1.5


def strich(*p, s=S):
    return LineString(p).buffer(s / 2, quad_segs=10)


def bogen(cx, cy, r, a, b, n=48):
    return [(cx + r * math.cos(math.radians(a + (b - a) * i / n)),
             cy + r * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]


def kurve(p0, p1, p2, p3, n=24):
    return [tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d
                  for a, b, c, d in zip(p0, p1, p2, p3)) for t in (i / n for i in range(n + 1))]


def ring(form, s=S):
    """Umriss einer Flaeche; ihr Rand ist die Mitte des Strichs."""
    return form.exterior.buffer(s / 2, quad_segs=10)


def rund(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=12)


def weich(punkte, r):
    """Vieleck mit gerundeten Ecken."""
    return Polygon(punkte).buffer(-r).buffer(r, quad_segs=12)


def punkt(x, y, r):
    return Point(x, y).buffer(r, quad_segs=12)


def pixel(x, y, a=3.0):
    return box(x - a / 2, y - a / 2, x + a / 2, y + a / 2)


def plus(x, y, l, s=1.7):
    return unary_union([box(x - l / 2, y - s / 2, x + l / 2, y + s / 2), box(x - s / 2, y - l / 2, x + s / 2, y + l / 2)])


def spiegeln(formen):
    return [scale(f, -1, 1, origin=(10, 10)) for f in formen]


LUPE = [ring(punkt(8.75, 8.75, 5.75)), strich((13, 13), (16.9, 16.9), s=1.8)]
ORDNER = weich([(2.5, 4.25), (8, 4.25), (9.9, 6.6), (17.5, 6.6), (17.5, 15.75), (2.5, 15.75)], 1.2)
ZURUECK = [strich((12.2, 4.2), (6.6, 10), (12.2, 15.8), s=1.8)]
RUECKG = [strich((7, 3.25), (3.5, 6.75), (7, 10.25)),
          strich((3.75, 6.75), (11.75, 6.75), *bogen(11.75, 11.25, 4.5, -90, 90), (10.75, 15.75))]
# die Taube: Kopf, Leib und Schwanz als eine weiche Form, ein Fluegel, der Brief am Schnabel
_leib = translate(rotate(scale(punkt(0, 0, 1), 6, 4.5), -28), 9.3, 11.3)
TAUBE = unary_union([punkt(12.9, 6.3, 2.9), _leib, Polygon([(1.6, 11.4), (7, 9.5), (7.5, 15.4), (3.6, 14.4)])])
TAUBE = TAUBE.buffer(1.4, quad_segs=12).buffer(-2.1, quad_segs=12).buffer(.7, quad_segs=12)

# Name -> (Strichfiguren, Pixel)
SYMBOLE = {
    "zurueck": (ZURUECK, []),
    "vor": (spiegeln(ZURUECK), []),
    "hoch": ([strich((3.9, 7.9), (7.5, 4.3), (11.1, 7.9)), strich((7.5, 4.6), (7.5, 13.5), *bogen(9.5, 13.5, 2, 180, 90), (11.6, 15.5))],
             [pixel(15.4, 15.5)]),
    "zuhause": ([strich((2.9, 9.6), (10, 3.4), (17.1, 9.6)),
                 strich((4.9, 8.3), (4.9, 14.8), *bogen(6.4, 14.8, 1.5, 180, 90), (13.6, 16.3), *bogen(13.6, 14.8, 1.5, 90, 0), (15.1, 8.3))],
                [pixel(10, 12, 3.2)]),
    "widerrufen": (RUECKG, [pixel(6.6, 15.75)]),
    "wiederholen": (spiegeln(RUECKG), [pixel(13.4, 15.75)]),
    "groesser": (LUPE, [plus(8.75, 8.75, 5)]),
    "kleiner": (LUPE, [box(6.25, 7.9, 11.25, 9.6)]),
    "normalgroesse": (LUPE, [box(6.5, 6.7, 11, 8.1), box(6.5, 9.4, 11, 10.8)]),
    "suchen": (LUPE, [pixel(7.4, 7.4, 2.6)]),
    "symbole": ([ring(rund(3.25, 3.25, 8.25, 8.25, 1.3)), ring(rund(11.75, 3.25, 16.75, 8.25, 1.3)), ring(rund(3.25, 11.75, 8.25, 16.75, 1.3))],
                [pixel(14.25, 14.25, 4.4)]),
    "liste": ([strich((7.6, 4.75), (17, 4.75)), strich((7.6, 10), (17, 10)), strich((7.6, 15.25), (17, 15.25)),
               punkt(3.8, 10, 1.15), punkt(3.8, 15.25, 1.15)], [pixel(3.8, 4.75, 2.8)]),
    "spalten": ([ring(rund(2.5, 3.75, 17.5, 16.25, 2)), strich((7.5, 4), (7.5, 16), s=1.3), strich((12.5, 4), (12.5, 16), s=1.3)],
                [pixel(15, 7.2, 2.4)]),
    "galerie": ([ring(rund(3, 3.25, 17, 11.75, 1.8)), rund(3.2, 14.4, 6, 17.2, .7), rund(14, 14.4, 16.8, 17.2, .7)],
                [pixel(10, 15.8, 2.9)]),
    "kompakt": ([strich((3.25, 4.75), (8.25, 4.75)), strich((3.25, 10), (8.25, 10)), strich((3.25, 15.25), (8.25, 15.25)),
                 strich((11.75, 4.75), (16.75, 4.75)), strich((11.75, 10), (16.75, 10))], [pixel(12.5, 15.25, 2.8)]),
    "geteilt": ([ring(rund(2.5, 3.75, 17.5, 16.25, 2)), strich((10, 4), (10, 16))], [pixel(13.8, 7.6, 2.6)]),
    "neu-laden": ([strich(*bogen(10, 10.2, 6.3, -20, -318)), strich((16.6, 3.6), (16.2, 7.9), (11.9, 7.5))],
                  [pixel(10, 10.4, 2.8)]),
    "sortieren": ([strich((3.25, 4.75), (16.75, 4.75)), strich((3.25, 10), (12.75, 10)), strich((3.25, 15.25), (7.5, 15.25))],
                  [pixel(12, 15.25)]),
    "teilen": ([strich((4, 10.5), (4, 14.7), *bogen(6, 14.7, 2, 180, 90), (14, 16.7), *bogen(14, 14.7, 2, 90, 0), (16, 10.5)),
                strich((6.2, 6.5), (10, 2.7), (13.8, 6.5))], [pixel(10, 9.4, 3.2)]),
    "tags": ([ring(weich([(10.2, 2.9), (17.1, 2.9), (17.1, 9.8), (9.9, 17), (3, 10.1)], 1.1))], [pixel(13.4, 6.6, 2.7)]),
    "aktion": ([punkt(4.1, 10, 1.55), punkt(10, 10, 1.55)], [pixel(15.9, 10)]),
    "neuer-ordner": ([ring(ORDNER)], [plus(10, 11.2, 5)]),
    "papierkorb": ([strich((3.25, 6), (16.75, 6)),
                    strich((4.8, 6.2), (5.6, 15.1), *bogen(7.4, 15, 1.8, 175, 90), (12.6, 16.8), *bogen(12.6, 15, 1.8, 90, 5), (15.2, 6.2))],
                   [pixel(10, 3, 2.8)]),
    "informationen": ([ring(punkt(10, 10, 7)), strich((10, 10), (10, 13.7), s=1.7)], [pixel(10, 6.7, 2.4)]),
    "uebersicht": ([ring(Polygon(kurve((1.9, 10), (5.6, 3.1), (14.4, 3.1), (18.1, 10)) + kurve((18.1, 10), (14.4, 16.9), (5.6, 16.9), (1.9, 10))))],
                   [pixel(10, 10, 4)]),
    "pfad": ([strich((4.1, 8.4), (4.1, 13.7), *bogen(5.9, 13.7, 1.8, 180, 90), (8.4, 15.5)), strich((4.1, 10), (8.4, 10)), strich((8.4, 4.6), (16.75, 4.6)), strich((11.8, 10), (16.75, 10)), strich((11.8, 15.5), (16.75, 15.5))],
             [pixel(4.1, 4.6)]),
    "auswerfen": ([ring(weich([(10, 3), (17.2, 11.4), (2.8, 11.4)], .8)), strich((3.9, 15.5), (11.6, 15.5))], [pixel(15, 15.5)]),
    "server": ([ring(rund(2.75, 3.25, 17.25, 8.9, 1.7)), ring(rund(2.75, 11.1, 17.25, 16.75, 1.7)), punkt(6, 13.9, 1)],
               [pixel(6, 6.1, 2.3)]),
    "brieftaube": ([ring(TAUBE), strich(*kurve((6.6, 11.3), (7.6, 13.4), (10.6, 13), (11.6, 9.9)), s=1.4)],
                   [pixel(18.1, 6.8, 2.9)]),
    "menue": ([strich((3.25, 4.75), (16.75, 4.75)), strich((3.25, 10), (16.75, 10)), strich((3.25, 15.25), (12, 15.25))], [pixel(15.8, 15.25, 2.8)]),
    "winkel": ([strich((1.8, 3.4), (5, 6.6), (8.2, 3.4), s=1.6)], []),   # der kleine Winkel neben Knoepfen mit Menue
}


def pfad(f):
    f = f.simplify(0.012)
    teile = list(f.geoms) if hasattr(f, "geoms") else [f]
    d = ""
    for t in teile:
        for r in [t.exterior, *t.interiors]:
            d += "M" + "L".join("%g %g" % (round(x, 2), round(y, 2)) for x, y in list(r.coords)[:-1]) + "z"
    return d


if __name__ == "__main__":
    for name, (figur, px) in SYMBOLE.items():
        g = 10 if name == "winkel" else 20
        t = '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (g, g, g, g)
        t += '<path fill="#2e3436" fill-rule="evenodd" d="%s"/>' % pfad(unary_union(figur))
        if px:
            t += '<path class="success" fill="#33d17a" d="%s"/>' % pfad(unary_union(px))
        with open(os.path.join(HIER, "boskoop-leiste-%s-symbolic.svg" % name), "w") as f:
            f.write(t + "</svg>\n")
    print(len(SYMBOLE), "Symbole")
