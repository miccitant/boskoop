"""Sprechblasen und runde Bilder, selbst gezeichnet."""
import math

import cairo
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, Pango, PangoCairo

from . import daten
from .text import _

ZIPFEL = 6          # so weit steht die Spitze unten über die Blase hinaus
RUND = 17


def farbe(w, name, ersatz):
    da, f = w.get_style_context().lookup_color(name)
    if da:
        return f
    f = Gdk.RGBA()
    f.parse(ersatz)
    return f


class Blase(Gtk.Box):
    """Eine Nachricht; nur die letzte einer Folge hat die Spitze"""

    def __init__(self, text, spitze, oeffnen):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.text, self.spitze, self.gross = text, spitze, daten.nur_emoji(text.text)
        ctx = self.get_style_context()
        ctx.add_class("blase")
        ctx.add_class("ich" if text.von_mir else "andere")
        if text.stand:
            ctx.add_class("unterwegs")
        self.set_halign(Gtk.Align.END if text.von_mir else Gtk.Align.START)
        l = Gtk.Label(xalign=0)
        if text.text:
            l.set_markup(daten.auszeichnen(text.text))
        else:
            l.set_text(_("Nachricht ohne Text. Bilder und Anhänge siehst du am iPhone."))
            ctx.add_class("leer")
        l.set_line_wrap(True)
        l.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        l.set_max_width_chars(44)
        l.set_selectable(True)
        l.set_track_visited_links(False)
        l.connect("activate-link", lambda _l, uri: oeffnen(uri) or True)
        if self.gross:
            ctx.add_class("gross")
        seite, hoch = (2, 0) if self.gross else (12, 6)
        l.set_margin_start(seite + (0 if text.von_mir else ZIPFEL))
        l.set_margin_end(seite + (ZIPFEL if text.von_mir else 0))
        l.set_margin_top(hoch)
        l.set_margin_bottom(hoch + 1)
        self.label = l
        self.pack_start(l, True, True, 0)

    def do_draw(self, cr):
        if not self.gross:
            b, h = self.get_allocated_width(), self.get_allocated_height()
            r = min(RUND, h / 2)
            cr.save()
            if not self.text.von_mir:       # gespiegelt: Spitze links
                cr.translate(b, 0)
                cr.scale(-1, 1)
            x = b - ZIPFEL
            cr.new_sub_path()
            cr.arc(r, r, r, math.pi, 1.5 * math.pi)
            cr.arc(x - r, r, r, 1.5 * math.pi, 0)
            if self.spitze:
                cr.line_to(x, h - r)
                cr.curve_to(x, h - 5, x + 2, h - 1.5, x + ZIPFEL, h)
                cr.curve_to(x + 1, h + 0.4, x - 4, h - 1, x - 6.5, h - 3.6)
                cr.curve_to(x - 9, h - 1.2, x - 12, h, x - r, h)
            else:
                cr.arc(x - r, h - r, r, 0, 0.5 * math.pi)
            cr.arc(r, h - r, r, 0.5 * math.pi, math.pi)
            cr.close_path()
            cr.restore()
            if self.text.von_mir:
                f = farbe(self, "theme_selected_bg_color", "#0a84ff")
                cr.set_source_rgba(f.red, f.green, f.blue, 1)
            else:
                f = farbe(self, "theme_fg_color", "#000000")
                cr.set_source_rgba(f.red, f.green, f.blue, 0.10)
            cr.fill()
        return Gtk.Box.do_draw(self, cr)


class Kopf(Gtk.DrawingArea):
    """Rundes Bild: Foto aus den Kontakten, sonst Anfangsbuchstaben, bei Nummern eine Figur"""

    def __init__(self, groesse):
        super().__init__()
        self.groesse, self.name, self.gruppe, self.bild, self._fertig = groesse, "", False, None, None
        self.set_size_request(groesse, groesse)
        self.set_halign(Gtk.Align.CENTER)
        self.set_valign(Gtk.Align.CENTER)

    def setzen(self, name, gruppe=False, bild=None):
        if (name, gruppe, bild) != (self.name, self.gruppe, self.bild):
            self.name, self.gruppe, self.bild, self._fertig = name, gruppe, bild, None
            self.queue_draw()

    def do_draw(self, cr):
        g = self.groesse
        cr.arc(g / 2, g / 2, g / 2, 0, 2 * math.pi)
        cr.clip()
        if self.bild:
            s = self.get_scale_factor()
            if self._fertig is None:
                b, h = self.bild.get_width(), self.bild.get_height()
                k = min(b, h)
                teil = self.bild.new_subpixbuf((b - k) // 2, (h - k) // 2, k, k)
                self._fertig = Gdk.cairo_surface_create_from_pixbuf(
                    teil.scale_simple(g * s, g * s, GdkPixbuf.InterpType.BILINEAR), s, None)
            cr.set_source_surface(self._fertig, 0, 0)
            cr.paint()
            return True
        v = cairo.LinearGradient(0, 0, 0, g)
        v.add_color_stop_rgb(0, 0.66, 0.69, 0.75)
        v.add_color_stop_rgb(1, 0.47, 0.50, 0.57)
        cr.set_source(v)
        cr.paint()
        cr.set_source_rgb(1, 1, 1)
        buchstaben = "" if self.gruppe else daten.anfang(self.name)
        if buchstaben:
            l = self.create_pango_layout(buchstaben)
            f = self.get_style_context().get_property("font", Gtk.StateFlags.NORMAL).copy()
            f.set_absolute_size(g * 0.40 * Pango.SCALE)
            f.set_weight(Pango.Weight.SEMIBOLD)
            l.set_font_description(f)
            _innen, aussen = l.get_pixel_extents()
            cr.move_to((g - aussen.width) / 2 - aussen.x, (g - aussen.height) / 2 - aussen.y)
            PangoCairo.show_layout(cr, l)
        else:
            for x, mass in (((0.34, 0.8), (0.68, 0.8)) if self.gruppe else ((0.5, 1.0),)):
                cr.arc(g * x, g * (0.40 if mass == 1 else 0.43), g * 0.17 * mass, 0, 2 * math.pi)
                cr.fill()
                cr.save()
                cr.translate(g * x, g * (0.94 if mass == 1 else 0.86))
                cr.scale(g * 0.32 * mass, g * 0.32 * mass)
                cr.arc(0, 0, 1, math.pi, 2 * math.pi)
                cr.restore()
                cr.fill()
        return True


def foto(roh):
    """JPEG oder PNG aus den Kontakten als Bild, None wenn es keins ist"""
    try:
        l = GdkPixbuf.PixbufLoader()
        l.connect("size-prepared", lambda la, b, h: la.set_size(*(
            (b, h) if min(b, h) <= 192 else (max(1, b * 192 // min(b, h)), max(1, h * 192 // min(b, h))))))
        l.write_bytes(GLib.Bytes.new(roh))
        l.close()
        return l.get_pixbuf()
    except GLib.Error:
        return None
