"""Bausteine für Editor und Einstellungen: Datum, Uhrzeit, Auswahlmenüs, Wiederholung, Erinnerung, Gäste, Farbe."""
import datetime as dt
import re

from gi.repository import Gdk, GLib, GObject, Gtk

from . import malen
from .ical import lokal, zone
from .jahr import MiniMonat
from .liste import Strich, etikett
from .regel import Regel, vorschlaege, wievielter
from .text import MONATE, TAGE, TG, ZWOELF, _, anz, dauer, tag_mittel, uhr


def ans_ende(feld):
    """Schreibmarke hinter den Text, ohne ihn auszuwählen (die Blase wählt beim Öffnen alles aus)"""
    feld.grab_focus_without_selecting()
    feld.set_position(-1)
    return False


def knopf(text=None, symbol=None, tipp=None, klasse=None, tun=None):
    b = Gtk.Button()
    if symbol and text:
        box = Gtk.Box(spacing=6)
        box.pack_start(Gtk.Image.new_from_icon_name(symbol, Gtk.IconSize.MENU), False, False, 0)
        box.pack_start(Gtk.Label(label=text), False, False, 0)
        b.add(box)
    elif symbol:
        b.add(Gtk.Image.new_from_icon_name(symbol, Gtk.IconSize.MENU))
    else:
        b.set_label(text or "")
    if tipp:
        b.set_tooltip_text(tipp)
        b.get_accessible().set_name(tipp)
    for k in (klasse or "").split():
        b.get_style_context().add_class(k)
    if tun:
        b.connect("clicked", lambda *_a: tun())
    return b


def menue_zeigen(menu, widget, ev=None):
    menu.show_all()
    menu.attach_to_widget(widget)
    menu.connect("selection-done", lambda m: GLib.idle_add(lambda: m.destroy() and False))
    if ev is not None:
        menu.popup_at_pointer(ev)
    else:
        menu.popup_at_widget(widget, Gdk.Gravity.SOUTH_WEST, Gdk.Gravity.NORTH_WEST, None)


def eintrag(text, tun=None, an=None, farbe=None, aktiv=True, unter=None):
    """Menüzeile, an=True mit Haken, farbe mit Punkt"""
    if farbe is not None:
        i = Gtk.CheckMenuItem() if an is not None else Gtk.MenuItem()
        box = Gtk.Box(spacing=8)
        box.pack_start(Strich(farbe, True), False, False, 0)
        box.pack_start(Gtk.Label(label=text, xalign=0), True, True, 0)
        i.add(box)
    elif an is not None:
        i = Gtk.CheckMenuItem(label=text)
    else:
        i = Gtk.MenuItem(label=text)
    if an is not None:
        i.set_active(an)
    i.set_sensitive(aktiv)
    if unter is not None:
        i.set_submenu(unter)
    if tun:
        i.connect("activate", lambda *_a: tun())
    return i


class Menuknopf(Gtk.Button):
    """Zeigt die Auswahl und öffnet ein Menü. liste() -> [(Wert, Text, Farbe|None) | None | Überschrift]"""
    __gsignals__ = {"gewaehlt": (GObject.SignalFlags.RUN_FIRST, None, (object,))}

    def __init__(self, liste, wert=None, *, zeigen=None, nur_punkt=False):
        super().__init__()
        self.liste, self.wert, self.zeigen, self.nur_punkt = liste, wert, zeigen, nur_punkt
        self.get_style_context().add_class("wahl")
        self.box = Gtk.Box(spacing=6)
        self.punkt = Gtk.Box()
        self.schrift = etikett("")
        self.box.pack_start(self.punkt, False, False, 0)
        if not nur_punkt:
            self.box.pack_start(self.schrift, True, True, 0)
        self.box.pack_end(Gtk.Image.new_from_icon_name("pan-down-symbolic", Gtk.IconSize.MENU), False, False, 0)
        self.add(self.box)
        self.connect("clicked", self._auf)
        self.setzen(wert)

    def _alle(self):
        return [x for x in self.liste() if isinstance(x, tuple)]

    def setzen(self, wert):
        self.wert = wert
        t = next((x for x in self._alle() if x[0] == wert), None)
        text = self.zeigen(wert) if self.zeigen else (t[1] if t else "–")
        self.schrift.set_text(text)
        self.get_accessible().set_name(text)
        if self.nur_punkt:
            self.set_tooltip_text(text)
        for k in self.punkt.get_children():
            self.punkt.remove(k)
        if t and len(t) > 2 and t[2]:
            self.punkt.add(Strich(t[2], True))
        self.punkt.show_all()

    def _auf(self, *_a):
        m = Gtk.Menu()
        for x in self.liste():
            if x is None:
                m.append(Gtk.SeparatorMenuItem())
            elif isinstance(x, str):
                k = Gtk.MenuItem(label=x)
                k.set_sensitive(False)
                m.append(k)
            else:
                m.append(eintrag(x[1], lambda w=x[0]: self._nimm(w), x[0] == self.wert, x[2] if len(x) > 2 else None))
        menue_zeigen(m, self)

    def _nimm(self, w):
        self.setzen(w)
        self.emit("gewaehlt", w)


class Datum(Gtk.Button):
    """Datum; Klick öffnet den kleinen Monat, Pfeiltasten ändern den Tag"""
    __gsignals__ = {"geaendert": (GObject.SignalFlags.RUN_FIRST, None, ())}

    def __init__(self, h, tag, leer=None):
        super().__init__()
        self.h, self.tag, self.leer = h, tag, leer
        self.get_style_context().add_class("feld")
        self.schrift = etikett("")
        self.add(self.schrift)
        self.pop = None
        self.connect("clicked", self._auf)
        self.connect("key-press-event", self._taste)
        self.setzen(tag)

    def setzen(self, tag):
        self.tag = tag
        self.schrift.set_text(tag_mittel(tag, True) if tag else self.leer or "")

    def _nimm(self, tag, _doppelt=False):
        self.setzen(tag)
        self.emit("geaendert")
        if self.pop:
            self.pop.popdown()

    def _auf(self, *_a):
        self.pop = Gtk.Popover(relative_to=self, position=Gtk.PositionType.BOTTOM)
        self.pop.get_style_context().add_class("kalender")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, margin=8)
        m = MiniMonat(lambda: self.h.thema, self.h.einst, self._nimm, feiertag=self.h.feiertag)
        m.set_size_request(230, -1)
        m.setzen(self.tag or dt.date.today())
        box.pack_start(m, False, False, 0)
        reihe = Gtk.Box(spacing=5, homogeneous=True)
        heute = dt.date.today()
        for text, d in ((_("Heute"), heute), (_("Morgen"), heute + dt.timedelta(days=1)),
                        (_("Montag"), heute + dt.timedelta(days=7 - heute.weekday()))):
            reihe.pack_start(knopf(text, klasse="klein-knopf", tun=lambda d=d: self._nimm(d)), True, True, 0)
        box.pack_start(reihe, False, False, 0)
        self.pop.add(box)
        box.show_all()
        self.pop.popup()
        m.grab_focus()

    def _taste(self, _w, ev):
        d = {Gdk.KEY_Up: 1, Gdk.KEY_Down: -1}.get(ev.keyval)
        if d and self.tag:
            self._nimm(self.tag + dt.timedelta(days=d))
            return True
        return False


def zeit_lesen(text):
    """1530, 15:30, 15.30, 3pm, 15 uhr -> (15, 30)"""
    m = re.fullmatch(r"\s*(\d{1,2})(?:\s*[:.,h ]?\s*(\d{2}))?\s*(uhr|h|am|pm|a\.m\.|p\.m\.)?\s*", text.lower())
    if not m:
        return None
    s, mi, x = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").replace(".", "")
    if x == "pm" and s < 12:
        s += 12
    if x == "am" and s == 12:
        s = 0
    return (s % 24, mi) if s < 25 and mi < 60 else None


class Uhrzeit(Gtk.Entry):
    """Uhrzeit zum Tippen; Klick zeigt Vorschläge, Pfeiltasten und Rad ändern in Viertelstunden"""
    __gsignals__ = {"geaendert": (GObject.SignalFlags.RUN_FIRST, None, ())}

    def __init__(self, zeit, ab=None):
        """ab(): Beginn als (h, m); dann stehen bei den Vorschlägen die Dauern"""
        super().__init__(width_chars=8 if ZWOELF[0] else 5, max_width_chars=8 if ZWOELF[0] else 5, xalign=0.5)
        self.zeit, self.ab = zeit, ab
        self.pop = None
        self.get_style_context().add_class("feld")
        self.connect("activate", lambda *_a: self._lesen())
        self.connect("focus-out-event", lambda *_a: (self._lesen(), self._zu()) and False)
        self.connect("button-release-event", lambda *_a: (self.select_region(0, -1), self._auf()) and False)
        self.connect("key-press-event", self._taste)
        self.connect("scroll-event", self._rad)
        self.add_events(Gdk.EventMask.SCROLL_MASK)
        self.setzen(zeit)

    def setzen(self, zeit):
        self.zeit = zeit
        self.set_text(uhr(dt.time(*zeit)))

    def _nimm(self, zeit):
        self.setzen(zeit)
        self.emit("geaendert")

    def _lesen(self):
        z = zeit_lesen(self.get_text())
        if z and z != self.zeit:
            self._nimm(z)
        else:
            self.setzen(self.zeit)

    def _schritt(self, r):
        m = (self.zeit[0] * 60 + self.zeit[1]) // 15 * 15 + 15 * r
        if r < 0 and (self.zeit[1] % 15):
            m += 15
        self._nimm((m // 60 % 24, m % 60))

    def _taste(self, _w, ev):
        if ev.keyval in (Gdk.KEY_Up, Gdk.KEY_Down):
            self._lesen()
            self._schritt(1 if ev.keyval == Gdk.KEY_Up else -1)
            return True
        self._zu()
        return False

    def _rad(self, _w, ev):
        # erst nach einem Klick ins Feld: Rollen darf Werte nicht nebenbei verstellen
        if self.has_focus() and ev.direction in (Gdk.ScrollDirection.UP, Gdk.ScrollDirection.DOWN):
            self._schritt(1 if ev.direction == Gdk.ScrollDirection.UP else -1)
            return True
        return False

    def _zu(self):
        if self.pop:
            self.pop.popdown()
            self.pop = None

    def _auf(self):
        if self.pop:
            return
        self.pop = Gtk.Popover(relative_to=self, position=Gtk.PositionType.BOTTOM, modal=False)
        rolle = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        rolle.set_size_request(150 if self.ab else 96, 190)
        li = Gtk.ListBox(activate_on_single_click=True)
        li.get_style_context().add_class("zeiten")
        a = self.ab() if self.ab else None
        start = a[0] * 60 + a[1] if a else 0
        jetzt = self.zeit[0] * 60 + self.zeit[1]
        ziel = None
        for i in range(96):
            m = (start + i * 15) % 1440 if a else i * 15
            if a and i == 0:
                continue
            text = uhr(dt.time(m // 60, m % 60))
            z = Gtk.ListBoxRow()
            z.zeit = (m // 60, m % 60)
            box = Gtk.Box(spacing=6)
            box.pack_start(etikett(text), False, False, 0)
            if a:
                box.pack_start(etikett(dauer(i * 15), "klein"), False, False, 0)
            z.add(box)
            li.add(z)
            if m <= jetzt < m + 15:
                ziel = z
        li.connect("row-activated", lambda _l, z: (self._zu(), self._nimm(z.zeit)))
        rolle.add(li)
        rolle.show_all()
        self.pop.add(rolle)
        self.pop.connect("closed", lambda *_a: setattr(self, "pop", None))
        self.pop.popup()

        def hin():
            if ziel and ziel.get_mapped():
                li.select_row(ziel)
                rolle.get_vadjustment().set_value(ziel.get_allocation().y - 70)
            return False
        GLib.timeout_add(30, hin)


# ==================================================================== Kalender, Farbe
def kalender_liste(daten, art="Calendar"):
    """Auswahl für Menuknopf: schreibbare Kalender, nach Konto"""
    aus, konto = [], None
    ks = sorted(daten.schreibbare(art), key=lambda k: (k.konto_art == "local", k.konto.casefold(), k.name.casefold()))
    mehrere = len({k.konto for k in ks}) > 1
    for k in ks:
        if mehrere and k.konto != konto:
            konto = k.konto
            aus.append(konto)
        aus.append((k.uid, k.name, k.farbe))
    return aus


class Farbwahl(Gtk.Box):
    """Farbkreise und eine eigene Farbe; leer = wie der Kalender"""
    __gsignals__ = {"gewaehlt": (GObject.SignalFlags.RUN_FIRST, None, (str,))}

    def __init__(self, farbe, leer=True, breit=6):
        super().__init__()
        self.farbe = farbe or ""
        g = Gtk.Grid(row_spacing=3, column_spacing=3)
        liste = ([""] if leer else []) + list(malen.FARBEN)
        if self.farbe and self.farbe not in liste:
            liste.append(self.farbe)
        self.knoepfe = {}
        for i, f in enumerate(liste):
            b = Gtk.Button()
            b.get_style_context().add_class("kreis")
            z = Gtk.DrawingArea()
            z.set_size_request(22, 22)
            z.connect("draw", self._malen, f)
            b.add(z)
            b.set_tooltip_text(_("Wie der Kalender") if not f else f)
            b.connect("clicked", lambda _b, f=f: self._nimm(f))
            g.attach(b, i % breit, i // breit, 1, 1)
            self.knoepfe[f] = z
        b = knopf(symbol="color-select-symbolic", tipp=_("Eigene Farbe"), klasse="kreis", tun=self._eigene)
        g.attach(b, len(liste) % breit, len(liste) // breit, 1, 1)
        self.add(g)

    def _malen(self, _w, cr, f):
        cr.arc(11, 11, 8, 0, 6.3)
        if f:
            cr.set_source_rgb(*malen.rgb(f))
            cr.fill()
        else:
            c = self.get_style_context().get_color(Gtk.StateFlags.NORMAL)
            cr.set_source_rgba(c.red, c.green, c.blue, 0.5)
            cr.set_line_width(1.5)
            cr.stroke()
            cr.move_to(6, 16)
            cr.line_to(16, 6)
            cr.stroke()
        if f == self.farbe:
            c = self.get_style_context().get_color(Gtk.StateFlags.NORMAL)
            cr.set_source_rgba(c.red, c.green, c.blue, 0.8)
            cr.set_line_width(1.6)
            cr.arc(11, 11, 10.2, 0, 6.3)
            cr.stroke()

    def _nimm(self, f):
        self.farbe = f
        for z in self.knoepfe.values():
            z.queue_draw()
        self.emit("gewaehlt", f)

    def _eigene(self):
        d = Gtk.ColorChooserDialog(title=_("Eigene Farbe"), transient_for=self.get_toplevel(), modal=True, use_alpha=False)
        c = Gdk.RGBA()
        c.parse(self.farbe or "#007aff")
        d.set_rgba(c)

        def fertig(_d, r):
            if r == Gtk.ResponseType.OK:
                c = d.get_rgba()
                self._nimm(malen.hexa((c.red, c.green, c.blue)))
            d.destroy()
        d.connect("response", fertig)
        d.show_all()


# ==================================================================== Wiederholung
class Wiederholung(Gtk.Box):
    """Menü mit den häufigen Regeln; „Eigene …“ klappt die Einzelheiten auf"""
    __gsignals__ = {"geaendert": (GObject.SignalFlags.RUN_FIRST, None, ())}

    def __init__(self, h, regel, tag):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.h, self.regel, self.tag = h, regel, tag
        self.eigen = regel is not None and self._vorschlag(regel) is None
        self.wahl = Menuknopf(self._liste, zeigen=self._worte)
        self.wahl.set_halign(Gtk.Align.START)
        self.wahl.connect("gewaehlt", self._gewaehlt)
        self.pack_start(self.wahl, False, False, 0)
        self.mehr = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.mehr.set_no_show_all(True)
        self.pack_start(self.mehr, False, False, 0)
        self._bauen()

    def _grund(self, r):
        k = r.kopie()
        k.anzahl = k.bis = None
        return k

    def _vorschlag(self, r):
        g = self._grund(r)
        for i, (v, _t) in enumerate(vorschlaege(self.tag)):
            if v is not None and (v == g or v.freq == "WEEKLY" == g.freq and v.abstand == g.abstand and not v.tage and g.tage == [(0, self.tag.weekday())]):
                return i
        return None

    def _liste(self):
        aus = [(i, t) for i, (_v, t) in enumerate(vorschlaege(self.tag))]
        return aus[:1] + [None] + aus[1:] + [None, ("eigen", _("Eigene …"))]

    def _worte(self, _w):
        return self.regel.worte() if self.regel else _("Nie")

    def _gewaehlt(self, _w, i):
        if i == "eigen":
            self.regel = self.regel or Regel("WEEKLY", tage=[(0, self.tag.weekday())])
            if self.regel.freq == "WEEKLY" and not self.regel.tage:
                self.regel.tage = [(0, self.tag.weekday())]
            self.eigen = True
        else:
            alt = self.regel
            v = vorschlaege(self.tag)[i][0]
            self.regel = v.kopie() if v else None
            if self.regel and alt:
                self.regel.anzahl, self.regel.bis = alt.anzahl, alt.bis
            self.eigen = False
        self._bauen()
        self.emit("geaendert")

    def tag_setzen(self, tag):
        """Der Termin ist auf einen anderen Tag gerückt"""
        if tag != self.tag and self.regel:
            self.regel.verschieben(self.tag, tag)
        self.tag = tag
        self._bauen()

    def _anders(self, *_a):
        self.wahl.setzen(self._vorschlag(self.regel) if self.regel else 0)
        self.emit("geaendert")

    def _bauen(self):
        for k in self.mehr.get_children():
            self.mehr.remove(k)
        r = self.regel
        self.wahl.setzen("eigen" if self.eigen else self._vorschlag(r) if r else 0)
        if r is None:
            self.mehr.hide()
            return
        if self.eigen and r.einfach():
            reihe = Gtk.Box(spacing=6)
            reihe.pack_start(Gtk.Label(label=_("Alle")), False, False, 0)
            z = Gtk.SpinButton.new_with_range(1, 99, 1)
            z.set_value(r.abstand)
            z.set_width_chars(2)
            einheiten = [("DAILY", _("Tage")), ("WEEKLY", _("Wochen")), ("MONTHLY", _("Monate")), ("YEARLY", _("Jahre"))]
            f = Menuknopf(lambda: einheiten, r.freq)

            def abstand(w):
                r.abstand = w.get_value_as_int()
                self._anders()

            def freq(_w, n):
                neu = Regel(n, r.abstand, anzahl=r.anzahl, bis=r.bis)
                if n == "WEEKLY":
                    neu.tage = [(0, self.tag.weekday())]
                self.regel = neu
                self._bauen()
                self._anders()
            z.connect("value-changed", abstand)
            f.connect("gewaehlt", freq)
            reihe.pack_start(z, False, False, 0)
            reihe.pack_start(f, False, False, 0)
            self.mehr.pack_start(reihe, False, False, 0)
            if r.freq == "WEEKLY":
                tage = Gtk.Box(spacing=3)
                an = {w for _n, w in r.tage} or {self.tag.weekday()}
                for i in range(7):
                    w = (self.h.einst["wochenbeginn"] + i) % 7
                    b = Gtk.ToggleButton(label=TG[w])
                    b.set_active(w in an)
                    b.get_style_context().add_class("wochentag")
                    b.set_tooltip_text(TAGE[w])

                    def um(b, w=w):
                        if b.get_active():
                            an.add(w)
                        elif len(an) > 1:
                            an.discard(w)
                        else:
                            b.set_active(True)
                            return
                        r.tage = [(0, x) for x in sorted(an)]
                        self._anders()
                    b.connect("toggled", um)
                    tage.pack_start(b, False, False, 0)
                self.mehr.pack_start(tage, False, False, 0)
            elif r.freq == "MONTHLY":
                n, vom_ende = wievielter(self.tag), wievielter(self.tag, True)
                letzter = (self.tag + dt.timedelta(days=1)).day == 1
                from .regel import ordnung
                arten = [("tag", _("am %d.") % self.tag.day),
                         ("n", _("am %(n)s %(tag)s") % {"n": ordnung(n), "tag": TAGE[self.tag.weekday()]})]
                if vom_ende == -1:
                    arten.append(("l", _("am letzten %s") % TAGE[self.tag.weekday()]))
                if letzter:
                    arten.append(("ende", _("am letzten Tag")))
                jetzt = "n" if r.tage and r.tage[0][0] > 0 else "l" if r.tage else "ende" if r.monatstage == [-1] else "tag"
                w = Menuknopf(lambda: arten, jetzt)

                def wie(_w, a):
                    r.tage = [(n, self.tag.weekday())] if a == "n" else [(-1, self.tag.weekday())] if a == "l" else []
                    r.monatstage = [-1] if a == "ende" else []
                    self._anders()
                w.connect("gewaehlt", wie)
                w.set_halign(Gtk.Align.START)
                self.mehr.pack_start(w, False, False, 0)
        # ---- Ende
        reihe = Gtk.Box(spacing=6)
        reihe.pack_start(Gtk.Label(label=_("Endet")), False, False, 0)
        arten = [("nie", _("nie")), ("bis", _("am Datum")), ("mal", _("nach Anzahl"))]
        w = Menuknopf(lambda: arten, "mal" if r.anzahl else "bis" if r.bis else "nie")

        def ende(_w, a):
            r.anzahl = 10 if a == "mal" else None
            r.bis = self.tag + dt.timedelta(days=90) if a == "bis" else None
            self._bauen()
            self._anders()
        w.connect("gewaehlt", ende)
        reihe.pack_start(w, False, False, 0)
        if r.bis:
            b = r.bis
            if isinstance(b, dt.datetime):
                b = lokal(b.replace(tzinfo=dt.timezone.utc)).date()
            d = Datum(self.h, b)
            d.connect("geaendert", lambda d: (setattr(r, "bis", max(d.tag, self.tag)), self._anders()))
            reihe.pack_start(d, False, False, 0)
        elif r.anzahl:
            z = Gtk.SpinButton.new_with_range(1, 999, 1)
            z.set_value(r.anzahl)
            z.connect("value-changed", lambda z: (setattr(r, "anzahl", z.get_value_as_int()), self._anders()))
            reihe.pack_start(z, False, False, 0)
            reihe.pack_start(Gtk.Label(label=_("Mal")), False, False, 0)
        self.mehr.pack_start(reihe, False, False, 0)
        for k in self.mehr.get_children():
            k.show_all()
        self.mehr.show()


# ==================================================================== Erinnerungen
def wecker_worte(w, ganztags=False, um=9):
    art, n = w[0], w[1]
    if art == "zeit":
        n = lokal(n)
        return "%s, %s" % (tag_mittel(n.date()), uhr(n))
    if ganztags:
        t, rest = divmod(n, 1440)           # -540 = 9 Uhr am selben Tag
        zeit = (1440 - rest) % 1440
        t = t + (1 if rest else 0)
        s = uhr(dt.time(zeit // 60, zeit % 60))
        return _("Am selben Tag um %s") % s if t <= 0 else _("Am Tag davor um %s") % s if t == 1 else _("%(n)d Tage davor um %(zeit)s") % {"n": t, "zeit": s}
    if n == 0:
        return _("Zu Beginn")
    return (_("%s vorher") if n > 0 else _("%s danach")) % dauer(abs(n)) + ("" if art == "vor" else " " + _("(vor dem Ende)"))


class Erinnerungen(Gtk.Box):
    __gsignals__ = {"geaendert": (GObject.SignalFlags.RUN_FIRST, None, ())}

    def __init__(self, h, liste, ganztags):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.h, self.liste, self.ganztags = h, list(liste), ganztags
        self._bauen()

    def ganztags_setzen(self, ja):
        if ja != self.ganztags:
            self.ganztags = ja
            from .fenster import vorgabe_wecker
            self.liste = [w for w in self.liste if w[0] == "zeit"] + (vorgabe_wecker(self.h.einst, ja) if any(w[0] != "zeit" for w in self.liste) else [])
            self._bauen()

    def _stufen(self):
        if self.ganztags:
            um = self.h.einst["ganztags_um"] * 60
            return [-um, 1440 - um, 2 * 1440 - um, 7 * 1440 - um]
        return [0, 5, 10, 15, 30, 60, 120, 1440, 2880, 10080]

    def _bauen(self):
        for k in self.get_children():
            self.remove(k)
        for i, w in enumerate(self.liste or [None]):
            reihe = Gtk.Box(spacing=4)
            m = Menuknopf(lambda w=w: self._menue(w), w[1] if w and w[0] == "vor" else None if w is None else "da",
                          zeigen=lambda _x, w=w: wecker_worte(w, self.ganztags) if w else _("Keine"))
            m.connect("gewaehlt", self._gewaehlt, i)
            reihe.pack_start(m, False, False, 0)
            if w and i == len(self.liste) - 1 and len(self.liste) < 5:
                reihe.pack_start(knopf(symbol="list-add-symbolic", tipp=_("Weitere Erinnerung"), klasse="flach", tun=self._weitere), False, False, 0)
            self.pack_start(reihe, False, False, 0)
        self.show_all()

    def _menue(self, w):
        stufen = self._stufen()
        if w and w[0] == "vor" and w[1] not in stufen:
            stufen = sorted(stufen + [w[1]])
        aus = [(None, _("Keine")), None] + [(n, wecker_worte(("vor", n), self.ganztags)) for n in stufen]
        if w and w[0] != "vor":
            aus.append(("da", wecker_worte(w, self.ganztags)))
        return aus + [None, ("eigen", _("Eigene …"))]

    def _gewaehlt(self, _w, wert, i):
        if wert == "da":
            return
        if wert == "eigen":
            self._eigene(i)
            return
        if wert is None:
            if i < len(self.liste):
                del self.liste[i]
        elif i < len(self.liste):
            self.liste[i] = ("vor", wert, None)
        else:
            self.liste.append(("vor", wert, None))
        self._bauen()
        self.emit("geaendert")

    def _weitere(self):
        da = {w[1] for w in self.liste}
        self.liste.append(("vor", next((n for n in ((0, 60, 1440, 10) if not self.ganztags else self._stufen()) if n not in da), 30), None))
        self._bauen()
        self.emit("geaendert")

    def _eigene(self, i):
        pop = Gtk.Popover(relative_to=self.get_children()[min(i, len(self.get_children()) - 1)])
        box = Gtk.Box(spacing=6, margin=10)
        z = Gtk.SpinButton.new_with_range(1, 999, 1)
        z.set_value(45 if not self.ganztags else 3)
        e = Menuknopf(lambda: [(1, _("Minuten")), (60, _("Stunden")), (1440, _("Tage"))] if not self.ganztags else [(1440, _("Tage"))],
                      1 if not self.ganztags else 1440)

        def nimm():
            n = z.get_value_as_int() * e.wert - (self.h.einst["ganztags_um"] * 60 if self.ganztags else 0)
            pop.popdown()
            self._gewaehlt(None, n, i)
        z.connect("activate", lambda *_a: nimm())
        for w in (z, e, Gtk.Label(label=_("vorher")), knopf(_("Fertig"), klasse="suggested-action", tun=nimm)):
            box.pack_start(w, False, False, 0)
        pop.add(box)
        box.show_all()
        pop.popup()
        z.grab_focus()
        self._bauen_spaeter = pop


# ==================================================================== Gäste
ZEICHEN = {"ACCEPTED": ("object-select-symbolic", "gruen"), "DECLINED": ("window-close-symbolic", "rot"),
           "TENTATIVE": ("dialog-question-symbolic", "gelb")}


def antwort_wort(a):
    return {"ACCEPTED": _("zugesagt"), "DECLINED": _("abgesagt"), "TENTATIVE": _("vielleicht")}.get(a, _("noch offen"))


def gast_zeile(g, weg=None, organisator=False):
    reihe = Gtk.Box(spacing=7)
    symbol, klasse = ZEICHEN.get(g[2], ("mail-unread-symbolic", "leise"))
    bild = Gtk.Image.new_from_icon_name(symbol, Gtk.IconSize.MENU)
    bild.get_style_context().add_class(klasse)
    bild.set_tooltip_text(antwort_wort(g[2]))
    reihe.pack_start(bild, False, False, 0)
    name = etikett(g[0] or g[1])
    name.set_tooltip_text("%s\n%s, %s" % (g[0], g[1], antwort_wort(g[2])))
    reihe.pack_start(name, False, True, 0)
    if organisator:
        reihe.pack_start(etikett(_("lädt ein"), "klein"), False, False, 0)
    if weg:
        reihe.pack_end(knopf(symbol="window-close-symbolic", tipp=_("Entfernen"), klasse="flach", tun=weg), False, False, 0)
    return reihe


MAIL = re.compile(r"[^\s@<>\",;]+@[^\s@<>\",;]+\.[^\s@<>\",;]+")


class Gaeste(Gtk.Box):
    """Eingeladene; Vorschläge kommen aus den Kontakten"""
    __gsignals__ = {"geaendert": (GObject.SignalFlags.RUN_FIRST, None, ())}

    def __init__(self, h, liste):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        self.h, self.liste = h, [list(g) for g in liste]
        self.reihen = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        self.eingabe = Gtk.Entry(placeholder_text=_("Name oder E-Mail-Adresse"))
        self.eingabe.get_style_context().add_class("still")
        self.eingabe.connect("activate", lambda *_a: self._dazu())
        self.eingabe.connect("focus-out-event", lambda *_a: self._dazu(True) and False)
        modell = Gtk.ListStore(str, str, str)
        v = Gtk.EntryCompletion(model=modell, minimum_key_length=2, popup_completion=True)
        v.set_text_column(0)
        v.set_match_func(lambda _v, wort, it: wort in modell[it][0].casefold())
        v.connect("match-selected", self._vorschlag)
        self.eingabe.set_completion(v)
        self.pack_start(self.reihen, False, False, 0)
        self.pack_start(self.eingabe, False, False, 0)
        self._bauen()

        def kontakte(liste):
            for name, mail in liste:
                modell.append(["%s <%s>" % (name, mail) if name else mail, name, mail])
        h.kontakte(kontakte)

    def _vorschlag(self, _v, m, it):
        self._setzen(m[it][1], m[it][2])
        self.eingabe.set_text("")
        return True

    def _setzen(self, name, mail):
        if mail.lower() not in [g[1].lower() for g in self.liste]:
            self.liste.append([name or mail, mail, "NEEDS-ACTION", "INDIVIDUAL", "REQ-PARTICIPANT"])
            self._bauen()
            self.emit("geaendert")

    def _dazu(self, still=False):
        t = self.eingabe.get_text()
        treffer = list(MAIL.finditer(t))
        for m in treffer:
            davor = t[:m.start()].split(",")[-1].split(";")[-1].split(">")[-1]
            self._setzen(davor.strip(' <"') or m.group(0), m.group(0))
        if treffer:
            self.eingabe.set_text("")
        elif t.strip() and not still:
            self.eingabe.get_style_context().add_class("error")
            GLib.timeout_add(900, lambda: self.eingabe.get_style_context().remove_class("error") or False)
        return False

    def _bauen(self):
        for k in self.reihen.get_children():
            self.reihen.remove(k)
        for g in self.liste:
            def weg(g=g):
                self.liste.remove(g)
                self._bauen()
                self.emit("geaendert")
            self.reihen.pack_start(gast_zeile(g, weg), False, False, 0)
        self.reihen.show_all()


# ==================================================================== Zeitzone
_STAEDTE = []


def staedte():
    """[(Zone, „Wien (Europa)“)]"""
    if not _STAEDTE:
        import zoneinfo
        for z in zoneinfo.available_timezones():
            if "/" in z and not z.startswith(("Etc/", "SystemV/", "US/", "posix", "right", "Brazil/", "Canada/", "Chile/", "Mexico/")):
                _STAEDTE.append((z, z.split("/")[-1].replace("_", " ")))
        _STAEDTE.sort(key=lambda x: x[1].casefold())
    return _STAEDTE


def zonen_name(z):
    n = {"Europe/Vienna": _("Wien"), "Europe/Zurich": _("Zürich"), "Europe/Rome": _("Rom"), "Europe/Prague": _("Prag"),
         "Europe/Warsaw": _("Warschau"), "Europe/Moscow": _("Moskau"), "Asia/Tokyo": _("Tokio"), "UTC": "UTC"}
    stadt = n.get(z) or (z or "").split("/")[-1].replace("_", " ")
    zi = zone(z)
    if zi is None:
        return stadt
    v = int(dt.datetime.now(zi).utcoffset().total_seconds() // 60)
    return "%s (UTC%+d%s)" % (stadt, int(v / 60), ":%02d" % (abs(v) % 60) if v % 60 else "")


class Zonenfeld(Gtk.Entry):
    """Zeitzone suchen: Stadt tippen, Vorschlag nehmen"""
    __gsignals__ = {"gewaehlt": (GObject.SignalFlags.RUN_FIRST, None, (str,))}

    def __init__(self, wert=None, platzhalter=None):
        super().__init__(placeholder_text=platzhalter or _("Stadt suchen"))
        self.wert = wert
        modell = Gtk.ListStore(str, str)
        for z, stadt in staedte():
            modell.append(["%s – %s" % (stadt, z.split("/")[0]), z])
        v = Gtk.EntryCompletion(model=modell, minimum_key_length=2)
        v.set_text_column(0)
        v.set_match_func(lambda _v, wort, it: modell[it][0].casefold().startswith(wort) or "/" + wort.replace(" ", "_") in modell[it][1].casefold())
        v.connect("match-selected", self._nimm)
        self.set_completion(v)
        if wert:
            self.set_text(zonen_name(wert))
        self.connect("focus-out-event", lambda *_a: self.set_text(zonen_name(self.wert) if self.wert else "") and False)

    def _nimm(self, _v, m, it):
        self.wert = m[it][1]
        self.set_text(zonen_name(self.wert))
        self.emit("gewaehlt", self.wert)
        return True


__all__ = ["anz", "MONATE"]
