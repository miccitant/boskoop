"""Liste, Suche und Aufgaben: echte Listenzeilen (auch für den Vorleser), nach Tagen gruppiert."""
import datetime as dt

from gi.repository import Gdk, GLib, Gtk, Pango

from . import malen
from .flaeche import rechteck
from .text import MONATE, _, anz, dauer, tag_lang, tag_mittel, uhr


def etikett(text, *klassen, x=0.0, brechen=False, breite=None):
    e = Gtk.Label(label=text, xalign=x)
    for k in klassen:
        e.get_style_context().add_class(k)
    if brechen:
        e.set_line_wrap(True)
        e.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    else:
        e.set_ellipsize(Pango.EllipsizeMode.END)
    if breite:
        e.set_max_width_chars(breite)
    return e


class Kreis(Gtk.Button):
    """Runder Knopf zum Abhaken in der Farbe der Liste"""

    def __init__(self, farbe, an, g=17):
        super().__init__()
        self.farbe, self.an = malen.rgb(farbe), an
        self.get_style_context().add_class("kreis")
        f = Gtk.DrawingArea()
        f.set_size_request(g, g)
        f.connect("draw", self._malen)
        self.add(f)
        self.set_valign(Gtk.Align.START)
        self.get_accessible().set_name(_("Erledigt") if an else _("Offen"))

    def _malen(self, w, cr):
        g = w.get_allocated_width()
        malen.haken(cr, g / 2, w.get_allocated_height() / 2, g / 2 - 1.2, self.farbe, self.an, 1.6)

    def setzen(self, an):
        self.an = an
        self.queue_draw()


class Strich(Gtk.DrawingArea):
    """Farbiger Streifen vor dem Termin"""

    def __init__(self, farbe, punkt=False):
        super().__init__()
        self.farbe = malen.rgb(farbe)
        self.punkt = punkt
        self.set_size_request(10 if punkt else 4, 10 if punkt else -1)
        if punkt:
            self.set_valign(Gtk.Align.CENTER)
        self.connect("draw", self._malen)

    def _malen(self, _w, cr):
        b, h = self.get_allocated_width(), self.get_allocated_height()
        malen.rund(cr, 0, 0, b, h, b / 2)
        cr.set_source_rgb(*self.farbe)
        cr.fill()


class Zeile(Gtk.ListBoxRow):
    def __init__(self, h, t, tag, mit_datum=False):
        super().__init__()
        self.h, self.t, self.tag = h, t, tag
        box = Gtk.Box(spacing=11)
        self.get_style_context().add_class("termin")
        if t.vorbei and h.einst["vergangenes"] and t.art != "aufgabe":
            self.get_style_context().add_class("vorbei")
        zeit = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        zeit.set_size_request(86 if not mit_datum else 118, -1)
        if mit_datum:
            zeit.pack_start(etikett(tag_mittel(t.erster_tag), "titel"), False, False, 0)
            zeit.pack_start(etikett(_("ganztägig") if t.ganztags else uhr(t.beginn), "klein"), False, False, 0)
        elif t.ganztags:
            zeit.pack_start(etikett(_("ganztägig"), "klein"), False, False, 0)
        elif t.art == "aufgabe":
            zeit.pack_start(etikett(uhr(t.beginn), "uhr"), False, False, 0)
        else:
            anfang, schluss = t.beginn.date() == tag, t.ende.date() == tag or t.letzter_tag == tag
            zeit.pack_start(etikett(uhr(t.beginn) if anfang else "…", "uhr"), False, False, 0)
            zeit.pack_start(etikett(uhr(t.ende) if schluss else "…", "klein"), False, False, 0)
        box.pack_start(zeit, False, False, 0)
        farbe = h.farbe(t)
        if t.art == "aufgabe":
            k = Kreis(farbe, t.erledigt)
            k.connect("clicked", lambda _k: (k.setzen(not k.an), h.abhaken(t)))
            box.pack_start(k, False, False, 0)
        else:
            box.pack_start(Strich(farbe), False, False, 0)
        mitte = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        titel = etikett(t.titel or _("Ohne Titel"), "titel")
        if t.antwort == "DECLINED" or t.status == "abgesagt" or t.erledigt and t.art == "aufgabe":
            a = Pango.AttrList()
            a.insert(Pango.attr_strikethrough_new(True))
            titel.set_attributes(a)
        mitte.pack_start(titel, False, False, 0)
        k = h.daten.kalender.get(t.kal)
        unter = [x for x in ((t.ort or "").replace("\n", ", "), dauer(t.dauer_minuten) if not t.ganztags and t.art == "termin" and
                             t.dauer_minuten else "", k.name if k else "") if x]
        mitte.pack_start(etikett("  ·  ".join(unter), "klein"), False, False, 0)
        mitte.set_valign(Gtk.Align.CENTER)
        box.pack_start(mitte, True, True, 0)
        if t.link and not t.vorbei:
            b = Gtk.Button(label=_("Beitreten"))
            b.get_style_context().add_class("klein-knopf")
            b.set_valign(Gtk.Align.CENTER)
            b.connect("clicked", lambda *_a: h.web(t.link))
            box.pack_end(b, False, False, 0)
        self.add(box)


class Terminliste(Gtk.ListBox):
    """Zeilen mit Tagesüberschriften; ein Klick öffnet die Karte, zwei Klicks den Editor"""

    def __init__(self, h, mit_datum=False, kopf=True):
        super().__init__()
        self.h, self.mit_datum = h, mit_datum
        self.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.set_activate_on_single_click(True)
        self.connect("row-activated", self._klick)
        self.connect("button-press-event", self._maus)
        self.connect("row-selected", lambda _l, z: z is not None and hasattr(z, "t") and h.auswahl_setzen([z.t]))
        if kopf:
            self.set_header_func(self._kopf)

    def _kopf(self, z, davor):
        if davor is not None and davor.tag == z.tag:
            z.set_header(None)
            return
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        if davor is None or (davor.tag.year, davor.tag.month) != (z.tag.year, z.tag.month):
            box.pack_start(etikett("%s %d" % (MONATE[z.tag.month - 1], z.tag.year), "monatskopf"), False, False, 0)
        heute = dt.date.today()
        n = (z.tag - heute).days
        vor = {0: _("Heute"), 1: _("Morgen"), -1: _("Gestern")}.get(n)
        zeile = Gtk.Box(spacing=7)
        zeile.get_style_context().add_class("tageskopf")
        if vor:
            e = etikett(vor, "heute" if n == 0 else "vor")
            zeile.pack_start(e, False, False, 0)
        zeile.pack_start(etikett(tag_lang(z.tag, z.tag.year != heute.year)), False, False, 0)
        f = self.h.feiertag(z.tag)
        if f:
            zeile.pack_start(etikett("·  " + f, "rot"), False, False, 0)
        box.pack_start(zeile, False, False, 0)
        box.show_all()
        z.set_header(box)

    def _klick(self, _l, z):
        if not hasattr(z, "t"):
            return
        a = z.get_allocation()
        self.h.karte_zeigen(z.t, self, rechteck(110, a.y, min(340, a.width - 120), a.height))

    def _maus(self, _w, ev):
        z = self.get_row_at_y(int(ev.y))
        if z is None or not hasattr(z, "t"):
            return False
        if ev.button == 3:
            self.select_row(z)
            self.h.menue(z.t, ev, z.tag, self)
            return True
        if ev.button == 1 and ev.type == Gdk.EventType._2BUTTON_PRESS:
            a = z.get_allocation()
            self.h.bearbeiten(z.t, self, rechteck(110, a.y, min(340, a.width - 120), a.height))
            return True
        return False

    def rect_von(self, t):
        for z in self.get_children():
            if getattr(z, "t", None) is not None and z.t.id == t.id:
                a = z.get_allocation()
                return rechteck(110, a.y, min(340, a.width - 120), a.height)
        return None

    def fuellen(self, paare):
        """paare: [(Tag, Termin)]"""
        for z in self.get_children():
            self.remove(z)
        for tag, t in paare:
            self.add(Zeile(self.h, t, tag, self.mit_datum))
        self.show_all()


def kennzeichen(t):
    return (t.id, t.titel, t.beginn, t.ende, t.ort, t.farbe, t.antwort, t.status, t.erledigt, t.link)


class Liste(Gtk.ScrolledWindow):
    """Was kommt: ab dem gewählten Tag, lädt beim Hinunterrollen nach"""

    def __init__(self, h):
        super().__init__(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.h = h
        self.anker = dt.date.today()
        self.tage_ = 45
        self.stand = None
        self.entwurf = None
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.box.get_style_context().add_class("agenda")
        self.frueher = Gtk.Button(label=_("Frühere Termine zeigen"))
        self.frueher.get_style_context().add_class("flach")
        self.frueher.set_halign(Gtk.Align.CENTER)
        self.frueher.connect("clicked", lambda *_a: (self.setzen(self.anker - dt.timedelta(days=30)), h.titel_neu()))
        self.box.pack_start(self.frueher, False, False, 4)
        self.liste = Terminliste(h)
        self.box.pack_start(self.liste, False, False, 0)
        self.leer = etikett("", "leer", x=0.5)
        self.leer.set_no_show_all(True)
        self.box.pack_start(self.leer, True, True, 60)
        self.add(self.box)
        self.connect("edge-reached", self._rand)
        self.get_vadjustment().connect("value-changed", self._gerollt)

    @property
    def tag(self):
        return self.anker

    def setzen(self, tag, animiert=True):
        self.anker, self.tage_, self.stand = tag, 45, None
        self.neu_laden()
        self.get_vadjustment().set_value(0)

    def erster(self):
        return self.anker

    def blaettern(self, r):
        self.setzen(self.anker + dt.timedelta(days=7 * r))
        self.h.titel_neu()

    def titel(self):
        return "%s %d" % (MONATE[self.anker.month - 1], self.anker.year)

    def _rand(self, _w, seite):
        if seite == Gtk.PositionType.BOTTOM and self.tage_ < 800:
            self.tage_ += 60
            GLib.idle_add(self.neu_laden)

    def _gerollt(self, _a):
        self.h.karten_zu()

    def neu_laden(self):
        if not self.get_mapped() and self.stand is not None:
            self.stand = None
            return False
        bis = self.anker + dt.timedelta(days=self.tage_)
        paare = []
        for t in self.h.eintraege(self.anker, bis):
            d = max(t.erster_tag, self.anker)
            ende = min(t.letzter_tag, bis - dt.timedelta(days=1))
            if t.art == "feiertag" and t.kal == "feiertage":
                continue                # steht in der Überschrift
            while d <= ende:
                paare.append((d, t))
                d += dt.timedelta(days=1)
                if len(paare) > 1500:
                    break
        paare.sort(key=lambda x: (x[0], x[1].erster_tag < x[0] and not x[1].als_balken, x[1].ordnung))
        stand = [(d, kennzeichen(t)) for d, t in paare]
        if stand == self.stand:
            return False
        self.stand = stand
        self.liste.fuellen(paare)
        self.leer.set_visible(not paare)
        self.leer.set_text(_("Keine Termine bis %s") % tag_lang(bis) if self.h.daten.geladen(self.anker, bis) else _("Lädt noch …"))
        return False

    def rect_von(self, t):
        return self.liste.rect_von(t)

    @property
    def karten_ort(self):
        return self.liste

    def hin(self, t):
        r = self.liste.rect_von(t)
        if r:
            self.get_vadjustment().set_value(max(0, r.y - 60))

    def abbrechen(self):
        return False

    def zoomen(self, f, y=None):
        pass


class Suche(Gtk.ScrolledWindow):
    """Suchergebnisse: zuerst was kommt, darunter was war"""

    def __init__(self, h):
        super().__init__(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.h = h
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.get_style_context().add_class("agenda")
        self.kopf = etikett("", "leer", x=0.5)
        self.kommt, self.war = Terminliste(h, True, False), Terminliste(h, True, False)
        self.k_kopf, self.w_kopf = etikett(_("Kommende"), "monatskopf"), etikett(_("Vergangene"), "monatskopf")
        for w in (self.kopf, self.k_kopf, self.kommt, self.w_kopf, self.war):
            box.pack_start(w, False, False, 4 if w is self.kopf else 0)
        self.add(box)
        for li in (self.kommt, self.war):
            li.connect("row-activated", lambda _l, z: self.h.gefunden(z.t))
        self.nummer = 0

    def suchen(self, text):
        self.nummer += 1
        n = self.nummer

        def da(erg):
            if n != self.nummer:
                return
            auf = [t for k in self.h.daten.liste_aufgaben.values() for t in k if text.casefold() in (t.titel + " " + (t.notiz or "")).casefold()]
            erg = erg + [t for t in auf if t.beginn is not None]
            kommt = [t for t in erg if not t.vorbei]
            war = sorted((t for t in erg if t.vorbei), key=lambda t: t.ordnung, reverse=True)
            self.kommt.fuellen([(t.erster_tag, t) for t in kommt[:200]])
            self.war.fuellen([(t.erster_tag, t) for t in war[:200]])
            self.kopf.set_text(anz(len(erg), "%d Treffer", "%d Treffer") if erg else _("Nichts gefunden für „%s“") % text)
            self.k_kopf.set_visible(bool(kommt))
            self.w_kopf.set_visible(bool(war))
        self.h.daten.suchen(text, da)


# ==================================================================== Aufgaben
class Aufgaben(Gtk.ScrolledWindow):
    def __init__(self, h):
        super().__init__(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.h = h
        self.entwurf = None
        self.stand = None
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.box.get_style_context().add_class("agenda")
        oben = Gtk.Box(spacing=8)
        oben.get_style_context().add_class("neuzeile")
        self.eingabe = Gtk.Entry(placeholder_text=_("Neue Aufgabe, zum Beispiel „Müll rausbringen morgen 18 Uhr“"))
        self.eingabe.connect("activate", self._neu)
        oben.pack_start(self.eingabe, True, True, 0)
        self.wahl = Gtk.ComboBoxText()
        self.wahl.set_tooltip_text(_("Liste"))
        oben.pack_start(self.wahl, False, False, 0)
        self.box.pack_start(oben, False, False, 0)
        self.liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.liste.set_header_func(self._kopf)
        self.liste.connect("row-activated", self._oeffnen)
        self.box.pack_start(self.liste, False, False, 0)
        self.leer = etikett(_("Alles erledigt."), "leer", x=0.5)
        self.leer.set_no_show_all(True)
        self.box.pack_start(self.leer, False, False, 50)
        self.schalter = Gtk.Button()
        self.schalter.get_style_context().add_class("flach")
        self.schalter.set_halign(Gtk.Align.CENTER)
        self.schalter.connect("clicked", self._erledigte)
        self.box.pack_start(self.schalter, False, False, 10)
        self.add(self.box)

    @property
    def tag(self):
        return dt.date.today()

    def setzen(self, tag, animiert=True):
        self.neu_laden()

    def erster(self):
        return dt.date.today()

    def blaettern(self, r):
        pass

    def titel(self):
        return _("Aufgaben")

    def abbrechen(self):
        return False

    def zoomen(self, f, y=None):
        pass

    def hin(self, t):
        pass

    @property
    def karten_ort(self):
        return self.liste

    def rect_von(self, t):
        for z in self.liste.get_children():
            if z.t.id == t.id:
                a = z.get_allocation()
                return rechteck(20, a.y, min(300, a.width - 40), a.height)
        return None

    def _erledigte(self, *_a):
        self.h.einst["erledigte"] = not self.h.einst["erledigte"]
        self.stand = None
        self.neu_laden()

    @staticmethod
    def gruppe(t):
        if t.erledigt:
            return 5
        if t.faellig is None:
            return 4
        n = (t.erster_tag - dt.date.today()).days
        if n < 0 or n == 0 and not t.ganztags and t.vorbei:
            return 0
        return 1 if n == 0 else 2 if n <= 7 else 3

    def _kopf(self, z, davor):
        g = self.gruppe(z.t)
        if davor is not None and self.gruppe(davor.t) == g:
            z.set_header(None)
            return
        e = etikett((_("Überfällig"), _("Heute"), _("Die nächsten 7 Tage"), _("Später"), _("Ohne Datum"), _("Erledigt"))[g], "gruppe",
                    *(["rot"] if g == 0 else []))
        e.show()
        z.set_header(e)

    def _neu(self, *_a):
        text = self.eingabe.get_text().strip()
        if text:
            self.h.aufgabe_neu(text, self.wahl.get_active_id())
            self.eingabe.set_text("")

    def _oeffnen(self, _l, z):
        a = z.get_allocation()
        self.h.bearbeiten(z.t, self.liste, rechteck(20, a.y, min(300, a.width - 40), a.height))

    def neu_laden(self):
        d = self.h.daten
        listen = [k for k in d.kalender.values() if k.aufgaben and k.schreibbar]
        std = d.standard("Task List")
        soll = [(k.uid, k.name) for k in listen]
        if getattr(self, "_wahl", None) != soll:
            alt = self.wahl.get_active_id()
            self._wahl = soll
            self.wahl.remove_all()
            for u, n in soll:
                self.wahl.append(u, n)
            self.wahl.set_active_id(alt if alt in [s[0] for s in soll] else std.uid if std else None)
        self.wahl.set_visible(len(soll) > 1)
        alle = d.aufgaben(self.h.einst["erledigte"])
        alle.sort(key=self.gruppe)
        stand = [(kennzeichen(t), t.prio, t.faellig, t.notiz, self.h.farbe(t)) for t in alle]
        fertige = sum(t.erledigt for li in d.liste_aufgaben.values() for t in li)
        self.schalter.set_label(_("Erledigte ausblenden") if self.h.einst["erledigte"] else anz(fertige, "%d erledigte zeigen", "%d erledigte zeigen"))
        self.schalter.set_visible(bool(fertige))
        if stand == self.stand:
            return
        self.stand = stand
        for z in self.liste.get_children():
            self.liste.remove(z)
        for t in alle:
            self.liste.add(self._zeile(t))
        self.liste.show_all()
        self.leer.set_visible(not alle)

    def _zeile(self, t):
        z = Gtk.ListBoxRow()
        z.t = t
        z.get_style_context().add_class("termin")
        box = Gtk.Box(spacing=11)
        k = Kreis(self.h.farbe(t), t.erledigt)

        def ab(_k):
            k.setzen(not k.an)
            # kurz stehen lassen: man soll sehen, dass es geklappt hat
            GLib.timeout_add(260 if malen.bewegung() else 1, lambda: self.h.abhaken(t) and False)
        k.connect("clicked", ab)
        box.pack_start(k, False, False, 0)
        m = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        oben = Gtk.Box(spacing=5)
        if t.prio and t.prio <= 5:
            oben.pack_start(etikett("!!!" if t.prio <= 3 else "!!", "rot"), False, False, 0)
        e = etikett(t.titel or _("Ohne Titel"), "titel")
        if t.erledigt:
            z.get_style_context().add_class("vorbei")
            a = Pango.AttrList()
            a.insert(Pango.attr_strikethrough_new(True))
            e.set_attributes(a)
        oben.pack_start(e, False, True, 0)
        m.pack_start(oben, False, False, 0)
        teile = []
        if t.faellig is not None:
            n = (t.erster_tag - dt.date.today()).days
            w = {0: _("Heute"), 1: _("Morgen"), -1: _("Gestern")}.get(n) or tag_mittel(t.erster_tag)
            teile.append(w + (", " + uhr(t.faellig) if not t.ganztags else ""))
        if t.serie:
            teile.append(_("wiederholt sich"))
        if t.notiz:
            teile.append(t.notiz.strip().split("\n")[0][:80])
        kal = self.h.daten.kalender.get(t.kal)
        if kal and len(getattr(self, "_wahl", ())) > 1:
            teile.append(kal.name)
        if teile:
            u = etikett("  ·  ".join(teile), "klein", *(["rot"] if self.gruppe(t) == 0 else []))
            m.pack_start(u, False, False, 0)
        m.set_valign(Gtk.Align.CENTER)
        box.pack_start(m, True, True, 0)
        z.add(box)
        return z
