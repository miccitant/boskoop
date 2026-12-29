"""Zum Vergnügen: Apfelbäumchen, Schiebepuzzle, Würfel und Münze"""
import math
import random
import time
from datetime import date

import cairo

from . import bilder, himmel
from .basis import Option, Widget, dabei
from .kern import _, GRUEN, LILA, ROT, SPRACHE, mischen, rgb, ruhig
from .quellen import vorgabe_ort
from .w_wissen import apfel, wiese


@dabei
class Apfelbaum(Widget):
    art, gruppe, symbol, farbe, groessen = "baum", "spass", "tree-deciduous", GRUEN, "sl"
    name = _("Apfelbäumchen")
    text = _("Pflanz heute einen Kern. Er wächst mit den Tagen, blüht im Frühling, und im Herbst darfst du ernten.")
    suche = "tree tamagotchi pflanze baum garten apple"
    eigener_grund, hell = True, False
    AUSGEWACHSEN = 45                   # Tage

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.bild = (None, None)
        self.faellt = None              # (Spalte, Zeile, Fortschritt)

    def start(self):
        if not self.probe and not self.opt.get("gepflanzt"):
            self.setze("gepflanzt", date.today().isoformat())
        super().start()

    def takt(self):
        return self.naechste_minute(20)

    def alter(self):
        try:
            return max(0, (date.today() - date.fromisoformat(self.opt.get("gepflanzt") or "")).days)
        except ValueError:
            return 0

    def jahreszeit(self):
        """Bruchteil des Jahres 0..1, auf der Südhalbkugel ein halbes Jahr versetzt"""
        if self.probe:
            return .74
        h = date.today()
        t = (h - date(h.year, 1, 1)).days / 365
        return (t + (.5 if vorgabe_ort()["breite"] < 0 else 0)) % 1

    def reif(self):
        return .60 < self.jahreszeit() < .84 and (self.probe or self.alter() >= self.AUSGEWACHSEN * .7)

    def frei(self):
        """welche der Äpfel heute schon gepflückt sind"""
        return set(self.opt.get("gepflueckt") or ()) if self.opt.get("erntetag") == date.today().isoformat() else set()

    def bauen(self, n):
        """Bild aus n × n Bildpunkten"""
        z = random.Random(41)
        jz, wuchs = self.jahreszeit(), 1.0 if self.probe else min(1.0, .12 + .88 * self.alter() / self.AUSGEWACHSEN)
        t = time.time()
        ort = vorgabe_ort()
        hoehe = 40 if self.probe else himmel.sonnenhoehe(t, ort["breite"], ort["laenge"]) if hasattr(himmel, "sonnenhoehe") else 40
        winter, fruehling, herbst = jz < .20 or jz > .92, .20 <= jz < .42, .74 <= jz <= .92
        bluete = .28 < jz < .38
        if hoehe > 8:
            oben, unten = ("#9fc3dd", "#e4edf2") if winter else ("#58aee8", "#c9ecff")
        elif hoehe > -6:
            oben, unten = "#5a5f9e", "#ffb277"
        else:
            oben, unten = "#0d1533", "#2a3566"
        nacht = hoehe <= -6
        fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
        cr = cairo.Context(fl)
        cr.set_antialias(cairo.Antialias.NONE)

        def p(x, y, f, a=1.0):
            cr.set_source_rgba(*rgb(f, a))
            cr.rectangle(int(x), int(y), 1, 1)
            cr.fill()
        boden = int(n * .84)
        for y in range(n):
            f = mischen(oben, unten, int(y / boden * 7) / 7 if y < boden else 1)
            cr.set_source_rgba(*f)
            cr.rectangle(0, y, n, 1)
            cr.fill()
        if nacht:
            for _i in range(n // 2):
                p(z.randrange(n), z.randrange(int(n * .7)), "#ffffff", z.uniform(.3, .9))
        else:
            sx, sy = int(n * .82), int(n * .16)
            for y in range(-4, 5):
                for x in range(-4, 5):
                    if x * x + y * y <= 11:
                        p(sx + x, sy + y, "#fff3c4" if winter else "#ffe066")
            for wx, wy, wb in ((.10, .20, 9), (.55, .10, 7)):
                for x in range(wb):
                    for y in range(3):
                        if y or 1 < x < wb - 2:
                            p(n * wx + x, n * wy + y, "#ffffff", .8)
        gras = ("#f4f8fb", "#dfe8ef", "#c5d3de") if winter else ("#b8a13f", "#9c8a35", "#6d6128") if herbst else ("#6cc24a", "#4fa63a", "#3a7f2f")
        if nacht:
            gras = tuple(mischen(g, "#0d1533", .45) for g in gras)
        for y in range(boden, n):
            for x in range(n):
                p(x, y + (1 if y == boden and (x * 7) % 5 == 0 else 0), gras[0 if y == boden else 1 if (x * 3 + y * 5) % 7 else 2])
        dkl = .45 if nacht else 0
        ton = lambda f: mischen(f, "#0d1533", dkl)         # noqa: E731
        self.stellen = []
        cx = int(n * .47)
        if wuchs < .22:                                     # Keimling
            h = 2 + int(wuchs * 18)
            for i in range(h):
                p(cx, boden - 1 - i, ton("#5d9c3a"))
            for dx, dy in ((1, 0), (2, -1), (-1, 0), (-2, -1), (3, -1), (-3, -1)):
                p(cx + dx, boden - h + dy, ton("#7fd05a"))
            fl.flush()
            return fl
        stamm = int(n * .34 * wuchs)
        dick = max(1, int(n * .035 * wuchs))
        kx, ky, kr = cx, boden - stamm - n * .17 * wuchs, n * (.255 if n < 50 else .29) * wuchs
        for i in range(stamm + int(kr * .5)):
            d = dick + (1 if i < 2 else 0) - (1 if i > stamm * .8 and dick > 1 else 0)
            for x in range(-d, d + 1):
                p(cx + x, boden - 1 - i, ton("#7a5232" if x < d * .4 else "#5c3b22"))
        for s, von, w in ((-1, .72, .95), (1, .82, .85), (-1, 1.02, .55), (1, 1.12, .6), (-1, 1.28, .3), (1, 1.3, .25)):
            for i in range(int(kr * w)):
                x, y = cx + s * (dick * .5 + i), boden - stamm * von - i * (.75 + .3 * (1 - w))
                p(x, y, ton("#6b4529"))
                if i < kr * w * .5 and dick > 1:
                    p(x, y + 1, ton("#5c3b22"))
                if winter and i % 3 == 0:
                    p(x, y - 1, "#ffffff")
        if not winter:
            if bluete:
                blatt = ("#ffe3ee", "#ffc4da", "#f59cc0", "#8cc868")
            elif herbst:
                blatt = ("#ffb84a", "#ec8a2c", "#c25f22", "#8f431c")
            elif fruehling:
                blatt = ("#b2e26a", "#8acb4f", "#63a83c", "#4a8530")
            else:
                blatt = ("#86cf52", "#5cb040", "#3f9034", "#2d6d2a")
            ballen = [(0, 0, 1.0), (-.62, .28, .62), (.64, .24, .62), (-.35, -.42, .62), (.38, -.40, .60), (0, .45, .6)]
            for y in range(int(ky - kr * 1.3), int(ky + kr * 1.3)):
                for x in range(int(kx - kr * 1.5), int(kx + kr * 1.5)):
                    best = min((math.hypot(x - kx - bx * kr, (y - ky - by * kr) * 1.1) / (br * kr) for bx, by, br in ballen))
                    rauh = z.random()
                    if best > .82 + rauh * .22:
                        continue
                    licht = (x - kx) / kr * .35 + (y - ky) / kr * .7 + rauh * .5 - .15
                    p(x, y, ton(blatt[0 if licht < -.25 else 1 if licht < .22 else 2 if licht < .62 else 3]))
            if herbst:
                for _i in range(int(n * .5)):
                    p(z.gauss(cx, n * .22), boden + z.randrange(0, 4), ton(z.choice(blatt)))
            if self.reif():
                weg = self.frei()
                for i in range(12):
                    w = i * 2.399
                    d = .30 + .55 * ((i * 5) % 12) / 12
                    ax, ay = int(kx + math.cos(w) * kr * d * 1.15), int(ky + math.sin(w) * kr * d * .8 + kr * .12)
                    if i in weg:
                        continue
                    self.stellen.append((i, ax, ay))
                    for dx, dy, f in ((0, 0, "#e8432f"), (1, 0, "#c92d25"), (0, 1, "#d23428"), (1, 1, "#9f1d1f"), (0, -1, "#5c3b22")):
                        p(ax + dx, ay + dy, ton(f))
                    p(ax, ay, ton("#ff7d5e"))
        if winter:
            for _i in range(n):
                p(z.randrange(n), z.randrange(boden), "#ffffff", .85)
        fl.flush()
        return fl

    def malen(self, m):
        n = 41 if self.groesse == "s" else 64
        k = (n, date.today(), int(time.time() / 1200), tuple(sorted(self.frei())), self.alter(), self.probe)
        if self.bild[0] != k:
            self.bild = (k, self.bauen(n))
        cr, s = m.cr, m.b / n
        cr.save()
        cr.scale(s, s)
        cr.set_source_surface(self.bild[1], 0, 0)
        cr.get_source().set_filter(cairo.Filter.NEAREST)
        cr.paint()
        if self.faellt:
            x, y, t = self.faellt
            y = y + (n * .86 - y) * t * t
            for dx, dy, f in ((0, 0, "#ff7d5e"), (1, 0, "#c92d25"), (0, 1, "#d23428"), (1, 1, "#9f1d1f")):
                m.farbe(f)
                cr.rectangle(int(x) + dx, int(y) + dy, 1, 1)
                cr.fill()
        cr.restore()
        for i, x, y in self.stellen:
            m.flaeche("a%d" % i, (x - 1.5) * s, (y - 1.5) * s, 5 * s, 5 * s, lambda i=i, x=x, y=y: self.pfluecken(i, x, y))
        ernte = 27 if self.probe else self.opt.get("ernte", 0)
        alt = self.alter()
        t = _("{n} geerntet").format(n=ernte) if ernte else _("Heute gepflanzt") if not alt else \
            _("1 Tag alt") if alt == 1 else _("{n} Tage alt").format(n=alt)
        g = 11.5 if self.groesse == "s" else 14
        b = m.messen(t, g, "halbfett", ziffern=True)[0]
        x, y = 10, m.h - 10 - g - 11
        m.kasten(x, y, b + 18 + (g + 4 if ernte else 0), g + 11, (g + 11) / 2, (0, 0, 0, .34))
        if ernte:
            apfel(m, x + 9 + g * .5, y + (g + 11) / 2 + 1, g * .42, "#ff7d5e", "#b3221f")
        m.text(x + 9 + (g + 4 if ernte else 0), y + (g + 11) / 2, t, g, "#ffffff", "halbfett", ziffern=True, mitte_y=True)

    def pfluecken(self, i, x, y):
        weg = self.frei() | {i}
        self.opt.update(erntetag=date.today().isoformat(), gepflueckt=sorted(weg))
        self.setze("ernte", self.opt.get("ernte", 0) + 1)

        def schritt(t):
            self.faellt = (x, y, t)
            self.neu()

        def fertig():
            self.faellt = None
            self.neu()
        self.kachel.animieren(.55, schritt, fertig)


@dabei
class Schiebepuzzle(Widget):
    art, gruppe, symbol, farbe, groessen = "puzzle", "spass", "puzzle", LILA, "sl"
    name = _("Schiebepuzzle")
    text = _("Der Klassiker vom ersten Mac. Schieb die Teile, bis dein Hintergrundbild wieder stimmt.")
    suche = "puzzle game spiel fifteen 15"
    eigener_grund, hell, sperrt_zug = True, False, False
    optionen = (Option("feld", _("Größe"), "wahl", "4", auswahl=[("3", _("3 × 3, leicht")), ("4", _("4 × 4, wie früher")), ("5", _("5 × 5, schwer"))]),
                Option("zahlen", _("Zahlen anzeigen"), "schalter", True))

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.bild = self.zug = None
        self.jubel = 0.0
        self.motiv = None

    def n(self):
        return int(self.o("feld")) if not self.probe else 4

    def anfang(self):
        from .hintergrund import bildschirmbild
        pfad = bildschirmbild()
        if pfad and pfad != self.motiv:
            self.motiv = pfad

            def da(fl, _f):
                self.bild = fl
                self.neu()
            bilder.laden(pfad, 800, da)

    def lage(self):
        n = self.n()
        l = self.opt.get("lage")
        if isinstance(l, list) and sorted(l) == list(range(n * n)):
            return list(l)
        if self.probe:
            return [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 14, 11, 12, 9, 13, 15]
        return list(range(n * n))

    def geloest(self):
        return self.lage() == list(range(self.n() ** 2))

    def mischeln(self):
        """zufällige Züge, damit es immer lösbar ist"""
        n = self.n()
        l, vor = list(range(n * n)), -1
        for _i in range(n * n * 25):
            f = l.index(n * n - 1)
            nb = [k for k in self.nachbarn(f) if k != vor]
            k = random.choice(nb)
            l[f], l[k] = l[k], l[f]
            vor = f
        self.opt["zuege"] = 0
        self.setze("lage", l)
        self.jubel = 0
        self.neu()

    def nachbarn(self, f):
        n = self.n()
        return [k for k, ok in ((f - 1, f % n), (f + 1, f % n < n - 1), (f - n, f >= n), (f + n, f < n * n - n)) if ok]

    def schieben(self, stelle):
        n, l = self.n(), self.lage()
        f = l.index(n * n - 1)
        if self.zug or stelle == f or (stelle % n != f % n and stelle // n != f // n):
            return
        sprung = (1 if stelle > f else -1) * (1 if stelle // n == f // n else n)
        teile = []
        while f != stelle:                                  # ganze Reihe auf einmal schieben
            l[f], l[f + sprung] = l[f + sprung], l[f]
            teile.append((l[f], f + sprung, f))
            f += sprung
        self.opt["zuege"] = self.opt.get("zuege", 0) + 1
        self.setze("lage", l)

        def schritt(t):
            self.zug = (teile, t)
            self.neu()

        def fertig():
            self.zug = None
            if self.geloest():
                self.kachel.animieren(1.6, self.feiern, None)
            self.neu()
        self.kachel.animieren(.14, schritt, fertig)

    def feiern(self, t):
        self.jubel = t
        self.neu()

    def menue(self):
        return [(_("Neu mischen"), self.mischeln)]

    def malen(self, m):
        n, l = self.n(), self.lage()
        m.grund("#2b2d42", "#1d1e2f")
        rand = 7
        g = (m.b - 2 * rand) / n
        ganz = self.geloest()
        cr = m.cr
        unterwegs = {t: (a, b) for t, a, b in self.zug[0]} if self.zug else {}

        def motiv():
            cr.rectangle(0, 0, m.b, m.h)
            cr.clip()
            if self.bild:
                m.bild(self.bild, 0, 0, m.b, m.h)
            else:
                wiese(m)
        for stelle, teil in enumerate(l):
            if teil == n * n - 1 and not ganz:
                continue
            x, y = rand + stelle % n * g, rand + stelle // n * g
            if teil in unterwegs:
                a, b = unterwegs[teil]
                t = self.zug[1]
                x = rand + (a % n + (b % n - a % n) * t) * g
                y = rand + (a // n + (b // n - a // n) * t) * g
            hin = m.flaeche("t%d" % stelle, x, y, g, g, lambda s=stelle: self.schieben(s)) if not ganz else 0
            l2 = 0 if ganz else 1.2
            cr.save()
            m.rund(x + l2, y + l2, g - 2 * l2, g - 2 * l2, 0 if ganz else g * .14)
            cr.clip()
            cr.translate(x - rand - teil % n * g, y - rand - teil // n * g)
            motiv()
            cr.restore()
            if hin:
                m.kasten(x + l2, y + l2, g - 2 * l2, g - 2 * l2, g * .14, (1, 1, 1, .16))
            if not ganz:
                m.rund(x + l2 + .5, y + l2 + .5, g - 2 * l2 - 1, g - 2 * l2 - 1, g * .14)
                cr.set_line_width(1)
                m.farbe((1, 1, 1, .32))
                cr.stroke()
                if self.o("zahlen"):
                    gr = g * .36
                    m.text(x + g / 2, y + g / 2 + 1, teil + 1, gr, (0, 0, 0, .45), "fett", ausrichtung="m", mitte_y=True)
                    m.text(x + g / 2, y + g / 2, teil + 1, gr, "#ffffff", "fett", ausrichtung="m", mitte_y=True)
        if ganz:
            z = self.opt.get("zuege", 0)
            if 0 < self.jubel < 1:
                r = random.Random(3)
                for i in range(46):                         # Konfetti
                    w, v = r.uniform(0, 6.28), r.uniform(.3, 1.1)
                    t = self.jubel
                    x, y = m.b / 2 + math.cos(w) * v * m.b * .7 * t, m.h / 2 + math.sin(w) * v * m.h * .6 * t + m.h * .5 * t * t
                    m.kasten(x, y, 6, 4, 1, r.choice(["#ff453a", "#ffcc00", "#30c759", "#0a84ff", "#bf5af2"]), 1 - t)
            t = _("In {n} Zügen gelöst!").format(n=z) if z else _("Bereit?")
            m.kasten(m.b / 2 - 74, m.h - 62, 148, 52, 16, (0, 0, 0, .50))
            m.text(m.b / 2, m.h - 57, t, 12.5, "#ffffff", "halbfett", ausrichtung="m")
            m.knopf("neu", m.b / 2 - 50, m.h - 38, 100, 23, self.mischeln, _("Mischen"), farbe=LILA, groesse=12)


@dabei
class Wuerfel(Widget):
    art, gruppe, symbol, farbe, groessen = "wuerfel", "spass", "dices", ROT, "sm"
    name = _("Würfel und Münze")
    text = _("Für Brettspiele und schwere Entscheidungen. Anklicken und fallen lassen.")
    suche = "dice coin münze zufall random entscheidung"
    optionen = (Option("was", _("Was fällt?"), "wahl", "wuerfel", auswahl=[("wuerfel", _("Würfel")), ("muenze", _("Münze")), ("ja", _("Ja oder Nein"))]),)
    AUGEN = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
             5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)], 6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.t = 1.0
        self.saat = 0
        self.wurf = [5, 3, 6, 2, 4] if self.probe else [random.randint(1, 6) for _i in range(5)]

    def klick(self):
        if self.t < 1:
            return
        self.wurf = [random.randint(1, 6) for _i in range(5)]
        self.saat = random.random()

        def schritt(t):
            self.t = t
            self.neu()
        self.kachel.animieren(.85, schritt, None)

    def malen(self, m):
        was = self.o("was")
        filz = {"wuerfel": ("#2f8f5b", "#1d6340"), "muenze": ("#3a5a98", "#263d6b"), "ja": ("#7d4fc4", "#4c2c86")}[was]
        m.grund(*filz)
        m.schein(m.b * .3, 0, m.b * .8, "#ffffff", .18)
        n = 1 if was != "wuerfel" else 2 if self.groesse == "s" else 5
        if n == 5:
            plaetze = [(62, 58, -8), (172, 50, 6), (282, 62, -4), (114, 116, 10), (226, 114, -12)]
        elif n == 2:
            plaetze = [(54, 58, -9), (108, 108, 8)]
        else:
            plaetze = [(m.b / 2, m.h / 2 - (10 if was == "muenze" else 0), 0)]
        cr = m.cr
        for i, (x, y, w) in enumerate(plaetze):
            t, z = self.t, self.wurf[i]
            hub = abs(math.sin((1 - t) * math.pi * 2)) * (1 - t) * 60
            if t < .8:
                z = 1 + int(self.saat * 997 + i * 3 + t * 14) % 6
            cr.save()
            cr.translate(x, y - hub)
            if was == "wuerfel":
                cr.rotate(math.radians(w + (1 - t) * 400 * (1 if i % 2 else -1)))
                g = 46 if n == 2 else 44
                m.kasten(-g / 2 + 2, -g / 2 + 4, g, g, 11, (0, 0, 0, .22))
                m.rund(-g / 2, -g / 2, g, g, 11)
                cr.set_source(m.verlauf(-g / 2, -g / 2, g / 2, g / 2, "#ffffff", "#e6e2da"))
                cr.fill()
                for ax, ay in self.AUGEN[z]:
                    m.kreis(ax * g * .26, ay * g * .26, g * .095 if z != 1 else g * .13, "#2a2a2c" if z != 1 else ROT)
            elif was == "muenze":
                kopf = z % 2 == 0
                dreh = abs(math.cos((1 - t) * math.pi * 6)) if t < 1 else 1
                cr.scale(1, max(.06, dreh))
                m.kreis(0, 4, 47, (0, 0, 0, .25))
                cr.arc(0, 0, 47, 0, 2 * math.pi)
                cr.set_source(m.verlauf(-40, -40, 40, 40, "#ffe9a3", "#e9b949", "#b9832a"))
                cr.fill()
                cr.arc(0, 0, 40, 0, 2 * math.pi)
                cr.set_line_width(2)
                m.farbe("#a8752a", .7)
                cr.stroke()
                if kopf:
                    apfel(m, 0, 4, 21, "#e3ad3f", "#b07a22")
                else:
                    m.text(0, 0, "1", 46, "#94641c", "fett", ausrichtung="m", mitte_y=True)
            else:
                ja = z % 2 == 0
                cr.scale(.7 + .3 * t, .7 + .3 * t)
                m.kreis(0, 4, 54, (0, 0, 0, .25))
                m.kreis(0, 0, 54, "#1b1330")
                m.schein(-16, -20, 46, "#ffffff", .30)
                m.kreis(0, 0, 36, "#3454d1")
                if t > .6:
                    m.text(0, 0, _("Ja") if ja else _("Nein"), 21, (1, 1, 1, min(1, (t - .6) / .4)), "fett", ausrichtung="m", mitte_y=True)
            cr.restore()
        if was == "wuerfel" and self.t >= 1:
            m.text(m.b - 14, m.h - 24, sum(self.wurf[:n]), 13, (1, 1, 1, .75), "halbfett", ausrichtung="r", ziffern=True)
        elif was == "muenze" and self.t >= 1:
            m.text(m.b / 2, m.h - 30, _("Apfel") if self.wurf[0] % 2 == 0 else _("Zahl"), 14, "#ffffff", "halbfett", ausrichtung="m")
