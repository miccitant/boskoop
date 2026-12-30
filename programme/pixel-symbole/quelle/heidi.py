# boskoop Pixel-Symbole in der Sprache von Heidi Trimmels Pixel-Apfel ("Heidi pur").
# Die Regeln sind am Apfel gemessen (10 x 11 Module, 13 Bloecke):
#   1. Ein Modul: jede Stufe, jede Kerbe, jedes lose Teil ist ein Modul gross. Nichts ist kleiner.
#   2. Keine lange Gerade: beim Apfel misst die laengste Kante 3 Module. Bei Gegenstaenden mit geraden
#      Kanten (Brief, Ordner, Blatt) gilt das weicher, sonst erkennt man sie nicht mehr.
#   3. Eine Masse: fast alles haengt zusammen, lose sind hoechstens zwei, drei Module (wie der Stiel).
#   4. Kerben statt Linien: innen wird nichts gezeichnet, Einzelheiten sind Luecken in der Masse.
#   5. Schief mit System: links und rechts weichen um ein Modul voneinander ab.
#   6. Eine Farbe fuer die Figur, hoechstens ein Akzent, auf ruhiger runder Kachel. Keine Raute.
#   7. Von Hand: jede Kante sitzt bis zu einem Achtel Modul daneben (fest ausgewuerfelt, nicht zufaellig).
#   8. Heidis Hand: aus der Naehe sind die Ecken rund, die Kanten kippen und zittern leicht. Gemessen am Foto
#      des Buttons (siehe hand.py).
# Ein Motiv ist ein Zeichenbild: '#' ist die Figur, andere Zeichen sind Akzente, '.' ist leer.
import hashlib
import json
import os

from hand import von_hand, weich

HAND = 1  # wie stark Heidis Hand zu sehen ist: 1 = wie am Button gemessen, 0 = mit dem Lineal
M = 8  # ein Modul in Einheiten; 1 Einheit = 4 von 512 (128er-Feld), die Kachel reicht von 7 bis 121

# Heidis Apfel (nach dem Button), Rechtecke in Viertelblock-Einheiten, 49 x 54. Sein Modul sind 5 davon.
APFEL = [(16, 0, 20, 5), (21, 6, 25, 10), (30, 1, 45, 11), (25, 11, 36, 21), (6, 16, 19, 21), (36, 17, 44, 22),
         (0, 21, 44, 34), (44, 21, 49, 35), (6, 34, 44, 48), (10, 48, 25, 53), (31, 48, 40, 54), (40, 48, 44, 50),
         (25, 48, 31, 49)]

# Der wahre Umriss desselben Apfels vom Foto des Buttons, in Modulen
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'apfel.json')) as _f:
    KONTUR = json.load(_f)

ROST, ORANGE, GOLD, CREME, DUNKEL = '#a8352a', '#dc7a2f', '#f4bd45', '#fff4dc', '#241519'
VIOLETT, BLAU, HIMMEL, PETROL, MINZE, TANNE = '#4c259c', '#2357b6', '#4a96e0', '#1c6a66', '#2f9a86', '#2c7748'
BEERE, NACHT, SCHIEFER, GRAU, STEIN, SAND, BRAUN = '#a82a55', '#232a52', '#44506a', '#6b6770', '#9a96a3', '#d9c7a3', '#8a5630'

KOPF = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
FORM = '<rect x="28" y="28" width="456" height="456" rx="104"'


def _z(v):
    v = round(v * 4, 2)
    return str(int(v)) if v == int(v) else str(v)


def apfel(ox, oy, farbe=CREME, k=M / 5):
    """Heidis Apfel im Original, ein Pfad. k = 8/5 bringt sein Modul auf das Modul aller Symbole."""
    if HAND:
        d = ''.join(weich([(ox + (a + 4.9) * 5 * k, oy + (b + 5.4) * 5 * k) for a, b in z]) for z in KONTUR)
        return f'<path d="{d}" fill="{farbe}"/>'
    d = ''.join(f'M{_z(ox + a * k)} {_z(oy + b * k)}H{_z(ox + c * k)}V{_z(oy + e * k)}H{_z(ox + a * k)}Z'
                for a, b, c, e in APFEL)
    return f'<path d="{d}" fill="{farbe}"/>'


def _umrisse(zellen):
    """Randzuege einer Zellmenge (Inneres rechts). Zellen, die sich nur ueber Eck beruehren, bleiben getrennt."""
    kanten = {}
    for (x, y) in zellen:
        if (x, y - 1) not in zellen: kanten.setdefault((x, y), []).append(((x, y), (x + 1, y)))
        if (x + 1, y) not in zellen: kanten.setdefault((x + 1, y), []).append(((x + 1, y), (x + 1, y + 1)))
        if (x, y + 1) not in zellen: kanten.setdefault((x + 1, y + 1), []).append(((x + 1, y + 1), (x, y + 1)))
        if (x - 1, y) not in zellen: kanten.setdefault((x, y + 1), []).append(((x, y + 1), (x, y)))
    zuege = []
    while kanten:
        start = min(kanten)
        e = kanten[start].pop()
        if not kanten[start]: del kanten[start]
        zug = [e]
        while e[1] != zug[0][0]:
            p = e[1]; dx, dy = e[1][0] - e[0][0], e[1][1] - e[0][1]
            kand = kanten[p]
            n = next((k for k in kand if (k[1][0] - p[0], k[1][1] - p[1]) == (-dy, dx)), None) or kand[0]
            kand.remove(n)
            if not kand: del kanten[p]
            zug.append(n); e = n
        zuege.append(zug)
    return zuege


def _laeufe(zug):
    l = []
    for a, b in zug:
        d = (b[0] - a[0], b[1] - a[1])
        if l and l[-1][0] == d:
            l[-1][2] = b
        else:
            l.append([d, a, b])
    if len(l) > 1 and l[0][0] == l[-1][0]:
        l[0][1] = l[-1][1]; l.pop()
    return l


def _pfad(zellen, saat, ox, oy):
    """Zellmenge -> Pfad. Jede gerade Kante wird als Ganzes um -1, 0 oder +1 Einheit versetzt (Regel 7)."""
    d = ''
    for zi, zug in enumerate(sorted(_umrisse(zellen), key=lambda z: min(z))):
        l = _laeufe(zug)
        pos = []
        for i, (r, a, b) in enumerate(l):
            h = hashlib.md5(f'{saat}/{zi}/{i}'.encode()).digest()[0]
            delta = (-1, 0, 0, 1, 0, 1, -1, 0)[h % 8]
            pos.append(('y', oy + a[1] * M - delta * r[0]) if r[0] else ('x', ox + a[0] * M + delta * r[1]))
        pts = []
        for i in range(len(l)):
            a, b = pos[i], pos[(i + 1) % len(l)]
            pts.append((a[1] if a[0] == 'x' else b[1], a[1] if a[0] == 'y' else b[1]))
        if HAND:
            d += weich(von_hand(pts, M, saat, HAND))
            continue
        d += 'M' + 'L'.join(f'{x * 4} {y * 4}' for x, y in pts) + 'Z'
    return d


def _zellen(bild, zeichen):
    return {(x, y) for y, row in enumerate(bild) for x, ch in enumerate(row) if ch in zeichen}


def figur(name, bild, farben, ox, oy):
    """Zeichenbild -> Pfade. farben: Zeichen -> Farbe, das erste Zeichen ist die Figur, die anderen Akzente.
    Ein Akzent, der ganz in der Figur liegt, wird auf die Figur gemalt (so bleibt kein Spalt)."""
    alle = _zellen(bild, ''.join(farben))
    s = ''
    for i, (z, f) in enumerate(farben.items()):
        zl = _zellen(bild, z)
        if i == 0:
            zl |= {(x, y) for (x, y) in alle - zl
                   if all(p in alle for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))}
        if zl:
            s += f'<path fill-rule="evenodd" d="{_pfad(zl, name + "/" + z, ox, oy)}" fill="{f}"/>'
    return s


def mitte(bild, zeichen, dx=0, dy=0):
    """Ursprung, mit dem das Bild mittig im Feld sitzt."""
    z = _zellen(bild, zeichen)
    return (round(64 - (min(x for x, _ in z) + max(x for x, _ in z) + 1) * M / 2) + dx,
            round(64 - (min(y for _, y in z) + max(y for _, y in z) + 1) * M / 2) + dy)


def symbol(name, kachel, bild, farben, rechts=None, band=None, dx=0, dy=0, davor='', dahinter=''):
    """Ein Motiv mittig auf runder Kachel. kachel=None: ohne Kachel (Ordner, Papierkorb, Computer).
    rechts: zweite Farbe fuer die rechte Kachelhaelfte. band: (Farbe, Hoehe) fuer einen Streifen oben."""
    s = KOPF
    if kachel:
        s += FORM + f' fill="{kachel}"/>'
        if rechts or band:
            s += f'<clipPath id="k">{FORM}/></clipPath>'
        if rechts:
            s += f'<rect x="256" width="256" height="512" fill="{rechts}" clip-path="url(#k)"/>'
        if band:
            s += f'<rect width="512" height="{band[1] * 4}" fill="{band[0]}" clip-path="url(#k)"/>'
    ox, oy = mitte(bild, ''.join(farben), dx, dy)
    return s + dahinter + figur(name, bild, farben, ox, oy) + davor + '</svg>'


def messen(bild, zeichen):
    """Misst wie am Apfel: laengste gerade Kante (Module), Teile, Anteil der groessten Masse in Prozent."""
    zellen = _zellen(bild, zeichen)
    laengste = max(abs(b[0] - a[0]) + abs(b[1] - a[1]) for zug in _umrisse(zellen) for _, a, b in _laeufe(zug))
    rest, teile = set(zellen), []
    while rest:
        st = [rest.pop()]; n = 0
        while st:
            x, y = st.pop(); n += 1
            for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if p in rest: rest.remove(p); st.append(p)
        teile.append(n)
    return dict(laengste=laengste, teile=len(teile), masse=round(max(teile) / len(zellen) * 100),
                breit=max(x for x, _ in zellen) - min(x for x, _ in zellen) + 1,
                hoch=max(y for _, y in zellen) - min(y for _, y in zellen) + 1)
