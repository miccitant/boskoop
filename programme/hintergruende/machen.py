#!/usr/bin/env python3
"""boskoop-Hintergrundbilder: alle Motive selbst gerechnet (numpy), in jeder Aufloesung neu gezeichnet,
nicht nur skaliert. Koordinaten: y von 0 (oben) bis 1 (unten), x um die Bildmitte, in Bildhoehen;
breitere Bildschirme (16:9) zeigen links und rechts einfach etwas mehr.

  python3 machen.py ZIEL [NAME ...] [--groessen 1440x900,...] [--ss 2]
"""
import math, os, sys
import numpy as np
from PIL import Image

# Pixel-Apfel nach dem Button (Heidi Trimmel), Raster q = 1/4 Block, wie im Logo
APFEL = [(16, 0, 20, 5), (21, 6, 25, 10), (30, 1, 45, 11), (25, 11, 36, 21), (6, 16, 19, 21), (36, 17, 44, 22),
         (0, 21, 44, 34), (44, 21, 49, 35), (6, 34, 44, 48), (10, 48, 25, 53), (31, 48, 40, 54), (40, 48, 44, 50),
         (25, 48, 31, 49)]
AW, AH = 49, 54
ROST, ORANGE, GOLD, CREME, DUNKEL = '#a8352a', '#dc7a2f', '#f4bd45', '#fff4dc', '#241519'

# Aufloesungen der Intel-MacBooks (2006-2017)
GROESSEN = [(1280, 800), (1366, 768), (1440, 900), (1680, 1050), (1920, 1200), (2304, 1440), (2560, 1600),
            (2880, 1800)]


def farbe(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def lin(c):  # sRGB -> linear, damit Verlaeufe und Kanten sauber gemischt werden
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def F(h):
    return lin(farbe(h))


def verlauf(t, stops):
    """t (Feld) -> Farbe aus [(pos, '#hex'), ...]"""
    t = np.clip(t, 0, 1)[..., None]
    out = np.zeros(t.shape[:-1] + (3,), np.float32)
    ps = [p for p, _ in stops]
    cs = [F(c) for _, c in stops]
    out[:] = cs[0]
    for i in range(len(stops) - 1):
        a, b = ps[i], ps[i + 1]
        k = np.clip((t - a) / max(b - a, 1e-6), 0, 1)
        k = k * k * (3 - 2 * k)
        m = (t >= a)
        out = np.where(m, cs[i] * (1 - k) + cs[i + 1] * k, out)
    return out


def glatt(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def decke(bild, maske, c):
    m = np.clip(maske, 0, 1)[..., None]
    return bild * (1 - m) + (F(c) if isinstance(c, str) else c) * m


def kante(d, px):
    """weiche Kante fuer Abstandsfeld d (innen < 0), px = Pixelgroesse"""
    return np.clip(0.5 - d / px, 0, 1)


def apfel_maske(x, y, cx, cy, hoehe):
    q = hoehe / AH
    ax, ay = cx - AW / 2 * q, cy - AH / 2 * q
    u, v = (x - ax) / q, (y - ay) / q
    m = np.zeros(x.shape, bool)
    for x0, y0, x1, y1 in APFEL:
        m |= (u >= x0) & (u < x1) & (v >= y0) & (v < y1)
    return m.astype(np.float32)


def rauschen1d(x, seed, oktaven=6, f0=1.0):
    r = np.random.default_rng(seed)
    s = np.zeros_like(x)
    a, f = 1.0, f0
    for _ in range(oktaven):
        s += a * np.sin(x * f + r.uniform(0, 6.3)) * 0.6 + a * np.sin(x * f * 1.7 + r.uniform(0, 6.3)) * 0.4
        a *= 0.5
        f *= 2.03
    return s


def kamm(x, seed, oktaven=6, f0=1.0):
    """Bergkamm: spitze Gipfel"""
    r = np.random.default_rng(seed)
    s = np.zeros_like(x)
    a, f = 1.0, f0
    for _ in range(oktaven):
        s += a * (1 - np.abs(np.sin(x * f + r.uniform(0, 6.3))))
        a *= 0.45
        f *= 2.1
    return s


def sterne(bild, W, H, ss, seed, n, ymax, hell=1.0):
    r = np.random.default_rng(seed)
    hp = H * ss
    for _ in range(n):
        sx = r.uniform(-1.2, 1.2)
        sy = r.uniform(0, ymax) ** 1.3
        g = r.uniform(0.5, 1.6) * (H / 900) ** 0.5
        a = r.uniform(0.25, 1.0) * hell
        px = sx * hp + W * ss / 2
        py = sy * hp
        rad = max(2, int(g * ss * 3))
        x0, y0 = int(px) - rad, int(py) - rad
        if x0 < 0 or y0 < 0 or x0 + 2 * rad >= bild.shape[1] or y0 + 2 * rad >= bild.shape[0]:
            continue
        yy, xx = np.mgrid[y0:y0 + 2 * rad + 1, x0:x0 + 2 * rad + 1]
        d = np.hypot(xx - px, yy - py) / (g * ss)
        w = np.exp(-d * d * 1.2)[..., None] * a
        c = F(r.choice(['#fff4dc', '#ffe6b8', '#dfe6ff', '#ffffff']))
        bild[y0:y0 + 2 * rad + 1, x0:x0 + 2 * rad + 1] = bild[y0:y0 + 2 * rad + 1, x0:x0 + 2 * rad + 1] * (1 - w) + c * w
    return bild


def palette(t, a, b, c, d):
    """Farbkreis-Palette (Kosinus) fuer die bunten Motive"""
    t = t[..., None]
    return np.clip(np.array(a) + np.array(b) * np.cos(6.28318 * (np.array(c) * t + np.array(d))), 0, 1).astype(np.float32)


# ================================================================ Motive
def m_boskoop(x, y, px):
    """Standard: das Logo, ruhig, mit Kelim-Echo im Hintergrund"""
    cy = 0.46
    r = np.hypot(x, (y - cy) * 1.15)
    bild = verlauf(r / 1.1, [(0, '#3b1b26'), (0.45, '#24121a'), (1, '#0e080b')])
    zelle = 0.38 / 43            # Logo ~0,38 Bildhoehen
    i = np.floor(x / zelle + 0.5)
    j = np.floor((y - cy) / zelle + 0.5)
    d = np.abs(i) + np.abs(j)
    # Echo: gestufte Ringe, die nach aussen verblassen
    ring = ((d - 21) % 6 < 1.0) & (d > 22)
    staerke = np.exp(-(d - 21) / 55) * 0.11
    bild = decke(bild, ring * staerke, '#f4bd45')
    ring2 = ((d - 24) % 6 < 1.0) & (d > 22)
    bild = decke(bild, ring2 * staerke * 0.6, '#dc7a2f')
    # sanfter Schein hinter dem Logo
    bild = bild + F('#dc7a2f') * (np.exp(-(r / 0.22) ** 2) * 0.10)[..., None]
    bild = decke(bild, (d <= 21), ROST)
    bild = decke(bild, (d <= 18), GOLD)
    bild = decke(bild, (d <= 15), ORANGE)
    bild = decke(bild, apfel_maske(x, y, 0, cy, zelle * AH / 3), CREME)
    return bild


def m_kaleidoskop(x, y, px):
    """psychedelisch: Kaleidoskop, achtfach gespiegelt, mit leuchtenden Farbschleiern"""
    dx, dy = x, y - 0.5
    r = np.hypot(dx, dy)
    w = np.arctan2(dy, dx)
    n = 8
    seg = 2 * np.pi / n
    w = np.abs((w % seg) - seg / 2)          # spiegeln
    p, q = r * np.cos(w) * 3.0, r * np.sin(w) * 3.0
    for k in range(1, 5):
        p, q = p + 0.4 / k * np.sin(k * q * 2.1 + 1.3 * k), q + 0.4 / k * np.cos(k * p * 1.7 + 0.6 * k)
    t = 0.5 + 0.5 * np.sin(p * 2.0 + q * 1.3 + r * 4)
    bild = palette(t + r * 0.35, [0.55, 0.35, 0.55], [0.45, 0.4, 0.4], [1.0, 1.0, 1.0], [0.85, 0.05, 0.3])
    adern = np.abs(np.sin(p * 6 - q * 4)) < 0.08
    bild = np.where(adern[..., None], np.minimum(bild * 1.35 + 0.15, 1), bild)
    bild = lin(bild)
    bild = bild * (1 - 0.45 * glatt(0.5, 1.2, r))[..., None]     # dunkler zum Rand
    return bild


def m_fluessig(x, y, px):
    """psychedelisch: zerfliessende 60er-Jahre-Farbstroeme"""
    p, q = x * 2.2, y * 2.2
    for k in range(1, 6):
        p, q = p + 0.55 / k * np.sin(k * q * 1.3 + 0.7 * k), q + 0.5 / k * np.cos(k * p * 1.1 + 1.9 * k)
    t = 0.5 + 0.5 * np.sin(p * 1.6 + q * 0.9)
    s = np.sin((p - q) * 3.0)
    bild = palette(t * 1.2 + s * 0.12, [0.6, 0.35, 0.45], [0.45, 0.4, 0.45], [1.0, 0.9, 0.8], [0.02, 0.25, 0.55])
    linien = np.abs(np.sin((p + q) * 9)) < 0.12
    bild = np.where(linien[..., None], bild * 0.55, bild)
    return lin(bild)


def m_strahlen(x, y, px):
    """psychedelisch: Strahlenkranz mit Op-Art-Ringen und Pixel-Apfel in der Mitte"""
    cy = 0.5
    dx, dy = x, y - cy
    r = np.hypot(dx, dy)
    w = np.arctan2(dy, dx)
    wirbel = w + r * 2.2
    n = 24
    strahl = np.floor((wirbel / (2 * np.pi) + 1) * n) % n
    ring = np.floor(np.log(r + 1e-4) * 7)
    t = (strahl / n + ring * 0.13) % 1
    bild = palette(t, [0.6, 0.4, 0.5], [0.45, 0.45, 0.45], [1.0, 1.0, 1.0], [0.0, 0.2, 0.45])
    schach = ((strahl + ring) % 2 == 0)
    bild = np.where(schach[..., None], bild, 1 - bild * 0.85)
    bild = lin(bild)
    mitte = r < 0.11
    bild = decke(bild, mitte * 1.0, DUNKEL)
    bild = decke(bild, kante(r - 0.11, px) - kante(r - 0.1, px), GOLD)
    bild = decke(bild, apfel_maske(x, y, 0, cy, 0.12), CREME)
    return bild


def m_glut(x, y, px):
    """einfach: warmer Verlauf von Pflaume zu Glut"""
    t = (x * 0.55 + y * 0.8 + 0.2) / 1.5
    return verlauf(t, [(0, '#1d0f17'), (0.45, '#4a1a22'), (0.8, '#a8352a'), (1, '#dc7a2f')])


def m_sand(x, y, px):
    """einfach: hell, Creme und Sand"""
    t = (y * 0.9 - x * 0.3 + 0.3) / 1.2
    bild = verlauf(t, [(0, '#fff8ea'), (0.6, '#f6e2bf'), (1, '#eccb98')])
    r = np.hypot(x - 0.45, y - 0.3)
    return bild + F('#ffffff') * (np.exp(-(r / 0.5) ** 2) * 0.06)[..., None]


def m_tinte(x, y, px):
    """einfach: tiefes Blau mit leichtem Schein"""
    r = np.hypot(x + 0.3, y - 0.15)
    return verlauf(r / 1.4, [(0, '#2b3c66'), (0.5, '#18223f'), (1, '#0b1022')])


def m_abendhuegel(x, y, px):
    """schoen: Sonnenuntergang ueber gestaffelten Huegeln"""
    sx, sy = 0.28, 0.6
    himmel = verlauf(y / 0.68, [(0, '#2a1640'), (0.35, '#6b2346'), (0.62, '#c4452f'), (0.82, '#f08a3c'),
                                (1, '#f7c66a')])
    r = np.hypot(x - sx, y - sy)
    himmel = himmel + F('#ffcf7a') * (np.exp(-(r / 0.35) ** 2) * 0.35)[..., None]
    bild = decke(himmel, kante(r - 0.085, px), '#ffe3a1')
    lagen = [(0.62, '#b8483a', 3, 0.025), (0.66, '#8e2f3a', 5, 0.035), (0.71, '#5e1f33', 7, 0.045),
             (0.78, '#3a1527', 11, 0.05), (0.87, '#1f0c18', 13, 0.05)]
    for k, (h, c, seed, amp) in enumerate(lagen):
        rand = h - rauschen1d(x * (1.2 + k * 0.4), seed, 5) * amp
        bild = decke(bild, kante(rand - y, px), c)
        # Dunst ueber jeder Lage
        bild = bild + F('#f08a3c') * (np.clip(1 - (y - rand) / 0.05, 0, 1) * (y > rand) * 0.06 * (5 - k) / 5)[..., None]
    return bild


def m_obstgarten(x, y, px):
    """schoen: Obstgarten unter Sternen, mit Mond und Gluehwuermchen (Sterne kommen danach)"""
    himmel = verlauf(y / 0.75, [(0, '#090b1f'), (0.55, '#1b1840'), (0.85, '#3b2350'), (1, '#6b3550')])
    mx, my = 0.55, 0.2
    r = np.hypot(x - mx, y - my)
    himmel = himmel + F('#cfd6ff') * (np.exp(-(r / 0.16) ** 2) * 0.12)[..., None]
    sichel = kante(r - 0.055, px) * (1 - kante(np.hypot(x - mx - 0.024, y - my + 0.014) - 0.05, px))
    bild = decke(himmel, sichel, '#f3ecd6')
    fern = 0.72 - rauschen1d(x * 1.5, 21, 4) * 0.03
    bild = decke(bild, kante(fern - y, px), '#24193d')
    nah = 0.8 - rauschen1d(x * 1.1, 4, 4) * 0.04
    # Baeume: runde Kronen auf dem nahen Huegel, in Reihen
    r_ = np.random.default_rng(9)
    baeume = np.zeros(x.shape, np.float32)
    aepfel = np.zeros(x.shape, np.float32)
    for bx in np.arange(-1.3, 1.31, 0.17):
        bx = bx + r_.uniform(-0.03, 0.03)
        by = 0.8 - float(rauschen1d(np.array([bx * 1.1]), 4, 4)[0]) * 0.04
        rk = r_.uniform(0.045, 0.06)
        ky = by - 0.055 - rk * 0.6
        baeume = np.maximum(baeume, kante(np.hypot(x - bx, (y - ky) * 1.1) - rk, px))
        baeume = np.maximum(baeume, kante(np.maximum(np.abs(x - bx) - 0.006, np.abs(y - (by - 0.03)) - 0.03), px))
        for _ in range(5):
            ex, ey = bx + r_.uniform(-0.6, 0.6) * rk, ky + r_.uniform(-0.5, 0.6) * rk
            aepfel = np.maximum(aepfel, kante(np.hypot(x - ex, y - ey) - 0.0055, px))
    bild = decke(bild, baeume, '#120c22')
    bild = decke(bild, aepfel * 0.8, '#7a2a2e')
    bild = decke(bild, kante(nah - y, px), '#100a1c')
    # Gluehwuermchen
    for _ in range(40):
        gx, gy = r_.uniform(-1.2, 1.2), r_.uniform(0.62, 0.95)
        g = np.exp(-(np.hypot(x - gx, y - gy) / 0.006) ** 2)
        bild = bild + F('#f4bd45') * (g * r_.uniform(0.3, 0.9))[..., None]
    return bild


def m_bergsee(x, y, px):
    """schoen: Morgendaemmerung, Berge spiegeln sich im See"""
    horiz = 0.64
    ys = np.where(y > horiz, 2 * horiz - y, y)       # Spiegelung
    welle = np.where(y > horiz, np.sin(y * 260 + np.sin(x * 7) * 1.5) * 0.0025 * np.clip((y - horiz) * 12, 0, 1), 0)
    xs = x + welle
    himmel = verlauf(ys / horiz, [(0, '#5a6aa8'), (0.45, '#b49ac8'), (0.75, '#f2b6a8'), (1, '#ffd9a8')])
    r = np.hypot(xs + 0.35, ys - 0.56)
    himmel = himmel + F('#fff0c8') * (np.exp(-(r / 0.25) ** 2) * 0.45)[..., None]
    bild = decke(himmel, kante(r - 0.05, px), '#fff3d6')
    lagen = [(0.47, '#8f86b8', 31, 0.16, 1.3), (0.53, '#6c629a', 32, 0.12, 1.8), (0.58, '#4b4377', 33, 0.08, 2.6),
             (0.62, '#2f2a52', 34, 0.04, 3.5)]
    for h, c, seed, amp, f in lagen:
        rand = h - kamm(xs * f, seed, 6) * amp + amp * 0.9
        bild = decke(bild, kante(rand - ys, px), c)
    see = y > horiz
    bild = np.where(see[..., None], bild * np.array([0.78, 0.8, 0.9], np.float32), bild)
    # ein paar weiche Lichtstreifen auf dem Wasser
    r_ = np.random.default_rng(5)
    for _ in range(14):
        gy, gx, gl = r_.uniform(horiz + 0.02, 0.98), r_.uniform(-0.9, 0.9), r_.uniform(0.05, 0.25)
        g = np.exp(-((y - gy) / 0.0018) ** 2 - ((x - gx) / gl) ** 2) * see
        bild = decke(bild, g * 0.35, '#fff3d6')
    ufer = horiz + 0.002 - rauschen1d(x * 3, 40, 3) * 0.002
    bild = decke(bild, kante(np.abs(y - ufer) - 0.0015, px), '#2a2448')
    return bild


MOTIVE = {
    'boskoop': (m_boskoop, 'Standard'),
    'kaleidoskop': (m_kaleidoskop, 'psychedelisch'),
    'farbstrom': (m_fluessig, 'psychedelisch'),
    'strahlenkranz': (m_strahlen, 'psychedelisch'),
    'glut': (m_glut, 'einfach'),
    'sand': (m_sand, 'einfach'),
    'tinte': (m_tinte, 'einfach'),
    'abendhuegel': (m_abendhuegel, 'schoen'),
    'obstgarten': (m_obstgarten, 'schoen'),
    'bergsee': (m_bergsee, 'schoen'),
}


def zeichnen(name, W, H, ss=2):
    fn = MOTIVE[name][0]
    Ws, Hs = W * ss, H * ss
    yy = ((np.arange(Hs, dtype=np.float32) + 0.5) / Hs)[:, None]
    xx = ((np.arange(Ws, dtype=np.float32) + 0.5 - Ws / 2) / Hs)[None, :]
    x = np.broadcast_to(xx, (Hs, Ws)).astype(np.float32)
    y = np.broadcast_to(yy, (Hs, Ws)).astype(np.float32)
    bild = fn(x, y, 1.0 / Hs).astype(np.float32)
    if name == 'obstgarten':
        bild = sterne(bild, W, H, ss, 77, int(700 * W / H), 0.7)
    if ss > 1:
        bild = bild.reshape(H, ss, W, ss, 3).mean(axis=(1, 3))
    out = srgb(bild) * 255
    out += np.random.default_rng(1).uniform(-0.5, 0.5, out.shape)   # gegen Streifen in Verlaeufen
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8), 'RGB')


if __name__ == '__main__':
    args = sys.argv[1:]
    ziel = args.pop(0)
    groessen, ss = GROESSEN, 2
    if '--groessen' in args:
        i = args.index('--groessen')
        groessen = [tuple(int(v) for v in g.split('x')) for g in args[i + 1].split(',')]
        del args[i:i + 2]
    if '--ss' in args:
        i = args.index('--ss')
        ss = int(args[i + 1])
        del args[i:i + 2]
    namen = args or list(MOTIVE)
    for W, H in groessen:
        d = os.path.join(ziel, '%dx%d' % (W, H))
        os.makedirs(d, exist_ok=True)
        for n in namen:
            zeichnen(n, W, H, ss).save(os.path.join(d, n + '.jpg'), quality=90, subsampling=0, optimize=True)
            print(d, n, flush=True)
