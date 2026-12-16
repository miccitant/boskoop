"""Diashow: Vollbild, eine Seite nach der anderen, sanft überblendet (aus bei "Bewegung reduzieren")."""
import time

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib  # noqa: E402
import cairo  # noqa: E402


class Diashow(Gtk.Window):
    def __init__(self, fenster, seiten, start=0):
        super().__init__()
        self.fenster, self.seiten = fenster, seiten
        self.n = max(0, min(start, len(seiten) - 1))
        self.bild = self.alt = None
        self.t0 = 0
        self.weiter_uhr = None
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK)
        self.flaeche = Gtk.DrawingArea()
        self.flaeche.connect("draw", self._malen)
        self.add(self.flaeche)
        self.connect("key-press-event", self._taste)
        self.connect("button-press-event", lambda w, e: self.wechseln(1 if e.button == 1 else -1))
        self.connect("motion-notify-event", self._maus)
        self.connect("configure-event", lambda *_: self._laden(ueberblenden=False))
        self.set_transient_for(fenster.win)
        self.fullscreen()
        self.show_all()
        self._maus()

    def _laden(self, ueberblenden=True):
        a = self.get_allocation()
        if a.width < 10:
            return
        s = self.seiten[self.n]
        if not s.bereit():
            s.quelle.jetzt_laden()
        w, h = s.groesse()
        skala = self.get_scale_factor()
        m = min(a.width / w, a.height / h) * skala
        if not s.ist_pdf:
            m = min(m, 1.0 * skala * 2)
        neu = s.rendern(m)
        self.alt = self.bild if ueberblenden else None
        self.bild = neu
        self.t0 = time.monotonic()
        if self.alt is not None and Gtk.Settings.get_default().get_property("gtk-enable-animations"):
            GLib.timeout_add(16, self._schritt)
        else:
            self.alt = None
        self.flaeche.queue_draw()

    def _schritt(self):
        self.flaeche.queue_draw()
        if time.monotonic() - self.t0 > 0.35:
            self.alt = None
            return False
        return True

    def _malen(self, w, cr):
        a = w.get_allocation()
        cr.set_source_rgb(0, 0, 0)
        cr.paint()
        skala = w.get_scale_factor()
        t = min(1.0, (time.monotonic() - self.t0) / 0.35) if self.alt is not None else 1.0
        for fl, al in ((self.alt, 1 - t), (self.bild, t)):
            if fl is None or al <= 0:
                continue
            b, h = fl.get_width() / skala, fl.get_height() / skala
            cr.save()
            cr.translate((a.width - b) / 2, (a.height - h) / 2)
            cr.scale(1 / skala, 1 / skala)
            cr.set_source_surface(fl, 0, 0)
            cr.paint_with_alpha(al)
            cr.restore()

    def wechseln(self, schritt):
        n = self.n + schritt
        if 0 <= n < len(self.seiten):
            self.n = n
            self._laden()
        return True

    def _taste(self, w, e):
        k = e.keyval
        if k in (Gdk.KEY_Escape, Gdk.KEY_q):
            self.destroy()
        elif k in (Gdk.KEY_Right, Gdk.KEY_Down, Gdk.KEY_space, Gdk.KEY_Page_Down, Gdk.KEY_Return):
            self.wechseln(1)
        elif k in (Gdk.KEY_Left, Gdk.KEY_Up, Gdk.KEY_Page_Up, Gdk.KEY_BackSpace):
            self.wechseln(-1)
        elif k == Gdk.KEY_Home:
            self.wechseln(-self.n)
        elif k == Gdk.KEY_End:
            self.wechseln(len(self.seiten) - 1 - self.n)
        return True

    def _maus(self, *_a):
        """Mauszeiger nach 2 s Ruhe ausblenden"""
        fe = self.get_window()
        if fe:
            fe.set_cursor(None)
        if self.weiter_uhr:
            GLib.source_remove(self.weiter_uhr)

        def weg():
            self.weiter_uhr = None
            if self.get_window():
                self.get_window().set_cursor(Gdk.Cursor.new_for_display(self.get_display(), Gdk.CursorType.BLANK_CURSOR))
            return False
        self.weiter_uhr = GLib.timeout_add(2000, weg)


__all__ = ["Diashow", "cairo"]
