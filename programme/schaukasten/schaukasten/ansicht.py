"""Die Seitenansicht: alle Seiten eines Dokuments untereinander, nur Sichtbares wird gerechnet.

Gerechnet wird in kleinen Happen, wenn GTK Zeit hat (nie blockierend). Bis eine Seite fertig ist, steht
die alte, unscharfe Fassung oder eine helle Fläche mit „wird geladen“ da. Sehr große Zoomstufen rechnen
nur den sichtbaren Ausschnitt.
"""
import math
import time
from collections import OrderedDict

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, GObject, Pango, PangoCairo  # noqa: E402
import cairo  # noqa: E402

from .modell import dreh_matrix  # noqa: E402
from .text import _  # noqa: E402

ABSTAND = 14          # zwischen Seiten (logische Pixel)
RAND = 18
SPEICHER = 180 * 1024 * 1024      # Bytes für fertige Seiten
GROSS = 7_000_000                 # ab so vielen Pixeln nur den sichtbaren Ausschnitt rechnen


class Zwischenspeicher:
    def __init__(self):
        self.d = OrderedDict()
        self.bytes = 0

    def holen(self, k):
        v = self.d.get(k)
        if v is not None:
            self.d.move_to_end(k)
        return v

    def legen(self, k, fl):
        if k in self.d:
            self.bytes -= self._groesse(self.d.pop(k))
        self.d[k] = fl
        self.bytes += self._groesse(fl)
        while self.bytes > SPEICHER and len(self.d) > 1:
            _k, alt = self.d.popitem(last=False)
            self.bytes -= self._groesse(alt)

    @staticmethod
    def _groesse(fl):
        return fl[0].get_stride() * fl[0].get_height()

    def irgendeine(self, seiten_schluessel):
        """beste vorhandene Fassung einer Seite (egal welcher Maßstab), ganze Seite"""
        best = None
        for k, v in reversed(self.d.items()):
            if k[0] == seiten_schluessel and k[2] is None:
                if best is None or k[1] > best[0]:
                    best = (k[1], v)
        return best[1] if best else None

    def leeren(self):
        self.d.clear()
        self.bytes = 0


class Flaeche(Gtk.DrawingArea, Gtk.Scrollable):
    """zeichnet das Dokument; steckt in einem Gtk.ScrolledWindow (eigene Rollbalken-Anpassung)"""
    __gtype_name__ = "SchaukastenFlaeche"
    hadjustment = GObject.Property(type=Gtk.Adjustment)
    vadjustment = GObject.Property(type=Gtk.Adjustment)
    hscroll_policy = GObject.Property(type=Gtk.ScrollablePolicy, default=Gtk.ScrollablePolicy.MINIMUM)
    vscroll_policy = GObject.Property(type=Gtk.ScrollablePolicy, default=Gtk.ScrollablePolicy.MINIMUM)

    __gsignals__ = {
        "seite-gewechselt": (GObject.SignalFlags.RUN_FIRST, None, (int,)),
        "zoom-gewechselt": (GObject.SignalFlags.RUN_FIRST, None, ()),
        "auswahl-gewechselt": (GObject.SignalFlags.RUN_FIRST, None, ()),
    }

    def __init__(self, fenster):
        super().__init__()
        self.fenster = fenster
        self.dok = None
        self.zoom = 1.0
        self.passend = "breite"       # "breite", "ganz" oder None (fester Zoom)
        self.lagen = []                # [(x, y, b, h)] je Seite in Inhaltskoordinaten (logische Pixel)
        self.inhalt = (1, 1)
        self.speicher = Zwischenspeicher()
        self.auftraege = []
        self._arbeit = None
        self._zoom_ruhe = 0
        self.aktuelle = 0
        self.textauswahl = None        # {seite: (von, bis)} Zeichenindizes
        self._ziehen = None
        self.treffer = []              # Suche: [(seite, (x0, y0, x1, y1) Grundlage)]
        self.treffer_jetzt = -1
        self.text_zeigen = False       # Bilder: allen erkannten Text hervorheben (Knopf unten rechts)
        self.rechteck = None           # Bilder: Rechteckauswahl (x, y, b, h) in Bildpixeln
        self.werkzeug = "text"
        self.ueberschreiben = {}       # Seite -> Fläche (Live-Vorschau beim Farbe anpassen)
        self._h = self._v = None
        self.set_can_focus(True)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK |
                        Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.SCROLL_MASK |
                        Gdk.EventMask.SMOOTH_SCROLL_MASK | Gdk.EventMask.TOUCHPAD_GESTURE_MASK)
        self.connect("notify::hadjustment", self._adj_neu)
        self.connect("notify::vadjustment", self._adj_neu)
        self.connect("size-allocate", lambda *_: self.neu_anordnen(behalten=True))
        self.connect("button-press-event", self._druck)
        self.connect("motion-notify-event", self._bewegung)
        self.connect("button-release-event", self._los)
        self.connect("scroll-event", self._rollen)
        self.zoom_geste = Gtk.GestureZoom.new(self)
        self.zoom_geste.connect("begin", self._geste_start)
        self.zoom_geste.connect("scale-changed", self._geste)

    # ---------------------------------------------------------------- Rollbalken
    def _adj_neu(self, *_a):
        for name in ("_h", "_v"):
            adj = self.get_property("hadjustment" if name == "_h" else "vadjustment")
            alt = getattr(self, name)
            if adj is alt:
                continue
            if alt is not None and getattr(self, name + "_sig", None):
                alt.disconnect(getattr(self, name + "_sig"))
            setattr(self, name, adj)
            if adj is not None:
                setattr(self, name + "_sig", adj.connect("value-changed", self._gerollt))
        self._adj_setzen()

    def _adj_setzen(self, x=None, y=None):
        a = self.get_allocation()
        for adj, gesamt, sicht, wert in ((self._h, self.inhalt[0], a.width, x), (self._v, self.inhalt[1], a.height, y)):
            if adj is None:
                continue
            w = adj.get_value() if wert is None else wert
            w = max(0, min(w, max(0, gesamt - sicht)))
            adj.configure(w, 0, max(gesamt, sicht), sicht * 0.1, sicht * 0.9, sicht)

    def _gerollt(self, *_a):
        self.queue_draw()
        self._aktuelle_bestimmen()

    def versatz(self):
        return (self._h.get_value() if self._h else 0, self._v.get_value() if self._v else 0)

    # ---------------------------------------------------------------- Dokument und Anordnung
    def zeigen(self, dok, seite=0):
        self.dok = dok
        self.textauswahl = None
        self.text_zeigen = False
        self.treffer, self.treffer_jetzt = [], -1
        self.rechteck = None
        self.werkzeug = "text" if dok and dok.art == "pdf" else "rechteck"
        self.passend = "breite" if dok and dok.art == "pdf" else "ganz"
        self.auftraege = []
        self.neu_anordnen()
        self.zu_seite(seite, weich=False)
        self.queue_draw()

    def einheit(self):
        """logische Pixel je Seiteneinheit bei 100 %: PDF 1 pt = 1 px, Bild 1 Bildpixel = 1 Gerätepixel"""
        if self.dok and self.dok.art == "bild":
            return 1.0 / max(1, self.get_scale_factor())
        return 1.0

    def neu_anordnen(self, behalten=False):
        """Lage aller Seiten neu; behalten: Mitte des Sichtbaren bleibt, wo sie ist"""
        a = self.get_allocation()
        if not self.dok or a.width < 2:
            self.lagen, self.inhalt = [], (a.width, a.height)
            self._adj_setzen()
            return
        anker = self._anker() if behalten and self.lagen else None
        seiten = self.dok.seiten
        if self.passend and seiten:
            if self.passend == "breite":
                breit = max(s.groesse()[0] for s in seiten)
                z = (a.width - 2 * RAND) / max(breit, 1)
                if len(seiten) == 1:              # eine Seite ganz zeigen
                    w, h = seiten[0].groesse()
                    z = min(z, (a.height - 2 * RAND) / max(h, 1))
            else:
                w, h = seiten[0].groesse()
                z = min((a.width - 2 * RAND) / max(w, 1), (a.height - 2 * RAND) / max(h, 1))
                z = min(z, self.einheit() * 1.0) if self.dok.art == "bild" else z
            self.zoom = max(0.02, z)
        z = self.zoom
        lagen, y, breit = [], RAND, 0
        for s in seiten:
            w, h = s.groesse()
            lagen.append([0, y, w * z, h * z])
            y += h * z + ABSTAND
            breit = max(breit, w * z)
        gesamt_b = max(a.width, breit + 2 * RAND)
        for l in lagen:
            l[0] = (gesamt_b - l[2]) / 2
        gesamt_h = max(a.height, y - ABSTAND + RAND)
        if len(seiten) == 1 and lagen:            # einzelne Seite senkrecht mittig
            lagen[0][1] = max(RAND, (gesamt_h - lagen[0][3]) / 2)
        self.lagen = [tuple(l) for l in lagen]
        self.inhalt = (gesamt_b, gesamt_h)
        if anker:
            self._anker_setzen(anker)
        else:
            self._adj_setzen()
        self.queue_draw()
        self.emit("zoom-gewechselt")

    def _anker(self):
        a = self.get_allocation()
        ox, oy = self.versatz()
        return self.punkt_auf_seite(ox + a.width / 2, oy + a.height / 2, inhalt=True, naechste=True)

    def _anker_setzen(self, anker, sx=None, sy=None):
        """Seitenpunkt anker = (i, px, py) an Bildschirmstelle (sx, sy) bringen (Standard: Mitte)"""
        a = self.get_allocation()
        i, px, py = anker
        if i is None or i >= len(self.lagen):
            self._adj_setzen()
            return
        x, y, _b, _h = self.lagen[i]
        sx = a.width / 2 if sx is None else sx
        sy = a.height / 2 if sy is None else sy
        self._adj_setzen(x + px * self.zoom - sx, y + py * self.zoom - sy)

    def punkt_auf_seite(self, x, y, inhalt=False, naechste=False):
        """Bildschirm- (oder Inhalts-)punkt -> (seite, x, y) in Seitenkoordinaten (gedreht, Einheiten)"""
        if not inhalt:
            ox, oy = self.versatz()
            x, y = x + ox, y + oy
        beste, abst = None, 1e18
        for i, (lx, ly, lb, lh) in enumerate(self.lagen):
            if lx <= x <= lx + lb and ly <= y <= ly + lh:
                return i, (x - lx) / self.zoom, (y - ly) / self.zoom
            if naechste:
                d = 0 if ly <= y <= ly + lh else min(abs(y - ly), abs(y - ly - lh))
                if d < abst:
                    beste, abst = i, d
        if naechste and beste is not None:
            lx, ly, lb, lh = self.lagen[beste]
            return beste, min(max((x - lx) / self.zoom, 0), lb / self.zoom), min(max((y - ly) / self.zoom, 0), lh / self.zoom)
        return None, 0, 0

    def zoom_setzen(self, z, bei=None):
        """z: logische Pixel je Einheit; bei: Bildschirmpunkt, der stehen bleibt"""
        z = max(0.03 * self.einheit(), min(z, 32 * self.einheit()))
        a = self.get_allocation()
        sx, sy = bei if bei else (a.width / 2, a.height / 2)
        anker = self.punkt_auf_seite(sx, sy, naechste=True)
        self.passend = None
        self.zoom = z
        self.neu_anordnen()
        self._anker_setzen(anker, sx, sy)
        self._zoom_ruhe = time.monotonic()

    def zoom_prozent(self):
        return self.zoom / self.einheit() * 100

    def passend_setzen(self, art):
        self.passend = art
        anker = self._anker()
        self.neu_anordnen()
        if self.dok and len(self.dok.seiten) > 1:
            self._anker_setzen(anker)

    def zu_seite(self, i, weich=True, oben=True):
        if not self.lagen or i is None:
            return
        i = max(0, min(i, len(self.lagen) - 1))
        x, y, b, h = self.lagen[i]
        ziel = y - RAND if oben else y + h / 2 - self.get_allocation().height / 2
        if weich and self._v and Gtk.Settings.get_default().get_property("gtk-enable-animations"):
            self._gleiten(self._v.get_value(), ziel)
        else:
            self._adj_setzen(None, ziel)
        self.aktuelle = i
        self.emit("seite-gewechselt", i)

    def _gleiten(self, von, nach, dauer=0.22):
        start = time.monotonic()

        def schritt():
            t = min(1.0, (time.monotonic() - start) / dauer)
            e = 1 - (1 - t) ** 3
            self._adj_setzen(None, von + (nach - von) * e)
            return t < 1.0
        GLib.timeout_add(16, schritt)

    def _aktuelle_bestimmen(self):
        if not self.lagen:
            return
        a = self.get_allocation()
        _ox, oy = self.versatz()
        mitte = oy + a.height / 3
        neu = self.aktuelle
        for i, (_x, y, _b, h) in enumerate(self.lagen):
            if y <= mitte <= y + h + ABSTAND:
                neu = i
                break
        if neu != self.aktuelle:
            self.aktuelle = neu
            self.emit("seite-gewechselt", neu)

    def sichtbar(self):
        a = self.get_allocation()
        _ox, oy = self.versatz()
        return [i for i, (_x, y, _b, h) in enumerate(self.lagen) if y + h >= oy - 200 and y <= oy + a.height + 200]

    # ---------------------------------------------------------------- Zeichnen
    def do_draw(self, cr):
        a = self.get_allocation()
        ctx = self.get_style_context()
        hinten = ctx.lookup_color("theme_bg_color")
        f = hinten[1] if hinten[0] else Gdk.RGBA(0.92, 0.92, 0.92, 1)
        dunkel = (f.red + f.green + f.blue) / 3 < 0.5
        cr.set_source_rgb(*((0.16, 0.16, 0.17) if dunkel else (0.86, 0.86, 0.87)))
        cr.paint()
        if not self.dok:
            return
        ox, oy = self.versatz()
        skala = self.get_scale_factor()
        m = self.zoom * skala
        bald = []
        for i in self.sichtbar():
            s = self.dok.seiten[i]
            x, y, b, h = self.lagen[i]
            x, y = x - ox, y - oy
            if y > a.height or y + h < 0:
                bald.append(i)
                continue
            self._schatten(cr, x, y, b, h)
            if i in self.ueberschreiben:
                fl = self.ueberschreiben[i]
                cr.save()
                cr.translate(x, y)
                cr.scale(b / fl.get_width(), h / fl.get_height())
                cr.set_source_surface(fl, 0, 0)
                cr.get_source().set_filter(cairo.FILTER_GOOD)
                cr.paint()
                cr.restore()
                continue
            ganz = b * skala * h * skala <= GROSS
            if ganz:
                k = (s.schluessel(), round(m, 4), None)
                fl = self.speicher.holen(k)
            else:
                # sichtbarer Ausschnitt in Seiteneinheiten, etwas größer
                ax0 = max(0.0, (-x) / self.zoom - 40)
                ay0 = max(0.0, (-y) / self.zoom - 40)
                sw, sh = s.groesse()
                ax1 = min(sw, (a.width - x) / self.zoom + 40)
                ay1 = min(sh, (a.height - y) / self.zoom + 40)
                fl = None
                for kk, vv in reversed(self.speicher.d.items()):
                    if kk[0] == s.schluessel() and kk[1] == round(m, 4) and kk[2] is not None:
                        rx0, ry0, rx1, ry1 = kk[2]
                        if rx0 <= ax0 + 30 and ry0 <= ay0 + 30 and rx1 >= ax1 - 30 and ry1 >= ay1 - 30:
                            fl = vv
                            break
                k = (s.schluessel(), round(m, 4), (ax0, ay0, ax1, ay1))
            if not s.ist_pdf:
                self._schachbrett(cr, x, y, b, h)
            if fl is not None:
                bild, bereich = fl
                cr.save()
                if bereich is None:
                    cr.translate(x, y)
                    cr.scale(b / bild.get_width(), h / bild.get_height())
                else:
                    cr.translate(x + bereich[0] * self.zoom, y + bereich[1] * self.zoom)
                    cr.scale(1 / skala, 1 / skala)
                cr.set_source_surface(bild, 0, 0)
                cr.get_source().set_filter(cairo.FILTER_GOOD if not ganz or abs(b * skala - bild.get_width()) > 1
                                           else cairo.FILTER_NEAREST)
                cr.rectangle(0, 0, bild.get_width(), bild.get_height())
                cr.fill()
                cr.restore()
            else:
                alt = self.speicher.irgendeine(s.schluessel())
                if alt is not None:
                    cr.save()
                    cr.translate(x, y)
                    cr.scale(b / alt[0].get_width(), h / alt[0].get_height())
                    cr.set_source_surface(alt[0], 0, 0)
                    cr.get_source().set_filter(cairo.FILTER_BILINEAR)
                    cr.paint()
                    cr.restore()
                else:
                    self._ladeflaeche(cr, x, y, b, h, s)
                self._auftrag(i, k, m)
            self._obendrauf(cr, i, x, y)
        if self.rechteck and self.dok.art == "bild" and self.lagen:
            self._rechteck_malen(cr, ox, oy)
        for i in bald:      # knapp außerhalb: vorab rechnen (ruhiges Rollen)
            s = self.dok.seiten[i]
            b, h = self.lagen[i][2:]
            if b * skala * h * skala <= GROSS:
                k = (s.schluessel(), round(m, 4), None)
                if self.speicher.holen(k) is None:
                    self._auftrag(i, k, m, spaeter=True)

    def _schatten(self, cr, x, y, b, h):
        for d, al in ((5, 0.04), (3, 0.06), (1, 0.10)):
            cr.set_source_rgba(0, 0, 0, al)
            cr.rectangle(x - d, y - d + 2, b + 2 * d, h + 2 * d)
            cr.fill()

    _schach = None

    def _schachbrett(self, cr, x, y, b, h):
        """unter Bildern: zeigt durchsichtige Stellen (wie am Mac)"""
        if Flaeche._schach is None:
            fl = cairo.ImageSurface(cairo.FORMAT_RGB24, 16, 16)
            c = cairo.Context(fl)
            c.set_source_rgb(1, 1, 1)
            c.paint()
            c.set_source_rgb(0.90, 0.90, 0.90)
            c.rectangle(0, 0, 8, 8)
            c.rectangle(8, 8, 8, 8)
            c.fill()
            Flaeche._schach = cairo.SurfacePattern(fl)
            Flaeche._schach.set_extend(cairo.EXTEND_REPEAT)
        cr.save()
        cr.translate(x, y)
        cr.set_source(Flaeche._schach)
        cr.rectangle(0, 0, b, h)
        cr.fill()
        cr.restore()

    def _ladeflaeche(self, cr, x, y, b, h, s):
        """noch nicht gerechnet: helle Fläche, sanft pulsierend, bei Bildern „Wird geladen …“"""
        t = (math.sin(time.monotonic() * 3) + 1) / 2 if Gtk.Settings.get_default().get_property(
            "gtk-enable-animations") else 0.5
        g = 0.96 + 0.03 * t
        cr.set_source_rgb(g, g, g)
        cr.rectangle(x, y, b, h)
        cr.fill()
        if not s.ist_pdf and min(b, h) > 80:
            lay = PangoCairo.create_layout(cr)
            lay.set_text(_("Wird geladen …") if not getattr(s.quelle, "fehler", None) else
                         _("Dieses Bild lässt sich nicht öffnen."), -1)
            lay.set_font_description(Pango.FontDescription.from_string("Inter 11"))
            _i, lg = lay.get_pixel_extents()
            cr.set_source_rgba(0, 0, 0, 0.45)
            cr.move_to(x + (b - lg.width) / 2, y + (h - lg.height) / 2)
            PangoCairo.show_layout(cr, lay)
        if not getattr(self, "_puls", None):
            def puls():
                self._puls = None
                self.queue_draw()
                return False
            self._puls = GLib.timeout_add(60, puls)

    def _seiten_matrix(self, i, x, y):
        """cairo-Matrix: Grundlage-Koordinaten der Seite i -> Bildschirm"""
        s = self.dok.seiten[i]
        w0, h0 = s.grundgroesse()
        m = cairo.Matrix(self.zoom, 0, 0, self.zoom, x, y)
        return dreh_matrix(s.drehung, w0, h0).multiply(m)

    def _bildtext_malen(self, cr, x, y):
        """Text im Bild: alles andere abdunkeln (Knopf „Text“) und die Auswahl darüber"""
        bt = self.dok.bildtext_jetzt()
        if bt is None:
            return
        z = self.zoom
        if self.text_zeigen:
            b, h = self.lagen[0][2:]
            cr.save()
            cr.rectangle(x, y, b, h)
            cr.clip()
            cr.push_group()
            cr.set_source_rgba(0, 0, 0, 0.42)
            cr.paint()
            cr.set_operator(cairo.OPERATOR_CLEAR)
            for k in bt.flaechen:
                luft = min(5, (k.y2 - k.y1) * z * 0.15)
                kx, ky = x + k.x1 * z - luft, y + k.y1 * z - luft
                kb, kh = (k.x2 - k.x1) * z + 2 * luft, (k.y2 - k.y1) * z + 2 * luft
                e = min(4, kh / 3, kb / 3)
                cr.new_sub_path()
                cr.arc(kx + kb - e, ky + e, e, -math.pi / 2, 0)
                cr.arc(kx + kb - e, ky + kh - e, e, 0, math.pi / 2)
                cr.arc(kx + e, ky + kh - e, e, math.pi / 2, math.pi)
                cr.arc(kx + e, ky + e, e, math.pi, 1.5 * math.pi)
                cr.close_path()
            cr.fill()
            cr.pop_group_to_source()
            cr.paint()
            cr.restore()
        if self.textauswahl and 0 in self.textauswahl:
            farbe = self.get_style_context().lookup_color("theme_selected_bg_color")
            f = farbe[1] if farbe[0] else Gdk.RGBA(0.2, 0.5, 1, 1)
            cr.set_source_rgba(f.red, f.green, f.blue, 0.38)
            for x0, y0, x1, y1 in self._auswahl_kaesten(0):
                cr.rectangle(x + x0 * z, y + y0 * z, (x1 - x0) * z, (y1 - y0) * z)
            cr.fill()

    def _obendrauf(self, cr, i, x, y):
        """Suchtreffer und Textauswahl über der Seite"""
        s = self.dok.seiten[i]
        if not s.ist_pdf:
            self._bildtext_malen(cr, x, y)
            return
        hat_treffer = any(t[0] == i for t in self.treffer)
        hat_auswahl = self.textauswahl and i in self.textauswahl
        felder = [r for f, r in s.quelle.felder(s.index) if not f.is_read_only()]
        if not hat_treffer and not hat_auswahl and not felder:
            return
        cr.save()
        cr.transform(self._seiten_matrix(i, x, y))
        if felder:          # ausfüllbare Felder hellblau, wie am Mac
            for x0, y0, x1, y1 in felder:
                cr.rectangle(x0, y0, x1 - x0, y1 - y0)
            cr.set_source_rgba(0.25, 0.55, 1.0, 0.10)
            cr.fill_preserve()
            cr.set_source_rgba(0.25, 0.55, 1.0, 0.45)
            cr.set_line_width(0.6)
            cr.stroke()
        if hat_treffer:
            for n, (si, (x0, y0, x1, y1)) in enumerate(self.treffer):
                if si != i:
                    continue
                jetzt = n == self.treffer_jetzt
                cr.set_source_rgba(1.0, 0.82 if not jetzt else 0.55, 0.0, 0.42 if not jetzt else 0.6)
                cr.rectangle(x0 - 0.5, y0 - 1, x1 - x0 + 1, y1 - y0 + 2)
                cr.fill()
        if hat_auswahl:
            farbe = self.get_style_context().lookup_color("theme_selected_bg_color")
            f = farbe[1] if farbe[0] else Gdk.RGBA(0.2, 0.5, 1, 1)
            cr.set_source_rgba(f.red, f.green, f.blue, 0.32)
            for x0, y0, x1, y1 in self._auswahl_kaesten(i):
                cr.rectangle(x0, y0, x1 - x0, y1 - y0)
            cr.fill()
        cr.restore()

    def _rechteck_malen(self, cr, ox, oy):
        x, y, b, h = self.lagen[0]
        rx, ry, rb, rh = self.rechteck
        z = self.zoom
        sx, sy = x - ox + rx * z, y - oy + ry * z
        cr.save()
        cr.set_source_rgba(0, 0, 0, 0.35)
        cr.rectangle(x - ox, y - oy, b, h)
        cr.rectangle(sx, sy + rh * z, rb * z, -rh * z)
        cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        cr.fill()
        cr.set_line_width(1)
        cr.set_dash([5, 4], (time.monotonic() * 12) % 9 if Gtk.Settings.get_default().get_property(
            "gtk-enable-animations") else 0)
        cr.set_source_rgb(1, 1, 1)
        cr.rectangle(int(sx) + 0.5, int(sy) + 0.5, int(rb * z), int(rh * z))
        cr.stroke()
        cr.restore()
        lay = PangoCairo.create_layout(cr)
        lay.set_text("%d × %d" % (round(rb), round(rh)), -1)
        lay.set_font_description(Pango.FontDescription.from_string("Inter 9"))
        _i, lg = lay.get_pixel_extents()
        cr.set_source_rgba(0, 0, 0, 0.65)
        cr.rectangle(sx + 4, sy + 4, lg.width + 10, lg.height + 4)
        cr.fill()
        cr.set_source_rgb(1, 1, 1)
        cr.move_to(sx + 9, sy + 6)
        PangoCairo.show_layout(cr, lay)

    # ---------------------------------------------------------------- Rechnen im Leerlauf
    def _auftrag(self, i, k, m, spaeter=False):
        if any(a[1] == k for a in self.auftraege):
            return
        if spaeter:
            self.auftraege.append((i, k, m))
        else:
            self.auftraege.insert(0, (i, k, m))
        del self.auftraege[24:]
        if self._arbeit is None:
            self._arbeit = GLib.idle_add(self._rechnen, priority=GLib.PRIORITY_LOW)

    def _rechnen(self):
        # während schnellem Zoomen kurz warten, sonst rechnet er Zwischenstufen umsonst
        if time.monotonic() - self._zoom_ruhe < 0.12:
            GLib.timeout_add(60, self._weiter)
            self._arbeit = None
            return False
        if not self.auftraege or not self.dok:
            self._arbeit = None
            return False
        i, k, m = self.auftraege.pop(0)
        if i < len(self.dok.seiten) and self.dok.seiten[i].schluessel() == k[0] and \
                round(self.zoom * self.get_scale_factor(), 4) == k[1]:
            s = self.dok.seiten[i]
            if not s.bereit():
                s.quelle.laden(self._bild_da)
            else:
                try:
                    if k[2] is None:
                        fl = (s.rendern(m), None)
                    else:
                        fl = (self._ausschnitt(s, m, k[2]), k[2])
                    self.speicher.legen(k, fl)
                except Exception as e:      # noqa: BLE001  (kaputte Seite: nicht immer wieder versuchen)
                    print("Schaukasten: Seite %d: %s" % (i + 1, e))
                    self.speicher.legen(k, (cairo.ImageSurface(cairo.FORMAT_RGB24, 1, 1), None))
                self.queue_draw()
        return True

    def _weiter(self):
        if self._arbeit is None and self.auftraege:
            self._arbeit = GLib.idle_add(self._rechnen, priority=GLib.PRIORITY_LOW)
        return False

    def _bild_da(self):
        self.neu_anordnen(behalten=False)
        self.queue_draw()
        self.fenster.bild_geladen()

    def _ausschnitt(self, s, m, bereich):
        x0, y0, x1, y1 = bereich
        b, h = max(1, int((x1 - x0) * m)), max(1, int((y1 - y0) * m))
        fl = cairo.ImageSurface(cairo.FORMAT_RGB24 if s.ist_pdf else cairo.FORMAT_ARGB32, b, h)
        cr = cairo.Context(fl)
        cr.scale(m, m)
        cr.translate(-x0, -y0)
        s.malen(cr)
        return fl

    def neu_zeichnen(self, alles=False):
        """nach Änderungen an Seiten: neu anordnen, Altes bleibt bis Neues fertig ist"""
        if alles:
            self.speicher.leeren()
        self.auftraege = []
        self.neu_anordnen(behalten=True)
        self.queue_draw()

    # ---------------------------------------------------------------- Text auswählen
    def _text(self, i):
        """(Text, Kasten je Zeichen): PDF-Seite in Grundlage-Koordinaten, Bild (erkannter Text) wie gezeigt"""
        s = self.dok.seiten[i]
        if s.ist_pdf:
            return s.quelle.text(s.index)
        bt = self.dok.bildtext_jetzt() if self.dok.art == "bild" else None
        return (bt.text, bt.rects) if bt else ("", [])

    def _auf_bildtext(self, i, px, py):
        bt = self.dok.bildtext_jetzt() if i is not None and self.dok.art == "bild" else None
        return bt is not None and bt.treffer(px, py)

    def _zeichen_bei(self, i, px, py):
        """Index des Zeichens bei Seitenpunkt (gedrehte Seitenkoordinaten), sonst das nächste"""
        gx, gy = self._in_grundlage(i, px, py) if self.dok.seiten[i].ist_pdf else (px, py)
        _t, rects = self._text(i)
        if not rects:
            return None
        beste, abst = 0, 1e18
        for n, r in enumerate(rects):
            if r.x1 <= gx <= r.x2 and r.y1 <= gy <= r.y2:
                beste = n
                break
            dy = 0 if r.y1 <= gy <= r.y2 else min(abs(gy - r.y1), abs(gy - r.y2))
            dx = 0 if r.x1 <= gx <= r.x2 else min(abs(gx - r.x1), abs(gx - r.x2))
            d = dy * 6 + dx
            if d < abst:
                beste, abst = n, d
        # rechte Hälfte des Zeichens: die Grenze liegt dahinter
        r = rects[beste]
        if gx > (r.x1 + r.x2) / 2 and abs(gy - (r.y1 + r.y2) / 2) < (r.y2 - r.y1):
            beste += 1
        return beste

    def _in_grundlage(self, i, px, py):
        s = self.dok.seiten[i]
        w0, h0 = s.grundgroesse()
        m = dreh_matrix(s.drehung, w0, h0)
        m.invert()
        return m.transform_point(px, py)

    def _auswahl_kaesten(self, i):
        von, bis = self.textauswahl[i]
        t, rects = self._text(i)
        kaesten = []
        for n in range(max(0, von), min(bis, len(rects))):
            if t[n] == "\n":
                continue
            r = rects[n]
            if kaesten and abs(kaesten[-1][1] - r.y1) < 2 and abs(kaesten[-1][3] - r.y2) < 2 and r.x1 >= kaesten[-1][0] - 1:
                k = kaesten[-1]
                kaesten[-1] = (k[0], k[1], max(k[2], r.x2), k[3])
            else:
                kaesten.append((r.x1, r.y1, r.x2, r.y2))
        return kaesten

    def ausgewaehlter_text(self):
        if not self.textauswahl:
            return ""
        teile = []
        for i in sorted(self.textauswahl):
            von, bis = self.textauswahl[i]
            t, _r = self._text(i)
            teile.append(t[von:bis])
        return "\n".join(teile).strip()

    def alles_auswaehlen(self):
        if not self.dok:
            return
        if self.dok.art == "bild" and not ((self.text_zeigen or self.textauswahl) and self._text(0)[0]):
            s = self.dok.seiten[0]
            w, h = s.groesse()
            self.rechteck = (0, 0, w, h)
        else:
            self.rechteck = None
            self.textauswahl = {}
            for i in range(len(self.dok.seiten)):
                t, _r = self._text(i)
                if t:
                    self.textauswahl[i] = (0, len(t))
        self.emit("auswahl-gewechselt")
        self.queue_draw()

    def _wortgrenzen(self, i, n, zeile=False):
        t, _r = self._text(i)
        if not t or n is None:
            return None
        n = min(n, len(t) - 1)
        trenn = "\n" if zeile else " \n\t.,;:!?()[]{}\"'«»„“”"
        a = n
        while a > 0 and t[a - 1] not in trenn:
            a -= 1
        b = n
        while b < len(t) and t[b] not in trenn:
            b += 1
        return a, b

    # ---------------------------------------------------------------- Maus
    def _druck(self, w, e):
        self.grab_focus()
        if not self.dok:
            return False
        if e.button == 3:
            self.fenster.kontextmenue_ansicht(e)
            return True
        if e.button == 2 or (e.button == 1 and self.werkzeug == "hand"):
            self._ziehen = ("schieben", e.x, e.y, self.versatz())
            self._zeiger("grabbing")
            return True
        if e.button != 1:
            return False
        i, px, py = self.punkt_auf_seite(e.x, e.y)
        # Formularfelder und Links zuerst
        if i is not None and self.dok.seiten[i].ist_pdf:
            if self.fenster.formular_klick(i, px, py, e):
                return True
            ziel = self._link_bei(i, px, py)
            if ziel is not None:
                self._ziehen = ("link", ziel, e.x, e.y)
                return True
        if self.dok.art == "bild":
            im_rechteck = i is not None and self.rechteck and self._im_rechteck(px, py)
            if im_rechteck or not self._auf_bildtext(i, px, py):
                self.textauswahl = None
                if i is None:
                    self.rechteck = None
                elif im_rechteck:
                    self._ziehen = ("rechteck-schieben", px, py, self.rechteck)
                else:
                    self._ziehen = ("rechteck", px, py)
                    self.rechteck = None
                self.emit("auswahl-gewechselt")
                self.queue_draw()
                return True
            self.rechteck = None        # auf Text: Text markieren statt eines Rechtecks, wie am Mac
        i2, px2, py2 = self.punkt_auf_seite(e.x, e.y, naechste=True)
        n = self._zeichen_bei(i2, px2, py2) if i2 is not None else None
        if e.type == Gdk.EventType._3BUTTON_PRESS and n is not None:
            g = self._wortgrenzen(i2, n, zeile=True)
            self.textauswahl = {i2: g} if g else None
        elif e.type == Gdk.EventType._2BUTTON_PRESS and n is not None:
            g = self._wortgrenzen(i2, n)
            self.textauswahl = {i2: g} if g else None
        else:
            if e.state & Gdk.ModifierType.SHIFT_MASK and self._ziehen_start:
                pass
            else:
                self._ziehen_start = (i2, n)
                self.textauswahl = None
            self._ziehen = ("text",)
        self.emit("auswahl-gewechselt")
        self.queue_draw()
        return True

    _ziehen_start = None

    def _im_rechteck(self, px, py):
        rx, ry, rb, rh = self.rechteck
        return rx <= px <= rx + rb and ry <= py <= ry + rh

    def _bewegung(self, w, e):
        if not self.dok:
            return False
        z = self._ziehen
        if z is None:
            self._zeiger_waehlen(e.x, e.y)
            return False
        if z[0] == "schieben":
            ox, oy = z[3]
            self._adj_setzen(ox - (e.x - z[1]), oy - (e.y - z[2]))
        elif z[0] == "text" and self._ziehen_start and self._ziehen_start[1] is not None:
            i2, px2, py2 = self.punkt_auf_seite(e.x, e.y, naechste=True)
            n2 = self._zeichen_bei(i2, px2, py2)
            i1, n1 = self._ziehen_start
            if n2 is None:
                return True
            if (i2, n2) < (i1, n1):
                (i1, n1), (i2, n2) = (i2, n2), (i1, n1)
            aus = {}
            for i in range(i1, i2 + 1):
                t, _r = self._text(i)
                von = n1 if i == i1 else 0
                bis = n2 if i == i2 else len(t)
                if bis > von:
                    aus[i] = (von, bis)
            self.textauswahl = aus or None
            self._rand_rollen(e.y)
            self.queue_draw()
        elif z[0] in ("rechteck", "rechteck-schieben"):
            _i, px, py = self.punkt_auf_seite(e.x, e.y, naechste=True)
            w0, h0 = self.dok.seiten[0].groesse()
            if z[0] == "rechteck":
                x0, y0 = z[1], z[2]
                if e.state & Gdk.ModifierType.SHIFT_MASK:       # Quadrat
                    d = max(abs(px - x0), abs(py - y0))
                    px, py = x0 + math.copysign(d, px - x0), y0 + math.copysign(d, py - y0)
                x1, y1 = min(max(px, 0), w0), min(max(py, 0), h0)
                self.rechteck = (min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
            else:
                rx, ry, rb, rh = z[3]
                dx, dy = px - z[1], py - z[2]
                self.rechteck = (min(max(rx + dx, 0), w0 - rb), min(max(ry + dy, 0), h0 - rh), rb, rh)
            self.queue_draw()
        return True

    def _rand_rollen(self, y):
        a = self.get_allocation()
        if y < 20 and self._v:
            self._adj_setzen(None, self._v.get_value() - 18)
        elif y > a.height - 20 and self._v:
            self._adj_setzen(None, self._v.get_value() + 18)

    def _los(self, w, e):
        z = self._ziehen
        self._ziehen = None
        if not z:
            return False
        if z[0] == "schieben":
            self._zeiger(None)
        elif z[0] == "link":
            if abs(e.x - z[2]) < 4 and abs(e.y - z[3]) < 4:
                self.fenster.link_folgen(z[1])
        elif z[0] == "rechteck":
            if self.rechteck and (self.rechteck[2] < 3 or self.rechteck[3] < 3):
                self.rechteck = None
            self.queue_draw()
            self._rechteck_laufen()
        self.emit("auswahl-gewechselt")
        return True

    def _rechteck_laufen(self):
        """laufende Ameisen um die Rechteckauswahl"""
        if getattr(self, "_ameisen", None) or not Gtk.Settings.get_default().get_property("gtk-enable-animations"):
            return

        def tick():
            if not self.rechteck:
                self._ameisen = None
                return False
            self.queue_draw()
            return True
        self._ameisen = GLib.timeout_add(120, tick)

    def _link_bei(self, i, px, py):
        s = self.dok.seiten[i]
        gx, gy = self._in_grundlage(i, px, py)
        _w0, h0 = s.grundgroesse()
        try:
            for lm in s.quelle.seite(s.index).get_link_mapping():
                r = lm.area
                y1, y2 = h0 - r.y2, h0 - r.y1
                if r.x1 <= gx <= r.x2 and y1 <= gy <= y2:
                    return lm.action
        except Exception:
            return None
        return None

    def _zeiger_waehlen(self, x, y):
        i, px, py = self.punkt_auf_seite(x, y)
        name = None
        if i is not None:
            s = self.dok.seiten[i]
            if s.ist_pdf:
                if self.fenster.formular_feld_bei(i, px, py) is not None or self._link_bei(i, px, py) is not None:
                    name = "pointer"
                else:
                    t, _r = s.quelle.text(s.index)
                    name = "text" if t else None
            else:
                name = "move" if self.rechteck and self._im_rechteck(px, py) else \
                    "text" if self._auf_bildtext(i, px, py) else "crosshair"
        self._zeiger(name)

    def _zeiger(self, name):
        if getattr(self, "_zeiger_name", None) == name:
            return
        self._zeiger_name = name
        fe = self.get_window()
        if fe:
            fe.set_cursor(Gdk.Cursor.new_from_name(self.get_display(), name) if name else None)

    def _rollen(self, w, e):
        if e.state & Gdk.ModifierType.CONTROL_MASK:
            ok, dx, dy = e.get_scroll_deltas()
            if ok:
                f = math.exp(-dy * 0.12)
            else:
                f = 1.15 if e.direction == Gdk.ScrollDirection.UP else 1 / 1.15
            self.zoom_setzen(self.zoom * f, (e.x, e.y))
            return True
        return False

    def _geste_start(self, g, _seq):
        self._geste_zoom = self.zoom
        ok, x, y = g.get_bounding_box_center()
        self._geste_mitte = (x, y) if ok else None

    def _geste(self, g, faktor):
        self.zoom_setzen(self._geste_zoom * faktor, self._geste_mitte)

    # ---------------------------------------------------------------- Suche
    def treffer_zeigen(self, n):
        if not self.treffer:
            return
        self.treffer_jetzt = n % len(self.treffer)
        i, (x0, y0, x1, y1) = self.treffer[self.treffer_jetzt]
        s = self.dok.seiten[i]
        w0, h0 = s.grundgroesse()
        m = dreh_matrix(s.drehung, w0, h0)
        px, py = m.transform_point((x0 + x1) / 2, (y0 + y1) / 2)
        a = self.get_allocation()
        lx, ly, _b, _h = self.lagen[i]
        ox, oy = self.versatz()
        zx, zy = lx + px * self.zoom, ly + py * self.zoom
        if not (oy + 40 < zy < oy + a.height - 40) or not (ox < zx < ox + a.width):
            self._adj_setzen(zx - a.width / 2, zy - a.height / 3)
        self.queue_draw()
