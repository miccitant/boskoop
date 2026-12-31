"""Kleine Helfer zum Zeichnen: Pfad, Strich, Kreis, Rechteck, Gruppe, Verlauf. Nur Python, keine Zusatzpakete."""


def r(v):
    return ('%.1f' % v).rstrip('0').rstrip('.')


def verlauf(i, *st, quer=False, y1=0, y2=1):
    a = 'x1="0" y1="0" x2="1" y2="0"' if quer else 'x1="0" y1="%s" x2="0" y2="%s"' % (y1, y2)
    return '<linearGradient id="%s" %s>%s</linearGradient>' % (i, a, ''.join(
        '<stop offset="%s" stop-color="%s"%s/>' % (o, c.split('/')[0], ' stop-opacity="%s"' % c.split('/')[1] if '/' in c else '')
        for o, c in st))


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
