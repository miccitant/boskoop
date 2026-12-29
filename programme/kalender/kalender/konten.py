"""Konto hinzufügen: ein Fenster, das für jeden Anbieter den kürzesten Weg kennt. Dazu: neu anmelden und Konten verwalten."""
import math
import os
import re
import shutil

from gi.repository import Gdk, Gio, GLib, Gtk, Pango

from . import zugang
from .felder import Farbwahl, Menuknopf, knopf
from .liste import etikett
from .malen import FARBEN, rund
from .seite import Haken
from .text import C_, _, anz, tag_mittel, uhr
from .zugang import Zugangsfehler

GOA = "gnome-online-accounts-gtk"
ARTEN = {      # Zeichen, Farbe
    "icloud": ("wolke", "#3aa0f5"), "google": ("G", "#ea4a35"), "microsoft": ("M", "#1a6fc4"), "nextcloud": ("N", "#0a7fc0"), "caldav": ("@", "#6b63d8"),
    "abo": ("funk", "#f29224"), "datei": ("blatt", "#7f8794"), "thunderbird": ("pfeil", "#2aa37a"), "local": ("rechner", "#7f8794"),
    "webcal": ("funk", "#f29224"), "yahoo": ("Y", "#7a2ad8"), "contacts": ("@", "#7f8794"),
}


class Zeichen(Gtk.DrawingArea):
    """Rundes Quadrat mit Buchstabe oder Bildchen, ohne fremde Logos"""

    def __init__(self, art, g=34):
        super().__init__()
        self.art, self.g = art, g
        self.set_size_request(g, g)
        self.set_valign(Gtk.Align.CENTER)
        self.connect("draw", self._malen)

    def _malen(self, w, cr):
        was, farbe = ARTEN.get(self.art, ARTEN["caldav"])
        g = self.g
        cr.translate((w.get_allocated_width() - g) / 2, (w.get_allocated_height() - g) / 2)
        c = Gdk.RGBA()
        c.parse(farbe)
        rund(cr, 0, 0, g, g, g * 0.24)
        cr.set_source_rgb(c.red, c.green, c.blue)
        cr.fill()
        cr.set_source_rgb(1, 1, 1)
        cr.scale(g / 34, g / 34)
        cr.set_line_width(2.4)
        cr.set_line_cap(1)
        cr.set_line_join(1)
        if len(was) == 1:
            la = w.create_pango_layout(was)
            la.set_font_description(Pango.FontDescription("Inter Bold 13"))
            _i, r = la.get_pixel_extents()
            cr.move_to(17 - r.x - r.width / 2, 17 - r.y - r.height / 2)
            from gi.repository import PangoCairo
            PangoCairo.show_layout(cr, la)
        elif was == "wolke":
            cr.arc(12, 19, 4.5, math.pi / 2, math.pi * 1.45)
            cr.arc(17.5, 14.5, 5.5, math.pi * 1.1, math.pi * 1.9)
            cr.arc(23, 19.4, 4.1, -math.pi / 2, math.pi / 2)
            cr.close_path()
            cr.fill()
        elif was == "funk":
            cr.arc(11, 23, 2.4, 0, 6.3)
            cr.fill()
            for r in (7.5, 13):
                cr.new_path()
                cr.arc(11, 23, r, -math.pi / 2, 0)
                cr.stroke()
        elif was == "blatt":
            cr.move_to(11, 8)
            cr.line_to(19, 8)
            cr.line_to(24, 13)
            cr.line_to(24, 26)
            cr.line_to(11, 26)
            cr.close_path()
            cr.stroke()
            cr.move_to(14.5, 17)
            cr.line_to(20.5, 17)
            cr.move_to(14.5, 21)
            cr.line_to(20.5, 21)
            cr.stroke()
        elif was == "pfeil":
            cr.move_to(8, 17)
            cr.line_to(20, 17)
            cr.move_to(15, 11.5)
            cr.line_to(20.5, 17)
            cr.line_to(15, 22.5)
            cr.move_to(25.5, 9)
            cr.line_to(25.5, 25)
            cr.stroke()
        elif was == "rechner":
            rund(cr, 9, 9.5, 16, 11, 2)
            cr.stroke()
            cr.move_to(6.5, 24.5)
            cr.line_to(27.5, 24.5)
            cr.stroke()


def konto_art_name(art):
    return {"icloud": "iCloud", "google": "Google", "microsoft": "Microsoft", "caldav": "CalDAV", "yahoo": "Yahoo", "webcal": _("Abo"),
            "local": _("Auf diesem Mac")}.get(art, art)


def schritt(n, text, *mehr):
    """Nummerierter Hinweis"""
    r = Gtk.Box(spacing=10)
    z = etikett(str(n), "schrittzahl", x=0.5)
    z.set_valign(Gtk.Align.START)
    r.pack_start(z, False, False, 0)
    v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
    e = etikett("", brechen=True, breite=52)
    e.set_markup(text)
    v.pack_start(e, False, False, 0)
    for m in mehr:
        m.set_halign(Gtk.Align.START)
        v.pack_start(m, False, False, 0)
    r.pack_start(v, True, True, 0)
    return r


class Feld(Gtk.Entry):
    def __init__(self, hinweis="", geheim=False, text=""):
        super().__init__(placeholder_text=hinweis, text=text, hexpand=True, activates_default=True)
        self.get_style_context().add_class("still")
        if geheim:
            self.set_visibility(False)
            self.set_input_purpose(Gtk.InputPurpose.PASSWORD)
            self.set_icon_from_icon_name(Gtk.EntryIconPosition.SECONDARY, "view-reveal-symbolic")
            self.set_icon_tooltip_text(Gtk.EntryIconPosition.SECONDARY, _("Passwort zeigen"))
            self.connect("icon-press", lambda *_a: self.set_visibility(not self.get_visibility()))

    @property
    def wert(self):
        return self.get_text().strip()


def tabelle(*zeilen):
    g = Gtk.Grid(row_spacing=7, column_spacing=10)
    for i, (wort, feld) in enumerate(zeilen):
        g.attach(etikett(wort, "beschriftung", x=1.0), 0, i, 1, 1)
        g.attach(feld, 1, i, 1, 1)
    return g


class Kontofenster(Gtk.Window):
    """art: None (Auswahl), "icloud", "google", …, "abo", ("abo", Adresse), "thunderbird" """

    def __init__(self, h, art=None):
        super().__init__(title=_("Konto hinzufügen"), transient_for=h, modal=True, window_position=Gtk.WindowPosition.CENTER_ON_PARENT,
                         default_width=560, resizable=False, type_hint=Gdk.WindowTypeHint.DIALOG)
        self.h, self.daten = h, h.daten
        self.zu = False
        self._uhren = []
        self._weiter = None             # was „Weiter“ gerade tut
        self.get_style_context().add_class("kalender")
        aussen = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.stapel = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=140, vhomogeneous=False, interpolate_size=True)
        aussen.pack_start(self.stapel, True, True, 0)
        self.fehler = etikett("", "rot", brechen=True, breite=60)
        self.fehler.set_no_show_all(True)
        self.fehler.set_margin_start(24)
        self.fehler.set_margin_end(24)
        self.fehler.set_selectable(True)
        aussen.pack_start(self.fehler, False, False, 4)
        u = Gtk.Box(spacing=8, margin=14)
        self.k_zurueck = knopf(_("Zurück"), tun=self._auswahl)
        u.pack_start(self.k_zurueck, False, False, 0)
        self.dreher = Gtk.Spinner()
        u.pack_start(self.dreher, False, False, 4)
        self.wartewort = etikett("", "klein")
        u.pack_start(self.wartewort, True, True, 0)
        self.k_ok = knopf(_("Weiter"), klasse="suggested-action", tun=self._ok)
        self.k_ok.set_can_default(True)
        u.pack_end(self.k_ok, False, False, 0)
        self.k_ab = knopf(_("Abbrechen"), tun=self.destroy)
        u.pack_end(self.k_ab, False, False, 0)
        aussen.pack_start(u, False, False, 0)
        self.add(aussen)
        aussen.show_all()
        self.set_default(self.k_ok)
        self.connect("destroy", self._weg)
        self.connect("key-press-event", lambda _w, ev: ev.keyval == Gdk.KEY_Escape and (self.destroy() or True))
        self.connect("focus-in-event", lambda *_a: self._ablage() and False)
        self._ablage_wohin = self._lauf = None
        wert = None
        if isinstance(art, tuple):
            art, wert = art
        if art:
            self.k_zurueck.hide()
            self.oeffnen(art, wert)
        else:
            self._auswahl()

    def _weg(self, *_a):
        self.zu = True
        for u in self._uhren:
            GLib.source_remove(u)
        self._uhren = []

    def _uhr(self, ms, fn):
        """Zeitgeber, der mit dem Fenster endet"""
        def los():
            weiter = not self.zu and fn()
            if not weiter and u in self._uhren:
                self._uhren.remove(u)
            return bool(weiter)
        u = GLib.timeout_add(ms, los)
        self._uhren.append(u)

    # ================================================================ Rahmen
    def _seite(self, art, titel, text=None, ok=None, tun=None):
        """Neue Seite: Kopf mit Zeichen, darunter kommt der Inhalt hinein"""
        self._meldung(None)
        self._warten(None)
        self._ablage_wohin = None
        for u in self._uhren:
            GLib.source_remove(u)
        self._uhren = []
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=13, margin_start=24, margin_end=24, margin_top=22, margin_bottom=6)
        kopf = Gtk.Box(spacing=13)
        if art:
            kopf.pack_start(Zeichen(art, 44), False, False, 0)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER)
        v.pack_start(etikett(titel, "gross"), False, False, 0)
        if text:
            v.pack_start(etikett(text, "klein", brechen=True, breite=56), False, False, 0)
        kopf.pack_start(v, True, True, 0)
        box.pack_start(kopf, False, False, 0)
        alt = self.stapel.get_children()
        self.stapel.add(box)
        box.show_all()
        self.stapel.set_visible_child(box)
        GLib.timeout_add(260, lambda: [a.destroy() for a in alt] and False)
        self._weiter = tun
        self.k_ok.set_visible(tun is not None)
        self.k_ok.set_label(ok or _("Weiter"))
        self.k_ok.set_sensitive(True)
        self.k_ab.set_label(_("Abbrechen"))
        self.k_ab.show()
        if tun:
            self.set_default(self.k_ok)
        return box

    def _dazu(self, box, *teile):
        for t in teile:
            box.pack_start(t, False, False, 0)
            t.show_all()

    def _ok(self):
        if self._weiter and self.k_ok.get_sensitive():
            self._weiter()

    def _meldung(self, text):
        self.fehler.set_text(text or "")
        self.fehler.set_visible(bool(text))

    def _warten(self, text):
        self.k_ok.set_sensitive(not text)
        self.wartewort.set_text(text or "")
        self.dreher.set_visible(bool(text))
        self.dreher.start() if text else self.dreher.stop()

    def _los(self, wort, arbeit, fertig, fehler=None):
        """arbeit() im Nebenfaden; das Fenster bleibt bedienbar und sagt, worauf es wartet"""
        self._meldung(None)
        self._warten(wort)
        lauf = self._lauf = object()
        self._uhr(10_000, lambda: lauf is self._lauf and self.wartewort.set_text(wort + " " + _("Der Server lässt sich Zeit.")))

        def da(erg, f):
            self._lauf = None
            if self.zu:
                return
            self._warten(None)
            if f is None:
                fertig(erg)
            elif not (fehler and fehler(f)):
                self._meldung(getattr(f, "message", None) or str(f))
        self.daten._los(arbeit, da, still=True)

    def _web(self, url):
        self.h.web(url)

    def _ablage(self):
        """Zurück aus dem Browser mit etwas Passendem in der Zwischenablage: gleich einsetzen"""
        if self._ablage_wohin and not self.zu:
            feld, muster = self._ablage_wohin

            def da(_c, text):
                m = re.fullmatch(muster, (text or "").strip())
                if m and not self.zu and not feld.get_text():
                    feld.set_text(m.group(0))
            Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).request_text(da)

    # ================================================================ Auswahl
    def _auswahl(self):
        box = self._seite(None, _("Woher kommen deine Termine?"), _("Alles bleibt mit deinen anderen Geräten gleich."))
        self.k_zurueck.hide()
        g = Gtk.Grid(row_spacing=8, column_spacing=8, column_homogeneous=True)
        from . import umzug
        kacheln = [("icloud", "iCloud", _("iPhone, iPad und Mac")), ("google", "Google", _("Gmail und Android")),
                   ("microsoft", "Microsoft", _("Outlook und Office 365")), ("nextcloud", "Nextcloud", _("Eigene oder gemietete Cloud")),
                   ("caldav", _("Anderer Anbieter"), _("GMX, WEB.DE, Posteo, CalDAV …")), ("abo", _("Kalender abonnieren"), _("Link zu Müllabfuhr, Verein, Schule …")),
                   ("datei", _("Datei hineinladen"), _("Kalenderdatei (.ics)"))]
        if umzug.gefunden():
            kacheln.append(("thunderbird", "Thunderbird", _("Bisherige Termine übernehmen")))
        for i, (art, name, text) in enumerate(kacheln):
            b = Gtk.Button()
            b.get_style_context().add_class("kachel")
            r = Gtk.Box(spacing=11)
            r.pack_start(Zeichen(art), False, False, 0)
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
            v.pack_start(etikett(name, "titel"), False, False, 0)
            v.pack_start(etikett(text, "klein"), False, False, 0)
            r.pack_start(v, True, True, 0)
            b.add(r)
            b.get_accessible().set_name("%s, %s" % (name, text))
            b.connect("clicked", lambda _b, a=art: self._kachel(a))
            g.attach(b, i % 2, i // 2, 1, 1)
        self._dazu(box, g)

    def _kachel(self, art):
        if art == "datei":
            h = self.h
            self.destroy()
            h.importieren_fragen()
            return
        self.oeffnen(art)
        self.k_zurueck.show()

    def oeffnen(self, art, wert=None):
        {"icloud": self._icloud, "google": self._google, "microsoft": self._microsoft, "nextcloud": self._nextcloud, "caldav": self._caldav,
         "abo": self._abo, "thunderbird": self._thunderbird}[art](*([wert] if wert else []))

    # ================================================================ iCloud
    def _icloud(self, mail=""):
        box = self._seite("icloud", "iCloud", _("Apple verlangt dafür ein eigenes Passwort nur für diesen Kalender. Das dauert eine Minute."),
                          _("Anmelden"), lambda: self._icloud_los(m.wert, w.wert))
        m, w = Feld(_("name@icloud.com"), text=mail), Feld(_("xxxx-xxxx-xxxx-xxxx"), True)
        self._dazu(box,
                   schritt(1, _("Auf der Apple-Seite anmelden und <b>App-spezifische Passwörter</b> öffnen."),
                           knopf(_("Apple-Seite öffnen"), klasse="klein-knopf", tun=lambda: self._web(zugang.APPLE_SEITE))),
                   schritt(2, _("Mit <b>＋</b> ein neues Passwort anlegen. Der Name ist egal, zum Beispiel „Kalender“.")),
                   schritt(3, _("Das Passwort kopieren und hierher zurückkommen, es wird dann von selbst eingesetzt.")),
                   tabelle((_("Apple-Account"), m), (_("Passwort"), w)))
        self._ablage_wohin = (w, r"[a-z]{4}-[a-z]{4}-[a-z]{4}-[a-z]{4}")
        (w if mail else m).grab_focus()

    def _icloud_los(self, mail, wort):
        if "@" not in mail or not wort:
            self._meldung(_("Bitte die Mailadresse des Apple-Accounts und das App-Passwort eintragen."))
            return
        roh = re.sub(r"\s", "", wort)

        def fehler(f):
            if isinstance(f, Zugangsfehler) and f.art == "passwort":
                self._meldung(_("Apple lehnt die Anmeldung ab. Es muss das App-Passwort sein, nicht das Passwort des Apple-Accounts.")
                              if not re.fullmatch(r"([a-z]{4}-?){4}", roh) else _("Apple lehnt die Anmeldung ab. Stimmt die Mailadresse?"))
                return True
            return False
        self._caldav_los("iCloud", mail, roh, [zugang.ICLOUD], fehler=fehler)

    # ================================================================ CalDAV
    def _caldav_los(self, name, nutzer, wort, wege, vertrauen=None, fehler=None, art="caldav"):
        """Prüfen, anlegen, Kalender zeigen"""
        reg = self.daten.registry

        def arbeit():
            letzter = None
            for kal, kont in wege:
                try:
                    p = zugang.pruefen(kal, nutzer, wort, vertrauen)
                    break
                except Zugangsfehler as f:
                    if f.art in ("passwort", "zertifikat"):
                        raise
                    letzter = letzter if letzter and letzter.art == "server" else f
            else:
                raise letzter
            if zugang.vorhanden(reg, nutzer, p["url"]):
                raise Zugangsfehler("server", _("Dieses Konto ist schon eingerichtet."))
            return zugang.konto_anlegen(reg, name or nutzer, nutzer, wort, p["url"], kont if kont != kal else p["url"], True, vertrauen)

        def schief(f):
            if fehler and fehler(f):
                return True
            if isinstance(f, Zugangsfehler) and f.art == "zertifikat" and vertrauen is None:
                self._zertifikat(wege[0][0], lambda pem: self._caldav_los(name, nutzer, wort, wege, pem, fehler))
                return True
            return False
        self._los(_("Anmelden …"), arbeit, self._fertig, schief)

    def _zertifikat(self, url, weiter):
        """Eigene Server haben oft ein selbst erstelltes Zertifikat: zeigen und einmal fragen"""
        def da(pem):
            self.h.frage(_("Diesem Server vertrauen?"),
                         _("Der Server weist sich mit einem Zertifikat aus, das niemand bestätigt hat. Bei einem eigenen Server zu Hause ist das üblich. "
                           "Bei einem Anbieter im Internet brich besser ab.\n\nFingerabdruck:\n%s") % zugang.fingerabdruck(pem),
                         [(_("Vertrauen"), True)], lambda ja: ja and not self.zu and weiter(pem), oben=self)
        self._los(_("Zertifikat ansehen …"), lambda: zugang.zertifikat(url), da)

    def _caldav(self, url="", nutzer="", name=""):
        box = self._seite("caldav", _("Anderer Anbieter"), _("Meist reichen Mailadresse und Passwort. Den Rest findet der Kalender selbst."),
                          _("Anmelden"), lambda: los())
        m, w, s = Feld(_("name@anbieter.de"), text=nutzer), Feld("", True), Feld(_("findet sich meist von selbst"), text=url)
        hinweis = etikett("", "klein", brechen=True, breite=58)
        self._dazu(box, tabelle((_("Mailadresse"), m), (_("Passwort"), w), (_("Server"), s)), hinweis)

        def tipp(*_a):
            b = zugang.bekannt(m.wert) if "@" in m.wert else None
            ort = m.wert.rpartition("@")[2].lower()
            t = ""
            if b in ("google", "microsoft") or b == zugang.ICLOUD:
                t = _("Für diese Adresse gibt es einen eigenen Weg: „Weiter“ führt hin.")
            elif re.match(r"gmx\.|web\.de", ort):
                t = _("Mit eingeschalteter Zwei-Faktor-Anmeldung braucht es ein eigenes Passwort: in den Einstellungen des Postfachs unter Sicherheit.")
            elif re.match(r"fastmail|yahoo|mailbox\.org", ort):
                t = _("Dieser Anbieter verlangt ein App-Passwort: in den Einstellungen des Postfachs unter Sicherheit.")
            hinweis.set_text(t)
        m.connect("changed", tipp)
        tipp()

        def los():
            b = zugang.bekannt(m.wert) if "@" in m.wert else None
            if not s.wert and (b in ("google", "microsoft") or b == zugang.ICLOUD):
                self.oeffnen("icloud" if b == zugang.ICLOUD else b, m.wert)
                return
            if not m.wert or not w.get_text():
                self._meldung(_("Bitte Mailadresse oder Benutzername und Passwort eintragen."))
                return
            if not s.wert and "@" not in m.wert:
                self._meldung(_("Ohne Mailadresse braucht es die Adresse des Servers."))
                return
            if s.wert:
                self._caldav_los(name or m.wert, m.wert, w.get_text(), [(s.wert, s.wert)])
                return

            nutzer_, wort = m.wert, w.get_text()
            self._los(_("Server suchen …"), lambda: zugang.server_raten(nutzer_), lambda wege: self._caldav_los(
                name or nutzer_, nutzer_, wort, wege, fehler=lambda f: isinstance(f, Zugangsfehler) and f.art in ("netz", "server", "zertifikat") and
                (self._meldung(_("Zu dieser Mailadresse findet sich kein Kalender. Steht in der Hilfe des Anbieters eine CalDAV-Adresse? Die gehört ins Feld „Server“."))
                 or True)))
        (w if nutzer else m).grab_focus()

    # ================================================================ Nextcloud
    def _nextcloud(self, url="", nutzer=""):
        box = self._seite("nextcloud", "Nextcloud", _("Die Anmeldung läuft im Browser. Dein Passwort bleibt dort, der Kalender bekommt ein eigenes."),
                          _("Im Browser anmelden"), lambda: los())
        s = Feld("cloud.beispiel.de", text=url)
        selbst = knopf(_("Lieber mit Benutzername und Passwort"), klasse="link", tun=lambda: self._caldav(s.wert, nutzer))
        selbst.set_halign(Gtk.Align.START)
        self._dazu(box, tabelle((_("Adresse"), s)), selbst)
        s.grab_focus()

        def los():
            if not s.wert:
                self._meldung(_("Bitte die Adresse eintragen, unter der die Nextcloud im Browser aufgeht."))
                return
            self._los(_("Server suchen …"), lambda a=s.wert: zugang.nextcloud_beginnen(a), browser)

        def browser(d):
            login, ende, wort = d
            self._web(login)
            self._warten(_("Warten auf die Bestätigung im Browser …"))
            fragt = [False]

            def nachsehen():
                if not fragt[0]:
                    fragt[0] = True
                    self.daten._los(lambda: zugang.nextcloud_fragen(ende, wort), da, still=True)
                return not fertig[0]

            fertig = [False]

            def da(erg, f):
                fragt[0] = False
                if self.zu or fertig[0]:
                    return
                if f:
                    fertig[0] = True
                    self._warten(None)
                    self._meldung(f.message if hasattr(f, "message") else str(f))
                elif erg:
                    fertig[0] = True
                    self.present_with_time(Gdk.CURRENT_TIME)
                    server, name, app = erg
                    self._caldav_los("Nextcloud", name, app, [(server.rstrip("/") + "/remote.php/dav/",) * 2])
            self._uhr(1500, nachsehen)

    # ================================================================ Google
    def _google(self, _mail=""):
        da = {q.get_uid() for q in self.daten.sammlungen()}
        fenster = shutil.which(GOA)
        if not fenster:
            self._oauth("google", _mail)
            return
        box = self._seite("google", "Google", _("Die Anmeldung läuft über die Online-Konten des Systems. Dein Passwort sieht nur Google."),
                          _("Online-Konten öffnen"), lambda: los())
        self._dazu(box, schritt(1, _("Im Fenster „Online-Konten“ auf <b>Google</b> klicken und im Browser anmelden.")),
                   schritt(2, _("Den Zugriff erlauben und darauf achten, dass <b>Kalender</b> eingeschaltet bleibt.")),
                   schritt(3, _("Danach geht es hier von selbst weiter.")))

        def los():
            try:
                Gio.Subprocess.new([fenster], Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_SILENCE)
            except GLib.Error as f:
                self._meldung(f.message)
                return
            self._warten(_("Warten auf das neue Konto …"))
            self.k_ok.set_sensitive(True)

        def nachsehen():
            for q in self.daten.sammlungen():
                if q.get_uid() not in da and q.get_extension("Collection").get_backend_name() == "google":
                    self._fertig(q.get_uid())
                    return False
            return True
        self._uhr(700, nachsehen)

    # ================================================================ Microsoft
    def _microsoft(self, mail=""):
        if not os.path.exists(zugang.MICROSOFT_MODUL):
            self._microsoft_abo(_("Für den vollen Abgleich fehlt ein Baustein (boskoop-microsoft-konten). Ansehen geht trotzdem:"))
            return
        self._oauth("microsoft", mail)

    def _oauth(self, art, mail=""):
        name = "Microsoft" if art == "microsoft" else "Google"
        box = self._seite(art, name, _("Du meldest dich in einem Fenster von %s an. Dein Passwort sieht nur %s.") % (name, name),
                          _("Anmelden"), lambda: los())
        m = Feld(_("name@firma.de") if art == "microsoft" else "name@gmail.com", text=mail)
        self._dazu(box, tabelle((_("Mailadresse"), m)))
        if art == "microsoft":
            self._dazu(box, etikett(_("Manche Firmen und Schulen müssen den Zugriff erst freigeben. Dann steht das im Anmeldefenster."), "klein", brechen=True, breite=58))
            k = knopf(_("Nur ansehen, ohne Anmeldung"), klasse="link", tun=self._microsoft_abo)
            k.set_halign(Gtk.Align.START)
            self._dazu(box, k)
        m.grab_focus()

        def los():
            if "@" not in m.wert:
                self._meldung(_("Bitte die Mailadresse des Kontos eintragen."))
                return
            self._los(_("Anmeldefenster öffnen …"), lambda a=m.wert: zugang.oauth_anlegen(self.daten.registry, art, a), anmeldung)

        def anmeldung(uid):
            q = self.daten.registry.ref_source(uid)
            self._warten(_("Warten auf die Anmeldung …"))

            def da(ok, text):
                if ok and not self.zu:
                    self._fertig(uid)
                    return
                self.daten.konto_entfernen(q)
                if not self.zu:
                    self._warten(None)
                    self._meldung(_("Die Anmeldung wurde nicht abgeschlossen.") + (" " + text if text else ""))
            anmeldefenster(self.daten, q, self, da)

    def _microsoft_abo(self, grund=None):
        box = self._seite("microsoft", _("Outlook-Kalender ansehen"), grund or _("Outlook gibt einen Link her, über den der Kalender hier erscheint. Ändern geht dann nur in Outlook."),
                          _("Weiter"), lambda: self._abo(a.wert) if a.wert else self._meldung(_("Bitte den Link einsetzen.")))
        a = Feld("https://outlook…/calendar.ics")
        self._dazu(box, schritt(1, _("In Outlook im Browser <b>Einstellungen → Kalender → Freigegebene Kalender</b> öffnen."),
                                knopf(_("Outlook öffnen"), klasse="klein-knopf", tun=lambda: self._web("https://outlook.live.com/calendar/"))),
                   schritt(2, _("Unter <b>Kalender veröffentlichen</b> den Kalender und „Alle Details“ wählen, dann „Veröffentlichen“.")),
                   schritt(3, _("Den <b>ICS</b>-Link kopieren und hierher zurückkommen.")), tabelle((_("Link"), a)))
        self._ablage_wohin = (a, r"(https?|webcals?)://\S+\.ics\S*")

    # ================================================================ Abo
    def _abo(self, url="", nutzer=""):
        box = self._seite("abo", _("Kalender abonnieren"), _("Termine, die jemand anderer pflegt: Müllabfuhr, Verein, Schule, Dienstplan. Sie bleiben von selbst aktuell."),
                          _("Weiter"), lambda: los())
        a = Feld("https://… .ics", text=url)
        n, w = Feld("", text=nutzer), Feld("", True)
        g = tabelle((_("Benutzername"), n), (_("Passwort"), w))
        g.set_no_show_all(not nutzer)
        self._dazu(box, tabelle((_("Link"), a)))
        box.pack_start(g, False, False, 0)
        if not url:
            self._ablage_wohin = (a, r"(webcals?://\S+|https?://\S*(\.ics|ical)\S*)")
            self._ablage()
        a.grab_focus_without_selecting()

        def los():
            if not a.wert:
                self._meldung(_("Bitte den Link zum Kalender einsetzen."))
                return
            nu, wo = n.wert, w.get_text()

            def fehler(f):
                if isinstance(f, Zugangsfehler) and f.art == "passwort":
                    g.set_no_show_all(False)
                    g.show_all()
                    n.grab_focus()
                return False
            self._los(_("Kalender ansehen …"), lambda x=a.wert: zugang.abo_lesen(x, nu, wo), lambda d: self._abo_zeigen(d, nu, wo), fehler)
        if url:
            los()

    def _abo_zeigen(self, d, nutzer, wort):
        if any(k.konto_art == "webcal" and _uri(k.quelle) == d["url"] for k in self.daten.kalender.values()):
            self._meldung(_("Diesen Kalender hast du schon abonniert."))
            return
        t = anz(d["termine"], "%d Termin", "%d Termine") if d["termine"] else _("Zurzeit ohne Termine")
        if d["naechster"]:
            b, titel = d["naechster"]
            t += "  ·  " + _("als Nächstes: %(titel)s, %(wann)s") % {"titel": titel or _("Ohne Titel"), "wann": tag_mittel(b.date() if hasattr(b, "hour") else b) + (
                ", " + uhr(b) if hasattr(b, "hour") else "")}
        box = self._seite("abo", d["name"], t, _("Abonnieren"), lambda: los())
        n = Feld(text=d["name"])
        frei = [f for f in FARBEN if f not in {k.farbe for k in self.daten.kalender.values()}] or list(FARBEN)
        f = Farbwahl(d["farbe"] or frei[0], leer=False, breit=12)
        stufen = [(15, _("Alle 15 Minuten")), (60, _("Jede Stunde")), (360, _("Alle 6 Stunden")), (1440, _("Jeden Tag"))]
        r = Menuknopf(lambda: stufen, 360)
        r.set_halign(Gtk.Align.START)
        self._dazu(box, tabelle((_("Name"), n), (_("Farbe"), f), (_("Nachsehen"), r)))

        def los():
            name, farbe, minuten = n.wert or d["name"], f.farbe, r.wert
            self._los(_("Wird abonniert …"), lambda: zugang.abo_anlegen(self.daten.registry, d["url"], name, farbe, minuten, nutzer, wort), self._fertig)

    # ================================================================ Thunderbird
    def _thunderbird(self):
        box = self._seite("thunderbird", _("Aus Thunderbird übernehmen"), _("Thunderbird bleibt, wie es ist. Deine Mails sind davon nicht betroffen."),
                          C_("Kalender", "Übernehmen"), lambda: los())
        liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        liste.get_style_context().add_class("einstgruppe")
        self._dazu(box, liste)
        wahl = {}

        def da(funde):
            for f in funde:
                doppelt = f.art == "konto" and any(_uri(k.quelle).rstrip("/") == f.uri.rstrip("/") for k in self.daten.kalender.values())
                wahl[f] = not doppelt
                r = Gtk.Box(spacing=10)
                r.get_style_context().add_class("einstzeile")
                b = Haken(f.farbe, wahl[f], lambda f=f: um(f))
                wahl[f, "haken"] = b
                r.pack_start(b, False, False, 0)
                r.pack_start(etikett(f.name, "titel"), False, False, 0)
                wort = {"lokal": anz(f.anzahl, "%d Eintrag", "%d Einträge"), "konto": f.host, "abo": _("Abo"), "datei": _("Datei")}[f.art]
                r.pack_end(etikett(_("schon da") if doppelt else wort, "klein", x=1.0), False, False, 0)
                liste.pack_start(r, False, False, 0)
            liste.show_all()
            if not funde:
                self._dazu(box, etikett(_("In Thunderbird ist kein Kalender eingerichtet."), "leise"))
                self.k_ok.hide()

        def um(f):
            wahl[f] = not wahl[f]
            wahl[f, "haken"].setzen(f.farbe, wahl[f])
        from . import umzug
        self._los(_("Thunderbird ansehen …"), umzug.alle, da)

        def los():
            nehmen = [f for f, ja in wahl.items() if ja is True and not isinstance(f, tuple)]
            if not nehmen:
                self.destroy()
                return
            self._uebernehmen(nehmen, box)

    def _uebernehmen(self, funde, _box):
        """Lokales kopieren, Abos anlegen; für Konten fehlt nur noch das Passwort"""
        from . import umzug
        reg, daten = self.daten.registry, self.daten
        offen = [f for f in funde if f.art == "konto"]
        rest = [f for f in funde if f.art != "konto"]

        def arbeit():
            bericht = []
            for f in rest:
                try:
                    if f.art == "abo":
                        zugang.abo_anlegen(reg, zugang.sauber(f.uri), f.name, f.farbe, 360)
                        bericht.append((f, None, 0))
                    else:
                        es = umzug.termine(f) if f.art == "lokal" else umzug.datei(f)
                        bericht.append((f, None, daten.uebernehmen(f.name, f.farbe, es)))
                except Exception as x:      # noqa: BLE001 - ein Kalender darf die anderen nicht aufhalten
                    bericht.append((f, getattr(x, "message", str(x)), 0))
            return bericht

        def da(bericht):
            box = self._seite("thunderbird", _("Übernommen"), None, _("Fertig"), self.destroy)
            self.k_ab.hide()
            self.k_zurueck.hide()
            liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            liste.get_style_context().add_class("einstgruppe")
            for f, fehler, n in bericht:
                r = Gtk.Box(spacing=10)
                r.get_style_context().add_class("einstzeile")
                r.pack_start(etikett(f.name, "titel"), False, False, 0)
                r.pack_end(etikett(fehler or (_("Abonniert") if f.art == "abo" else anz(n, "%d Eintrag", "%d Einträge")), "rot" if fehler else "klein", x=1.0, breite=36),
                           False, False, 0)
                liste.pack_start(r, False, False, 0)
            konten = {}
            for f in offen:
                konten.setdefault((f.host, f.nutzer), []).append(f)
            for (host, nutzer), fs in konten.items():
                r = Gtk.Box(spacing=10)
                r.get_style_context().add_class("einstzeile")
                v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                v.pack_start(etikett(", ".join(f.name for f in fs), "titel"), False, False, 0)
                v.pack_start(etikett(" · ".join(x for x in (host, nutzer) if x), "klein"), False, False, 0)
                r.pack_start(v, True, True, 0)
                r.pack_end(knopf(_("Anmelden …"), klasse="klein-knopf", tun=lambda h=host, n=nutzer, u=fs[0].uri: self._weiter_mit(h, n, u)), False, False, 0)
                liste.pack_start(r, False, False, 0)
            self._dazu(box, liste)
            if offen:
                self._dazu(box, etikett(_("Diese Konten brauchen hier einmal dein Passwort, dann gleichen sie sich selbst ab."), "klein", brechen=True, breite=58))
        self._los(_("Termine übernehmen …"), arbeit, da)

    def _weiter_mit(self, host, nutzer, url):
        """Konto aus Thunderbird im eigenen Fenster anmelden; die Liste dahinter bleibt stehen"""
        if "google" in host:
            f = Kontofenster(self.h, "google")
        elif "icloud" in host:
            f = Kontofenster(self.h, ("icloud", nutzer) if nutzer else "icloud")
        else:
            f = Kontofenster(self.h, "caldav")
            f._caldav(re.sub(r"(/remote\.php/dav/).*", r"\1", url), nutzer)
        f.set_transient_for(self)
        f.present()

    # ================================================================ Fertig
    def _fertig(self, uid):
        """Die Kalender des neuen Kontos erscheinen nacheinander; hier lassen sie sich gleich an- und abhaken"""
        q = self.daten.registry.ref_source(uid)
        art = self.daten.quellen_art(q) if q else "caldav"
        box = self._seite(art, _("Verbunden"), _("Diese Kalender sind jetzt da. Ausgeblendete bleiben in der Seitenleiste."), _("Fertig"), self.destroy)
        self.k_ab.hide()
        self.k_zurueck.hide()
        self.h.einst["empfang_weg"] = True
        rolle = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True, max_content_height=300)
        liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        liste.get_style_context().add_class("einstgruppe")
        rolle.add(liste)
        warte = etikett(_("Kalender werden geholt …"), "leise")
        self._dazu(box, warte, rolle)
        zeilen, n = {}, [0]
        self.daten.konto_pflegen(uid)

        def nachsehen():
            n[0] += 1
            for k in list(self.daten.kalender.values()):
                if k.uid in zeilen or not (k.uid == uid or k.quelle.get_parent() == uid):
                    continue
                r = Gtk.Box(spacing=10)
                r.get_style_context().add_class("einstzeile")

                def um(k=k):
                    neu = not self.daten.kalender[k.uid].sichtbar
                    self.daten.sichtbar_setzen(k.uid, neu)
                    zeilen[k.uid].setzen(self.daten.kalender[k.uid].farbe, neu)
                zeilen[k.uid] = b = Haken(k.farbe, k.sichtbar, um, k.aufgaben)
                r.pack_start(b, False, False, 0)
                r.pack_start(etikett(k.name, "titel"), True, True, 0)
                if k.aufgaben:
                    r.pack_end(etikett(_("Aufgaben"), "klein"), False, False, 0)
                liste.pack_start(r, False, False, 0)
                r.show_all()
                warte.hide()
            if n[0] == 100 and not zeilen:
                f = self.daten.braucht_anmeldung.get(uid)
                warte.set_text(_("Es kommt noch nichts.") + " " + (f[1] if f and f[1] else _("Der Abgleich läuft im Hintergrund weiter.")))
                warte.set_line_wrap(True)
            return True
        nachsehen()
        self._uhr(300, nachsehen)


def _uri(quelle):
    if quelle.has_extension("WebDAV Backend"):
        u = quelle.get_extension("WebDAV Backend").dup_uri()
        return u.to_string() if u else ""
    return ""


# ==================================================================== Anmelden bei bestehenden Konten
_MODUL = []


def anmeldefenster(daten, quelle, oben, fertig):
    """Anmeldefenster des Abgleichdienstes für Microsoft und Google (OAuth): fertig(ok, Fehlertext)"""
    import gi
    try:
        gi.require_version("EDataServerUI", "1.2")
        from gi.repository import EDataServer as E, EDataServerUI as U
    except (ValueError, ImportError) as f:
        fertig(False, str(f))
        return
    if os.path.exists(zugang.MICROSOFT_MODUL) and not _MODUL:   # das Modul bringt die Anmeldung bei Microsoft mit
        _MODUL.append(E.Module.load_file(zugang.MICROSOFT_MODUL))
    p = U.CredentialsPrompter.new(daten.registry)
    p.set_auto_prompt(False)
    p.connect("get-dialog-parent", lambda *_a: oben)

    def da(pr, erg):
        try:
            ok = pr.prompt_finish(erg)
            ok = ok[0] if isinstance(ok, tuple) else ok
        except GLib.Error as f:
            fertig(False, "" if f.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED) else f.message)
            return
        if ok:
            daten.braucht_anmeldung.pop(quelle.get_uid(), None)
            daten.neu_verbinden(quelle)
        fertig(bool(ok), "")
    p.prompt(quelle, None, U.CredentialsPrompterPromptFlags.ALLOW_SOURCE_SAVE, da)


def anmelden(h, uid):
    """Ein Konto braucht Hilfe: Passwort, neue Anmeldung oder ein Blick auf die Verbindung"""
    d = h.daten
    q = d.registry.ref_source(uid)
    if q is None:
        return
    art, text = d.braucht_anmeldung.get(uid, ("passwort", ""))
    sorte = d.quellen_art(q)
    if q.has_extension("GNOME Online Accounts"):
        h.frage(_("Google neu anmelden") if sorte == "google" else _("Konto neu anmelden"),
                _("„%s“ ist über die Online-Konten des Systems verbunden. Dort lässt sich die Anmeldung erneuern.") % q.get_display_name(),
                [(_("Online-Konten öffnen"), True)], lambda ja: ja and konten_oeffnen(h))
        return
    if q.has_extension("Collection") and q.get_extension("Collection").get_backend_name() in ("microsoft365", "google"):
        anmeldefenster(d, q, h, lambda ok, t: h.seite.auffrischen() if ok else h.melden(_("Die Anmeldung wurde nicht abgeschlossen.") + (" " + t if t else "")))
        return
    if art == "fehler":
        h.frage(_("„%s“ gleicht sich gerade nicht ab") % q.get_display_name(), text or _("Der Server antwortet nicht."),
                [(_("Noch einmal versuchen"), "neu"), (_("Neu anmelden …"), "wort")],
                lambda w: d.neu_verbinden(q) if w == "neu" else w and Passwort(h, q, sorte).present())
        return
    Passwort(h, q, sorte, art == "sicherheit").present()


def konten_oeffnen(h):
    try:
        Gio.Subprocess.new([GOA], Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_SILENCE)
    except GLib.Error as f:
        h.fehler(_("Die Online-Konten lassen sich nicht öffnen."), f)


class Passwort(Gtk.Window):
    """Passwort eines bestehenden Kontos erneuern; geprüft wird, bevor es gespeichert ist"""

    def __init__(self, h, q, sorte, sicherheit=False):
        super().__init__(title=_("Anmelden"), transient_for=h, modal=True, window_position=Gtk.WindowPosition.CENTER_ON_PARENT, default_width=430,
                         resizable=False, type_hint=Gdk.WindowTypeHint.DIALOG)
        self.h, self.q, self.pem = h, q, None
        self.get_style_context().add_class("kalender")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=20)
        kopf = Gtk.Box(spacing=12)
        kopf.pack_start(Zeichen(sorte, 40), False, False, 0)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        v.pack_start(etikett(q.get_display_name(), "gross"), False, False, 0)
        a = q.get_extension("Authentication")
        self.nutzer = a.get_user() or (q.get_extension("Collection").get_identity() if q.has_extension("Collection") else "")
        v.pack_start(etikett(" · ".join(x for x in (self.nutzer, a.get_host()) if x), "klein"), False, False, 0)
        kopf.pack_start(v, True, True, 0)
        box.pack_start(kopf, False, False, 0)
        if sorte == "icloud":
            box.pack_start(schritt("!", _("Apple verlangt hier ein <b>App-Passwort</b>. Wer das Passwort des Apple-Accounts ändert, braucht ein neues."),
                                   knopf(_("Apple-Seite öffnen"), klasse="klein-knopf", tun=lambda: h.web(zugang.APPLE_SEITE))), False, False, 0)
        self.n, self.w = Feld(text=self.nutzer), Feld("", True)
        box.pack_start(tabelle(*([] if self.nutzer else [(_("Benutzername"), self.n)]), (_("Passwort"), self.w)), False, False, 0)
        self.fehler = etikett("", "rot", brechen=True, breite=48)
        self.fehler.set_no_show_all(True)
        box.pack_start(self.fehler, False, False, 0)
        u = Gtk.Box(spacing=8)
        self.dreher = Gtk.Spinner()
        u.pack_start(self.dreher, False, False, 0)
        self.ok = knopf(_("Anmelden"), klasse="suggested-action", tun=self._los)
        self.ok.set_can_default(True)
        u.pack_end(self.ok, False, False, 0)
        u.pack_end(knopf(_("Abbrechen"), tun=self.destroy), False, False, 0)
        box.pack_start(u, False, False, 0)
        self.add(box)
        box.show_all()
        self.set_default(self.ok)
        self.w.grab_focus()
        self.weg = False
        self.connect("destroy", lambda *_a: setattr(self, "weg", True))
        self.connect("key-press-event", lambda _w, ev: ev.keyval == Gdk.KEY_Escape and (self.destroy() or True))
        if sicherheit:
            self._sagen(_("Der Server weist sich mit einem neuen Zertifikat aus. Beim Anmelden wird es angezeigt."))

    def _sagen(self, t):
        self.fehler.set_text(t)
        self.fehler.show()

    def _los(self):
        d, q, wort, nutzer = self.h.daten, self.q, self.w.get_text(), self.nutzer or self.n.wert
        if not wort:
            return
        url = q.get_extension("Collection").get_calendar_url() if q.has_extension("Collection") else ""
        abo = "" if url else _uri(q)
        pem = self.pem
        self.ok.set_sensitive(False)
        self.dreher.start()

        def arbeit():
            if url:
                zugang.pruefen(url, nutzer, wort, pem)
            elif abo and q.get_parent() == "webcal-stub":
                zugang.abo_lesen(abo, nutzer, wort)
            a = q.get_extension("Authentication")
            if a.get_user() != nutzer or pem or a.get_method() == "none":
                a.set_user(nutzer)
                if a.get_method() == "none":
                    a.set_method("plain/password")
                if pem:
                    zugang.vertrauen_setzen(q, a.get_host(), pem)
                q.write_sync(None)

        def da(_e, f):
            if self.weg:
                return
            self.dreher.stop()
            self.ok.set_sensitive(True)
            if isinstance(f, Zugangsfehler) and f.art == "zertifikat" and pem is None:
                d._los(lambda: zugang.zertifikat(url), zeigen, still=True)
            elif f:
                self._sagen(getattr(f, "message", str(f)))
            else:
                d.passwort_setzen(q, wort, lambda fe: fe and self.h.fehler(_("Das hat nicht geklappt:"), fe))
                self.destroy()

        def zeigen(p, f):
            if f or self.weg:
                self._sagen(str(f))
                return

            def ja(j):
                if j:
                    self.pem = p
                    self._los()
            self.h.frage(_("Diesem Server vertrauen?"), _("Fingerabdruck:\n%s") % zugang.fingerabdruck(p), [(_("Vertrauen"), True)], ja, oben=self)
        d._los(arbeit, da, still=True)
