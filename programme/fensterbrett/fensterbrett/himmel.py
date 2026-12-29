"""Sonne und Mond, selbst gerechnet (kein Netz). Genau genug für ein Widget: Sonne auf etwa eine Minute, Mond auf Stunden."""
import math

G = math.radians


def _tage(t):
    """Tage seit 1.1.2000 12:00 UT"""
    return t / 86400 - 10957.5


def _sonne(d):
    """Rektaszension, Deklination, ekliptikale Länge (Bogenmaß)"""
    g = G((357.529 + .98560028 * d) % 360)
    q = 280.459 + .98564736 * d
    l = G((q + 1.915 * math.sin(g) + .020 * math.sin(2 * g)) % 360)
    e = G(23.439 - .00000036 * d)
    return math.atan2(math.cos(e) * math.sin(l), math.cos(l)), math.asin(math.sin(e) * math.sin(l)), l


def sonnenort(t):
    """Breite und Länge, über denen die Sonne senkrecht steht (Grad)"""
    d = _tage(t)
    ra, de, _l = _sonne(d)
    gmst = (280.46061837 + 360.98564736629 * d) % 360
    return math.degrees(de), (math.degrees(ra) - gmst + 540) % 360 - 180


def sonnenhoehe(t, breite, laenge):
    de, lo = sonnenort(t)
    b, de, h = G(breite), G(de), G(laenge - lo)
    return math.degrees(math.asin(math.sin(b) * math.sin(de) + math.cos(b) * math.cos(de) * math.cos(h)))


def sonnenzeiten(mitternacht, breite, laenge, hoehe=-.833):
    """(Aufgang, Untergang, Mittag) als Unixzeit; Auf-/Untergang None bei Polartag und Polarnacht"""
    mittag = mitternacht + 43200
    for _i in range(3):                             # Mittag: Sonne steht über unserem Längengrad
        _de, lo = sonnenort(mittag)
        mittag += ((lo - laenge + 540) % 360 - 180) * 240
    erg = []
    for vz in (-1, 1):
        t = mittag
        for _i in range(4):
            de = G(sonnenort(t)[0])
            c = (math.sin(G(hoehe)) - math.sin(G(breite)) * math.sin(de)) / (math.cos(G(breite)) * math.cos(de))
            if not -1 <= c <= 1:
                t = None
                break
            h = math.degrees(math.acos(c)) * 240 * vz
            lo = sonnenort(t)[1]
            ist = ((laenge - lo + 540) % 360 - 180) * 240
            t += h - ist
        erg.append(t)
    return erg[0], erg[1], mittag


def mond(t):
    """(Phase 0..1 (0 Neumond, .5 Vollmond), beleuchteter Anteil 0..1, Tage seit Neumond)"""
    d = _tage(t)
    ls = math.degrees(_sonne(d)[2])
    l = 218.316 + 13.176396 * d
    m, ms = G(134.963 + 13.064993 * d), G(357.529 + .98560028 * d)
    e, f = G(297.850 + 12.190749 * d), G(93.272 + 13.229350 * d)
    lo = (l + 6.289 * math.sin(m) - 1.274 * math.sin(m - 2 * e) + .658 * math.sin(2 * e) + .214 * math.sin(2 * m)
          - .186 * math.sin(ms) - .114 * math.sin(2 * f))
    phase = ((lo - ls) % 360) / 360
    return phase, (1 - math.cos(2 * math.pi * phase)) / 2, phase * 29.530589


def naechste_phase(t, ziel):
    """Unixzeit, zu der der Mond das nächste Mal die Phase ziel (0 oder .5) hat"""
    rest = (ziel - mond(t)[0]) % 1
    t += rest * 29.530589 * 86400
    for _i in range(5):
        ab = (ziel - mond(t)[0] + .5) % 1 - .5
        t += ab * 29.530589 * 86400
    return t
