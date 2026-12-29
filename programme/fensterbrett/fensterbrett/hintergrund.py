"""Das Hintergrundbild des Schreibtischs (Einstellungen von xfdesktop) und Milchglas daraus: einmal weichgezeichnet,
dann nur noch gemalt. Das kostet nichts, während ein echter Weichzeichner im Compositor alte Grafikchips plagt."""
import os
import re

import cairo
from gi.repository import Gdk, GdkPixbuf, Gio, GLib

VORGABE = "/usr/share/backgrounds/boskoop/boskoop.jpg"
KANAL = "xfce4-desktop"


def _lesen():
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        r = bus.call_sync("org.xfce.Xfconf", "/org/xfce/Xfconf", "org.xfce.Xfconf", "GetAllProperties",
                          GLib.Variant("(ss)", (KANAL, "/backdrop")), None, Gio.DBusCallFlags.NONE, 900, None)
        return r.unpack()[0]
    except GLib.Error:
        return {}


def _einstellung(schirm, werte=None):
    """(Pfad oder None, Stil, Farbe) für einen Bildschirm (Anschlussname)"""
    w = _lesen() if werte is None else werte
    nr = w.get("/backdrop/single-workspace-number", 0) if w.get("/backdrop/single-workspace-mode", True) else 0
    muster = re.compile(r"/backdrop/screen0/monitor(.+)/workspace(\d+)/(last-image|image-style)$")
    schirme = {}
    for k in w:
        t = muster.match(k)
        if t:
            schirme.setdefault(t[1], set()).add(int(t[2]))
    if not schirme:
        return VORGABE if os.path.exists(VORGABE) else None, 5, None
    s = schirm if schirm in schirme else sorted(schirme)[0]
    vorn = "/backdrop/screen0/monitor%s/workspace%d/" % (s, nr if nr in schirme[s] else min(schirme[s]))
    pfad, stil, farbe = w.get(vorn + "last-image"), w.get(vorn + "image-style", 5), w.get(vorn + "rgba1")
    if not isinstance(farbe, (list, tuple)) or len(farbe) < 3 or not all(isinstance(f, (int, float)) for f in farbe):
        farbe = None
    if stil == 0 or not isinstance(pfad, str) or not os.path.isfile(pfad):
        pfad = None if stil == 0 else VORGABE if os.path.exists(VORGABE) else None
    return pfad, stil, tuple(farbe[:3]) if farbe else None


def bildschirmbild(schirm=""):
    return _einstellung(schirm)[0]


def _weich(fl, r):
    """Weichzeichner aus lauter halbdurchsichtigen Kopien, waagrecht und senkrecht, zweimal"""
    b, h = fl.get_width(), fl.get_height()
    for _runde in range(2):
        for dx, dy in ((1, 0), (0, 1)):
            neu = cairo.ImageSurface(cairo.FORMAT_RGB24, b, h)
            cr = cairo.Context(neu)
            for n, i in enumerate(sorted(range(-r, r + 1), key=abs)):
                cr.set_source_surface(fl, dx * i, dy * i)
                cr.get_source().set_extend(cairo.Extend.PAD)
                cr.paint_with_alpha(1 / (n + 1))
            fl = neu
    return fl


class Milchglas:
    def __init__(self, neu):
        self.neu = neu                  # rufen, wenn sich das Bild geändert hat
        self.bilder = {}                # (Schirm, b, h) -> (scharf klein, weich)
        self.uhr = 0
        self.werte = None
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            self.abo = self.bus.signal_subscribe("org.xfce.Xfconf", "org.xfce.Xfconf", None, "/org/xfce/Xfconf", KANAL,
                                                 Gio.DBusSignalFlags.NONE, self._geaendert)
        except GLib.Error:
            self.bus = None

    def _geaendert(self, *_a):
        if self.uhr:
            GLib.source_remove(self.uhr)
        self.uhr = GLib.timeout_add(350, self._los)

    def _los(self):
        self.uhr = 0
        self.vergessen()
        self.neu()
        return False

    def vergessen(self):
        self.bilder, self.werte = {}, None

    def _holen(self, schirm, b, h):
        k = (schirm, b, h)
        if k not in self.bilder:
            if self.werte is None:
                self.werte = _lesen()
            pfad, stil, farbe = _einstellung(schirm, self.werte)
            t = 8
            kb, kh = max(1, -(-b // t)), max(1, -(-h // t))
            fl = cairo.ImageSurface(cairo.FORMAT_RGB24, kb, kh)
            cr = cairo.Context(fl)
            cr.set_source_rgb(*(farbe or (.22, .25, .32)))
            cr.paint()
            pb = None
            if pfad:
                try:
                    pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(pfad, kb * 2, kh * 2, stil == 4) if stil in (3, 4) else \
                        self._fuellend(pfad, kb * 2, kh * 2)
                    pb.saturate_and_pixelate(pb, 1.55, False)
                except (GLib.Error, TypeError):
                    pb = None
            if pb:
                s = min(kb / pb.get_width(), kh / pb.get_height()) if stil == 4 else max(kb / pb.get_width(), kh / pb.get_height())
                cr.translate((kb - pb.get_width() * s) / 2, (kh - pb.get_height() * s) / 2)
                cr.scale(s, s)
                Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
                cr.paint()
            if len(self.bilder) > 4:
                self.bilder.clear()
            self.bilder[k] = _weich(fl, 5)
        return self.bilder[k]

    @staticmethod
    def _fuellend(pfad, b, h):
        _f, ib, ih = GdkPixbuf.Pixbuf.get_file_info(pfad)
        s = max(b / max(1, ib), h / max(1, ih))
        return GdkPixbuf.Pixbuf.new_from_file_at_scale(pfad, max(1, round(ib * s)), max(1, round(ih * s)), True)

    def malen(self, cr, schirm, b, h, x, y):
        """malt den Ausschnitt ab (x, y) des Bildschirms an den Nullpunkt; Einheiten wie der Bildschirm"""
        fl = self._holen(schirm, b, h)
        cr.save()
        cr.translate(-x, -y)
        cr.scale(8, 8)
        cr.set_source_surface(fl, 0, 0)
        cr.get_source().set_extend(cairo.Extend.PAD)
        cr.get_source().set_filter(cairo.Filter.BILINEAR)
        cr.paint()
        cr.restore()

    def helligkeit(self, schirm, b, h, x, y, kb, kh):
        """mittlere Helligkeit (0..1) hinter einer Kachel, damit die Schrift auf Glas lesbar bleibt"""
        fl = self._holen(schirm, b, h)
        eins = cairo.ImageSurface(cairo.FORMAT_RGB24, 4, 4)
        cr = cairo.Context(eins)
        cr.scale(4 * 8 / kb, 4 * 8 / kh)
        cr.set_source_surface(fl, -x / 8, -y / 8)
        cr.get_source().set_extend(cairo.Extend.PAD)
        cr.get_source().set_filter(cairo.Filter.GOOD)
        cr.paint()
        eins.flush()
        d, z = eins.get_data(), eins.get_stride()
        return sum(.114 * d[j * z + i * 4] + .587 * d[j * z + i * 4 + 1] + .299 * d[j * z + i * 4 + 2] for i in range(4) for j in range(4)) / 16 / 255
