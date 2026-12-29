"""Das Fenster des Sammelalbums.

Wie 1984: immer eine Seite, darunter der Schieber zum Blättern. Dazu, was es damals nicht gab: eine Übersicht aller
Seiten, Suche, Links. Hinein mit Ziehen oder ⌘V, heraus mit Ziehen oder ⌘C.
"""
import http.client
import os
import sys
import threading
import time

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, Gio, GLib, Pango  # noqa: E402

from .text import _, DEUTSCH, NAME, _T  # noqa: E402
from . import ablage, karten, uebergabe  # noqa: E402

LADEFEHLER = OSError, ValueError, http.client.HTTPException
ZEIGEN_MAX = 20000          # so viele Zeichen zeigt eine Seite, abgelegt und kopiert wird immer alles
WISCH_WEG = 1.2             # so weit müssen zwei Finger waagrecht wischen, bis eine Seite umblättert

CSS = b"""
.sammelalbum .album { background-color: alpha(@theme_fg_color, 0.05); }
.sammelalbum .album.ziel { box-shadow: inset 0 0 0 3px @theme_selected_bg_color; }
.sammelalbum .papier { background-color: #fffdf6; color: #241a1c; border-radius: 2px;
    box-shadow: 0 1px 4px alpha(black, 0.28); }
.sammelalbum .papier label { color: #241a1c; }
.sammelalbum .papier .adresse { color: #736869; }
.sammelalbum .papier .linktitel { font-size: 1.35em; font-weight: 600; }
.sammelalbum .leiste { padding: 6px 10px; border-top: 1px solid alpha(@theme_fg_color, 0.10); }
.sammelalbum .zeile { padding: 0 24px 8px 24px; font-size: 0.92em; }
.sammelalbum .zeile label { opacity: 0.72; }
.sammelalbum .leertitel { font-size: 1.35em; font-weight: 600; }
.sammelalbum iconview { background-color: transparent; }
.sammelalbum iconview:selected { background-color: @theme_selected_bg_color; border-radius: 6px; }
.sammelalbum .pille { background-color: alpha(#141012, 0.80); color: white; border-radius: 99px; padding: 6px 14px; }
.sammelalbum .pille label, .sammelalbum .pille button { color: white; }
.sammelalbum .pille button { background: none; border: none; box-shadow: none; padding: 0 4px; min-height: 0;
    font-weight: 600; }
"""


def anz(n, ein, mehr):
    return _T.ngettext(ein, mehr, n) % n


def bewegung():
    return Gtk.Settings.get_default().get_property("gtk-enable-animations")


class Blatt(Gtk.EventBox):
    """Eine Albumseite. Überall anfassbar: Ziehen nimmt die ganze Seite mit."""

    def __init__(self, fenster, seite):
        super().__init__()
        self.fenster, self.seite = fenster, seite
        self.set_can_focus(True)
        self.set_margin_top(20)
        self.set_margin_bottom(12)
        self.set_margin_start(24)
        self.set_margin_end(24)
        self.get_style_context().add_class("papier")
        {"text": self._text, "bild": self._bild, "link": self._link}[seite.art]()
        fenster.ziehbar(self, lambda *a: self.seite)
        self.connect("button-press-event", self._klick)
        self.show_all()

    def _text(self):
        t = ablage.text_lesen(self.seite.pfad, ZEIGEN_MAX * 4)
        if len(t) > ZEIGEN_MAX:
            t = t[:ZEIGEN_MAX] + "\n…"
        l = Gtk.Label(label=t.replace("\0", ""), xalign=0, yalign=0)
        l.set_line_wrap(True)
        l.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        for r in ("top", "bottom", "start", "end"):
            getattr(l, "set_margin_" + r)(20)
        rollen = Gtk.ScrolledWindow()
        rollen.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        rollen.add(l)
        self.add(rollen)
        self.beschreibung = l

    def _bild(self):
        f = Gtk.DrawingArea()
        f.connect("draw", self._malen)
        self.add(f)
        self.beschreibung = f

    def _malen(self, w, cr):
        a, faktor = w.get_allocation(), w.get_scale_factor()
        grob = self.fenster.kleine.holen(self.seite, karten.B * faktor, karten.H * faktor)[1]
        geladen, pb = self.fenster.grosse.holen(self.seite, 1600, 1600)
        if pb or grob:
            fein = pb is not None
            karten.bild_mit_ecken(cr, pb or grob, 22, 22, a.width - 44, a.height - 44, faktor, 18, not fein)
        elif geladen:
            karten.symbol(cr, "image-missing", (a.width - 64) / 2, (a.height - 64) / 2, 64, faktor)

    def _link(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, valign=Gtk.Align.CENTER)
        box.set_margin_start(24)
        box.set_margin_end(24)
        bild = Gtk.Image.new_from_icon_name("web-browser", Gtk.IconSize.DIALOG)
        bild.set_pixel_size(72)
        box.pack_start(bild, False, False, 0)
        for text, klasse, zeilen in ((self.seite.titel, "linktitel", 3), (self.seite.url, "adresse", 2)):
            l = Gtk.Label(label=text, justify=Gtk.Justification.CENTER)
            l.set_line_wrap(True)
            l.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
            l.set_lines(zeilen)
            l.set_ellipsize(Pango.EllipsizeMode.END)
            l.get_style_context().add_class(klasse)
            box.pack_start(l, False, False, 0)
        self.add(box)
        self.beschreibung = box

    def _klick(self, w, ev):
        if ev.type == Gdk.EventType.DOUBLE_BUTTON_PRESS and ev.button == 1:
            self.fenster.oeffnen()
            return True
        if ev.triggers_context_menu():
            self.fenster.kontextmenue(ev)
            return True
        return False


class Fenster(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=NAME)
        self.app, self.einst = app, app.einst
        self.ordner = ablage.ordner(self.einst)
        self.alle, self.seiten, self.nr = [], [], 0
        self.gezeigt = None                 # Schlüssel der Seite, die gerade im Stapel liegt
        self.geloescht = []                 # Pfade für ⌘Z
        self._wisch, self._wisch_zeit = 0.0, 0
        self._neu_uhr = self._meldung_uhr = None
        self._laden = 0
        self.kleine = karten.Bilder(self._bild_da, 160)
        self.grosse = karten.Bilder(self._bild_da, 4)
        self.flaechen = {}

        self.set_default_size(*self.einst.get("groesse", [560, 480]))
        self.set_size_request(380, 320)
        self.set_icon_name("boskoop-sammelalbum")
        self.get_style_context().add_class("sammelalbum")
        haupt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(haupt)

        self.suchleiste = Gtk.SearchBar()
        self.suche = Gtk.SearchEntry(placeholder_text=_("Im Album suchen"))
        self.suche.set_size_request(280, -1)
        self.suchleiste.add(self.suche)
        self.suchleiste.connect_entry(self.suche)
        self.suche.connect("search-changed", lambda *a: self.filtern())
        haupt.pack_start(self.suchleiste, False, False, 0)

        self.album = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.album.get_style_context().add_class("album")
        haupt.pack_start(self.album, True, True, 0)
        dach = Gtk.Overlay()
        self.album.pack_start(dach, True, True, 0)
        self.ansicht = Gtk.Stack()
        dach.add(self.ansicht)
        self.blaetter = Gtk.Stack()
        self.ansicht.add_named(self.blaetter, "seite")
        self.ansicht.add_named(self._uebersicht_bauen(), "uebersicht")
        self.ansicht.add_named(self._leer_bauen(), "leer")
        self.pille = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER, valign=Gtk.Align.END, margin_bottom=14)
        self.pille.get_style_context().add_class("pille")
        self.pille_rad = Gtk.Spinner()
        self.pille_text = Gtk.Label()
        self.pille_knopf = Gtk.Button(label=_("Widerrufen"))
        self.pille_knopf.connect("clicked", lambda *a: self.widerrufen())
        for w in (self.pille_rad, self.pille_text, self.pille_knopf):
            self.pille.pack_start(w, False, False, 0)
        self.pille.set_no_show_all(True)
        dach.add_overlay(self.pille)

        self.zeile = Gtk.Box(spacing=8)
        self.zeile.get_style_context().add_class("zeile")
        self.angabe = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.herkunft = Gtk.LinkButton.new_with_label("https://boskoop", "")
        self.herkunft.set_relief(Gtk.ReliefStyle.NONE)
        self.zeile.pack_start(self.angabe, True, True, 0)
        self.zeile.pack_end(self.herkunft, False, False, 0)
        self.album.pack_start(self.zeile, False, False, 0)
        self.herkunft.set_no_show_all(True)

        leiste = Gtk.Box(spacing=8)
        leiste.get_style_context().add_class("leiste")
        haupt.pack_start(leiste, False, False, 0)
        wahl = Gtk.Box()
        wahl.get_style_context().add_class("linked")
        self.knoepfe, gruppe = {}, None
        for k, s, t in (("seite", "view-paged-symbolic", _("Seite für Seite (⌘1)")),
                        ("uebersicht", "view-grid-symbolic", _("Übersicht (⌘2)"))):
            b = Gtk.RadioButton.new_from_widget(gruppe)
            gruppe = gruppe or b
            b.set_mode(False)
            b.set_image(Gtk.Image.new_from_icon_name(s, Gtk.IconSize.BUTTON))
            b.set_tooltip_text(t)
            b.get_accessible().set_name(t)
            b.connect("toggled", lambda b, k=k: b.get_active() and self.ansicht_waehlen(k))
            wahl.pack_start(b, False, False, 0)
            self.knoepfe[k] = b
        leiste.pack_start(wahl, False, False, 0)
        self.schieber = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 2, 1)
        self.schieber.set_draw_value(False)
        self.schieber.set_round_digits(0)
        self.schieber.get_accessible().set_name(_("Seite"))
        self._schieber_signal = self.schieber.connect("value-changed", self._geschoben)
        leiste.pack_start(self.schieber, True, True, 0)
        self.stand = Gtk.Label()
        leiste.pack_start(self.stand, False, False, 4)

        self._annehmen()
        self.add_events(Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        self.connect("key-press-event", self._taste)
        # Direkt nach ⌘F gibt es das Suchfeld noch nicht richtig, GTK meldet sonst beim Loslassen der Taste einen Fehler
        self.connect("key-release-event", lambda w, ev: w.get_focus() is not None and not w.get_focus().get_realized())
        self.connect("delete-event", self._schliessen)
        # Zwei Finger waagrecht: vor dem Textblatt abfangen, sonst schluckt es dessen Rollbereich
        self._geste = Gtk.EventControllerScroll.new(self.blaetter, Gtk.EventControllerScrollFlags.BOTH_AXES)
        self._geste.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        self._geste.connect("scroll", self._gewischt)

        haupt.show_all()
        self.ansicht_name = "seite"
        if self.einst.get("ansicht") == "uebersicht":
            self.knoepfe["uebersicht"].set_active(True)
        self.waechter = Gio.File.new_for_path(self.ordner).monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.waechter.connect("changed", self._ordner_geaendert)
        self.lesen()
        if self.einst.get("vorne"):
            self.set_keep_above(True)

    # ================================================================== Aufbau
    def _leer_bauen(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, valign=Gtk.Align.CENTER)
        bild = Gtk.Image.new_from_icon_name("boskoop-sammelalbum", Gtk.IconSize.DIALOG)
        bild.set_pixel_size(96)
        self.leer_titel = Gtk.Label()
        self.leer_titel.get_style_context().add_class("leertitel")
        self.leer_text = Gtk.Label(justify=Gtk.Justification.CENTER)
        self.leer_text.set_line_wrap(True)
        self.leer_text.set_max_width_chars(44)
        for w in (bild, self.leer_titel, self.leer_text):
            box.pack_start(w, False, False, 0)
        return box

    def _uebersicht_bauen(self):
        self.modell = Gtk.ListStore(object, str)
        g = self.gitter = Gtk.IconView(model=self.modell)
        g.set_selection_mode(Gtk.SelectionMode.BROWSE)
        g.set_item_padding(5)
        g.set_column_spacing(4)
        g.set_row_spacing(4)
        g.set_margin(10)
        r = Gtk.CellRendererPixbuf()
        r.set_fixed_size(karten.B, karten.H)
        g.pack_start(r, False)
        g.set_cell_data_func(r, self._karte_setzen)
        g.set_tooltip_column(1)
        g.connect("selection-changed", self._gitter_gewaehlt)
        g.connect("item-activated", lambda *a: self.oeffnen())
        g.connect("button-press-event", self._gitter_klick)
        self._gitter_punkt = (0, 0)
        self.ziehbar(g, self._gitter_seite)
        rollen = Gtk.ScrolledWindow()
        rollen.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        rollen.add(g)
        return rollen

    def _karte_setzen(self, gitter, r, modell, it, _d=None):
        s = modell.get_value(it, 0)
        faktor = self.get_scale_factor()
        fl = self.flaechen.get(s.schluessel)
        if fl is None:
            bereich = gitter.get_visible_range() if gitter.get_mapped() else None
            sichtbar = bereich and bereich[0] <= modell.get_path(it) <= bereich[1]
            if not sichtbar:                # IconView fragt beim Messen nach allen: nur zeichnen, was man sieht
                r.set_property("surface", None)
                return
            geladen, pb = True, None
            if s.art == "bild":
                geladen, pb = self.kleine.holen(s, karten.B * faktor, karten.H * faktor)
            fl = karten.karte(s, pb, faktor)
            if geladen:
                if len(self.flaechen) > 160:
                    self.flaechen.clear()
                self.flaechen[s.schluessel] = fl
        r.set_property("surface", fl)

    def _bild_da(self):
        if self.ansicht_name == "uebersicht":
            self.gitter.queue_draw()
        else:
            self.blaetter.queue_draw()

    # ================================================================== Seiten lesen und zeigen
    def _ordner_geaendert(self, *a):
        if not self._neu_uhr:
            self._neu_uhr = GLib.timeout_add(150, self._neu_lesen)

    def _neu_lesen(self):
        self._neu_uhr = None
        self.lesen()
        return False

    def lesen(self, zeigen=None):
        """Ordner neu lesen. zeigen = Pfad, der danach aufgeschlagen ist; sonst bleibt die Seite, wo sie war."""
        self.alle = ablage.seiten(self.ordner, {s.schluessel: s for s in self.alle})
        self.filtern(zeigen)

    def filtern(self, zeigen=None):
        frage = self.suche.get_text().strip() if self.suchleiste.get_search_mode() else ""
        offen = self.aktuelle()
        if zeigen and frage and not any(s.pfad == zeigen and s.passt(frage) for s in self.alle):
            self.suchleiste.set_search_mode(False)
            frage = ""
        neu = [s for s in self.alle if s.passt(frage)] if frage else list(self.alle)
        ziel = zeigen or (offen.pfad if offen else None)
        nr = next((i for i, s in enumerate(neu) if s.pfad == ziel), min(self.nr, max(0, len(neu) - 1)))
        geaendert = [s.schluessel for s in neu] != [s.schluessel for s in self.seiten]
        self.seiten, self.nr = neu, nr
        if geaendert:
            self.gitter.handler_block_by_func(self._gitter_gewaehlt)
            self.gitter.set_model(None)
            self.modell.clear()
            for s in neu:
                self.modell.append([s, GLib.markup_escape_text(s.titel[:200])])
            self.gitter.set_model(self.modell)
            self.gitter.handler_unblock_by_func(self._gitter_gewaehlt)
        self.leer_titel.set_text(_("Nichts gefunden.") if frage else _("Noch ist das Album leer"))
        self.leer_text.set_text("" if frage else
                                _("Zieh Texte, Bilder oder Links hier herein, oder kopiere etwas und drücke ⌘V. "
                                  "Alles bleibt, bis du es löschst, und lässt sich jederzeit wieder herausziehen."))
        self.zeigen()

    def aktuelle(self):
        return self.seiten[self.nr] if self.nr < len(self.seiten) else None

    def ansicht_waehlen(self, name):
        self.ansicht_name = name
        self.einst.set("ansicht", name)
        self.zeigen()

    def blaettern(self, nr):
        nr = max(0, min(nr, len(self.seiten) - 1))
        if nr != self.nr:
            self.zeigen(nr)

    def zeigen(self, nr=None):
        vorher, self.nr = self.nr, self.nr if nr is None else nr
        s, n = self.aktuelle(), len(self.seiten)
        self.ansicht.set_transition_duration(140 if bewegung() else 0)
        self.ansicht.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.ansicht.set_visible_child_name(self.ansicht_name if s else "leer")
        self.schieber.handler_block(self._schieber_signal)
        self.schieber.set_range(1, max(2, n))
        self.schieber.set_value(self.nr + 1)
        self.schieber.set_sensitive(n > 1)
        self.schieber.handler_unblock(self._schieber_signal)
        self.stand.set_text("%d / %d" % (self.nr + 1, n) if s else "")
        for a in ("kopieren", "ausschneiden", "oeffnen", "loeschen", "in-spuernase"):
            self.app.lookup_action(a).set_enabled(bool(s))
        self._angaben(s)
        if not s:
            return
        if self.ansicht_name == "uebersicht":
            p = Gtk.TreePath.new_from_indices([self.nr])
            if not self.gitter.path_is_selected(p):
                self.gitter.handler_block_by_func(self._gitter_gewaehlt)
                self.gitter.select_path(p)
                self.gitter.set_cursor(p, None, False)
                self.gitter.handler_unblock_by_func(self._gitter_gewaehlt)
                self.gitter.scroll_to_path(p, False, 0, 0)
            self._fokus(self.gitter)
            return
        if self.gezeigt == s.schluessel:
            self._fokus(self.blaetter.get_visible_child())
            return
        alt = self.blaetter.get_visible_child()
        weich = bewegung() and alt is not None and abs(self.nr - vorher) == 1
        self.gezeigt = s.schluessel
        blatt = Blatt(self, s)
        self.blaetter.add(blatt)
        self.blaetter.set_transition_duration(170 if weich else 0)
        self.blaetter.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT if self.nr > vorher
                                          else Gtk.StackTransitionType.SLIDE_RIGHT)
        self.blaetter.set_visible_child(blatt)
        self._fokus(blatt)                  # nie auf der alten Seite lassen, die gleich verschwindet
        for w in self.blaetter.get_children():
            if w not in (alt, blatt):
                w.destroy()
        if alt is not None:
            GLib.timeout_add(220 if weich else 0, lambda: alt.destroy() and False)

    def _fokus(self, w):
        if w is not None and w.get_mapped() and not self.suche.has_focus():
            w.grab_focus()

    def _angaben(self, s):
        self.zeile.set_visible(bool(s))
        if not s:
            return
        teile = [{"text": _("Text"), "bild": _("Bild"), "link": _("Link")}[s.art]]
        if s.art == "text":
            try:
                teile.append(anz(len(ablage.text_lesen(s.pfad)), "%d Zeichen", "%d Zeichen"))
            except OSError:
                pass
        if s.art == "bild":
            teile[0] = s.titel
        t = time.localtime(s.zeit / 1e9)
        teile.append(time.strftime("%-d.%-m.%Y" if DEUTSCH else "%-d %b %Y", t))
        self.angabe.set_text(" · ".join(teile))
        q = s.quelle()
        self.herkunft.set_visible(bool(q))
        if q:
            self.herkunft.set_uri(q)
            self.herkunft.set_label(ablage.kurz_adresse(q)[:40])

    def _geschoben(self, w):
        self.blaettern(int(round(w.get_value())) - 1)

    def _gewischt(self, _g, dx, dy):
        if self.ansicht_name != "seite" or abs(dx) <= abs(dy):
            return False
        jetzt = GLib.get_monotonic_time()
        if jetzt - self._wisch_zeit > 250000:
            self._wisch = 0.0
        self._wisch_zeit = jetzt
        if self._wisch is not None:         # None: für diesen Wisch schon geblättert
            self._wisch += dx
            if abs(self._wisch) >= WISCH_WEG:
                self.blaettern(self.nr + (1 if self._wisch > 0 else -1))
                self._wisch = None
        return True

    # ================================================================== Übersicht
    def _gitter_gewaehlt(self, g):
        p = g.get_selected_items()
        if p:
            self.zeigen(p[0].get_indices()[0])

    def _gitter_klick(self, g, ev):
        self._gitter_punkt = (int(ev.x), int(ev.y))
        if ev.triggers_context_menu():
            p = g.get_path_at_pos(*self._gitter_punkt)
            if p:
                g.select_path(p)
                self.kontextmenue(ev)
            return True
        return False

    def _gitter_seite(self, *a):
        p = self.gitter.get_path_at_pos(*self._gitter_punkt)
        return self.seiten[p.get_indices()[0]] if p else None

    # ================================================================== Herausziehen
    def ziehbar(self, w, welche):
        """w wird zur Quelle; welche() sagt beim Beginn, um welche Seite es geht."""
        zug = {}
        w.drag_source_set(Gdk.ModifierType.BUTTON1_MASK, [], Gdk.DragAction.COPY)

        def druck(_w, ev):
            # Die Formate müssen vor dem Ziehen feststehen, sie hängen von der Seite ab
            if ev.button == 1:
                if w is self.gitter:
                    self._gitter_punkt = (int(ev.x), int(ev.y))
                zug["seite"] = s = welche()
                w.drag_source_set_target_list(uebergabe.ziele_fuer(s) if s else Gtk.TargetList.new([]))
            return False

        def beginn(_w, kontext):
            s = zug.get("seite")
            if not s:
                Gtk.drag_cancel(kontext)
                return
            faktor = self.get_scale_factor()
            pb = self.kleine.holen(s, karten.B * faktor, karten.H * faktor)[1] if s.art == "bild" else None
            fl = karten.karte(s, pb, faktor)
            fl.set_device_offset(-12 * faktor, -12 * faktor)
            Gtk.drag_set_icon_surface(kontext, fl)
            if s.art != "bild":
                uebergabe.xds_anmelden(kontext, uebergabe.kopf(s))

        def daten(_w, kontext, auswahl, _info, _zeit):
            if zug.get("seite"):
                uebergabe.fuellen(zug["seite"], auswahl, auswahl.get_target().name(), kontext)
        w.connect("button-press-event", druck)
        w.connect("drag-begin", beginn)
        w.connect("drag-data-get", daten)

    # ================================================================== Hineinziehen
    def _annehmen(self):
        self.drag_dest_set(0, [], Gdk.DragAction.COPY)
        self._zug = None
        self.connect("drag-motion", self._drueber)
        self.connect("drag-leave", lambda *a: self.album.get_style_context().remove_class("ziel"))
        self.connect("drag-drop", self._losgelassen)
        self.connect("drag-data-received", self._bekommen)

    def _brauchbar(self, kontext):
        if Gtk.drag_get_source_widget(kontext) is not None:
            return []                       # eine eigene Seite über dem eigenen Fenster
        return uebergabe.gewuenscht(a.name() for a in kontext.list_targets())

    def _drueber(self, w, kontext, x, y, zeit):
        ja = bool(self._brauchbar(kontext))
        st = self.album.get_style_context()
        (st.add_class if ja else st.remove_class)("ziel")
        Gdk.drag_status(kontext, Gdk.DragAction.COPY if ja else 0, zeit)
        return True

    def _losgelassen(self, w, kontext, x, y, zeit):
        ziele = self._brauchbar(kontext)
        if not ziele:
            return False
        self._zug = {"offen": ziele, "daten": {}}
        self.drag_get_data(kontext, Gdk.Atom.intern(ziele[0], False), zeit)
        return True

    def _bekommen(self, w, kontext, x, y, auswahl, info, zeit):
        z = self._zug
        if not z:
            return
        ziel = z["offen"].pop(0)
        if auswahl.get_length() > 0:
            z["daten"][ziel] = uebergabe.daten_von(auswahl, ziel)
        if z["offen"]:
            self.drag_get_data(kontext, Gdk.Atom.intern(z["offen"][0], False), zeit)
            return
        self._zug = None
        auftraege = uebergabe.deuten(z["daten"])
        Gtk.drag_finish(kontext, bool(auftraege), False, zeit)
        self.aufnehmen(auftraege)

    def aufnehmen(self, auftraege):
        """Aufträge aus uebergabe.deuten ausführen und die neueste Seite aufschlagen."""
        letzte, abgelehnt = None, 0
        if not auftraege:
            self.melden(_("Hier gehen nur Texte, Bilder und Links."))
            return
        for a in reversed(auftraege):       # die erste Datei liegt am Ende obenauf
            try:
                if a[0] == "geheim":
                    self.melden(_("Das ist ein Passwort. Es bleibt besser in KeePassXC."))
                    return
                if a[0] == "bild-laden":
                    self._bild_laden(a)
                    continue
                p = ausfuehren(a)
            except OSError as e:
                self.melden(_("Konnte nicht abgelegt werden: %s") % (e.strerror or e))
                return
            letzte, abgelehnt = p or letzte, abgelehnt + (p is None)
        if letzte:
            self.lesen(letzte)
        if abgelehnt:
            self.melden(_("Hier gehen nur Texte, Bilder und Links."))

    def _bild_laden(self, auftrag):
        self._laden += 1
        self.melden(_("Bild wird geladen …"), rad=True)

        def arbeit():
            p, fehler = None, False
            try:
                p = bild_laden(auftrag)
            except LADEFEHLER:
                fehler = True
            GLib.idle_add(fertig, p, fehler)

        def fertig(p, fehler):
            self._laden -= 1
            if not self._laden:
                self.melden(None)
            if fehler or not p:
                self.melden(_("Das Bild ließ sich nicht laden."))
            elif ablage.art_von(p) == "link":
                self.melden(_("Das Bild ließ sich nicht laden, der Link ist abgelegt."))
            if p:
                self.lesen(p)
            return False
        threading.Thread(target=arbeit, daemon=True).start()

    # ================================================================== Befehle
    def einsetzen(self):
        auftraege = uebergabe.aus_zwischenablage()
        if auftraege:
            self.aufnehmen(auftraege)
        else:
            self.melden(_("In der Zwischenablage ist nichts zum Ablegen."))

    def kopieren(self):
        s = self.aktuelle()
        if s and uebergabe.kopieren(s):
            self.melden(_("Kopiert"))
            return True
        return False

    def ausschneiden(self):
        if self.kopieren():
            self.loeschen()

    def oeffnen(self):
        s = self.aktuelle()
        if not s:
            return
        try:
            Gtk.show_uri_on_window(self, s.url if s.art == "link" else GLib.filename_to_uri(s.pfad),
                                   Gtk.get_current_event_time())
        except GLib.Error as e:
            self.melden(e.message)

    def in_spuernase(self):
        s = self.aktuelle()
        if not s:
            return
        try:
            Gio.bus_get_sync(Gio.BusType.SESSION, None).call_sync(
                "org.freedesktop.FileManager1", "/org/freedesktop/FileManager1", "org.freedesktop.FileManager1",
                "ShowItems", GLib.Variant("(ass)", ([GLib.filename_to_uri(s.pfad)], "")), None,
                Gio.DBusCallFlags.NONE, 3000, None)
        except GLib.Error:
            Gtk.show_uri_on_window(self, GLib.filename_to_uri(self.ordner), Gdk.CURRENT_TIME)

    def loeschen(self):
        s = self.aktuelle()
        if not s:
            return
        try:
            Gio.File.new_for_path(s.pfad).trash(None)
        except GLib.Error as e:
            self.melden(e.message)
            return
        self.geloescht.append(s.pfad)
        self.app.lookup_action("widerrufen").set_enabled(True)
        self.lesen()
        self.melden(_("Im Papierkorb"), widerruf=True)

    def widerrufen(self):
        """Die zuletzt gelöschte Seite aus dem Papierkorb zurückholen."""
        if not self.geloescht:
            return
        pfad = self.geloescht.pop()
        self.app.lookup_action("widerrufen").set_enabled(bool(self.geloescht))
        self.melden(None)
        try:
            korb = Gio.File.new_for_uri("trash:///")
            treffer = [(i.get_attribute_string("trash::deletion-date") or "", i.get_name())
                       for i in korb.enumerate_children("standard::name,trash::orig-path,trash::deletion-date",
                                                        Gio.FileQueryInfoFlags.NONE, None)
                       if i.get_attribute_byte_string("trash::orig-path") == pfad]
            if not treffer:
                raise GLib.Error(_("Die Seite ist nicht mehr im Papierkorb."))
            korb.get_child(max(treffer)[1]).move(Gio.File.new_for_path(pfad), Gio.FileCopyFlags.NOFOLLOW_SYMLINKS,
                                                 None, None, None)
        except GLib.Error as e:
            self.melden(e.message)
            return
        self.lesen(pfad)

    def melden(self, text, rad=False, widerruf=False):
        if self._meldung_uhr:
            GLib.source_remove(self._meldung_uhr)
            self._meldung_uhr = None
        self.pille.set_visible(bool(text))
        if not text:
            self.pille_rad.stop()
            return
        self.pille_text.set_text(text)
        self.pille_text.show()
        self.pille_rad.set_visible(rad)
        (self.pille_rad.start if rad else self.pille_rad.stop)()
        self.pille_knopf.set_visible(widerruf)
        if not rad:
            self._meldung_uhr = GLib.timeout_add(5000 if widerruf else 2800, self._meldung_weg)

    def _meldung_weg(self):
        self._meldung_uhr = None
        self.pille.hide()
        return False

    def kontextmenue(self, ev):
        m = Gtk.Menu.new_from_model(self.app.seitenmenue())
        m.attach_to_widget(self, None)
        m.connect("selection-done", lambda m: GLib.idle_add(m.destroy))
        m.popup_at_pointer(ev)

    # ================================================================== Tasten, Schließen
    def _taste(self, w, ev):
        if self.suchleiste.get_search_mode() and self.suche.has_focus():
            # ⌘C, ⌘V, ⌘X, ⌘⌫ gehören dann dem Suchfeld, nicht dem Album
            return ev.keyval != Gdk.KEY_Escape and bool(ev.state & Gdk.ModifierType.CONTROL_MASK) and \
                Gdk.keyval_to_lower(ev.keyval) in (Gdk.KEY_c, Gdk.KEY_v, Gdk.KEY_x, Gdk.KEY_BackSpace) and \
                self.suche.event(ev)
        if ev.state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.MOD1_MASK):
            return False
        if self.ansicht_name == "seite" and self.seiten:
            schritt = {Gdk.KEY_Left: self.nr - 1, Gdk.KEY_Right: self.nr + 1, Gdk.KEY_Home: 0,
                       Gdk.KEY_End: len(self.seiten) - 1}.get(ev.keyval)
            if schritt is not None:
                self.blaettern(schritt)
                return True
            if ev.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
                self.oeffnen()
                return True
        return False

    def _schliessen(self, *a):
        self.einst.set("groesse", list(self.get_size()))
        self.waechter.cancel()
        self.kleine.ende()
        self.grosse.ende()
        self.app.fenster = None
        return False


def bild_laden(auftrag):
    """Bild aus dem Netz ins Album; ist es keins oder nicht erreichbar, bleibt wenigstens der Link."""
    _a, adresse, name, link = auftrag
    try:
        daten = uebergabe.bild_holen(adresse)
        endung = uebergabe.bild_pruefen(daten)
        if not endung:
            raise ValueError("kein Bild")
    except LADEFEHLER:
        if link:
            return ablage.link_ablegen(link[1], link[2])
        raise
    if not name and not adresse.startswith("data:"):
        name = os.path.splitext(os.path.basename(GLib.uri_unescape_string(adresse.split("?")[0], None) or ""))[0]
    return ablage.bild_ablegen(daten, endung, name, link[1] if link else None)


def ausfuehren(a):
    if a[0] == "datei":
        return ablage.datei_ablegen(a[1])
    if a[0] == "text":
        return ablage.text_ablegen(a[1], a[2])
    if a[0] == "link":
        return ablage.link_ablegen(a[1], a[2])
    if a[0] == "bild":
        e = uebergabe.bild_pruefen(a[1])
        return ablage.bild_ablegen(a[1], e, quelle=a[2]) if e else None
    return bild_laden(a) if a[0] == "bild-laden" else None


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.boskoop.Sammelalbum", flags=Gio.ApplicationFlags.HANDLES_OPEN)
        GLib.set_application_name(NAME)
        GLib.set_prgname("boskoop-sammelalbum")
        self.einst = ablage.Einstellungen()
        self.fenster = None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self._aktionen()
        self.set_menubar(self._menue())

    def do_activate(self):
        if not self.fenster:
            self.fenster = Fenster(self)
        self.fenster.present()

    def do_open(self, dateien, _n, _hinweis):
        self.do_activate()
        self.fenster.aufnehmen([("datei", d.get_path()) if d.get_path() else ("link", d.get_uri(), None)
                                for d in dateien if d.get_path() or ablage.web_adresse(d.get_uri())])

    # ------------------------------------------------------------------ Menüs
    def _aktionen(self):
        fe = lambda: self.fenster  # noqa: E731
        for name, f, tasten in (
                ("ueber", self._ueber, None),
                ("beenden", self._beenden, "<Primary>q"),
                ("einsetzen", lambda: fe().einsetzen(), "<Primary>v"),
                ("kopieren", lambda: fe().kopieren(), "<Primary>c"),
                ("ausschneiden", lambda: fe().ausschneiden(), "<Primary>x"),
                ("widerrufen", lambda: fe().widerrufen(), "<Primary>z"),
                ("oeffnen", lambda: fe().oeffnen(), "<Primary>o"),
                ("in-spuernase", lambda: fe().in_spuernase(), "<Primary><Shift>r"),
                ("ordner", self._ordner_zeigen, None),
                ("loeschen", lambda: fe().loeschen(), "<Primary>BackSpace"),
                ("suchen", lambda: fe().suchleiste.set_search_mode(True), "<Primary>f"),
                ("seite", lambda: fe().knoepfe["seite"].set_active(True), "<Primary>1"),
                ("uebersicht", lambda: fe().knoepfe["uebersicht"].set_active(True), "<Primary>2"),
                ("fenster-zu", lambda: fe().close(), "<Primary>w"),
                ("minimieren", lambda: fe().iconify(), "<Primary>m")):
            a = Gio.SimpleAction.new(name, None)
            a.connect("activate", lambda _a, _p, f=f, n=name: (fe() or n in ("ueber", "beenden", "ordner")) and f())
            self.add_action(a)
            if tasten:
                self.set_accels_for_action("app." + name, [tasten])
        self.lookup_action("widerrufen").set_enabled(False)
        v = Gio.SimpleAction.new_stateful("vorne", None, GLib.Variant("b", bool(self.einst.get("vorne"))))
        v.connect("change-state", self._vorne)
        self.add_action(v)

    def _vorne(self, a, v):
        a.set_state(v)
        self.einst.set("vorne", v.get_boolean())
        if self.fenster:
            self.fenster.set_keep_above(v.get_boolean())

    @staticmethod
    def _abschnitte(*gruppen):
        m = Gio.Menu()
        for g in gruppen:
            t = Gio.Menu()
            for text, aktion in g:
                t.append(text, "app." + aktion)
            m.append_section(None, t)
        return m

    def seitenmenue(self):
        return self._abschnitte([(_("Öffnen"), "oeffnen"), (_("In Spürnase zeigen"), "in-spuernase")],
                                [(_("Ausschneiden"), "ausschneiden"), (_("Kopieren"), "kopieren")],
                                [(_("In den Papierkorb legen"), "loeschen")])

    def _menue(self):
        m = Gio.Menu()
        m.append_submenu(NAME, self._abschnitte([(_("Über das Sammelalbum"), "ueber")],
                                                [(_("Sammelalbum beenden"), "beenden")]))
        m.append_submenu(_("Ablage"), self._abschnitte(
            [(_("Öffnen"), "oeffnen"), (_("In Spürnase zeigen"), "in-spuernase"),
             (_("Ordner des Albums zeigen"), "ordner")],
            [(_("In den Papierkorb legen"), "loeschen")]))
        m.append_submenu(_("Bearbeiten"), self._abschnitte(
            [(_("Löschen widerrufen"), "widerrufen")],
            [(_("Ausschneiden"), "ausschneiden"), (_("Kopieren"), "kopieren"), (_("Einsetzen"), "einsetzen")],
            [(_("Suchen"), "suchen")]))
        m.append_submenu(_("Darstellung"), self._abschnitte(
            [(_("Seite für Seite"), "seite"), (_("Übersicht"), "uebersicht")]))
        m.append_submenu(_("Fenster"), self._abschnitte(
            [(_("Immer im Vordergrund"), "vorne")],
            [(_("Im Dock ablegen"), "minimieren"), (_("Fenster schließen"), "fenster-zu")]))
        return m

    def _ordner_zeigen(self):
        Gtk.show_uri_on_window(self.fenster, GLib.filename_to_uri(ablage.ordner(self.einst)), Gdk.CURRENT_TIME)

    def _ueber(self):
        d = Gtk.AboutDialog(transient_for=self.fenster, modal=True)
        d.set_program_name(NAME)
        d.set_logo_icon_name("boskoop-sammelalbum")
        d.set_comments(_("Texte, Bilder und Links aufheben und wieder herausziehen, wie im Sammelalbum am ersten Mac "
                         "von 1984. Teil von boskoop."))
        d.set_website("https://github.com/miccitant/boskoop")
        d.set_license_type(Gtk.License.GPL_3_0)
        d.run()
        d.destroy()

    def _beenden(self):
        if self.fenster:
            self.fenster.close()
        self.quit()


def ablegen_ohne_fenster():
    """boskoop-sammelalbum --ablegen: die Zwischenablage ins Album, ein offenes Fenster merkt es von selbst."""
    if not Gtk.init_check(None)[0]:
        return 1
    p = None
    try:
        for a in reversed(uebergabe.aus_zwischenablage()):
            p = ausfuehren(a) or p
    except LADEFEHLER as e:
        print(e, file=sys.stderr)
    return 0 if p else 1


def main():
    if sys.argv[1:] == ["--ablegen"]:
        return ablegen_ohne_fenster()
    return App().run(sys.argv)
