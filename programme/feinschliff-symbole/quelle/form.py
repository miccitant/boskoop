"""Werkzeug fuer die Feinschliff-Symbole: Kachel, Formen, Verlaeufe, Farben. Nur Python, keine Zusatzpakete
(Ziffern des Kalenders liegen als Umrisse in ziffern.json, siehe LIESMICH.md)."""
import json, math, os, re

HIER = os.path.dirname(os.path.abspath(__file__))
P = 44                      # das eine Pixel, das jedes Symbol behaelt

# Kachelfarben: oben, unten
GRUEN, ROT, BLAU = ('#84e87c', '#43bd4c'), ('#f9707c', '#e62c3c'), ('#74bdf5', '#2f68ec')
WEISS, SCHWARZ, GRAU = ('#ffffff', '#ececef'), ('#3a3a3d', '#0b0b0c'), ('#b4b4bb', '#74747d')
ORANGE, KORALLE, PINK = ('#ffb340', '#ff8412'), ('#ff9d6e', '#f0532d'), ('#ff94c0', '#ee4287')
VIOLETT, INDIGO, NACHT = ('#ba93f9', '#7a3fe4'), ('#8794fa', '#4440da'), ('#666da6', '#262a54')
TUERKIS, HIMMEL, MINT = ('#6fe0d6', '#16a7b0'), ('#93dcff', '#33a3f3'), ('#8fe6c4', '#2bb08b')
SCHIEFER, BRAUN, TANNE = ('#98a3b8', '#546078'), ('#e6b27c', '#b87840'), ('#63d692', '#1f9d5a')
# Farben des Pixels
PGELB, PROT, PBLAU, PGRUEN, PORANGE = '#ffd426', '#f0353f', '#1f7cf5', '#3ddc5b', '#ff8412'
TINTE, HELLGRAU = '#1d1d1f', '#d5d5db'


def r(v):
    return ('%.1f' % v).rstrip('0').rstrip('.')


def eck(x, y, w, h, R):
    """Rechteck, dessen Ecken weich in die Geraden laufen"""
    p, c = 1.5 * R, .281 * R
    X, Y = x + w, y + h
    return ('M%s %sH%sC%s %s %s %s %s %sV%sC%s %s %s %s %s %sH%sC%s %s %s %s %s %sV%sC%s %s %s %s %s %sZ' % tuple(map(r, (
        x + p, y, X - p, X - c, y, X, y + c, X, y + p, Y - p, X, Y - c, X - c, Y, X - p, Y, x + p, x + c, Y, x, Y - c,
        x, Y - p, y + p, x, y + c, x + c, y, x + p, y))))


KACHEL = eck(28, 28, 456, 456, 108)     # gleiche Aussenmasse wie die Pixel-Kachel


def verlauf(i, *st, quer=False, y1=0, y2=1):
    a = 'x1="0" y1="0" x2="1" y2="0"' if quer else 'x1="0" y1="%s" x2="0" y2="%s"' % (y1, y2)
    return '<linearGradient id="%s" %s>%s</linearGradient>' % (i, a, ''.join(
        '<stop offset="%s" stop-color="%s"%s/>' % (o, c.split('/')[0], ' stop-opacity="%s"' % c.split('/')[1] if '/' in c else '')
        for o, c in st))


def schatten(i, dy=10, s=11, a=.26):
    return ('<filter id="%s" x="-30%%" y="-30%%" width="160%%" height="170%%"><feDropShadow dx="0" dy="%s" '
            'stdDeviation="%s" flood-color="#1d1d1f" flood-opacity="%s"/></filter>' % (i, dy, s, a))


def _a(k):
    return ''.join(' %s="%s"' % (a.replace('_', '-'), v) for a, v in k.items())


def pfad(d, f, **k):
    return '<path d="%s" fill="%s"%s/>' % (d, f, _a(k))


def strich(d, f, w, **k):
    return ('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"%s/>'
            % (d, f, w, _a(k)))


def rund(x, y, w, h, R, f, **k):
    return '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"%s/>' % (r(x), r(y), r(w), r(h), r(R), f, _a(k))


def kreis(x, y, R, f, **k):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s"%s/>' % (r(x), r(y), r(R), f, _a(k))


def g(inhalt, **k):
    return '<g%s>%s</g>' % (_a(k), inhalt)


def pixel(x, y, f, s=P):
    """das eine scharfe Quadrat, ohne Rundung, Verlauf und Schatten"""
    return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (r(x), r(y), s, s, f)


def zahnrad(cx, cy, R, a, n, k=2.4):
    pts, N = [], n * 16
    for i in range(N):
        t = 2 * math.pi * i / N
        q = R + a * math.tanh(k * math.cos(n * t)) / math.tanh(k)
        pts.append((cx + q * math.cos(t - math.pi / 2), cy + q * math.sin(t - math.pi / 2)))
    d = 'M%s %s' % (r(pts[0][0]), r(pts[0][1]))
    for i in range(N):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % N], pts[(i + 2) % N]
        d += 'C%s %s %s %s %s %s' % tuple(map(r, (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6,
                                                p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, *p2)))
    return d + 'Z'


def windrose(cx, cy, L, l, b, hell, dunkel, nord, nord2, dreh):
    """vier lange und vier kurze Spitzen, jede mit Licht- und Schattenseite"""
    o = ''
    for lang, off in ((0, 45), (1, 0)):
        for i in range(4):
            R, bb = (L, b) if lang else (l, b * .8)
            h, d = (nord, nord2) if lang and i == 0 else (hell, dunkel)
            o += g(pfad('M0 0L%s %sL0 %sZ' % (r(-bb), r(-bb), -R), h) + pfad('M0 0L%s %sL0 %sZ' % (r(bb), r(-bb), -R), d),
                   transform='rotate(%s)' % (i * 90 + off))
    return g(o, transform='translate(%s %s) rotate(%s)' % (cx, cy, dreh))


def geflecht(x0, x1, y0, reihen, hoehe, breit, farbe, farbe2, dicke):
    """Weidenkorb: kurze schraege Ruten, jede Reihe andersherum"""
    o = ''
    for z in range(reihen):
        s = 1 if z % 2 else -1
        x, i = x0 - breit + (breit / 2 if z % 2 else 0), 0
        while x < x1 + breit:
            m = y0 + z * hoehe
            o += strich('M%s %sL%s %s' % (r(x), r(m + s * hoehe * .26), r(x + breit * .72), r(m - s * hoehe * .26)),
                        farbe if (i + z) % 2 else farbe2, dicke)
            x += breit
            i += 1
    return o


def ziffern(text, hoehe, cx, unten):
    """Tageszahl als Umriss (Inter Display Bold, SIL OFL), optisch mittig"""
    z = json.load(open(os.path.join(HIER, 'ziffern.json'), encoding='utf-8'))
    k, x, lage = hoehe / z['hoehe'], 0, []
    for c in text:
        lage.append((c, x))
        x += (z['ziffern'][c]['weite'] + z['enger']) * k
    links = lage[0][1] + z['ziffern'][text[0]]['links'] * k
    rechts = lage[-1][1] + z['ziffern'][text[-1]]['rechts'] * k
    v = cx - (links + rechts) / 2
    return ''.join(g(pfad(z['ziffern'][c]['pfad'], TINTE), transform='translate(%s %s) scale(%s -%s)' % (r(v + a), r(unten), round(k, 5), round(k, 5)))
                   for c, a in lage)


class Bild:
    """sammelt Verlaeufe und Formen eines Symbols"""

    def __init__(self, kachel=None):
        self.defs = [schatten('s'), verlauf('c', (0, '#ffffff'), (1, '#f0f0f2'))]
        self.teile, self.kachel = [], kachel
        if kachel:
            self.defs += [verlauf('t', (0, kachel[0]), (1, kachel[1])),
                          verlauf('l', (0, '#ffffff/.6'), (.25, '#ffffff/.1'), (.75, '#000000/0'), (1, '#000000/.26')),
                          '<clipPath id="k"><path d="%s"/></clipPath>' % KACHEL]

    def d(self, *x):
        self.defs += x
        return self

    def __iadd__(self, x):
        self.teile.append(x)
        return self

    def hoch(self, x):
        """Teil mit weichem Schatten"""
        self.teile.append(g(x, filter='url(#s)'))

    def svg(self):
        b = ''.join(self.teile)
        if self.kachel:
            b = pfad(KACHEL, 'url(#t)') + g(b, clip_path='url(#k)') + \
                '<path d="%s" fill="none" stroke="url(#l)" stroke-width="7" clip-path="url(#k)"/>' % KACHEL
        defs = ''.join(x for x in self.defs if re.search(r'url\(#%s\)' % re.search(r'id="([^"]+)"', x).group(1), b + ''.join(self.defs)))
        return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><defs>%s</defs>%s</svg>\n' % (defs, b)
