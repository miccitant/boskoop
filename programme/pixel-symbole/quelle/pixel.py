# boskoop Pixel-Symbole: ein 16er-Raster auf der Mac-artigen Kachel (wie das Finder-Symbol).
# Jedes Symbol ist EIN SVG fuer alle Groessen, damit nichts zwischen Varianten springt.
import math

N = 16
X0, W = 28.0, 456.0
U = W / N  # 28.5 px pro Pixel


class Bild:
    def __init__(s):
        s.p = {}

    def set(s, x, y, c):
        if c is None:
            s.p.pop((x, y), None)
        elif 0 <= x < N and 0 <= y < N:
            s.p[(x, y)] = c

    def rect(s, x, y, w, h, c):
        for i in range(x, x + w):
            for j in range(y, y + h):
                s.set(i, j, c)

    def kreis(s, cx, cy, r, c, innen=None):
        for i in range(N):
            for j in range(N):
                d = math.hypot(i + .5 - cx, j + .5 - cy)
                if d <= r and (innen is None or d > innen):
                    s.set(i, j, c)

    def ascii(s, rows, pal, ox=0, oy=0):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in pal:
                    s.set(ox + i, oy + j, pal[ch])


def grad(id, c1, c2):
    return (f'<linearGradient id="{id}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>')


def pixel_svg(b, dx=0.0, dy=0.0, schatten=True):
    o = []
    for (x, y), c in sorted(b.p.items()):
        o.append(f'<rect x="{X0 + (x + dx) * U:.2f}" y="{X0 + (y + dy) * U:.2f}" '
                 f'width="{U + .6:.2f}" height="{U + .6:.2f}" fill="{c}"/>')
    f = ' filter="url(#ps)"' if schatten else ''
    return f'<g shape-rendering="crispEdges"{f}>' + ''.join(o) + '</g>'


KOPF = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><defs>'
        '<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="6" stdDeviation="7" flood-color="#000" flood-opacity=".3"/></filter>'
        '<filter id="ps" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="5" stdDeviation="0" flood-color="#000" flood-opacity=".18"/></filter>'
        '<linearGradient id="gl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".12"/></linearGradient>'
        '<clipPath id="sq"><rect x="28" y="28" width="456" height="456" rx="104"/></clipPath>')


def kachel(bild, oben, unten, dx=0.0, dy=0.0, schatten=True, voll=None):
    """Symbol auf abgerundeter Kachel. voll: Bild, das randlos in die Kachel geht (wie Finder)."""
    s = KOPF + grad('bg', oben, unten) + '</defs>'
    s += '<rect x="28" y="34" width="456" height="456" rx="104" fill="#000" opacity=".25" filter="url(#sh)"/>'
    s += '<rect x="28" y="28" width="456" height="456" rx="104" fill="url(#bg)"/>'
    s += '<g clip-path="url(#sq)">'
    if voll is not None:
        s += pixel_svg(voll, schatten=False)
    s += pixel_svg(bild, dx, dy, schatten)
    s += '<rect x="28" y="28" width="456" height="456" fill="url(#gl)"/></g>'
    s += '<rect x="29" y="29" width="454" height="454" rx="103" fill="none" stroke="#fff" stroke-opacity=".2" stroke-width="2"/></svg>'
    return s


def frei(bild, dx=0.0, dy=0.0):
    """Symbol ohne Kachel (Ordner, Papierkorb) wie am Mac."""
    return (KOPF + '</defs>' + pixel_svg(bild, dx, dy, True) + '</svg>')
