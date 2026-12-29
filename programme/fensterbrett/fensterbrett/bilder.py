"""Fotos und Symbole laden, ohne das Fenster aufzuhalten"""
import hashlib
import os
import threading

import cairo
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk

from .kern import CACHE, ausgabe

_symbole = {}


def flaeche(pb):
    return Gdk.cairo_surface_create_from_pixbuf(pb, 1, None)


def laden(pfad, kante, fertig):
    """lädt in einem eigenen Faden; fertig(cairo-Bild oder None, Hauptfarbe)"""
    def faden():
        fl, f = None, (.35, .35, .4)
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(pfad, kante, kante, True)
            pb = pb.apply_embedded_orientation() or pb
            f = hauptfarbe(pb)
            fl = pb
        except GLib.Error:
            pass
        GLib.idle_add(lambda: (fertig(flaeche(fl) if fl else None, f), False)[1])
    threading.Thread(target=faden, daemon=True).start()


def hauptfarbe(pb):
    """kräftigste häufige Farbe eines Bildes"""
    k = pb.scale_simple(8, 8, GdkPixbuf.InterpType.BILINEAR)
    d, n, z = k.get_pixels(), k.get_n_channels(), k.get_rowstride()
    beste, wert, sr, sg, sb = None, -1, 0, 0, 0
    for y in range(8):
        for x in range(8):
            r, g, b = (d[y * z + x * n + c] / 255 for c in range(3))
            sr, sg, sb = sr + r / 64, sg + g / 64, sb + b / 64
            hoch, tief = max(r, g, b), min(r, g, b)
            w = (hoch - tief) * (1 - abs(hoch - .6))
            if w > wert:
                beste, wert = (r, g, b), w
    return beste if wert > .12 else (sr, sg, sb)


def adresse_laden(adresse, kante, fertig):
    """Bild aus file:// oder https:// (Albumcover); aus dem Netz mit Zwischenspeicher"""
    if adresse.startswith("file://"):
        try:
            return laden(GLib.filename_from_uri(adresse)[0], kante, fertig)
        except GLib.Error:
            return fertig(None, (.35, .35, .4))
    if not adresse.startswith("https://"):
        return fertig(None, (.35, .35, .4))
    ziel = os.path.join(CACHE, "widgets", "bild-" + hashlib.sha256(adresse.encode()).hexdigest()[:20])
    if os.path.exists(ziel):
        return laden(ziel, kante, fertig)
    os.makedirs(os.path.dirname(ziel), exist_ok=True)

    def da(aus):
        if aus is None:
            return fertig(None, (.35, .35, .4))
        try:
            os.replace(ziel + ".neu", ziel)
        except OSError:
            pass
        laden(ziel, kante, fertig)
    ausgabe(["curl", "-sfL", "-m", "20", "--proto", "=https", "--proto-redir", "=https", "--max-filesize", "4000000", "-A",
             "boskoop-widgets/1 (https://github.com/miccitant/boskoop)", "-o", ziel + ".neu", "--", adresse], da)


def symbolbild(icon, groesse, massstab=1):
    """Programm- oder Dateisymbol als Cairo-Bild; icon: GIcon oder Name"""
    k = (icon.to_string() if isinstance(icon, Gio.Icon) else icon, groesse, massstab)
    if k not in _symbole:
        thema, fl = Gtk.IconTheme.get_default(), None
        try:
            if isinstance(icon, str) and icon.startswith("/"):
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(icon, groesse * massstab, groesse * massstab, True)
            else:
                i = thema.lookup_by_gicon(icon, groesse * massstab, Gtk.IconLookupFlags.FORCE_SIZE) if isinstance(icon, Gio.Icon) \
                    else thema.lookup_icon(icon, groesse * massstab, Gtk.IconLookupFlags.FORCE_SIZE)
                pb = i.load_icon() if i else None
            fl = flaeche(pb) if pb else None
        except GLib.Error:
            pass
        if len(_symbole) > 80:
            _symbole.clear()
        _symbole[k] = fl
    return _symbole[k]


def symbole_vergessen(*_a):
    _symbole.clear()
