"""Die Rückseite eines Widgets: dreht sich um und zeigt seine Einstellungen. Alles wirkt sofort."""
import os
from datetime import date

import cairo
from gi.repository import Gdk, Gio, GLib, Gtk

from .kern import _, AUSWAHLFARBEN, GROESSEN_NAMEN, animieren, app_info, datum_kurz
from .maler import Farben, Maler
from .quellen import ort_suchen, zonen_suchen
from .wirt import durchsichtig

FARBNAMEN = {"rot": _("Rot"), "orange": _("Orange"), "gelb": _("Gelb"), "gruen": _("Grün"), "blau": _("Blau"), "indigo": _("Indigo"),
             "lila": _("Lila"), "pink": _("Pink")}


def marke(name, farbe, g=26):
    """Symbol eines Widgets auf seinem Farbfeld"""
    a = Gtk.DrawingArea()
    a.set_size_request(g, g)
    a.set_valign(Gtk.Align.CENTER)
    a.connect("draw", lambda w, cr: Maler(cr, g, g, Farben(False)).marke(name, 0, 0, g, farbe))
    return a


def zeile(name, feld, klein=False):
    b = Gtk.Box(spacing=12)
    t = Gtk.Label(label=name, xalign=0, wrap=True, max_width_chars=20)
    b.pack_start(t, True, True, 0)
    b.pack_end(feld, klein, klein, 0)
    if not isinstance(feld, Gtk.Box):
        t.set_mnemonic_widget(feld)
        feld.get_accessible().set_name(name)
    return b


class Rueckseite(Gtk.Window):
    offen = {}                      # Kachel -> Fenster

    def __init__(self, app, wirt, k):
        if k in Rueckseite.offen:
            Rueckseite.offen[k].present_with_time(Gdk.CURRENT_TIME)
            return
        super().__init__(type=Gtk.WindowType.TOPLEVEL, title=k.w.name, decorated=False, resizable=False, skip_taskbar_hint=True,
                         skip_pager_hint=True, type_hint=Gdk.WindowTypeHint.DIALOG, app_paintable=True)
        Rueckseite.offen[k] = self
        app.add_window(self)
        app.hold()
        self.app, self.wirt, self.k, self.w = app, wirt, k, k.w
        self.set_keep_above(True)
        self.effekte = durchsichtig(self)
        self.breit, self.uhr, self.zeilen, self.zu = 0.0, 0, [], False
        kasten = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        kasten.get_style_context().add_class("rueckseite")
        if not self.effekte:
            kasten.get_style_context().add_class("eckig")
        kopf = Gtk.Box(spacing=10)
        kopf.get_style_context().add_class("rueckkopf")
        kopf.pack_start(marke(k.w.symbol, k.w.farbe), False, False, 0)
        kopf.pack_start(Gtk.Label(label=k.w.name, xalign=0), True, True, 0)
        kasten.pack_start(kopf, False, False, 0)
        self.liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.liste.get_style_context().add_class("rueckliste")
        for o in self.w.optionen:
            z = getattr(self, "_" + o.art)(o)
            self.liste.pack_start(z, False, False, 0)
            self.zeilen.append((o, z))
        kasten.pack_start(self.liste, True, True, 0)
        fuss = Gtk.Box(spacing=8)
        fuss.get_style_context().add_class("rueckfuss")
        if len(self.w.groessen) > 1:
            gr = Gtk.Box()
            gr.get_style_context().add_class("linked")
            erst = None
            for g in self.w.groessen:
                r = Gtk.RadioButton.new_with_label_from_widget(erst, g.upper())
                r.set_mode(False)
                erst = erst or r
                r.set_active(g == k.teil["groesse"])
                r.set_tooltip_text(GROESSEN_NAMEN[g])
                r.connect("toggled", lambda r, g=g: r.get_active() and self._groesse(g))
                gr.pack_start(r, False, False, 0)
            fuss.pack_start(gr, False, False, 0)
        fertig = Gtk.Button(label=_("Fertig"))
        fertig.get_style_context().add_class("suggested-action")
        fertig.connect("clicked", lambda _b: self.schliessen())
        fuss.pack_end(fertig, False, False, 0)
        kasten.pack_end(fuss, False, False, 0)
        self.add(kasten)
        kasten.show_all()
        self._nur()
        self.connect("key-press-event", self._taste)
        self.connect("delete-event", lambda *_a: self.schliessen() or True)
        self.connect("destroy", self._weg)
        self.connect("size-allocate", self._platz)
        fertig.grab_focus()
        k.umdrehen(True, self._zeigen)

    # ---- auf und zu
    def _zeigen(self):
        if self.zu:
            return
        self.show()
        self.present_with_time(Gdk.CURRENT_TIME)

        def schritt(t):
            self.breit = t
            self.queue_draw()
        animieren(self, .18, schritt)

    def _platz(self, _w, a):
        """über die Kachel, aber ganz am Bildschirm"""
        k, g = self.k, self.k.schirm.get_geometry()
        b, h = k.masse()
        rx, ry, rb, rh = self.wirt.rahmen(k.schirm)
        x = max(rx, min(k.ix + (b - a.width) // 2, rx + rb - a.width))
        y = max(ry, min(k.iy + (h - a.height) // 2, ry + rh - a.height))
        self.move(g.x + x, g.y + y)

    def do_draw(self, cr):
        if self.effekte:
            cr.set_operator(cairo.Operator.SOURCE)
            cr.set_source_rgba(0, 0, 0, 0)
            cr.paint()
            cr.set_operator(cairo.Operator.OVER)
        b = self.get_allocated_width()
        if self.breit < 1:
            cr.translate(b / 2 * (1 - self.breit), 0)
            cr.scale(max(.001, self.breit), 1)
        self.propagate_draw(self.get_child(), cr)
        return True

    def schliessen(self):
        if self.zu:
            return
        self.zu = True
        if self.uhr:
            GLib.source_remove(self.uhr)
            self._anwenden()

        def schritt(t):
            self.breit = 1 - t
            self.queue_draw()
        animieren(self, .15, schritt, self.destroy)

    def _weg(self, *_a):
        Rueckseite.offen.pop(self.k, None)
        if self.k in self.wirt.kacheln:
            self.k.umbauen()
            self.k.umdrehen(False)
        self.app.release()

    def _taste(self, _w, e):
        if e.keyval == Gdk.KEY_Escape:
            self.schliessen()
            return True
        return False

    # ---- Werte
    def setzen(self, schluessel, wert, bald=False):
        self.w.setze(schluessel, wert)
        if self.uhr:
            GLib.source_remove(self.uhr)
            self.uhr = 0
        if bald:
            self.uhr = GLib.timeout_add(500, self._anwenden)
        else:
            self._anwenden()
        self._nur()

    def _anwenden(self):
        self.uhr = 0
        self.w.neu_einrichten()
        return False

    def _groesse(self, g):
        self.wirt.groesse(self.k, g)
        self.k.form = (0.0, 1.0, 1.0)
        self._platz(self, self.get_allocation())

    def _nur(self):
        for o, z in self.zeilen:
            n = o.mehr.get("nur")
            z.set_visible(not n or self.w.o(n[0]) == n[1])

    # ---- Felder
    def _wahl(self, o):
        c = Gtk.ComboBoxText()
        werte = [w for w, _n in o.mehr["auswahl"]]
        for _w, n in o.mehr["auswahl"]:
            c.append_text(n)
        jetzt = self.w.o(o.schluessel)
        c.set_active(werte.index(jetzt) if jetzt in werte else 0)
        c.connect("changed", lambda c: self.setzen(o.schluessel, werte[c.get_active()]))
        return zeile(o.name, c)

    def _schalter(self, o):
        s = Gtk.Switch(active=bool(self.w.o(o.schluessel)), valign=Gtk.Align.CENTER)
        s.connect("notify::active", lambda s, _p: self.setzen(o.schluessel, s.get_active()))
        return zeile(o.name, s)

    def _text(self, o):
        e = Gtk.Entry(text=str(self.w.o(o.schluessel) or ""), width_chars=16, max_length=400, activates_default=True)
        e.connect("changed", lambda e: self.setzen(o.schluessel, e.get_text(), bald=True))
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        t = Gtk.Label(label=o.name, xalign=0)
        t.set_mnemonic_widget(e)
        b.pack_start(t, False, False, 0)
        b.pack_start(e, False, False, 0)
        return b

    def _zahl(self, o):
        s = Gtk.SpinButton.new_with_range(o.mehr["von"], o.mehr["bis"], o.mehr.get("schritt", 1))
        s.set_value(self.w.o(o.schluessel))
        s.connect("value-changed", lambda s: self.setzen(o.schluessel, s.get_value_as_int(), bald=True))
        return zeile(o.name, s)

    def _farbe(self, o):
        b = Gtk.Box(spacing=5)
        for n, f in AUSWAHLFARBEN:
            k = Gtk.Button(tooltip_text=FARBNAMEN.get(n, n))
            k.get_style_context().add_class("farbpunkt")
            a = Gtk.DrawingArea()
            a.set_size_request(20, 20)

            def malen(_a, cr, n=n, f=f):
                m = Maler(cr, 20, 20, Farben(False))
                m.kreis(10, 10, 9, f)
                if self.w.o(o.schluessel) == n:
                    m.kreis(10, 10, 3.6, "#ffffff")
            a.connect("draw", malen)
            k.add(a)
            k.connect("clicked", lambda _b, n=n: (self.setzen(o.schluessel, n), b.queue_draw()))
            b.pack_start(k, False, False, 0)
        aussen = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        aussen.pack_start(Gtk.Label(label=o.name, xalign=0), False, False, 0)
        aussen.pack_start(b, False, False, 0)
        return aussen

    def _datum(self, o):
        try:
            d = date.fromisoformat(self.w.o(o.schluessel) or "")
        except ValueError:
            d = None
        knopf = Gtk.MenuButton(label="%s %d" % (datum_kurz(d), d.year) if d else _("Auswählen …"))
        kal = Gtk.Calendar()
        if d:
            kal.select_month(d.month - 1, d.year)
            kal.select_day(d.day)
        pop = Gtk.Popover()
        pop.add(kal)
        kal.show()
        knopf.set_popover(pop)

        def gewaehlt(_k):
            j, m, t = kal.get_date()
            n = date(j, m + 1, t)
            knopf.set_label("%s %d" % (datum_kurz(n), n.year))
            self.setzen(o.schluessel, n.isoformat())
        kal.connect("day-selected", gewaehlt)
        kal.connect("day-selected-double-click", lambda _k: pop.popdown())
        return zeile(o.name, knopf)

    def _ordner(self, o):
        f = Gtk.FileChooserButton(title=o.name, action=Gtk.FileChooserAction.SELECT_FOLDER)
        p = self.w.o(o.schluessel)
        if p and os.path.isdir(p):
            f.set_filename(p)
        f.connect("file-set", lambda f: f.get_filename() and self.setzen(o.schluessel, f.get_filename()))
        f.set_size_request(150, -1)
        return zeile(o.name, f)

    # ---- Orte
    def _suche(self, hinweis, gewaehlt):
        """Suchfeld für Städte mit Trefferliste darunter"""
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        e = Gtk.SearchEntry(placeholder_text=hinweis)
        l = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        l.get_style_context().add_class("treffer")
        l.set_no_show_all(True)
        stand = {"nr": 0}

        def zeigen(orte):
            for k in l.get_children():
                k.destroy()
            for ort in orte[:5]:
                k = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
                t = Gtk.Label(xalign=0, ellipsize=3)
                t.set_markup("%s  <small>%s</small>" % (GLib.markup_escape_text(ort["name"]), GLib.markup_escape_text(ort["region"])))
                k.add(t)
                k.show_all()

                def nehmen(_k, ort=ort):
                    e.set_text("")
                    zeigen([])
                    gewaehlt({n: ort[n] for n in ("name", "breite", "laenge", "zone")})
                k.connect("clicked", nehmen)
                l.pack_start(k, False, False, 0)
            if not orte and len(e.get_text().strip()) > 1:
                t = Gtk.Label(label=_("Nichts gefunden"), xalign=0)
                t.get_style_context().add_class("dim-label")
                t.show()
                l.pack_start(t, False, False, 0)
            l.set_visible(bool(l.get_children()))
            self.resize(1, 1)

        def suchen(_e):
            stand["nr"] += 1
            nr, t = stand["nr"], e.get_text().strip()
            if len(t) < 2:
                return zeigen([])
            ort_suchen(t, lambda orte: nr == stand["nr"] and not self.zu and zeigen(orte if orte is not None else zonen_suchen(t)))
        e.connect("search-changed", suchen)
        b.pack_start(e, False, False, 0)
        b.pack_start(l, False, False, 0)
        return b

    def _ort(self, o):
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        kopf = Gtk.Box(spacing=8)
        jetzt = Gtk.Label(xalign=1, ellipsize=3)
        jetzt.get_style_context().add_class("dim-label")
        weg = Gtk.Button.new_from_icon_name("edit-clear-symbolic", Gtk.IconSize.BUTTON)
        weg.set_relief(Gtk.ReliefStyle.NONE)
        weg.set_tooltip_text(o.mehr.get("leer", ""))
        weg.set_no_show_all(True)

        def zeigen():
            v = self.w.o(o.schluessel)
            jetzt.set_text(v["name"] if isinstance(v, dict) else o.mehr.get("leer", ""))
            weg.set_visible(isinstance(v, dict))
            weg.get_child().show()

        def nehmen(v):
            self.setzen(o.schluessel, v)
            zeigen()
        weg.connect("clicked", lambda _b: nehmen(None))
        kopf.pack_start(Gtk.Label(label=o.name, xalign=0), False, False, 0)
        kopf.pack_end(weg, False, False, 0)
        kopf.pack_end(jetzt, True, True, 0)
        b.pack_start(kopf, False, False, 0)
        b.pack_start(self._suche(_("Stadt suchen"), nehmen), False, False, 0)
        zeigen()
        return b

    def _reihe(self, name, icon, weg):
        """Eintrag einer Liste mit × dahinter"""
        z = Gtk.Box(spacing=8)
        if icon:
            z.pack_start(icon, False, False, 0)
        z.pack_start(Gtk.Label(label=name, xalign=0, ellipsize=3), True, True, 0)
        x = Gtk.Button.new_from_icon_name("window-close-symbolic", Gtk.IconSize.MENU)
        x.set_relief(Gtk.ReliefStyle.NONE)
        x.set_tooltip_text(_("Entfernen"))
        x.connect("clicked", lambda _b: weg())
        z.pack_end(x, False, False, 0)
        return z

    def _liste(self, o, eintraege, feld):
        """Liste mit Einträgen und einem Suchfeld zum Dazugeben; eintraege() -> [(Name, Bild, weg)]"""
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        b.pack_start(Gtk.Label(label=o.name, xalign=0), False, False, 0)
        l = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        l.get_style_context().add_class("kleinliste")
        b.pack_start(l, False, False, 0)

        def neu():
            for k in l.get_children():
                k.destroy()
            for name, icon, weg in eintraege():
                l.pack_start(self._reihe(name, icon, weg), False, False, 0)
            l.show_all()
            self.resize(1, 1)
        b.pack_start(feld, False, False, 0)
        neu()
        return b, neu

    def _orte(self, o):
        def liste():
            return [dict(x) for x in self.w.o(o.schluessel) if isinstance(x, dict)]

        def weg(i):
            l = liste()
            del l[i]
            self.setzen(o.schluessel, l)
            nach[0]()

        def dazu(v):
            if v["zone"]:
                self.setzen(o.schluessel, (liste() + [v])[-o.mehr.get("hoechstens", 6):])
            nach[0]()
        nach = [None]
        b, nach[0] = self._liste(o, lambda: [(x["name"], None, lambda i=i: weg(i)) for i, x in enumerate(liste())],
                                 self._suche(_("Stadt dazugeben"), dazu))
        return b

    def _programme(self, o):
        def liste():
            return [k for k in self.w.o(o.schluessel) or [] if app_info(k)]

        def setzen(l):
            self.setzen(o.schluessel, l)
            nach[0]()
        feld = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        e = Gtk.SearchEntry(placeholder_text=_("Programm dazugeben"))
        treffer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        treffer.get_style_context().add_class("treffer")
        feld.pack_start(e, False, False, 0)
        feld.pack_start(treffer, False, False, 0)

        def suchen(_e):
            for k in treffer.get_children():
                k.destroy()
            t = e.get_text().strip().lower()
            if t:
                da = set(liste())
                alle = [a for a in Gio.AppInfo.get_all() if a.should_show() and a.get_id() not in da and t in a.get_display_name().lower()]
                for a in sorted(alle, key=lambda a: (not a.get_display_name().lower().startswith(t), a.get_display_name().lower()))[:5]:
                    k = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
                    z = Gtk.Box(spacing=8)
                    z.pack_start(Gtk.Image.new_from_gicon(a.get_icon(), Gtk.IconSize.MENU), False, False, 0)
                    z.pack_start(Gtk.Label(label=a.get_display_name(), xalign=0, ellipsize=3), True, True, 0)
                    k.add(z)
                    k.connect("clicked", lambda _k, a=a: (e.set_text(""), setzen(liste() + [a.get_id()])))
                    treffer.pack_start(k, False, False, 0)
            treffer.show_all()
            self.resize(1, 1)
        e.connect("search-changed", suchen)

        def eintraege():
            aus = []
            for i, k in enumerate(liste()):
                a = app_info(k)
                bild = Gtk.Image.new_from_gicon(a.get_icon(), Gtk.IconSize.MENU) if a.get_icon() else None
                aus.append((a.get_display_name(), bild, lambda i=i: setzen([x for j, x in enumerate(liste()) if j != i])))
            return aus
        nach = [None]
        b, nach[0] = self._liste(o, eintraege, feld)
        roll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True, max_content_height=380)
        roll.add(b)
        return roll
