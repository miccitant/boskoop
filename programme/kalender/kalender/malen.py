"""Farben, Text und Terminkästchen zeichnen. Alles, was mehrere Ansichten brauchen."""
import math

import cairo
import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Pango, PangoCairo  # noqa: E402

from .text import _, uhr  # noqa: E402

FARBEN = ("#ff3b30", "#ff9500", "#ffcc00", "#34c759", "#30b0c7", "#007aff", "#5856d6", "#af52de", "#ff2d55", "#a2845e", "#8e8e93")


def bewegung():
    """Bewegung reduzieren (Bedienungshilfen) schaltet jede Animation ab"""
    return Gtk.Settings.get_default().get_property("gtk-enable-animations")


def rgb(hexa):
    return tuple(int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5))


def hexa(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(x * 255))) for x in c[:3])


def mischen(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def helligkeit(c):
    f = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]


def kontrast(a, b):
    x, y = sorted((helligkeit(a), helligkeit(b)))
    return (y + 0.05) / (x + 0.05)


def lesbar(farbe, grund, ziel, soll=4.5):
    """farbe Richtung ziel (Schwarz oder Weiß) schieben, bis sie auf grund gut lesbar ist"""
    k = 0.0
    while kontrast(farbe, grund) < soll and k < 1:
        k += 0.08
        farbe = mischen(farbe, ziel, 0.12)
    return farbe


class Thema:
    """Farben des Systems, einmal gelesen und bis zum nächsten Themenwechsel gemerkt"""

    def __init__(self, widget):
        self.widget = widget
        self.lesen()

    def lesen(self):
        k = self.widget.get_style_context()

        def farbe(name, ersatz):
            ok, c = k.lookup_color(name)
            return (c.red, c.green, c.blue) if ok else ersatz
        self.basis = farbe("theme_base_color", (1, 1, 1))
        self.text = farbe("theme_text_color", (0.13, 0.13, 0.14))
        self.grund = farbe("theme_bg_color", (0.96, 0.96, 0.96))
        self.akzent = farbe("theme_selected_bg_color", (0, 0.48, 1))
        self.auf_akzent = farbe("theme_selected_fg_color", (1, 1, 1))
        self.dunkel = helligkeit(self.basis) < 0.3
        self.leise = mischen(self.basis, self.text, 0.56 if not self.dunkel else 0.60)
        self.linie = mischen(self.basis, self.text, 0.105)
        self.linie_schwach = mischen(self.basis, self.text, 0.055)
        self.neben = mischen(self.basis, self.text, 0.022 if not self.dunkel else 0.03)
        self.jetzt = (1.0, 0.27, 0.23)
        self._stile = {}
        self.schrift = self.widget.get_pango_context().get_font_description().copy()
        self.punkt = (self.schrift.get_size() / Pango.SCALE) or 10
        self._schriften = {}
        self.layouts = {}
        self.zeile = zeilenhoehe(self.widget, self.font(1.0))

    def font(self, faktor=1.0, dicke=400):
        s = (round(faktor, 3), dicke)
        if s not in self._schriften:
            f = self.schrift.copy()
            f.set_size(int(self.punkt * faktor * Pango.SCALE))
            f.set_weight(Pango.Weight(dicke) if dicke in (400, 500, 600, 700) else Pango.Weight.NORMAL)
            self._schriften[s] = f
        return self._schriften[s]

    def stil(self, farbe, art="weich"):
        """(Fläche, Text, Streifen) für einen Termin in dieser Farbe"""
        s = (farbe, art)
        if s not in self._stile:
            c = rgb(farbe)
            if art == "voll":
                flaeche = mischen(c, (0, 0, 0), 0.12) if self.dunkel else c
                schrift = (1, 1, 1) if kontrast(flaeche, (1, 1, 1)) > 2.6 else lesbar(mischen(c, (0, 0, 0), 0.6), flaeche, (0, 0, 0))
                self._stile[s] = (flaeche, schrift, schrift)
            else:
                flaeche = mischen(self.basis, c, 0.30 if self.dunkel else 0.17)
                ziel = (1, 1, 1) if self.dunkel else (0, 0, 0)
                start = mischen(c, ziel, 0.55 if self.dunkel else 0.35)
                grund = self.basis if art == "strich" else flaeche
                self._stile[s] = (flaeche if art != "strich" else self.basis, lesbar(start, grund, ziel, 5.2), c)
        return self._stile[s]


def rund(cr, x, y, b, h, r, links=True, rechts=True):
    r = max(0, min(r, b / 2, h / 2))
    rl, rr = r if links else 0, r if rechts else 0
    cr.new_sub_path()
    cr.arc(x + b - rr, y + rr, rr, -math.pi / 2, 0)
    cr.arc(x + b - rr, y + h - rr, rr, 0, math.pi / 2)
    cr.arc(x + rl, y + h - rl, rl, math.pi / 2, math.pi)
    cr.arc(x + rl, y + rl, rl, math.pi, 1.5 * math.pi)
    cr.close_path()


def text(cr, thema, s, x, y, font, farbe, breite=None, *, mitte=False, rechts=False, hoehe=None, durch=False):
    """Zeichnet Text und liefert (Breite, Höhe). Mit hoehe: umbrechen, so viele Zeilen, wie hineinpassen.
    Fertig gesetzter Text wird gemerkt, das spart beim Rollen das meiste."""
    schl = (s, id(font), breite and int(breite), mitte, rechts, hoehe and int(hoehe), durch)
    fach = thema.layouts
    lay = fach.get(schl)
    if lay is None:
        if len(fach) > 1500:
            fach.clear()
        lay = fach[schl] = _setzen(thema, *schl, font)
    if breite is None and (mitte or rechts):
        b = lay.get_pixel_size()[0]
        x -= b / 2 if mitte else b
    cr.set_source_rgba(*farbe) if len(farbe) == 4 else cr.set_source_rgb(*farbe)
    cr.move_to(x, y)
    PangoCairo.show_layout(cr, lay)
    cr.new_path()                   # sonst zieht der nächste Kreis eine Linie vom Text her
    return lay.get_pixel_size()


def _setzen(thema, s, _id, breite, mitte, rechts, hoehe, durch, font):
    lay = thema.widget.create_pango_layout(s)
    lay.set_font_description(font)
    if durch:
        a = Pango.AttrList()
        a.insert(Pango.attr_strikethrough_new(True))
        lay.set_attributes(a)
    if breite is not None:
        lay.set_width(max(1, breite) * Pango.SCALE)
        lay.set_ellipsize(Pango.EllipsizeMode.END)
        if hoehe:
            lay.set_wrap(Pango.WrapMode.WORD_CHAR)
            lay.set_height(hoehe * Pango.SCALE)
        if mitte:
            lay.set_alignment(Pango.Alignment.CENTER)
        elif rechts:
            lay.set_alignment(Pango.Alignment.RIGHT)
    return lay


_masse = {}


def masse(widget, s, font):
    schl = (s, font.to_string())
    if schl not in _masse:
        if len(_masse) > 3000:
            _masse.clear()
        _masse[schl] = _messen(widget, s, font)
    return _masse[schl]


def _messen(widget, s, font):
    lay = widget.create_pango_layout(s)
    lay.set_font_description(font)
    return lay.get_pixel_size()


def zeilenhoehe(widget, font):
    h = getattr(font, "_h", None)
    if h is None:
        h = _messen(widget, "Ég", font)[1]
        try:
            font._h = h
        except AttributeError:
            pass
    return h


def schraffur(cr, x, y, b, h, farbe, abstand=7, dicke=2.2):
    """Schräge Streifen (vorläufig, Reisezeit)"""
    cr.save()
    cr.rectangle(x, y, b, h)
    cr.clip()
    cr.set_source_rgba(*farbe)
    cr.set_line_width(dicke)
    i = -h
    while i < b:
        cr.move_to(x + i, y + h)
        cr.line_to(x + i + h, y)
        i += abstand
    cr.stroke()
    cr.restore()


def haken(cr, x, y, r, farbe, an, dicke=1.5):
    """Runder Kreis zum Abhaken"""
    cr.set_line_width(dicke)
    cr.set_source_rgb(*farbe)
    cr.new_path()
    cr.arc(x, y, r, 0, 2 * math.pi)
    if an:
        cr.fill()
        cr.set_source_rgb(1, 1, 1)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.move_to(x - r * 0.42, y + r * 0.05)
        cr.line_to(x - r * 0.1, y + r * 0.38)
        cr.line_to(x + r * 0.45, y - r * 0.32)
        cr.stroke()
        cr.set_line_cap(cairo.LINE_CAP_BUTT)
    else:
        cr.stroke()


def kamera(cr, x, y, g, farbe):
    """Kleine Videokamera (g = Höhe)"""
    cr.set_source_rgb(*farbe)
    rund(cr, x, y, g * 1.05, g * 0.8, g * 0.2)
    cr.fill()
    cr.move_to(x + g * 1.2, y + g * 0.4)
    cr.line_to(x + g * 1.6, y + g * 0.1)
    cr.line_to(x + g * 1.6, y + g * 0.7)
    cr.close_path()
    cr.fill()


# ------------------------------------------------------------------ Termine
class Stil:
    """Wie ein Termin aussieht: Einstellungen und Zustand zu fertigen Farben"""

    def __init__(self, thema, einst, t, farbe, gewaehlt=False, blass=False):
        art = einst["stil"]
        self.offen = t.antwort == "NEEDS-ACTION" or t.status == "vorlaeufig" or t.antwort == "TENTATIVE"
        self.weg = t.antwort == "DECLINED" or t.status == "abgesagt"
        self.durch = self.weg or (t.art == "aufgabe" and t.erledigt)
        self.flaeche, self.text, self.streifen = thema.stil(farbe, "voll" if gewaehlt else art)
        self.voll = gewaehlt or art == "voll"
        self.linie = art == "strich" and not gewaehlt
        self.deck = 0.38 if blass else 0.6 if einst["vergangenes"] and not gewaehlt and t.art != "aufgabe" and t.vorbei else 1.0
        self.grund = thema.basis
        self.gewaehlt = gewaehlt


def _zeichnen(cr, stil, x, y, b, h, malen):
    if stil.deck < 1:
        cr.save()
        cr.rectangle(x - 2, y - 2, b + 4, h + 4)
        cr.clip()
        cr.push_group()
        malen()
        cr.pop_group_to_source()
        cr.paint_with_alpha(stil.deck)
        cr.restore()
    else:
        malen()


def kaestchen(cr, stil, x, y, b, h, r=5, links=True, rechts=True):
    """Fläche eines Termins mit farbigem Streifen links"""
    # Trennt übereinanderliegende Termine sauber voneinander
    rund(cr, x - 1, y - 1, b + 2, h + 2, r + 1, links, rechts)
    cr.set_source_rgb(*stil.grund)
    cr.fill()
    rund(cr, x, y, b, h, r, links, rechts)
    if stil.weg:
        cr.set_source_rgb(*stil.grund)
        cr.fill_preserve()
        cr.set_source_rgba(*stil.streifen, 0.55)
        cr.save()
        cr.clip_preserve()
        cr.set_line_width(2)
        cr.stroke()
        cr.restore()
    else:
        cr.set_source_rgb(*stil.flaeche)
        cr.fill_preserve()
        cr.save()
        cr.clip()
        if stil.offen:
            schraffur(cr, x, y, b, h, (*(stil.text if stil.voll else stil.streifen), 0.16))
        if links and not stil.voll:
            cr.set_source_rgb(*stil.streifen)
            cr.rectangle(x, y, 3, h)
            cr.fill()
        cr.restore()
        if stil.linie:
            rund(cr, x + 0.5, y + 0.5, b - 1, h - 1, r, links, rechts)
            cr.set_source_rgba(*stil.streifen, 0.45)
            cr.set_line_width(1)
            cr.stroke()


def block(cr, thema, einst, t, farbe, x, y, b, h, *, gewaehlt=False, blass=False, zeit=None):
    """Ein Termin mit Uhrzeit in Tag und Woche"""
    stil = Stil(thema, einst, t, farbe, gewaehlt, blass)
    g = einst["groesse"]

    def malen():
        kaestchen(cr, stil, x, y, b, h)
        cr.save()
        cr.rectangle(x, y, b - 2, h)
        cr.clip()
        fett, klein = thema.font(0.92 * g, 600), thema.font(0.84 * g)
        zh = zeilenhoehe(thema.widget, fett)
        kh = zeilenhoehe(thema.widget, klein)
        links = 7 if not stil.voll else 6
        breite = b - links - 4
        if t.art == "aufgabe":
            r = min(6, h / 2 - 2)
            haken(cr, x + links + r, y + min(h / 2, zh / 2 + 2), r, stil.streifen, t.erledigt)
            links += 2 * r + 5
            breite -= 2 * r + 5
        wann = zeit or uhr(t.beginn, True)
        titel = t.titel or _("Ohne Titel")
        if breite > 12:
            if h < zh + kh + 3 or t.art == "aufgabe":          # nur eine Zeile: Titel und Zeit nebeneinander
                f = fett if h >= zh else thema.font(0.8 * g, 600)
                hoehe = zeilenhoehe(thema.widget, f)
                tb, _h = text(cr, thema, titel, x + links, y + (min(h, zh + 4) - hoehe) / 2, f, stil.text, breite, durch=stil.durch)
                if breite - tb > 40 and t.art != "aufgabe":
                    text(cr, thema, wann, x + links + tb + 6, y + (min(h, zh + 4) - kh) / 2 + 0.5, klein, (*stil.text, 0.8), breite - tb - 6)
            else:
                platz = h - 5
                zeilen = max(1, int((platz - kh) // zh)) if h > zh * 2 + kh + 5 else 1
                _b, th = text(cr, thema, titel, x + links, y + 3, fett, stil.text, breite, hoehe=zh * min(zeilen, 4) + 2 if zeilen > 1 else None,
                              durch=stil.durch)
                yy = y + 3 + th
                if yy + kh <= y + h and t.art != "aufgabe":
                    ganz = zeit or (uhr(t.beginn) + "–" + uhr(t.ende) if h > 60 or breite > 90 else wann)
                    text(cr, thema, ganz, x + links, yy, klein, (*stil.text, 0.82), breite - (16 if t.link else 0))
                    if t.link and breite > 60:
                        kamera(cr, x + b - 19, yy + kh * 0.22, kh * 0.55, stil.text)
                    yy += kh
                if t.ort and einst["ort_zeigen"] and yy + kh <= y + h:
                    text(cr, thema, t.ort.replace("\n", ", "), x + links, yy, klein, (*stil.text, 0.72), breite, hoehe=y + h - yy - 2
                         if yy + 2 * kh <= y + h else None)
        cr.restore()
    _zeichnen(cr, stil, x, y, b, h, malen)


def balken(cr, thema, einst, t, farbe, x, y, b, h, *, links=True, rechts=True, gewaehlt=False, blass=False, zeit=False):
    """Ganztägig oder mehrtägig: ein Balken; Termine mit Uhrzeit im Monat: Punkt, Titel, Zeit"""
    stil = Stil(thema, einst, t, farbe, gewaehlt, blass)
    g = einst["groesse"]
    f = thema.font(0.88 * g, 500 if t.art != "feiertag" else 600)
    klein = thema.font(0.80 * g)

    def malen():
        zh = zeilenhoehe(thema.widget, f)
        ty = y + (h - zh) / 2
        titel = t.titel or _("Ohne Titel")
        if t.art == "aufgabe":
            if gewaehlt:
                kaestchen(cr, stil, x, y, b, h, 4)
            r = min(5.5, h / 2 - 2.5)
            c = stil.text if gewaehlt else stil.streifen
            haken(cr, x + 5 + r, y + h / 2, r, c, t.erledigt, 1.3)
            farbe_ = stil.text if gewaehlt else thema.leise if t.erledigt else thema.text
            wann = uhr(t.beginn, True) if zeit and not t.ganztags else ""
            wb = masse(thema.widget, wann, klein)[0] if wann and b > 110 else 0
            text(cr, thema, titel, x + 11 + 2 * r, ty, f, farbe_, b - 15 - 2 * r - wb, durch=stil.durch)
            if wb:
                text(cr, thema, wann, x + b - wb - 4, y + (h - zeilenhoehe(thema.widget, klein)) / 2, klein, thema.leise)
        elif zeit and not t.als_balken:
            if gewaehlt:
                kaestchen(cr, stil, x, y, b, h, 4)
            c = stil.text if gewaehlt else stil.streifen
            rund(cr, x + 3, y + 3, 3, h - 6, 1.5)
            cr.set_source_rgb(*c)
            if stil.weg or stil.offen:
                cr.set_line_width(1)
                cr.stroke()
            else:
                cr.fill()
            wann = uhr(t.beginn, True) if einst["zeit_im_monat"] else ""
            wb = masse(thema.widget, wann, klein)[0] if wann and b > 70 else 0
            text(cr, thema, titel, x + 10, ty, f, stil.text if gewaehlt else thema.text, b - 16 - wb, durch=stil.durch)
            if wb:
                text(cr, thema, wann, x + b - wb - 4, y + (h - zeilenhoehe(thema.widget, klein)) / 2, klein,
                     (*stil.text, 0.85) if gewaehlt else thema.leise)
        else:
            kaestchen(cr, stil, x, y, b, h, 4, links, rechts)
            wann = uhr(t.beginn, True) + " " if not t.ganztags and links else ""
            text(cr, thema, wann + titel, x + (8 if links and not stil.voll else 6), ty, f, stil.text, b - 12, durch=stil.durch)
    _zeichnen(cr, stil, x, y, b, h, malen)


class Lauf:
    """Eine kurze, weiche Bewegung von a nach b; bei „Bewegung reduzieren“ springt sie sofort ans Ziel"""

    def __init__(self, widget, von, nach, setzen, ms=240, fertig=None):
        self.widget, self.von, self.nach, self.setzen, self.fertig = widget, von, nach, setzen, fertig
        self.dauer, self.start, self.uhr = ms * 1000, None, 0
        if not bewegung() or not widget.get_mapped() or von == nach:
            setzen(nach)
            if fertig:
                fertig()
        else:
            self.uhr = widget.add_tick_callback(self._takt)

    def _takt(self, _w, takt):
        jetzt = takt.get_frame_time()
        if self.start is None:
            self.start = jetzt
        k = min(1.0, (jetzt - self.start) / self.dauer)
        self.setzen(self.von + (self.nach - self.von) * (1 - (1 - k) ** 3))
        if k >= 1:
            self.uhr = 0
            if self.fertig:
                self.fertig()
            return False
        return True

    def halt(self):
        if self.uhr:
            self.widget.remove_tick_callback(self.uhr)
            self.uhr = 0
