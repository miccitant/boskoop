"""Das Schaukasten-Fenster: Werkzeugleiste, Seitenleiste, Ansicht, Markieren und alle Befehle."""
import copy
import io
import os
import subprocess
import tempfile
import time

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Poppler", "0.18")
from gi.repository import Gtk, Gdk, GLib, Gio, Pango, Poppler  # noqa: E402
import cairo  # noqa: E402

from . import bildtext, modell, sichern, werkzeuge  # noqa: E402
from .ansicht import Flaeche  # noqa: E402
from .seitenleiste import Seitenleiste  # noqa: E402
from .markieren_modul import mk  # noqa: E402
from .text import _, anz, NAME  # noqa: E402

LESBAR = ("png", "jpg", "jpeg", "webp", "tif", "tiff", "bmp", "heic", "heif")


def symbol_knopf(namen, hinweis, klasse=None):
    k = Gtk.Button()
    theme = Gtk.IconTheme.get_default()
    name = next((n for n in namen if theme.has_icon(n)), namen[-1])
    k.add(Gtk.Image.new_from_icon_name(name, Gtk.IconSize.SMALL_TOOLBAR))
    k.set_tooltip_text(hinweis)
    if klasse:
        k.get_style_context().add_class(klasse)
    return k


def text_symbol():
    """Textzeilen in Suchwinkeln, in der Schriftfarbe gezeichnet"""
    f = Gtk.DrawingArea()
    f.set_size_request(18, 18)

    def malen(w, cr):
        c = w.get_style_context().get_color(w.get_state_flags())
        cr.set_source_rgba(c.red, c.green, c.blue, c.alpha)
        cr.set_line_width(1.5)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        for x, y, dx, dy in ((1.5, 1.5, 1, 1), (16.5, 1.5, -1, 1), (16.5, 16.5, -1, -1), (1.5, 16.5, 1, -1)):
            cr.move_to(x + 3.5 * dx, y)
            cr.line_to(x, y)
            cr.line_to(x, y + 3.5 * dy)
        for y, bis in ((6, 13), (9, 13), (12, 10)):
            cr.move_to(5, y)
            cr.line_to(bis, y)
        cr.stroke()
    f.connect("draw", malen)
    return f


class Fenster:
    def __init__(self, app):
        self.app = app
        self.dokumente = []
        self.dok = None
        self.markieren = None
        self._suche_lauf = None
        self._text_lauf = None         # laufende Texterkennung im Bild: (Lauf, Dokument, Stand)
        self._text_uhr = None
        w = self.win = Gtk.ApplicationWindow(application=app)
        w.get_style_context().add_class("schaukasten")
        w.set_icon_name("boskoop-vorschau")
        w.connect("delete-event", self._zu)
        w.connect("notify::is-active", lambda w, _p: self.app.fenster_aktiv(w))
        w.connect("key-press-event", self._taste)
        groesse = app.einstellung("groesse", [1000, 760])
        w.set_default_size(*groesse)
        if app.einstellung("maximiert", False):
            w.maximize()
        w.connect("configure-event", self._groesse_merken)
        w.connect("destroy", self._bildtext_ende)

        aussen = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        w.add(aussen)
        self.leiste = self._werkzeugleiste()
        aussen.pack_start(self.leiste, False, False, 0)

        self.stapel = Gtk.Stack()
        self.stapel.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stapel.set_transition_duration(180)
        ueber = Gtk.Overlay()
        ueber.add(self.stapel)
        aussen.pack_start(ueber, True, True, 0)

        self.teiler = Gtk.Paned()
        self.seitenleiste = Seitenleiste(self)
        self.leiste_rahmen = Gtk.Revealer()
        self.leiste_rahmen.set_transition_type(Gtk.RevealerTransitionType.SLIDE_RIGHT)
        self.leiste_rahmen.set_transition_duration(160)
        self.leiste_rahmen.add(self.seitenleiste)
        self.leiste_rahmen.set_reveal_child(app.einstellung("seitenleiste", True))
        self.teiler.pack1(self.leiste_rahmen, False, False)
        self.ansicht = Flaeche(self)
        self.ansicht.connect("seite-gewechselt", self._seite_gewechselt)
        self.ansicht.connect("zoom-gewechselt", lambda *_: self._zoom_anzeigen())
        self.ansicht.connect("auswahl-gewechselt", lambda *_: self._knoepfe())
        rollen = Gtk.ScrolledWindow()
        rollen.add(self.ansicht)
        self.rollen = rollen
        # unten rechts, sobald in einem Bild Text gefunden ist: allen Text hervorheben (wie am Mac)
        self.k_text = Gtk.ToggleButton()
        self.k_text.add(text_symbol())
        self.k_text.set_tooltip_text(_("Text im Bild zeigen"))
        self.k_text.get_accessible().set_name(_("Text im Bild zeigen"))
        self.k_text.get_style_context().add_class("textknopf")
        self.k_text.connect("toggled", self._text_zeigen)
        self.text_rahmen = Gtk.Revealer(halign=Gtk.Align.END, valign=Gtk.Align.END)
        self.text_rahmen.set_transition_type(Gtk.RevealerTransitionType.CROSSFADE)
        self.text_rahmen.set_transition_duration(200)
        self.text_rahmen.set_margin_end(18)
        self.text_rahmen.set_margin_bottom(18)
        self.text_rahmen.add(self.k_text)
        mit_text = Gtk.Overlay()
        mit_text.add(rollen)
        mit_text.add_overlay(self.text_rahmen)
        self.teiler.pack2(mit_text, True, False)
        self.stapel.add_named(self.teiler, "dokument")
        self.stapel.add_named(self._leer_seite(), "leer")
        self.stapel.add_named(Gtk.Box(), "markieren")

        # oben mittig: "wird gesichert …", unten mittig: kurze Hinweise
        self.arbeit_pille = Gtk.Revealer(halign=Gtk.Align.CENTER, valign=Gtk.Align.START)
        self.arbeit_pille.set_transition_type(Gtk.RevealerTransitionType.CROSSFADE)
        pb = Gtk.Box(spacing=8)
        pb.get_style_context().add_class("pille")
        self.arbeit_kreisel = Gtk.Spinner()
        self.arbeit_text = Gtk.Label()
        pb.pack_start(self.arbeit_kreisel, False, False, 0)
        pb.pack_start(self.arbeit_text, False, False, 0)
        self.arbeit_pille.add(pb)
        self.arbeit_pille.set_margin_top(12)
        ueber.add_overlay(self.arbeit_pille)
        self.hinweis = Gtk.Revealer(halign=Gtk.Align.CENTER, valign=Gtk.Align.END)
        self.hinweis.set_transition_type(Gtk.RevealerTransitionType.CROSSFADE)
        self.hinweis.set_transition_duration(250)
        self.hinweis_text = Gtk.Label()
        self.hinweis_text.set_line_wrap(True)
        self.hinweis_text.set_max_width_chars(60)
        hb = Gtk.Box()
        hb.get_style_context().add_class("pille")
        hb.pack_start(self.hinweis_text, False, False, 0)
        self.hinweis.add(hb)
        self.hinweis.set_margin_bottom(18)
        ueber.add_overlay(self.hinweis)
        for o in (self.arbeit_pille, self.hinweis):
            ueber.set_overlay_pass_through(o, True)

        # Dateien aufs Fenster ziehen
        w.drag_dest_set(Gtk.DestDefaults.ALL, [], Gdk.DragAction.COPY)
        w.drag_dest_add_uri_targets()
        w.connect("drag-data-received", self._fenster_ablegen)

        self._aktionen()
        w.show_all()
        self.stapel.set_visible_child_name("leer")
        self._knoepfe()

    # ---------------------------------------------------------------- Aufbau
    def _werkzeugleiste(self):
        l = Gtk.Box(spacing=4)
        l.get_style_context().add_class("leiste")
        self.k_seitenleiste = symbol_knopf(["sidebar-show-symbolic", "view-sidebar-symbolic", "view-dual-symbolic"],
                                           _("Seitenleiste ein/aus"))
        self.k_seitenleiste.connect("clicked", lambda *_: self.seitenleiste_umschalten())
        l.pack_start(self.k_seitenleiste, False, False, 0)
        titel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        titel.set_valign(Gtk.Align.CENTER)
        titel.set_margin_start(6)
        self.titel = Gtk.Label(xalign=0)
        self.titel.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        self.titel.get_style_context().add_class("titel")
        self.untertitel = Gtk.Label(xalign=0)
        self.untertitel.get_style_context().add_class("untertitel")
        titel.pack_start(self.titel, False, False, 0)
        titel.pack_start(self.untertitel, False, False, 0)
        l.pack_start(titel, True, True, 0)

        self.zoom_text = Gtk.Label()
        self.zoom_text.get_style_context().add_class("untertitel")
        l.pack_start(self.zoom_text, False, False, 4)
        self.k_zoom_raus = symbol_knopf(["zoom-out-symbolic"], _("Verkleinern (⌘−)"))
        self.k_zoom_raus.connect("clicked", lambda *_: self.zoomen(1 / 1.25))
        self.k_zoom_rein = symbol_knopf(["zoom-in-symbolic"], _("Vergrößern (⌘+)"))
        self.k_zoom_rein.connect("clicked", lambda *_: self.zoomen(1.25))
        zb = Gtk.Box()
        zb.get_style_context().add_class("linked")
        zb.pack_start(self.k_zoom_raus, False, False, 0)
        zb.pack_start(self.k_zoom_rein, False, False, 0)
        l.pack_start(zb, False, False, 0)
        self.k_drehen = symbol_knopf(["object-rotate-left-symbolic", "object-rotate-left"], _("Nach links drehen (⌘L)"))
        self.k_drehen.connect("clicked", lambda *_: self.drehen(-90))
        l.pack_start(self.k_drehen, False, False, 0)
        self.k_markieren = symbol_knopf(["document-edit-symbolic", "edit-symbolic", "accessories-text-editor-symbolic"],
                                        _("Markieren (⇧⌘A)"))
        self.k_markieren.connect("clicked", lambda *_: self.markieren_starten())
        l.pack_start(self.k_markieren, False, False, 0)
        self.k_teilen = Gtk.MenuButton()
        theme = Gtk.IconTheme.get_default()
        self.k_teilen.add(Gtk.Image.new_from_icon_name(
            "emblem-shared-symbolic" if theme.has_icon("emblem-shared-symbolic") else "send-to-symbolic",
            Gtk.IconSize.SMALL_TOOLBAR))
        self.k_teilen.set_tooltip_text(_("Teilen"))
        self.k_teilen.set_menu_model(self._teilen_menue())
        l.pack_start(self.k_teilen, False, False, 0)
        self.suche = Gtk.SearchEntry()
        self.suche.set_placeholder_text(_("Suchen"))
        self.suche.set_width_chars(16)
        self.suche.connect("search-changed", self._suche_geaendert)
        self.suche.connect("activate", lambda *_: self.suche_weiter(1))
        self.suche.connect("key-press-event", self._suche_taste)
        l.pack_start(self.suche, False, False, 4)
        return l

    def _teilen_menue(self):
        m = Gio.Menu()
        m.append(_("Mail"), "win.teilen-mail")
        m.append(_("Brieftaube (an Geräte in der Nähe)"), "win.teilen-brieftaube")
        m.append(_("Im Ordner zeigen"), "win.im-ordner")
        return m

    def _leer_seite(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_valign(Gtk.Align.CENTER)
        box.set_halign(Gtk.Align.CENTER)
        bild = Gtk.Image.new_from_icon_name("boskoop-vorschau", Gtk.IconSize.DIALOG)
        bild.set_pixel_size(96)
        box.pack_start(bild, False, False, 0)
        t = Gtk.Label(label=_("Bilder und PDFs ansehen, markieren und bearbeiten"))
        t.get_style_context().add_class("gross")
        box.pack_start(t, False, False, 0)
        u = Gtk.Label(label=_("Ziehe eine Datei hierher oder öffne sie."))
        u.get_style_context().add_class("dim-label")
        box.pack_start(u, False, False, 0)
        kn = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        o = Gtk.Button(label=_("Öffnen …"))
        o.get_style_context().add_class("suggested-action")
        o.connect("clicked", lambda *_: self.oeffnen_dialog())
        z = Gtk.Button(label=_("Aus der Zwischenablage"))
        z.connect("clicked", lambda *_: self.aus_zwischenablage())
        kn.pack_start(o, False, False, 0)
        kn.pack_start(z, False, False, 0)
        box.pack_start(kn, False, False, 6)
        return box

    def _aktionen(self):
        A = [
            ("oeffnen", self.oeffnen_dialog), ("neu-zwischenablage", self.aus_zwischenablage),
            ("foto-auswahl", lambda: self.bildschirmfoto("bereich")),
            ("foto-fenster", lambda: self.bildschirmfoto("fenster")),
            ("foto-ganz", lambda: self.bildschirmfoto("ganz")),
            ("schliessen", self.schliessen), ("sichern", self.sichern), ("sichern-unter", self.sichern_unter),
            ("exportieren", self.exportieren), ("als-pdf", self.als_pdf_exportieren), ("passwort", self.passwort),
            ("drucken", self.drucken), ("widerrufen", self.widerrufen), ("wiederholen", self.wiederholen),
            ("kopieren", self.kopieren), ("bild-kopieren", self.bild_kopieren),
            ("text-kopieren", self.ganzen_text_kopieren), ("einsetzen", self.einsetzen), ("alles", self.alles_auswaehlen),
            ("loeschen", self.seiten_loeschen), ("seiten-einfuegen", self.seiten_aus_datei),
            ("leere-seite", self.leere_seite), ("duplizieren", self.seiten_duplizieren),
            ("suchen", lambda: self.suche.grab_focus()),
            ("seitenleiste", self.seitenleiste_umschalten), ("zoom-rein", lambda: self.zoomen(1.25)),
            ("zoom-raus", lambda: self.zoomen(1 / 1.25)), ("originalgroesse", self.originalgroesse),
            ("passend", lambda: self.ansicht.passend_setzen("breite" if self.dok and self.dok.art == "pdf" else "ganz")),
            ("diashow", self.diashow), ("vorige", lambda: self.blaettern(-1)), ("naechste", lambda: self.blaettern(1)),
            ("erste", lambda: self.blaettern(-10 ** 6)), ("letzte", lambda: self.blaettern(10 ** 6)),
            ("gehe-zu", self.gehe_zu),
            ("markieren", self.markieren_starten), ("unterschrift", lambda: self.markieren_starten(unterschrift=True)),
            ("links-drehen", lambda: self.drehen(-90)), ("rechts-drehen", lambda: self.drehen(90)),
            ("spiegeln-h", lambda: self.spiegeln(True)), ("spiegeln-v", lambda: self.spiegeln(False)),
            ("zuschneiden", self.zuschneiden), ("groesse", self.groesse_anpassen), ("farbe", self.farbe_anpassen),
            ("hintergrund", self.hintergrund_weg), ("ocr", self.text_erkennen), ("info", self.informationen),
            ("verkleinern", self.verkleinern),
            ("teilen-mail", self.teilen_mail), ("teilen-brieftaube", self.teilen_brieftaube),
            ("im-ordner", self.im_ordner), ("neues-fenster", lambda: self.app.neues_fenster()),
        ]
        self.aktionen = {}
        for name, f in A:
            a = Gio.SimpleAction.new(name, None)
            a.connect("activate", lambda _a, _p, f=f: f())
            self.win.add_action(a)
            self.aktionen[name] = a

    # ---------------------------------------------------------------- Zustand anzeigen
    def _knoepfe(self):
        self._bildtext_planen()
        d = self.dok
        pdf = d is not None and d.art == "pdf"
        bild = d is not None and d.art == "bild"
        an = {
            "schliessen": True, "sichern": d is not None, "sichern-unter": d is not None,
            "exportieren": d is not None, "als-pdf": d is not None, "passwort": pdf, "drucken": d is not None,
            "widerrufen": d is not None and d.kann_widerrufen(), "wiederholen": d is not None and d.kann_wiederholen(),
            "kopieren": d is not None, "bild-kopieren": bild,
            "text-kopieren": bild and bool(d.bildtext_jetzt() and d.bildtext_jetzt().text), "alles": d is not None, "loeschen": pdf, "seiten-einfuegen": pdf,
            "leere-seite": pdf, "duplizieren": pdf, "suchen": pdf, "zoom-rein": d is not None,
            "zoom-raus": d is not None, "originalgroesse": d is not None, "passend": d is not None,
            "diashow": d is not None, "vorige": d is not None, "naechste": d is not None, "erste": pdf,
            "letzte": pdf, "gehe-zu": pdf, "markieren": d is not None, "unterschrift": d is not None,
            "links-drehen": d is not None, "rechts-drehen": d is not None, "spiegeln-h": bild, "spiegeln-v": bild,
            "zuschneiden": bild and self.ansicht.rechteck is not None, "groesse": bild, "farbe": bild,
            "hintergrund": bild, "ocr": d is not None, "info": d is not None, "verkleinern": pdf,
            "teilen-mail": d is not None and d.pfad is not None,
            "teilen-brieftaube": d is not None and d.pfad is not None, "im-ordner": d is not None and d.pfad is not None,
        }
        im_markieren = self.markieren is not None
        for n, a in self.aktionen.items():
            a.set_enabled(an.get(n, True) and (not im_markieren or n in ("schliessen", "sichern", "neues-fenster")))
        for k in (self.k_zoom_raus, self.k_zoom_rein, self.k_drehen, self.k_markieren, self.k_teilen):
            k.set_sensitive(d is not None and not im_markieren)
        self.suche.set_sensitive(pdf and not im_markieren)
        self._titel()

    def _titel(self):
        d = self.dok
        if d is None:
            self.win.set_title(NAME)
            self.titel.set_text(NAME)
            self.untertitel.set_text("")
            self.zoom_text.set_text("")
            return
        t = d.titel or _("Unbenannt")
        self.titel.set_text(t + ("  —  " + _("Bearbeitet") if d.geaendert else ""))
        if self.win.get_title() != t:
            self.win.set_title(t)
            self.app.fensterliste_neu()
        if d.art == "pdf":
            n = len(d.seiten)
            self.untertitel.set_text(_("Seite %d von %d") % (min(self.ansicht.aktuelle + 1, n), n) if n else "")
        else:
            s = d.seiten[0]
            w, h = s.groesse()
            text = "%d × %d" % (round(w), round(h))
            if len(self.dokumente) > 1:
                i = self.dokumente.index(d) + 1
                text = _("Bild %d von %d") % (i, len(self.dokumente)) + "  ·  " + text
            self.untertitel.set_text(text)

    def _zoom_anzeigen(self):
        if self.dok:
            self.zoom_text.set_text("%d %%" % round(self.ansicht.zoom_prozent()))

    def _seite_gewechselt(self, _a, i):
        if self.dok and self.dok.art == "pdf":
            self.seitenleiste.markiere(self.dok, i)
        self._titel()

    def melden(self, text, sekunden=3.5):
        self.hinweis_text.set_text(text)
        self.hinweis.set_reveal_child(True)
        if getattr(self, "_hinweis_uhr", None):
            GLib.source_remove(self._hinweis_uhr)
        self._hinweis_uhr = GLib.timeout_add(int(sekunden * 1000), self._hinweis_weg)

    def _hinweis_weg(self):
        self.hinweis.set_reveal_child(False)
        self._hinweis_uhr = None
        return False

    def arbeitet(self, text):
        """Pille oben: etwas läuft im Hintergrund (das Fenster bleibt bedienbar)"""
        if text:
            self.arbeit_text.set_text(text)
            self.arbeit_kreisel.start()
            self.arbeit_pille.set_reveal_child(True)
        else:
            self.arbeit_kreisel.stop()
            self.arbeit_pille.set_reveal_child(False)

    def bild_geladen(self):
        self._bildtext_planen()
        self._titel()
        self.seitenleiste.auffrischen()

    def _groesse_merken(self, w, e):
        if getattr(self, "_merk_uhr", None):
            GLib.source_remove(self._merk_uhr)

        def merken():
            self._merk_uhr = None
            maxi = bool(self.win.get_window() and self.win.get_window().get_state() & Gdk.WindowState.MAXIMIZED)
            self.app.einstellung_setzen("maximiert", maxi)
            if not maxi:
                self.app.einstellung_setzen("groesse", list(self.win.get_size()))
            return False
        self._merk_uhr = GLib.timeout_add(600, merken)
        return False

    # ---------------------------------------------------------------- Öffnen
    def oeffnen(self, pfade, ersetzen=False):
        """Dateien in diesem Fenster öffnen (mehrere Bilder: alle in der Seitenleiste)"""
        neu = []
        for pfad in pfade:
            dok = self._datei_oeffnen(pfad)
            if dok is not None:
                neu.append(dok)
                Gtk.RecentManager.get_default().add_item(Gio.File.new_for_path(pfad).get_uri())
        if not neu:
            return False
        if ersetzen:
            self.dokumente = []
        self.dokumente.extend(neu)
        self.seitenleiste.neu()
        self.dokument_zeigen(neu[0])
        if len(self.dokumente) > 1 and not self.leiste_rahmen.get_reveal_child():
            self.seitenleiste_umschalten()
        return True

    def _datei_oeffnen(self, pfad, passwort=None):
        try:
            dok = modell.oeffnen(pfad, passwort)
        except modell.PasswortNoetig:
            pw = self._passwort_fragen(os.path.basename(pfad), passwort is not None)
            if pw is None:
                return None
            return self._datei_oeffnen(pfad, pw)
        except Exception as e:     # noqa: BLE001
            self._fehler(_("„%s“ lässt sich nicht öffnen.") % os.path.basename(pfad), str(e))
            return None
        if dok.art == "pdf":
            self._markierungen_wiederholen(dok)
        return dok

    def _markierungen_wiederholen(self, dok):
        """mit dem Schaukasten gesicherte Markierungen wieder einzeln änderbar machen (im Hintergrund)"""
        q = dok.seiten[0].quelle if dok.seiten else None
        if q is None or q.pfad is None:
            return
        pfad, pw = q.pfad, q.passwort

        def arbeit():
            gefunden = sichern.markierungen_lesen(pfad, pw, mk)
            if not gefunden:
                return None
            daten = sichern.markierungen_abloesen(pfad, pw, {i: g[1] for i, g in gefunden.items()})
            return gefunden, daten

        def fertig(erg):
            # wer schon markiert, hat die Seite in der Hand: Tauschen würde die alte Unterschrift löschen
            if not erg or dok not in self.dokumente or dok.geaendert or (self.markieren and dok is self.dok):
                return
            gefunden, daten = erg
            q.neu_laden(daten)
            for s in dok.seiten:
                if s.quelle is q and s.index in gefunden:
                    ebenen = []
                    for formen, drehung_bei, massstab in gefunden[s.index][0]:
                        bild = None
                        if any(f.art in ("lupe", "verpixeln") for f in formen):
                            t = modell.Seite(q, s.index, drehung_bei)
                            bild = t.rendern(massstab, alpha=True)
                        ebenen.append(modell.Ebene(formen, drehung_bei, massstab, bild))
                    s.ebenen = ebenen
            dok.als_gesichert()
            self.ansicht.neu_zeichnen()
            self.seitenleiste.auffrischen()
        werkzeuge.im_hintergrund(arbeit, fertig)

    def _passwort_fragen(self, name, falsch):
        d = Gtk.MessageDialog(transient_for=self.win, modal=True, message_type=Gtk.MessageType.QUESTION,
                              text=_("„%s“ ist mit einem Passwort geschützt.") % name)
        d.format_secondary_text(_("Das Passwort war falsch. Versuch es noch einmal.") if falsch else
                                _("Gib das Passwort ein, um das Dokument zu öffnen."))
        e = Gtk.Entry(visibility=False, activates_default=True)
        e.set_margin_start(20)
        e.set_margin_end(20)
        d.get_message_area().pack_start(e, False, False, 6)
        d.add_buttons(_("Abbrechen"), Gtk.ResponseType.CANCEL, _("Öffnen"), Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.OK)
        d.show_all()
        r = d.run()
        pw = e.get_text()
        d.destroy()
        return pw if r == Gtk.ResponseType.OK else None

    def _fehler(self, titel, text=""):
        d = Gtk.MessageDialog(transient_for=self.win, modal=True, message_type=Gtk.MessageType.WARNING,
                              buttons=Gtk.ButtonsType.OK, text=titel)
        if text:
            d.format_secondary_text(text[:400])
        d.run()
        d.destroy()

    def oeffnen_dialog(self):
        d = Gtk.FileChooserNative.new(_("Öffnen"), self.win, Gtk.FileChooserAction.OPEN, _("Öffnen"), None)
        d.set_select_multiple(True)
        f = Gtk.FileFilter()
        f.set_name(_("Bilder und PDFs"))
        f.add_pixbuf_formats()
        f.add_mime_type("application/pdf")
        f.add_pattern("*.pdf")
        f.add_pattern("*.PDF")
        for e in ("heic", "HEIC", "heif"):
            f.add_pattern("*." + e)
        d.add_filter(f)
        alle = Gtk.FileFilter()
        alle.set_name(_("Alle Dateien"))
        alle.add_pattern("*")
        d.add_filter(alle)
        if d.run() == Gtk.ResponseType.ACCEPT:
            pfade = d.get_filenames()
            if self.dokumente:
                self.app.oeffnen(pfade)
            else:
                self.oeffnen(pfade)

    def aus_zwischenablage(self):
        cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        pb = cb.wait_for_image()
        if pb is None:
            self.melden(_("In der Zwischenablage ist kein Bild."))
            return
        fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, pb.get_width(), pb.get_height())
        c = cairo.Context(fl)
        Gdk.cairo_set_source_pixbuf(c, pb, 0, 0)
        c.paint()
        dok = modell.Dokument("bild", None, [modell.neue_bildseite(fl)], _("Unbenannt"))
        dok.gesichert = -1
        ziel = self if not self.dokumente else self.app.neues_fenster()
        ziel.dokumente.append(dok)
        ziel.seitenleiste.neu()
        ziel.dokument_zeigen(dok)

    def bildschirmfoto(self, art):
        """wie am Mac (Ablage > Bildschirmfoto): Bild landet als neues, noch nicht gesichertes Dokument hier"""
        ziel = os.path.join(tempfile.gettempdir(), "schaukasten-foto-%d.png" % int(time.time() * 1000))
        befehl = {"bereich": ["xfce4-screenshooter", "-r", "-s", ziel],
                  "fenster": ["xfce4-screenshooter", "-w", "-d", "1", "-s", ziel],
                  "ganz": ["xfce4-screenshooter", "-f", "-d", "1", "-s", ziel]}[art]
        if art != "bereich":
            self.win.iconify()
        try:
            p = Gio.Subprocess.new(befehl, Gio.SubprocessFlags.NONE)
        except GLib.Error as e:
            self.win.present()
            self._fehler(_("Bildschirmfoto geht gerade nicht."), e.message)
            return

        def fertig(proc, res):
            proc.wait_finish(res)
            self.win.present()
            if not os.path.exists(ziel):
                return
            fl = cairo.ImageSurface.create_from_png(ziel)
            os.remove(ziel)
            dok = modell.Dokument("bild", None, [modell.neue_bildseite(fl)],
                                  time.strftime(_("Bildschirmfoto %Y-%m-%d um %H.%M.%S")))
            dok.gesichert = -1
            self.dokumente.append(dok)
            self.seitenleiste.neu()
            self.dokument_zeigen(dok)
        p.wait_async(None, fertig)

    def _fenster_ablegen(self, w, ctx, x, y, sel, info, zeit):
        uris = sel.get_uris()
        if not uris:
            return
        pfade = [Gio.File.new_for_uri(u).get_path() for u in uris]
        pfade = [p for p in pfade if p and os.path.isfile(p)]
        if not pfade:
            return
        if self.dok and self.dok.art == "pdf" and all(modell.ist_pdf(p) for p in pfade):
            # PDF auf ein PDF: hinten anhängen (zum Einfügen an bestimmter Stelle in die Seitenleiste ziehen)
            self.dateien_einfuegen(uris, self.dok, len(self.dok.seiten))
        else:
            self.oeffnen(pfade)

    # ---------------------------------------------------------------- Dokument zeigen, blättern
    def dokument_zeigen(self, dok, seite=0):
        if self.markieren:
            self._markieren_ende(True)      # Striche nicht wortlos wegwerfen (⌘Z nimmt sie zurück)
        farbe = getattr(self, "_farbe", None)
        if dok is not self.dok and farbe and farbe.get_window() and farbe.get_visible():
            farbe.destroy()                 # die Regler gehören zum vorigen Bild
        if dok is not self.dok:
            self.k_text.set_active(False)
        self.dok = dok
        self.stapel.set_visible_child_name("dokument" if dok else "leer")
        self.ansicht.zeigen(dok, seite)
        if dok and dok.art == "bild" and not dok.seiten[0].bereit():
            dok.seiten[0].quelle.laden(self.bild_geladen)
        self.seitenleiste.markiere(dok, seite)
        self.seitenleiste.inhalt_fuellen()
        self._suche_neu()
        self._knoepfe()
        self.ansicht.grab_focus()

    def zu_seite(self, dok, n):
        if dok is not self.dok:
            self.dokument_zeigen(dok, n)
        else:
            self.ansicht.zu_seite(n)
        self._titel()

    def zu_quellseite(self, index):
        """Inhaltsverzeichnis/Link: Seite index der ersten Quelle"""
        if not self.dok:
            return
        q = self.dok.seiten[0].quelle
        for i, s in enumerate(self.dok.seiten):
            if s.quelle is q and s.index == index:
                self.ansicht.zu_seite(i)
                return

    def blaettern(self, schritt):
        if not self.dok:
            return
        if self.dok.art == "bild":
            if len(self.dokumente) > 1:
                i = self.dokumente.index(self.dok)
                i = max(0, min(len(self.dokumente) - 1, i + (1 if schritt > 0 else -1) * min(abs(schritt), 1)))
                if schritt in (-10 ** 6, 10 ** 6):
                    i = 0 if schritt < 0 else len(self.dokumente) - 1
                self.dokument_zeigen(self.dokumente[i])
            return
        self.ansicht.zu_seite(self.ansicht.aktuelle + schritt)

    def gehe_zu(self):
        pop = Gtk.Popover.new(self.untertitel)
        box = Gtk.Box(spacing=6)
        box.set_border_width(8)
        box.pack_start(Gtk.Label(label=_("Gehe zu Seite:")), False, False, 0)
        sp = Gtk.SpinButton.new_with_range(1, max(1, len(self.dok.seiten)), 1)
        sp.set_value(self.ansicht.aktuelle + 1)
        sp.connect("activate", lambda *_: (self.ansicht.zu_seite(int(sp.get_value()) - 1), pop.popdown()))
        box.pack_start(sp, False, False, 0)
        pop.add(box)
        box.show_all()
        pop.popup()
        sp.grab_focus()

    def ziel_seite(self, dest, q):
        try:
            if dest.type == Poppler.DestType.NAMED:
                dest = q.doc.find_dest(dest.named_dest)
            return dest.page_num - 1 if dest else -1
        except Exception:
            return -1

    def link_folgen(self, act):
        t = act.type
        if t == Poppler.ActionType.GOTO_DEST:
            q = self.dok.seiten[self.ansicht.aktuelle].quelle
            n = self.ziel_seite(act.goto_dest.dest, q)
            if n >= 0:
                self.zu_quellseite(n)
        elif t == Poppler.ActionType.URI:
            Gtk.show_uri_on_window(self.win, act.uri.uri, Gdk.CURRENT_TIME)
        elif t == Poppler.ActionType.NAMED:
            n = act.named.named_dest
            if n == "NextPage":
                self.blaettern(1)
            elif n == "PrevPage":
                self.blaettern(-1)
            elif n == "FirstPage":
                self.blaettern(-10 ** 6)
            elif n == "LastPage":
                self.blaettern(10 ** 6)

    # ---------------------------------------------------------------- Zoom, Seitenleiste
    def zoomen(self, f):
        self.ansicht.zoom_setzen(self.ansicht.zoom * f)

    def originalgroesse(self):
        self.ansicht.zoom_setzen(self.ansicht.einheit())

    def seitenleiste_umschalten(self):
        an = not self.leiste_rahmen.get_reveal_child()
        self.leiste_rahmen.set_reveal_child(an)
        self._leiste_fuer_suche = False
        self.app.einstellung_setzen("seitenleiste", an)

    # ---------------------------------------------------------------- Tasten
    def _taste(self, w, e):
        fokus = self.win.get_focus()
        strg = e.state & Gdk.ModifierType.CONTROL_MASK
        # Texteingaben bekommen ⌘A/⌘C/⌘V/⌘X/⌘Z zuerst
        if isinstance(fokus, (Gtk.Entry, Gtk.TextView)) and strg and \
                e.keyval in (Gdk.KEY_a, Gdk.KEY_c, Gdk.KEY_v, Gdk.KEY_x, Gdk.KEY_z, Gdk.KEY_Z, Gdk.KEY_A):
            return self.win.propagate_key_event(e)
        if self.markieren is not None:
            if isinstance(fokus, Gtk.TextView):
                return self.win.propagate_key_event(e)
            if self.markieren.taste(w, e):
                return True
            return False
        if isinstance(fokus, (Gtk.Entry, Gtk.TextView, Gtk.SpinButton)):
            return False
        k = e.keyval
        if not strg and k in (Gdk.KEY_Page_Down, Gdk.KEY_space) and self.dok and self.dok.art == "bild":
            self.blaettern(1)
            return True
        if not strg and k in (Gdk.KEY_Page_Up,) and self.dok and self.dok.art == "bild":
            self.blaettern(-1)
            return True
        if not strg and k in (Gdk.KEY_Left, Gdk.KEY_Right) and self.dok and self.dok.art == "bild" and \
                not isinstance(fokus, Gtk.ListBoxRow):
            self.blaettern(1 if k == Gdk.KEY_Right else -1)
            return True
        if k == Gdk.KEY_Escape:
            if self.ansicht.rechteck or self.ansicht.textauswahl:
                self.ansicht.rechteck = None
                self.ansicht.textauswahl = None
                self.ansicht.queue_draw()
                self._knoepfe()
                return True
            if self.k_text.get_active():
                self.k_text.set_active(False)
                return True
        if k in (Gdk.KEY_Delete, Gdk.KEY_BackSpace) and self.dok and self.dok.art == "pdf" and \
                isinstance(fokus, Gtk.ListBoxRow):
            self.seiten_loeschen()
            return True
        return False

    def _suche_taste(self, w, e):
        if e.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and e.state & Gdk.ModifierType.SHIFT_MASK:
            self.suche_weiter(-1)
            return True
        if e.keyval == Gdk.KEY_Escape:
            self.suche.set_text("")
            self.ansicht.grab_focus()
            return True
        return False

    # ---------------------------------------------------------------- Suchen
    def _suche_geaendert(self, *_a):
        if self._suche_lauf:
            GLib.source_remove(self._suche_lauf)
            self._suche_lauf = None
        self.ansicht.treffer, self.ansicht.treffer_jetzt = [], -1
        text = self.suche.get_text().strip()
        if not text or not self.dok or self.dok.art != "pdf":
            self.ansicht.queue_draw()
            self._titel()
            self._treffer_leiste_zu()
            return
        dok = self.dok
        zustand = {"i": 0, "erster": True}
        # Treffer stehen in der Seitenleiste; war sie zu, geht sie für die Suche auf
        self.seitenleiste.treffer_beginnen()
        if not self.leiste_rahmen.get_reveal_child():
            self._leiste_fuer_suche = True
            self.leiste_rahmen.set_reveal_child(True)

        def happen():
            if dok is not self.dok:
                self._suche_lauf = None
                return False
            ende = min(len(dok.seiten), zustand["i"] + 6)
            for i in range(zustand["i"], ende):
                s = dok.seiten[i]
                _w0, h0 = s.grundgroesse()
                try:
                    rects = s.quelle.seite(s.index).find_text_with_options(text, Poppler.FindFlags.DEFAULT)
                except Exception:
                    rects = []
                neu = []
                for r in rects or []:
                    rect = (r.x1, h0 - r.y2, r.x2, h0 - r.y1)
                    neu.append((len(self.ansicht.treffer), i, self._trefferzeile(s, rect, text)))
                    self.ansicht.treffer.append((i, rect))
                self.seitenleiste.treffer_dazu(neu)
            zustand["i"] = ende
            if self.ansicht.treffer and zustand["erster"]:
                zustand["erster"] = False
                # ersten Treffer ab der aktuellen Seite zeigen
                n = next((k for k, t in enumerate(self.ansicht.treffer) if t[0] >= self.ansicht.aktuelle), 0)
                self.ansicht.treffer_zeigen(n)
                self.seitenleiste.treffer_markieren(n)
            self.untertitel.set_text(anz(len(self.ansicht.treffer), "%d Treffer", "%d Treffer") +
                                     ("" if ende >= len(dok.seiten) else " …"))
            self.ansicht.queue_draw()
            if ende >= len(dok.seiten):
                self._suche_lauf = None
                if not self.ansicht.treffer:
                    self.untertitel.set_text(_("Nicht gefunden"))
                return False
            return True
        self._suche_lauf = GLib.idle_add(happen)

    def _suche_neu(self):
        if self.suche.get_text():
            self._suche_geaendert()

    def suche_weiter(self, schritt):
        if self.ansicht.treffer:
            self.treffer_waehlen(self.ansicht.treffer_jetzt + schritt)

    def treffer_waehlen(self, k):
        if not self.ansicht.treffer:
            return
        self.ansicht.treffer_zeigen(k)
        n = len(self.ansicht.treffer)
        self.untertitel.set_text(_("Treffer %d von %d") % (self.ansicht.treffer_jetzt + 1, n))
        self.seitenleiste.treffer_markieren(self.ansicht.treffer_jetzt)

    def _trefferzeile(self, s, rect, gesucht):
        """Zeile mit dem Treffer für die Liste in der Seitenleiste (Pango-Markup, Treffer fett,
        vorne gekürzt, damit der Treffer sichtbar bleibt)"""
        w0, _h0 = s.grundgroesse()
        x0, y0, x1, y1 = rect
        mitte = (y0 + y1) / 2
        r = Poppler.Rectangle()
        r.x1, r.x2 = 0, w0
        r.y1, r.y2 = mitte - 1, mitte + 1
        try:
            t = s.quelle.seite(s.index).get_text_for_area(r) or ""
        except Exception:
            t = ""
        t = " ".join(t.split())
        pos = t.lower().find(gesucht.lower())
        if pos < 0:
            return GLib.markup_escape_text(t)
        vorn = t[:pos]
        platz = max(8, 18 - len(gesucht))     # ein, zwei Wörter vor dem Treffer, damit er sichtbar bleibt
        if len(vorn) > platz:
            # vorn kürzen, aber nur an einer Wortgrenze
            rest = vorn[-platz:]
            leer = rest.find(" ")
            vorn = "… " + (rest[leer + 1:] if 0 <= leer < len(rest) - 1 else rest.lstrip())
        return (GLib.markup_escape_text(vorn) + "<b>" + GLib.markup_escape_text(t[pos:pos + len(gesucht)]) +
                "</b>" + GLib.markup_escape_text(t[pos + len(gesucht):]))

    def _treffer_leiste_zu(self):
        self.seitenleiste.treffer_beenden()
        if getattr(self, "_leiste_fuer_suche", False):
            self._leiste_fuer_suche = False
            self.leiste_rahmen.set_reveal_child(False)

    # ---------------------------------------------------------------- Formulare
    def formular_feld_bei(self, i, px, py):
        s = self.dok.seiten[i]
        gx, gy = self.ansicht._in_grundlage(i, px, py)
        for feld, (x0, y0, x1, y1) in s.quelle.felder(s.index):
            if x0 <= gx <= x1 and y0 <= gy <= y1 and not feld.is_read_only():
                return feld, (x0, y0, x1, y1)
        return None

    def formular_klick(self, i, px, py, e):
        f = self.formular_feld_bei(i, px, py)
        if f is None:
            return False
        feld, rect = f
        s = self.dok.seiten[i]
        art = feld.get_field_type()
        if art == Poppler.FormFieldType.BUTTON:
            bt = feld.button_get_button_type()
            if bt == Poppler.FormButtonType.PUSH:
                return True
            if bt == Poppler.FormButtonType.RADIO and feld.button_get_state():
                return True
            feld.button_set_state(not feld.button_get_state())
            self._formular_geaendert(s)
            return True
        if art == Poppler.FormFieldType.TEXT:
            self._textfeld(i, feld, rect)
            return True
        if art == Poppler.FormFieldType.CHOICE:
            self._auswahlfeld(i, feld, rect)
            return True
        return False

    def _feld_rechteck(self, i, rect):
        """Grundlage-Rechteck -> Gdk.Rectangle in der Ansicht"""
        m = self.ansicht._seiten_matrix(i, *self._seiten_lage(i))
        xs, ys = [], []
        for x, y in ((rect[0], rect[1]), (rect[2], rect[3]), (rect[0], rect[3]), (rect[2], rect[1])):
            a, b = m.transform_point(x, y)
            xs.append(a)
            ys.append(b)
        r = Gdk.Rectangle()
        r.x, r.y = int(min(xs)), int(min(ys))
        r.width, r.height = max(1, int(max(xs) - min(xs))), max(1, int(max(ys) - min(ys)))
        return r

    def _seiten_lage(self, i):
        ox, oy = self.ansicht.versatz()
        x, y, _b, _h = self.ansicht.lagen[i]
        return x - ox, y - oy

    def _textfeld(self, i, feld, rect):
        s = self.dok.seiten[i]
        pop = Gtk.Popover.new(self.ansicht)
        pop.set_pointing_to(self._feld_rechteck(i, rect))
        pop.set_position(Gtk.PositionType.BOTTOM)
        if feld.text_is_multiline():
            tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR)
            tv.get_buffer().set_text(feld.text_get_text() or "")
            r = Gtk.ScrolledWindow()
            r.set_size_request(max(220, self._feld_rechteck(i, rect).width), 110)
            r.add(tv)
            pop.add(r)
            holen = lambda: tv.get_buffer().get_text(*tv.get_buffer().get_bounds(), False)  # noqa: E731
            fokus = tv
        else:
            ent = Gtk.Entry(text=feld.text_get_text() or "")
            ent.set_visibility(not feld.text_is_password())
            mx = feld.text_get_max_len()
            if mx and mx > 0:
                ent.set_max_length(mx)
            ent.set_width_chars(max(18, int(self._feld_rechteck(i, rect).width / 8)))
            ent.connect("activate", lambda *_: pop.popdown())
            pop.add(ent)
            holen = ent.get_text
            fokus = ent

        def zu(*_a):
            neu = holen()
            if neu != (feld.text_get_text() or ""):
                feld.text_set_text(neu)
                self._formular_geaendert(s)
        pop.connect("closed", zu)
        pop.show_all()
        pop.popup()
        fokus.grab_focus()

    def _auswahlfeld(self, i, feld, rect):
        s = self.dok.seiten[i]
        pop = Gtk.Popover.new(self.ansicht)
        pop.set_pointing_to(self._feld_rechteck(i, rect))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.set_border_width(4)
        for n in range(feld.choice_get_n_items()):
            b = Gtk.ModelButton(text=feld.choice_get_item(n))
            b.set_property("role", Gtk.ButtonRole.RADIO)
            b.set_property("active", feld.choice_is_item_selected(n))

            def wahl(_b, n=n):
                feld.choice_unselect_all()
                feld.choice_select_item(n)
                self._formular_geaendert(s)
            b.connect("clicked", wahl)
            box.pack_start(b, False, False, 0)
        pop.add(box)
        box.show_all()
        pop.popup()

    def _formular_geaendert(self, s):
        s.quelle.formular_geaendert = True
        s.quelle.version += 1
        self.dok.formular = True
        self.ansicht.neu_zeichnen()
        self.seitenleiste.auffrischen()
        self._knoepfe()

    # ---------------------------------------------------------------- Kontextmenüs
    def kontextmenue_ansicht(self, e):
        m = Gio.Menu()
        if self.ansicht.textauswahl or (self.dok and self.dok.art == "bild"):
            m.append(_("Kopieren"), "win.kopieren")
        if self.dok and self.dok.art == "bild":
            if self.ansicht.textauswahl:
                m.append(_("Bild kopieren"), "win.bild-kopieren")
            if self.dok.bildtext_jetzt() and self.dok.bildtext_jetzt().text:
                m.append(_("Ganzen Text kopieren"), "win.text-kopieren")
        m.append(_("Markieren"), "win.markieren")
        if self.dok and self.dok.art == "bild" and self.ansicht.rechteck:
            m.append(_("Auf Auswahl zuschneiden"), "win.zuschneiden")
        dreh = Gio.Menu()
        dreh.append(_("Nach links drehen"), "win.links-drehen")
        dreh.append(_("Nach rechts drehen"), "win.rechts-drehen")
        m.append_section(None, dreh)
        z = Gio.Menu()
        z.append(_("Passende Größe"), "win.passend")
        z.append(_("Originalgröße"), "win.originalgroesse")
        m.append_section(None, z)
        menue = Gtk.Menu.new_from_model(m)
        menue.attach_to_widget(self.win, None)
        menue.popup_at_pointer(e)

    def kontextmenue_seiten(self, e):
        m = Gio.Menu()
        d = Gio.Menu()
        d.append(_("Nach links drehen"), "win.links-drehen")
        d.append(_("Nach rechts drehen"), "win.rechts-drehen")
        m.append_section(None, d)
        s = Gio.Menu()
        if self.dok and self.dok.art == "pdf":
            s.append(_("Duplizieren"), "win.duplizieren")
            s.append(_("Leere Seite einfügen"), "win.leere-seite")
            s.append(_("Seiten aus Datei einfügen …"), "win.seiten-einfuegen")
            s.append(_("Löschen"), "win.loeschen")
        m.append_section(None, s)
        x = Gio.Menu()
        x.append(_("Exportieren …"), "win.exportieren")
        m.append_section(None, x)
        menue = Gtk.Menu.new_from_model(m)
        menue.attach_to_widget(self.win, None)
        menue.popup_at_pointer(e)

    # ---------------------------------------------------------------- Seiten bearbeiten
    def _betroffene(self):
        """ausgewählte Seiten (Seitenleiste), sonst die aktuelle: [(dok, n)]"""
        aus = [(d, n) for d, n in self.seitenleiste.ausgewaehlt() if d is self.dok]
        if not aus and self.dok:
            aus = [(self.dok, self.ansicht.aktuelle)]
        return aus

    def _geaendert(self, doks, neu_anordnen=True):
        for d in doks:
            d.merken()
        self.seitenleiste.neu()
        if neu_anordnen:
            self.ansicht.neu_zeichnen()
        self._knoepfe()

    def drehen(self, grad):
        if not self.dok:
            return
        for d, n in self._betroffene():
            s = d.seiten[n]
            s.drehung = (s.drehung + grad) % 360
        self._geaendert([self.dok])

    def seiten_loeschen(self):
        if not self.dok or self.dok.art != "pdf":
            return
        weg = sorted({n for d, n in self._betroffene()}, reverse=True)
        if len(weg) >= len(self.dok.seiten):
            self.melden(_("Ein PDF braucht mindestens eine Seite."))
            return
        for n in weg:
            del self.dok.seiten[n]
        self._geaendert([self.dok])
        n = min(weg[-1], len(self.dok.seiten) - 1)
        self.seitenleiste.markiere(self.dok, n)
        self.ansicht.zu_seite(n, weich=False)
        self.melden(anz(len(weg), "%d Seite gelöscht", "%d Seiten gelöscht") + "  ·  " + _("⌘Z macht es rückgängig"))

    def seiten_duplizieren(self):
        if not self.dok or self.dok.art != "pdf":
            return
        auswahl = sorted({n for d, n in self._betroffene()})
        kopien = [self.dok.seiten[n].duplikat() for n in auswahl]
        stelle = auswahl[-1] + 1
        self.dok.seiten[stelle:stelle] = kopien
        self._geaendert([self.dok])

    def seiten_verschieben(self, auswahl, ziel_dok, idx, kopie=False):
        """Seiten ziehen: innerhalb eines PDFs umsortieren, in ein anderes PDF verschieben oder Bilder
        als Seiten in ein PDF übernehmen"""
        if not auswahl or ziel_dok is None:
            return
        if ziel_dok.art != "pdf":
            if all(d.art == "bild" for d, _n in auswahl):         # Bilder umsortieren
                doks = [d for d, _n in auswahl]
                rest = [d for d in self.dokumente if d not in doks]
                stelle = rest.index(ziel_dok) + (1 if idx > 0 else 0) if ziel_dok in rest else len(rest)
                self.dokumente = rest[:stelle] + doks + rest[stelle:]
                self.seitenleiste.neu()
                self._titel()
            return
        seiten, quellen = [], {}
        for d, n in auswahl:
            s = d.seiten[n]
            if d.art == "bild":
                if not s.bereit():
                    s.quelle.jetzt_laden()
                breite = ziel_dok.seiten[0].groesse()[0] if ziel_dok.seiten else None
                seiten.append(modell.bild_als_pdf_seite(s, breite))
            elif kopie or d is not ziel_dok and False:
                seiten.append(s.duplikat())
            else:
                seiten.append(s)
                quellen.setdefault(id(d), (d, []))[1].append(n)
        geaendert = {id(ziel_dok): ziel_dok}
        # aus den Quellen entfernen (Index im Ziel passt sich an)
        for _k, (d, ns) in quellen.items():
            for n in sorted(ns, reverse=True):
                if d is ziel_dok and n < idx:
                    idx -= 1
                del d.seiten[n]
            geaendert[id(d)] = d
        ziel_dok.seiten[idx:idx] = seiten
        leer = [d for d in geaendert.values() if not d.seiten and d is not ziel_dok]
        for d in leer:              # ganz geleertes PDF schließt sich (nur dieses Fenster, Datei bleibt)
            self.dokumente.remove(d)
            del geaendert[id(d)]
        self._geaendert(list(geaendert.values()))
        if ziel_dok is not self.dok:
            self.dokument_zeigen(ziel_dok, idx)
        else:
            self.ansicht.zu_seite(idx, weich=False)
        for k in range(len(seiten)):
            z = self.seitenleiste.zeile(ziel_dok, idx + k)
            if z is not None:
                self.seitenleiste.liste.select_row(z)

    def dateien_einfuegen(self, uris, dok, idx):
        """PDFs/Bilder aus Dateien als Seiten an Stelle idx einfügen"""
        neu = []
        for u in uris:
            pfad = Gio.File.new_for_uri(u).get_path() if "://" in u else u
            if not pfad or not os.path.isfile(pfad):
                continue
            d = self._datei_oeffnen(pfad)
            if d is None:
                continue
            if d.art == "pdf":
                neu.extend(d.seiten)
            else:
                d.seiten[0].quelle.jetzt_laden()
                breite = dok.seiten[0].groesse()[0] if dok.seiten else None
                neu.append(modell.bild_als_pdf_seite(d.seiten[0], breite))
        if not neu:
            return
        if dok.art != "pdf":
            self.oeffnen([Gio.File.new_for_uri(u).get_path() for u in uris])
            return
        dok.seiten[idx:idx] = neu
        self._geaendert([dok])
        self.zu_seite(dok, idx)
        self.melden(anz(len(neu), "%d Seite eingefügt", "%d Seiten eingefügt"))

    def seiten_aus_datei(self):
        d = Gtk.FileChooserNative.new(_("Seiten aus Datei einfügen"), self.win, Gtk.FileChooserAction.OPEN,
                                      _("Einfügen"), None)
        d.set_select_multiple(True)
        f = Gtk.FileFilter()
        f.add_pixbuf_formats()
        f.add_mime_type("application/pdf")
        f.add_pattern("*.pdf")
        d.set_filter(f)
        if d.run() == Gtk.ResponseType.ACCEPT:
            self.dateien_einfuegen(d.get_uris(), self.dok, self.ansicht.aktuelle + 1)

    def leere_seite(self):
        if not self.dok or self.dok.art != "pdf":
            return
        n = self.ansicht.aktuelle
        w, h = self.dok.seiten[n].groesse() if self.dok.seiten else (595.28, 841.89)
        self.dok.seiten.insert(n + 1, modell.leere_pdf_seite(w, h))
        self._geaendert([self.dok])
        self.ansicht.zu_seite(n + 1)

    def seiten_als_dateien(self, auswahl):
        """zum Herausziehen aus der Seitenleiste: Seiten als Dateien im Temp-Ordner"""
        uris = []
        ordner = tempfile.mkdtemp(prefix="schaukasten-ziehen-")
        for d, n in auswahl:
            s = d.seiten[n]
            stamm = os.path.splitext(d.titel or "Seite")[0]
            if d.art == "pdf":
                t = modell.Dokument("pdf", None, [s])
                ziel = os.path.join(ordner, "%s %s %d.pdf" % (stamm, _("Seite"), n + 1))
                try:
                    sichern.pdf_schreiben(t, ziel)
                except Exception as e:      # noqa: BLE001
                    print("Schaukasten:", e)
                    continue
            else:
                ziel = os.path.join(ordner, "%s.png" % stamm)
                sichern.bild_schreiben(s.fertiges_bild(), ziel, "png")
            uris.append(GLib.filename_to_uri(ziel))
        return uris

    # ---------------------------------------------------------------- Bildwerkzeuge
    def _bild_ersetzen(self, fl, melden=None, dok=None):
        """Bildseite bekommt neue Fläche (alle Markierungen und Drehung sind darin eingerechnet).
        dok: das Bild, für das gerechnet wurde (inzwischen kann ein anderes zu sehen sein)"""
        dok = dok or self.dok
        if dok not in self.dokumente:
            return
        s = dok.seiten[0]
        s.arbeit, s.ebenen, s.drehung = fl, [], 0
        if dok is self.dok:
            self.ansicht.ueberschreiben.clear()
            self.ansicht.rechteck = None
        self._geaendert([dok])
        if melden:
            self.melden(melden)

    def spiegeln(self, waagrecht):
        if not self.dok or self.dok.art != "bild" or not self.dok.seiten[0].bereit():
            return
        alt = self.dok.seiten[0].rendern(1.0)
        fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, alt.get_width(), alt.get_height())
        cr = cairo.Context(fl)
        if waagrecht:
            cr.translate(alt.get_width(), 0)
            cr.scale(-1, 1)
        else:
            cr.translate(0, alt.get_height())
            cr.scale(1, -1)
        cr.set_source_surface(alt, 0, 0)
        cr.paint()
        self._bild_ersetzen(fl)

    def zuschneiden(self):
        r = self.ansicht.rechteck
        if not self.dok or self.dok.art != "bild" or not r or not self.dok.seiten[0].bereit():
            return
        alt = self.dok.seiten[0].rendern(1.0)
        x, y, b, h = [int(round(v)) for v in r]
        b, h = max(1, min(b, alt.get_width() - x)), max(1, min(h, alt.get_height() - y))
        fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, b, h)
        cr = cairo.Context(fl)
        cr.set_source_surface(alt, -x, -y)
        cr.paint()
        self._bild_ersetzen(fl)

    def groesse_anpassen(self):
        if self.dok and self.dok.art == "bild" and self.dok.seiten[0].bereit():
            werkzeuge.groesse_dialog(self, self.dok.seiten[0], self._bild_ersetzen)

    def farbe_anpassen(self):
        if self.dok and self.dok.art == "bild" and self.dok.seiten[0].bereit():
            if getattr(self, "_farbe", None) and self._farbe.get_window():
                self._farbe.present()
                return
            dok = self.dok
            self._farbe = werkzeuge.FarbeAnpassen(self, dok.seiten[0], lambda fl: self._bild_ersetzen(fl, dok=dok))

    def hintergrund_weg(self):
        if not self.dok or self.dok.art != "bild" or not self.dok.seiten[0].bereit():
            return
        voll = self.dok.seiten[0].rendern(1.0)
        self.arbeitet(_("Hintergrund wird entfernt …"))
        dok = self.dok

        def fertig(fl):
            self.arbeitet(None)
            if self.dok is dok:
                self._bild_ersetzen(fl, _("Hintergrund entfernt. Gesichert wird mit Transparenz (PNG, HEIC, WebP)."))
        werkzeuge.im_hintergrund(lambda: werkzeuge.hintergrund_entfernen(voll), fertig,
                                 lambda e: (self.arbeitet(None), self.melden(str(e))))

    # ---------------------------------------------------------------- Markieren
    def markieren_starten(self, unterschrift=False):
        if not self.dok or self.markieren is not None:
            return
        i = self.ansicht.aktuelle if self.dok.art == "pdf" else 0
        s = self.dok.seiten[i]
        if not s.bereit():
            self.melden(_("Das Bild wird noch geladen …"))
            return
        skala = self.win.get_scale_factor()
        letzte = s.ebenen[-1] if s.ebenen and s.ebenen[-1].drehung_bei == s.drehung else None
        w, h = s.groesse()
        if s.ist_pdf:
            m = letzte.massstab if letzte else round(min(3.0, max(1.5, 2400 / max(w, h))), 3)
            faktor = m
        else:
            m = 1.0
            faktor = max(float(skala), max(w, h) / 1100)
        bild = s.rendern(m, ohne_letzte_ebene=letzte is not None, alpha=True)
        knopf = werkzeuge.UnterschriftKnopf(self, self._unterschrift_einsetzen)
        self._markieren_seite = (s, i, m, bild)
        self.markieren = mk.Markieren(self.dok.pfad or "", einbett={
            "bild": bild, "faktor": faktor, "formen": letzte.formen if letzte else [],
            "fenster": self.win, "fertig": lambda m_: self._markieren_ende(True),
            "abbrechen": lambda m_: self._markieren_ende(False), "extras": [knopf],
            "ohne_zuschnitt": s.ist_pdf, "werkzeug": "auswahl" if letzte else "stift"})
        alt = self.stapel.get_child_by_name("markieren")
        self.stapel.remove(alt)
        self.stapel.add_named(self.markieren.widget, "markieren")
        self.stapel.set_visible_child_name("markieren")
        self._knoepfe()
        self.markieren.flaeche.grab_focus()
        if unterschrift:
            GLib.timeout_add(250, lambda: knopf.set_active(True) and False)

    def _unterschrift_einsetzen(self, u):
        if not self.markieren:
            return
        bild = self.markieren.bild
        breite = bild.get_width() * 0.28
        fo = mk.unterschrift_form(u, self.markieren.vorgabe, self.markieren.faktor,
                                  self.markieren.mitte_sichtbar(), breite)
        self.markieren.form_einfuegen(fo)

    def _markieren_ende(self, uebernehmen):
        m = self.markieren
        if m is None:
            return
        s, i, massstab, bild = self._markieren_seite
        if uebernehmen and m.stelle > 0:
            if not s.ist_pdf and m.zuschnitt and m.zuschnitt[2] > 4 and m.zuschnitt[3] > 4:
                s.arbeit, s.ebenen, s.drehung = m.fertiges_bild(), [], 0
            else:
                ebenen = list(s.ebenen)
                if ebenen and ebenen[-1].drehung_bei == s.drehung:
                    ebenen.pop()
                if m.formen:
                    ebenen.append(modell.Ebene(copy.deepcopy(m.formen), s.drehung, massstab, bild))
                s.ebenen = ebenen
            self.dok.merken()
            if s.ist_pdf and any(f.art == "verpixeln" for f in m.formen):
                GLib.timeout_add(400, lambda: self.melden(
                    _("Beim Sichern wird diese Seite zu einem Bild: so ist verpixelter Text wirklich weg."), 6) and False)
        self.markieren = None
        self.stapel.set_visible_child_name("dokument")
        self.ansicht.neu_zeichnen()
        self.seitenleiste.auffrischen()
        self._knoepfe()
        self.ansicht.grab_focus()

    # ---------------------------------------------------------------- Bearbeiten
    def widerrufen(self):
        if self.dok and self.dok.kann_widerrufen():
            self.dok.widerrufen()
            self._nach_verlauf()

    def wiederholen(self):
        if self.dok and self.dok.kann_wiederholen():
            self.dok.wiederholen()
            self._nach_verlauf()

    def _nach_verlauf(self):
        self.ansicht.rechteck = None
        self.ansicht.textauswahl = None
        self.seitenleiste.neu()
        self.ansicht.neu_zeichnen()
        self._knoepfe()

    def alles_auswaehlen(self):
        if self.seitenleiste.liste.has_focus() or isinstance(self.win.get_focus(), Gtk.ListBoxRow):
            self.seitenleiste.liste.select_all()
            return
        self.ansicht.alles_auswaehlen()
        self._knoepfe()

    def ganzen_text_kopieren(self):
        bt = self.dok.bildtext_jetzt() if self.dok else None
        if bt and bt.text:
            self._text_ablegen(bt.text)

    def _text_ablegen(self, text):
        cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        cb.set_text(text, -1)
        cb.store()
        self.melden(_("Text kopiert"), 1.6)

    def kopieren(self):
        cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        if not self.dok:
            return
        if isinstance(self.win.get_focus(), Gtk.ListBoxRow) and self.dok.art == "pdf":
            self.app.ablage = [self.dok.seiten[n].duplikat() for _d, n in self._betroffene()]
            self.melden(anz(len(self.app.ablage), "%d Seite kopiert", "%d Seiten kopiert"))
            return
        if self.dok.art == "pdf":
            t = self.ansicht.ausgewaehlter_text()
            if t:
                cb.set_text(t, -1)
                cb.store()
            return
        t = self.ansicht.ausgewaehlter_text()       # im Bild markierter Text
        if t:
            self._text_ablegen(t)
            return
        self.bild_kopieren()

    def bild_kopieren(self):
        cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        s = self.dok.seiten[0] if self.dok and self.dok.art == "bild" else None
        if s is None or not s.bereit():
            return
        fl = s.rendern(1.0)
        r = self.ansicht.rechteck
        if r:
            x, y, b, h = [int(round(v)) for v in r]
            neu = cairo.ImageSurface(cairo.FORMAT_ARGB32, max(1, b), max(1, h))
            c = cairo.Context(neu)
            c.set_source_surface(fl, -x, -y)
            c.paint()
            fl = neu
        pb = Gdk.pixbuf_get_from_surface(fl, 0, 0, fl.get_width(), fl.get_height())
        cb.set_image(pb)
        cb.store()
        self.melden(_("Bild kopiert"), 1.6)

    def einsetzen(self):
        if self.dok and self.dok.art == "pdf" and self.app.ablage:
            n = self.ansicht.aktuelle + 1
            self.dok.seiten[n:n] = [s.duplikat() for s in self.app.ablage]
            self._geaendert([self.dok])
            self.ansicht.zu_seite(n)
            return
        cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        pb = cb.wait_for_image()
        if pb is None:
            return
        fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, pb.get_width(), pb.get_height())
        c = cairo.Context(fl)
        Gdk.cairo_set_source_pixbuf(c, pb, 0, 0)
        c.paint()
        if self.dok and self.dok.art == "pdf":
            n = self.ansicht.aktuelle + 1
            breite = self.dok.seiten[0].groesse()[0]
            self.dok.seiten.insert(n, modell.bild_als_pdf_seite(modell.neue_bildseite(fl), breite))
            self._geaendert([self.dok])
            self.ansicht.zu_seite(n)
        else:
            self.aus_zwischenablage()

    # ---------------------------------------------------------------- Sichern
    def _schreibbar(self, dok):
        if dok.art == "pdf":
            return True
        e = os.path.splitext(dok.pfad or "")[1][1:].lower()
        if e in ("tif", "tiff", "webp", "png") and sichern.mehrere_bilder(dok.pfad):
            return False        # wir zeigen und schreiben nur das erste Bild: der Rest wäre weg
        return e in LESBAR

    def sichern(self, danach=None):
        d = self.dok
        if d is None:
            return
        if self.markieren:
            self._markieren_ende(True)
        if d.pfad is None or not self._schreibbar(d) or not os.access(os.path.dirname(d.pfad) or ".", os.W_OK):
            self.sichern_unter(danach=danach)
            return
        if not d.geaendert:
            if danach:
                danach(True)
            return
        if d.art == "bild":
            e = os.path.splitext(d.pfad)[1][1:].lower()
            fl = d.seiten[0].fertiges_bild()
            if e in ("jpg", "jpeg", "bmp") and self._transparent(fl):
                self.melden(_("JPEG kennt keine Transparenz: sichere es als PNG oder HEIC."))
                self.sichern_unter(endung="png", danach=danach)
                return
        self._schreiben(d, d.pfad, d.art, danach=danach)

    @staticmethod
    def _transparent(fl):
        if fl.get_format() != cairo.FORMAT_ARGB32:
            return False
        try:
            im = sichern.flaeche_zu_pil(fl)
            return sichern.hat_transparenz(im)
        except Exception:
            return False

    def _schreiben(self, d, ziel, format_, qualitaet=88, danach=None, neu_laden=True):
        """im Hintergrund schreiben; danach das Dokument aus der Datei neu öffnen"""
        if getattr(d, "wird_gesichert", False):      # zweimal ⌘S: nicht zu zweit in dieselbe Datei schreiben
            self.melden(_("Wird gesichert …"))
            if danach:
                danach(False)
            return
        d.wird_gesichert = True
        self.arbeitet(_("Wird gesichert …"))
        stand = self._sicher_stand(d)
        if d.art == "bild":
            fl = d.seiten[0].fertiges_bild()
            exif = d.pfad if d.pfad and os.path.exists(d.pfad) else None

            def arbeit():
                sichern.bild_schreiben(fl, ziel, format_ if format_ != "bild" else None, qualitaet, exif)
        else:
            bild = copy.copy(d)         # was jetzt zu sehen ist; am Dokument darf weitergearbeitet werden
            bild.seiten = [s.kopie() for s in d.seiten]

            def arbeit():
                sichern.pdf_schreiben(bild, ziel)

        def fertig(_e):
            d.wird_gesichert = False
            self.arbeitet(None)
            if neu_laden:
                self._nach_sichern(d, ziel, stand)
            if danach:
                danach(True)

        def fehler(e):
            d.wird_gesichert = False
            self.arbeitet(None)
            self._fehler(_("Sichern hat nicht geklappt."), str(e))
            if danach:
                danach(False)
        werkzeuge.im_hintergrund(arbeit, fertig, fehler)

    @staticmethod
    def _sicher_stand(d):
        """woran man sieht, ob während des Sicherns weitergearbeitet wurde"""
        return (d.verlauf[d.stelle], d.passwort_neu,
                [s.quelle.version for s in d.seiten if s.ist_pdf])

    def _nach_sichern(self, d, ziel, stand):
        """das Dokument zeigt danach die gesicherte Datei (Markierungen bleiben änderbar)"""
        if d not in self.dokumente:
            return
        jetzt = self._sicher_stand(d)
        if jetzt[0] is not stand[0] or jetzt[1:] != stand[1:] or (self.markieren and d is self.dok):
            # inzwischen weitergearbeitet: Dokument behalten, nur merken, welcher Stand in der Datei liegt
            d.gesichert = next((i for i, v in enumerate(d.verlauf) if v is stand[0]), -1)
            d.pfad, d.titel = ziel, os.path.basename(ziel)
            self._titel()
            self._knoepfe()
            return
        seite = self.ansicht.aktuelle if d is self.dok else 0
        pw = d.passwort_neu if d.passwort_neu is not None else (
            d.seiten[0].quelle.passwort if d.seiten and d.seiten[0].ist_pdf else None)
        try:
            neu = modell.oeffnen(ziel, pw or None)
        except Exception as e:      # noqa: BLE001
            print("Schaukasten: neu laden:", e)
            d.als_gesichert()
            self._knoepfe()
            return
        if neu.art == "pdf":
            self._markierungen_wiederholen(neu)
        i = self.dokumente.index(d)
        self.dokumente[i] = neu
        self.seitenleiste.neu()
        if d is self.dok:
            self.dokument_zeigen(neu, min(seite, len(neu.seiten) - 1))
        Gtk.RecentManager.get_default().add_item(Gio.File.new_for_path(ziel).get_uri())

    def sichern_unter(self, endung=None, danach=None):
        d = self.dok
        if d is None:
            return
        if d.art == "bild":
            self.exportieren(standard=endung, danach=danach, als_sichern=True)
            return
        dlg = Gtk.FileChooserNative.new(_("Sichern unter"), self.win, Gtk.FileChooserAction.SAVE, _("Sichern"), None)
        dlg.set_do_overwrite_confirmation(True)
        if d.pfad:
            dlg.set_current_folder(os.path.dirname(d.pfad))
        name = os.path.splitext(d.titel or _("Unbenannt"))[0] + ".pdf"
        dlg.set_current_name(name)
        if dlg.run() == Gtk.ResponseType.ACCEPT:
            ziel = dlg.get_filename()
            if not ziel.lower().endswith(".pdf"):
                ziel += ".pdf"
            self._schreiben(d, ziel, "pdf", danach=danach)
        elif danach:
            danach(False)

    def exportieren(self, standard=None, danach=None, als_sichern=False):
        """Exportieren wie am Mac: Format, Qualität, bei PDF auch als Bilder oder mit Passwort"""
        d = self.dok
        if d is None:
            return
        dlg = Gtk.FileChooserDialog(title=_("Sichern unter") if als_sichern else _("Exportieren"),
                                    transient_for=self.win, action=Gtk.FileChooserAction.SAVE)
        dlg.add_buttons(_("Abbrechen"), Gtk.ResponseType.CANCEL, _("Sichern"), Gtk.ResponseType.OK)
        dlg.set_default_response(Gtk.ResponseType.OK)
        dlg.set_do_overwrite_confirmation(True)
        if d.pfad:
            dlg.set_current_folder(os.path.dirname(d.pfad))
        else:
            ordner = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DESKTOP) or os.path.expanduser("~")
            dlg.set_current_folder(ordner)
        stamm = os.path.splitext(d.titel or _("Unbenannt"))[0]
        extra = Gtk.Grid(column_spacing=8, row_spacing=6)
        extra.set_halign(Gtk.Align.CENTER)
        fmt = Gtk.ComboBoxText()
        if d.art == "pdf":
            wahl = [("pdf", "PDF"), ("png", "PNG"), ("jpg", "JPEG"), ("heic", "HEIC"), ("tiff", "TIFF")]
        else:
            wahl = [("png", "PNG"), ("jpg", "JPEG"), ("heic", "HEIC"), ("webp", "WebP"), ("tiff", "TIFF"),
                    ("pdf", "PDF")]
        for k, t in wahl:
            fmt.append(k, t)
        e0 = standard or (os.path.splitext(d.pfad or "")[1][1:].lower() if d.pfad else None)
        e0 = {"jpeg": "jpg", "tif": "tiff", "heif": "heic"}.get(e0, e0)
        fmt.set_active_id(e0 if e0 in dict(wahl) else wahl[0][0])
        qual = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 30, 100, 1)
        qual.set_value(88)
        qual.set_size_request(180, -1)
        qual.set_value_pos(Gtk.PositionType.RIGHT)
        aufl = Gtk.SpinButton.new_with_range(50, 600, 25)
        aufl.set_value(150)
        pw_an = Gtk.CheckButton(label=_("Verschlüsseln"))
        pw = Gtk.Entry(visibility=False, placeholder_text=_("Passwort"))
        pw2 = Gtk.Entry(visibility=False, placeholder_text=_("Bestätigen"))
        klein = Gtk.CheckButton(label=_("Dateigröße reduzieren"))
        klein.set_sensitive(bool(werkzeuge.shutil.which("gs")))
        zeilen = []

        def zeile(text, w, r):
            l = Gtk.Label(label=text, xalign=1)
            extra.attach(l, 0, r, 1, 1)
            extra.attach(w, 1, r, 2, 1)
            zeilen.append((l, w))
        zeile(_("Format:"), fmt, 0)
        zeile(_("Qualität:"), qual, 1)
        zeile(_("Auflösung (dpi):"), aufl, 2)
        pwbox = Gtk.Box(spacing=6)
        pwbox.pack_start(pw_an, False, False, 0)
        pwbox.pack_start(pw, False, False, 0)
        pwbox.pack_start(pw2, False, False, 0)
        zeile("", pwbox, 3)
        zeile("", klein, 4)

        def name_setzen(*_a):
            e = fmt.get_active_id()
            aktuell = dlg.get_current_name() or stamm
            dlg.set_current_name(os.path.splitext(aktuell)[0] + "." + e)
            sichtbar = {1: e in ("jpg", "heic", "webp"), 2: d.art == "pdf" and e != "pdf",
                        3: e == "pdf" and d.art == "pdf", 4: e == "pdf" and d.art == "pdf"}
            for n, (l, w) in enumerate(zeilen):
                v = sichtbar.get(n, True)
                l.set_visible(v)
                w.set_visible(v)
        fmt.connect("changed", name_setzen)
        pw_an.connect("toggled", lambda b: (pw.set_sensitive(b.get_active()), pw2.set_sensitive(b.get_active())))
        pw.set_sensitive(False)
        pw2.set_sensitive(False)
        dlg.set_current_name(stamm + "." + fmt.get_active_id())
        extra.show_all()
        dlg.set_extra_widget(extra)
        name_setzen()
        while True:
            r = dlg.run()
            if r != Gtk.ResponseType.OK:
                dlg.destroy()
                if danach:
                    danach(False)
                return
            if pw_an.get_active() and pw_an.get_visible() and (not pw.get_text() or pw.get_text() != pw2.get_text()):
                self._fehler(_("Die Passwörter stimmen nicht überein."))
                continue
            break
        ziel = dlg.get_filename()
        e = fmt.get_active_id()
        if not ziel.lower().endswith("." + e) and not (e == "jpg" and ziel.lower().endswith(".jpeg")):
            ziel += "." + e
        q, dpi = int(qual.get_value()), int(aufl.get_value())
        passwort = pw.get_text() if pw_an.get_active() and pw_an.get_visible() else None
        reduzieren = klein.get_active() and klein.get_visible()
        dlg.destroy()
        if d.art == "bild":
            if e == "pdf":
                self.arbeitet(_("Wird exportiert …"))
                werkzeuge.im_hintergrund(lambda: sichern.bilder_als_pdf([d.seiten[0]], ziel),
                                         lambda _x: (self.arbeitet(None), self.melden(_("Exportiert"))),
                                         lambda ex: (self.arbeitet(None), self._fehler(str(ex))))
                return
            self._schreiben(d, ziel, e, q, danach=danach, neu_laden=als_sichern)
            return
        if e == "pdf":
            alt = d.passwort_neu
            if passwort:
                d.passwort_neu = passwort

            def arbeit():
                sichern.pdf_schreiben(d, ziel)
                if reduzieren:
                    sichern.pdf_verkleinern(ziel, ziel)
            self.arbeitet(_("Wird exportiert …"))

            def fertig(_x):
                d.passwort_neu = alt
                self.arbeitet(None)
                self.melden(_("Exportiert"))
            werkzeuge.im_hintergrund(arbeit, fertig, lambda ex: (self.arbeitet(None), self._fehler(str(ex))))
            return
        seiten = [d.seiten[n] for _d, n in self._betroffene()] if len(self.seitenleiste.ausgewaehlt()) > 1 \
            else d.seiten
        ordner, name = os.path.split(ziel)
        self.arbeitet(_("Wird exportiert …"))
        werkzeuge.im_hintergrund(
            lambda: sichern.seiten_als_bilder(seiten, ordner, os.path.splitext(name)[0], e, dpi, q),
            lambda namen: (self.arbeitet(None), self.melden(anz(len(namen), "%d Bild exportiert",
                                                                 "%d Bilder exportiert"))),
            lambda ex: (self.arbeitet(None), self._fehler(str(ex))))

    def als_pdf_exportieren(self):
        d = self.dok
        if d is None:
            return
        if d.art == "pdf":
            self.exportieren(standard="pdf")
            return
        bilder = [x for x in self.dokumente if x.art == "bild"]
        dlg = Gtk.FileChooserNative.new(_("Als PDF exportieren"), self.win, Gtk.FileChooserAction.SAVE,
                                        _("Sichern"), None)
        dlg.set_do_overwrite_confirmation(True)
        if d.pfad:
            dlg.set_current_folder(os.path.dirname(d.pfad))
        dlg.set_current_name(os.path.splitext(d.titel or _("Unbenannt"))[0] + ".pdf")
        if dlg.run() != Gtk.ResponseType.ACCEPT:
            return
        ziel = dlg.get_filename()
        if not ziel.lower().endswith(".pdf"):
            ziel += ".pdf"
        for b in bilder:
            if not b.seiten[0].bereit():
                b.seiten[0].quelle.jetzt_laden()
        seiten = [b.seiten[0] for b in bilder]
        self.arbeitet(_("Wird exportiert …"))
        werkzeuge.im_hintergrund(lambda: sichern.bilder_als_pdf(seiten, ziel),
                                 lambda _x: (self.arbeitet(None), self.melden(
                                     anz(len(seiten), "%d Bild als PDF exportiert", "%d Bilder als PDF exportiert"))),
                                 lambda ex: (self.arbeitet(None), self._fehler(str(ex))))

    def verkleinern(self):
        if not self.dok or self.dok.art != "pdf":
            return
        self.exportieren(standard="pdf")

    def passwort(self):
        d = self.dok
        if not d or d.art != "pdf":
            return
        hat = bool(d.seiten and d.seiten[0].ist_pdf and d.seiten[0].quelle.passwort)
        dlg = Gtk.MessageDialog(transient_for=self.win, modal=True, message_type=Gtk.MessageType.QUESTION,
                                buttons=Gtk.ButtonsType.NONE, text=_("Passwort"))
        box = dlg.get_message_area()
        box.set_spacing(8)
        dlg.format_secondary_text(_("Wer das Dokument öffnen will, braucht dann dieses Passwort. Es gilt ab dem nächsten Sichern.")
                   if not hat else _("Dieses Dokument hat ein Passwort. Du kannst es ändern oder entfernen."))
        p1 = Gtk.Entry(visibility=False, placeholder_text=_("Neues Passwort"))
        p2 = Gtk.Entry(visibility=False, placeholder_text=_("Bestätigen"), activates_default=True)
        box.pack_start(p1, False, False, 0)
        box.pack_start(p2, False, False, 0)
        if hat:
            dlg.add_button(_("Passwort entfernen"), 2)
        dlg.add_buttons(_("Abbrechen"), Gtk.ResponseType.CANCEL, _("OK"), Gtk.ResponseType.OK)
        dlg.set_default_response(Gtk.ResponseType.OK)
        p1.show()
        p2.show()
        p1.grab_focus()
        while True:
            r = dlg.run()
            if r == Gtk.ResponseType.OK and (not p1.get_text() or p1.get_text() != p2.get_text()):
                dlg.format_secondary_markup("<b>%s</b>" % GLib.markup_escape_text(
                    _("Die Passwörter stimmen nicht überein.")))
                continue
            break
        if r == Gtk.ResponseType.OK:
            d.passwort_neu = p1.get_text()
            self.melden(_("Das Passwort gilt ab dem nächsten Sichern (⌘S)."))
        elif r == 2:
            d.passwort_neu = ""
            self.melden(_("Das Passwort fällt beim nächsten Sichern (⌘S) weg."))
        dlg.destroy()
        self._knoepfe()

    # ---------------------------------------------------------------- Texterkennung
    def text_erkennen(self):
        if not self.dok:
            return
        if not werkzeuge.tesseract_da():
            d = Gtk.MessageDialog(transient_for=self.win, modal=True, message_type=Gtk.MessageType.QUESTION,
                                  text=_("Texterkennung nachladen?"))
            d.format_secondary_text(_("Damit wird Text in Scans und Fotos auswählbar und durchsuchbar. Dafür "
                                      "lädt boskoop ein Zusatzpaket (etwa 15 MB, Deutsch und Englisch)."))
            d.add_buttons(_("Abbrechen"), Gtk.ResponseType.CANCEL, _("Laden"), Gtk.ResponseType.OK)
            d.set_default_response(Gtk.ResponseType.OK)
            r = d.run()
            d.destroy()
            if r != Gtk.ResponseType.OK:
                return
            self.arbeitet(_("Texterkennung wird geladen …"))

            def fertig(ok, fehler):
                self.arbeitet(None)
                if ok and werkzeuge.tesseract_da():
                    self.text_erkennen()
                elif fehler:
                    self._fehler(_("Laden hat nicht geklappt."), fehler)
            werkzeuge.paket_installieren(["tesseract-ocr", "tesseract-ocr-deu", "tesseract-ocr-eng"], fertig)
            return
        d = self.dok
        if d.art == "bild":
            self._bildtext_suchen(gefragt=True)
            return
        # PDF: nur Seiten ohne eigenen Text, je Quelle
        auftraege = {}
        for s in d.seiten:
            if not s.ist_pdf:
                continue
            t, _r = s.quelle.text(s.index)
            if len(t.strip()) < 15:
                auftraege.setdefault(id(s.quelle), (s.quelle, set()))[1].add(s.index)
        if not auftraege:
            self.melden(_("Dieses PDF hat schon auswählbaren Text."))
            return
        gesamt = sum(len(v[1]) for v in auftraege.values())
        self.arbeitet(anz(gesamt, "Text wird erkannt (%d Seite) …", "Text wird erkannt (%d Seiten) …"))

        def fortschritt(n, von):
            self.arbeitet(_("Text wird erkannt: Seite %d von %d …") % (n + 1, von))
            return False

        def arbeit():
            return [(q, werkzeuge.ocr_pdf_quelle(q, sorted(ix), fortschritt)) for q, ix in auftraege.values()]

        def fertig(erg):
            self.arbeitet(None)
            for q, daten in erg:
                q.neu_laden(daten)
                q.formular_geaendert = False
            d.formular = True           # zählt als Änderung: beim Sichern kommt die Textschicht mit
            self.ansicht.neu_zeichnen()
            self._suche_neu()
            self._knoepfe()
            self.melden(_("Text erkannt. Du kannst ihn jetzt auswählen und durchsuchen; ⌘S sichert ihn mit."), 6)
        werkzeuge.im_hintergrund(arbeit, fertig, lambda e: (self.arbeitet(None), self._fehler(str(e))))

    # ---------------------------------------------------------------- Text im Bild markieren
    def _bildtext_planen(self):
        """nach jedem Wechsel und jeder Änderung: Knopf passend zeigen, Erkennung gleich im Leerlauf beginnen"""
        d = self.dok if self.dok and self.dok.art == "bild" and self.dok.seiten else None
        stand = d.seiten[0].schluessel() if d else None
        bt = d.bildtext_jetzt() if d else None
        da = bool(bt and bt.text)
        if self._text_lauf and (self._text_lauf[1] is not d or self._text_lauf[2] != stand):
            self._bildtext_abbrechen()
        if not da:
            if self.k_text.get_active():
                self.k_text.set_active(False)
            if d and self.ansicht.textauswahl:
                self.ansicht.textauswahl = None     # gehört zum vorigen Stand des Bildes
        self.text_rahmen.set_reveal_child(da)
        self.text_rahmen.set_sensitive(da)
        if self._text_uhr:
            GLib.source_remove(self._text_uhr)
            self._text_uhr = None
        if d and bt is None and not self._text_lauf and d.seiten[0].bereit() and self.markieren is None and \
                werkzeuge.tesseract_da():
            # kurz warten: wer durch Bilder blättert, soll nichts davon merken
            self._text_uhr = GLib.timeout_add(500, self._bildtext_suchen)

    def _bildtext_abbrechen(self):
        if self._text_lauf:
            self._text_lauf[0].abbrechen()
            if self._text_lauf[3]:
                self.arbeitet(None)
            self._text_lauf = None

    def _bildtext_ende(self, *_a):
        self._bildtext_abbrechen()
        if self._text_uhr:
            GLib.source_remove(self._text_uhr)
            self._text_uhr = None

    def _bildtext_suchen(self, gefragt=False):
        """gefragt: über das Menü „Text erkennen“, dann zeigen, dass gerechnet wird, und das Ergebnis hervorheben"""
        if self._text_uhr:
            GLib.source_remove(self._text_uhr)
            self._text_uhr = None
        d = self.dok
        if not d or d.art != "bild" or not d.seiten[0].bereit():
            return False
        s = d.seiten[0].kopie()
        bt = d.bildtext_jetzt()
        if bt is not None:
            if gefragt:
                self._bildtext_antwort(bt)
            return False
        if gefragt:
            self.arbeitet(_("Text wird erkannt …"))
        if self._text_lauf:              # läuft schon im Hintergrund
            self._text_lauf[3] = self._text_lauf[3] or gefragt
            return False
        lauf = bildtext.Lauf()
        m = 1.0
        fl = s.bildflaeche()
        if s.drehung or s.ebenen:        # so lesen, wie es zu sehen ist: gedreht, Verpixeltes bleibt verpixelt
            m = min(1.0, bildtext.massstab(*s.groesse()))
            fl = s.rendern(m)
        fl.flush()
        hier = self._text_lauf = [lauf, d, s.schluessel(), gefragt]

        def ende(text, fehler=None):
            if text is not None:
                d.bildtext_setzen(s, text)
            if self._text_lauf is not hier:
                return
            self._text_lauf = None
            if hier[3]:
                self.arbeitet(None)
            if text is None:
                # nicht immer wieder versuchen, bis sich das Bild ändert
                d.bildtext_setzen(s, bildtext.Bildtext())
                if hier[3]:
                    self._fehler(_("Der Text ließ sich nicht lesen."), str(fehler or ""))
                return
            self._knoepfe()
            self.ansicht.queue_draw()
            if hier[3]:
                self._bildtext_antwort(text)
        werkzeuge.im_hintergrund(lambda: lauf.rechnen(fl, werkzeuge.ocr_sprachen(), m), ende,
                                 lambda e: ende(None, e))
        return False

    def _bildtext_antwort(self, bt):
        if not bt.text:
            self.melden(_("Kein Text gefunden."))
            return
        self.k_text.set_active(True)
        self.melden(_("Markiere Text mit der Maus, ⌘C kopiert ihn."), 5)

    def _text_zeigen(self, k):
        self.ansicht.text_zeigen = k.get_active()
        self.ansicht.queue_draw()
        self.ansicht.grab_focus()

    # ---------------------------------------------------------------- Informationen
    def informationen(self):
        d = self.dok
        if not d:
            return
        zeilen = []
        if d.pfad:
            zeilen.append((_("Datei"), d.pfad))
            try:
                zeilen.append((_("Größe"), GLib.format_size(os.path.getsize(d.pfad))))
            except OSError:
                pass
        if d.art == "pdf" and d.seiten:
            q = d.seiten[0].quelle
            doc = q.doc
            zeilen.append((_("Seiten"), str(len(d.seiten))))
            w, h = d.seiten[0].groesse()
            zeilen.append((_("Seitenformat"), "%.0f × %.0f mm" % (w / 72 * 25.4, h / 72 * 25.4)))
            for k, v in ((_("Titel"), doc.get_title()), (_("Autor"), doc.get_author()),
                         (_("Thema"), doc.get_subject()), (_("Stichwörter"), doc.get_keywords()),
                         (_("Erstellt mit"), doc.get_creator()), (_("PDF erzeugt von"), doc.get_producer()),
                         (_("Version"), doc.get_pdf_version_string())):
                if v:
                    zeilen.append((k, v))
            for k, t in ((_("Erstellt"), doc.get_creation_date()), (_("Geändert"), doc.get_modification_date())):
                if t and t > 0:
                    zeilen.append((k, time.strftime("%d.%m.%Y %H:%M", time.localtime(t))))
            zeilen.append((_("Verschlüsselt"), _("Ja") if q.passwort else _("Nein")))
            felder = sum(len(q.felder(i)) for i in range(min(q.anzahl(), 50)))
            if felder:
                zeilen.append((_("Formularfelder"), str(felder)))
        elif d.art == "bild":
            s = d.seiten[0]
            w, h = s.groesse()
            zeilen.append((_("Abmessungen"), "%d × %d Pixel" % (w, h)))
            if s.quelle.format:
                zeilen.append((_("Format"), s.quelle.format.upper()))
            zeilen.extend(self._exif(d.pfad))
        dlg = Gtk.Dialog(title=_("Informationen"), transient_for=self.win)
        g = Gtk.Grid(column_spacing=12, row_spacing=4)
        g.set_border_width(14)
        for r, (k, v) in enumerate(zeilen):
            a = Gtk.Label(label=k, xalign=1, yalign=0)
            a.get_style_context().add_class("dim-label")
            b = Gtk.Label(label=v, xalign=0, selectable=True)
            b.set_line_wrap(True)
            b.set_max_width_chars(52)
            g.attach(a, 0, r, 1, 1)
            g.attach(b, 1, r, 1, 1)
        dlg.get_content_area().add(g)
        dlg.add_button(_("Fertig"), Gtk.ResponseType.OK)
        dlg.connect("response", lambda *_: dlg.destroy())
        dlg.show_all()

    def _exif(self, pfad):
        if not pfad:
            return []
        try:
            from PIL import Image, ExifTags
            with Image.open(pfad) as im:
                ex = im.getexif()
                info = dict(ex)
                try:
                    info.update(ex.get_ifd(0x8769))
                except Exception:
                    pass
                gps = bool(ex.get_ifd(0x8825)) if hasattr(ex, "get_ifd") else False
        except Exception:
            return []
        namen = {v: k for k, v in ExifTags.TAGS.items()}
        aus = []
        kamera = " ".join(str(info.get(namen[k], "")).strip() for k in ("Make", "Model") if namen.get(k) in info)
        if kamera.strip():
            aus.append((_("Kamera"), kamera.strip()))
        if namen.get("DateTimeOriginal") in info:
            aus.append((_("Aufgenommen"), str(info[namen["DateTimeOriginal"]])))
        teile = []
        if namen.get("FNumber") in info:
            teile.append("ƒ/%.1f" % float(info[namen["FNumber"]]))
        if namen.get("ExposureTime") in info:
            t = float(info[namen["ExposureTime"]])
            teile.append("1/%d s" % round(1 / t) if 0 < t < 1 else "%g s" % t)
        if namen.get("ISOSpeedRatings") in info:
            teile.append("ISO %s" % info[namen["ISOSpeedRatings"]])
        if namen.get("FocalLength") in info:
            teile.append("%g mm" % float(info[namen["FocalLength"]]))
        if teile:
            aus.append((_("Belichtung"), "  ".join(teile)))
        if gps:
            aus.append((_("Ort"), _("Im Bild gespeichert (GPS)")))
        return aus

    # ---------------------------------------------------------------- Teilen
    def teilen_mail(self):
        d = self.dok
        if d and d.pfad:
            try:
                subprocess.Popen(["thunderbird", "-compose", "attachment='%s'" % GLib.filename_to_uri(d.pfad)])
            except OSError:
                Gtk.show_uri_on_window(self.win, "mailto:?attach=" + GLib.filename_to_uri(d.pfad), Gdk.CURRENT_TIME)

    def teilen_brieftaube(self):
        d = self.dok
        if not d or not d.pfad:
            return
        # @@ … @@: das Flatpak darf von sich aus nur "Downloads" lesen
        for befehl in (["flatpak", "run", "--file-forwarding", "org.localsend.localsend_app", "@@", d.pfad, "@@"],
                       ["localsend_app", d.pfad]):
            try:
                subprocess.Popen(befehl)
                return
            except OSError:
                continue
        self.melden(_("Brieftaube (LocalSend) ist nicht installiert."))

    def im_ordner(self):
        d = self.dok
        if d and d.pfad:
            try:
                Gio.DBusProxy.new_for_bus_sync(
                    Gio.BusType.SESSION, Gio.DBusProxyFlags.NONE, None, "org.freedesktop.FileManager1",
                    "/org/freedesktop/FileManager1", "org.freedesktop.FileManager1", None).call_sync(
                    "ShowItems", GLib.Variant("(ass)", ([GLib.filename_to_uri(d.pfad)], "")),
                    Gio.DBusCallFlags.NONE, 3000, None)
            except GLib.Error:
                Gtk.show_uri_on_window(self.win, GLib.filename_to_uri(os.path.dirname(d.pfad)), Gdk.CURRENT_TIME)

    # ---------------------------------------------------------------- Drucken, Diashow
    def drucken(self):
        d = self.dok
        if not d:
            return
        seiten = list(d.seiten) if d.art == "pdf" else [x.seiten[0] for x in self.dokumente if x.art == "bild"]
        op = Gtk.PrintOperation()
        op.set_n_pages(len(seiten))
        op.set_job_name(d.titel or NAME)
        op.set_embed_page_setup(True)
        op.set_use_full_page(False)

        def seite(op_, ctx, n):
            s = seiten[n]
            if not s.bereit():
                s.quelle.jetzt_laden()
            cr = ctx.get_cairo_context()
            pw, ph = ctx.get_width(), ctx.get_height()
            w, h = s.groesse()
            if d.art == "bild":
                f = min(pw / w, ph / h)
                if (w > h) != (pw > ph) and min(ph / w, pw / h) > f:     # quer drucken, wenn es besser passt
                    cr.translate(pw, 0)
                    cr.rotate(1.5708)
                    pw, ph = ph, pw
                    f = min(pw / w, ph / h)
            else:
                f = min(pw / w, ph / h, ctx.get_dpi_x() / 72 * 100)
            cr.translate((pw - w * f) / 2, (ph - h * f) / 2 if d.art == "bild" else 0)
            cr.scale(f, f)
            if s.ist_pdf:
                w0, h0 = s.grundgroesse()
                cr.save()
                cr.transform(modell.dreh_matrix(s.drehung, w0, h0))
                s.quelle.seite(s.index).render_for_printing(cr)
                for e in s.ebenen:
                    e.malen(cr, w0, h0)
                cr.restore()
            else:
                s.malen(cr)
        op.connect("draw-page", seite)
        try:
            op.run(Gtk.PrintOperationAction.PRINT_DIALOG, self.win)
        except GLib.Error as e:
            self._fehler(_("Drucken hat nicht geklappt."), e.message)

    def diashow(self):
        if not self.dok:
            return
        from .diashow import Diashow
        if self.dok.art == "pdf":
            seiten, start = list(self.dok.seiten), self.ansicht.aktuelle
        else:
            seiten = [x.seiten[0] for x in self.dokumente if x.art == "bild"]
            start = self.dokumente.index(self.dok) if self.dok in self.dokumente else 0
        Diashow(self, seiten, start)

    # ---------------------------------------------------------------- Schließen
    def _zu(self, *_a):
        self.schliessen()
        return True

    def schliessen(self):
        if self.markieren:
            self._markieren_ende(True)      # angefangene Striche zählen als Änderung: also nachfragen
        offen = [d for d in self.dokumente if d.geaendert]
        if not offen:
            self.win.destroy()
            return
        d = offen[0]
        self.dokument_zeigen(d)
        dlg = Gtk.MessageDialog(transient_for=self.win, modal=True, message_type=Gtk.MessageType.QUESTION,
                                text=_("Änderungen an „%s“ sichern?") % (d.titel or _("Unbenannt")))
        dlg.format_secondary_text(_("Ohne Sichern gehen deine Änderungen verloren."))
        dlg.add_buttons(_("Nicht sichern"), 1, _("Abbrechen"), Gtk.ResponseType.CANCEL, _("Sichern"), 2)
        dlg.set_default_response(2)
        r = dlg.run()
        dlg.destroy()
        if r == 1:
            d.gesichert, d.stelle, d.formular, d.passwort_neu = 0, 0, False, None
            self.schliessen()
        elif r == 2:
            self.sichern(danach=lambda ok: ok and self.schliessen())

    def dokument_schliessen(self, dok):
        if dok in self.dokumente:
            self.dokumente.remove(dok)
        self.seitenleiste.neu()
        self.dokument_zeigen(self.dokumente[0] if self.dokumente else None)


__all__ = ["Fenster", "io"]
