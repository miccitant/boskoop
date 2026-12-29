"""Widgets am Schreibtisch: jedes ein eigenes kleines Fenster unter allen anderen. Was verdeckt ist, wird weder gemalt
noch abgefragt; bei gesperrtem Bildschirm schläft alles."""
import cairo
from gi.repository import Gdk, Gio, GLib, Gtk

from . import raster
from .hintergrund import Milchglas
from .kern import _, RADIUS
from .maler import Farben, karte_schneiden
from .wirt import Wirt, durchsichtig, nur_unten


class Fenster(Gtk.Window):
    def __init__(self, tisch, k):
        super().__init__(type=Gtk.WindowType.TOPLEVEL, title=k.w.name)
        nur_unten(self)
        self.set_role("boskoop-widget")
        self.set_accept_focus(bool(k.w.tastatur or k.kinder))
        durchsichtig(self)
        self.tisch, self.k, self.bereit = tisch, k, False
        self.add(k)
        self.connect("key-press-event", lambda _w, e: self._taste(e))
        self.connect("notify::is-active", lambda *_a: k.neu())
        self.connect("delete-event", lambda *_a: True)              # ⌘W / ⌘Q nimmt kein Widget weg

    def _taste(self, e):
        if isinstance(self.get_focus(), (Gtk.Entry, Gtk.TextView)):
            return False
        return self.k.tasten(e)


class Platzhalter(Gtk.Window):
    """zeigt beim Ziehen, wo die Kachel einrastet"""

    def __init__(self, akzent):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        nur_unten(self)
        self.set_accept_focus(False)
        self.akzent, self.zoom = akzent, 1.0
        durchsichtig(self)
        self.connect("draw", self._draw)
        self.connect("realize", lambda *_a: self.get_window().input_shape_combine_region(cairo.Region(), 0, 0))

    def _draw(self, _w, cr):
        cr.set_operator(cairo.Operator.SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.Operator.OVER)
        a = self.get_allocation()
        cr.translate(2, 2)
        karte_schneiden(cr, a.width - 4, a.height - 4, RADIUS * self.zoom)
        cr.set_source_rgba(1, 1, 1, .20)
        cr.fill_preserve()
        cr.set_source_rgba(1, 1, 1, .75)
        cr.set_line_width(2)
        cr.stroke()
        return True

    def zeigen(self, x, y, b, h, zoom):
        self.zoom = zoom
        self.set_size_request(b, h)
        self.resize(b, h)
        self.move(x, y)
        self.show()


class Tisch(Wirt):
    ORT = "tisch"
    WECHSEL = _("Auf das Fensterbrett legen")

    def __init__(self, app, lager):
        super().__init__(app, lager)
        self.glas = Milchglas(self._bild_neu)
        self.effekte = Gdk.Screen.get_default().is_composited()
        self.verdeckt, self.gesperrt, self.aktiv = set(), False, True
        self.uhr = 0
        self.wnck = self.abos = None
        self.vorn = None
        self.platzhalter = None
        s = Gdk.Screen.get_default()
        self.zeichen = [(s, s.connect(n, f)) for n, f in (("monitors-changed", self._schirme_neu), ("size-changed", self._schirme_neu),
                                                         ("composited-changed", self._effekte_neu))]
        self._sperre()

    # ---- Aussehen
    def _bild_neu(self):
        for k in self.kacheln:
            k.neu()

    def _effekte_neu(self, s):
        self.effekte = s.is_composited()
        for k in self.kacheln:
            self.umriss(k)
        self._bild_neu()

    def umriss(self, k):
        """Ohne Fenstereffekte ist ein Fenster immer deckend: dann auf die runde Karte zuschneiden, ohne Schatten"""
        w = getattr(k, "fenster", None) and k.fenster.get_window()
        if not w:
            return
        if self.effekte:
            return w.shape_combine_region(None, 0, 0)
        (b, h), r, e = k.masse(), k.rand(), round(RADIUS * k.zoom)
        form = cairo.Region(cairo.RectangleInt(r, r + e, b, h - 2 * e))
        for i in range(e):
            z = round(e - (e * e - (e - i - .5) ** 2) ** .5)
            for y in (r + i, r + h - 1 - i):
                form.union(cairo.RectangleInt(r + z, y, b - 2 * z, 1))
        if self.bearbeiten:                             # der Knopf zum Wegnehmen ragt über die Ecke
            m = r + round(3 * k.zoom)
            for i in range(-11, 12):
                z = int((132 - i * i) ** .5)
                form.union(cairo.RectangleInt(m - z, m - 1 + i, 2 * z, 1))
        w.shape_combine_region(form, 0, 0)

    def hintergrund(self, k):
        if k.w.eigener_grund:
            return None
        g = k.schirm.get_geometry()

        def malen(cr):
            cr.save()
            cr.scale(1 / k.zoom, 1 / k.zoom)
            self.glas.malen(cr, self.schirmname(k.schirm), g.width, g.height, k.ix, k.iy)
            cr.restore()
        return malen

    def farben(self, k):
        if self.lager.stil != "glas":
            return super().farben(k)
        g, (b, h) = k.schirm.get_geometry(), k.masse()
        hell = self.glas.helligkeit(self.schirmname(k.schirm), g.width, g.height, k.ix, k.iy, b, h)
        f = Farben(hell < .62, self.akzent)
        f.karte = (.08, .08, .11, 1) if f.dunkel else (1, 1, 1, 1)
        return f

    def deckung(self, _k, f):
        if self.lager.stil == "glas":
            return .30 if f.dunkel else .36
        return .74 if f.dunkel else .72

    def darunter(self, k, cr):
        if self.effekte:
            cr.set_source_rgba(0, 0, 0, 0)
            cr.paint()
        else:                                           # ohne Fenstereffekte: das Hintergrundbild selbst malen
            g, r = k.schirm.get_geometry(), k.rand()
            cr.set_operator(cairo.Operator.OVER)
            self.glas.malen(cr, self.schirmname(k.schirm), g.width, g.height, k.ix - r, k.iy - r)

    # ---- Kacheln
    def schirm_zu(self, name):
        alle = self.schirme()
        return next((m for m in alle if name and self.schirmname(m) == name), None) or \
            Gdk.Display.get_default().get_primary_monitor() or alle[0]

    def dazu(self, teil, neu=True):
        k = self.bauen(teil)
        if not k:
            return None
        s = self.schirm_zu(teil["schirm"]) if not neu or teil["schirm"] else self.zeiger()[0]
        k.schirm, k.ix, k.iy = s, 0, 0
        b, h = k.masse()
        ra = self.rahmen(s)
        if teil["x"] is None or teil["y"] is None:
            x, y = raster.freier_platz(b, h, self.andere(k, s), ra, self.lager.zoom)
            teil.update(x=x, y=y, schirm=self.schirmname(s))
            self.lager.merken()
        else:
            # auf einem kleineren oder anderen Bildschirm hereinholen, den gemerkten Platz aber behalten
            x, y = (round(v) for v in raster.klemmen(teil["x"], teil["y"], b, h, ra))
        k.fenster = Fenster(self, k)
        self.kacheln.append(k)
        k.fenster.realize()
        self.hinlegen(k, x, y, s)
        k.show_all()
        k.fenster.show()
        self.hinlegen(k, x, y, s)
        self._wache()
        self._decken()
        k.erscheinen(neu)
        self.beginnen(k)
        k.connect("scroll-event", lambda *_a: True)
        return k

    def abbauen(self, k):
        k.fenster.destroy()
        self.verdeckt.discard(k)

    def hinlegen(self, k, x, y, schirm):
        anders = (x, y, schirm) != (k.ix, k.iy, k.schirm)
        k.ix, k.iy, k.schirm = x, y, schirm
        g, r = schirm.get_geometry(), k.rand()
        k.fenster.move(g.x + x - r, g.y + y - r)
        if anders and not k.w.eigener_grund or not self.effekte:
            k.neu()                                     # dahinter liegt ein anderes Stück Hintergrund

    def blass(self, a):
        """solange das Fensterbrett offen ist, treten die Widgets am Schreibtisch zurück"""
        for k in self.kacheln:
            k.fenster.set_opacity(a)

    def tastenziel(self):
        return next((k for k in self.kacheln if k.fenster.is_active()), None)

    def alles_weg(self):
        for k in list(self.kacheln):
            k.w.stopp()
            self.abbauen(k)
        self.kacheln.clear()

    # ---- Ziehen
    def zug_an(self, k):
        self.zugstart = (k.ix, k.iy, k.schirm.get_geometry())
        k.fenster.get_window().raise_()
        if not self.platzhalter:
            self.platzhalter = Platzhalter(self.akzent)

    def zug(self, k, dx, dy, rx, ry):
        x0, y0, g0 = self.zugstart
        s = Gdk.Display.get_default().get_monitor_at_point(rx, ry)
        g = s.get_geometry()
        x, y = round(x0 + dx + g0.x - g.x), round(y0 + dy + g0.y - g.y)
        self.hinlegen(k, x, y, s)
        b, h = k.masse()
        self.ziel = (*raster.einrasten(x, y, b, h, self.andere(k, s), self.rahmen(s), self.lager.zoom), s)
        self.platzhalter.zeigen(g.x + self.ziel[0], g.y + self.ziel[1], b, h, self.lager.zoom)

    def zug_aus(self, k):
        x, y, s = self.ziel
        self.platzhalter.hide()
        k.teil.update(x=x, y=y, schirm=self.schirmname(s))
        self.lager.merken()
        self.gleiten(k, x, y, s)

    # ---- Bildschirme
    def _schirme_neu(self, *_a):
        GLib.timeout_add(500, self._neu_ordnen)

    def _neu_ordnen(self):
        self.glas.vergessen()
        for k in self.kacheln:
            s = self.schirm_zu(k.teil["schirm"])
            k.umbauen()
            b, h = k.masse()
            self.hinlegen(k, *(round(v) for v in raster.klemmen(k.teil["x"], k.teil["y"], b, h, self.rahmen(s))), s)
            k.neu()
        self._decken()
        return False

    # ---- Ruhe, wenn nichts zu sehen ist
    def zu_sehen(self, k):
        return not self.gesperrt and k not in self.verdeckt

    def _sperre(self):
        def an_aus(_b, _s, _p, _i, _sig, p):
            self.gesperrt = bool(p.unpack()[0])
            if not self.gesperrt:
                self._alle_wecken()

        def geschlafen(_b, _s, _p, _i, _sig, p):
            if not p.unpack()[0]:
                GLib.timeout_add(600, lambda: (self._alle_wecken(), False)[1])
        self.dbus = []
        for art, name, schnitt, signal, tun in (
                (Gio.BusType.SESSION, None, "org.xfce.ScreenSaver", "ActiveChanged", an_aus),
                (Gio.BusType.SYSTEM, "org.freedesktop.login1", "org.freedesktop.login1.Manager", "PrepareForSleep", geschlafen)):
            try:
                b = Gio.bus_get_sync(art, None)
                self.dbus.append((b, b.signal_subscribe(name, schnitt, signal, None, None, Gio.DBusSignalFlags.NONE, tun)))
            except GLib.Error:
                pass

    def _alle_wecken(self):
        for k in self.kacheln:
            if self.zu_sehen(k):
                k.w.aufwachen()

    def _wache(self):
        """Fensterliste beobachten, sobald es etwas zu verdecken gibt"""
        if self.wnck is not None:
            return
        try:
            import gi
            gi.require_version("Wnck", "3.0")
            from gi.repository import Wnck
        except (ImportError, ValueError):
            self.wnck = False
            return
        self.wnck = Wnck.Screen.get_default()
        self.wnck.connect("active-window-changed", self._vorn_neu)
        self.wnck.connect("window-stacking-changed", self._bald)
        self.wnck.connect("active-workspace-changed", self._bald)
        self.wnck.connect("showing-desktop-changed", self._bald)

    def _vorn_neu(self, *_a):
        if self.vorn:
            for z in self.abos:
                self.vorn.disconnect(z)
        self.vorn = self.wnck.get_active_window()
        self.abos = [self.vorn.connect(n, self._bald) for n in ("geometry-changed", "state-changed")] if self.vorn else []
        self._bald()

    def _bald(self, *_a):
        if not self.uhr:
            self.uhr = GLib.timeout_add(250, self._decken)

    def _decken(self):
        self.uhr = 0
        if not self.wnck:
            return False
        platz = self.wnck.get_active_workspace()
        sf = Gdk.Screen.get_default().get_root_window().get_scale_factor()
        decken = []
        for f in self.wnck.get_windows_stacked():
            if f.is_minimized() or f.is_below() or f.is_shaded() or f.get_window_type().value_nick == "desktop" or \
                    (platz and not f.is_visible_on_workspace(platz)):
                continue
            a = f.get_client_window_geometry()          # ohne Schatten; durchscheinende Ränder zählen nicht
            decken.append(tuple(v / sf for v in (a.xp, a.yp, a.widthp, a.heightp)))
        # viele kleine Fenster zusammen zu prüfen lohnt nicht: eines muss die Karte ganz verdecken
        neu = set()
        for k in self.kacheln:
            g, (b, h) = k.schirm.get_geometry(), k.masse()
            x, y = g.x + k.ix, g.y + k.iy
            if any(dx <= x + 2 and dy <= y + 2 and dx + db >= x + b - 2 and dy + dh >= y + h - 2 for dx, dy, db, dh in decken):
                neu.add(k)
        frei, self.verdeckt = self.verdeckt - neu, neu
        for k in frei:
            if k in self.kacheln and self.zu_sehen(k):
                k.w.aufwachen()
        return False


