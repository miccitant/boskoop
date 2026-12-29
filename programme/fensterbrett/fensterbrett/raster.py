"""Wohin mit einer Kachel: einrasten, freie Plätze finden. Nur Rechnen, ohne Fenster prüfbar.
Rechtecke sind (x, y, b, h); der Rahmen ist (x, y, b, h) der nutzbaren Fläche."""
from .kern import ABSTAND

RANDLUFT = 20           # Abstand zum Bildschirmrand
FANG = 26               # so nah, dann rastet es ein


def ueberlappt(a, b, luft=0):
    return a[0] < b[0] + b[2] + luft and b[0] < a[0] + a[2] + luft and a[1] < b[1] + b[3] + luft and b[1] < a[1] + a[3] + luft


def klemmen(x, y, b, h, rahmen):
    rx, ry, rb, rh = rahmen
    return max(rx, min(x, rx + rb - b)), max(ry, min(y, ry + rh - h))


def _kanten(p, laenge, andere, i, anfang, ende, a):
    """mögliche Plätze auf einer Achse: am Rand, bündig mit einem Nachbarn oder daneben"""
    aus = {anfang, ende - laenge, (anfang + ende - laenge) / 2}
    for r in andere:
        aus |= {r[i], r[i] + r[i + 2] - laenge, r[i] + r[i + 2] + a, r[i] - a - laenge}
    return [k for k in aus if anfang <= k <= ende - laenge]


def einrasten(x, y, b, h, andere, rahmen, zoom=1.0):
    """Platz, an dem die Kachel beim Loslassen liegen bleibt: nahe Kanten ziehen an, nichts überlappt"""
    a = round(ABSTAND * zoom)
    x, y = klemmen(x, y, b, h, rahmen)
    rx, ry, rb, rh = rahmen
    rand = [min(RANDLUFT, max(0, (rb - b) // 2)), min(RANDLUFT, max(0, (rh - h) // 2))]
    xs = _kanten(x, b, andere, 0, rx + rand[0], rx + rb - rand[0], a)
    ys = _kanten(y, h, andere, 1, ry + rand[1], ry + rh - rand[1], a)
    nx, ny = min(xs, key=lambda k: abs(k - x), default=x), min(ys, key=lambda k: abs(k - y), default=y)
    nx, ny = nx if abs(nx - x) <= FANG else x, ny if abs(ny - y) <= FANG else y
    if not any(ueberlappt((nx, ny, b, h), r) for r in andere):
        return round(nx), round(ny)
    beste = None
    for kx in xs + [nx]:
        for ky in ys + [ny]:
            d = (kx - x) ** 2 + (ky - y) ** 2
            if (beste is None or d < beste[0]) and not any(ueberlappt((kx, ky, b, h), r) for r in andere):
                beste = (d, kx, ky)
    return (round(beste[1]), round(beste[2])) if beste else (round(nx), round(ny))


def freier_platz(b, h, andere, rahmen, zoom=1.0, mitte=False):
    """erster freier Platz: am Schreibtisch von links oben nach unten (rechts oben liegen die Symbole), am
    Fensterbrett möglichst nahe der Mitte"""
    a = round(ABSTAND * zoom)
    rx, ry, rb, rh = rahmen
    ra, rc = min(RANDLUFT, max(0, (rb - b) // 2)), min(RANDLUFT, max(0, (rh - h) // 2))
    xs = _kanten(0, b, andere, 0, rx + ra, rx + rb - ra, a)
    ys = _kanten(0, h, andere, 1, ry + rc, ry + rh - rc, a)
    frei = next((f for f in ([(x, y) for x in xs for y in ys if not any(ueberlappt((x, y, b, h), r, luft) for r in andere)]
                             for luft in (a - 1, 0)) if f), None)
    if not frei:                                    # voll: dort, wo am wenigsten verdeckt wird
        def deckt(p):
            return sum(max(0, min(p[0] + b, r[0] + r[2]) - max(p[0], r[0])) * max(0, min(p[1] + h, r[1] + r[3]) - max(p[1], r[1])) for r in andere)
        frei = [min(((x, y) for x in xs for y in ys), key=deckt)] if xs and ys else [klemmen(rx, ry, b, h, rahmen)]
    if mitte:
        cx, cy = rx + (rb - b) / 2, ry + (rh - h) / 2
        x, y = min(frei, key=lambda p: ((p[0] - cx) * .7) ** 2 + (p[1] - cy) ** 2)
    else:
        links = [p for p in frei if p[0] < rx + rb / 2 or p[0] == rx + ra] or frei
        x, y = min(links, key=lambda p: (p[0], p[1]))
    return round(x), round(y)


def anordnen(groessen, breite, a):
    """Kacheln [(b, h)] in Reihen packen (Mosaik: Kleine füllen Lücken neben Großen); Rückgabe [(x, y)], Breite, Höhe"""
    plaetze = []
    for b, h in groessen:
        xs = sorted({0} | {p[0] + p[2] + a for p in plaetze} | {p[0] for p in plaetze})
        ys = sorted({0} | {p[1] + p[3] + a for p in plaetze} | {p[1] for p in plaetze})
        y, x = min((y, x) for y in ys for x in xs if (x + b <= breite or x == 0) and not any(ueberlappt((x, y, b, h), p, a - 1) for p in plaetze))
        plaetze.append((x, y, b, h))
    return [(p[0], p[1]) for p in plaetze], max((p[0] + p[2] for p in plaetze), default=0), max((p[1] + p[3] for p in plaetze), default=0)
