"""Drucken und PDF: die Notiz als Seiten, mit Bildern, Listen und Häkchen."""
import math
import os

import cairo
import gi
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, Pango, PangoCairo  # noqa: E402

from .markdown import LISTEN, Bild
from .text import _

GROESSE = {"titel": 20, "kopf": 15, "zwischen": 12}
EINZUG = 20


def _absatz_text(a, i=0):
    """Pango-Text einer Zeile (ohne Bilder)"""
    aus = ""
    for t in a.teile:
        if isinstance(t, Bild):
            continue
        s = GLib.markup_escape_text(t[0])
        for stil, m in (("fett", "b"), ("kursiv", "i"), ("unter", "u"), ("durch", "s"), ("code", "tt")):
            if stil in t[1]:
                s = "<%s>%s</%s>" % (m, s, m)
        if t[2]:
            s = "<u>%s</u>" % s
        aus += s
    return aus


class Satz:
    """Umbruch in Stücke mit Höhe, dann auf Seiten"""

    def __init__(self, doc, ordner, breite, hoehe, kontext):
        self.breite, self.hoehe = breite, hoehe
        self.stuecke = []           # (Höhe, Zeichenfunktion)
        zaehler = {}
        for a in doc:
            if a.art in LISTEN:
                for s in [s for s in zaehler if s > a.stufe or (s == a.stufe and a.art != "zahl")]:
                    del zaehler[s]
                if a.art == "zahl":
                    zaehler[a.stufe] = zaehler.get(a.stufe, 0) + 1
            else:
                zaehler.clear()
            x = EINZUG * (a.stufe + 1) if a.art in LISTEN else 12 if a.art in ("zitat", "code") else 0
            markup = _absatz_text(a)
            bilder = [t for t in a.teile if isinstance(t, Bild)]
            if markup or not bilder:
                pl = Pango.Layout.new(kontext)
                gr = GROESSE.get(a.art, 11)
                f = Pango.FontDescription("%s %d" % ("Monospace" if a.art in ("code", "roh") else "Sans", gr))
                if a.art in GROESSE:
                    f.set_weight(Pango.Weight.BOLD)
                if a.art == "zitat":
                    f.set_style(Pango.Style.ITALIC)
                pl.set_font_description(f)
                pl.set_width(int((breite - x) * Pango.SCALE))
                pl.set_wrap(Pango.WrapMode.WORD_CHAR)
                pl.set_markup(markup or " ", -1)
                vor = 8 if a.art in ("kopf", "zwischen") else 0
                marke = {"punkt": "•", "zahl": "%d." % zaehler.get(a.stufe, 1),
                         "haken": a.erledigt}.get(a.art)
                for n in range(pl.get_line_count()):
                    self._zeile(pl, n, x, gr, vor if n == 0 else 0, marke if n == 0 else None, kontext)
                self.stuecke.append((4 if a.art != "titel" else 9, None))
            for t in bilder:
                self._bild(os.path.join(ordner, t.pfad), x)
        self.seiten = [[]]
        y = 0
        for h, f in self.stuecke:
            if y + h > hoehe and self.seiten[-1]:
                self.seiten.append([])
                y = 0
            if f:
                self.seiten[-1].append((y, f))
            elif not self.seiten[-1]:
                continue
            y += h

    def _zeile(self, pl, n, x, gr, vor, marke, kontext):
        zeile = pl.get_line_readonly(n)
        _t, r = zeile.get_extents()
        h = r.height / Pango.SCALE
        grund = -r.y / Pango.SCALE

        def malen(cr, y):
            y += vor
            cr.set_source_rgb(0, 0, 0)
            cr.move_to(x, y + grund)
            PangoCairo.show_layout_line(cr, zeile)
            if marke is None:
                return
            if isinstance(marke, bool):
                mx, my, rad = x - 11, y + h / 2, gr * 0.42
                cr.set_line_width(0.9)
                cr.arc(mx, my, rad, 0, 2 * math.pi)
                cr.stroke()
                if marke:
                    cr.move_to(mx - rad * 0.5, my)
                    cr.line_to(mx - rad * 0.1, my + rad * 0.4)
                    cr.line_to(mx + rad * 0.5, my - rad * 0.4)
                    cr.stroke()
                return
            m = Pango.Layout.new(kontext)
            m.set_font_description(Pango.FontDescription("Sans %d" % gr))
            m.set_text(marke, -1)
            cr.move_to(x - 6 - m.get_size()[0] / Pango.SCALE, y)
            PangoCairo.show_layout(cr, m)
        malen.pl = pl           # die Zeile gehört dem Layout
        self.stuecke.append((h + vor, malen))

    def _bild(self, pfad, x):
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(pfad, 1600, 1600, True) \
                if max(GdkPixbuf.Pixbuf.get_file_info(pfad)[1:]) > 1600 else GdkPixbuf.Pixbuf.new_from_file(pfad)
            pb = pb.apply_embedded_orientation() or pb
        except (GLib.Error, TypeError):
            return
        f = min(1.0, (self.breite - x) / pb.get_width(), self.hoehe * 0.6 / pb.get_height())

        def malen(cr, y):
            cr.save()
            cr.translate(x, y)
            cr.scale(f, f)
            Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
            cr.paint()
            cr.restore()
        self.stuecke.append((pb.get_height() * f + 6, malen))

    def seite(self, cr, nr):
        for y, f in self.seiten[nr]:
            f(cr, y)


def pdf(doc, ordner, pfad):
    b, h, rand = 595.28, 841.89, 56
    fl = cairo.PDFSurface(pfad, b, h)
    cr = cairo.Context(fl)
    kontext = PangoCairo.create_context(cr)
    PangoCairo.context_set_resolution(kontext, 72)
    satz = Satz(doc, ordner, b - 2 * rand, h - 2 * rand, kontext)
    for n in range(len(satz.seiten)):
        cr.save()
        cr.translate(rand, rand)
        satz.seite(cr, n)
        cr.restore()
        cr.show_page()
    fl.finish()


def drucken(fenster, doc, ordner, titel):
    op = Gtk.PrintOperation()
    op.set_job_name(titel or _("Notiz"))
    op.set_unit(Gtk.Unit.POINTS)
    op.set_embed_page_setup(True)
    halt = {}

    def anfang(_o, ctx):
        kontext = ctx.create_pango_context()
        halt["satz"] = Satz(doc, ordner, ctx.get_width() - 40, ctx.get_height() - 40, kontext)
        op.set_n_pages(len(halt["satz"].seiten))

    def seite(_o, ctx, nr):
        cr = ctx.get_cairo_context()
        cr.translate(20, 20)
        halt["satz"].seite(cr, nr)
    op.connect("begin-print", anfang)
    op.connect("draw-page", seite)
    return op.run(Gtk.PrintOperationAction.PRINT_DIALOG, fenster)
