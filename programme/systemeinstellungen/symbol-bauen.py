# Baut die Pixel-Zahnrad-Symbole (5 Entwuerfe vom 10.12.2026; gewaehlt: 2-doppelt = boskoop-einstellungen.svg).
#   python3 symbol-bauen.py ZIELORDNER
import math, sys, os
OUT = sys.argv[1]
def squircle(defs_bg):
    return defs_bg
def gear_mask(n, R_out, R_in, zaehne, duty, loch, ring=None):
    """Liefert Funktion (x,y)-> Ebene: 0 leer, 1 Zahnrad, 2 Loch-Rand"""
    def f(px, py):
        x, y = px, py
        r = math.hypot(x, y); t = math.atan2(y, x)
        ph = ((t + math.pi / 2) / (2 * math.pi) * zaehne + 0.5) % 1.0
        # weiche Zahnflanken
        rr = R_out if abs(ph - 0.5) < duty / 2 else R_in
        if r <= rr and r >= loch:
            return 1
        return 0
    return f
def bild(name, n, bg_oben, bg_unten, ebenen, extra=None, gloss=True):
    """ebenen: Liste (maskfunc, farbe_hell, farbe_dunkel) von unten nach oben, Koordinaten -1..1"""
    S = 456 / n
    rects = []
    for j in range(n):
        for i in range(n):
            x = (i + 0.5) / n * 2 - 1; y = (j + 0.5) / n * 2 - 1
            farbe = None
            for m, hell, dunkel, mitte in ebenen:
                v = m(x, y)
                if v:
                    # Licht von oben links
                    farbe = hell if y < -0.5 else (dunkel if y > 0.5 else mitte)
            if extra:
                e = extra(x, y, i, j)
                if e: farbe = e
            if farbe is None:
                t = j / (n - 1)
                a = [int(bg_oben[k:k+2], 16) for k in (1, 3, 5)]; b = [int(bg_unten[k:k+2], 16) for k in (1, 3, 5)]
                farbe = "#%02x%02x%02x" % tuple(round(a[k] + (b[k] - a[k]) * t) for k in range(3))
            rects.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s"/>' % (28 + i * S, 28 + j * S, S + .6, S + .6, farbe))
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><defs>',
           '<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="6" stdDeviation="7" flood-color="#000" flood-opacity=".3"/></filter>',
           '<linearGradient id="gl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".12"/></linearGradient>',
           '<clipPath id="sq"><rect x="28" y="28" width="456" height="456" rx="104"/></clipPath></defs>',
           '<rect x="28" y="34" width="456" height="456" rx="104" fill="#000" opacity=".25" filter="url(#sh)"/>',
           '<g clip-path="url(#sq)" shape-rendering="crispEdges">'] + rects + ['</g>']
    if gloss:
        svg.append('<rect x="28" y="28" width="456" height="456" rx="104" fill="url(#gl)"/>')
    svg.append('<rect x="28.5" y="28.5" width="455" height="455" rx="103.5" fill="none" stroke="#000" stroke-opacity=".18"/></svg>')
    open(os.path.join(OUT, name + ".svg"), "w").write("".join(svg))

ring = lambda a, b: (lambda x, y: a <= math.hypot(x, y) <= b)
# 1 Klassisch: dunkelgrau, silbernes Zahnrad, 16 Pixel
bild("1-klassisch", 18, "#4a4a4f", "#3a3a3e",
     [(gear_mask(18, .84, .64, 8, .5, .24), "#ececf0", "#9c9ca2", "#c9c9ce")])
# 2 Doppelt wie das Original: aeusserer Zahnring + inneres Zahnrad, 24 Pixel
def doppel(x, y):
    r = math.hypot(x, y)
    return gear_mask(24, .86, .72, 12, .5, .60)(x, y) or gear_mask(24, .46, .34, 8, .5, .14)(x, y)
bild("2-doppelt", 24, "#55555a", "#404045",
     [(doppel, "#f4f4f6", "#86868c", "#c0c0c6"),
      (ring(.60, .64), "#6a6a70", "#6a6a70", "#6a6a70")])
# 3 Hell (Big Sur-Stil): heller Grund, dunkleres Zahnrad
bild("3-hell", 20, "#f0f0f2", "#d8d8dc",
     [(lambda x, y: gear_mask(20, .84, .66, 10, .5, .50)(x, y) or gear_mask(20, .40, .28, 6, .55, .12)(x, y),
       "#9a9aa0", "#4c4c52", "#6e6e74")])
# 4 boskoop-Farben: Zahnrad silbern, Mitte in Rost/Gold/Orange
def kern(x, y, i, j):
    r = math.hypot(x, y)
    if r < .14: return "#3a3a3e"
    if r < .36:
        return "#f4bd45" if y < -0.08 else ("#dc7a2f" if y < 0.12 else "#b5482a")
    return None
bild("4-boskoop", 18, "#4a4a4f", "#3a3a3e",
     [(gear_mask(18, .84, .64, 8, .5, .36), "#ececf0", "#9c9ca2", "#c9c9ce"),
      (ring(.36, .44), "#6a6a70", "#6a6a70", "#6a6a70")], extra=kern)
# 5 Mit Sonnenbrille (passend zum Finder)
def brille(x, y, i, j):
    n = 18
    # Glaeser: Zeilen 7-9, Spalten 4-8 und 10-14 (bei 18er Raster), Steg Zeile 7 Spalte 9
    if j in (7, 8) and (4 <= i <= 8 or 10 <= i <= 14): return "#111114"
    if j == 9 and (5 <= i <= 7 or 11 <= i <= 13): return "#111114"
    if j == 7 and i == 9: return "#111114"
    if j == 7 and i in (5, 11): return "#5a5a60"
    return None
bild("5-sonnenbrille", 18, "#4a4a4f", "#3a3a3e",
     [(gear_mask(18, .84, .64, 8, .5, .0), "#ececf0", "#9c9ca2", "#c9c9ce")], extra=brille)
