"""Wo liegt welcher Termin? Spalten für Überlappungen am Tag, Zeilen für Balken in Woche und Monat. Ohne GTK."""
import datetime

KURZ = 20       # Minuten: so hoch ist auch der kürzeste Termin mindestens


def spalten(termine, tag, stunde_px=52, hoehe_min=18):
    """[(Termin, von, bis, Spalte, Spalten, Breite)] mit von/bis in Minuten des Tages.

    Überlappende Termine teilen sich die Breite; wer rechts Platz hat, darf ihn nutzen."""
    mindest = max(KURZ, hoehe_min * 60 / stunde_px)
    liste = []
    for t in termine:
        a = max(0, minuten(t.beginn, tag))
        b = min(1440, minuten(t.ende, tag))
        if b > 0 or a < 1440:
            a = min(a, 1440 - mindest)
            liste.append((a, max(b, a + mindest), t))
    liste.sort(key=lambda x: (x[0], -x[1], x[2].titel, x[2].uid))
    aus, gruppe, ende = [], [], -1
    for a, b, t in liste + [(10 ** 9, 10 ** 9, None)]:
        if gruppe and a >= ende - 0.01:
            aus += _gruppe(gruppe)
            gruppe, ende = [], -1
        if t is not None:
            gruppe.append((a, b, t))
            ende = max(ende, b)
    return aus


def _gruppe(gruppe):
    enden, platz = [], []
    for a, b, t in gruppe:
        for i, e in enumerate(enden):
            if a >= e - 0.01:
                enden[i] = b
                platz.append(i)
                break
        else:
            enden.append(b)
            platz.append(len(enden) - 1)
    n = len(enden)
    aus = []
    for (a, b, t), s in zip(gruppe, platz):
        breite = 1
        while s + breite < n and not any(p == s + breite and x < b - 0.01 and y > a + 0.01 for (x, y, _t), p in zip(gruppe, platz)):
            breite += 1
        aus.append((t, a, b, s, n, breite))
    return aus


def minuten(zeit, tag):
    """Minuten seit Mitternacht dieses Tages nach der Wanduhr (Sommerzeit verschiebt nichts)"""
    return (zeit.date() - tag).days * 1440 + zeit.hour * 60 + zeit.minute + zeit.second / 60


def zeilen(termine, von, tage):
    """Balken über mehrere Tage: [(Termin, erste Spalte, letzte Spalte, Zeile)]; Spalten 0 … tage-1"""
    belegt, aus = [], []
    bis = von + datetime.timedelta(days=tage - 1)
    liste = [t for t in termine if t.erster_tag <= bis and t.letzter_tag >= von]
    liste.sort(key=lambda t: (max(t.erster_tag, von), not t.als_balken, -(min(t.letzter_tag, bis) - max(t.erster_tag, von)).days
                              if t.als_balken else 0, t.art != "feiertag", t.ordnung))
    for t in liste:
        a, b = max(0, (t.erster_tag - von).days), min(tage - 1, (t.letzter_tag - von).days)
        if not t.als_balken:
            b = a
        for z, spalten_ in enumerate(belegt):
            if not any(spalten_[a:b + 1]):
                break
        else:
            z = len(belegt)
            belegt.append([False] * tage)
        for i in range(a, b + 1):
            belegt[z][i] = True
        aus.append((t, a, b, z))
    return aus
