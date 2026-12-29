#!/usr/bin/env python3
"""Baut fensterbrett/symbole.py (Strichsymbole) und fensterbrett/weltkarte.py (Punktraster der Landflächen).

  python3 -I symbole-bauen.py ORDNER_MIT_LUCIDE_SVG ne_110m_land.geojson

Symbole: Lucide (ISC), npm-Paket lucide-static. Karte: Natural Earth 1:110m (gemeinfrei).
Alles wird hier zu fertigen Strichen (M/L/C/Z, absolut) umgerechnet, damit das Programm selbst keinen SVG-Leser braucht.
"""
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

NAMEN = """clock calendar calendar-days calendar-check calculator ruler sticky-note notebook-pen timer hourglass sun
sunrise sunset moon moon-star cloud cloud-sun wind droplets thermometer umbrella leaf flower-2 gauge cpu memory-stick
hard-drive fan wifi wifi-off bluetooth battery battery-charging zap laptop keyboard mouse headphones gamepad-2 smartphone
tablet music play pause skip-forward skip-back volume-2 volume-x image images folder file rocket search globe map-pin
plane newspaper quote history tree-deciduous apple dices eye check circle-check plus minus x settings-2 trash-2
refresh-cw list-checks layout-grid heart star flame glass-water footprints dumbbell brush pencil smile arrow-up arrow-down
arrow-left-right arrow-up-down chevron-right chevron-down chevron-left info bell-off bell sparkles puzzle coins
trending-up trending-down activity snowflake waves coffee target rotate-ccw external-link video gift cake sun-moon
palette book-open undo-2 square-pen delete divide lock power""".split()


def bogen(x1, y1, rx, ry, phi, gross, sweep, x2, y2):
    """SVG-Bogen -> Bezierkurven (W3C, Anhang B.2.4)"""
    if rx == 0 or ry == 0:
        return [("L", x2, y2)]
    phi = math.radians(phi)
    c, s = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x, y = c * dx + s * dy, -s * dx + c * dy
    rx, ry = abs(rx), abs(ry)
    lam = x * x / rx ** 2 + y * y / ry ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    z = max(0, rx ** 2 * ry ** 2 - rx ** 2 * y * y - ry ** 2 * x * x)
    n = rx ** 2 * y * y + ry ** 2 * x * x
    k = (math.sqrt(z / n) if n else 0) * (-1 if gross == sweep else 1)
    cx, cy = k * rx * y / ry, -k * ry * x / rx
    mx, my = c * cx - s * cy + (x1 + x2) / 2, s * cx + c * cy + (y1 + y2) / 2
    a1 = math.atan2((y - cy) / ry, (x - cx) / rx)
    a2 = math.atan2((-y - cy) / ry, (-x - cx) / rx)
    d = a2 - a1
    if sweep and d < 0:
        d += 2 * math.pi
    if not sweep and d > 0:
        d -= 2 * math.pi
    teile = max(1, math.ceil(abs(d) / (math.pi / 2) - 1e-6))
    e = d / teile
    t = 4 / 3 * math.tan(e / 4)
    aus = []

    def p(px, py):
        return c * px * rx - s * py * ry + mx, s * px * rx + c * py * ry + my
    for i in range(teile):
        a, b = a1 + i * e, a1 + (i + 1) * e
        q1 = p(math.cos(a) - t * math.sin(a), math.sin(a) + t * math.cos(a))
        q2 = p(math.cos(b) + t * math.sin(b), math.sin(b) - t * math.cos(b))
        q3 = p(math.cos(b), math.sin(b))
        aus.append(("C", *q1, *q2, *q3))
    return aus


ANZ = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}
ZAHL = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def pfad(d):
    i, aus, x, y, sx, sy, letzte, bef = 0, [], 0, 0, 0, 0, None, None
    while i < len(d):
        ch = d[i]
        if ch in " ,\n\t":
            i += 1
            continue
        if ch.isalpha():
            bef, i = ch, i + 1
        elif bef in "Mm":
            bef = "L" if bef == "M" else "l"
        g, w = bef.upper(), []
        for k in range(ANZ[g]):
            while d[i] in " ,\n\t":
                i += 1
            if g == "A" and k in (3, 4):          # Schalter duerfen ohne Abstand stehen
                w.append(int(d[i]))
                i += 1
                continue
            m = ZAHL.match(d, i)
            w.append(float(m.group()))
            i = m.end()
        rel = bef.islower()
        ox, oy = (x, y) if rel else (0, 0)
        if g == "Z":
            aus.append(("Z",))
            x, y = sx, sy
        elif g in "ML":
            x, y = w[0] + ox, w[1] + oy
            if g == "M":
                sx, sy = x, y
            aus.append((g, x, y))
        elif g == "H":
            x = w[0] + ox
            aus.append(("L", x, y))
        elif g == "V":
            y = w[0] + oy
            aus.append(("L", x, y))
        elif g in "CS":
            if g == "S":
                r = letzte if aus and aus[-1][0] == "C" and letzte else (x, y)
                w = [2 * x - r[0] - ox, 2 * y - r[1] - oy] + w
            p = [w[k] + (ox if k % 2 == 0 else oy) for k in range(6)]
            aus.append(("C", *p))
            letzte, x, y = (p[2], p[3]), p[4], p[5]
        elif g in "QT":
            if g == "T":
                q = (2 * x - letzte[0], 2 * y - letzte[1]) if letzte else (x, y)
                ex, ey = w[0] + ox, w[1] + oy
            else:
                q, ex, ey = (w[0] + ox, w[1] + oy), w[2] + ox, w[3] + oy
            aus.append(("C", x + 2 / 3 * (q[0] - x), y + 2 / 3 * (q[1] - y), ex + 2 / 3 * (q[0] - ex),
                        ey + 2 / 3 * (q[1] - ey), ex, ey))
            letzte, x, y = q, ex, ey
        elif g == "A":
            ex, ey = w[5] + ox, w[6] + oy
            aus += bogen(x, y, w[0], w[1], w[2], w[3], w[4], ex, ey)
            x, y = ex, ey
        if g not in "CSQT":
            letzte = None
    return aus


def element(e):
    t, f = e.tag.split("}")[-1], lambda k, v=0: float(e.get(k, v))
    if t == "path":
        return pfad(e.get("d"))
    if t == "circle" or t == "ellipse":
        cx, cy, rx, ry = f("cx"), f("cy"), f("r", e.get("rx", 0)), f("r", e.get("ry", 0))
        return [("M", cx + rx, cy)] + bogen(cx + rx, cy, rx, ry, 0, 0, 1, cx - rx, cy) \
            + bogen(cx - rx, cy, rx, ry, 0, 0, 1, cx + rx, cy) + [("Z",)]
    if t == "rect":
        x, y, b, h = f("x"), f("y"), f("width"), f("height")
        r = f("rx", e.get("ry", 0))
        if not r:
            return pfad("M%g %gh%gv%gh%gz" % (x, y, b, h, -b))
        return pfad("M{} {}h{}a{r} {r} 0 0 1 {r} {r}v{}a{r} {r} 0 0 1 -{r} {r}h{}a{r} {r} 0 0 1 -{r} -{r}v{}a{r} {r} 0 0 1 {r} -{r}z"
                    .format(x + r, y, b - 2 * r, h - 2 * r, -(b - 2 * r), -(h - 2 * r), r=r))
    if t == "line":
        return [("M", f("x1"), f("y1")), ("L", f("x2"), f("y2"))]
    if t in ("polyline", "polygon"):
        z = [float(v) for v in ZAHL.findall(e.get("points"))]
        return [("L" if i else "M", z[i], z[i + 1]) for i in range(0, len(z), 2)] + ([("Z",)] if t == "polygon" else [])
    return []


def karte(datei, spalten=144, oben=84, unten=-57):
    schritt = 360 / spalten
    polygone = []
    for f in json.load(open(datei))["features"]:
        g = f["geometry"]
        for p in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            polygone.append(p)

    def drin(x, y):
        an = False
        for p in polygone:
            for ring in p:
                j = len(ring) - 1
                for i in range(len(ring)):
                    (xi, yi), (xj, yj) = ring[i][:2], ring[j][:2]
                    if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                        an = not an
                    j = i
        return an
    zeilen = []
    n = int((oben - unten) / schritt)
    for z in range(n):
        w = 0
        for s in range(spalten):
            # Punkt zaehlt als Land, wenn die Mitte oder die Mehrheit der Ecken Land ist
            lon, lat = -180 + (s + .5) * schritt, oben - (z + .5) * schritt
            w = w << 1 | drin(lon, lat)
        zeilen.append("%0*x" % (spalten // 4, w))
    return zeilen


def main():
    ordner, land = sys.argv[1:3]
    ziel = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fensterbrett")
    with open(os.path.join(ziel, "symbole.py"), "w", encoding="utf-8") as f:
        f.write('"""Strichsymbole, 24 x 24. Gebaut von quelle/symbole-bauen.py aus Lucide (ISC License,\n'
                'Copyright (c) Lucide Icons and Contributors, https://lucide.dev). Nicht von Hand ändern."""\n\nSYMBOLE = {\n')
        for n in sorted(NAMEN):
            zuege = []
            for e in ET.parse(os.path.join(ordner, n + ".svg")).getroot():
                zuege += element(e)
            text = " ".join(z[0] + ",".join(("%.2f" % v).rstrip("0").rstrip(".") for v in z[1:]) for z in zuege)
            f.write('    "%s": "%s",\n' % (n, text))
        f.write("}\n")
    with open(os.path.join(ziel, "weltkarte.py"), "w", encoding="utf-8") as f:
        f.write('"""Landflächen als Punktraster: je Zeile 144 Bits (2,5 Grad), von 84 Grad Nord bis 57 Grad Süd.\n'
                'Gebaut von quelle/symbole-bauen.py aus Natural Earth 1:110m (gemeinfrei). Nicht von Hand ändern."""\n\n'
                "SPALTEN, OBEN, SCHRITT = 144, 84, 2.5\nZEILEN = [\n")
        for z in karte(land):
            f.write('    "%s",\n' % z)
        f.write("]\n")


main()
