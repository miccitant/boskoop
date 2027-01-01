"""Das Fenster: links die Unterhaltungen, rechts der Verlauf mit Sprechblasen und dem Feld zum Schreiben."""
import time

from gi.repository import Gdk, Gio, GLib, Gtk, Pango

from . import daten, dienst
from .blasen import Blase, Kopf, foto
from .koppeln import Koppeln
from .text import _, NAME, anz

PORTION = 60        # so viele Nachrichten zeigt der Verlauf auf einmal, ältere beim Hochrollen


def bewegung():
    return Gtk.Settings.get_default().get_property("gtk-enable-animations")


class Zeile(Gtk.ListBoxRow):
    """Eine Unterhaltung in der Liste"""

    def __init__(self, fenster, u):
        super().__init__()
        self.fenster, self.u = fenster, None
        feld = Gtk.EventBox(visible_window=False)
        h = Gtk.Box(spacing=8)
        feld.add(h)
        self.punkt = Gtk.DrawingArea(valign=Gtk.Align.CENTER)
        self.punkt.set_size_request(10, 10)
        self.punkt.connect("draw", self._punkt)
        h.pack_start(self.punkt, False, False, 0)
        self.kopf = Kopf(42)
        h.pack_start(self.kopf, False, False, 0)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1, valign=Gtk.Align.CENTER)
        oben = Gtk.Box(spacing=6)
        self.name, self.wann, self.text = Gtk.Label(xalign=0), Gtk.Label(xalign=1), Gtk.Label(xalign=0, yalign=0)
        self.name.set_ellipsize(Pango.EllipsizeMode.END)
        self.name.get_style_context().add_class("name")
        self.wann.get_style_context().add_class("klein")
        self.text.get_style_context().add_class("klein")
        self.text.set_line_wrap(True)
        self.text.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.text.set_lines(2)
        self.text.set_ellipsize(Pango.EllipsizeMode.END)
        self.text.set_max_width_chars(20)
        oben.pack_start(self.name, True, True, 0)
        oben.pack_end(self.wann, False, False, 0)
        v.pack_start(oben, False, False, 0)
        v.pack_start(self.text, False, False, 0)
        h.pack_start(v, True, True, 0)
        self.add(feld)
        feld.connect("button-press-event", self._maus)
        self.setzen(u)
        self.show_all()

    def _punkt(self, w, cr):
        if self.u.neu:
            f = w.get_style_context().lookup_color("post_blau")[1]
            cr.set_source_rgb(f.red, f.green, f.blue)
            cr.arc(5, 5, 4.5, 0, 6.2832)
            cr.fill()

    def setzen(self, u):
        self.u = u
        self.name.set_text(u.name)
        self.wann.set_text(daten.kurz(u.zeit))
        entwurf = self.fenster.entwuerfe.get(u.key)
        self.text.set_text(_("Entwurf: %s") % " ".join(entwurf.split()) if entwurf and self.fenster.key != u.key else
                           u.vorschau or _("Nachricht ohne Text"))
        self.kopf.setzen(u.name, u.gruppe, self.fenster.foto_fuer(u))
        self.punkt.queue_draw()
        neu = anz(u.neu, "%d neue Nachricht", "%d neue Nachrichten") if u.neu else ""
        self.get_accessible().set_name(", ".join(t for t in (u.name, neu, u.vorschau) if t))

    def _maus(self, _w, ev):
        if ev.button == 3:
            self.fenster.menue(self.u, ev)
            return True
        return False


class Fenster(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=NAME)
        self.app, self.einst = app, app.einst
        self.us = []                # alle Unterhaltungen, neueste zuerst
        self.zeilen = {}            # Schlüssel -> Zeile
        self.key = None             # offene Unterhaltung; None: keine oder neue Nachricht
        self.neu_an = None          # neue Nachricht: (Name, Adresse), sobald gewählt
        self.neue = False           # wird gerade eine neue Nachricht geschrieben?
        self.entwuerfe = {}
        self.unterwegs = {}         # Schlüssel oder Adresse -> eben geschriebene Texte
        self.stand = {}
        self.fotos = {}             # Adresse -> Bild oder None
        self.menge = PORTION
        self.gezeigt = []           # was im Verlauf steht, zum Vergleichen
        self.am_ende = True
        self.warte_auf = None       # Nachricht, die gezeigt werden soll, sobald sie geladen ist
        self._liest = self._nochmal = False
        self._suchrunde = 0
        self._waehlt = False
        self._uhr = 0
        self.dienst = None
        self._verbunden_um = self._entsperrt = 0
        self.get_style_context().add_class("nachrichten")
        g = self.einst.get("groesse", [900, 620])
        schirm = self.get_display().get_primary_monitor() or self.get_display().get_monitor(0)
        platz = schirm.get_workarea() if schirm else None
        if platz and platz.width > 300:
            g = [min(g[0], platz.width), min(g[1], platz.height)]
        self.set_default_size(*g)
        self.set_size_request(620, 400)
        if self.einst.get("voll"):
            self.maximize()
        self._bauen()
        self._aktionen()
        self.connect("delete-event", lambda *_a: self.schliessen() or True)
        self.connect("notify::is-active", lambda *_a: self._gelesen())
        self.connect("key-press-event", self._taste)
        self.show_all()
        self.banner.hide()
        self.melde.hide()
        self.an_zeile.hide()
        self.seiten.set_visible_child_name("warten")
        if dienst.eingerichtet() and dienst.befehl():
            self.verbinden()
        else:
            self.einrichten()

    # ================================================================ Aufbau
    def _knopf(self, symbol, tipp, aktion):
        k = Gtk.Button.new_from_icon_name(symbol, Gtk.IconSize.BUTTON)
        k.set_tooltip_text(tipp)
        k.set_action_name(aktion)
        k.set_focus_on_click(False)
        k.set_valign(Gtk.Align.CENTER)
        k.get_accessible().set_name(tipp)
        return k

    def _bauen(self):
        self.seiten = Gtk.Stack()
        if bewegung():
            self.seiten.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
            self.seiten.set_transition_duration(140)
        self.add(self.seiten)
        self.koppeln = Koppeln(self._gekoppelt)
        self.seiten.add_named(self.koppeln, "koppeln")
        w = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, valign=Gtk.Align.CENTER)
        s = Gtk.Spinner()
        s.set_size_request(28, 28)
        s.start()
        w.pack_start(s, False, False, 0)
        w.pack_start(Gtk.Label(label=_("Nachrichten werden geladen …")), False, False, 0)
        self.seiten.add_named(w, "warten")
        mitte = Gtk.Box()
        self.seiten.add_named(mitte, "chats")

        # ------------------------------------------------ links
        links = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        links.get_style_context().add_class("links")
        links.set_size_request(290, -1)
        oben = Gtk.Box(spacing=6)
        oben.get_style_context().add_class("oben")
        self.suche = Gtk.SearchEntry()
        self.suche.set_placeholder_text(_("Suchen"))
        self.suche.connect("search-changed", lambda *_a: self._gesucht())
        self.suche.connect("stop-search", lambda *_a: (self.suche.set_text(""), self.eingabe.grab_focus()))
        oben.pack_start(self.suche, True, True, 0)
        oben.pack_end(self._knopf("document-edit-symbolic", _("Neue Nachricht (⌘N)"), "win.neu"), False, False, 0)
        links.pack_start(oben, False, False, 0)
        rollen = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.oben = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=3, min_children_per_line=3,
                                homogeneous=True)
        self.oben.get_style_context().add_class("angeheftet")
        v.pack_start(self.oben, False, False, 0)
        self.liste = Gtk.ListBox()
        self.liste.set_sort_func(lambda a, b: (a.u.zeit < b.u.zeit) - (a.u.zeit > b.u.zeit))
        self.liste.set_filter_func(self._passt)
        self.liste.connect("row-selected", self._gewaehlt)
        self.leer = Gtk.Label(label=_("Noch keine Nachrichten.\nNeue erscheinen hier von selbst."))
        self.leer.set_justify(Gtk.Justification.CENTER)
        self.leer.set_margin_top(40)
        self.leer.get_style_context().add_class("blass")
        self.leer.show()
        self.liste.set_placeholder(self.leer)
        v.pack_start(self.liste, True, True, 0)
        rollen.add(v)
        links.pack_start(rollen, True, True, 0)
        self.banner = Gtk.Box(spacing=8)
        self.banner.get_style_context().add_class("banner")
        self.banner_text = Gtk.Label(xalign=0)
        self.banner_text.set_line_wrap(True)
        self.banner_text.set_max_width_chars(20)
        self.banner_knopf = Gtk.Button(valign=Gtk.Align.CENTER)
        self.banner_knopf.connect("clicked", lambda *_a: self.banner_tun())
        self.banner_tun = lambda: None
        self.banner.pack_start(self.banner_text, True, True, 0)
        self.banner.pack_end(self.banner_knopf, False, False, 0)
        links.pack_end(self.banner, False, False, 0)
        mitte.pack_start(links, False, False, 0)

        # ------------------------------------------------ rechts
        rechts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        rechts.get_style_context().add_class("rechts")
        mitte.pack_start(rechts, True, True, 0)
        self.kopfzeile = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.kopfzeile.get_style_context().add_class("kopfzeile")
        self.kopf = Kopf(34)
        self.titel = Gtk.Label()
        self.titel.set_ellipsize(Pango.EllipsizeMode.END)
        self.titel.get_style_context().add_class("klein-titel")
        self.kopfzeile.pack_start(self.kopf, False, False, 0)
        self.kopfzeile.pack_start(self.titel, False, False, 0)
        rechts.pack_start(self.kopfzeile, False, False, 0)
        self.an_zeile = Gtk.Box(spacing=6)
        self.an_zeile.get_style_context().add_class("kopfzeile")
        l = Gtk.Label(label=_("An:"))
        l.get_style_context().add_class("blass")
        self.an_zeile.pack_start(l, False, False, 0)
        self.an = Gtk.Entry(has_frame=False)
        self.an.set_placeholder_text(_("Name, Telefonnummer oder E-Mail"))
        self.an.connect("changed", self._an_getippt)
        self.an.connect("activate", lambda *_a: self._an_bestaetigt())
        self.an.connect("key-press-event", self._an_taste)
        self.an_zeile.pack_start(self.an, True, True, 0)
        rechts.pack_start(self.an_zeile, False, False, 0)
        # Kein GtkPopover: der nähme dem Feld beim Tippen die Tasten weg
        ueber = Gtk.Overlay()
        rechts.pack_start(ueber, True, True, 0)
        self.rollen = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.verlauf = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.verlauf.get_style_context().add_class("verlauf")
        self.verlauf.set_valign(Gtk.Align.END)
        self.rollen.add(self.verlauf)
        ueber.add(self.rollen)
        adj = self.rollen.get_vadjustment()
        adj.connect("changed", self._hoehe)
        adj.connect("value-changed", self._gerollt)
        self._hoch_alt = 0
        self.treffer = Gtk.ListBox(valign=Gtk.Align.START)
        self.treffer.get_style_context().add_class("treffer")
        self.treffer.set_margin_start(38)
        self.treffer.set_margin_end(38)
        self.treffer.connect("row-activated", lambda _l, z: self._an_gewaehlt(*z.wer))
        self.treffer.set_no_show_all(True)
        ueber.add_overlay(self.treffer)
        self.nichts = Gtk.Label(label=_("Keine Unterhaltung ausgewählt"))
        self.nichts.get_style_context().add_class("blass")
        self.nichts.set_no_show_all(True)
        self.nichts.set_halign(Gtk.Align.CENTER)
        self.nichts.set_valign(Gtk.Align.CENTER)
        ueber.add_overlay(self.nichts)
        ueber.set_overlay_pass_through(self.nichts, True)
        self.melde = Gtk.Label(xalign=0.5)
        self.melde.set_line_wrap(True)
        self.melde.get_style_context().add_class("melde")
        rechts.pack_start(self.melde, False, False, 0)
        unten = Gtk.Box(spacing=8)
        unten.get_style_context().add_class("unten")
        rahmen = Gtk.Box()
        rahmen.get_style_context().add_class("schreibfeld")
        r = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vscrollbar_policy=Gtk.PolicyType.EXTERNAL, propagate_natural_height=True, max_content_height=130)
        self.eingabe = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, accepts_tab=False)
        self.eingabe.set_valign(Gtk.Align.CENTER)
        self.eingabe.get_accessible().set_name(_("Nachricht"))
        self.eingabe.connect("key-press-event", self._schreibtaste)
        self.eingabe.connect("draw", self._platzhalter)
        self.eingabe.get_buffer().connect("changed", lambda *_a: self._bedienbar())
        r.add(self.eingabe)
        rahmen.pack_start(r, True, True, 0)
        smiley = Gtk.Button.new_from_icon_name("face-smile-symbolic", Gtk.IconSize.BUTTON)
        smiley.set_relief(Gtk.ReliefStyle.NONE)
        smiley.set_tooltip_text(_("Emoji"))
        smiley.get_accessible().set_name(_("Emoji"))
        smiley.set_valign(Gtk.Align.END)
        smiley.set_focus_on_click(False)
        smiley.connect("clicked", lambda *_a: self.eingabe.is_sensitive() and (
            self.eingabe.grab_focus(), self.eingabe.emit("insert-emoji")))
        rahmen.pack_end(smiley, False, False, 0)
        unten.pack_start(rahmen, True, True, 0)
        self.senden_knopf = self._knopf("go-up-symbolic", _("Senden (⏎)"), "win.senden")
        self.senden_knopf.get_style_context().add_class("senden")
        self.senden_knopf.set_valign(Gtk.Align.END)
        unten.pack_end(self.senden_knopf, False, False, 0)
        self.unten = unten
        rechts.pack_end(unten, False, False, 0)

    def _aktionen(self):
        self.aktion = {}
        for name, tun in (("neu", self.neu), ("senden", self.senden), ("suchen", self._suchen), ("schliessen", self.schliessen),
                          ("loeschen", lambda: self.loeschen(self.offen())), ("anheften", lambda: self.anheften(self.offen())),
                          ("adresse", lambda: self._kopieren((self.offen().an or [""])[0])),
                          ("naechste", lambda: self._blaettern(1)), ("vorige", lambda: self._blaettern(-1)),
                          ("verbinden", self.neu_verbinden), ("entfernen", self.entfernen)):
            a = Gio.SimpleAction.new(name, None)
            a.connect("activate", lambda _a, _p, t=tun: t())
            self.add_action(a)
            self.aktion[name] = a

    # ================================================================ Dienst
    def einrichten(self):
        if self.dienst:
            self.dienst.zu()
            self.dienst = None
        self.seiten.set_visible_child_name("koppeln")
        self.koppeln.anfangen()
        self._bedienbar()

    def _gekoppelt(self):
        """Gleich nach dem Koppeln: Codes kopieren und Kontaktfotos sind an, beides steht in den Einstellungen"""
        self.verbinden()

        def versuch(n=0):
            def da(_e, fehler):
                if fehler and n < 10 and self.dienst:
                    GLib.timeout_add(1500, lambda: versuch(n + 1) and False)
            if self.dienst:
                self.dienst.ruf("SetOtpAutocopy", GLib.Variant("(b)", (True,)), da)
        versuch()

    def verbinden(self):
        if not self.dienst:
            self.dienst = dienst.Dienst(self.lesen, self.stand_lesen, self._dienst_weg)
        if not self.us:
            self.seiten.set_visible_child_name("warten")
        self.stand_lesen()
        self.lesen()

    def _dienst_weg(self):
        """Beendet sich bei einem Update selbst und kommt wieder; sonst ruft ihn der nächste Aufruf"""
        self.stand = {}
        self._banner_zeigen()
        GLib.timeout_add_seconds(4, lambda: bool(self.dienst and not self.stand and self.stand_lesen()))

    def stand_lesen(self):
        def da(e, fehler):
            if not self.dienst:
                return
            if fehler:
                self.stand = {"fehler": str(fehler)}
            elif isinstance(e, dict):
                fotos = self.stand.get("contact_photos")
                war_da = self.stand.get("map")
                self.stand = e
                if not self.einst.get("fotos") and e.get("contact_photos") is False:
                    self.einst.set("fotos", True)       # Kontaktfotos sind einfach da; auch wer vorher schon gekoppelt hatte
                    self.dienst.ruf("SetContactPhotos", GLib.Variant("(b)", (True,)))
                if bool(e.get("contact_photos")) != bool(fotos) or (e.get("pbap") and not war_da):
                    self.fotos = {a: b for a, b in self.fotos.items() if b} if e.get("contact_photos") else {}
                    self._zeilen_zeigen()
            self._banner_zeigen()
            self._bedienbar()
            self.app.stand_geaendert()
        self.dienst.ruf_json("GetStatus", None, da, 15)

    def lesen(self):
        """Alles neu holen; kommt währenddessen noch etwas, danach gleich noch einmal"""
        if not self.dienst:
            return
        if self._liest:
            self._nochmal = True
            return
        self._liest = True

        def da(e, fehler):
            self._liest = False
            if not self.dienst:
                return
            if self._nochmal:
                self._nochmal = False
                GLib.timeout_add(150, lambda: self.lesen() and False)
            if fehler is None:
                self.bekommen(daten.lesen(e))
            elif not self.us:
                GLib.timeout_add_seconds(3, lambda: self.lesen() and False)
                self._banner_zeigen()
            if self.seiten.get_visible_child_name() == "warten":
                self.seiten.set_visible_child_name("chats")
                self.eingabe.grab_focus()
        self.dienst.ruf_json("ListThreads", GLib.Variant("(u)", (1000,)), da, 25)

    def bekommen(self, us):
        self.us = us
        nach = {u.key: u for u in us}
        # BlueFerry fasst Unterhaltungen zusammen, sobald es die Kontakte kennt: dann heißt die offene anders
        if self.key and self.key not in nach:
            u = next((u for u in us if self.key in u.weitere), None)
            if u and self.key in self.entwuerfe:
                self.entwuerfe[u.key] = self.entwuerfe.pop(self.key)
            if u and self.key in self.unterwegs:
                self.unterwegs[u.key] = self.unterwegs.pop(self.key)
            self.key = u.key if u else None
        for k, liste in list(self.unterwegs.items()):
            u = nach.get(k) or next((u for u in us if k in u.an), None)
            if u:
                bleibt = [t for t in liste if self._wie_oft(u, t.text) <= t.vorher]
                self.unterwegs[k] = bleibt
                if self.neue and self.neu_an and self.neu_an[1] == k and len(bleibt) < len(liste):
                    self._neu_ende()        # die neue Nachricht ist draußen: ihre Unterhaltung zeigen
                    self.key = u.key
        self._zeilen_zeigen()
        if self.warte_auf:
            self.zeige_nachricht(self.warte_auf, nochmal=False)
        elif not self.key and not self.neue and us:
            letzte = self.einst.get("letzte")
            self.oeffnen(letzte if letzte in nach else us[0].key)
        else:
            self._verlauf_zeigen()
        self._gelesen()
        self._bedienbar()
        self.app.zahl_zeigen(sum(u.neu for u in us))

    @staticmethod
    def _wie_oft(u, text):
        return sum(1 for t in u.texte if t.von_mir and t.text.strip() == text.strip())

    def foto_fuer(self, u):
        if u.gruppe or not u.an or not self.stand.get("contact_photos"):
            return None
        a = u.an[0]
        if a not in self.fotos:
            self.fotos[a] = None

            def da(roh, fehler):
                if fehler is None and roh:
                    b = foto(bytes(roh))
                    if b:
                        self.fotos[a] = b
                        self._zeilen_zeigen()
                        self._kopf_zeigen()
            self.dienst.ruf("GetContactPhoto", GLib.Variant("(s)", (a,)), da)
        return self.fotos[a]

    def _banner_zeigen(self):
        s, knopf = self.stand, None
        t = ""
        if s.get("fehler"):
            t, knopf, tun = _("BlueFerry antwortet gerade nicht."), _("Nochmal"), lambda: (self.stand_lesen(), self.lesen())
        elif not s:
            tun = None
        elif s.get("api_version") not in (None, dienst.FASSUNG):
            t, tun = _("Diese Fassung von BlueFerry ist zu neu für boskoop. Ein Update von boskoop hilft."), None
        elif s.get("storage_state") == "locked":
            if not self._entsperrt:         # beim Öffnen einmal von selbst; der Knopf bleibt, falls jemand abbricht
                self._entsperrt = 1
                self._entsperren()
            t, knopf, tun = _("Der Verlauf ist noch gesperrt."), _("Entsperren"), self._entsperren
        elif not s.get("map"):
            if not self._verbunden_um or (self.is_active() and time.monotonic() - self._verbunden_um > 60):
                self.neu_verbinden()        # von selbst, höchstens einmal in der Minute
            if s.get("initializing") or s.get("phone_reconnect_state") == "connecting" or \
                    time.monotonic() - self._verbunden_um < 15:
                t, tun = _("Verbinde mit dem iPhone …"), None
            else:
                t, knopf, tun = _("Das iPhone ist nicht in der Nähe oder Bluetooth ist aus."), _("Verbinden"), self.neu_verbinden
        else:
            tun = None
        self.banner.set_visible(bool(t))
        if t:
            self.banner_text.set_text(t)
            self.banner.show_all()
            self.banner_knopf.set_visible(bool(knopf))
            if knopf:
                self.banner_knopf.set_label(knopf)
                self.banner_tun = tun

    def _entsperren(self):
        self.dienst.ruf("UnlockStorage", None, lambda *_a: self.dienst and (self.stand_lesen(), self.lesen()), 135)

    def neu_verbinden(self):
        if self.dienst:
            self.banner_text.set_text(_("Verbinde mit dem iPhone …"))
            self.banner_knopf.hide()
            self._verbunden_um = time.monotonic()
            self.dienst.ruf("ReconnectPhone", None, lambda *_a: GLib.timeout_add_seconds(
                16, lambda: bool(self.dienst and self.stand_lesen())))

    # ================================================================ Liste
    def offen(self):
        return next((u for u in self.us if u.key == self.key), None)

    def _passt(self, z):
        worte = self.suche.get_text().casefold().split()
        return z.u.passt(worte) if worte else not z.u.oben

    def _zeilen_zeigen(self):
        da = set()
        for u in self.us:
            da.add(u.key)
            z = self.zeilen.get(u.key)
            if z:
                z.setzen(u)
                z.changed()
            else:
                z = self.zeilen[u.key] = Zeile(self, u)
                self.liste.add(z)
        for k in [k for k in self.zeilen if k not in da]:
            self.zeilen.pop(k).destroy()
        for k in self.oben.get_children():
            k.destroy()
        oben = [] if self.suche.get_text().strip() else [u for u in self.us if u.oben]
        for u in oben:
            self.oben.add(self._rund(u))
        self.oben.show_all()
        self.oben.set_visible(bool(oben))
        self.liste.invalidate_filter()
        self._auswahl_zeigen()

    def _rund(self, u):
        """Angeheftete stehen wie am Mac groß und rund über der Liste"""
        k = Gtk.Button()
        ctx = k.get_style_context()
        ctx.add_class("rund")
        if u.key == self.key:
            ctx.add_class("gewaehlt")
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        kopf = Kopf(60)
        kopf.setzen(u.name, u.gruppe, self.foto_fuer(u))
        v.pack_start(kopf, False, False, 0)
        l = Gtk.Label(label=("● " if u.neu else "") + u.name.split(" ")[0])
        l.set_ellipsize(Pango.EllipsizeMode.END)
        l.set_max_width_chars(9)
        v.pack_start(l, False, False, 0)
        k.add(v)
        k.set_tooltip_text(u.name)
        k.set_focus_on_click(False)
        k.connect("clicked", lambda *_a: self.oeffnen(u.key))
        k.connect("button-press-event", lambda _w, ev: ev.button == 3 and (self.menue(u, ev) or True))
        return k

    def _auswahl_zeigen(self):
        self._waehlt = True
        z = self.zeilen.get(self.key)
        if z and z.get_child_visible():
            self.liste.select_row(z)
        else:
            self.liste.unselect_all()
        self._waehlt = False

    def _gewaehlt(self, _l, z):
        if z and not self._waehlt and (z.u.key != self.key or self.neue):
            self.oeffnen(z.u.key)

    def _gesucht(self):
        self._zeilen_zeigen()
        self.leer.set_text(_("Nichts gefunden") if self.suche.get_text().strip() else
                           _("Noch keine Nachrichten.\nNeue erscheinen hier von selbst."))

    def _suchen(self):
        self.suche.grab_focus()

    def _blaettern(self, um):
        sicht = [u for u in self.us if u.oben] + [u for u in self.us if not u.oben]
        i = next((i for i, u in enumerate(sicht) if u.key == self.key), None)
        if sicht:
            self.oeffnen(sicht[0 if i is None else max(0, min(len(sicht) - 1, i + um))].key)

    def menue(self, u, ev):
        m = Gtk.Menu()
        for name, tun in ((_("Nicht mehr anheften") if u.oben else _("Anheften"), lambda: self.anheften(u)),
                          (_("Adresse kopieren"), (lambda: self._kopieren(u.an[0])) if u.an and not u.gruppe else None),
                          (None, None), (_("Unterhaltung löschen …"), lambda: self.loeschen(u))):
            e = Gtk.MenuItem(label=name) if name else Gtk.SeparatorMenuItem()
            if name:
                e.set_sensitive(tun is not None)
                e.connect("activate", lambda _e, t=tun: t())
            m.append(e)
        m.attach_to_widget(self, None)
        m.show_all()
        m.popup_at_pointer(ev)

    # ================================================================ Unterhaltung zeigen
    def _entwurf_merken(self):
        k = self.key
        if k and not self.neue:
            t = self.geschrieben()
            if t.strip():
                self.entwuerfe[k] = t
            else:
                self.entwuerfe.pop(k, None)

    def oeffnen(self, key):
        self._entwurf_merken()
        alt = self.zeilen.get(self.key)
        self._neu_ende()
        self.key = key
        if alt:
            alt.setzen(alt.u)
        self.menge, self.gezeigt, self.am_ende = PORTION, [], True
        for k in self.verlauf.get_children():
            k.destroy()
        self._schreiben(self.entwuerfe.get(key, ""))
        self.einst.set("letzte", key)
        self._melden("")
        self._zeilen_zeigen()
        self._verlauf_zeigen()
        self._gelesen()
        self._bedienbar()
        self.eingabe.grab_focus()

    def zeige_nachricht(self, nummer, nochmal=True):
        """Klick auf eine Mitteilung: die Unterhaltung mit dieser Nachricht"""
        u = next((u for u in self.us if any(t.id == nummer for t in u.texte)), None)
        self.warte_auf = nummer if nochmal and not u else None
        if u:
            self.oeffnen(u.key)
        elif nochmal:
            self.lesen()

    def _kopf_zeigen(self):
        u = self.offen()
        self.kopfzeile.set_visible(bool(u) and not self.neue)
        self.an_zeile.set_visible(self.neue)
        self.nichts.set_visible(not u and not self.neue)
        if u:
            self.kopf.setzen(u.name, u.gruppe, self.foto_fuer(u))
            self.titel.set_text(u.name)
            self.titel.set_tooltip_text(", ".join(u.an))

    def _verlauf_zeigen(self):
        """Nur was sich geändert hat, wird neu gebaut: ab der ersten Zeile, die anders ist"""
        u = self.offen()
        self._kopf_zeigen()
        eben = self.unterwegs.get(self.neu_an[1] if self.neue and self.neu_an else self.key) or []
        texte = (u.texte if u and not self.neue else []) + eben
        teil = texte[-self.menge:]
        zeilen = daten.gliedern(teil, bool(u and u.gruppe))
        letzte = next((t for t in reversed(teil)), None)
        if letzte and letzte.von_mir and not letzte.stand:
            zeilen.append(("gesendet",))
        marken = [z[:1] + ((z[1].id, z[1].text, z[1].zeit, z[1].stand, z[2]) if z[0] == "blase" else z[1:]) for z in zeilen]
        gleich = 0
        while gleich < min(len(marken), len(self.gezeigt)) and marken[gleich] == self.gezeigt[gleich]:
            gleich += 1
        for k in self.verlauf.get_children()[gleich:]:
            k.destroy()
        for z in zeilen[gleich:]:
            w = self._bauen_zeile(z)
            w.show_all()
            self.verlauf.pack_start(w, False, False, 0)
        self.gezeigt = marken
        self.mehr_da = len(texte) > len(teil)

    def _bauen_zeile(self, z):
        if z[0] == "zeit":
            l = Gtk.Label()
            l.set_markup("<b>%s</b> %s" % (GLib.markup_escape_text(z[1]), z[2]))
            l.get_style_context().add_class("zeit")
            return l
        if z[0] == "wer":
            l = Gtk.Label(label=z[1], xalign=0)
            l.get_style_context().add_class("wer")
            return l
        if z[0] == "gesendet":
            l = Gtk.Label(label=_("Gesendet"), xalign=1)
            l.get_style_context().add_class("wer")
            return l
        t, ende = z[1], z[2]
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        v.set_margin_bottom(8 if ende else 2)
        b = Blase(t, ende, self._netz)
        b.label.connect("populate-popup", self._blasenmenue, t)
        if t.zeit:
            b.set_tooltip_text(" ".join(daten.trenner(t.zeit)))
        v.pack_start(b, False, False, 0)
        c = None if t.von_mir else daten.code(t.text)
        if c:
            k = Gtk.Button(label=_("Code %s kopieren") % c, halign=Gtk.Align.START)
            k.get_style_context().add_class("codeknopf")
            k.set_focus_on_click(False)

            def kopiert(_k):
                self._kopieren(c)
                k.set_label(_("Kopiert"))
                GLib.timeout_add(1500, lambda: k.set_label(_("Code %s kopieren") % c) and False)
            k.connect("clicked", kopiert)
            v.pack_start(k, False, False, 0)
        if t.stand in ("fehler", "unklar"):
            h = Gtk.Box(spacing=8, halign=Gtk.Align.END)
            l = Gtk.Label(label=_("Nicht gesendet") if t.stand == "fehler" else
                          _("Vielleicht nicht angekommen. Schau am iPhone nach."))
            l.get_style_context().add_class("rot")
            h.pack_start(l, False, False, 0)
            for name, tun in ((_("Nochmal senden"), self._nochmal_senden), (_("Entfernen"), self._weg_damit)):
                k = Gtk.Button(label=name)
                k.get_style_context().add_class("codeknopf")
                k.connect("clicked", lambda _k, f=tun: f(t))
                h.pack_start(k, False, False, 0)
            v.pack_start(h, False, False, 0)
        return v

    def _blasenmenue(self, _l, m, t):
        if isinstance(m, Gtk.Menu):
            e = Gtk.MenuItem(label=_("Ganze Nachricht kopieren"))
            e.connect("activate", lambda *_a: self._kopieren(t.text))
            e.show()
            m.append(e)

    def _hoehe(self, adj):
        hoch = adj.get_upper()
        if self.am_ende:
            adj.set_value(hoch - adj.get_page_size())
        elif getattr(self, "_halten", False) and hoch != self._hoch_alt:
            self._halten = False
            adj.set_value(adj.get_value() + hoch - self._hoch_alt)     # ältere kamen oben dazu: an der Stelle bleiben
        self._hoch_alt = hoch

    def _gerollt(self, adj):
        self.am_ende = adj.get_value() >= adj.get_upper() - adj.get_page_size() - 24
        if adj.get_value() < 60 and getattr(self, "mehr_da", False) and not self.am_ende and not getattr(self, "_halten", False):
            self._halten, self.mehr_da = True, False

            def mehr():
                self.menge += PORTION
                self._verlauf_zeigen()
                return False
            GLib.idle_add(mehr)

    def _gelesen(self):
        """Wer die Unterhaltung vor sich hat, hat sie gelesen; das iPhone erfährt es auch"""
        u = self.offen()
        if u and u.neu and self.is_active() and not self.neue and self.dienst:
            for t in u.texte:
                t.gelesen = True
            self.dienst.ruf("MarkThreadRead", GLib.Variant("(s)", (u.key,)))
            if self.zeilen.get(u.key):
                self.zeilen[u.key].setzen(u)
            self.app.zahl_zeigen(sum(x.neu for x in self.us))

    # ================================================================ Schreiben
    def geschrieben(self):
        p = self.eingabe.get_buffer()
        return p.get_text(p.get_start_iter(), p.get_end_iter(), False)

    def _schreiben(self, text):
        p = self.eingabe.get_buffer()
        p.set_text(text)
        p.place_cursor(p.get_end_iter())

    def _hindernis(self):
        """Warum man hier nicht antworten kann, sonst leer"""
        u = self.offen()
        if self.neue or not u:
            return ""
        if u.gruppe and not (u.bereit and 2 <= len(u.an) <= 20):
            return _("In diese Gruppe kannst du nur am iPhone schreiben: Es verrät dem Mac nicht, wer alles dabei ist.")
        if not u.bereit or not u.an:
            return _("Auf diesen Absender kann man nicht antworten.")
        return ""

    def _bedienbar(self):
        u, grund = self.offen(), self._hindernis()
        kann = bool((u or self.neue) and not grund)
        self.eingabe.set_sensitive(kann)
        self.unten.set_visible(bool(u or self.neue))
        self.aktion["senden"].set_enabled(bool(kann and self.geschrieben().strip() and (u or self.neu_an or daten.ist_adresse(self.an.get_text()))))
        for n in ("loeschen", "anheften"):
            self.aktion[n].set_enabled(bool(u))
        self.aktion["adresse"].set_enabled(bool(u and u.an and not u.gruppe))
        for n in ("neu", "verbinden", "entfernen"):
            self.aktion[n].set_enabled(bool(self.dienst))
        if grund:
            self._melden(grund)
        elif self.melde.get_text() and not self._uhr:
            self._melden("")
        self.eingabe.queue_draw()

    def _platzhalter(self, w, cr):
        if w.get_buffer().get_char_count() == 0:
            l = w.create_pango_layout(_("Nachricht"))
            f = w.get_style_context().get_color(Gtk.StateFlags.NORMAL)
            cr.set_source_rgba(f.red, f.green, f.blue, 0.42)
            cr.move_to(1, w.get_iter_location(w.get_buffer().get_start_iter()).y)
            from gi.repository import PangoCairo
            PangoCairo.show_layout(cr, l)
        return False

    def _schreibtaste(self, _w, ev):
        if ev.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            if self.eingabe.im_context_filter_keypress(ev):
                return True
            if ev.state & (Gdk.ModifierType.SHIFT_MASK | Gdk.ModifierType.MOD1_MASK):
                self.eingabe.get_buffer().insert_at_cursor("\n")
            else:
                self.senden()
            return True
        return False

    def _taste(self, _w, ev):
        if ev.keyval == Gdk.KEY_Escape and self.neue:
            if self.treffer.get_visible():
                self.treffer.hide()
            elif self.us:
                self.oeffnen(self.einst.get("letzte") if self.einst.get("letzte") in self.zeilen else self.us[0].key)
            return True
        return False

    def senden(self):
        text = self.geschrieben().strip()
        if not text or not self.dienst or self._hindernis():
            return
        if self.neue:
            if not self.neu_an and not self._an_bestaetigt():
                return
            if not self.neue:               # es gab die Unterhaltung schon: dort weiter
                self._schreiben(text)
            else:
                return self._ab(text, None, self.neu_an[1])
        u = self.offen()
        if not u:
            return
        if u.gruppe and not u.bestaetigt and not self._fragen(
                _("An alle %d Teilnehmer senden?") % len(u.an),
                _("Die Nachricht geht an: %s") % ", ".join(u.an), _("Senden")):
            return
        self._ab(text, u, u.key)

    def _ab(self, text, u, wohin):
        t = daten.Text({"body": text, "outgoing": True, "read": True})
        t.zeit, t.stand, t.id = time.time(), "geht", "eben-%d" % time.monotonic_ns()
        da = u or next((x for x in self.us if wohin in x.an), None)
        t.vorher = (self._wie_oft(da, text) if da else 0) + sum(
            1 for x in self.unterwegs.get(wohin, []) if x.text == text)
        self.unterwegs.setdefault(wohin, []).append(t)
        self._schreiben("")
        self.entwuerfe.pop(wohin, None)
        self.am_ende = True
        self._losschicken(t, u, wohin)
        self._verlauf_zeigen()

    def _losschicken(self, t, u, wohin):
        t.wohin, t.u = wohin, u

        def da(_pfad, fehler):
            if fehler is None:
                self.lesen()
                return
            # Ob sie draußen ist, weiß in manchen Fällen niemand: dann nicht von „nicht gesendet“ sprechen
            t.stand = "unklar" if fehler.art in ("SendOutcomeUnknown", "NoReply", "Timeout", "TimedOut") else "fehler"
            self._verlauf_zeigen()
            self._melden({"NotReady": _("Das iPhone ist gerade nicht verbunden."),
                          "RateLimited": _("Das war zu schnell hintereinander. Warte kurz."),
                          "ConfirmationRequired": _("Die Gruppe hat sich geändert. Schau dir die Teilnehmer an und sende nochmal."),
                          "InvalidArgs": _("Diese Nummer oder Adresse kennt das iPhone nicht.")}.get(fehler.art, ""), 6)
            self.stand_lesen()
        if u:
            self.dienst.ruf("SendToThreadChecked", GLib.Variant("(ssbs)", (u.key, t.text, u.gruppe, u.zeichen)), da, 90)
        else:
            self.dienst.ruf("Send", GLib.Variant("(ss)", (wohin, t.text)), da, 90)

    def _nochmal_senden(self, t):
        u = next((x for x in self.us if t.u and x.key == t.u.key), None)
        if t.u and not u:
            return
        t.stand = "geht"
        self._losschicken(t, u, t.wohin)
        self._verlauf_zeigen()

    def _weg_damit(self, t):
        for l in self.unterwegs.values():
            if t in l:
                l.remove(t)
        self._verlauf_zeigen()

    # ================================================================ Neue Nachricht
    def neu(self):
        if not self.dienst:
            return
        self._entwurf_merken()
        self.key, self.neue, self.neu_an = None, True, None
        self.gezeigt = []
        for k in self.verlauf.get_children():
            k.destroy()
        self.an.set_text("")
        self._schreiben("")
        self._melden("")
        self._zeilen_zeigen()
        self._kopf_zeigen()
        self._bedienbar()
        self.an.grab_focus()

    def _neu_ende(self):
        self.neue, self.neu_an = False, None
        self.treffer.hide()
        self._kopf_zeigen()

    def _an_getippt(self, *_a):
        self.neu_an = None
        self._suchrunde += 1
        runde, text = self._suchrunde, self.an.get_text().strip()
        self._bedienbar()
        if len(text) < 2 or not self.dienst:
            self.treffer.hide()
            return

        def fragen():
            if runde == self._suchrunde and self.dienst:
                self.dienst.ruf_json("FindContacts", GLib.Variant("(s)", (text,)), da, 8)
            return False

        def da(e, fehler):
            if runde != self._suchrunde or not self.neue:
                return
            for k in self.treffer.get_children():
                k.destroy()
            leute = [(str(k.get("name") or k["address"]), str(k["address"])) for k in e or []
                     if isinstance(k, dict) and k.get("address")][:8] if fehler is None else []
            if daten.ist_adresse(text) and all(a != text for _n, a in leute):
                leute.append((text, text))
            for name, adresse in leute:
                z = Gtk.ListBoxRow()
                z.wer = (name, adresse)
                h = Gtk.Box(spacing=10)
                k = Kopf(28)
                k.setzen(name)
                h.pack_start(k, False, False, 0)
                l = Gtk.Label(label=name, xalign=0)
                l.set_ellipsize(Pango.EllipsizeMode.END)
                h.pack_start(l, True, True, 0)
                if adresse != name:
                    a = Gtk.Label(label=adresse)
                    a.get_style_context().add_class("blass")
                    h.pack_end(a, False, False, 0)
                z.add(h)
                z.show_all()
                self.treffer.add(z)
            self.treffer.set_visible(bool(leute))
            if leute:
                self.treffer.select_row(self.treffer.get_row_at_index(0))
        GLib.timeout_add(180, fragen)

    def _an_taste(self, _w, ev):
        if ev.keyval in (Gdk.KEY_Down, Gdk.KEY_Up) and self.treffer.get_visible():
            z = self.treffer.get_selected_row()
            n = self.treffer.get_row_at_index((z.get_index() if z else -1) + (1 if ev.keyval == Gdk.KEY_Down else -1))
            if n:
                self.treffer.select_row(n)
            return True
        if ev.keyval == Gdk.KEY_Tab:
            return not self.neu_an and self._an_bestaetigt()
        return False

    def _an_bestaetigt(self):
        """Eingabetaste in „An:“: der markierte Vorschlag, sonst die getippte Nummer oder Adresse"""
        z = self.treffer.get_selected_row() if self.treffer.get_visible() else None
        t = self.an.get_text().strip()
        if z:
            self._an_gewaehlt(*z.wer)
        elif self.neu_an:
            self.eingabe.grab_focus()
        elif daten.ist_adresse(t):
            self._an_gewaehlt(t, t)
        else:
            self._melden(_("Wähle einen Kontakt oder tippe eine Telefonnummer oder E-Mail-Adresse."), 5)
            return False
        return True

    def _an_gewaehlt(self, name, adresse):
        def ziffern(a):
            return a.casefold() if "@" in a else "".join(c for c in a if c.isdigit() or c == "+")
        da = next((u for u in self.us if not u.gruppe and u.bereit and any(ziffern(a) == ziffern(adresse) for a in u.an)), None)
        if da:
            text = self.geschrieben()
            self.oeffnen(da.key)
            if text.strip():
                self._schreiben(text)
            return
        self._suchrunde += 1
        self.an.handler_block_by_func(self._an_getippt)
        self.an.set_text(name)
        self.an.handler_unblock_by_func(self._an_getippt)
        self.neu_an = (name, adresse)
        self.treffer.hide()
        self._bedienbar()
        self.eingabe.grab_focus()

    # ================================================================ Mit einer Unterhaltung tun
    def anheften(self, u):
        if u and self.dienst:
            self.dienst.ruf("SetThreadStarred", GLib.Variant("(sb)", (u.key, not u.oben)), lambda *_a: self.lesen())

    def loeschen(self, u):
        if not u or not self.dienst or not self._fragen(
                _("Unterhaltung mit „%s“ löschen?") % u.name,
                _("Sie verschwindet nur auf diesem Mac. Am iPhone bleibt sie."), _("Löschen"), gefahr=True):
            return
        if u.key == self.key:
            self.key = None
            self._schreiben("")
        self.entwuerfe.pop(u.key, None)
        self.unterwegs.pop(u.key, None)
        self.dienst.ruf("DeleteThreads", GLib.Variant("(asb)", ([u.key], True)), lambda *_a: self.lesen())

    def entfernen(self):
        """iPhone trennen: Kopplung und Einrichtung weg"""
        if not self._fragen(_("iPhone von diesem Mac trennen?"), _(
                "Danach kommen hier keine Nachrichten mehr an. Entferne den Mac dann auch am iPhone unter "
                "Einstellungen › Bluetooth › ⓘ."), _("Trennen"), gefahr=True):
            return
        self.seiten.set_visible_child_name("warten")

        def tun():
            import subprocess
            mac = (dienst.json_befehl("pairing-configuration-json", "--saved-only") or {}).get("mac")
            if not mac:
                return None
            return subprocess.run([dienst.befehl(), "pairing-forget", mac, "--interactive-approval"], input="yes\n", text=True,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60).returncode

        def da(_e):
            if dienst.eingerichtet():
                self.seiten.set_visible_child_name("chats")
                self._melden(_("Das Trennen hat nicht geklappt. Ist Bluetooth an?"), 6)
            else:
                self.us, self.key = [], None
                self._zeilen_zeigen()
                self._verlauf_zeigen()
                self.app.zahl_zeigen(0)
                self.einrichten()
        dienst.im_hintergrund(tun, da)

    def _kopieren(self, text):
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(text, -1)

    def _netz(self, uri):
        if daten.sichere_adresse(uri):
            try:
                Gtk.show_uri_on_window(self, uri, Gtk.get_current_event_time())
            except GLib.Error as e:
                self._melden(e.message, 5)

    def _fragen(self, titel, text, ja, gefahr=False):
        d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION, text=titel,
                              secondary_text=text)
        d.add_button(_("Abbrechen"), Gtk.ResponseType.CANCEL)
        d.add_button(ja, Gtk.ResponseType.OK).get_style_context().add_class("destructive-action" if gefahr else "suggested-action")
        d.set_default_response(Gtk.ResponseType.CANCEL if gefahr else Gtk.ResponseType.OK)
        r = d.run()
        d.destroy()
        return r == Gtk.ResponseType.OK

    def _melden(self, text, sekunden=0):
        if self._uhr:
            GLib.source_remove(self._uhr)
            self._uhr = 0
        self.melde.set_text(text)
        self.melde.set_visible(bool(text))
        if text and sekunden:
            def weg():
                self._uhr = 0
                self._melden(self._hindernis())
                return False
            self._uhr = GLib.timeout_add_seconds(sekunden, weg)

    def schliessen(self):
        voll = self.is_maximized()
        self.einst.set("voll", voll)
        if not voll:
            self.einst.set("groesse", list(self.get_size()))
        self._melden("")
        if self.dienst:
            self.dienst.zu()
            self.dienst = None
        self.app.zahl_zeigen(0)
        self.app.fenster = None
        self.destroy()
