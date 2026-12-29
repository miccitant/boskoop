"""Bilder verkleinert laden, neben dem Zeichnen (ein großes Foto darf das Tippen nie anhalten)."""
import os
from concurrent.futures import ThreadPoolExecutor

from gi.repository import GdkPixbuf, GLib

_helfer = ThreadPoolExecutor(max_workers=1)
_lager = {}         # (Pfad, Zeit, Breite, Höhe) -> Pixbuf, die letzten 40


def masse(pfad):
    """(Breite, Höhe) ohne das Bild zu laden, oder None"""
    try:
        art, b, h = GdkPixbuf.Pixbuf.get_file_info(pfad)
    except GLib.Error:
        return None
    return (b, h) if art and b > 0 and h > 0 else None


def einpassen(b, h, max_b, max_h):
    f = min(1.0, max_b / b, max_h / h)
    return max(1, round(b * f)), max(1, round(h * f))


def laden(pfad, breite, hoehe, fertig):
    """fertig(pixbuf oder None) kommt später in der Hauptschleife"""
    try:
        k = (pfad, os.stat(pfad).st_mtime_ns, breite, hoehe)
    except OSError:
        fertig(None)
        return
    if k in _lager:
        fertig(_lager[k])
        return

    def arbeit():
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(pfad, breite, hoehe, True)
            pb = pb.apply_embedded_orientation() or pb
        except GLib.Error:
            pb = None

        def da():
            if pb is not None:
                _lager[k] = pb
                while len(_lager) > 40:
                    _lager.pop(next(iter(_lager)))
            fertig(pb)
            return False
        GLib.idle_add(da)
    _helfer.submit(arbeit)
