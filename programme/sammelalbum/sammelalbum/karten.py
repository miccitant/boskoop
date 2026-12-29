"""Karten der Übersicht (und das Bild unter dem Zeiger beim Ziehen), Bilder laden im Hintergrund."""
import collections
import concurrent.futures

import cairo
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf, Pango, PangoCairo  # noqa: E402

from . import ablage  # noqa: E402
from .uebergabe import PUNKTE_MAX  # noqa: E402

B, H = 168, 132                      # Karte in der Übersicht
PAPIER, TINTE, BLASS = (1, 0.992, 0.965), (0.14, 0.10, 0.11), (0.45, 0.41, 0.42)


class Bilder:
    """Bilder in passender Größe, in einem eigenen Faden gelesen; die letzten bleiben im Speicher."""

    def __init__(self, fertig, hoechstens):
        self.fertig, self.hoechstens = fertig, hoechstens
        self.da = collections.OrderedDict()     # Schlüssel -> Pixbuf oder None (unlesbar)
        self.unterwegs = set()
        self.faden = concurrent.futures.ThreadPoolExecutor(1)

    def holen(self, seite, breite, hoehe):
        """(geladen?, Pixbuf); lädt nach, wenn es noch fehlt."""
        k = (seite.schluessel, breite, hoehe)
        if k in self.da:
            self.da.move_to_end(k)
            return True, self.da[k]
        if k not in self.unterwegs:
            self.unterwegs.add(k)
            self.faden.submit(self._laden, k, seite.pfad, breite, hoehe)
        return False, None

    def _laden(self, k, pfad, breite, hoehe):
        pb = None
        try:
            f, b, h = GdkPixbuf.Pixbuf.get_file_info(pfad)
            if f and 0 < b * h <= PUNKTE_MAX:
                if f.is_scalable() or b > breite or h > hoehe:
                    pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(pfad, breite, hoehe, True)
                else:
                    pb = GdkPixbuf.Pixbuf.new_from_file(pfad)
                pb = pb.apply_embedded_orientation()
        except (GLib.Error, TypeError):
            pass
        GLib.idle_add(self._da, k, pb)

    def _da(self, k, pb):
        self.unterwegs.discard(k)
        self.da[k] = pb
        while len(self.da) > self.hoechstens:
            self.da.popitem(last=False)
        self.fertig()
        return False

    def ende(self):
        self.faden.shutdown(wait=False, cancel_futures=True)


def _text(cr, text, x, y, b, h, groesse, farbe, fett=False, mitte=False):
    l = PangoCairo.create_layout(cr)
    f = Gtk.Settings.get_default().get_property("gtk-font-name") or "Sans 10"
    f = Pango.FontDescription(f)
    f.set_absolute_size(groesse * Pango.SCALE)
    f.set_weight(Pango.Weight.SEMIBOLD if fett else Pango.Weight.NORMAL)
    l.set_font_description(f)
    l.set_width(int(b * Pango.SCALE))
    l.set_height(int(h * Pango.SCALE))
    l.set_wrap(Pango.WrapMode.WORD_CHAR)
    l.set_ellipsize(Pango.EllipsizeMode.END)
    if mitte:
        l.set_alignment(Pango.Alignment.CENTER)
    l.set_text(text, -1)
    cr.set_source_rgb(*farbe)
    cr.move_to(x, y)
    PangoCairo.show_layout(cr, l)
    return l.get_pixel_size()[1]


def symbol(cr, name, x, y, groesse, faktor):
    try:
        i = Gtk.IconTheme.get_default().choose_icon_for_scale([name, name + "-symbolic"], groesse, faktor,
                                                              Gtk.IconLookupFlags.FORCE_SIZE)
        if i:
            cr.save()
            cr.translate(x, y)
            cr.scale(1 / faktor, 1 / faktor)
            Gdk.cairo_set_source_pixbuf(cr, i.load_icon(), 0, 0)
            cr.paint()
            cr.restore()
    except GLib.Error:
        pass


def bild_mit_ecken(cr, pb, x, y, b, h, faktor, ecke, vergroessern=True):
    """Bild eingepasst und mit vier Fotoecken, wie ins Album geklebt."""
    f = min(b / pb.get_width(), h / pb.get_height())
    if not vergroessern:
        f = min(f, 1 / faktor)
    bb, bh = pb.get_width() * f, pb.get_height() * f
    bx, by = x + (b - bb) / 2, y + (h - bh) / 2
    cr.save()
    cr.rectangle(bx, by, bb, bh)
    cr.clip()
    cr.translate(bx, by)
    cr.scale(f, f)
    Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
    cr.paint()
    cr.restore()
    cr.set_source_rgb(0.22, 0.17, 0.18)
    u = 3
    for ex, ey, sx, sy in ((bx - u, by - u, 1, 1), (bx + bb + u, by - u, -1, 1),
                           (bx - u, by + bh + u, 1, -1), (bx + bb + u, by + bh + u, -1, -1)):
        cr.move_to(ex, ey)
        cr.line_to(ex + sx * ecke, ey)
        cr.line_to(ex, ey + sy * ecke)
        cr.close_path()
        cr.fill()


def karte(seite, pixbuf, faktor):
    """Karte als Cairo-Fläche in Bildschirmauflösung."""
    fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, B * faktor, H * faktor)
    fl.set_device_scale(faktor, faktor)
    cr = cairo.Context(fl)
    cr.set_source_rgba(0, 0, 0, 0.16)
    cr.rectangle(2, 3, B - 4, H - 4)
    cr.fill()
    cr.set_source_rgb(*PAPIER)
    cr.rectangle(2, 2, B - 4, H - 5)
    cr.fill()
    if seite.art == "bild":
        if pixbuf:
            bild_mit_ecken(cr, pixbuf, 13, 13, B - 26, H - 27, faktor, 10)
        else:
            symbol(cr, "image-x-generic", (B - 48) / 2, (H - 50) / 2, 48, faktor)
    elif seite.art == "link":
        symbol(cr, "web-browser", (B - 40) / 2, 16, 40, faktor)
        h = _text(cr, seite.titel, 12, 62, B - 24, 34, 13, TINTE, fett=True, mitte=True)
        kurz = ablage.kurz_adresse(seite.url)
        if kurz != seite.titel:
            _text(cr, kurz, 12, 65 + h, B - 24, 14, 11, BLASS, mitte=True)
    else:
        _text(cr, ablage.text_lesen(seite.pfad, 700).strip(), 13, 11, B - 26, H - 28, 12, TINTE)
    fl.flush()
    return fl
