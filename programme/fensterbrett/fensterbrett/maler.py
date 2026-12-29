"""Zeichenhilfen: Text, Symbole, Karten, Ringe, Kurven. Alles in Punkten, die Vergrößerung macht der Aufrufer."""
import math

import cairo
from gi.repository import Gtk, Pango, PangoCairo

from .kern import RADIUS, rgb, mischen, helligkeit
from .symbole import SYMBOLE

DICKEN = {"leicht": 300, "normal": 400, "mittel": 500, "halbfett": 600, "fett": 700}
_schrift = [None]


def schrift():
    if _schrift[0] is None:
        s = Gtk.Settings.get_default()
        d = Pango.FontDescription.from_string((s and s.props.gtk_font_name) or "Inter 10")
        _schrift[0] = d.get_family() or "Inter"
    return _schrift[0]


class Farben:
    """Farben eines Widgets: hell oder dunkel, dazu die Systemfarbe"""

    def __init__(self, dunkel, akzent="#ff7a1a", glas=False):
        self.dunkel, self.glas = dunkel, glas
        self.akzent = rgb(akzent)
        v = (1, 1, 1) if dunkel else (.09, .09, .11)
        self.text = (*v, .96 if dunkel else .92)
        self.text2 = (*v, .66 if dunkel else .60)
        self.text3 = (*v, .40 if dunkel else .38)
        self.linie = (*v, .13 if dunkel else .10)
        self.flaeche = (*v, .11 if dunkel else .07)
        self.flaeche2 = (*v, .19 if dunkel else .13)
        self.karte = (.115, .115, .13, 1) if dunkel else (.985, .985, .99, 1)


class Maler:
    def __init__(self, cr, b, h, farben, kontext=None, maus=None, gedrueckt=None, auftritt=1.0):
        self.cr, self.b, self.h, self.f = cr, b, h, farben
        self.maus, self.gedrueckt, self.a = maus, gedrueckt, auftritt
        self.knoepfe = []               # (name, x, y, b, h, tun, ziehen)
        self.kontext = kontext

    # ---- Farbe und Form
    def farbe(self, f, a=1.0):
        self.cr.set_source_rgba(*rgb(f, a))

    def rund(self, x, y, b, h, r):
        cr = self.cr
        r = max(0, min(r, b / 2, h / 2))
        cr.new_sub_path()
        cr.arc(x + b - r, y + r, r, -math.pi / 2, 0)
        cr.arc(x + b - r, y + h - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        cr.close_path()

    def kasten(self, x, y, b, h, r, farbe, a=1.0):
        self.rund(x, y, b, h, r)
        self.farbe(farbe, a)
        self.cr.fill()

    def kreis(self, x, y, r, farbe, a=1.0):
        self.cr.new_sub_path()
        self.cr.arc(x, y, r, 0, 2 * math.pi)
        self.farbe(farbe, a)
        self.cr.fill()

    def linie(self, x1, y1, x2, y2, farbe=None, dicke=1.0, rund=False):
        cr = self.cr
        cr.set_line_cap(cairo.LineCap.ROUND if rund else cairo.LineCap.BUTT)
        cr.set_line_width(dicke)
        self.farbe(farbe or self.f.linie)
        cr.move_to(x1, y1)
        cr.line_to(x2, y2)
        cr.stroke()

    def verlauf(self, x1, y1, x2, y2, *farben):
        """Farbe oder (Stelle, Farbe)"""
        g = cairo.LinearGradient(x1, y1, x2, y2)
        for i, f in enumerate(farben):
            st, f = f if isinstance(f, tuple) and len(f) == 2 else (i / max(1, len(farben) - 1), f)
            g.add_color_stop_rgba(st, *rgb(f))
        return g

    def grund(self, *farben, schraeg=False):
        """ganze Karte mit Farbverlauf füllen (die runden Ecken schneidet die Kachel)"""
        self.cr.rectangle(0, 0, self.b, self.h)
        self.cr.set_source(self.verlauf(0, 0, self.b * .6 if schraeg else 0, self.h, *farben))
        self.cr.fill()

    def schein(self, x, y, r, farbe, a=.5):
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        f = rgb(farbe)
        g.add_color_stop_rgba(0, *f[:3], a)
        g.add_color_stop_rgba(1, *f[:3], 0)
        self.cr.set_source(g)
        self.cr.arc(x, y, r, 0, 2 * math.pi)
        self.cr.fill()

    # ---- Text
    def layout(self, text, groesse, dicke="normal", breite=None, zeilen=1, ausrichtung="l", ziffern=False, abstand=0,
               eng=0, familie=None):
        lay = PangoCairo.create_layout(self.cr) if self.kontext is None else Pango.Layout.new(self.kontext)
        d = Pango.FontDescription()
        d.set_family(familie or schrift())
        d.set_absolute_size(groesse * Pango.SCALE)
        d.set_weight(DICKEN.get(dicke, dicke))
        lay.set_font_description(d)
        lay.set_text(str(text), -1)
        attr = Pango.AttrList()
        if ziffern:
            attr.insert(Pango.attr_font_features_new("tnum=1"))
        if eng:
            attr.insert(Pango.attr_letter_spacing_new(int(eng * Pango.SCALE)))
        if breite is not None and " " not in str(text):
            attr.insert(Pango.attr_insert_hyphens_new(False))  # Dateinamen ohne falschen Trennstrich umbrechen
        lay.set_attributes(attr)
        if breite is not None:
            lay.set_width(int(max(1, breite) * Pango.SCALE))
            lay.set_ellipsize(Pango.EllipsizeMode.END)
            lay.set_height(-zeilen if zeilen > 0 else int(1e6) * Pango.SCALE)
            lay.set_wrap(Pango.WrapMode.WORD_CHAR)
        if abstand:
            lay.set_spacing(int(abstand * Pango.SCALE))
        lay.set_alignment({"l": Pango.Alignment.LEFT, "m": Pango.Alignment.CENTER, "r": Pango.Alignment.RIGHT}[ausrichtung])
        return lay

    def text(self, x, y, text, groesse=13, farbe=None, dicke="normal", breite=None, zeilen=1, ausrichtung="l", ziffern=False,
             abstand=0, eng=0, mitte_y=False, familie=None):
        """x: links, bei "m" die Mitte, bei "r" rechts (ohne breite). Gibt (Breite, Höhe) zurück."""
        lay = self.layout(text, groesse, dicke, breite, zeilen, ausrichtung, ziffern, abstand, eng, familie)
        b, h = lay.get_pixel_size()
        if breite is None:
            x -= {"l": 0, "m": b / 2, "r": b}[ausrichtung]
        if mitte_y:
            y -= h / 2
        self.farbe(farbe or self.f.text)
        self.cr.move_to(x, y)
        PangoCairo.update_layout(self.cr, lay)
        PangoCairo.show_layout(self.cr, lay)
        return b, h

    def messen(self, text, groesse, dicke="normal", ziffern=False, breite=None, zeilen=1, eng=0, familie=None):
        return self.layout(text, groesse, dicke, breite, zeilen, "l", ziffern, 0, eng, familie).get_pixel_size()

    def passend(self, text, groesse, dicke, breite, kleinste=9, **mehr):
        """größte Schriftgröße, mit der der Text in die Breite passt"""
        while groesse > kleinste and self.messen(text, groesse, dicke, **mehr)[0] > breite:
            groesse -= 1 if groesse < 24 else 2
        return groesse

    # ---- Symbole
    def symbol(self, name, x, y, g, farbe=None, dicke=2.0, voll=False, a=1.0):
        """Symbol mit der linken oberen Ecke bei x, y und der Kantenlänge g"""
        cr = self.cr
        cr.save()
        cr.translate(x, y)
        cr.scale(g / 24, g / 24)
        cr.set_line_width(dicke)
        cr.set_line_cap(cairo.LineCap.ROUND)
        cr.set_line_join(cairo.LineJoin.ROUND)
        cr.new_path()
        for z in SYMBOLE.get(name, "").split(" "):
            w = [float(v) for v in z[1:].split(",")] if len(z) > 1 else []
            if z[:1] == "M":
                cr.move_to(*w)
            elif z[:1] == "L":
                cr.line_to(*w)
            elif z[:1] == "C":
                cr.curve_to(*w)
            elif z[:1] == "Z":
                cr.close_path()
        self.farbe(farbe or self.f.text, a)
        if voll:
            cr.fill_preserve()
        cr.stroke()
        cr.restore()

    def marke(self, name, x, y, g, farbe, auf="#ffffff"):
        """Symbol auf einem runden Farbfeld, wie bei den Systemeinstellungen"""
        self.rund(x, y, g, g, g * .28)
        self.cr.set_source(self.verlauf(x, y, x, y + g, mischen(farbe, "#ffffff", .14), farbe))
        self.cr.fill()
        self.symbol(name, x + g * .2, y + g * .2, g * .6, auf)

    # ---- Bausteine
    def kopf(self, symbol, text, farbe=None, rechts=None, x=16, y=14):
        """Kopfzeile: kleines Symbol und Name"""
        farbe = farbe or self.f.akzent
        self.symbol(symbol, x, y + 1, 14, farbe, 2.4)
        r = self.text(self.b - 16, y, rechts, 12, self.f.text2, ausrichtung="r", ziffern=True)[0] + 8 if rechts else 0
        self.text(x + 19, y, text, 12, farbe, "halbfett", self.b - x - 19 - 14 - r)

    def ring(self, x, y, r, anteil, farbe, dicke=9, grund=None, start=0.0, bogen=1.0, verlauf=None):
        """anteil 0..1; bogen < 1: offener Bogen, unten offen"""
        cr = self.cr
        cr.set_line_width(dicke)
        cr.set_line_cap(cairo.LineCap.ROUND)
        a0 = -math.pi / 2 + start * 2 * math.pi if bogen >= 1 else math.pi / 2 + (1 - bogen) * math.pi
        self.farbe(grund or self.f.flaeche2)
        cr.new_sub_path()
        cr.arc(x, y, r, a0, a0 + 2 * math.pi * bogen)
        cr.stroke()
        anteil = max(0.0, min(1.0, anteil)) * self.a
        if anteil > .003:
            if verlauf:
                cr.set_source(self.verlauf(x - r, y, x + r, y, *verlauf))
            else:
                self.farbe(farbe)
            cr.new_sub_path()
            cr.arc(x, y, r, a0, a0 + 2 * math.pi * bogen * anteil)
            cr.stroke()

    def balken(self, x, y, b, h, anteil, farbe, grund=None):
        self.kasten(x, y, b, h, h / 2, grund or self.f.flaeche2)
        w = b * max(0.0, min(1.0, anteil)) * self.a
        if w > .5:
            self.kasten(x, y, max(w, h), h, h / 2, farbe)

    def kurve(self, x, y, b, h, werte, farbe, unten=None, oben=None, dicke=2, flaeche=True, glatt=True):
        """Linie mit weichem Verlauf darunter; werte von alt nach neu, None = Lücke am Anfang"""
        werte = [w for w in werte if w is not None]
        if len(werte) < 2:
            return
        lo = min(werte) if unten is None else unten
        hi = max(werte) if oben is None else oben
        sp = (hi - lo) or 1
        n = len(werte)
        p = [(x + b * i / (n - 1), y + h - h * max(0, min(1, (w - lo) / sp)) * self.a) for i, w in enumerate(werte)]
        cr = self.cr
        cr.new_path()
        cr.move_to(*p[0])
        for i in range(1, n):
            if glatt:
                mx = (p[i - 1][0] + p[i][0]) / 2
                cr.curve_to(mx, p[i - 1][1], mx, p[i][1], *p[i])
            else:
                cr.line_to(*p[i])
        if flaeche:
            linie = cr.copy_path()
            cr.line_to(x + b, y + h)
            cr.line_to(x, y + h)
            cr.close_path()
            f = rgb(farbe)
            cr.set_source(self.verlauf(0, y, 0, y + h, (*f[:3], .42), (*f[:3], .03)))
            cr.fill()
            cr.append_path(linie)
        cr.set_line_width(dicke)
        cr.set_line_join(cairo.LineJoin.ROUND)
        cr.set_line_cap(cairo.LineCap.ROUND)
        self.farbe(farbe)
        cr.stroke()

    def bild(self, flaeche, x, y, b, h, r=0, a=1.0):
        """Cairo-Bild zugeschnitten einpassen (füllt die ganze Fläche)"""
        cr = self.cr
        ib, ih = flaeche.get_width(), flaeche.get_height()
        if not ib or not ih:
            return
        s = max(b / ib, h / ih)
        cr.save()
        self.rund(x, y, b, h, r) if r else cr.rectangle(x, y, b, h)
        cr.clip()
        cr.translate(x + (b - ib * s) / 2, y + (h - ih * s) / 2)
        cr.scale(s, s)
        cr.set_source_surface(flaeche, 0, 0)
        cr.get_source().set_filter(cairo.Filter.GOOD if s < 1 else cairo.Filter.BILINEAR)
        cr.paint_with_alpha(a)
        cr.restore()

    # ---- Klickflächen
    def flaeche(self, name, x, y, b, h, tun, ziehen=False):
        """Klickfläche; Rückgabe: 0 ruhig, 1 Maus darüber, 2 gedrückt. ziehen: tun(x 0..1, y 0..1) auch beim Ziehen"""
        self.knoepfe.append((name, x, y, b, h, tun, ziehen))
        if self.gedrueckt == name:
            return 2
        m = self.maus
        return 1 if m and x <= m[0] < x + b and y <= m[1] < y + h else 0

    def knopf(self, name, x, y, b, h, tun, text=None, symbol=None, farbe=None, auf=None, r=None, groesse=13, dicke="mittel",
              symbolgroesse=None, voll=False):
        z = self.flaeche(name, x, y, b, h, tun)
        grund = rgb(farbe) if farbe else self.f.flaeche
        r = min(b, h) / 2 if r is None else r
        self.kasten(x, y, b, h, r, grund)
        if z:
            self.kasten(x, y, b, h, r, (0, 0, 0, .16) if z == 2 and farbe else (*self.f.text[:3], .10 if z == 1 else .20))
        if auf is None:
            auf = self.f.text if not farbe else ("#ffffff" if helligkeit(farbe) < .72 else "#1c1c1e")
        if symbol:
            g = symbolgroesse or min(b, h) * .5
            sx = x + (b - g) / 2 if not text else x + 10
            self.symbol(symbol, sx, y + (h - g) / 2, g, auf, 2.2, voll=voll)
            if text:
                self.text(sx + g + 6, y + h / 2, text, groesse, auf, dicke, b - g - 24, mitte_y=True)
        elif text:
            self.text(x + b / 2, y + h / 2, text, groesse, auf, dicke, ausrichtung="m", mitte_y=True)
        return z

    def leer(self, symbol, titel, text=None, knopf=None, tun=None):
        """Hinweis, wenn es (noch) nichts zu zeigen gibt"""
        klein = self.b < 200
        y = self.h / 2 - (44 if knopf else 34)
        self.symbol(symbol, self.b / 2 - 13, y, 26, self.f.text3, 1.8)
        y += 32
        y += self.text(14, y, titel, 13, self.f.text, "halbfett", self.b - 28, 2, "m")[1] + 2
        if text and not (klein and knopf):
            y += self.text(18, y, text, 11.5, self.f.text2, "normal", self.b - 36, 3 if self.h > 200 or not knopf else 1, "m")[1]
        if knopf:
            w = min(self.b - 28, self.messen(knopf, 12, "mittel")[0] + 26)
            self.knopf("leer", (self.b - w) / 2, y + 6, w, 26, tun, knopf, farbe=self.f.akzent, groesse=12)


def karte_schneiden(cr, b, h, r=RADIUS):
    """Pfad der Kartenform: Ecken wie am Mac (etwas runder auslaufend als ein Kreisbogen)"""
    k = r * 1.18
    c = r * .28
    cr.new_path()
    cr.move_to(k, 0)
    cr.line_to(b - k, 0)
    cr.curve_to(b - c, 0, b, c, b, k)
    cr.line_to(b, h - k)
    cr.curve_to(b, h - c, b - c, h, b - k, h)
    cr.line_to(k, h)
    cr.curve_to(c, h, 0, h - c, 0, h - k)
    cr.line_to(0, k)
    cr.curve_to(0, c, c, 0, k, 0)
    cr.close_path()
