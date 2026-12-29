"""Das Hauptfenster: Werkzeugleiste, Seitenleiste, Ansichten und alles, was man mit Terminen tun kann."""
import datetime as dt
import os
import re
import tempfile
import urllib.parse

from gi.repository import Gdk, Gio, GLib, Gtk

from . import ical
from .daten import GEDULD
from .editor import Editor
from .felder import eintrag, knopf, menue_zeigen
from .flaeche import Flaeche, an_uhr, geschoben, nach, neuer_geist, rechteck
from .ical import EIN_TAG, Entwurf, lokal, ortszone
from .jahr import Jahr
from .karte import Karte, Tagesblase, klartext, zeitraum
from .liste import Aufgaben, Liste, Suche, etikett
from .malen import Thema
from .monat import Monat
from .seite import Kalenderblase, Seite
from .tage import Tage
from .text import C_, NAME, _

ANSICHTEN = ("tag", "tage", "woche", "monat", "jahr", "liste", "aufgaben")


def ansicht_name(a, einst):
    return {"tag": C_("Ansicht", "Tag"), "tage": _("%d Tage") % einst["tage_anzahl"], "woche": _("Woche"), "monat": _("Monat"), "jahr": C_("Ansicht", "Jahr"),
            "liste": _("Liste"), "aufgaben": _("Aufgaben")}[a]


def vorgabe_wecker(einst, ganztags):
    """Erinnerung für neue Termine nach den Einstellungen"""
    if ganztags:
        n = einst["wecker_ganztags"]
        return [("vor", n * 1440 - einst["ganztags_um"] * 60, None)] if n >= 0 else []
    return [("vor", einst["wecker"], None)] if einst["wecker"] >= 0 else []


class Fenster(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=NAME)
        self.app, self.daten, self.einst, self.ft = app, app.daten, app.einst, app.feiertage
        self._stellt = False
        self.auswahl = set()
        self.gewaehlt = []              # die Termine dazu
        self.blase = None
        self._cache = {}
        self._ablage = []               # kopierte Entwürfe
        self._melde_uhr = self._lade_uhr = self._such_uhr = 0
        self.get_style_context().add_class("kalender")
        self.thema = Thema(self)
        g = self.einst["fenster"]
        schirm = self.get_display().get_primary_monitor() or self.get_display().get_monitor(0)
        platz = schirm.get_workarea() if schirm else None
        if platz and platz.width > 300:
            g = [min(g[0], platz.width), min(g[1], platz.height)]
        self.set_default_size(*g)
        self.set_size_request(720, 480)
        if self.einst["voll"]:
            self.maximize()
        self._bauen()
        self._aktionen()
        d = self.daten
        self._gesagt = set()                # von diesen Kalendern wissen wir schon, dass sie noch laden
        self._oeffnet = None
        d.connect("kalender", lambda *_a: self._kalender_neu())
        d.connect("termine", lambda *_a: self._termine_neu())
        d.connect("aufgaben", lambda *_a: self._termine_neu())
        d.connect("anmelden", lambda *_a: self.seite.auffrischen())
        d.connect("laden", self._laden)
        d.connect("schritte", lambda *_a: self._schritte())
        d.connect("bereit", lambda *_a: self._bereit())
        self.connect("style-updated", lambda *_a: self._thema_neu())
        self.connect("delete-event", lambda *_a: self.schliessen() or True)
        self.connect("key-press-event", self._taste)
        self.connect("window-state-event", lambda _w, ev: self.einst.__setitem__("voll", bool(ev.new_window_state & Gdk.WindowState.MAXIMIZED)))
        self.drag_dest_set(Gtk.DestDefaults.ALL, [Gtk.TargetEntry.new("text/uri-list", 0, 1)], Gdk.DragAction.COPY)
        self.connect("drag-data-received", self._fallen)
        self.show_all()
        self.meldung.hide()
        self.lader.hide()
        self.seite.set_visible(self.einst["seitenleiste"])
        self.seite.monate_bauen()
        self._minute = GLib.timeout_add_seconds(5, self._takt)
        self._jetzt = (dt.datetime.now().replace(second=0, microsecond=0), os.path.realpath("/etc/localtime"))
        self.wechseln(self.einst["ansicht"] if self.einst["ansicht"] in ANSICHTEN else "woche")
        if self.daten.registry:
            self._bereit()

    # ================================================================ Aufbau
    def _bauen(self):
        aussen = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        leiste = Gtk.Box(spacing=4)
        leiste.get_style_context().add_class("leiste")
        self.k_seite = knopf(symbol="sidebar-show-symbolic", tipp=_("Seitenleiste"), tun=lambda: self.activate_action("seitenleiste", None))
        leiste.pack_start(self.k_seite, False, False, 0)
        self.k_neu = knopf(symbol="list-add-symbolic", tipp=_("Neuer Termin"), tun=lambda: self.schnell())
        leiste.pack_start(self.k_neu, False, False, 0)
        self.titel = etikett("", "monatstitel")
        leiste.pack_start(self.titel, False, True, 8)
        self.lader = Gtk.Spinner()
        self.lader.set_tooltip_text(_("Wird abgeglichen …"))
        leiste.pack_start(self.lader, False, False, 0)
        self.suche = Gtk.SearchEntry(placeholder_text=_("Suchen"), width_chars=13)
        self.suche.connect("search-changed", lambda *_a: self._suchen())
        self.suche.connect("stop-search", lambda *_a: self._suche_aus())
        leiste.pack_end(self.suche, False, False, 0)
        nav = Gtk.Box(spacing=0)
        nav.get_style_context().add_class("blaettern")
        nav.pack_start(knopf(symbol="go-previous-symbolic", tipp=C_("blättern", "Zurück"), tun=lambda: self.ansicht.blaettern(-1)), False, False, 0)
        nav.pack_start(knopf(_("Heute"), tipp=_("Zu heute"), tun=lambda: self.gehe(dt.date.today())), False, False, 0)
        nav.pack_start(knopf(symbol="go-next-symbolic", tipp=C_("blättern", "Weiter"), tun=lambda: self.ansicht.blaettern(1)), False, False, 0)
        leiste.pack_end(nav, False, False, 4)
        self.schalter = Gtk.Box()
        self.schalter.get_style_context().add_class("ansichten")
        leiste.pack_end(self.schalter, False, False, 4)
        aussen.pack_start(leiste, False, False, 0)
        mitte = Gtk.Box()
        self.stapel = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=150, homogeneous=False)
        self.ansichten = {}
        self.seite = Seite.__new__(Seite)
        self.art = "woche"
        self._ansicht_bauen("woche")
        self.seite.__init__(self)
        mitte.pack_start(self.seite, False, False, 0)
        self.suchliste = Suche(self)
        self.stapel.add_named(self.suchliste, "suche")
        auf = Gtk.Overlay()
        auf.add(self.stapel)
        self.meldung = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.CROSSFADE, halign=Gtk.Align.CENTER, valign=Gtk.Align.END, margin_bottom=18)
        r = Gtk.Box(spacing=10)
        r.get_style_context().add_class("meldung")
        self.melde_text = Gtk.Label()
        self.melde_knopf = Gtk.Button()
        self.melde_knopf.connect("clicked", self._melde_klick)
        r.pack_start(self.melde_text, False, False, 0)
        r.pack_start(self.melde_knopf, False, False, 0)
        self.meldung.add(r)
        auf.add_overlay(self.meldung)
        self.empfang = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, halign=Gtk.Align.END, valign=Gtk.Align.END, margin=18)
        self.empfang.get_style_context().add_class("empfang")
        self.empfang.set_no_show_all(True)
        auf.add_overlay(self.empfang)
        mitte.pack_start(auf, True, True, 0)
        aussen.pack_start(mitte, True, True, 0)
        self.add(aussen)
        self.schalter_bauen()

    def schalter_bauen(self):
        for k in self.schalter.get_children():
            self.schalter.remove(k)
        self.schaltknoepfe = {}
        for a in ANSICHTEN:
            if a in self.einst["ansichten"]:
                b = Gtk.ToggleButton(label=ansicht_name(a, self.einst))
                b.connect("clicked", lambda _b, a=a: self._stellt or self.wechseln(a))
                self.schalter.pack_start(b, False, False, 0)
                self.schaltknoepfe[a] = b
        self.schalter.show_all()
        self._schalter_stellen()

    def _schalter_stellen(self):
        self._stellt = True             # set_active meldet sich sonst wie ein Klick
        for a, b in self.schaltknoepfe.items():
            b.set_active(a == self.art)
        self._stellt = False

    def _ansicht_bauen(self, art):
        if art not in self.ansichten:
            if art in ("tag", "tage", "woche"):
                w = Tage(self, art)
            else:
                w = {"monat": Monat, "jahr": Jahr, "liste": Liste, "aufgaben": Aufgaben}[art](self)
            self.ansichten[art] = w
            w.show_all()
            self.stapel.add_named(w, art)
        return self.ansichten[art]

    @property
    def ansicht(self):
        return self.ansichten[self.art]

    @property
    def karten_ort(self):
        return getattr(self.ansicht, "karten_ort", self.ansicht)

    # ================================================================ Ansicht wechseln
    def wechseln(self, art, tag=None):
        self.karten_zu()
        neu = art not in self.ansichten
        alt = self.ansicht
        ziel = tag or (alt.tag if self.art != "aufgaben" else getattr(self, "_letzter", dt.date.today()))
        if self.art != "aufgaben":
            self._letzter = ziel
        # aus dem Monat in die Woche: ist heute im gezeigten Monat, dann dorthin
        heute = dt.date.today()
        if tag is None and self.art in ("monat", "jahr") and art in ("tag", "tage", "woche", "liste"):
            if ziel.year == heute.year and (self.art == "jahr" or ziel.month == heute.month):
                ziel = heute
        w = self._ansicht_bauen(art)
        alt.entwurf = None
        self.art = art
        self.einst["ansicht"] = art
        if neu or w.tag != ziel or tag:
            w.setzen(ziel, False)
        w.neu_laden()
        self.stapel.set_visible_child_name(art)
        if self.suche.get_text():
            self.suche.set_text("")
        if isinstance(w, Flaeche):
            w.grab_focus()
        self._schalter_stellen()
        self.titel_neu()

    def zeigen(self, tag, art=None):
        if art and art != self.art:
            self.wechseln(art, tag)
        else:
            self.gehe(tag)

    def gehe(self, tag):
        if self.art == "aufgaben":
            self.wechseln("woche", tag)
            return
        if self.stapel.get_visible_child_name() == "suche":
            self._suche_aus()
        self.karten_zu()
        self.ansicht.setzen(tag)
        self.titel_neu()

    def titel_neu(self):
        a = self.ansicht
        t = a.titel()
        self.titel.set_markup("<b>%s</b>" % re.sub(r"( \d{4})", r"</b>\1<b>", GLib.markup_escape_text(t)))
        self.set_title("%s – %s" % (NAME, t))
        self.seite.tag_setzen(a.tag)

    def _zoomen(self, faktor):
        a = self.ansicht
        if not (isinstance(a, Flaeche) and a.kneift()):
            a.zoomen(faktor)

    def alles_neu(self):
        """nach geänderten Einstellungen"""
        self._cache.clear()
        for w in self.ansichten.values():
            w.stand = None
            w.neu_laden()
        self.ansicht.setzen(self.ansicht.tag, False)
        self.schalter_bauen()
        self.seite.stand = None
        self.seite.auffrischen()
        self.seite.queue_draw()
        self.titel_neu()

    def _thema_neu(self):
        self.thema.lesen()
        self.queue_draw()

    # ================================================================ Daten
    def _bereit(self):
        if self.daten.registry is None:
            self.melden(_("Der Kalenderdienst antwortet nicht. Ist „evolution-data-server“ installiert?"))
            return
        self._kalender_neu()
        self._termine_neu()
        self._empfang_zeigen()
        self.app.bereit(self)

    def _kalender_neu(self):
        self._cache.clear()
        self.seite.auffrischen()
        self.ansicht.neu_laden()
        self.seite.queue_draw()
        if self.empfang.get_visible():
            self._empfang_zeigen()
        neu = self.daten.laedt - self._gesagt
        if neu:
            self._gesagt |= neu
            self.melden(_("„%s“ wird noch geladen. Das erste Mal kann bei vielen Terminen länger dauern.")
                        % self.daten.kalender[min(neu)].name)

    def _termine_neu(self):
        self._cache.clear()
        if self.gewaehlt:
            self._auswahl_nachziehen()
        if self.ansicht.get_mapped() or not self.get_mapped():
            self.ansicht.neu_laden()
        self.seite.monatsbox.queue_draw()

    def _laden(self, _d, ja):
        if self._lade_uhr:
            GLib.source_remove(self._lade_uhr)
            self._lade_uhr = 0

        def zeigen():
            self._lade_uhr = 0
            self.lader.show()
            self.lader.start()
            return False
        if ja:          # Schnelles bleibt unsichtbar, nur Langsames dreht sich
            self._lade_uhr = GLib.timeout_add(450, zeigen)
        else:
            self.lader.stop()
            self.lader.hide()

    def eintraege(self, von, bis):
        s = (von, bis)
        if s not in self._cache:
            if len(self._cache) > 60:
                self._cache.clear()
            e = self.einst
            aus = [t for t in self.daten.termine(von, bis) if e["abgelehnte"] or t.antwort != "DECLINED"]
            if e["aufgaben_im_kalender"]:
                n = len(aus)
                aus += [t for t in self.daten.aufgaben(e["erledigte"]) if t.beginn is not None and von <= t.erster_tag < bis]
                if len(aus) > n:
                    aus.sort(key=lambda t: t.ordnung)
            self._cache[s] = aus
        return self._cache[s]

    def farbe(self, t):
        if t.farbe:
            return t.farbe
        k = self.daten.kalender.get(t.kal)
        return k.farbe if k else "#8e8e93"

    def feiertag(self, tag):
        return self.ft.feiertag(tag) if self.einst["feiertage_an"] else None

    def fremd(self, t):
        """von jemand anderem eingeladen: Zeit und Titel gehören dem Organisator"""
        return bool(t.organisator) and bool(t.antwort) and t.organisator[1] not in self.daten.meine_adressen(t.kal)

    def loeschbar(self, t):
        k = self.daten.kalender.get(t.kal)
        return bool(k and k.schreibbar)

    def schreibbar(self, t):
        return self.loeschbar(t) and not self.fremd(t)

    def kann_neu(self):
        return self.daten.standard() is not None

    def orte(self):
        n = {}
        for fach in self.daten.cache.values():
            for ts in fach.values():
                for t in ts:
                    if t.ort and "\n" not in t.ort and not t.ort.startswith("http"):
                        n[t.ort] = n.get(t.ort, 0) + 1
        return [o for o, _k in sorted(n.items(), key=lambda x: -x[1])[:300]]

    def kontakte(self, fertig):
        from . import kontakte
        kontakte.holen(self.daten, fertig)

    def kurztext(self, t):
        a, b = zeitraum(t) if t.art != "aufgabe" else (zeitraum(t)[0], "")
        k = self.daten.kalender.get(t.kal)
        return "\n".join(x for x in (t.titel or _("Ohne Titel"), " ".join(y for y in (a, b) if y), t.ort, k.name if k else "") if x)

    # ================================================================ Auswahl und Blasen
    def auswaehlen(self, ts, dazu=False):
        if dazu:
            ids = {t.id for t in ts}
            ts = [t for t in self.gewaehlt if t.id not in ids] + [t for t in ts if t.id not in self.auswahl]
        self.auswahl_setzen(ts)
        self.ansicht.queue_draw()
        if len(ts) == 1 and isinstance(self.ansicht, Flaeche):     # der Vorleser sagt den Termin an
            self.ansicht.get_accessible().set_name(self.kurztext(ts[0]).replace("\n", ", "))

    def auswahl_setzen(self, ts):
        self.gewaehlt, self.auswahl = list(ts), {t.id for t in ts}
        self._schritte()

    def _auswahl_nachziehen(self):
        """nach dem Nachladen gelten die frischen Termine"""
        ts = {t.id: t for t in self.daten.termine(min(t.erster_tag for t in self.gewaehlt) - EIN_TAG,
                                                  max(t.letzter_tag for t in self.gewaehlt) + EIN_TAG)}
        self.gewaehlt = [ts.get(t.id, t) for t in self.gewaehlt]

    def karten_zu(self):
        if self.blase and not isinstance(self.blase, Editor):
            self.blase.popdown()

    def blase_zu(self, b):
        if self.blase is b:
            self.blase = None

    def _blase(self, b):
        if self.blase and self.blase is not b:
            self.blase.popdown()
        self.blase = b
        b.popup()

        def sehen():
            """Zeigt die Blase auf etwas, das gerade weggerollt ist, blendet GTK sie aus: dann in die Mitte damit"""
            if self.blase is b and not b.get_mapped() and self.get_mapped():
                b.set_relative_to(self.stapel)
                b.set_pointing_to(self._mitte(self.stapel))
                b.set_position(Gtk.PositionType.BOTTOM)
                b.popup()
            return False
        GLib.idle_add(sehen)

    def karte_zeigen(self, t, widget, rect):
        self._blase(Karte(self, t, widget, rect))

    def tag_liste(self, tag, widget, tr):
        self._blase(Tagesblase(self, tag, widget, rechteck(tr.x, tr.y, tr.b, tr.h)))

    def bearbeiten(self, t, widget=None, rect=None):
        if t.art == "feiertag":
            return
        if not self.schreibbar(t):
            if rect is not None:
                self.karte_zeigen(t, widget, rect)
            return
        widget = widget or self.karten_ort
        rect = rect or self.ansicht.rect_von(t) or self._mitte(widget)

        self._oeffnet = kennung = object()

        def warten():
            if self._oeffnet is kennung:
                self.melden(_("Termin wird geöffnet …"))
            return False

        def zu_lang():
            if self._oeffnet is kennung:
                self._oeffnet = None        # viel später soll nichts mehr aufspringen
                self.melden(_("Der Kalender wird gerade abgeglichen. Bitte gleich noch einmal versuchen."))
            return False
        GLib.timeout_add(500, warten)
        GLib.timeout_add(int(GEDULD * 1000), zu_lang)

        def da(e, fehler):
            if self._oeffnet is not kennung:
                return
            self._oeffnet = None
            if fehler or e is None:
                self.fehler(_("Der Termin lässt sich nicht öffnen."), fehler)
                return
            self._blase(Editor(self, widget, rect, e, t, lambda n, a: self.aendern(t, n, a)))
        self.daten.eintrag(t, da)

    def _mitte(self, widget):
        return rechteck(widget.get_allocated_width() / 2 - 40, min(160, widget.get_allocated_height() / 3), 80, 20)

    def entwurf_zeigen(self, g, statt=None):
        a = self.ansicht
        a.entwurf = g
        if isinstance(a, Flaeche):
            a.queue_draw()

    def neu_bei(self, w, ende, widget, ganztags=True):
        """Neuer Termin an dieser Stelle; ganztags=None: im Monat, mit einer vernünftigen Uhrzeit"""
        if not self.kann_neu():
            self.melden(_("Es gibt noch keinen Kalender, in den geschrieben werden kann."), _("Hinzufügen"), self.kalender_neu)
            return
        if isinstance(w, dt.datetime):
            e = Entwurf(beginn=w, ende=ende or nach(w, self.einst["dauer"]))
        elif ganztags:
            e = Entwurf(beginn=w, ende=ende or w + EIN_TAG, ganztags=True)
        else:
            j = dt.datetime.now(ortszone())
            h = j.hour + 1 if w == j.date() and 7 <= j.hour < 22 else max(9, self.einst["arbeit_von"])
            b = an_uhr(w, h * 60)
            e = Entwurf(beginn=b, ende=nach(b, self.einst["dauer"]))
        e.wecker = vorgabe_wecker(self.einst, e.ganztags)
        self.entwurf_bearbeiten(e)

    def entwurf_bearbeiten(self, e):
        """Editor für etwas Neues; der Entwurf steht schon im Kalender"""
        if e.kal is None:
            k = self.daten.standard("Task List" if e.art == "aufgabe" else "Calendar")
            e.kal = k.uid if k else None
        a = self.ansicht
        g = None
        if e.art != "aufgabe":
            g = neuer_geist(self, lokal(e.beginn), lokal(e.ende), e.ganztags)
            g.titel, g.kal = e.titel, e.kal
            if isinstance(a, Flaeche) and hasattr(a, "tage") and not a.tage()[0] <= g.erster_tag <= a.tage()[-1] or \
                    isinstance(a, Monat) and (g.erster_tag.year, g.erster_tag.month) != (a.tag.year, a.tag.month):
                self.gehe(g.erster_tag)
            if hasattr(a, "hin"):
                a.hin(g)
            self.entwurf_zeigen(g)

        def auf():
            w = self.karten_ort
            r = a.rect_von(g) if g is not None and isinstance(a, Flaeche) else None
            self._blase(Editor(self, w, r or self._mitte(w), e, None, lambda n, _a: self.anlegen(n)))
            return False
        GLib.timeout_add(40 if g is None or not getattr(a, "_lauf", None) or not a._lauf.uhr else 300, auf)

    def schnell(self, text=""):
        from .schnellfeld import Schnell
        if not self.kann_neu():
            self.neu_bei(dt.date.today(), None, self)
            return
        self._blase(Schnell(self, self.k_neu, rechteck(0, 0, self.k_neu.get_allocated_width(), self.k_neu.get_allocated_height()), text))

    # ================================================================ Änderungen
    def fehler(self, text, fehler=None):
        m = getattr(fehler, "message", str(fehler)) if fehler else ""
        self.melden(text + (" " + m if m else ""))

    def _nach(self, text, s, fehler, widerruf=True):
        if fehler:
            self.fehler(_("Das hat nicht geklappt:"), fehler)
        elif text:
            self.melden(text, _("Widerrufen") if widerruf else None, self.widerrufen if widerruf else None)

    def anlegen(self, e, zeigen=False):
        def fertig(s, fehler):
            self._nach(None, s, fehler)
            if not fehler and e.gaeste:
                self._einladen(e, s)
        self.daten.neu(e, fertig)
        if zeigen and e.art == "termin":
            tag = lokal(e.beginn).date() if not e.ganztags else e.beginn
            a = self.ansicht
            if self.art != "aufgaben" and not (hasattr(a, "tage") and a.tage()[0] <= tag <= a.tage()[-1]):
                self.gehe(tag)
            g = neuer_geist(self, lokal(e.beginn), lokal(e.ende), e.ganztags)
            if hasattr(a, "hin"):
                GLib.timeout_add(320, lambda: a.hin(g) and False)

    def aendern(self, t, neu, alt):
        """Fragt bei Serien nach und sichert"""
        def los(umfang):
            if umfang is None:
                self._termine_neu()
                return

            def fertig(s, fehler):
                self._nach(None, s, fehler)
                if not fehler and neu.gaeste:
                    self._einladen(neu, s)
            self.daten.aendern(t, neu, alt, umfang, fertig)
        if t.serie and t.art == "termin":
            anders = neu.unterschiede(alt)
            if "regel" in anders and not t.ausnahme:
                if alt.regel is None:
                    los("alle")
                else:
                    self.frage(_("Wiederholung ändern"), _("„%s“ wiederholt sich. Wofür gilt die Änderung?") % (alt.titel or _("Ohne Titel")),
                               [(_("Alle künftigen"), "kuenftige"), (_("Ganze Serie"), "alle")], los)
                return
            self.frage(_("Termin einer Serie ändern"), _("„%s“ wiederholt sich. Wofür gilt die Änderung?") % (alt.titel or _("Ohne Titel")),
                       [(_("Nur dieser"), "diese"), (_("Alle künftigen"), "kuenftige"), (_("Ganze Serie"), "alle")], los)
        else:
            los("alle")

    def verschoben(self, t, beginn, ende, ganztags, kopie, widget=None):
        """nach dem Ziehen"""
        self.daten.vorgriff(t if not kopie else t.kopie(rid="kopie", uid="kopie"), Entwurf(
            titel=t.titel, ort=t.ort, beginn=beginn, ende=ende, ganztags=ganztags, farbe=t.farbe, frei=t.frei, status=t.status, kal=t.kal,
            faellig=beginn, prio=t.prio, notiz=t.notiz))

        def da(alt, fehler):
            if fehler or alt is None:
                self.fehler(_("Das hat nicht geklappt:"), fehler)
                self.daten._geaendert(t.kal)
                return
            neu = alt.kopie()
            if t.art == "aufgabe":
                neu.faellig, neu.ganztags = beginn, ganztags
                self.daten.aendern(t, neu, alt, "alle", lambda s, f: self._nach(None, s, f))
                return
            z = alt.beginn.tzinfo if isinstance(alt.beginn, dt.datetime) else None
            neu.beginn, neu.ende, neu.ganztags = beginn, ende, ganztags
            if not ganztags and z is not None:          # die Zeitzone des Termins bleibt
                neu.beginn, neu.ende = beginn.astimezone(z), ende.astimezone(z)
            if ganztags != t.ganztags:
                neu.wecker = vorgabe_wecker(self.einst, ganztags) if alt.wecker else []
            if kopie:
                neu.regel = None
                self.daten.neu(neu, lambda s, f: self._nach(None, s, f))
            else:
                self.aendern(t, neu, alt)
        self.daten.eintrag(t, da)

    def loeschen(self, ts, umfang=None):
        ts = [t for t in ts if self.loeschbar(t)]
        if not ts:
            return

        def los(u):
            if u:
                self.auswahl_setzen([])
                text = _("%d Termine gelöscht") % len(ts) if len(ts) > 1 else _("„%s“ gelöscht") % (ts[0].titel or _("Ohne Titel"))
                self.daten.loeschen(ts, u, lambda s, f: self._nach(text, s, f))
        serien = [t for t in ts if t.serie and t.art == "termin"]
        if serien and umfang is None:
            text = _("„%s“ wiederholt sich. Was soll gelöscht werden?") % (serien[0].titel or _("Ohne Titel")) if len(ts) == 1 else \
                _("Darunter sind Termine, die sich wiederholen. Was soll gelöscht werden?")
            self.frage(_("Termin einer Serie löschen"), text, [(_("Nur dieser") if len(ts) == 1 else _("Nur die gewählten"), "diese"),
                                                               (_("Alle künftigen"), "kuenftige"), (_("Ganze Serie"), "alle")], los, True)
        else:
            los(umfang or "alle")

    def frage(self, titel, text, knoepfe, fertig, gefahr=False, oben=None):
        """Rückfrage mit bis zu drei Antworten; fertig(None) bei Abbrechen"""
        d = Gtk.MessageDialog(transient_for=oben or self, modal=True, destroy_with_parent=True, message_type=Gtk.MessageType.OTHER, text=titel)
        d.format_secondary_text(text)
        d.get_style_context().add_class("kalender")
        d.add_button(_("Abbrechen"), Gtk.ResponseType.CANCEL)
        for i, (wort, _w) in enumerate(knoepfe):
            b = d.add_button(wort, i)
            if i == 0:
                b.get_style_context().add_class("destructive-action" if gefahr else "suggested-action")
        d.set_default_response(0)

        def antwort(_d, r):
            d.destroy()
            fertig(knoepfe[r][1] if 0 <= r < len(knoepfe) else None)
        d.connect("response", antwort)
        d.show_all()
        return d

    def abhaken(self, t):
        self.daten.abhaken(t, not t.erledigt, lambda s, f: self._nach(_("Erledigt") if not t.erledigt else None, s, f))

    def aufgabe_neu(self, text, liste=None):
        from .schnell import verstehen
        f = verstehen(text)
        e = Entwurf(art="aufgabe", titel=f.titel or text, kal=liste or getattr(self.daten.standard("Task List"), "uid", None), regel=f.regel)
        if f.tag or f.von or f.regel:
            b, _e, ganz = f.zeiten(None, 30)
            e.faellig, e.ganztags = b, ganz
            e.wecker = [("vor", 0, None)] if not ganz else vorgabe_wecker(self.einst, True)
        if e.kal is None:
            self.melden(_("Es gibt noch keine Aufgabenliste."), _("Anlegen"), lambda: self.kalender_neu(art="Task List"))
            return
        self.daten.neu(e, lambda s, fe: self._nach(None, s, fe))

    def antworten(self, t, antwort):
        def los(u):
            if u:
                self.daten.antworten(t, antwort, u, lambda s, f: self._nach(None, s, f) or (not f and self._antwort_mail(t, antwort)))
        if t.serie:
            self.frage(_("Einladung zu einer Serie"), _("Wofür gilt die Antwort?"), [(_("Ganze Serie"), "alle"), (_("Nur dieser"), "diese")], los)
        else:
            los("alle")

    # ---------------------------------------------------------------- Einladungen per Mail, wenn der Server keine verschickt
    def _verschickt_selbst(self, kal):
        c = self.daten.clients.get(kal)
        return bool(c and c.check_save_schedules())

    def _einladen(self, e, s):
        if s is None or self._verschickt_selbst(e.kal):
            return
        ich = {a.lower() for a in self.daten.meine_adressen(e.kal)}
        an = [g[1] for g in e.gaeste if g[1].lower() not in ich]
        if not an:
            return
        ics = ical.zusammen([ical.aus_text(x) for x in s.teile[0][3]], "REQUEST")
        self.melden(_("Dieser Kalender verschickt keine Einladungen."), _("Per Mail senden"),
                    lambda: self.mail(an, _("Einladung: %s") % e.titel, ics))

    def _antwort_mail(self, t, antwort):
        if self._verschickt_selbst(t.kal) or not t.organisator:
            return

        def da(text, fehler):
            if fehler:
                return
            es, _n, _m, _z = ical.eintraege(text)
            ics = ical.zusammen(es[0][1], "REPLY")
            wort = {"ACCEPTED": _("Zusage"), "DECLINED": _("Absage")}.get(antwort, _("Vielleicht"))
            self.melden(_("Die Antwort ist gemerkt."), _("Per Mail schicken"), lambda: self.mail([t.organisator[1]], "%s: %s" % (wort, t.titel), ics))
        self.daten.text_von(t, da)

    def mail(self, an, betreff, ics):
        """Neue Nachricht in Thunderbird mit der .ics-Datei im Anhang"""
        ordner = tempfile.mkdtemp(prefix="kalender-")
        pfad = os.path.join(ordner, "Termin.ics")
        with open(pfad, "w", encoding="utf-8", newline="") as d:
            d.write(ics)
        sauber = lambda x: x.replace("'", "’").replace('"', "")      # noqa: E731 - Thunderbird trennt an diesen Zeichen
        teile = "to='%s',subject='%s',attachment='%s'" % (",".join(sauber(a) for a in an), sauber(betreff), GLib.filename_to_uri(pfad))
        try:
            Gio.Subprocess.new(["thunderbird", "-compose", teile], Gio.SubprocessFlags.NONE)
        except GLib.Error as f:
            self.fehler(_("Das Mailprogramm startet nicht."), f)

    # ================================================================ Menüs
    def menue(self, t, ev, wann, widget):
        m = Gtk.Menu()
        if t is None:
            if wann is not None and self.kann_neu():
                m.append(eintrag(_("Neuer Termin"), lambda: self.neu_bei(wann, None, widget, None if self.art in ("monat", "jahr") else True)))
                m.append(eintrag(_("Neue Aufgabe"), lambda: self.neue_aufgabe(wann)))
                m.append(eintrag(_("Einsetzen"), lambda: self.einsetzen(wann), aktiv=bool(self._ablage)))
                m.append(Gtk.SeparatorMenuItem())
            m.append(eintrag(_("Heute"), lambda: self.gehe(dt.date.today())))
            u = Gtk.Menu()
            for a in ANSICHTEN:
                u.append(eintrag(ansicht_name(a, self.einst), lambda a=a: self.wechseln(a), a == self.art))
            m.append(eintrag(_("Ansicht"), unter=u))
        else:
            self._termin_eintraege(m, t, widget)
        menue_zeigen(m, widget, ev)

    def termin_menue(self, t, knopf_):
        m = Gtk.Menu()
        self._termin_eintraege(m, t, None)
        menue_zeigen(m, knopf_)

    def _termin_eintraege(self, m, t, widget):
        if t.art == "feiertag":
            m.append(eintrag(_("Einstellungen …"), lambda: self.einstellungen("feiertage")))
            return
        darf = self.schreibbar(t)
        r = self.ansicht.rect_von(t)
        if t.art == "aufgabe":
            m.append(eintrag(_("Offen") if t.erledigt else _("Erledigt"), lambda: self.abhaken(t), aktiv=darf))
        else:
            m.append(eintrag(_("Anzeigen"), lambda: self.karte_zeigen(t, self.karten_ort, r or self._mitte(self.karten_ort))))
        m.append(eintrag(_("Bearbeiten …"), lambda: self.bearbeiten(t), aktiv=darf))
        if t.link:
            m.append(eintrag(_("Videotreffen beitreten"), lambda: self.web(t.link)))
        m.append(Gtk.SeparatorMenuItem())
        if darf:
            u, konto = Gtk.Menu(), None
            from .felder import kalender_liste
            for x in kalender_liste(self.daten, "Task List" if t.art == "aufgabe" else "Calendar"):
                if isinstance(x, str):
                    konto = x
                    u.append(eintrag(konto, aktiv=False))
                else:
                    u.append(eintrag(x[1], lambda k=x[0]: self._ein_feld(t, kal=k), x[0] == t.kal, x[2]))
            m.append(eintrag(C_("einer", "Kalender") if t.art == "termin" else _("Liste"), unter=u))
            if t.art == "termin":
                from .malen import FARBEN
                namen = (_("Rot"), _("Orange"), _("Gelb"), _("Grün"), _("Türkis"), _("Blau"), _("Indigo"), _("Lila"), _("Rosa"), _("Braun"), _("Grau"))
                u = Gtk.Menu()
                u.append(eintrag(_("Wie der Kalender"), lambda: self._ein_feld(t, farbe=""), not t.farbe))
                for f, n in zip(FARBEN, namen):
                    u.append(eintrag(n, lambda f=f: self._ein_feld(t, farbe=f), t.farbe == f, f))
                m.append(eintrag(_("Farbe"), unter=u))
                m.append(eintrag(_("Duplizieren"), lambda: self.duplizieren(t)))
        ts = self.gewaehlt if t.id in self.auswahl else [t]
        m.append(eintrag(_("Kopieren"), lambda: self.kopieren(ts)))
        if t.art == "termin":
            m.append(eintrag(_("Per Mail schicken …"), lambda: self.verschicken(t)))
            m.append(eintrag(_("Als Datei sichern …"), lambda: self.termin_sichern(t)))
        if self.loeschbar(t):
            m.append(Gtk.SeparatorMenuItem())
            m.append(eintrag(_("Löschen") if len(ts) < 2 else _("%d Termine löschen") % len(ts), lambda: self.loeschen(ts)))

    def _ein_feld(self, t, **k):
        self.karten_zu()

        def da(alt, fehler):
            if fehler or alt is None:
                self.fehler(_("Das hat nicht geklappt:"), fehler)
                return
            neu = alt.kopie()
            for a, b in k.items():
                setattr(neu, a, b)
            if neu.unterschiede(alt):
                if t.serie and "kal" in k:      # ein Kalenderwechsel betrifft sinnvoll die ganze Serie
                    self.daten.aendern(t, neu, alt, "alle", lambda s, f: self._nach(None, s, f))
                else:
                    self.aendern(t, neu, alt)
        self.daten.eintrag(t, da)

    def neue_aufgabe(self, wann=None):
        k = self.daten.standard("Task List")
        if k is None:
            self.kalender_neu(art="Task List")
            return
        e = Entwurf(art="aufgabe", kal=k.uid)
        if wann is not None:
            e.faellig, e.ganztags = wann, not isinstance(wann, dt.datetime)
            e.wecker = [("vor", 0, None)] if not e.ganztags else vorgabe_wecker(self.einst, True)
        self.entwurf_bearbeiten(e)

    # ================================================================ Kopieren und Einsetzen
    def kopieren(self, ts=None, fertig=None):
        ts = [t for t in (ts or self.gewaehlt) if t.art != "feiertag"]
        if not ts:
            return
        neu, offen = [], [len(ts)]
        texte = []

        def da(e, t):
            offen[0] -= 1
            if e:
                e.regel = None
                neu.append(e)
                texte.append(self.kurztext(t))
            if not offen[0]:
                neu.sort(key=lambda e: ical.vergleich(e.beginn or e.faellig or dt.date.today()))
                self._ablage = neu
                Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text("\n\n".join(texte), -1)
                self._ablage_text = "\n\n".join(texte)
                if fertig:
                    fertig()
        for t in ts:
            self.daten.eintrag(t, lambda e, _f, t=t: da(e, t))

    def ausschneiden(self):
        ts = self.gewaehlt
        self.kopieren(ts, lambda: self.loeschen(ts, "diese"))

    def einsetzen(self, wann=None):
        """Kopierte Termine auf den gewählten Tag; sonst wird Text aus der Zwischenablage zum Vorschlag"""
        text = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text() or ""
        if text.lstrip().startswith("BEGIN:VCALENDAR"):
            self.importieren(text)
            return
        if self._ablage and (wann is not None or text == getattr(self, "_ablage_text", None)):
            ziel = wann if wann is not None else self.ansicht.tag
            erster = self._ablage[0]
            if erster.art == "aufgabe":
                for e in self._ablage:
                    n = e.kopie()
                    n.faellig = ziel if isinstance(n.faellig, dt.date) else None
                    self.daten.neu(n)
                return
            basis = lokal(erster.beginn).date() if not erster.ganztags else erster.beginn
            d = (ziel.date() if isinstance(ziel, dt.datetime) else ziel) - basis
            for e in self._ablage:
                n = e.kopie()
                if isinstance(ziel, dt.datetime) and not e.ganztags and len(self._ablage) == 1:
                    n.beginn, n.ende = ziel, nach(ziel, (e.ende - e.beginn).total_seconds() / 60)
                else:
                    n.beginn, n.ende = ical.plus(e.beginn, d), ical.plus(e.ende, d)
                if n.kal not in [k.uid for k in self.daten.schreibbare()]:
                    n.kal = getattr(self.daten.standard(), "uid", None)
                self.daten.neu(n, lambda s, f: self._nach(None, s, f))
        elif text.strip():
            self.schnell(" ".join(text.split())[:200])

    def duplizieren(self, t=None):
        t = t or (self.gewaehlt[0] if self.gewaehlt else None)
        if t is None or t.art != "termin":
            return

        def da(e, fehler):
            if e:
                n = e.kopie()
                n.regel = None
                self.anlegen(n)
                self.melden(_("Dupliziert"), _("Widerrufen"), self.widerrufen)
        self.daten.eintrag(t, da)

    def widerrufen(self):
        self.karten_zu()
        self.daten.widerrufen(lambda s, f: self._nach(_("Widerrufen: %s") % s.text if s else None, s, f, False))

    def wiederholen(self):
        self.daten.wiederholen(lambda s, f: self._nach(_("Wiederholt: %s") % s.text if s else None, s, f, False))

    # ================================================================ Dateien
    def _datei(self, titel, sichern, name="", tun=None):
        d = Gtk.FileChooserNative(title=titel, transient_for=self, action=Gtk.FileChooserAction.SAVE if sichern else Gtk.FileChooserAction.OPEN)
        f = Gtk.FileFilter()
        f.set_name(_("Kalenderdateien (.ics)"))
        for m in ("*.ics", "*.ical", "*.ifb", "*.icalendar", "*.vcs"):
            f.add_pattern(m)
        d.add_filter(f)
        if sichern:
            d.set_current_name(re.sub(r'[/\\:*?"<>|]+', " ", name).strip()[:80] + ".ics")
            d.set_do_overwrite_confirmation(True)
        self._dialog = d

        def antwort(_d, r):
            p = d.get_filename()
            self._dialog = None
            if r == Gtk.ResponseType.ACCEPT and p:
                tun(p)
        d.connect("response", antwort)
        d.show()

    def _schreiben(self, pfad, text):
        try:
            with open(pfad, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            self.melden(_("Gesichert als „%s“") % os.path.basename(pfad))
        except OSError as f:
            self.fehler(_("Die Datei lässt sich nicht schreiben."), f)

    def termin_sichern(self, t):
        self.daten.text_von(t, lambda x, f: self.fehler(_("Das hat nicht geklappt:"), f) if f else self._datei(
            _("Termin sichern"), True, t.titel or _("Termin"), lambda p: self._schreiben(p, x)))

    def verschicken(self, t):
        def da(text, fehler):
            if not fehler:
                self.mail([], t.titel or _("Termin"), text)
        self.daten.text_von(t, da)

    def exportieren(self, k=None):
        if k is None:
            k = self.daten.kalender.get(self.gewaehlt[0].kal) if self.gewaehlt else self.daten.standard()
        if k is None:
            return
        self._datei(_("Kalender sichern"), True, k.name, lambda p: self.daten.ganzer_kalender(
            k.uid, lambda x, f: self.fehler(_("Das hat nicht geklappt:"), f) if f else self._schreiben(p, x)))

    def importieren_fragen(self, k=None):
        self._datei(_("Kalenderdatei öffnen"), False, tun=lambda p: self.datei_oeffnen(p, k))

    def datei_oeffnen(self, pfad, k=None):
        try:
            with open(pfad, "rb") as d:
                roh = d.read(60_000_000)
        except OSError as f:
            self.fehler(_("Die Datei lässt sich nicht lesen."), f)
            return
        text = roh.decode("utf-8-sig", "replace") if b"\0" not in roh[:200] else roh.decode("utf-16", "replace")
        self.importieren(text, k, os.path.splitext(os.path.basename(pfad))[0])

    def importieren(self, text, k=None, name=""):
        from .hinein import Hinein
        try:
            Hinein(self, text, k, name).present()
        except ValueError:
            self.melden(_("In dieser Datei steht kein Kalender."))

    def _fallen(self, _w, ctx, _x, _y, d, _i, zeit):
        for u in d.get_uris() or []:
            p = GLib.filename_from_uri(u)[0] if u.startswith("file:") else None
            if p:
                GLib.idle_add(lambda p=p: self.datei_oeffnen(p) and False)
        ctx.finish(True, False, zeit)

    # ================================================================ Kalender verwalten
    def kalender_neu(self, konto=None, art="Calendar"):
        from .malen import FARBEN
        frei = [f for f in FARBEN if f not in {k.farbe for k in self.daten.kalender.values()}] or list(FARBEN)

        def fertig(name, farbe):
            self.daten.kalender_neu(name, farbe, art, konto, lambda _u, f: self._nach(None, None, f))
        Kalenderblase(self, None, self.seite.plus, fertig, _("Neue Aufgabenliste") if art == "Task List" else _("Neuer Kalender"), farbe=frei[0]).set_position(
            Gtk.PositionType.TOP)

    def kalender_bearbeiten(self, k, widget):
        Kalenderblase(self, k, widget, lambda n, f: self.daten.kalender_aendern(k.uid, n if n != k.name else None, f if f != k.farbe else None,
                                                                                lambda fe: fe and self.fehler(_("Das hat nicht geklappt:"), fe)))

    def kalender_loeschen(self, k, oben=None):
        abo = k.konto_art == "webcal"
        self.frage(_("Abo „%s“ beenden?") % k.name if abo else _("„%s“ löschen?") % k.name,
                   _("Die Termine verschwinden aus dem Kalender. Beim Anbieter bleibt alles, wie es ist.") if abo else
                   _("Alle Termine darin gehen verloren, auf allen Geräten, die damit abgeglichen werden. Das lässt sich nicht widerrufen.")
                   if k.konto_art != "local" else _("Alle Einträge darin gehen verloren. Das lässt sich nicht widerrufen."),
                   [(C_("Abo", "Beenden") if abo else _("Löschen"), True)],
                   lambda ja: ja and self.daten.kalender_loeschen(k.uid, lambda f: f and self.fehler(_("Das hat nicht geklappt:"), f)), True, oben)

    def nur_dieser(self, k):
        for x in list(self.daten.kalender.values()):
            if not x.aufgaben:
                self.daten.sichtbar_setzen(x.uid, k is None or x.uid == k.uid)

    def satz_zeigen(self, uids):
        for x in list(self.daten.kalender.values()):
            if not x.aufgaben:
                self.daten.sichtbar_setzen(x.uid, x.uid in uids)

    def satz_merken(self, knopf_):
        def fertig(name, _farbe):
            uids = [k.uid for k in self.daten.kalender.values() if k.sichtbar and not k.aufgaben]
            self.einst["saetze"] = [s for s in self.einst["saetze"] if s[0] != name] + [[name, uids]]
        b = Kalenderblase(self, None, knopf_, fertig, _("Auswahl merken als"))
        b.set_position(Gtk.PositionType.TOP)
        b.get_child().get_children()[2].hide()

    def satz_weg(self, i):
        self.einst["saetze"] = [s for j, s in enumerate(self.einst["saetze"]) if j != i]

    def standard_setzen(self, k):
        self.einst["standard_aufgaben" if k.aufgaben else "standard"] = k.uid
        self.seite.auffrischen()

    def feiertage_um(self, art):
        self.einst[art + "_an"] = not self.einst[art + "_an"]
        self.feiertage_neu()

    def feiertage_neu(self):
        self.ft.vergessen()
        self._cache.clear()
        self.seite.auffrischen()
        self.ansicht.stand = None
        self.ansicht.neu_laden()
        self.seite.queue_draw()

    def abgleichen(self):
        self.daten.abgleichen(lambda: self.melden(_("Abgeglichen")))

    def einstellungen(self, seite=None):
        from .einstellfenster import Einstellfenster
        w = getattr(self, "_einst_w", None)
        if w is None:
            w = self._einst_w = Einstellfenster(self)
            w.connect("destroy", lambda *_a: setattr(self, "_einst_w", None))
        w.seite(seite)
        w.present()

    def konto_neu(self, art=None):
        from .konten import Kontofenster
        Kontofenster(self, art).present()

    def anmelden(self, uid):
        from .konten import anmelden
        anmelden(self, uid)

    def _empfang_zeigen(self):
        """Beim ersten Mal: freundlich zeigen, wie die eigenen Kalender hereinkommen"""
        for k in self.empfang.get_children():
            self.empfang.remove(k)
        konten = [k for k in self.daten.kalender.values() if k.konto_art not in ("local", "contacts")]
        if konten or self.einst["empfang_weg"]:
            self.empfang.hide()
            return
        kopf = Gtk.Box(spacing=8)
        kopf.pack_start(etikett(_("Willkommen im Kalender"), "gross"), True, True, 0)

        def weg():
            self.einst["empfang_weg"] = True
            self.empfang.hide()
        kopf.pack_end(knopf(symbol="window-close-symbolic", tipp=_("Schließen"), klasse="flach", tun=weg), False, False, 0)
        self.empfang.pack_start(kopf, False, False, 0)
        self.empfang.pack_start(etikett(_("Verbinde dein Konto, dann sind alle Termine vom iPhone, von Google oder aus der Arbeit hier und bleiben überall gleich."),
                                        brechen=True, breite=38), False, False, 0)
        self.empfang.pack_start(knopf(_("Konto hinzufügen"), klasse="suggested-action", tun=self.konto_neu), False, False, 0)
        from . import umzug
        if umzug.gefunden():
            self.empfang.pack_start(knopf(_("Termine aus Thunderbird übernehmen"), tun=lambda: self.konto_neu("thunderbird")), False, False, 0)
        for k in self.empfang.get_children():
            k.show_all()
        self.empfang.show()

    # ================================================================ Suche
    def _suchen(self):
        t = self.suche.get_text().strip()
        if not t:
            if self.stapel.get_visible_child_name() == "suche":
                self.stapel.set_visible_child_name(self.art)
                self.ansicht.neu_laden()
            return
        self.karten_zu()
        self.suchliste.suchen(t)
        self.stapel.set_visible_child_name("suche")

    def _suche_aus(self):
        self.suche.set_text("")
        self.stapel.set_visible_child_name(self.art)
        if isinstance(self.ansicht, Flaeche):
            self.ansicht.grab_focus()

    def gefunden(self, t):
        """Treffer im Kalender zeigen"""
        self.auswahl_setzen([t])
        if t.art == "aufgabe":
            self.wechseln("aufgaben")
            return
        self.wechseln(self.art if self.art not in ("aufgaben", "jahr") else "woche", t.erster_tag)
        a = self.ansicht
        if hasattr(a, "hin"):
            GLib.timeout_add(60, lambda: a.hin(t) and False)

        def karte():
            r = a.rect_von(t)
            if r and self.stapel.get_visible_child_name() == self.art:
                self.karte_zeigen(t, self.karten_ort, r)
            return False
        GLib.timeout_add(480, karte)

    # ================================================================ Meldung
    def melden(self, text, knopf_=None, tun=None):
        self.melde_text.set_text(text if len(text) < 160 else text[:157] + "…")
        self.melde_knopf.set_visible(bool(knopf_))
        self.melde_knopf.set_label(knopf_ or "")
        self._melde_tun = tun
        self.meldung.show()
        self.meldung.set_reveal_child(True)
        if self._melde_uhr:
            GLib.source_remove(self._melde_uhr)
        self._melde_uhr = GLib.timeout_add(6500 if knopf_ else 3500, self._melde_weg)

    def _melde_weg(self):
        self._melde_uhr = 0
        self.meldung.set_reveal_child(False)
        GLib.timeout_add(300, lambda: (not self._melde_uhr and self.meldung.hide()) and False)
        return False

    def _melde_klick(self, *_a):
        t = self._melde_tun
        if self._melde_uhr:
            GLib.source_remove(self._melde_uhr)
        self._melde_weg()
        if t:
            t()

    # ================================================================ Takt
    def _takt(self):
        """Jede Minute wandert der Strich; um Mitternacht und in einer anderen Zeitzone wird neu gerechnet"""
        jetzt = (dt.datetime.now().replace(second=0, microsecond=0), os.path.realpath("/etc/localtime"))
        if jetzt != self._jetzt:
            alt, self._jetzt = self._jetzt, jetzt
            if alt[1] != jetzt[1]:
                import time
                time.tzset()
                ical.zone_vergessen()
                self.daten.cache.clear()
                self.alles_neu()
            elif alt[0].date() != jetzt[0].date():
                heute = self.ansicht.tag == alt[0].date()
                self.alles_neu()
                if heute:
                    self.gehe(jetzt[0].date())
            elif self.is_visible():
                self.stapel.queue_draw()
        return True

    # ================================================================ Tasten
    def _taste(self, _w, ev):
        a, feld = self.ansicht, self.get_focus()
        if ev.keyval == Gdk.KEY_Escape and isinstance(a, Flaeche) and a.abbrechen():
            return True
        if isinstance(feld, (Gtk.Entry, Gtk.TextView)) or self.blase:
            return False
        if not isinstance(feld, Flaeche):
            if ev.keyval in (Gdk.KEY_Delete, Gdk.KEY_BackSpace) and self.gewaehlt:
                self.loeschen(self.gewaehlt)
                return True
            return False
        m = ev.state & Gtk.accelerator_get_default_mod_mask()
        k = ev.keyval
        if m == Gdk.ModifierType.MOD1_MASK and self.gewaehlt and k in (Gdk.KEY_Up, Gdk.KEY_Down, Gdk.KEY_Left, Gdk.KEY_Right):
            self._ruecken(k)
            return True
        if m and k not in (Gdk.KEY_ISO_Left_Tab, Gdk.KEY_plus):
            return False
        if k in (Gdk.KEY_Left, Gdk.KEY_Right):
            a.blaettern(-1 if k == Gdk.KEY_Left else 1)
        elif k in (Gdk.KEY_Up, Gdk.KEY_Down) and hasattr(a, "rolle"):
            a.rollen(0, -0.5 if k == Gdk.KEY_Up else 0.5, False)
        elif k in (Gdk.KEY_Up, Gdk.KEY_Down) and isinstance(a, Monat):
            a.blaettern(-1 if k == Gdk.KEY_Up else 1)
        elif k in (Gdk.KEY_Tab, Gdk.KEY_ISO_Left_Tab) and a.treffer:
            self._naechster(-1 if k == Gdk.KEY_ISO_Left_Tab else 1)
        elif k in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space) and self.gewaehlt:
            t = self.gewaehlt[0]
            r = a.rect_von(t)
            if r:
                self.karte_zeigen(t, a, r)
        elif k in (Gdk.KEY_Delete, Gdk.KEY_BackSpace) and self.gewaehlt:
            self.loeschen(self.gewaehlt)
        elif k == Gdk.KEY_Escape:
            self.auswaehlen([])
        elif k in (Gdk.KEY_t, Gdk.KEY_h):
            self.gehe(dt.date.today())
        elif k == Gdk.KEY_n:
            self.schnell()
        else:
            return False
        return True

    def _naechster(self, r):
        """⇥ geht durch die sichtbaren Termine"""
        ts = {}
        for tr in self.ansicht.treffer:
            if tr.art == "termin" and tr.t is not None:
                ts[tr.t.id] = tr.t
        ts = sorted(ts.values(), key=lambda t: t.ordnung)
        if ts:
            i = next((i for i, t in enumerate(ts) if t.id in self.auswahl), -1 if r > 0 else 0)
            t = ts[(i + r) % len(ts)]
            self.auswaehlen([t])
            if hasattr(self.ansicht, "hin"):
                self.ansicht.hin(t)

    def _ruecken(self, k):
        """⌥ und Pfeile: den gewählten Termin um Viertelstunden oder Tage rücken"""
        t = self.gewaehlt[0]
        if not self.schreibbar(t):
            return
        tage = {Gdk.KEY_Left: -1, Gdk.KEY_Right: 1}.get(k, 0)
        minuten = {Gdk.KEY_Up: -1, Gdk.KEY_Down: 1}.get(k, 0) * self.einst["raster"]
        if self.ansicht is self.ansichten.get("monat") and minuten:
            tage, minuten = 7 if minuten > 0 else -7, 0
        if t.ganztags and minuten:
            return
        b = ical.plus(t.beginn, dt.timedelta(days=tage)) if tage else nach(t.beginn, minuten)
        g = geschoben(t, b, t.ganztags)
        self.verschoben(t, g.beginn, g.ende, g.ganztags, False)

    # ================================================================ Aktionen
    def _aktionen(self):
        def dazu(name, fn, param=None, stand=None):
            a = Gio.SimpleAction.new_stateful(name, param, stand) if stand is not None else Gio.SimpleAction.new(name, param)
            a.connect("activate", lambda _a, p: fn(p.unpack()) if p is not None else fn())
            self.add_action(a)
            return a
        for name, fn in (("neu", self.schnell), ("neue-aufgabe", self.neue_aufgabe), ("neuer-kalender", self.kalender_neu),
                         ("heute", lambda: self.gehe(dt.date.today())), ("vor", lambda: self.ansicht.blaettern(1)),
                         ("zurueck", lambda: self.ansicht.blaettern(-1)), ("gehe-zu", self._gehe_zu), ("abgleichen", self.abgleichen),
                         ("drucken", self.drucken), ("importieren", self.importieren_fragen), ("exportieren", self.exportieren),
                         ("abo", lambda: self.konto_neu("abo")), ("konto", self.konto_neu), ("schliessen", self.schliessen),
                         ("groesser", lambda: self._zoomen(1.15)), ("kleiner", lambda: self._zoomen(1 / 1.15)),
                         ("suchen", self.suche.grab_focus), ("seitenleiste", self._seitenleiste), ("tasten", self._tasten_zeigen),
                         ("bearbeiten", lambda: self.gewaehlt and self.bearbeiten(self.gewaehlt[0])),
                         ("loeschen", lambda: self.loeschen(self.gewaehlt)), ("duplizieren", self.duplizieren)):
            dazu(name, fn)
        for name, signal, fn in (("kopieren", "copy-clipboard", self.kopieren), ("ausschneiden", "cut-clipboard", self.ausschneiden),
                                 ("einsetzen", "paste-clipboard", self.einsetzen), ("alles", None, self._alles),
                                 ("widerrufen", None, self.widerrufen), ("wiederholen", None, self.wiederholen)):
            dazu(name, lambda s=signal, f=fn: self._oder_feld(s, f))
        self.a_ansicht = dazu("ansicht", self.wechseln, GLib.VariantType("s"), GLib.Variant("s", self.einst["ansicht"]))
        dazu("einstellungen", self.einstellungen)

    def _oder_feld(self, signal, fn):
        """In Textfeldern gehören ⌘C und Co. dem Text"""
        f = self.get_focus()
        if isinstance(f, (Gtk.Entry, Gtk.TextView, Gtk.Label)):
            if signal:
                if not (isinstance(f, Gtk.Label) and signal != "copy-clipboard"):
                    f.emit(signal)
            elif fn == self._alles:
                f.select_region(0, -1) if not isinstance(f, Gtk.TextView) else f.emit("select-all", True)
            return
        fn()

    def _alles(self):
        if isinstance(self.ansicht, Flaeche):
            self.auswaehlen(list({tr.t.id: tr.t for tr in self.ansicht.treffer if tr.art == "termin" and tr.t is not None}.values()))

    def _schritte(self):
        if not self.lookup_action("widerrufen"):
            return
        self.lookup_action("widerrufen").set_enabled(True)
        for n in ("duplizieren", "loeschen", "bearbeiten"):
            self.lookup_action(n).set_enabled(bool(self.gewaehlt))

    def _seitenleiste(self):
        an = not self.seite.get_visible()
        self.seite.set_visible(an)
        self.einst["seitenleiste"] = an

    def _gehe_zu(self):
        pop = Gtk.Popover(relative_to=self.titel, position=Gtk.PositionType.BOTTOM)
        pop.get_style_context().add_class("kalender")
        from .jahr import MiniMonat
        from .schnell import verstehen
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=10)
        e = Gtk.Entry(placeholder_text=_("Datum, zum Beispiel „24.12.“ oder „in 3 Wochen“"), width_chars=28)
        m = MiniMonat(lambda: self.thema, self.einst, lambda t, _d: (pop.popdown(), self.gehe(t)), feiertag=self.feiertag)
        m.setzen(self.ansicht.tag)

        def lesen(*_a):
            t = verstehen(e.get_text()).tag
            if t:
                m.setzen(t)
            return t
        e.connect("changed", lesen)
        e.connect("activate", lambda *_a: lesen() and (pop.popdown(), self.gehe(m.tag)))
        box.pack_start(e, False, False, 0)
        box.pack_start(m, False, False, 0)
        pop.add(box)
        box.show_all()
        pop.popup()
        e.grab_focus()

    def _tasten_zeigen(self):
        from .app import tasten_fenster
        tasten_fenster(self)

    def drucken(self):
        from .drucken import drucken
        self.karten_zu()
        drucken(self)

    def web(self, ziel):
        if ziel and re.match(r"(?:https?|mailto|tel|webcals?):", ziel, re.I):
            try:
                Gtk.show_uri_on_window(self, ziel, Gdk.CURRENT_TIME)
            except GLib.Error as f:
                self.fehler(_("Der Link lässt sich nicht öffnen."), f)

    def karte_ort(self, ort):
        q = urllib.parse.quote(" ".join(klartext(ort).split()))
        self.web(("https://www.google.com/maps/search/?api=1&query=" if self.einst["karte"] == "google" else "https://www.openstreetmap.org/search?query=") + q)

    def schliessen(self):
        if not self.is_maximized():
            self.einst["fenster"] = list(self.get_size())
        self.app.fenster_zu(self)


__all__ = ["Fenster", "vorgabe_wecker"]
