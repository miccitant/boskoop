"""Eine Kachel: Karte, Schatten und Inhalt eines Widgets, dazu Maus, Ziehen und Eingabefelder"""
import math
import sys
import traceback

import cairo
from gi.repository import Gdk, Gtk

from .kern import _, GROESSEN, GROESSEN_NAMEN, RADIUS, RAND, animieren, ruhig
from .maler import Farben, Maler, karte_schneiden

_schatten = {}


def schatten(cr, b, h, staerke=1.0):
    """weicher Schatten unter der Karte; einmal gerechnet, dann nur noch gemalt"""
    k = (b, h)
    if k not in _schatten:
        n = 12
        fl = cairo.RecordingSurface(cairo.CONTENT_ALPHA, None)
        c = cairo.Context(fl)
        for i in range(n):
            w = RAND - 2 - i * (RAND - 2) / n
            c.save()
            c.translate(RAND - w, RAND - w + 4)
            karte_schneiden(c, b + 2 * w, h + 2 * w, RADIUS + w * .8)
            c.set_source_rgba(0, 0, 0, .012 + .0035 * i)
            c.fill()
            c.restore()
        bild = cairo.ImageSurface(cairo.FORMAT_A8, b + 2 * RAND, h + 2 * RAND)
        c = cairo.Context(bild)
        c.set_source_surface(fl)
        c.paint()
        _schatten[k] = bild
    cr.set_source_rgba(0, 0, 0, staerke)
    cr.mask_surface(_schatten[k], 0, 0)


def karte_malen(cr, w, farben, hintergrund=None, maus=None, gedrueckt=None, auftritt=1.0, mit_schatten=True, deckung=None):
    """Malt das Widget w samt Schatten; die Karte beginnt bei (RAND, RAND). hintergrund(cr): malt das Milchglas.
    Gibt den Maler (mit den Klickflächen) zurück."""
    b, h = GROESSEN[w.groesse]
    if mit_schatten:
        schatten(cr, b, h)
    cr.save()
    cr.translate(RAND, RAND)
    m = Maler(cr, b, h, farben, None, maus, gedrueckt, auftritt)
    cr.push_group()                 # erst malen, dann mit einer weichen Kante zuschneiden
    if not w.eigener_grund:
        if hintergrund:
            hintergrund(cr)
        k = farben.karte
        cr.set_source_rgba(*k[:3], k[3] if deckung is None else deckung)
        cr.paint()
    cr.save()
    w.malen(m)
    cr.restore()
    cr.pop_group_to_source()
    karte_schneiden(cr, b, h)
    cr.fill()
    # feiner Rand: oben hell, unten kaum
    cr.set_line_width(1)
    cr.save()
    cr.translate(.5, .5)
    karte_schneiden(cr, b - 1, h - 1)
    v = cairo.LinearGradient(0, 0, 0, h)
    v.add_color_stop_rgba(0, 1, 1, 1, .30 if farben.dunkel else .75)
    v.add_color_stop_rgba(1, 1, 1, 1, .08 if farben.dunkel else .25)
    cr.set_source(v)
    cr.stroke()
    cr.restore()
    cr.restore()
    return m


def akzentfarbe():
    s = Gtk.StyleContext()
    p = Gtk.WidgetPath()
    p.append_type(Gtk.Window)
    s.set_path(p)
    da, f = s.lookup_color("theme_selected_bg_color")
    return (f.red, f.green, f.blue, 1.0) if da else (1, .48, .10, 1.0)


def system_dunkel():
    """Ist das Farbschema des Systems dunkel?"""
    s = Gtk.StyleContext()
    p = Gtk.WidgetPath()
    p.append_type(Gtk.Window)
    s.set_path(p)
    da, f = s.lookup_color("theme_bg_color")
    return da and .299 * f.red + .587 * f.green + .114 * f.blue < .5


class Kachel(Gtk.EventBox):
    """Ein Widget zum Anfassen. Der Wirt (Schreibtisch oder Fensterbrett) sagt, ob es zu sehen ist, was dahinter liegt,
    und kümmert sich ums Verschieben."""
    ZUGSCHWELLE = 5

    def __init__(self, teil, klasse, wirt):
        super().__init__(app_paintable=True, can_focus=False)
        self.teil, self.wirt = teil, wirt
        self.w = klasse(teil["opt"], teil["groesse"])
        self.w.kachel = self
        self.zoom = wirt.lager.zoom
        self.bild = None                    # fertig gemalt
        self.schmutzig = True
        self.knoepfe, self.unter, self.gedrueckt = [], None, None
        self.maus = None
        self.druck = None                   # (x, y, root_x, root_y) beim Drücken
        self.zieht = False
        self.regler = None
        self.auftritt = 1.0                 # Ringe und Balken laufen beim Erscheinen auf
        self.form = (1.0, 1.0, 1.0)         # (Breite, Höhe, Deckkraft) beim Erscheinen und Umdrehen
        self.glanz = 0.0
        self.kaputt = False
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.POINTER_MOTION_MASK |
                        Gdk.EventMask.LEAVE_NOTIFY_MASK | Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        self.fest = Gtk.Fixed()
        self.add(self.fest)
        self._groesse_setzen()
        self._kinder()
        self.connect("draw", self._draw)
        self.connect("button-press-event", self._druck)
        self.connect("button-release-event", self._los)
        self.connect("motion-notify-event", self._bewegt)
        self.connect("leave-notify-event", self._weg)
        self.connect("scroll-event", self._rad)
        self.connect("realize", self._realisiert)
        self.connect("size-allocate", lambda *_a: self._eingabeform())
        self._rest = 0.0
        self.get_accessible().set_name(klasse.name)
        self.get_accessible().set_description(klasse.text)

    # ---- Maße
    def masse(self):
        """Breite und Höhe der Karte am Bildschirm"""
        b, h = GROESSEN[self.teil["groesse"]]
        return round(b * self.zoom), round(h * self.zoom)

    def rand(self):
        return round(RAND * self.zoom)

    def _groesse_setzen(self):
        b, h = self.masse()
        self.set_size_request(b + 2 * self.rand(), h + 2 * self.rand())

    def massstab(self):
        return max(1, math.ceil(self.get_scale_factor() * self.zoom))

    def _realisiert(self, *_a):
        w = self.get_window()
        w.set_background_rgba(Gdk.RGBA(0, 0, 0, 0))
        self._eingabeform()

    def _eingabeform(self):
        """Klicks auf den Schatten gehen an das, was darunter liegt"""
        w = self.get_window()
        if w:
            b, h = self.masse()
            r = self.rand()
            o = round(10 * self.zoom) if self.wirt.bearbeiten else 0
            w.input_shape_combine_region(cairo.Region(cairo.RectangleInt(r - o, r - o, b + o, h + o)), 0, 0)
            self.wirt.umriss(self)

    # ---- Eingabefelder
    def _kinder(self):
        for k in self.fest.get_children():
            self.fest.remove(k)
        z, r = self.zoom, self.rand()
        self.kinder = self.w.kinder()
        for k, x, y, b, h in self.kinder:
            if k.get_parent():
                k.get_parent().remove(k)
            k.set_size_request(round(b * z), round(h * z))
            innen = k.get_child() if isinstance(k, Gtk.ScrolledWindow) else k
            g = getattr(self.w, "schriftgroesse", lambda: 13)() * z
            css = Gtk.CssProvider()
            css.load_from_data(("* { font-size: %.1fpx; }" % g).encode())
            innen.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 5)
            self.fest.put(k, r + round(x * z), r + round(y * z))
        self.fest.show_all()

    def umbauen(self):
        """Größe, Vergrößerung oder Einstellungen haben sich geändert"""
        self.zoom = self.wirt.lager.zoom
        self.w.groesse = self.teil["groesse"]
        self.w.b, self.w.h = GROESSEN[self.w.groesse]
        self._groesse_setzen()
        self._kinder()
        self._eingabeform()
        self.bild = None
        self.w.neu_einrichten()
        self.neu()

    # ---- was Widgets vom Wirt brauchen
    def zu_sehen(self):
        return self.wirt.zu_sehen(self)

    def neu(self):
        self.schmutzig = True
        if self.zu_sehen():
            self.queue_draw()

    def gemerkt(self):
        self.wirt.lager.merken()

    def einstellen(self):
        self.wirt.einstellen(self)

    def hat_fokus(self):
        t = self.get_toplevel()
        return isinstance(t, Gtk.Window) and t.is_active() and self.wirt.tastenziel() is self

    def animieren(self, sek, schritt, ende):
        return animieren(self, sek, schritt, ende)

    def auswahl(self, eintraege):
        m = Gtk.Menu()
        gruppe = None
        for text, aktiv, tun in eintraege:
            e = Gtk.RadioMenuItem.new_with_label_from_widget(gruppe, text)
            gruppe = gruppe or e
            e.set_active(aktiv)
            e.connect("activate", lambda e, tun=tun: e.get_active() and tun())
            m.append(e)
        self._menue_zeigen(m)

    def _menue_zeigen(self, m):
        m.show_all()
        m.attach_to_widget(self, None)
        m.connect("selection-done", lambda m: (m.detach(), self._weg()))
        self.menue = m
        m.popup_at_pointer(Gtk.get_current_event())

    # ---- Zeichnen
    def farben(self):
        w = self.w
        if w.eigener_grund and w.hell is not None:
            return Farben(not w.hell, self.wirt.akzent)
        return self.wirt.farben(self)

    def _rendern(self):
        self.schmutzig = False
        s = self.get_scale_factor()
        b, h, r = *self.masse(), self.rand()
        gr = ((b + 2 * r) * s, (h + 2 * r) * s)
        if self.bild is None or (self.bild.get_width(), self.bild.get_height()) != gr:
            self.bild = cairo.ImageSurface(cairo.FORMAT_ARGB32, *gr)
        f = self.farben()
        maus = None if self.maus is None or self.zieht else ((self.maus[0] - r) / self.zoom, (self.maus[1] - r) / self.zoom)

        def malen(w):
            cr = cairo.Context(self.bild)
            cr.set_operator(cairo.Operator.CLEAR)
            cr.paint()
            cr.set_operator(cairo.Operator.OVER)
            cr.scale(s * self.zoom, s * self.zoom)
            return karte_malen(cr, w, f, self.wirt.hintergrund(self), maus, self.gedrueckt, self.auftritt, True, self.wirt.deckung(self, f))
        try:
            self.knoepfe = malen(self.w).knoepfe
            self.kaputt = False
        except Exception:                               # ein Widget darf nie alles mitreißen
            if not self.kaputt:
                traceback.print_exc(file=sys.stderr)
            self.kaputt = True
            self.knoepfe = malen(_Panne(self.w)).knoepfe
        self.bild.flush()

    def _draw(self, _w, cr):
        if self.schmutzig or self.bild is None:
            self._rendern()
        s = self.get_scale_factor()
        cr.save()
        cr.set_operator(cairo.Operator.SOURCE)
        self.wirt.darunter(self, cr)
        cr.set_operator(cairo.Operator.OVER)
        fb, fh, fa = self.form
        b, h = self.bild.get_width() / s, self.bild.get_height() / s
        if (fb, fh) != (1.0, 1.0):
            cr.translate(b / 2, h / 2)
            cr.scale(max(.001, fb), max(.001, fh))
            cr.translate(-b / 2, -h / 2)
        cr.scale(1 / s, 1 / s)
        cr.set_source_surface(self.bild, 0, 0)
        cr.paint_with_alpha(fa)
        cr.scale(s, s)
        if self.glanz > 0:                              # Lichtring beim Dazulegen
            r = self.rand()
            kb, kh = self.masse()
            cr.save()
            cr.translate(r, r)
            karte_schneiden(cr, kb, kh, RADIUS * self.zoom)
            cr.set_line_width(4)
            cr.set_source_rgba(*self.wirt.akzent[:3], self.glanz)
            cr.stroke()
            cr.restore()
        if self.wirt.bearbeiten:
            r = self.rand()
            m = r + 3 * self.zoom
            cr.arc(m, m, 11.5, 0, 2 * math.pi)
            cr.set_source_rgba(0, 0, 0, .22)
            cr.fill()
            cr.arc(m, m - 1, 11, 0, 2 * math.pi)
            cr.set_source_rgb(*((.93, .26, .22) if self.unter == "-weg" else (.96, .96, .97)))
            cr.fill()
            cr.set_line_width(2)
            cr.set_line_cap(cairo.LineCap.ROUND)
            cr.set_source_rgb(*((1, 1, 1) if self.unter == "-weg" else (.2, .2, .22)))
            cr.move_to(m - 5, m - 1)
            cr.line_to(m + 5, m - 1)
            cr.stroke()
        cr.restore()
        return self.form != (1.0, 1.0, 1.0)             # beim Umdrehen die Eingabefelder nicht mitmalen

    def erscheinen(self, neu=False, warten=0.0):
        """neu: mit Schwung und Lichtring; sonst weich aufgehen. Ringe und Balken laufen dabei auf."""
        if ruhig():
            return
        dauer = .55 if neu else .32
        ganz = dauer + warten
        self.form = (.8, .8, 0.0)

        def schritt(t):
            t = 1 - (1 - t) ** (1 / 3)                  # die weiche Kurve zurückrechnen: hier zählt die Zeit
            t = max(0.0, (t * ganz - warten) / dauer)
            u = 1 - (1 - t) ** 3
            f = u if not neu else 1 + 1.9 * (t - 1) ** 3 + .9 * (t - 1) ** 2        # schwingt ein wenig über
            self.form = (.8 + .2 * f, .8 + .2 * f, min(1, t * 2.4))
            self.glanz = (1 - t) * .9 if neu else 0
            self.auftritt = u
            if neu or t >= 1:
                self.schmutzig = True
            self.queue_draw()

        def fertig():
            self.form, self.glanz, self.auftritt, self.schmutzig = (1.0, 1.0, 1.0), 0.0, 1.0, True
            self.queue_draw()
        animieren(self, ganz, schritt, fertig)

    def verschwinden(self, danach):
        def schritt(t):
            self.form = (1 - .25 * t, 1 - .25 * t, 1 - t)
            self.queue_draw()
        animieren(self, .18, schritt, danach)

    def umdrehen(self, zu, danach=None):
        """zu: die Vorderseite wegdrehen, sonst wieder herdrehen"""
        def schritt(t):
            self.form = ((1 - t) if zu else t, 1.0, 1.0)
            self.queue_draw()

        def fertig():
            self.form = (0.0 if zu else 1.0, 1.0, 1.0)
            self.queue_draw()
            if danach:
                danach()
        animieren(self, .16, schritt, fertig)

    # ---- Maus
    def _treffer(self, x, y):
        r = self.rand()
        if self.wirt.bearbeiten:
            return ("-weg", 0, 0, 0, 0, lambda: self.wirt.entfernen(self), False) if \
                math.hypot(x - r - 3 * self.zoom, y - r - 3 * self.zoom) < 14 else None
        x, y = (x - r) / self.zoom, (y - r) / self.zoom
        for k in reversed(self.knoepfe):
            if k[1] <= x < k[1] + k[3] and k[2] <= y < k[2] + k[4]:
                return k
        return None

    def _druck(self, _w, e):
        if e.window != self.get_window():               # im Eingabefeld: das kümmert sich selbst
            return False
        if e.type != Gdk.EventType.BUTTON_PRESS:
            return True
        if e.button == 3:
            self.rechtsklick()
            return True
        if e.button != 1:
            return False
        self.maus = (e.x, e.y)
        k = self._treffer(e.x, e.y)
        self.druck = (e.x, e.y, e.x_root, e.y_root)
        self.gedrueckt = k[0] if k else None
        self.wirt.angefasst(self)
        if k and k[6]:
            self.regler = k
            self._regeln(e)
        if k:
            self.neu()
        return True

    def _regeln(self, e):
        k, r = self.regler, self.rand()
        k[5](max(0.0, min(1.0, ((e.x - r) / self.zoom - k[1]) / k[3])), max(0.0, min(1.0, ((e.y - r) / self.zoom - k[2]) / k[4])))
        self.neu()

    def _bewegt(self, _w, e):
        self.maus = (e.x, e.y)
        if self.regler:
            self._regeln(e)
            return True
        if self.druck and not self.zieht and e.state & Gdk.ModifierType.BUTTON1_MASK and \
                math.hypot(e.x_root - self.druck[2], e.y_root - self.druck[3]) > self.ZUGSCHWELLE:
            self.zieht, self.gedrueckt = True, None
            self.neu()
            self.wirt.zug_an(self)
        if self.zieht:
            self.wirt.zug(self, e.x_root - self.druck[2], e.y_root - self.druck[3], e.x_root, e.y_root)
            return True
        k = self._treffer(e.x, e.y)
        k = k[0] if k else None
        if k != self.unter:
            self.unter = k
            self.neu()
        return True

    def _los(self, _w, e):
        if e.button != 1 or not self.druck:
            return False
        war, self.druck, regler, self.regler = self.gedrueckt, None, self.regler, None
        self.gedrueckt = None
        if self.zieht:
            self.zieht = False
            self.neu()
            self.wirt.zug_aus(self)
            return True
        self.neu()
        if regler:
            return True
        k = self._treffer(e.x, e.y)
        try:
            if k and k[0] == war:
                k[5]()
            elif not k and war is None and self.wirt.bearbeiten:
                if self.w.optionen:
                    self.einstellen()
            elif not k and war is None:
                self.w.klick()
        except Exception:
            traceback.print_exc(file=sys.stderr)
        return True

    def _weg(self, *_a):
        if not self.zieht and (self.maus or self.unter):
            war, self.maus, self.unter = self.unter, None, None
            if war:
                self.neu()
        return False

    def _rad(self, _w, e):
        da, _dx, dy = e.get_scroll_deltas()
        if not da:
            dy = {Gdk.ScrollDirection.UP: -1, Gdk.ScrollDirection.DOWN: 1}.get(e.direction, 0)
        self._rest += dy                                # am Trackpad kommen viele kleine Schritte
        while abs(self._rest) >= 1:
            d = 1 if self._rest > 0 else -1
            self._rest -= d
            if not self.w.scrollen(d):
                self._rest = 0
                return False
        return True

    def tasten(self, e):
        z = chr(Gdk.keyval_to_unicode(e.keyval) or 0)
        if e.state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.MOD1_MASK | Gdk.ModifierType.SUPER_MASK):
            return False
        return self.w.taste(e, z if z.isprintable() else "")

    # ---- Rechtsklick
    def rechtsklick(self):
        m = Gtk.Menu()

        def eintrag(text, tun, aktiv=None, gruppe=None):
            if aktiv is None:
                e = Gtk.MenuItem(label=text)
                e.connect("activate", lambda _e: tun())
            else:
                e = Gtk.RadioMenuItem.new_with_label_from_widget(gruppe, text)
                e.set_active(aktiv)
                e.connect("activate", lambda e: e.get_active() and tun())
            m.append(e)
            return e
        if self.w.optionen:
            eintrag(_("„{name}“ einstellen …").format(name=self.w.name), self.einstellen)
        for text, tun in self.w.menue():
            eintrag(text, tun)
        if len(self.w.groessen) > 1:
            m.append(Gtk.SeparatorMenuItem())
            g = None
            for gr in self.w.groessen:
                g = eintrag(GROESSEN_NAMEN[gr], lambda gr=gr: self.wirt.groesse(self, gr), gr == self.teil["groesse"], g)
        m.append(Gtk.SeparatorMenuItem())
        eintrag(self.wirt.WECHSEL, lambda: self.wirt.wechseln(self))
        eintrag(_("Widgets bearbeiten …"), self.wirt.app.bibliothek)
        m.append(Gtk.SeparatorMenuItem())
        eintrag(_("Entfernen"), lambda: self.wirt.entfernen(self))
        self._menue_zeigen(m)


class _Panne:
    """steht auf der Karte, wenn sich ein Widget nicht zeichnen lässt"""
    eigener_grund = False

    def __init__(self, w):
        self.groesse, self.name = w.groesse, w.name

    def malen(self, m):
        m.leer("info", self.name, _("Geht gerade nicht"))
