"""Editor für Termine und Aufgaben, als Blase am Termin. Der Kalender dahinter zeigt den Entwurf laufend mit."""
import datetime as dt

from gi.repository import Gdk, GLib, Gtk

from .felder import (Datum, Erinnerungen, Farbwahl, Gaeste, Menuknopf, Uhrzeit, Wiederholung, Zonenfeld, ans_ende, kalender_liste, knopf)
from .flaeche import neuer_geist
from .ical import EIN_TAG, Entwurf, lokal, mitternacht, ortszone, zone
from .karte import Blase
from .liste import etikett
from .text import C_, _, dauer


class Editor(Blase):
    def __init__(self, h, widget, rect, entwurf, termin=None, fertig=None):
        """termin=None: neu. fertig(neu, alt): sichern"""
        super().__init__(h, widget, rect)
        self.alt, self.e, self.termin, self.fertig = entwurf.kopie(), entwurf, termin, fertig
        self.neu = termin is None
        self.aufgabe = entwurf.art == "aufgabe"
        self.erledigt = False
        self._still = True
        self.get_style_context().add_class("editor")
        aussen = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        aussen.get_style_context().add_class("karte")
        aussen.set_size_request(424, -1)
        # ---- Titel und Kalender
        kopf = Gtk.Box(spacing=6)
        self.titel = Gtk.Entry(placeholder_text=_("Neue Aufgabe") if self.aufgabe else _("Neuer Termin"), text=entwurf.titel, hexpand=True)
        self.titel.get_style_context().add_class("titelfeld")
        self.titel.connect("changed", lambda *_a: self._vorschau())
        self.titel.connect("activate", lambda *_a: self.sichern())
        kopf.pack_start(self.titel, True, True, 0)
        self.kal = Menuknopf(lambda: kalender_liste(h.daten, "Task List" if self.aufgabe else "Calendar"), entwurf.kal, nur_punkt=True)
        self.kal.set_valign(Gtk.Align.CENTER)
        self.kal.connect("gewaehlt", self._kalender)
        kopf.pack_end(self.kal, False, False, 0)
        aussen.pack_start(kopf, False, False, 0)
        self.g = Gtk.Grid(column_spacing=9, row_spacing=7)
        self.reihe = 0
        rolle = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True)
        platz = h.get_allocated_height() - 210
        rolle.set_max_content_height(max(220, min(560, platz)))
        rolle.add(self.g)
        aussen.pack_start(rolle, True, True, 8)
        self._aufgabe_bauen() if self.aufgabe else self._termin_bauen()
        # ---- unten
        self.hinweis = etikett("", "rot", brechen=True, breite=40)
        self.hinweis.set_no_show_all(True)
        aussen.pack_start(self.hinweis, False, False, 0)
        u = Gtk.Box(spacing=6)
        u.get_style_context().add_class("kartenfuss")
        if not self.neu:
            u.pack_start(knopf(symbol="user-trash-symbolic", tipp=_("Löschen"), tun=lambda: (self.verwerfen(), h.loeschen([termin]))), False, False, 0)
        self.ok = knopf(_("Hinzufügen") if self.neu else _("Sichern"), klasse="suggested-action", tun=self.sichern)
        u.pack_end(self.ok, False, False, 0)
        u.pack_end(knopf(_("Abbrechen"), tun=self.verwerfen), False, False, 0)
        aussen.pack_start(u, False, False, 0)
        self.add(aussen)
        aussen.show_all()
        self._sichtbar()
        self.connect("key-press-event", self._taste)
        self._still = False
        self._vorschau()
        self.connect("map", lambda *_a: GLib.idle_add(ans_ende, self.titel))

    # ================================================================ Aufbau
    def _zeile(self, text, w, oben=False):
        e = etikett(text, "beschriftung", x=1.0)
        e.set_valign(Gtk.Align.START if oben else Gtk.Align.CENTER)
        if oben:
            e.set_margin_top(5)
        e.set_mnemonic_widget(w)
        w.set_hexpand(True)
        self.g.attach(e, 0, self.reihe, 1, 1)
        self.g.attach(w, 1, self.reihe, 1, 1)
        self.reihe += 1
        return e, w

    def _feld(self, wert, platzhalter, merk):
        f = Gtk.Entry(text=wert or "", placeholder_text=platzhalter)
        f.get_style_context().add_class("still")
        f.connect("changed", lambda *_a: (setattr(self.e, merk, f.get_text().strip()), self._vorschau()))
        f.connect("activate", lambda *_a: self.sichern())
        return f

    def _termin_bauen(self):
        h, e = self.h, self.e
        b, s = (lokal(e.beginn), lokal(e.ende)) if not e.ganztags else (e.beginn, e.ende)
        self.zone = getattr(e.beginn.tzinfo, "key", None) if not e.ganztags else None
        if self.zone in (None, "UTC", "Etc/UTC"):
            self.zone = ortszone().key
        if not e.ganztags and zone(self.zone):
            b, s = e.beginn.astimezone(zone(self.zone)), e.ende.astimezone(zone(self.zone))
        # ---- Ort mit Vorschlägen aus früheren Terminen
        self.ort = self._feld(e.ort, _("Ort oder Videolink"), "ort")
        orte = Gtk.ListStore(str)
        for o in h.orte():
            orte.append([o])
        v = Gtk.EntryCompletion(model=orte, minimum_key_length=2)
        v.set_text_column(0)
        v.set_match_func(lambda _v, wort, it: wort in orte[it][0].casefold())
        self.ort.set_completion(v)
        self._zeile(_("Ort"), self.ort)
        # ---- Zeit
        self.ganz = Gtk.Switch(active=e.ganztags, halign=Gtk.Align.START)
        self.ganz.connect("notify::active", lambda *_a: self._ganz())
        self._zeile(_("Ganztägig"), self.ganz)
        jetzt = dt.datetime.now(ortszone())
        z0 = (b.hour, b.minute) if not e.ganztags else (jetzt.hour + 1 if jetzt.hour < 22 else 9, 0)
        z1 = (s.hour, s.minute) if not e.ganztags else ((z0[0] + 1) % 24, 0)
        self.tag0 = Datum(h, b.date() if not e.ganztags else b)
        self.tag1 = Datum(h, s.date() if not e.ganztags else s - EIN_TAG)
        self.uhr0 = Uhrzeit(z0)
        self.uhr1 = Uhrzeit(z1, ab=lambda: self.uhr0.zeit if self.tag0.tag == self.tag1.tag else (0, 0))
        self.spanne = self._spanne()
        self.lang = etikett("", "klein")
        for t_, u_, w in ((self.tag0, self.uhr0, _("Beginn")), (self.tag1, self.uhr1, _("Ende"))):
            r = Gtk.Box(spacing=5)
            r.pack_start(t_, False, False, 0)
            r.pack_start(u_, False, False, 0)
            if t_ is self.tag1:
                r.pack_start(self.lang, False, False, 3)
            self._zeile(w, r)
        for w in (self.tag0, self.uhr0):
            w.connect("geaendert", self._anfang)
        for w in (self.tag1, self.uhr1):
            w.connect("geaendert", self._ende)
        self.zonenfeld = Zonenfeld(self.zone)
        self.zonenfeld.get_style_context().add_class("still")
        self.zonenfeld.connect("gewaehlt", lambda _w, z: (setattr(self, "zone", z), self._zeit()))
        self.zonenzeile = self._zeile(_("Zeitzone"), self.zonenfeld)
        self.zone_an = h.einst["zonen_im_editor"] or self.zone != ortszone().key
        # ---- Wiederholung und Erinnerung
        self.regel = Wiederholung(h, e.regel.kopie() if e.regel else None, self.tag0.tag)
        self.regel.connect("geaendert", lambda *_a: self._vorschau())
        self._zeile(C_("Termin", "Wiederholen"), self.regel, True)
        self.wecker = Erinnerungen(h, e.wecker, e.ganztags)
        self._zeile(_("Erinnern"), self.wecker, True)
        # ---- Gäste
        if h.daten.ich(e.kal) or e.gaeste:
            self.gaeste = Gaeste(h, e.gaeste)
            self._zeile(_("Einladen"), self.gaeste, True)
        else:
            self.gaeste = None
        self._notiz_bauen()
        # ---- Mehr
        self.mehr_an = any((e.frei, e.privat, e.farbe, e.reise, e.kategorien, e.url, e.status != "fest"))
        self.mehr_knopf = knopf(_("Mehr Möglichkeiten"), klasse="link", tun=self._mehr)
        self.mehr_knopf.set_halign(Gtk.Align.START)
        self.g.attach(self.mehr_knopf, 1, self.reihe, 1, 1)
        self.reihe += 1
        self.mehr = []
        self.url = self._feld(e.url, "https://…", "url")
        self.mehr += self._zeile(_("Adresse"), self.url)
        self.farbe = Farbwahl(e.farbe, breit=7)
        self.farbe.connect("gewaehlt", lambda _w, f: (setattr(self.e, "farbe", f), self._vorschau()))
        self.mehr += self._zeile(_("Farbe"), self.farbe, True)
        stufen = [0, 5, 10, 15, 30, 45, 60, 90, 120]
        self.reise = Menuknopf(lambda: [(n, dauer(n) if n else _("Keine")) for n in sorted(set(stufen) | {e.reise})], e.reise)
        self.reise.set_halign(Gtk.Align.START)
        self.reise.connect("gewaehlt", lambda _w, n: (setattr(self.e, "reise", n), self._vorschau()))
        self.mehr += self._zeile(_("Anfahrt"), self.reise)
        self.zeigen = Menuknopf(lambda: [((False, "fest"), _("Beschäftigt")), ((True, "fest"), _("Frei")), ((False, "vorlaeufig"), _("Vorläufig")),
                                         ((False, "abgesagt"), _("Abgesagt"))],
                                (e.frei if e.status == "fest" else False, e.status))
        self.zeigen.set_halign(Gtk.Align.START)

        def zeigen(_w, w):
            self.e.frei, self.e.status = w
            self._vorschau()
        self.zeigen.connect("gewaehlt", zeigen)
        self.mehr += self._zeile(_("Anzeigen als"), self.zeigen)
        self.privat = Gtk.CheckButton(label=_("Für andere nur als „beschäftigt“ zeigen"), active=e.privat)
        self.privat.connect("toggled", lambda w: setattr(self.e, "privat", w.get_active()))
        self.mehr += self._zeile(_("Privat"), self.privat)
        self.kat = Gtk.Entry(text=", ".join(e.kategorien), placeholder_text=_("mit Komma getrennt"))
        self.kat.get_style_context().add_class("still")
        self.kat.connect("changed", lambda w: setattr(self.e, "kategorien", [k.strip() for k in w.get_text().split(",") if k.strip()]))
        self.mehr += self._zeile(_("Kategorien"), self.kat)

    def _notiz_bauen(self):
        self.notiz = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, accepts_tab=False, left_margin=7, right_margin=7, top_margin=6, bottom_margin=6)
        self.notiz.get_buffer().set_text(self.e.notiz or "")
        r = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True, min_content_height=52, max_content_height=150)
        r.get_style_context().add_class("notizfeld")
        r.add(self.notiz)
        self._zeile(_("Notiz"), r, True)

    def _aufgabe_bauen(self):
        h, e = self.h, self.e
        f = e.faellig
        tag = (f.date() if isinstance(f, dt.datetime) else f) if f else None
        r = Gtk.Box(spacing=5)
        self.tag0 = Datum(h, lokal(f).date() if isinstance(f, dt.datetime) else tag, _("Datum wählen"))
        self.ohne = knopf(symbol="edit-clear-symbolic", tipp=_("Ohne Datum"), klasse="flach", tun=lambda: (self.tag0.setzen(None), self._faellig()))
        r.pack_start(self.tag0, False, False, 0)
        r.pack_start(self.ohne, False, False, 0)
        self._zeile(_("Fällig"), r)
        r = Gtk.Box(spacing=8)
        self.ganz = Gtk.Switch(active=isinstance(f, dt.datetime), valign=Gtk.Align.CENTER)
        lf = lokal(f) if isinstance(f, dt.datetime) else None
        self.uhr0 = Uhrzeit((lf.hour, lf.minute) if lf else (9, 0))
        self.ganz.connect("notify::active", lambda *_a: self._faellig())
        self.tag0.connect("geaendert", lambda *_a: self._faellig())
        self.uhr0.connect("geaendert", lambda *_a: self._faellig())
        r.pack_start(self.ganz, False, False, 0)
        r.pack_start(self.uhr0, False, False, 0)
        self.uhrzeile = self._zeile(_("Uhrzeit"), r)
        self.regel = Wiederholung(h, e.regel.kopie() if e.regel else None, tag or dt.date.today())
        self.regelzeile = self._zeile(C_("Termin", "Wiederholen"), self.regel, True)
        self.wecker = Erinnerungen(h, e.wecker, not isinstance(f, dt.datetime))
        self.weckerzeile = self._zeile(_("Erinnern"), self.wecker, True)
        p = 1 if 0 < e.prio <= 3 else 5 if 3 < e.prio <= 6 else 9 if e.prio else 0
        self.prio = Menuknopf(lambda: [(0, _("Keine")), (9, _("Niedrig")), (5, _("Mittel")), (1, _("Hoch"))], p)
        self.prio.set_halign(Gtk.Align.START)
        self.prio.connect("gewaehlt", lambda _w, n: setattr(self.e, "prio", n))
        self._zeile(_("Priorität"), self.prio)
        self._notiz_bauen()

    def _sichtbar(self):
        if self.aufgabe:
            da = self.tag0.tag is not None
            for z in (self.uhrzeile, self.regelzeile, self.weckerzeile):
                for w in z:
                    w.set_visible(da)
            self.ohne.set_visible(da)
            self.uhr0.set_visible(self.ganz.get_active())
            return
        ganz = self.ganz.get_active()
        self.uhr0.set_visible(not ganz)
        self.uhr1.set_visible(not ganz)
        for w in self.zonenzeile:
            w.set_visible(self.zone_an and not ganz)
        for w in self.mehr:
            w.set_visible(self.mehr_an)
        self.mehr_knopf.set_visible(not self.mehr_an)
        n = (self.tag1.tag - self.tag0.tag).days + 1
        from .text import anz
        self.lang.set_text(anz(n, "%d Tag", "%d Tage") if ganz else dauer(self._spanne()))

    def _mehr(self):
        self.mehr_an = self.zone_an = True
        self._sichtbar()

    # ================================================================ Zeiten
    def _werte(self):
        if self.ganz.get_active():
            return self.tag0.tag, self.tag1.tag + EIN_TAG, True
        z = zone(self.zone) or ortszone()
        b = dt.datetime.combine(self.tag0.tag, dt.time(*self.uhr0.zeit), z)
        e = dt.datetime.combine(self.tag1.tag, dt.time(*self.uhr1.zeit), z)
        return b, e, False

    def _spanne(self):
        """Minuten nach der Wanduhr"""
        return (self.tag1.tag - self.tag0.tag).days * 1440 + (self.uhr1.zeit[0] - self.uhr0.zeit[0]) * 60 + self.uhr1.zeit[1] - self.uhr0.zeit[1]

    def _ende_auf(self, minuten):
        t, m = divmod(self.uhr0.zeit[0] * 60 + self.uhr0.zeit[1] + minuten, 1440)
        self.tag1.setzen(self.tag0.tag + dt.timedelta(days=t))
        self.uhr1.setzen((m // 60, m % 60))

    def _anfang(self, *_a):
        """Der Beginn rückt, die Dauer bleibt"""
        self._ende_auf(max(0, self.spanne))
        self.regel.tag_setzen(self.tag0.tag)
        self._zeit()

    def _ende(self, w):
        if self.ganz.get_active():
            if self.tag1.tag < self.tag0.tag:
                self.tag0.setzen(self.tag1.tag)
        elif self._spanne() < 0:
            if w is self.uhr1:                  # 22:00 bis 6:00 geht über Mitternacht
                self.tag1.setzen(self.tag0.tag + EIN_TAG)
            else:
                self.tag0.setzen(self.tag1.tag)
                if self._spanne() < 0:
                    self.uhr0.setzen(self.uhr1.zeit)
        elif w is self.uhr1 and self._spanne() >= 1440 and self.spanne < 1440:
            self.tag1.setzen(self.tag0.tag)     # doch wieder am selben Tag
            if self._spanne() < 0:
                self.tag1.setzen(self.tag0.tag + EIN_TAG)
        self.spanne = self._spanne()
        self._zeit()

    def _ganz(self):
        if self.ganz.get_active() and self.tag1.tag > self.tag0.tag and self._spanne() < 1440:
            self.tag1.setzen(self.tag0.tag)
        elif not self.ganz.get_active() and self._spanne() <= 0:
            self._ende_auf(self.h.einst["dauer"])
        self.spanne = self._spanne()
        self.wecker.ganztags_setzen(self.ganz.get_active())
        self._zeit()

    def _zeit(self):
        self.e.beginn, self.e.ende, self.e.ganztags = self._werte()
        self._sichtbar()
        self._vorschau()

    def _faellig(self):
        t = self.tag0.tag
        zeit = self.ganz.get_active()
        self.e.ganztags = t is not None and not zeit
        self.e.faellig = None if t is None else mitternacht(t).replace(hour=self.uhr0.zeit[0], minute=self.uhr0.zeit[1]) if zeit else t
        if t:
            self.regel.tag_setzen(t)
        self.wecker.ganztags_setzen(not zeit)
        self._sichtbar()

    # ================================================================ Vorschau, sichern
    def _kalender(self, _w, uid):
        self.e.kal = uid
        self._vorschau()

    def _vorschau(self):
        if self._still or self.aufgabe or self.erledigt:
            return
        e = self.e
        g = self.termin.kopie() if self.termin else neuer_geist(self.h, e.beginn, e.ende, e.ganztags)
        g.titel, g.ort, g.kal, g.farbe, g.ganztags = self.titel.get_text(), e.ort, e.kal, e.farbe, e.ganztags
        g.beginn, g.ende = (e.beginn, e.ende) if e.ganztags else (lokal(e.beginn), lokal(e.ende))
        g.status, g.reise = e.status, e.reise
        self.h.entwurf_zeigen(g if self.neu or (g.beginn, g.ende) != (self.termin.beginn, self.termin.ende) else None, self.termin)

    def _sammeln(self):
        n = self.e
        n.titel = " ".join(self.titel.get_text().split())
        b = self.notiz.get_buffer()
        t = b.get_text(b.get_start_iter(), b.get_end_iter(), False)
        n.notiz = t if t.strip() else ""
        n.regel = self.regel.regel
        n.wecker = [w for w in self.wecker.liste]
        if self.aufgabe:
            if n.faellig is None:
                n.regel, n.wecker = None, []
            return n
        if self.gaeste is not None:
            self.gaeste._dazu(True)
            n.gaeste = self.gaeste.liste
        # Unverändertes behält seine genaue Schreibweise (Zone, Sekunden)
        if not n.ganztags and not self.alt.ganztags and n.beginn == self.alt.beginn and n.ende == self.alt.ende and \
                n.beginn.utcoffset() == self.alt.beginn.utcoffset():
            n.beginn, n.ende = self.alt.beginn, self.alt.ende
        return n

    def melden(self, text):
        self.hinweis.set_text(text)
        self.hinweis.show()

    def sichern(self):
        if self.erledigt:
            return
        n = self._sammeln()
        if self.aufgabe and self.neu and not n.titel:
            self.titel.grab_focus()
            return
        if not n.kal:
            self.melden(_("Es gibt noch keinen Kalender, in den geschrieben werden kann."))
            return
        if self.neu:
            n.titel = n.titel or _("Neuer Termin")
        self.erledigt = True
        self.h.entwurf_zeigen(None)
        self.popdown()
        if self.neu or n.unterschiede(self.alt):
            self.fertig(n, self.alt)

    def verwerfen(self):
        self.erledigt = True
        self.h.entwurf_zeigen(None)
        self.popdown()

    def _taste(self, _w, ev):
        strg = ev.state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.META_MASK)
        if ev.keyval == Gdk.KEY_Escape:
            self.verwerfen()
            return True
        if strg and ev.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_s):
            self.sichern()
            return True
        return False

    def _zu(self, *a):
        """Klick daneben: wie am Mac wird gesichert, ein leerer neuer Termin verschwindet"""
        if not self.erledigt:
            n = self._sammeln()
            self.erledigt = True
            self.h.entwurf_zeigen(None)
            if (n.titel and n.kal) if self.neu else n.unterschiede(self.alt):
                self.fertig(n, self.alt)
        super()._zu(*a)


__all__ = ["Editor", "Entwurf"]
