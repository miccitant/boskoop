# boskoop Pixel-Symbole in der Sprache von Heidi Trimmels Pixel-Apfel ("Heidi pur").
# Regeln: wenige ungleiche Bloecke, nichts symmetrisch, kleine Teile schweben wie der Stiel des Apfels,
# nur flache Farben (kein Verlauf, kein Schatten, kein Glanz), keine Raute, kein Rahmen.
# Einheit: 4 von 512 (128er-Feld). Die Kachel ist ruhig und rund, das Motiv ist frei.

# Heidis Apfel (nach dem Button), Rechtecke in Viertelblock-Einheiten, 49 x 54
APFEL = [(16, 0, 20, 5), (21, 6, 25, 10), (30, 1, 45, 11), (25, 11, 36, 21), (6, 16, 19, 21), (36, 17, 44, 22),
         (0, 21, 44, 34), (44, 21, 49, 35), (6, 34, 44, 48), (10, 48, 25, 53), (31, 48, 40, 54), (40, 48, 44, 50),
         (25, 48, 31, 49)]

ROST, ORANGE, GOLD, CREME, DUNKEL = '#a8352a', '#dc7a2f', '#f4bd45', '#fff4dc', '#241519'
VIOLETT, BLAU, HIMMEL, PETROL, MINZE, TANNE = '#4c259c', '#2357b6', '#4a96e0', '#1c6a66', '#2f9a86', '#2c7748'
BEERE, NACHT, SCHIEFER, GRAU, STEIN, SAND, BRAUN = '#a82a55', '#232a52', '#44506a', '#6b6770', '#9a96a3', '#d9c7a3', '#8a5630'
Q = 4


def apfel(ox, oy, k=1.0, farbe=CREME):
    return [(ox + a * k, oy + b * k, ox + c * k, oy + d * k, farbe) for a, b, c, d in APFEL]


def _z(v):
    v = round(v * Q, 2)
    return str(int(v)) if v == int(v) else str(v)


def _pfade(teile):
    o, farbe, d = [], None, ''
    for a, b, c, e, f in list(teile) + [(0, 0, 0, 0, None)]:
        if f != farbe:
            if d:
                o.append(f'<path d="{d}" fill="{farbe}"/>')
            farbe, d = f, ''
        d += f'M{_z(a)} {_z(b)}H{_z(c)}V{_z(e)}H{_z(a)}Z'
    return ''.join(o)


KOPF = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
FORM = '<rect x="28" y="28" width="456" height="456" rx="104"'


def kachel(farbe, teile, voll=()):
    """Motiv auf ruhiger runder Kachel. voll: Bloecke, die bis an den Kachelrand gehen (werden rund beschnitten)."""
    s = KOPF + FORM + f' fill="{farbe}"/>'
    if voll:
        s += f'<clipPath id="k">{FORM}/></clipPath><g clip-path="url(#k)">{_pfade(voll)}</g>'
    return s + _pfade(teile) + '</svg>'


def frei(teile):
    """Motiv ohne Kachel (Ordner, Papierkorb, Computer), wie am Mac."""
    return KOPF + _pfade(teile) + '</svg>'
