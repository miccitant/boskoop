"""Seitenleiste: kleiner Monat, Kalender nach Konto, Aufgabenlisten, Hinweise auf Konten, die etwas brauchen."""
import datetime as dt

from gi.repository import Gdk, Gtk

from . import malen
from .felder import Farbwahl, eintrag, knopf, menue_zeigen
from .jahr import MiniMonat
from .liste import etikett
from .text import _


class Haken(Gtk.Button):
    """Kästchen in der Kalenderfarbe"""

    def __init__(self, farbe, an, tun, rund=False):
        super().__init__()
        self.farbe, self.an, self.rund = farbe, an, rund
        self.get_style_context().add_class("kreis")
        f = Gtk.DrawingArea()
        f.set_size_request(16, 16)
        f.connect("draw", self._malen)
        self.add(f)
        self.set_valign(Gtk.Align.CENTER)
        self.connect("clicked", lambda *_a: tun())

    def setzen(self, farbe, an):
        if (farbe, an) != (self.farbe, self.an):
            self.farbe, self.an = farbe, an
            self.queue_draw()

    def _malen(self, _w, cr):
        c = malen.rgb(self.farbe)
        malen.rund(cr, 1, 1, 14, 14, 7 if self.rund else 4)
        cr.set_source_rgb(*c)
        if self.an:
            cr.fill()
            cr.set_source_rgb(*((1, 1, 1) if malen.kontrast(c, (1, 1, 1)) > 1.7 else (0.2, 0.2, 0.2)))
            cr.set_line_width(1.8)
            cr.move_to(4.6, 8.3)
            cr.line_to(7, 10.7)
            cr.line_to(11.4, 5.6)
            cr.stroke()
        else:
            cr.set_line_width(1.5)
            cr.stroke()


class Seite(Gtk.Box):
    def __init__(self, h):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.h = h
        self.get_style_context().add_class("seite")
        self.set_size_request(224, -1)
        self.zeilen = {}
        self.stand = None
        self.monate = []
        self.monatsbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.monatsbox.get_style_context().add_class("minis")
        self.pack_start(self.monatsbox, False, False, 0)
        rolle = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.box.get_style_context().add_class("kalenderliste")
        rolle.add(self.box)
        self.pack_start(rolle, True, True, 0)
        u = Gtk.Box(spacing=2)
        u.get_style_context().add_class("unten")
        self.plus = knopf(_("Hinzufügen"), "list-add-symbolic", _("Kalender, Konto oder Abo hinzufügen"), "flach")
        self.plus.connect("clicked", self._plus)
        u.pack_start(self.plus, False, False, 0)
        self.saetze = knopf(symbol="view-list-symbolic", tipp=_("Kalendersätze"), klasse="flach")
        self.saetze.connect("clicked", self._saetze)
        u.pack_end(self.saetze, False, False, 0)
        self.pack_start(u, False, False, 0)
        self.monate_bauen()

    # ---------------------------------------------------------------- kleine Monate
    def monate_bauen(self):
        for m in self.monate:
            self.monatsbox.remove(m)
        self.monate = []
        n = max(0, min(3, self.h.einst["minimonate"]))
        for i in range(n):
            m = MiniMonat(lambda: self.h.thema, self.h.einst, lambda d, _dop: self.h.gehe(d), punkte=self._punkte,
                          spanne=self._spanne, feiertag=self.h.feiertag)
            m.i = i
            m.leitet = self.monate[0] if i else None
            if i:                       # die weiteren Monate folgen dem ersten
                self.monate[0].connect("draw", lambda _w, _cr, m=m: self._folgen(m) and False)
            self.monate.append(m)
            self.monatsbox.pack_start(m, False, False, 0)
        self.monatsbox.show_all()
        self.monatsbox.set_visible(bool(n))

    def _folgen(self, m):
        e = self.monate[0].monat
        k = e.year * 12 + e.month - 1 + m.i
        soll = dt.date(k // 12, k % 12 + 1, 1)
        if m.monat != soll:
            m.zeigen(soll)
        return False

    def _punkte(self, von, bis):
        tage = set()
        for t in self.h.eintraege(von, bis):
            if t.art in ("feiertag", "aufgabe"):
                continue
            d = max(von, t.erster_tag)
            while d <= t.letzter_tag and d < bis:
                tage.add(d)
                d += dt.timedelta(days=1)
        return tage

    def _spanne(self):
        a = self.h.ansicht
        if hasattr(a, "tage"):
            ts = a.tage()
            return ts[0], ts[-1]
        return a.tag, a.tag

    def tag_setzen(self, tag, monat=True):
        for m in self.monate:
            m.setzen(tag, monat and m.i == 0)

    # ---------------------------------------------------------------- Kalender
    def auffrischen(self):
        d, e = self.h.daten, self.h.einst
        reihe = {u: i for i, u in enumerate(e["reihenfolge"])}
        gruppen = {}
        for k in d.kalender.values():
            gruppen.setdefault(({"local": 1, "webcal": 2, "contacts": 3}.get(k.konto_art, 0), k.konto), []).append(k)
        plan = []
        for (_r, konto), ks in sorted(gruppen.items()):
            ks.sort(key=lambda k: (k.aufgaben, reihe.get(k.uid, 999), k.name.casefold()))
            plan.append((konto, ks))
        stand = [(k_, [(k.uid, k.schreibbar, k.uid in d.nicht_erreichbar, k.uid in d.laedt) for k in ks]) for k_, ks in plan] + [
            list(d.braucht_anmeldung), list(e["zu"]), e["feiertage"], e["ferien"]]
        if stand != self.stand:
            self.stand = stand
            self._bauen(plan)
        for u, (haken, name) in self.zeilen.items():
            k = d.kalender.get(u)
            if k:
                haken.setzen(k.farbe, k.sichtbar)
                name.set_text(k.name if k.konto_art != "contacts" else _("Geburtstage"))
        for art in ("feiertage", "ferien"):
            if art in self.zeilen:
                self.zeilen[art][0].setzen(e[art + "_farbe"], e[art + "_an"])

    def _bauen(self, plan):
        for w in self.box.get_children():
            self.box.remove(w)
        self.zeilen = {}
        d, e = self.h.daten, self.h.einst
        for uid, (art, text) in d.braucht_anmeldung.items():
            q = d.registry.ref_source(uid)
            if q is None:
                continue
            b = Gtk.Button()
            b.get_style_context().add_class("anmelden")
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            v.pack_start(etikett(q.get_display_name(), "titel"), False, False, 0)
            v.pack_start(etikett(_("Passwort nötig") if art == "passwort" else _("Verbindung nicht sicher") if art == "sicherheit" else
                                 _("Abgleich klappt nicht"), "klein"), False, False, 0)
            b.add(v)
            b.set_tooltip_text(text or None)
            b.connect("clicked", lambda _b, u=uid: self.h.anmelden(u))
            self.box.pack_start(b, False, False, 3)
        weitere = [k for _n, ks in plan for k in ks if k.konto_art == "contacts"]
        for konto, ks in plan:
            if ks[0].konto_art == "contacts":
                continue
            zu = konto in e["zu"]
            kopf = Gtk.Button()
            kopf.get_style_context().add_class("kontokopf")
            r = Gtk.Box(spacing=3)
            r.pack_start(etikett(konto), False, True, 0)
            r.pack_start(Gtk.Image.new_from_icon_name("pan-end-symbolic" if zu else "pan-down-symbolic", Gtk.IconSize.MENU), False, False, 0)
            kopf.add(r)
            kopf.connect("clicked", self._klappen, konto)
            kopf.connect("button-press-event", self._konto_maus, ks)
            self.box.pack_start(kopf, False, False, 0)
            if zu:
                continue
            for k in ks:
                self._zeile(k.uid, k.name, k.farbe, k.sichtbar, lambda k=k: d.sichtbar_setzen(k.uid, not d.kalender[k.uid].sichtbar),
                            k, not k.schreibbar, k.uid in d.nicht_erreichbar, k.uid in d.laedt)
        if e["feiertage"] or e["ferien"] or weitere:
            self.box.pack_start(etikett(_("Weitere"), "kontokopf-fest"), False, False, 0)
            for k in weitere:
                self._zeile(k.uid, _("Geburtstage"), k.farbe, k.sichtbar, lambda k=k: d.sichtbar_setzen(k.uid, not d.kalender[k.uid].sichtbar),
                            k, True, False)
            for art, name in (("feiertage", _("Feiertage")), ("ferien", _("Schulferien"))):
                if e[art]:
                    self._zeile(art, name, e[art + "_farbe"], e[art + "_an"], lambda a=art: self.h.feiertage_um(a), None, False, False)
        self.box.show_all()

    def _zeile(self, uid, name, farbe, an, um, k, nur_lesen, weg, laedt=False):
        ev = Gtk.EventBox()
        ev.get_style_context().add_class("kalenderzeile")
        r = Gtk.Box(spacing=7, margin_start=7, margin_end=7, margin_top=4, margin_bottom=4)      # EventBox kennt kein padding
        h = Haken(farbe, an, um, bool(k and k.aufgaben))
        h.get_accessible().set_name(name)
        n = etikett(name)
        r.pack_start(h, False, False, 0)
        r.pack_start(n, True, True, 0)
        if laedt:
            b = Gtk.Image.new_from_icon_name("content-loading-symbolic", Gtk.IconSize.MENU)
            b.set_tooltip_text(_("Wird noch geladen. Das erste Mal kann bei vielen Terminen länger dauern."))
            b.get_style_context().add_class("leise")
            r.pack_end(b, False, False, 0)
        elif weg:
            b = Gtk.Image.new_from_icon_name("network-offline-symbolic", Gtk.IconSize.MENU)
            b.set_tooltip_text(_("Gerade nicht erreichbar. Gezeigt wird der letzte Stand."))
            b.get_style_context().add_class("leise")
            r.pack_end(b, False, False, 0)
        elif nur_lesen and k and k.konto_art not in ("webcal", "contacts"):
            b = Gtk.Image.new_from_icon_name("changes-prevent-symbolic", Gtk.IconSize.MENU)
            b.set_tooltip_text(_("Nur lesen"))
            b.get_style_context().add_class("leise")
            r.pack_end(b, False, False, 0)
        ev.add(r)
        ev.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        ev.connect("enter-notify-event", lambda w, _e: w.set_state_flags(Gtk.StateFlags.PRELIGHT, False))
        ev.connect("leave-notify-event", lambda w, e: e.detail != Gdk.NotifyType.INFERIOR and w.unset_state_flags(Gtk.StateFlags.PRELIGHT))
        ev.connect("button-press-event", self._maus, k, uid, um)
        self.box.pack_start(ev, False, False, 0)
        self.zeilen[uid] = (h, n)

    def _maus(self, w, ev, k, uid, um):
        if ev.button == 3:
            menue_zeigen(self.menue(k, uid, w), w, ev)
        elif ev.type == Gdk.EventType._2BUTTON_PRESS and k:
            self.h.kalender_bearbeiten(k, w)
        elif ev.type == Gdk.EventType.BUTTON_PRESS and ev.button == 1:
            um()
            if k and k.aufgaben is False and ev.state & Gdk.ModifierType.MOD1_MASK:
                self.h.nur_dieser(k)
        return True

    def menue(self, k, uid, w):
        m = Gtk.Menu()
        h = self.h
        if k is None:
            m.append(eintrag(_("Einstellungen …"), lambda: h.einstellungen("feiertage")))
            return m
        if not k.aufgaben:
            m.append(eintrag(_("Nur diesen zeigen"), lambda: h.nur_dieser(k)))
            m.append(eintrag(_("Alle zeigen"), lambda: h.nur_dieser(None)))
            m.append(Gtk.SeparatorMenuItem())
        m.append(eintrag(_("Name und Farbe …"), lambda: h.kalender_bearbeiten(k, w)))
        if k.schreibbar:
            std = h.daten.standard(k.art)
            m.append(eintrag(_("Standard für neue Termine") if not k.aufgaben else _("Standard für neue Aufgaben"),
                             lambda: h.standard_setzen(k), std is not None and std.uid == k.uid))
        ks = self._nachbarn(k)
        if len(ks) > 1:
            i = ks.index(k.uid)
            m.append(Gtk.SeparatorMenuItem())
            m.append(eintrag(_("Nach oben"), lambda: self._ruecken(ks, i, -1), aktiv=i > 0))
            m.append(eintrag(_("Nach unten"), lambda: self._ruecken(ks, i, 1), aktiv=i < len(ks) - 1))
            m.append(Gtk.SeparatorMenuItem())
        m.append(eintrag(_("Jetzt abgleichen"), h.abgleichen))
        m.append(Gtk.SeparatorMenuItem())
        m.append(eintrag(_("Als Datei sichern …"), lambda: h.exportieren(k)))
        if k.schreibbar:
            m.append(eintrag(_("Datei hineinladen …"), lambda: h.importieren_fragen(k)))
        q = k.quelle
        if q.get_removable() or q.get_remote_deletable():
            m.append(Gtk.SeparatorMenuItem())
            m.append(eintrag(_("Abo beenden …") if k.konto_art == "webcal" else _("Löschen …"), lambda: h.kalender_loeschen(k)))
        return m

    def _nachbarn(self, k):
        """Kalender derselben Gruppe in der gezeigten Reihenfolge"""
        d = self.h.daten.kalender
        return [u for u in self.zeilen if u in d and d[u].konto == k.konto and d[u].konto_art == k.konto_art and d[u].aufgaben == k.aufgaben]

    def _ruecken(self, ks, i, r):
        ks = list(ks)
        ks[i], ks[i + r] = ks[i + r], ks[i]
        self.h.einst["reihenfolge"] = [u for u in self.h.einst["reihenfolge"] if u not in ks] + ks
        self.auffrischen()

    def _konto_maus(self, w, ev, ks):
        if ev.button != 3:
            return False
        q = self.h.daten.konto_quelle(ks[0]) if ks[0].konto_art not in ("local", "webcal", "contacts") else None
        m = Gtk.Menu()
        if q is not None:
            m.append(eintrag(_("Neuer Kalender in diesem Konto …"), lambda: self.h.kalender_neu(q), aktiv=q.get_remote_creatable()))
            m.append(eintrag(_("Konto verwalten …"), lambda: self.h.einstellungen("konten")))
        elif ks[0].konto_art == "webcal":
            m.append(eintrag(_("Kalender abonnieren …"), lambda: self.h.konto_neu("abo")))
        else:
            m.append(eintrag(_("Neuer Kalender …"), self.h.kalender_neu))
        menue_zeigen(m, w, ev)
        return True

    def _klappen(self, _b, konto):
        z = list(self.h.einst["zu"])
        z.remove(konto) if konto in z else z.append(konto)
        self.h.einst["zu"] = z
        self.auffrischen()

    def _plus(self, b):
        h, m = self.h, Gtk.Menu()
        m.append(eintrag(_("Konto hinzufügen …"), h.konto_neu))
        m.append(eintrag(_("Kalender abonnieren …"), lambda: h.konto_neu("abo")))
        m.append(Gtk.SeparatorMenuItem())
        m.append(eintrag(_("Neuer Kalender …"), h.kalender_neu))
        m.append(eintrag(_("Neue Aufgabenliste …"), lambda: h.kalender_neu(art="Task List")))
        m.append(Gtk.SeparatorMenuItem())
        m.append(eintrag(_("Datei hineinladen …"), h.importieren_fragen))
        m.append(eintrag(_("Feiertage und Schulferien …"), lambda: h.einstellungen("feiertage")))
        m.show_all()
        m.attach_to_widget(b)
        m.popup_at_widget(b, Gdk.Gravity.NORTH_WEST, Gdk.Gravity.SOUTH_WEST, None)

    def _saetze(self, b):
        """Kalendersatz: gemerkte Auswahl, zum Beispiel „Arbeit“ und „Familie“"""
        h, m = self.h, Gtk.Menu()
        an = {k.uid for k in h.daten.kalender.values() if k.sichtbar and not k.aufgaben}
        for i, (name, uids) in enumerate(h.einst["saetze"]):
            da = set(uids) & {k.uid for k in h.daten.kalender.values()}
            m.append(eintrag(name, lambda u=da: h.satz_zeigen(u), da == an))
        if h.einst["saetze"]:
            m.append(Gtk.SeparatorMenuItem())
        m.append(eintrag(_("Alle Kalender zeigen"), lambda: h.nur_dieser(None)))
        m.append(eintrag(_("Auswahl als Satz merken …"), lambda: h.satz_merken(b)))
        if h.einst["saetze"]:
            u = Gtk.Menu()
            for i, (name, _u) in enumerate(h.einst["saetze"]):
                u.append(eintrag(name, lambda i=i: h.satz_weg(i)))
            m.append(eintrag(_("Satz löschen"), unter=u))
        m.show_all()
        m.attach_to_widget(b)
        m.popup_at_widget(b, Gdk.Gravity.NORTH_EAST, Gdk.Gravity.SOUTH_EAST, None)


class Kalenderblase(Gtk.Popover):
    """Name und Farbe eines Kalenders"""

    def __init__(self, h, k, widget, fertig, titel=None, name="", farbe="#007aff"):
        super().__init__(relative_to=widget, position=Gtk.PositionType.RIGHT)
        self.get_style_context().add_class("kalender")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
        box.get_style_context().add_class("karte")
        if titel:
            box.pack_start(etikett(titel, "gross"), False, False, 0)
        e = Gtk.Entry(text=k.name if k else name, placeholder_text=_("Name"), width_chars=26)
        f = Farbwahl(k.farbe if k else farbe, leer=False)

        def nimm(*_a):
            if e.get_text().strip():
                self.popdown()
                fertig(e.get_text().strip(), f.farbe)
        e.connect("activate", nimm)
        box.pack_start(e, False, False, 0)
        box.pack_start(f, False, False, 0)
        b = knopf(_("Fertig"), klasse="suggested-action", tun=nimm)
        box.pack_start(b, False, False, 0)
        self.add(box)
        box.show_all()
        self.popup()
        e.grab_focus()
