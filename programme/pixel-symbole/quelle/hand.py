# Heidis Hand: aus geraden Kanten werden Kanten, wie sie am echten Button sitzen.
# Gemessen am 30.12.2026 am Foto des Buttons (Median, in Modulen): Eckradius 0,19 aussen und 0,17 innen (hoechstens
# 0,41), Kanten kippen 3,2 Grad, dazu ein leichtes Zittern und einzelne Beulen bis 0,1.
# Alles ist fest ausgewuerfelt: derselbe Text ergibt immer dieselbe Form. Die Knopfpresse (Icon Maker) rechnet
# mit denselben Formeln in JavaScript; wer hier etwas aendert, muss es dort auch tun.
import math

RUND, STREU, RUND_MAX, KIPP, WELLE, BEULE = .185, .55, .42, 4.2, .011, .08
_32 = 0xffffffff


class Wuerfel:
    """Fester Zufall aus einem Text, Bit fuer Bit wie in der Knopfpresse."""

    def __init__(self, text):
        h = 1779033703 ^ len(text)
        for c in text:
            h = (h ^ ord(c)) * 3432918353 & _32
            h = (h << 13 | h >> 19) & _32
        self.h = h
        self()

    def __call__(self):
        self.h = h = self.h + 0x6D2B79F5 & _32
        t = (h ^ h >> 15) * (1 | h) & _32
        t = (t + ((t ^ t >> 7) * (61 | t) & _32) & _32) ^ t
        return ((t ^ t >> 14) & _32) / 4294967296

    def normal(self):
        a = self()
        return math.sqrt(-2 * math.log(1 - a)) * math.cos(2 * math.pi * self())


def _eins(v):
    """Eine Nachkommastelle, die Haelfte rundet auf (wie toFixed)."""
    return f'{math.floor(v * 10 + .5) / 10:.1f}'


def _grenze(v, g):
    return max(-g, min(g, v))


def von_hand(ecken, m, saat, s=1):
    """Eckpunkte eines Zugs -> Punkte fuer eine weiche Kurve. m: Modul, s: Staerke."""
    n = len(ecken)
    kanten = []
    for i, a in enumerate(ecken):
        b = ecken[(i + 1) % n]
        lang = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-6
        vor = 'true' if b[0] > a[0] or b[1] > a[1] else 'false'
        w = Wuerfel(f'{saat}/{_eins((a[0] + b[0]) / m)}/{_eins((a[1] + b[1]) / m)}{vor}')
        k = _grenze(w.normal(), 2.2) * KIPP * s / max(1, math.sqrt(lang / m)) * math.pi / 180
        u, c, q = ((b[0] - a[0]) / lang, (b[1] - a[1]) / lang), math.cos(k), math.sin(k)
        kanten.append((((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (u[0] * c - u[1] * q, u[0] * q + u[1] * c), w))

    neu = []                                        # Ecken: Schnitt jeder Kante mit der vorigen
    for i, (mk, uk, _) in enumerate(kanten):
        mv, uv, _ = kanten[i - 1]
        a, det = ecken[i], uv[0] * uk[1] - uv[1] * uk[0]
        if abs(det) >= .2:
            t = ((mk[0] - mv[0]) * uk[1] - (mk[1] - mv[1]) * uk[0]) / det
            p = (mv[0] + uv[0] * t, mv[1] + uv[1] * t)
            if math.hypot(p[0] - a[0], p[1] - a[1]) <= m * .5:
                a = p
        neu.append(a)
    laenge = [math.hypot(neu[(i + 1) % n][0] - a[0], neu[(i + 1) % n][1] - a[1]) for i, a in enumerate(neu)]

    radien = []
    for i, e in enumerate(ecken):
        w = Wuerfel(f'{saat}|{_eins(e[0] / m)}|{_eins(e[1] / m)}')
        r = min(math.exp(math.log(RUND) + _grenze(w.normal(), 1.8) * STREU), RUND_MAX) * m * s
        radien.append(min(r, .47 * laenge[i], .47 * laenge[i - 1]))

    pts = []
    for i, a in enumerate(neu):
        b, v, r, r2, lang, vlang, w = neu[(i + 1) % n], neu[i - 1], radien[i], radien[(i + 1) % n], laenge[i], laenge[i - 1], kanten[i][2]
        u = ((b[0] - a[0]) / lang, (b[1] - a[1]) / lang)
        o = ((v[0] - a[0]) / vlang, (v[1] - a[1]) / vlang)
        if r > .02 * m:                             # Bogen: Beginn, Scheitel des Viertelkreises, Ende
            h = .2929
            pts += [(a[0] + o[0] * r, a[1] + o[1] * r), (a[0] + (o[0] + u[0]) * r * h, a[1] + (o[1] + u[1]) * r * h),
                    (a[0] + u[0] * r, a[1] + u[1] * r)]
        else:
            pts.append(a)
        frei, am = lang - r - r2, WELLE * 1.15 * m * s
        anzahl = math.floor(frei / (m * .3))
        if anzahl <= 0:
            continue
        p1, p2, beule = w() * 6.28, w() * 6.28, None
        if w() < .08 * lang / m:
            wo = r + frei * (.2 + .6 * w())
            seite = -1 if w() < .5 else 1
            beule = (wo, seite * BEULE * (.5 + .5 * w()) * m * s)
        for j in range(1, anzahl + 1):
            t = r + frei * j / (anzahl + 1)
            q = am * (math.sin(t / m * 6.28 / 1.35 + p1) + .7 * math.sin(t / m * 6.28 / .62 + p2))
            if beule:
                q += beule[1] * math.exp(-(((t - beule[0]) / (m * .22)) ** 2))
            q *= min(1, (t - r) / (m * .2), (lang - r2 - t) / (m * .2))
            pts.append((a[0] + u[0] * t - u[1] * q, a[1] + u[1] * t + u[0] * q))
    return pts


def _z(v):
    """Einheiten im 128er-Feld -> Zahl im 512er-Bild, eine Nachkommastelle (ein Fuenftausendstel des Symbols)."""
    v = round(v * 4, 1)
    return str(int(v)) if v == int(v) else str(v)


def weich(p):
    """Geschlossene Kurve durch alle Punkte (Catmull-Rom als Bezier)."""
    n = len(p)
    d = f'M{_z(p[0][0])} {_z(p[0][1])}'
    for i in range(n):
        a, b, c, e = p[i - 1], p[i], p[(i + 1) % n], p[(i + 2) % n]
        lang = math.hypot(c[0] - b[0], c[1] - b[1])

        def griff(x, y, sx, sy):
            k = min(1, lang * 2.2 / (math.hypot(sx, sy) or 1)) / 6
            return f'{_z(x + sx * k)} {_z(y + sy * k)}'
        d += (f'C{griff(*b, c[0] - a[0], c[1] - a[1])} {griff(*c, b[0] - e[0], b[1] - e[1])} {_z(c[0])} {_z(c[1])}')
    return d + 'Z'
