"""Die Widget-Bibliothek: echte Vorschauen in jeder Größe, anklicken oder auf den Schreibtisch ziehen"""
import math
from collections import OrderedDict

import cairo
from gi.repository import Atk, Gdk, GLib, Gtk

from . import bilder, raster
from .basis import ALLE, GRUPPEN
from .einstellen import marke
from .hintergrund import bildschirmbild
from .kachel import karte_malen, system_dunkel, akzentfarbe
from .kern import _, ABSTAND, GROESSEN, GROESSEN_NAMEN, RAND, animieren
from .maler import Farben, Maler
from .wirt import durchsichtig, klassen

GRUPPENFARBE = {"zeit": "#ff9500", "tag": "#ff3b30", "wetter": "#32ade6", "mac": "#5e5ce6", "medien": "#ff2d55", "alltag": "#30b45a",
                "wissen": "#a2845e", "spass": "#af52de"}
MASS = .62              # Vorschau im Verhältnis zur echten Größe
BUEHNE = (246, 232)

SAETZE = [
    (_("Guten Morgen"), _("Wetter, Termine und was heute wichtig ist"),
     [("wetter", "m"), ("termine", "m"), ("uhr", "s"), ("heute", "s"), ("nachrichten", "m")]),
    (_("Konzentriert arbeiten"), _("Aufgaben, Fokus und der Monat im Blick"),
     [("kalender", "l"), ("aufgaben", "m"), ("fokus", "m")]),
    (_("Feierabend"), _("Musik, Mond und ein Bäumchen, das wächst"),
     [("musik", "l"), ("baum", "s"), ("mond", "s"), ("geraeusche", "m")]),
    (_("Unter der Haube"), _("Was dein Mac gerade macht"),
     [("auslastung", "m"), ("waerme", "s"), ("speicherplatz", "s"), ("netz", "s"), ("batterie", "s"), ("meinmac", "m")]),
    (_("In die Welt hinaus"), _("Weltkarte, Fernweh und der Wechselkurs"),
     [("weltuhr", "m"), ("bildtages", "m"), ("sonne", "m"), ("kurs", "s"), ("countdown", "s")]),
    (_("Einfach schön"), _("Klappuhr, Fotos und eine alte Weisheit"),
     [("fotos", "l"), ("klappuhr", "m"), ("spruch", "m")]),
]
LIEBLINGE = ["wetter", "klappuhr", "musik", "weltuhr", "mond", "baum", "kalender", "zettel", "puzzle"]


class Vorschauen:
    """gemalte Vorschauen; nur die letzten werden aufgehoben"""
    HOECHSTENS = 26

    def __init__(self):
        self.bilder = OrderedDict()

    def holen(self, art, g, s, mass=MASS, opt=None, rand=True):
        """Cairo-Bild samt Schatten im Maßstab s * mass"""
        dunkel = system_dunkel()
        k = (art, g, s, mass, dunkel, repr(opt) if opt else "")
        if k in self.bilder:
            self.bilder.move_to_end(k)
            return self.bilder[k]
        w = klassen()[art](dict(opt or {}), g, probe=True)
        b, h = GROESSEN[g]
        fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, math.ceil((b + 2 * RAND) * mass * s), math.ceil((h + 2 * RAND) * mass * s))
        cr = cairo.Context(fl)
        cr.scale(mass * s, mass * s)
        karte_malen(cr, w, Farben(dunkel if w.hell is None or not w.eigener_grund else not w.hell, akzentfarbe()))
        fl.flush()
        self.bilder[k] = fl
        while len(self.bilder) > self.HOECHSTENS:
            self.bilder.popitem(last=False)
        return fl


class Zugbild(Gtk.Window):
    """das Widget in echter Größe unter der Maus, solange es aus der Bibliothek gezogen wird"""

    def __init__(self, fl, b, h):
        super().__init__(type=Gtk.WindowType.POPUP, app_paintable=True)
        self.fl = fl
        durchsichtig(self)
        self.set_size_request(b, h)
        self.connect("draw", self._draw)
        self.connect("realize", lambda *_a: self.get_window().input_shape_combine_region(cairo.Region(), 0, 0))

    def _draw(self, _w, cr):
        s = self.get_scale_factor()
        cr.set_operator(cairo.Operator.SOURCE)
        cr.scale(1 / s, 1 / s)
        cr.set_source_surface(self.fl, 0, 0)
        cr.paint_with_alpha(.94)
        return True


class Karte(Gtk.Box):
    """ein Widget in der Bibliothek: Bühne mit Vorschau, Name, Größen"""

    def __init__(self, bib, klasse, teil=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        self.bib, self.klasse, self.teil = bib, klasse, teil
        self.g = teil["groesse"] if teil else "m" if "m" in klasse.groessen and klasse.art not in ("uhr", "mond") else klasse.groessen[0]
        self.drauf, self.hub, self.druck, self.zug = False, 0.0, None, None
        self.get_style_context().add_class("widgetkarte")
        b = self.buehne = Gtk.EventBox(visible_window=False, can_focus=True)
        b.set_size_request(*BUEHNE)
        b.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.POINTER_MOTION_MASK |
                     Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK | Gdk.EventMask.KEY_PRESS_MASK)
        b.connect("draw", self._draw)
        b.connect("enter-notify-event", lambda *_a: self._drauf(True))
        b.connect("leave-notify-event", lambda *_a: self._drauf(False))
        b.connect("button-press-event", self._druck)
        b.connect("motion-notify-event", self._bewegt)
        b.connect("button-release-event", self._los)
        b.connect("key-press-event", self._taste)
        b.connect("focus-in-event", lambda *_a: b.queue_draw())
        b.connect("focus-out-event", lambda *_a: b.queue_draw())
        a = b.get_accessible()
        a.set_name(_("{name} dazulegen").format(name=klasse.name))
        a.set_description(klasse.text)
        a.set_role(Atk.Role.PUSH_BUTTON)
        self.pack_start(b, False, False, 0)
        kopf = Gtk.Box(spacing=8)
        t = Gtk.Label(label=klasse.name, xalign=0, ellipsize=3)
        t.get_style_context().add_class("kartenname")
        kopf.pack_start(t, True, True, 0)
        if len(klasse.groessen) > 1 and not teil:
            wahl = Gtk.Box(spacing=2, valign=Gtk.Align.CENTER)
            erst = None
            for g in klasse.groessen:
                r = Gtk.RadioButton.new_with_label_from_widget(erst, g.upper())
                r.set_mode(False)
                r.set_tooltip_text(GROESSEN_NAMEN[g])
                r.get_style_context().add_class("groesse")
                erst = erst or r
                r.set_active(g == self.g)
                r.connect("toggled", lambda r, g=g: r.get_active() and self._groesse(g))
                wahl.pack_start(r, False, False, 0)
            kopf.pack_end(wahl, False, False, 0)
        self.pack_start(kopf, False, False, 0)
        t = Gtk.Label(label=klasse.text if not teil else self._was(), xalign=0, yalign=0, wrap=True, lines=3, ellipsize=3, width_chars=30, max_width_chars=30)
        t.get_style_context().add_class("kartentext")
        self.pack_start(t, False, False, 0)
        self.set_size_request(BUEHNE[0], -1)
        self.set_halign(Gtk.Align.START)

    def _was(self):
        o = self.teil["opt"]
        return str(o.get("text") or o.get("titel") or o.get("name") or GROESSEN_NAMEN[self.g])

    def _groesse(self, g):
        self.g = g

        def schritt(t):
            self.hub = .10 * (1 - t) * -1
            self.buehne.queue_draw()
        animieren(self.buehne, .18, schritt)

    def _draw(self, w, cr):
        b, h = w.get_allocated_width(), w.get_allocated_height()
        m = Maler(cr, b, h, Farben(system_dunkel()))
        farbe = GRUPPENFARBE[self.klasse.gruppe]
        m.kasten(0, 0, b, h, 18, farbe, .17 if m.f.dunkel else .13)
        if w.has_focus():
            m.rund(1.5, 1.5, b - 3, h - 3, 17)
            cr.set_line_width(3)
            m.farbe(akzentfarbe())
            cr.stroke()
        s = w.get_scale_factor()
        mass = MASS if self.g != "xl" else .32
        fl = self.bib.bilder.holen(self.klasse.art, self.g, s, mass, self.teil["opt"] if self.teil else None)
        fb, fh = fl.get_width() / s, fl.get_height() / s
        cr.save()
        z = 1 + self.hub
        cr.translate(b / 2, h / 2)
        cr.scale(z / s, z / s)
        cr.set_source_surface(fl, -fb * s / 2, -fh * s / 2)
        cr.paint()
        cr.restore()
        if self.drauf or w.has_focus():
            m.kreis(b - 23, 24, 13.5, (0, 0, 0, .18))
            m.kreis(b - 23, 23, 13, akzentfarbe())
            m.symbol("plus" if not self.teil else "undo-2", b - 31, 15, 16, "#ffffff", 3)
        return True

    def _drauf(self, an):
        self.drauf = an
        von, nach = self.hub, .045 if an else 0.0

        def schritt(t):
            self.hub = von + (nach - von) * t
            self.buehne.queue_draw()
        animieren(self.buehne, .16, schritt)
        w = self.buehne.get_window()
        if w:
            w.set_cursor(Gdk.Cursor.new_from_name(w.get_display(), "grab") if an else None)
        return False

    # ---- anklicken oder ziehen
    def _druck(self, w, e):
        if e.button == 1 and e.type == Gdk.EventType.BUTTON_PRESS:
            self.druck = (e.x_root, e.y_root)
            w.grab_focus()
        return True

    def _bewegt(self, w, e):
        if not self.druck or not e.state & Gdk.ModifierType.BUTTON1_MASK:
            return False
        if not self.zug and math.hypot(e.x_root - self.druck[0], e.y_root - self.druck[1]) > 7:
            z = self.bib.app.lager.zoom
            b, h = GROESSEN[self.g]
            s = w.get_scale_factor()
            opt = self.teil["opt"] if self.teil else None
            self.zug = Zugbild(self.bib.bilder.holen(self.klasse.art, self.g, s, z, opt), round((b + 2 * RAND) * z), round((h + 2 * RAND) * z))
            self.zug.halb = ((b / 2 + RAND) * z, (h / 2 + RAND) * z)
        if self.zug:
            self.zug.move(round(e.x_root - self.zug.halb[0]), round(e.y_root - self.zug.halb[1]))
            self.zug.show()
        return True

    def _los(self, _w, e):
        if not self.druck or e.button != 1:
            return False
        self.druck, zug, self.zug = None, self.zug, None
        if not zug:
            self.dazu()
            return True
        zug.destroy()
        f = self.bib.fenster
        x0, y0 = f.get_window().get_origin()[1:]
        a = f.get_allocation()
        if not (x0 <= e.x_root < x0 + a.width and y0 <= e.y_root < y0 + a.height):
            self.dazu((e.x_root, e.y_root))
        return True

    def _taste(self, _w, e):
        if e.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space):
            self.dazu()
            return True
        return False

    def dazu(self, stelle=None):
        if self.teil:
            self.bib.zurueck(self.teil)
        else:
            self.bib.dazu(self.klasse.art, self.g, stelle)


class Satz(Gtk.Box):
    """mehrere Widgets auf einmal, gezeigt auf dem eigenen Hintergrundbild"""
    MASSE = (382, 236)

    def __init__(self, bib, name, text, teile):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        self.bib, self.name = bib, name
        self.teile = [(a, g) for a, g in teile if klassen()[a].verfuegbar()]
        self.drauf = False
        k = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
        k.get_style_context().add_class("satz")
        self.flaeche = Gtk.DrawingArea()
        self.flaeche.set_size_request(*self.MASSE)
        self.flaeche.connect("draw", self._draw)
        k.add(self.flaeche)
        k.set_tooltip_text(_("Alle auf einmal hinlegen"))
        k.get_accessible().set_name(name)
        k.connect("clicked", lambda _b: bib.satz(self))
        k.connect("enter-notify-event", lambda *_a: self._drauf(True))
        k.connect("leave-notify-event", lambda *_a: self._drauf(False))
        self.pack_start(k, False, False, 0)
        t = Gtk.Label(label=name, xalign=0)
        t.get_style_context().add_class("kartenname")
        self.pack_start(t, False, False, 0)
        t = Gtk.Label(label=text, xalign=0, ellipsize=3)
        t.get_style_context().add_class("kartentext")
        self.pack_start(t, False, False, 0)
        self.set_halign(Gtk.Align.START)
        self.fertig = None

    def _drauf(self, an):
        self.drauf = an
        self.flaeche.queue_draw()
        return False

    def ordnung(self, zoom=1.0):
        masse = [(round(GROESSEN[g][0] * zoom), round(GROESSEN[g][1] * zoom)) for _a, g in self.teile]
        return raster.anordnen(masse, round(704 * zoom), round(ABSTAND * zoom))

    def _bild(self, s):
        b, h = self.MASSE
        fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, b * s, h * s)
        cr = cairo.Context(fl)
        cr.scale(s, s)
        m = Maler(cr, b, h, Farben(system_dunkel()))
        m.rund(0, 0, b, h, 18)
        cr.clip()
        if self.bib.wand:
            m.bild(self.bib.wand, 0, 0, b, h)
        else:
            m.grund("#7a9cc6", "#c9a0a0", schraeg=True)
        plaetze, gb, gh = self.ordnung()
        z = min((b - 36) / gb, (h - 30) / gh)
        dunkel = system_dunkel()
        for (a, g), (x, y) in zip(self.teile, plaetze):
            w = klassen()[a]({}, g, probe=True)
            cr.save()
            cr.translate((b - gb * z) / 2 + x * z, (h - gh * z) / 2 + y * z)
            cr.scale(z, z)
            cr.translate(-RAND, -RAND)
            karte_malen(cr, w, Farben(dunkel if w.hell is None or not w.eigener_grund else not w.hell, akzentfarbe()))
            cr.restore()
        return fl

    def _draw(self, w, cr):
        s = w.get_scale_factor()
        k = (s, system_dunkel(), id(self.bib.wand))
        if not self.fertig or self.fertig[0] != k:
            self.fertig = (k, self._bild(s))
        cr.save()
        cr.scale(1 / s, 1 / s)
        cr.set_source_surface(self.fertig[1], 0, 0)
        cr.paint()
        cr.restore()
        if self.drauf:
            b, h = self.MASSE
            m = Maler(cr, b, h, Farben(True))
            m.kasten(0, 0, b, h, 18, (0, 0, 0, .28))
            t = _("Alle hinlegen")
            tb = m.messen(t, 14, "halbfett")[0] + 46
            m.kasten((b - tb) / 2, h / 2 - 18, tb, 36, 18, akzentfarbe())
            m.symbol("plus", (b - tb) / 2 + 13, h / 2 - 8, 16, "#ffffff", 3)
            m.text((b - tb) / 2 + 34, h / 2, t, 14, "#ffffff", "halbfett", mitte_y=True)
        return True


class Bibliothek:
    def __init__(self, app, ort):
        self.app, self.bilder = app, Vorschauen()
        self.ort = ort
        self.wand = None
        klassen()
        f = self.fenster = Gtk.ApplicationWindow(application=app, title=_("Widgets"), icon_name="boskoop-fensterbrett",
                                                      skip_taskbar_hint=True, skip_pager_hint=True)     # wie am Mac: kein Symbol im Dock
        # nicht minimierbar: ohne Symbol im Dock käme es nicht wieder
        f.connect("realize", lambda w: w.get_window().set_functions(Gdk.WMFunction.MOVE | Gdk.WMFunction.RESIZE | Gdk.WMFunction.MAXIMIZE | Gdk.WMFunction.CLOSE))
        f.set_default_size(1052, 690)
        f.get_style_context().add_class("bibliothek")
        f.connect("delete-event", lambda *_a: app.bibliothek_zu() or True)
        f.connect("key-press-event", self._taste)
        paar = Gtk.Box()
        paar.pack_start(self._leiste(), False, False, 0)
        rechts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        rechts.pack_start(self._kopf(), False, False, 0)
        ueber = Gtk.Overlay()
        self.roll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.seite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.seite.get_style_context().add_class("seite")
        self.roll.add(self.seite)
        ueber.add(self.roll)
        self.meldung = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_UP, halign=Gtk.Align.CENTER, valign=Gtk.Align.END)
        self.meldezeile = Gtk.Box(spacing=12)
        self.meldezeile.get_style_context().add_class("meldung")
        self.meldetext = Gtk.Label()
        self.meldeknopf = Gtk.Button(label=_("Zeigen"))
        self.meldeknopf.connect("clicked", lambda _b: self.app.schreibtisch_zeigen())
        self.meldezeile.pack_start(self.meldetext, False, False, 0)
        self.meldezeile.pack_start(self.meldeknopf, False, False, 0)
        self.meldung.add(self.meldezeile)
        ueber.add_overlay(self.meldung)
        ueber.set_overlay_pass_through(self.meldung, False)
        self.melde_uhr = 0
        rechts.pack_start(ueber, True, True, 0)
        paar.pack_start(rechts, True, True, 0)
        f.add(paar)
        paar.show_all()
        pfad = bildschirmbild()
        if pfad:
            bilder.laden(pfad, 900, self._wand_da)
        self.liste.select_row(self.liste.get_row_at_index(0))
        self.liste.get_row_at_index(0).grab_focus()

    def _wand_da(self, fl, _farbe):
        self.wand = fl
        self.seite.queue_draw()

    # ---- Aufbau
    def _leiste(self):
        l = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        l.get_style_context().add_class("seitenleiste")
        l.set_size_request(224, -1)
        self.suche = Gtk.SearchEntry(placeholder_text=_("Widgets suchen"))
        self.suche.connect("search-changed", self._suchen)
        l.pack_start(self.suche, False, False, 0)
        self.liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.BROWSE)
        self.liste.connect("row-selected", self._gewaehlt)
        for k, name, sym, farbe in [("start", _("Empfohlen"), "sparkles", "#ff9f0a"), ("alle", _("Alle Widgets"), "layout-grid", "#8e8e93")] + \
                [(k, n, s, GRUPPENFARBE[k]) for k, n, s in GRUPPEN] + [("weg", _("Zuletzt entfernt"), "history", "#8e8e93")]:
            z = Gtk.ListBoxRow()
            b = Gtk.Box(spacing=10)
            b.pack_start(marke(sym, farbe, 22), False, False, 0)
            b.pack_start(Gtk.Label(label=name, xalign=0), True, True, 0)
            z.add(b)
            z.was, z.titel = k, name
            if k == "weg":
                self.wegzeile = z
            self.liste.add(z)
        l.pack_start(self.liste, True, True, 0)
        t = Gtk.Label(label=_("Anklicken oder an die gewünschte Stelle ziehen. Solange dieses Fenster offen ist, kannst du liegende Widgets mit − "
                              "wegnehmen und durch Anklicken einstellen."), xalign=0, wrap=True, max_width_chars=24)
        t.get_style_context().add_class("hinweis")
        l.pack_end(t, False, False, 0)
        return l

    def _segment(self, eintraege, jetzt, tun):
        b = Gtk.Box()
        b.get_style_context().add_class("linked")
        erst, aus = None, {}
        for k, n in eintraege:
            r = Gtk.RadioButton.new_with_label_from_widget(erst, n)
            r.set_mode(False)
            erst = erst or r
            r.set_active(k == jetzt)
            r.connect("toggled", lambda r, k=k: r.get_active() and tun(k))
            b.pack_start(r, True, True, 0)
            aus[k] = r
        return b, aus

    def _kopf(self):
        k = Gtk.Box(spacing=10)
        k.get_style_context().add_class("kopf")
        self.titel = Gtk.Label(xalign=0)
        self.titel.get_style_context().add_class("grosstitel")
        k.pack_start(self.titel, True, True, 0)
        aussehen = Gtk.MenuButton(label=_("Aussehen"))
        aussehen.set_popover(self._aussehen())
        k.pack_end(aussehen, False, False, 0)
        s, self.ortknoepfe = self._segment([("tisch", _("Schreibtisch")), ("brett", _("Fensterbrett"))], self.ort, self._ort)
        s.set_tooltip_text(_("Wohin neue Widgets kommen"))
        k.pack_end(s, False, False, 0)
        t = Gtk.Label(label=_("Ablegen auf"))
        t.get_style_context().add_class("dim-label")
        k.pack_end(t, False, False, 0)
        return k

    def _aussehen(self):
        p = Gtk.Popover()
        g = Gtk.Grid(row_spacing=12, column_spacing=14, margin=16)
        la = self.app.lager

        def zeile(i, name, feld):
            g.attach(Gtk.Label(label=name, xalign=1), 0, i, 1, 1)
            g.attach(feld, 1, i, 1, 1)
        zeile(0, _("Stil"), self._segment([("auto", _("Wie das System")), ("hell", _("Hell")), ("dunkel", _("Dunkel")), ("glas", _("Glas"))], la.stil,
                                         lambda v: self.app.setzen(stil=v))[0])
        zeile(1, _("Größe"), self._segment([(.85, _("Klein")), (1.0, _("Normal")), (1.2, _("Groß"))], la.zoom, lambda v: self.app.setzen(zoom=v))[0])
        s = Gtk.Switch(active=la.tisch, halign=Gtk.Align.START)
        s.connect("notify::active", lambda s, _p: self.app.setzen(tisch=s.get_active()))
        zeile(2, _("Am Schreibtisch zeigen"), s)
        g.show_all()
        p.add(g)
        return p

    def _ort(self, o):
        self.ort = o

    def ort_zeigen(self, ort):
        if ort in self.ortknoepfe:
            self.ortknoepfe[ort].set_active(True)

    # ---- Seiten
    def _gewaehlt(self, _l, z):
        if z:
            if self.suche.get_text():
                self.suche.set_text("")
            self.zeigen(z.was, z.titel)

    def _suchen(self, _e):
        t = self.suche.get_text().strip()
        if t:
            self.liste.unselect_all()
            worte = t.lower().split()
            self._fuellen(_("Suche"), [c for c in self._alle() if all(w in (c.name + " " + c.text + " " + c.suche).lower() for w in worte)],
                          leer=_("Kein Widget passt zu „{t}“").format(t=t))
        elif not self.liste.get_selected_row():
            self.liste.select_row(self.liste.get_row_at_index(0))

    @staticmethod
    def _alle():
        reihe = [g[0] for g in GRUPPEN]
        return sorted((c for c in ALLE if c.verfuegbar()), key=lambda c: reihe.index(c.gruppe))

    def zeigen(self, was, titel):
        if was == "start":
            self._start(titel)
        elif was == "weg":
            da = [t for t in self.app.lager.weg if t["art"] in klassen()]
            self._fuellen(titel, [], [Karte(self, klassen()[t["art"]], t) for t in da], _("Hier landen Widgets, die du wegnimmst."))
        else:
            self._fuellen(titel, [c for c in self._alle() if was == "alle" or c.gruppe == was])

    def _leeren(self, titel):
        for k in self.seite.get_children():
            k.destroy()
        self.titel.set_text(titel)
        self.roll.get_vadjustment().set_value(0)

    def _raster(self, karten, spalten=6):
        f = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, max_children_per_line=spalten, min_children_per_line=1, column_spacing=18,
                        row_spacing=20, valign=Gtk.Align.START, halign=Gtk.Align.START)
        for k in karten:
            f.add(k)
        for k in f.get_children():
            k.set_can_focus(False)
        return f

    def _fuellen(self, titel, klassen_, karten=(), leer=""):
        self._leeren(titel)
        karten = list(karten) or [Karte(self, c) for c in klassen_]
        if karten:
            self.seite.pack_start(self._raster(karten), False, False, 0)
        else:
            t = Gtk.Label(label=leer, margin_top=120)
            t.get_style_context().add_class("dim-label")
            self.seite.pack_start(t, False, False, 0)
        self.seite.show_all()

    def _start(self, titel):
        self._leeren(titel)

        def ueberschrift(t):
            l = Gtk.Label(label=t, xalign=0)
            l.get_style_context().add_class("abschnitt")
            self.seite.pack_start(l, False, False, 0)
        ueberschrift(_("Fertig zusammengestellt"))
        self.seite.pack_start(self._raster([Satz(self, *s) for s in SAETZE], 3), False, False, 0)
        ueberschrift(_("Zum Verlieben"))
        self.seite.pack_start(self._raster([Karte(self, klassen()[a]) for a in LIEBLINGE if klassen()[a].verfuegbar()]), False, False, 0)
        self.seite.show_all()

    # ---- Dazulegen
    def melden(self, text, zeigen=True):
        self.meldetext.set_text(text)
        self.meldeknopf.set_visible(zeigen)
        self.meldung.set_reveal_child(True)
        if self.melde_uhr:
            GLib.source_remove(self.melde_uhr)
        self.melde_uhr = GLib.timeout_add(4500, self._melden_aus)

    def _melden_aus(self):
        self.melde_uhr = 0
        self.meldung.set_reveal_child(False)
        return False

    def _wohin(self, name):
        am = self.ort == "tisch"
        self.melden((_("„{name}“ liegt am Schreibtisch") if am else _("„{name}“ liegt am Fensterbrett")).format(name=name), am)

    def dazu(self, art, g, stelle=None):
        self.app.neues(art, g, self.ort, stelle)
        self._wohin(klassen()[art].name)

    def satz(self, s):
        self.app.neuer_satz(s.teile, s.ordnung(self.app.lager.zoom), self.ort)
        self._wohin(s.name)

    def zurueck(self, teil):
        self.app.zurueckholen(teil)
        z = self.wegzeile
        self.zeigen("weg", z.titel)

    def geaendert(self):
        z = self.liste.get_selected_row()
        if z is self.wegzeile:
            self.zeigen("weg", z.titel)

    def _taste(self, _w, e):
        if e.keyval == Gdk.KEY_Escape and not self.suche.get_text():
            self.app.bibliothek_zu()
            return True
        if e.state & Gdk.ModifierType.CONTROL_MASK and e.keyval in (Gdk.KEY_f, Gdk.KEY_F):
            self.suche.grab_focus()
            return True
        if e.state & Gdk.ModifierType.CONTROL_MASK and e.keyval in (Gdk.KEY_w, Gdk.KEY_W, Gdk.KEY_q, Gdk.KEY_Q):
            self.app.bibliothek_zu()
            return True
        if not isinstance(self.fenster.get_focus(), Gtk.Entry) and self.suche.handle_event(e):
            self.suche.grab_focus_without_selecting()
            return True
        return False
