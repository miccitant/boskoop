"""Wetter, Luft und Pollen"""
import math
import time

import cairo

from .basis import dabei
from .kern import _, GRUEN, MINT, ROT, TAGE_KURZ, mischen, rgb, uhr24
from .quellen import Luft, Wetter
from .w_zeit import MitOrt


def wort(code):
    """dieselben Wörter wie in der Mitteilungszentrale"""
    for bis, w in ((0, _("Klar")), (2, _("Leicht bewölkt")), (3, _("Bedeckt")), (48, _("Nebel")), (57, _("Nieselregen")), (67, _("Regen")),
                   (77, _("Schnee")), (82, _("Regenschauer")), (86, _("Schneeschauer"))):
        if code <= bis:
            return w
    return _("Gewitter")


def art(code):
    for bis, a in ((0, "klar"), (2, "heiter"), (3, "wolken"), (48, "nebel"), (57, "niesel"), (67, "regen"), (77, "schnee"), (82, "schauer"),
                   (86, "schnee")):
        if code <= bis:
            return a
    return "gewitter"


def wolke(cr, x, y, g, oben, unten):
    """Wolke, g = Breite; x, y = Mitte"""
    cr.new_path()
    r = g / 2
    for cx, cy, cr_ in ((-.52, .16, .30), (-.14, -.14, .40), (.32, .00, .33), (.62, .20, .25)):
        cr.new_sub_path()
        cr.arc(x + cx * r, y + cy * r, cr_ * r, 0, 2 * math.pi)
    cr.rectangle(x - .52 * r, y + .10 * r, 1.14 * r, .36 * r)
    cr.set_fill_rule(cairo.FillRule.WINDING)
    v = cairo.LinearGradient(0, y - .5 * r, 0, y + .46 * r)
    v.add_color_stop_rgba(0, *rgb(oben))
    v.add_color_stop_rgba(1, *rgb(unten))
    cr.set_source(v)
    cr.fill()


def sonne(cr, x, y, r, strahlen=True):
    if strahlen:
        cr.set_line_cap(cairo.LineCap.ROUND)
        cr.set_line_width(r * .22)
        cr.set_source_rgba(*rgb("#ffc233"))
        for i in range(8):
            w = i * math.pi / 4
            cr.move_to(x + math.cos(w) * r * 1.45, y + math.sin(w) * r * 1.45)
            cr.line_to(x + math.cos(w) * r * 1.85, y + math.sin(w) * r * 1.85)
        cr.stroke()
    v = cairo.RadialGradient(x - r * .3, y - r * .3, 0, x, y, r)
    v.add_color_stop_rgb(0, 1, .88, .42)
    v.add_color_stop_rgb(1, 1, .70, .10)
    cr.set_source(v)
    cr.new_sub_path()
    cr.arc(x, y, r, 0, 2 * math.pi)
    cr.fill()


def mondsichel(cr, x, y, r):
    cr.new_path()
    cr.arc(x, y, r, math.pi * .30, math.pi * 1.62)
    cr.arc_negative(x + r * .52, y - r * .24, r * .86, math.pi * 1.40, math.pi * .52)
    cr.close_path()
    cr.set_source_rgba(*rgb("#ffe9a8"))
    cr.fill()


def wetterbild(cr, code, tag, x, y, g):
    """farbiges Wettersymbol; x, y = Mitte, g = Größe"""
    a = art(code)
    cr.save()
    cr.translate(x, y)
    s = g / 32
    cr.scale(s, s)
    if a == "klar":
        sonne(cr, 0, 0, 7.2) if tag else mondsichel(cr, 0, 0, 10)
    elif a in ("heiter", "schauer"):
        sonne(cr, -5, -5, 6) if tag else mondsichel(cr, -5, -6, 7.5)
        wolke(cr, 2, 3 if a == "heiter" else 1, 23, "#ffffff", "#dfe8f2")
    else:
        dunkel = a in ("gewitter", "regen")
        wolke(cr, 0, 0 if a == "wolken" else -3, 27, "#ffffff" if not dunkel else "#dde4ee", "#cdd8e4" if not dunkel else "#9fb0c4")
    cr.set_line_cap(cairo.LineCap.ROUND)
    if a in ("regen", "schauer", "niesel"):
        cr.set_source_rgba(*rgb("#5cc3ff"))
        cr.set_line_width(2 if a != "niesel" else 1.5)
        for i, dx in enumerate((-6, 0, 6)):
            l = 4.6 if a != "niesel" else 1.8
            cr.move_to(dx + 1, 8.5 + i % 2 * 1.5)
            cr.line_to(dx + 1 - l * .35, 8.5 + i % 2 * 1.5 + l)
        cr.stroke()
    elif a == "schnee":
        cr.set_source_rgb(1, 1, 1)
        for dx, dy in ((-7, 9), (0, 11), (7, 9), (-3.5, 13.5), (4, 14)):
            cr.new_sub_path()
            cr.arc(dx, dy, 1.5, 0, 2 * math.pi)
        cr.fill()
    elif a == "nebel":
        cr.set_source_rgba(1, 1, 1, .85)
        cr.set_line_width(2)
        for i, (p, q) in enumerate(((-10, 6), (-6, 11), (-9, 8))):
            cr.move_to(p, 7.5 + i * 3.4)
            cr.line_to(q, 7.5 + i * 3.4)
        cr.stroke()
    elif a == "gewitter":
        cr.set_source_rgba(*rgb("#ffcf33"))
        cr.move_to(2, 3)
        for p in ((-4.5, 10.5), (-.4, 10.5), (-2.6, 16), (5, 8), (.8, 8), (3.6, 3)):
            cr.line_to(*p)
        cr.close_path()
        cr.fill()
    cr.restore()


def himmel_malen(m, code, tag, abend=False):
    """Himmel passend zum Wetter, mit Wolken, Regen, Schnee oder Sternen"""
    a, cr = art(code), m.cr
    if not tag:
        f = {"klar": ("#0a1233", "#26376f"), "heiter": ("#111a3d", "#2f4175")}.get(a, ("#1a2233", "#3a4660"))
    else:
        f = {"klar": ("#1f74d4", "#6fb7f0"), "heiter": ("#2b7bd0", "#86c0ea"), "wolken": ("#5d7a99", "#95abc0"),
             "nebel": ("#7d8c9b", "#aab5be"), "niesel": ("#50697f", "#8299ab"), "regen": ("#3b5268", "#6d879b"), "schauer": ("#3f6c97", "#86a9c4"),
             "schnee": ("#7f9ab8", "#bccddd"), "gewitter": ("#2d3448", "#5b6680")}[a]
        if abend and a in ("klar", "heiter"):
            f = ("#41508f", "#d77b62", "#f6b36b")
    m.grund(*f)
    b, h = m.b, m.h
    if not tag and a in ("klar", "heiter"):
        for i in range(26):
            m.kreis((i * 67.3 + 13) % b, (i * 37.9 + 9) % (h * .7), .6 + i % 3 * .3, (1, 1, 1, .22 + i % 4 * .12))
    if tag and a in ("klar", "heiter"):
        m.schein(b - 26, 18, 130, "#fff3c4", .55)
        m.schein(b - 26, 18, 46, "#fffbe8", .75)
    if a not in ("klar",):
        d = .10 if a == "heiter" else .15
        for x, y, g in ((b * .86, h * .30, b * .55), (b * .30, h * .12, b * .42), (b * .60, h * .62, b * .70)):
            wolke(cr, x, y, min(g, 300), (1, 1, 1, d), (1, 1, 1, d * .25))
    if a in ("regen", "schauer", "niesel", "gewitter"):
        cr.set_line_width(1.1)
        cr.set_line_cap(cairo.LineCap.ROUND)
        cr.set_source_rgba(1, 1, 1, .20 if a == "niesel" else .28)
        for i in range(int(b * h / 1500)):
            x, y = (i * 83.7) % (b + 20), (i * 47.1) % h
            cr.move_to(x, y)
            cr.line_to(x - 3, y + (6 if a == "niesel" else 12))
        cr.stroke()
    if a == "schnee":
        for i in range(int(b * h / 1300)):
            m.kreis((i * 79.3) % b, (i * 43.7) % h, 1 + i % 3 * .7, (1, 1, 1, .30 + i % 3 * .15))
    if a == "gewitter":
        m.symbol("zap", b - 92, 14, 74, (1, .87, .36, .20), 1.2, voll=True)
    m.cr.rectangle(0, 0, b, h)                          # unten etwas dunkler, damit die Schrift überall gut steht
    cr.set_source(m.verlauf(0, h * .3, 0, h, (0, 0, 0, 0), (0, 0, 0, .16)))
    cr.fill()


W, W2 = (1, 1, 1, 1), (1, 1, 1, .74)


def grad(t):
    return "%d°" % round(t)


class _Wetter(MitOrt):
    eigener_grund, hell = True, False
    gruppe = "wetter"

    def anfang(self):
        o = self.ort()
        self.q = self.quelle(Wetter, round(o["breite"], 2), round(o["laenge"], 2))

    def daten(self):
        if self.probe:
            return self.quelle(Wetter).daten
        q = getattr(self, "q", None)
        return q.daten if q else None

    def takt(self):
        return self.naechste_minute(15)

    def fehlt(self, m):
        m.grund("#5d7a99", "#95abc0")
        m.f.text, m.f.text2, m.f.text3 = W, W2, (1, 1, 1, .6)
        if getattr(self, "q", None) is not None and self.q.fehler:
            m.leer("wifi-off", _("Kein Wetter"), _("Der Wetterdienst ist gerade nicht erreichbar."))
        else:
            m.leer("cloud-sun", self.ort()["name"], _("Lädt …"))

    @staticmethod
    def jetzt_index(d, probe):
        from .proben import T0
        t = T0 if probe else time.time()
        for i, s in enumerate(d["stunden"]):
            if s["zeit"] + 3600 > t:
                return i
        return max(0, len(d["stunden"]) - 24)

    @staticmethod
    def tag_index(d, probe):
        """heute in der Ortszeit; nach langem Schlaf können die Daten von gestern sein"""
        from .proben import T0
        t = T0 if probe else time.time()
        for i, x in enumerate(d["tage"]):
            if x["zeit"] + 86400 > t:
                return i
        return len(d["tage"]) - 1

    def stunde(self, d, t):
        g = time.gmtime(t + d["abstand"])
        return "%02d" % g.tm_hour if uhr24() else time.strftime("%I %p", g).lstrip("0")


@dabei
class WetterJetzt(_Wetter):
    art, symbol, farbe, groessen = "wetter", "cloud-sun", "#2b7bd0", ("s", "m", "l", "xl")
    name = _("Wetter")
    text = _("Jetzt, die nächsten Stunden und die ganze Woche.")
    suche = "weather temperatur regen vorhersage forecast"

    def malen(self, m):
        d = self.daten()
        if not d:
            return self.fehlt(m)
        cr, j = m.cr, d["jetzt"]
        i0, t0 = self.jetzt_index(d, self.probe), self.tag_index(d, self.probe)
        tage = d["tage"][t0:]
        from .proben import T0
        nun = T0 if self.probe else time.time()
        abend = min(abs(nun - tage[0]["auf"]), abs(nun - tage[0]["unter"])) < 2700
        himmel_malen(m, j["code"], j["tag"], abend)
        name = self.ort()["name"]
        g = self.groesse
        if g == "s":
            m.text(16, 13, name, 14, W, "halbfett", m.b - 32)
            m.text(14, 30, grad(j["temp"]), 46, W, "leicht", eng=-1.5)
            wetterbild(cr, j["code"], j["tag"], 28, 109, 30)
            m.text(16, 124, wort(j["code"]), 12, W, "mittel", 132)
            m.text(16, 140, _("H: {h}  T: {t}").format(h=grad(tage[0]["hoch"]), t=grad(tage[0]["tief"])), 11.5, W2, "mittel", ziffern=True)
            return
        # Kopf
        m.text(18, 13, name, 15, W, "halbfett", m.b * .5)
        m.text(16, 30, grad(j["temp"]), 42 if g == "m" else 54, W, "leicht", eng=-1.5)
        wetterbild(cr, j["code"], j["tag"], m.b - 32, 27, 32)
        m.text(m.b - 18, 45, wort(j["code"]), 12.5, W, "mittel", ausrichtung="r")
        m.text(m.b - 18, 61, _("H: {h}  T: {t}").format(h=grad(tage[0]["hoch"]), t=grad(tage[0]["tief"])), 12, W2, "mittel", ausrichtung="r",
               ziffern=True)
        # Stunden
        n = 6 if g != "xl" else 12
        x0, sb = 10, ((m.b - 20) / n if g != "xl" else (m.b - 20) / n)
        y = 88 if g == "m" else 102
        if g != "m":
            m.linie(18, y - 2, m.b - 18, y - 2, (1, 1, 1, .22))
            y += 8
        for k in range(n):
            if i0 + k >= len(d["stunden"]):
                break
            s = d["stunden"][i0 + k]
            x = x0 + (k + .5) * sb
            m.text(x, y, _("Jetzt") if k == 0 else self.stunde(d, s["zeit"]), 11, W2, "mittel", ausrichtung="m", ziffern=True)
            wetterbild(cr, s["code"], s["tag"], x, y + 28, 24)
            if s["regen"] >= 20:
                m.text(x, y + 39, "%d %%" % s["regen"], 8.5, "#a8e1ff", "halbfett", ausrichtung="m")
            m.text(x, y + 49, grad(s["temp"]), 13, W, "halbfett", ausrichtung="m", ziffern=True)
        if g == "m":
            return
        y += 74
        m.linie(18, y, m.b - 18, y, (1, 1, 1, .22))
        links = 18
        spalte = m.b - 36 if g == "l" else (m.b - 60) * .58
        self.woche(m, d, tage, links, y + 6, spalte, m.h - y - 14)
        if g == "xl":
            x = links + spalte + 24
            m.linie(x - 12, y + 12, x - 12, m.h - 16, (1, 1, 1, .22))
            b = (m.b - 18 - x) / 2
            for k, (sym, titel, wert) in enumerate((
                    ("thermometer", _("Gefühlt"), grad(j["gefuehlt"])), ("droplets", _("Feuchte"), "%d %%" % j["feuchte"]),
                    ("wind", _("Wind"), "%d km/h" % round(j["wind"])), ("sun", _("UV-Index"), "%d" % round(tage[0]["uv"])),
                    ("umbrella", _("Regen heute"), "%d %%" % tage[0]["regen"]), ("gauge", _("Luftdruck"), "%d hPa" % round(j["druck"])))):
                xx, yy = x + k % 2 * b, y + 12 + k // 2 * 47
                m.symbol(sym, xx, yy + 2, 13, W2, 2.2)
                m.text(xx + 18, yy, titel, 11.5, W2, breite=b - 20)
                m.text(xx, yy + 17, wert, 17, W, "halbfett", b, ziffern=True)

    def woche(self, m, d, tage, x, y, b, h):
        n = 5 if h < 175 else 6
        tage = tage[:n]
        z = h / n
        lo, hi = min(t["tief"] for t in tage), max(t["hoch"] for t in tage)
        for i, t in enumerate(tage):
            yy = y + (i + .5) * z
            wt = time.gmtime(t["zeit"] + d["abstand"] + 3600).tm_wday
            m.text(x, yy, _("Heute") if i == 0 else TAGE_KURZ[wt], 13, W, "halbfett", mitte_y=True)
            wetterbild(m.cr, t["code"], True, x + 66, yy, 22)
            if t["regen"] >= 20:
                m.text(x + 84, yy, "%d %%" % t["regen"], 10, "#a8e1ff", "halbfett", mitte_y=True, ziffern=True)
            m.text(x + 146, yy, grad(t["tief"]), 13, W2, "mittel", ausrichtung="r", mitte_y=True, ziffern=True)
            m.text(x + b, yy, grad(t["hoch"]), 13, W, "mittel", ausrichtung="r", mitte_y=True, ziffern=True)
            xb, bb = x + 155, b - 155 - 34
            m.kasten(xb, yy - 2.5, bb, 5, 2.5, (0, 0, 0, .20))
            sp = max(1, hi - lo)
            a, e = xb + bb * (t["tief"] - lo) / sp, xb + bb * (t["hoch"] - lo) / sp
            m.rund(a, yy - 2.5, max(6, (e - a) * m.a), 5, 2.5)
            m.cr.set_source(m.verlauf(xb, 0, xb + bb, 0, *[waerme(lo + sp * k / 4) for k in range(5)]))
            m.cr.fill()


def waerme(t):
    """Farbe zu einer Temperatur"""
    stufen = [(-15, "#7d8cff"), (-2, "#57b5ff"), (8, "#4fd0d8"), (16, "#8ddb6d"), (23, "#ffd34a"), (29, "#ff9a3a"), (36, "#ff5240")]
    if t <= stufen[0][0]:
        return rgb(stufen[0][1])
    for (a, f), (b, g) in zip(stufen, stufen[1:]):
        if t <= b:
            return mischen(f, g, (t - a) / (b - a))
    return rgb(stufen[-1][1])


@dabei
class Regen(_Wetter):
    art, symbol, farbe, groessen = "regen", "umbrella", "#3f6c97", "m"
    name = _("Regen und Temperatur")
    text = _("Der Verlauf für die nächsten 24 Stunden: Brauchst du heute einen Schirm?")
    suche = "rain umbrella schirm niederschlag"

    def malen(self, m):
        d = self.daten()
        if not d:
            return self.fehlt(m)
        i0 = self.jetzt_index(d, self.probe)
        s = d["stunden"][i0:i0 + 25]
        nass = max(range(len(s)), key=lambda i: s[i]["regen"]) if s else 0
        wird = s and s[nass]["regen"] >= 40
        m.grund(*(("#33506d", "#5b7e9c") if wird else ("#2b7bd0", "#6fb7f0")))
        if wird:
            erst = next(i for i, x in enumerate(s) if x["regen"] >= 40)
            satz = _("Regen wahrscheinlich") if erst == 0 else (
                _("Regen ab etwa {z} Uhr") if uhr24() else _("Regen ab etwa {z}")).format(z=self.stunde(d, s[erst]["zeit"]))
        else:
            satz = _("Kein Regen in Sicht")
        m.symbol("umbrella" if wird else "sun", 16, 14, 18, W, 2.1)
        m.text(41, 13, satz, 15, W, "halbfett", 210)
        m.text(m.b - 16, 15, self.ort()["name"], 12, W2, ausrichtung="r", breite=None)
        x, y, b, h = 18, 58, m.b - 36, 66
        sb = b / 24
        for i, k in enumerate(s[:24]):
            hh = h * k["regen"] / 100 * m.a
            if hh > 1:
                m.kasten(x + i * sb + 1.5, y + h - hh, sb - 3, hh, 2.5, "#8fd4ff", .55)
        t = [k["temp"] for k in s]
        m.kurve(x, y + 4, b, h - 22, t, "#ffe08a", dicke=2.4, flaeche=False)
        hoch, tief = max(range(len(t)), key=lambda i: t[i]), min(range(len(t)), key=lambda i: t[i])
        sp = max(.1, max(t) - min(t))
        for i in {hoch, tief}:
            xx, yy = x + b * i / (len(t) - 1), y + 4 + (h - 22) * (1 - (t[i] - min(t)) / sp)
            m.kreis(xx, yy, 3.4, "#fff3cf")
            m.text(max(26, min(m.b - 26, xx)), yy - 19 if i == hoch else yy + 4, grad(t[i]), 12, W, "halbfett", ausrichtung="m")
        m.linie(x, y + h, x + b, y + h, (1, 1, 1, .35))
        for i in range(0, 25, 6):
            if i < len(s):
                m.text(x + b * i / 24, y + h + 6, _("Jetzt") if i == 0 else self.stunde(d, s[i]["zeit"]), 10.5, W2, "mittel",
                       ausrichtung="l" if i == 0 else "r" if i == 24 else "m", ziffern=True)


@dabei
class Wind(_Wetter):
    art, symbol, farbe, groessen = "wind", "wind", MINT, "s"
    name = _("Wind")
    text = _("Kompass mit Windrichtung, Tempo und Böen.")
    suche = "wind kompass böen sturm"
    eigener_grund, hell = False, None

    def fehlt(self, m):
        m.leer("wind", self.ort()["name"], _("Kein Netz") if getattr(self, "q", None) and self.q.fehler else _("Lädt …"))

    def malen(self, m):
        d = self.daten()
        if not d:
            return self.fehlt(m)
        j = d["jetzt"]
        x, y, r = 82, 76, 56
        for i in range(48):
            w = i * math.pi / 24
            l = 7 if i % 12 == 0 else 5 if i % 4 == 0 else 3.5
            m.linie(x + math.sin(w) * (r - l), y - math.cos(w) * (r - l), x + math.sin(w) * r, y - math.cos(w) * r,
                    m.f.text2 if i % 12 == 0 else m.f.text3, 1.6 if i % 12 == 0 else 1)
        for i, n in enumerate((_("N"), _("O"), _("S"), _("W"))):
            w = i * math.pi / 2
            m.text(x + math.sin(w) * (r - 15), y - math.cos(w) * (r - 15), n, 11, ROT if i == 0 else m.f.text2, "fett", ausrichtung="m", mitte_y=True)
        cr = m.cr                                          # der Pfeil zeigt, wohin der Wind weht
        cr.save()
        cr.translate(x, y)
        cr.rotate(math.radians(j["richtung"] + 180))
        cr.set_line_width(3)
        cr.set_line_cap(cairo.LineCap.ROUND)
        cr.set_line_join(cairo.LineJoin.ROUND)
        cr.set_source_rgba(*rgb(MINT))
        cr.move_to(0, r - 2)
        cr.line_to(0, 22)
        cr.move_to(0, -22)
        cr.line_to(0, -r + 4)
        cr.stroke()
        cr.move_to(0, -r - 1)
        cr.line_to(-5.5, -r + 10)
        cr.line_to(5.5, -r + 10)
        cr.close_path()
        cr.fill_preserve()
        cr.stroke()
        cr.restore()
        m.text(x, y - 5, "%d" % round(j["wind"]), 25, None, "fett", ausrichtung="m", mitte_y=True, ziffern=True)
        m.text(x, y + 13, "km/h", 10, m.f.text2, "mittel", ausrichtung="m", mitte_y=True)
        m.text(x, 141, _("Böen {n} km/h").format(n=round(j["boeen"])), 11, m.f.text2, ausrichtung="m")


AQI = [(20, _("Gut"), "#3fc37a"), (40, _("Ordentlich"), "#9ccc3c"), (60, _("Mäßig"), "#f7c325"), (80, _("Schlecht"), "#ff8a2b"),
       (100, _("Sehr schlecht"), "#f0443e"), (1e9, _("Extrem schlecht"), "#9b3fc4")]


@dabei
class LuftUndPollen(MitOrt):
    art, gruppe, symbol, farbe, groessen = "luft", "wetter", "leaf", GRUEN, "sm"
    name = _("Luft und Pollen")
    text = _("Wie gut ist die Luft, und fliegt gerade, was dich zum Niesen bringt?")
    suche = "air quality pollen allergie feinstaub aqi heuschnupfen"

    def anfang(self):
        o = self.ort()
        self.q = self.quelle(Luft, round(o["breite"], 2), round(o["laenge"], 2))

    # Körner je m³: ab wann gering, mäßig, stark (Gräser reizen schon bei wenigen)
    SCHWELLEN = [(10, 50, 100), (10, 50, 200), (5, 20, 50), (5, 20, 50), (20, 100, 200), (5, 10, 40)]

    def malen(self, m):
        d = self.quelle(Luft).daten if self.probe else self.q.daten if getattr(self, "q", None) else None
        if not d or d.get("index") is None:
            return m.leer("leaf", self.ort()["name"], _("Kein Netz") if d or (getattr(self, "q", None) and self.q.fehler) else _("Lädt …"))
        n = d["index"]
        _g, w, f = next(a for a in AQI if n <= a[0])
        x, y, r = 82, 80, 52
        cr = m.cr
        for i in range(5):
            a0 = math.pi * .75 + i * math.pi * .3 + (.06 if i else 0)
            cr.new_sub_path()
            cr.arc(x, y, r, a0, math.pi * .75 + (i + 1) * math.pi * .3 - (.06 if i < 4 else 0))
            cr.set_line_width(9)
            cr.set_line_cap(cairo.LineCap.ROUND if i in (0, 4) else cairo.LineCap.BUTT)
            m.farbe(AQI[i][2])
            cr.stroke()
        a = math.pi * .75 + min(1, n / 100) * math.pi * 1.5 * m.a
        m.kreis(x + math.cos(a) * r, y + math.sin(a) * r, 8.5, m.f.karte)
        m.kreis(x + math.cos(a) * r, y + math.sin(a) * r, 5.5, m.f.text)
        m.text(x, y - 3, round(n), 32, None, "fett", ausrichtung="m", mitte_y=True, ziffern=True)
        m.text(x, y + 20, _("Luft"), 10.5, m.f.text2, "mittel", ausrichtung="m", mitte_y=True)
        m.text(8, 131, w, 13, f if m.f.dunkel else mischen(f, "#000000", .22), "halbfett", 148, ausrichtung="m")
        if self.groesse == "m":
            liste = [(name, v, s) for (_k, name), v, s in zip(Luft.POLLEN, d["pollen"], self.SCHWELLEN) if v is not None]
            m.text(178, 16, _("Pollen"), 13, None, "halbfett")
            if not liste:
                m.text(178, 40, _("Hier gibt es keine Pollendaten. Es gibt sie nur in Europa und zur Blütezeit."), 11.5, m.f.text2, breite=150,
                       zeilen=4)
            liste.sort(key=lambda e: -e[1] / e[2][2])
            for i, (name, v, s) in enumerate(liste[:4]):
                yy = 42 + i * 28
                stufe = sum(v >= z for z in s) if v >= 1 else 0
                m.text(178, yy, name, 12.5, m.f.text if stufe else m.f.text2)
                m.text(328, yy, (_("keine"), _("wenig"), _("mäßig"), _("stark"))[stufe if stufe else (1 if v >= 1 else 0)], 11, m.f.text2,
                       ausrichtung="r")
                for k in range(3):
                    voll = k < max(stufe, 1 if v >= 1 else 0)
                    m.kasten(178 + k * 51, yy + 18, 48, 4, 2, ("#3fc37a", "#f7c325", "#f0443e")[max(0, stufe - 1)] if voll else m.f.flaeche2)
