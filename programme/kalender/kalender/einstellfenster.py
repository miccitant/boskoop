"""Einstellungen: alles wirkt sofort, das Kalenderfenster dahinter zeigt es gleich."""
import datetime as dt

from gi.repository import Gdk, GLib, Gtk

from . import malen
from .felder import Farbwahl, Menuknopf, Uhrzeit, Zonenfeld, eintrag, kalender_liste, knopf, menue_zeigen, wecker_worte, zonen_name
from .feiertage import FERIEN_LAENDER, ferien_regionen, laender, regionen
from .ical import ortszone
from .konten import Kontofenster, Passwort, Zeichen, anmelden, konten_oeffnen, konto_art_name
from .liste import etikett
from .text import C_, TAGE, TG, _, anz, dauer, uhr

SEITEN = (("allgemein", _("Allgemein"), "preferences-system-symbolic"), ("aussehen", _("Aussehen"), "applications-graphics-symbolic"),
          ("termine", _("Termine"), "x-office-calendar-symbolic"), ("erinnerungen", _("Erinnerungen"), "alarm-symbolic"),
          ("konten", _("Konten"), "system-users-symbolic"), ("feiertage", _("Feiertage & Ferien"), "starred-symbolic"))


class Muster(Gtk.Button):
    """So sehen Termine in diesem Stil aus"""

    def __init__(self, h, art, name, tun):
        super().__init__()
        self.h, self.art = h, art
        self.get_style_context().add_class("kachel")
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        f = Gtk.DrawingArea()
        f.set_size_request(128, 74)
        f.connect("draw", self._malen)
        v.pack_start(f, False, False, 0)
        self.wort = etikett(name, x=0.5)
        v.pack_start(self.wort, False, False, 0)
        self.add(v)
        self.connect("clicked", lambda *_a: tun(art))

    def _malen(self, w, cr):
        from .flaeche import neuer_geist
        e = dict(self.h.einst, stil=self.art, groesse=0.95, vergangenes=False)
        tag = dt.date.today()
        for (titel, a, b, farbe), (x, y, br, ho) in zip(((_("Frühstück"), 9, 10, "#ff9500"), (_("Kino"), 20, 22, "#007aff")), ((2, 2, 80, 32), (42, 38, 84, 34))):
            t = neuer_geist(self.h, dt.datetime.combine(tag, dt.time(a), ortszone()), dt.datetime.combine(tag, dt.time(b), ortszone()), False)
            t.titel = titel
            malen.block(cr, self.h.thema, e, t, farbe, x, y, br, ho)

    def an(self, ja):
        s = self.get_style_context()
        s.add_class("gewaehlt") if ja else s.remove_class("gewaehlt")


class Einstellfenster(Gtk.Window):
    def __init__(self, h):
        super().__init__(title=_("Einstellungen"), transient_for=h, window_position=Gtk.WindowPosition.CENTER_ON_PARENT, default_width=720, default_height=600,
                         type_hint=Gdk.WindowTypeHint.DIALOG)
        self.h, self.e = h, h.einst
        self.get_style_context().add_class("kalender")
        aussen = Gtk.Box()
        self.leiste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.BROWSE)
        self.leiste.get_style_context().add_class("einstleiste")
        self.leiste.set_size_request(186, -1)
        for name, wort, symbol in SEITEN:
            r = Gtk.Box(spacing=9)
            r.pack_start(Gtk.Image.new_from_icon_name(symbol, Gtk.IconSize.MENU), False, False, 0)
            r.pack_start(etikett(wort), True, True, 0)
            z = Gtk.ListBoxRow()
            z.name_ = name
            z.add(r)
            self.leiste.add(z)
        self.leiste.connect("row-selected", lambda _l, z: z and self._zeigen(z.name_))
        aussen.pack_start(self.leiste, False, False, 0)
        self.stapel = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=120)
        aussen.pack_start(self.stapel, True, True, 0)
        self.add(aussen)
        self.da = {}
        self._signale = [h.daten.connect("kalender", lambda *_a: self._spaeter()), h.daten.connect("anmelden", lambda *_a: self._spaeter())]
        self._uhr = 0
        self.connect("destroy", self._weg)
        self.connect("key-press-event", lambda _w, ev: ev.keyval == Gdk.KEY_Escape and not isinstance(self.get_focus(), Gtk.Entry) and (self.destroy() or True))
        aussen.show_all()

    def _weg(self, *_a):
        for s in self._signale:
            self.h.daten.disconnect(s)
        self._signale = []
        if self._uhr:
            GLib.source_remove(self._uhr)
            self._uhr = 0

    def seite(self, name=None):
        name = name or getattr(self, "jetzt", None) or "allgemein"
        for z in self.leiste.get_children():
            if z.name_ == name:
                self.leiste.select_row(z)

    def _zeigen(self, name):
        self.jetzt = name
        if name not in self.da:
            rolle = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
            self.da[name] = rolle
            self.stapel.add_named(rolle, name)
            self._bauen(name)
        self.stapel.set_visible_child_name(name)

    def _bauen(self, name):
        """Seite (neu) füllen, die Rollstellung bleibt"""
        rolle = self.da[name]
        hoch = rolle.get_vadjustment().get_value()
        alt = rolle.get_child()
        if alt:
            rolle.remove(alt)
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.box.get_style_context().add_class("einstseite")
        self.gruppe = None
        getattr(self, "_s_" + name)()
        rolle.add(self.box)
        rolle.show_all()
        GLib.idle_add(lambda: rolle.get_vadjustment().set_value(hoch) and False)

    def _spaeter(self):
        """Konten ändern sich im Hintergrund: die Seite zieht nach"""
        def los():
            self._uhr = 0
            for n in ("konten", "termine"):
                if n in self.da and not isinstance(self.get_focus(), Gtk.Entry):
                    self._bauen(n)
            return False
        if not self._uhr:
            self._uhr = GLib.timeout_add(250, los)

    # ================================================================ Bausteine
    def _kopf(self, text, unter=None):
        self.box.pack_start(etikett(text, "einstkopf"), False, False, 0)
        if unter:
            e = etikett(unter, "klein", brechen=True, breite=64)
            e.set_margin_start(4)
            e.set_margin_bottom(6)
            self.box.pack_start(e, False, False, 0)
        self.gruppe = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.gruppe.get_style_context().add_class("einstgruppe")
        self.box.pack_start(self.gruppe, False, False, 0)

    def _zeile(self, text, w=None, unter=None, vorne=None):
        r = Gtk.Box(spacing=10)
        r.get_style_context().add_class("einstzeile")
        if vorne:
            r.pack_start(vorne, False, False, 0)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        v.pack_start(etikett(text), False, False, 0)
        if unter:
            v.pack_start(etikett(unter, "klein", brechen=True, breite=46), False, False, 0)
        r.pack_start(v, True, True, 0)
        if w is not None:
            w.set_valign(Gtk.Align.CENTER)
            w.get_accessible().set_name(text)
            r.pack_end(w, False, False, 0)
        self.gruppe.pack_start(r, False, False, 0)
        return r

    def _setzen(self, k, w, danach=None):
        self.e[k] = w
        (danach or self.h.alles_neu)()

    def _schalter(self, k, text, unter=None, danach=None):
        s = Gtk.Switch(active=self.e[k])
        s.connect("notify::active", lambda s, _p: self._setzen(k, s.get_active(), danach))
        self._zeile(text, s, unter)
        return s

    def _wahl(self, k, text, liste, unter=None, danach=None):
        werte = [x[0] for x in liste if isinstance(x, tuple)]
        if self.e[k] not in werte and isinstance(self.e[k], (int, float)) and not isinstance(self.e[k], bool):
            self.e[k] = min((w for w in werte if w is not None), key=lambda w: abs(w - self.e[k]))
        m = Menuknopf(lambda: liste, self.e[k])
        m.connect("gewaehlt", lambda _m, w: self._setzen(k, w, danach))
        self._zeile(text, m, unter)
        return m

    # ================================================================ Allgemein
    def _s_allgemein(self):
        e = self.e
        self._kopf(_("Woche"))
        self._wahl("wochenbeginn", _("Woche beginnt am"), [(i, TAGE[i]) for i in (0, 5, 6, 1, 2, 3, 4)])
        self._schalter("wochenende", _("Samstag und Sonntag zeigen"))
        self._schalter("kw", _("Kalenderwochen zeigen"))
        self._kopf(_("Uhrzeit"))
        self._schalter("zwoelf", _("12-Stunden-Uhr"), danach=lambda: (self.h.alles_neu(), self._bauen("allgemein")))
        self._wahl("start", _("Woche und Tag zeigen beim Öffnen"), [("jetzt", _("die aktuelle Uhrzeit")), ("arbeit", _("den Beginn der Arbeitszeit"))])
        r = Gtk.Box(spacing=6)
        for k in ("arbeit_von", "arbeit_bis"):
            u = Uhrzeit((e[k] % 24, 0))

            def neu(u, k=k):
                w = u.zeit[0] or (24 if k == "arbeit_bis" else 0)
                if (k == "arbeit_von" and w < e["arbeit_bis"]) or (k == "arbeit_bis" and w > e["arbeit_von"]):
                    self._setzen(k, w)
                u.setzen((e[k] % 24, 0))
            u.connect("geaendert", neu)
            if k == "arbeit_bis":
                r.pack_start(Gtk.Label(label="–"), False, False, 0)
            r.pack_start(u, False, False, 0)
        self._zeile(_("Arbeitszeit"), r, _("Stunden davor und danach sind leicht getönt."))
        r = Gtk.Box(spacing=3)
        for i in range(7):
            w = (e["wochenbeginn"] + i) % 7
            b = Gtk.ToggleButton(label=TG[w], active=w in e["arbeitstage"])
            b.get_style_context().add_class("wochentag")
            b.connect("toggled", lambda b, w=w: self._setzen("arbeitstage", sorted(set(e["arbeitstage"]) - {w} | ({w} if b.get_active() else set()))))
            r.pack_start(b, False, False, 0)
        self._zeile(_("Arbeitstage"), r)
        self._kopf(_("Weitere Zeitzonen"), _("Stehen in Tag und Woche neben der Uhrzeit, zum Beispiel für Familie in Übersee."))
        for z in e["zonen"]:
            self._zeile(zonen_name(z), knopf(symbol="list-remove-symbolic", tipp=_("Entfernen"), klasse="flach", tun=lambda z=z: (
                self._setzen("zonen", [x for x in e["zonen"] if x != z]), self._bauen("allgemein"))))
        if len(e["zonen"]) < 3:
            f = Zonenfeld(None, _("Stadt suchen, zum Beispiel New York"))
            f.set_width_chars(30)
            f.connect("gewaehlt", lambda _f, z: (z not in e["zonen"] and self._setzen("zonen", e["zonen"] + [z]), self._bauen("allgemein")))
            self._zeile(_("Hinzufügen"), f)
        self._schalter("zonen_im_editor", _("Zeitzone beim Bearbeiten eines Termins wählbar"))

    # ================================================================ Aussehen
    def _s_aussehen(self):
        e = self.e
        self._kopf(_("Termine"))
        r = Gtk.Box(spacing=8, homogeneous=True, margin=10)
        muster = []

        def stil(a):
            self._setzen("stil", a)
            for m in muster:
                m.an(m.art == a)
        for a, n in (("weich", _("Zart")), ("voll", _("Kräftig")), ("strich", _("Schlicht"))):
            m = Muster(self.h, a, n, stil)
            m.an(e["stil"] == a)
            muster.append(m)
            r.pack_start(m, True, True, 0)
        self.gruppe.pack_start(r, False, False, 0)
        self._wahl("groesse", _("Schrift"), [(0.88, _("Klein")), (1.0, _("Normal")), (1.12, _("Größer")), (1.25, _("Groß")), (1.45, _("Sehr groß"))])
        self._hoehe = e["stunde"]
        self._wahl("stunde", _("Höhe einer Stunde"), [(36, _("Dicht")), (52, _("Normal")), (72, _("Weit")), (110, _("Sehr weit"))],
                   _("Geht auch mit ⌘ und Rollen oder ⌘+ und ⌘− im Kalender."), danach=self._stunde)
        self._schalter("ort_zeigen", _("Ort im Termin zeigen"))
        self._schalter("zeit_im_monat", _("Uhrzeit in der Monatsansicht zeigen"))
        self._schalter("vergangenes", _("Vergangene Termine blasser"))
        self._schalter("abgelehnte", _("Abgelehnte Einladungen zeigen"))
        self._kopf(_("Fenster"))
        from .fenster import ANSICHTEN, ansicht_name
        r = Gtk.Box(spacing=3)
        for a in ANSICHTEN:
            b = Gtk.ToggleButton(label=ansicht_name(a, e), active=a in e["ansichten"])
            b.get_style_context().add_class("ansichtsknopf")

            def um(b, a=a):
                neu = [x for x in ANSICHTEN if (x in e["ansichten"] and x != a) or (x == a and b.get_active())]
                if neu:
                    self._setzen("ansichten", neu, self.h.schalter_bauen)
                else:
                    b.set_active(True)
            b.connect("toggled", um)
            r.pack_start(b, False, False, 0)
        z = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        z.get_style_context().add_class("einstzeile")
        z.pack_start(etikett(_("Ansichten in der Leiste")), False, False, 0)
        z.pack_start(r, False, False, 0)
        self.gruppe.pack_start(z, False, False, 0)
        self._wahl("tage_anzahl", _("Mehrere Tage zeigt"), [(n, _("%d Tage") % n) for n in (2, 3, 4, 5, 6, 8, 10, 14)], danach=lambda: (
            self.h.alles_neu(), self._bauen("aussehen")))
        self._wahl("minimonate", _("Kleine Monate in der Seitenleiste"), [(0, _("Keine")), (1, "1"), (2, "2"), (3, "3")], danach=lambda: (
            self.h.seite.monate_bauen(), self.h.titel_neu()))

    def _stunde(self):
        """Die Uhrzeit oben bleibt beim Umstellen stehen"""
        for a in ("tag", "tage", "woche"):
            w = self.h.ansichten.get(a)
            if w:
                w._tag = {}
                w.rolle = w._begrenzt(w.rolle * self.e["stunde"] / self._hoehe)
        self._hoehe = self.e["stunde"]
        self.h.alles_neu()

    # ================================================================ Termine
    def _s_termine(self):
        e, d = self.e, self.h.daten
        self._kopf(_("Neue Termine"))
        for k, art, text in (("standard", "Calendar", C_("einer", "Kalender")), ("standard_aufgaben", "Task List", _("Aufgabenliste"))):
            std = d.standard(art)
            if std:
                m = Menuknopf(lambda a=art: kalender_liste(d, a), std.uid)
                m.connect("gewaehlt", lambda _m, w, k=k: self._setzen(k, w, self.h.seite.auffrischen))
                self._zeile(text, m)
        self._wahl("dauer", _("Dauer"), [(n, dauer(n)) for n in (15, 30, 45, 60, 90, 120, 180)])
        self._wahl("raster", _("Beim Ziehen einrasten auf"), [(n, dauer(n)) for n in (5, 10, 15, 30, 60)])
        self._kopf(_("Einladungen"))
        m = Gtk.Entry(text=e["meine_mail"], placeholder_text=_("name@beispiel.at"), width_chars=28)
        m.get_style_context().add_class("still")

        def mail(*_a):
            w = m.get_text().strip()
            if w == "" or "@" in w:
                self.e["meine_mail"] = w
            return False
        m.connect("activate", mail)
        m.connect("focus-out-event", mail)
        self._zeile(_("Meine Mailadresse"), m, _("Damit der Kalender dich in Einladungen erkennt, wenn sie an eine andere Adresse als die deines Kontos gehen."))
        self._kopf(_("Aufgaben"))
        self._schalter("aufgaben_im_kalender", _("Aufgaben mit Datum im Kalender zeigen"))
        self._schalter("erledigte", _("Erledigte Aufgaben zeigen"))
        self._kopf(_("Orte"))
        self._wahl("karte", _("Orte öffnen in"), [("osm", "OpenStreetMap"), ("google", "Google Maps")])

    # ================================================================ Erinnerungen
    def _s_erinnerungen(self):
        e = self.e
        self._kopf(_("Mitteilungen"))

        def um():
            self._bauen("erinnerungen")
        self._schalter("erinnern", _("An Termine erinnern"), _("Auch wenn der Kalender geschlossen ist."), danach=um)
        if e["erinnern"]:
            self._schalter("ton", _("Mit Ton"), danach=lambda: None)
            self._schalter("bleiben", _("Mitteilung bleibt stehen, bis du sie schließt"), danach=lambda: None)
            self._wahl("spaeter", _("„Später“ erinnert wieder nach"), [(n, dauer(n)) for n in (5, 10, 15, 30, 60)], danach=lambda: None)
        self._kopf(_("Vorgabe für neue Termine"))
        self._wahl("wecker", _("Termine mit Uhrzeit"), [(-1, _("Keine")), None] + [(n, wecker_worte(("vor", n))) for n in (0, 5, 10, 15, 30, 60, 120, 1440)])
        self._wahl("wecker_ganztags", _("Ganztägige Termine"), [(-1, _("Keine")), None, (0, _("Am selben Tag")), (1, _("Am Tag davor")), (2, _("2 Tage davor")),
                                                                (7, _("Eine Woche davor"))])
        self._wahl("ganztags_um", _("Ganztägige Termine melden um"), [(n, uhr(dt.time(n))) for n in range(5, 23)])

    # ================================================================ Konten
    def _s_konten(self):
        d = self.h.daten
        self._kopf(_("Konten"))
        for q in sorted(d.sammlungen(), key=lambda q: q.get_display_name().casefold()):
            self._konto(q)
        lokale = [k for k in d.kalender.values() if k.konto_art == "local"]
        if lokale:
            self._zeile(_("Auf diesem Mac"), None, self._zaehlen(lokale), Zeichen("local", 30))
        b = knopf(_("Konto hinzufügen …"), "list-add-symbolic", tun=lambda: self._neu(None))
        b.set_halign(Gtk.Align.START)
        b.set_margin_top(10)
        self.box.pack_start(b, False, False, 0)
        abos = sorted((k for k in d.kalender.values() if k.konto_art == "webcal"), key=lambda k: k.name.casefold())
        self._kopf(_("Abonnierte Kalender"))
        for k in abos:
            f = d.nicht_erreichbar.get(k.uid) or d.braucht_anmeldung.get(k.uid)
            v = Gtk.Box(spacing=4)
            r = k.quelle.get_extension("Refresh")
            stufen = [(15, _("Alle 15 Minuten")), (60, _("Jede Stunde")), (360, _("Alle 6 Stunden")), (1440, _("Jeden Tag"))]
            m = Menuknopf(lambda s=stufen: s, min((s[0] for s in stufen), key=lambda s: abs(s - r.get_interval_minutes())))
            m.connect("gewaehlt", lambda _m, w, k=k, r=r: (r.set_interval_minutes(w), d._los(lambda: k.quelle.write_sync(None), still=True)))
            v.pack_start(m, False, False, 0)
            v.pack_start(knopf(symbol="user-trash-symbolic", tipp=_("Abo beenden"), klasse="flach", tun=lambda k=k: self.h.kalender_loeschen(k, self)), False, False, 0)
            self._zeile(k.name, v, _("Gerade nicht erreichbar") if f else None, malen_punkt(k.farbe))
        if not abos:
            self._zeile(_("Noch keine"), None)
        b = knopf(_("Kalender abonnieren …"), "list-add-symbolic", tun=lambda: self._neu("abo"))
        b.set_halign(Gtk.Align.START)
        b.set_margin_top(10)
        self.box.pack_start(b, False, False, 0)
        self._kopf(_("Abgleich"))
        self._wahl("abgleich", _("Nach Änderungen sehen"), [(5, _("Alle 5 Minuten")), (15, _("Alle 15 Minuten")), (30, _("Alle 30 Minuten")), (60, _("Jede Stunde")),
                                                           (180, _("Alle 3 Stunden"))], _("Eigene Änderungen gehen immer sofort hinaus."), danach=d._pflegen)
        buecher = d.adressbuecher()
        if buecher:
            self._kopf(_("Geburtstage"), _("Aus diesen Adressbüchern kommt der Kalender „Geburtstage“."))
            for q in sorted(buecher, key=lambda q: q.get_display_name().casefold()):
                eltern = d.registry.ref_source(q.get_parent()) if q.get_parent() else None
                s = Gtk.Switch(active=q.get_extension("Contacts Backend").get_include_me())
                s.connect("notify::active", lambda s, _p, q=q: d.geburtstage_setzen(q, s.get_active()))
                self._zeile(q.get_display_name(), s, eltern.get_display_name() if eltern and eltern.has_extension("Collection") else _("Auf diesem Mac"))

    @staticmethod
    def _zaehlen(ks):
        n, m = sum(not k.aufgaben for k in ks), sum(k.aufgaben for k in ks)
        return ", ".join(x for x in (anz(n, "%d Kalender", "%d Kalender") if n else "", anz(m, "%d Aufgabenliste", "%d Aufgabenlisten") if m else "") if x)

    def _konto(self, q):
        d = self.h.daten
        art, uid = d.quellen_art(q), q.get_uid()
        ks = [k for k in d.kalender.values() if k.quelle.get_parent() == uid]
        nutzer = q.get_extension("Collection").get_identity() or ""
        problem = d.braucht_anmeldung.get(uid)
        unter = " · ".join(x for x in (konto_art_name(art) if konto_art_name(art) != q.get_display_name() else "",
                                       nutzer if nutzer != q.get_display_name() else "", self._zaehlen(ks)) if x)
        r = Gtk.Box(spacing=4)
        if problem:
            r.pack_start(knopf(_("Anmelden …") if problem[0] != "fehler" else _("Ansehen …"), klasse="klein-knopf", tun=lambda: anmelden(self.h, uid)), False, False, 0)
        m = knopf(symbol="view-more-symbolic", tipp=_("Mehr"), klasse="flach")
        goa = q.has_extension("GNOME Online Accounts")

        def auf(*_a):
            u = Gtk.Menu()
            u.append(eintrag(_("Jetzt abgleichen"), lambda: d.neu_verbinden(q)))
            if goa:
                u.append(eintrag(_("Online-Konten öffnen …"), lambda: konten_oeffnen(self.h)))
            else:
                if art not in ("microsoft", "google"):
                    u.append(eintrag(_("Passwort ändern …"), lambda: Passwort(self.h, q, art).present()))
                else:
                    u.append(eintrag(_("Neu anmelden …"), lambda: anmelden(self.h, uid)))
                u.append(eintrag(_("Umbenennen …"), lambda: self._umbenennen(q, m)))
                if q.get_remote_creatable():
                    u.append(eintrag(_("Neuer Kalender in diesem Konto …"), lambda: (self.h.present(), self.h.kalender_neu(q))))
                u.append(Gtk.SeparatorMenuItem())
                u.append(eintrag(_("Konto entfernen …"), lambda: self._entfernen(q)))
            menue_zeigen(u, m)
        m.connect("clicked", auf)
        r.pack_start(m, False, False, 0)
        z = self._zeile(q.get_display_name(), r, (problem[1] or _("Braucht eine neue Anmeldung")) if problem else unter, Zeichen(art, 30))
        if problem:
            z.get_style_context().add_class("problem")

    def _umbenennen(self, q, w):
        pop = Gtk.Popover(relative_to=w)
        pop.get_style_context().add_class("kalender")
        e = Gtk.Entry(text=q.get_display_name(), margin=10, width_chars=26)
        e.connect("activate", lambda *_a: (e.get_text().strip() and self.h.daten.konto_umbenennen(q, e.get_text().strip()), pop.popdown()))
        pop.add(e)
        e.show()
        pop.popup()

    def _entfernen(self, q):
        self.h.frage(_("Konto „%s“ entfernen?") % q.get_display_name(),
                     _("Seine Kalender verschwinden von diesem Mac. Beim Anbieter und auf deinen anderen Geräten bleibt alles, wie es ist."),
                     [(_("Entfernen"), True)], lambda ja: ja and self.h.daten.konto_entfernen(q, lambda f: f and self.h.fehler(_("Das hat nicht geklappt:"), f)),
                     True, self)

    def _neu(self, art):
        f = Kontofenster(self.h, art)
        f.set_transient_for(self)
        f.present()

    # ================================================================ Feiertage und Ferien
    def _s_feiertage(self):
        e = self.e
        namen = dict(laender())

        def neu(k, liste):
            self._setzen(k, liste, self.h.feiertage_neu)
            self._bauen("feiertage")

        def land_waehlen(k, codes, wort):
            """Land hinzufügen: tippen oder aus der Liste"""
            f = Gtk.Entry(placeholder_text=_("Land suchen"), width_chars=24)
            f.get_style_context().add_class("still")
            modell = Gtk.ListStore(str, str)
            for c, n in laender():
                if c in codes:
                    modell.append([n, c])
            v = Gtk.EntryCompletion(model=modell, minimum_key_length=1, inline_completion=False)
            v.set_text_column(0)
            v.connect("match-selected", lambda _v, m, it: neu(k, e[k] + [[m[it][1], ""]]) or True)
            f.set_completion(v)

            def nimm(*_a):
                t = f.get_text().strip().casefold()
                c = next((c for c, n in laender() if c in codes and n.casefold() == t), None) or next(
                    (c for c, n in laender() if c in codes and t and n.casefold().startswith(t)), None)
                if c:
                    neu(k, e[k] + [[c, ""]])
            f.connect("activate", nimm)
            self._zeile(wort, f)

        def farbe(k):
            f = Farbwahl(e[k], leer=False, breit=13)
            f.connect("gewaehlt", lambda _f, w: self._setzen(k, w, self.h.feiertage_neu))
            self._zeile(_("Farbe"), f)

        self._kopf(_("Feiertage"), _("Sind eingebaut und brauchen kein Internet."))
        self._schalter("feiertage_an", _("Feiertage zeigen"), danach=self.h.feiertage_neu)
        for i, (land, region) in enumerate(e["feiertage"]):
            r = Gtk.Box(spacing=4)
            rs = regionen(land)
            if rs:
                m = Menuknopf(lambda rs=rs: [("", _("Ganzes Land")), None] + list(rs), region)
                m.connect("gewaehlt", lambda _m, w, i=i: neu("feiertage", [[x[0], w] if j == i else x for j, x in enumerate(e["feiertage"])]))
                r.pack_start(m, False, False, 0)
            r.pack_start(knopf(symbol="list-remove-symbolic", tipp=_("Entfernen"), klasse="flach", tun=lambda i=i: neu(
                "feiertage", [x for j, x in enumerate(e["feiertage"]) if j != i])), False, False, 0)
            self._zeile(namen.get(land, land), r)
        land_waehlen("feiertage", set(namen), _("Land hinzufügen"))
        farbe("feiertage_farbe")

        self._kopf(_("Schulferien"), _("Kommen von openholidaysapi.org und werden für die Zeit ohne Internet gemerkt."))
        self._schalter("ferien_an", _("Schulferien zeigen"), danach=self.h.feiertage_neu)
        for i, (land, region) in enumerate(e["ferien"]):
            r = Gtk.Box(spacing=4)
            m = Menuknopf(lambda: [("", _("Alle Regionen"))], "", zeigen=lambda w, region=region: region or _("Alle Regionen") if not w else w)
            r.pack_start(m, False, False, 0)
            r.pack_start(knopf(symbol="list-remove-symbolic", tipp=_("Entfernen"), klasse="flach", tun=lambda i=i: neu(
                "ferien", [x for j, x in enumerate(e["ferien"]) if j != i])), False, False, 0)
            self._zeile(namen.get(land, land), r)

            def da(liste, fehler, m=m, region=region):
                if fehler or not liste or not m.get_toplevel().is_toplevel():
                    m.set_tooltip_text(_("Die Regionen lassen sich ohne Internet nicht laden."))
                    return
                m.zeigen = None
                m.liste = lambda: [("", _("Alle Regionen")), None] + list(liste)
                m.setzen(region)
            m.connect("gewaehlt", lambda _m, w, i=i: neu("ferien", [[x[0], w] if j == i else x for j, x in enumerate(e["ferien"])]))
            self.h.daten._los(lambda land=land: ferien_regionen(land), da, still=True)
        land_waehlen("ferien", set(FERIEN_LAENDER), _("Land hinzufügen"))
        farbe("ferien_farbe")


def malen_punkt(farbe):
    p = Gtk.DrawingArea()
    p.set_size_request(12, 12)
    p.set_valign(Gtk.Align.CENTER)

    def zeichnen(_w, cr):
        cr.arc(6, 6, 5, 0, 6.3)
        cr.set_source_rgb(*malen.rgb(farbe))
        cr.fill()
    p.connect("draw", zeichnen)
    return p
