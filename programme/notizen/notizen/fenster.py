"""Das Fenster: links Ordner, in der Mitte die Liste der Notizen, rechts die Notiz."""
import datetime
import os
import shutil
import subprocess
import tempfile
import time

from gi.repository import Gdk, Gio, GLib, Gtk, Pango

from . import ablage as ab, bilder, druck, markdown as md
from .ablage import lesen
from .editor import Editor
from .text import _, DEUTSCH, NAME, anz

ALLE = "*"
MONATE = (_("Januar"), _("Februar"), _("März"), _("April"), _("Mai"), _("Juni"), _("Juli"), _("August"),
          _("September"), _("Oktober"), _("November"), _("Dezember"))


def bewegung():
    return Gtk.Settings.get_default().get_property("gtk-enable-animations")


def _tage(zeit):
    return (datetime.date.today() - datetime.date.fromtimestamp(zeit)).days


def wann(zeit):
    """Kurz für die Liste: heute die Uhrzeit, sonst Wochentag oder Datum"""
    t, d = _tage(zeit), datetime.datetime.fromtimestamp(zeit)
    if t <= 0:
        return d.strftime("%H:%M")
    if t == 1:
        return _("Gestern")
    return d.strftime("%A") if t < 7 else d.strftime("%d.%m.%y" if DEUTSCH else "%d/%m/%y")


def lang_wann(zeit):
    d = datetime.datetime.fromtimestamp(zeit)
    muster = "%d. %s %d, %s" if DEUTSCH else "%d %s %d, %s"
    return muster % (d.day, MONATE[d.month - 1], d.year, d.strftime("%H:%M"))


def gruppe(zeit):
    t, d = _tage(zeit), datetime.date.fromtimestamp(zeit)
    if t <= 0:
        return _("Heute")
    if t == 1:
        return _("Gestern")
    if t < 7:
        return _("Letzte 7 Tage")
    if t < 30:
        return _("Letzte 30 Tage")
    return MONATE[d.month - 1] if d.year == datetime.date.today().year else str(d.year)


class Zeile(Gtk.ListBoxRow):
    """Eine Notiz in der Liste"""

    def __init__(self, fenster, notiz):
        super().__init__()
        self.fenster = fenster
        self.notiz = None
        self.bild_fuer = None
        feld = Gtk.EventBox()
        feld.set_visible_window(False)
        box = Gtk.Box(spacing=8)
        feld.add(box)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        box.pack_start(text, True, True, 0)
        self.titel, self.klein, self.ort = Gtk.Label(xalign=0), Gtk.Label(xalign=0), Gtk.Label(xalign=0)
        self.titel.get_style_context().add_class("titel")
        for w in (self.titel, self.klein, self.ort):
            w.set_ellipsize(Pango.EllipsizeMode.END)
            w.set_single_line_mode(True)
            text.pack_start(w, False, False, 0)
        for w in (self.klein, self.ort):
            w.get_style_context().add_class("klein")
        self.ort.set_no_show_all(True)
        self.bild = Gtk.Image()
        self.bild.set_no_show_all(True)
        self.bild.set_valign(Gtk.Align.CENTER)
        box.pack_end(self.bild, False, False, 0)
        self.add(feld)
        feld.connect("button-press-event", self._maus)
        feld.drag_source_set(Gdk.ModifierType.BUTTON1_MASK,
                             [Gtk.TargetEntry.new("boskoop/notiz", Gtk.TargetFlags.SAME_APP, 1)], Gdk.DragAction.MOVE)
        feld.drag_source_set_icon_name("boskoop-notizen")
        feld.connect("drag-data-get", lambda _w, _c, d, _i, _z: d.set(d.get_target(), 8, self.notiz.pfad.encode()))
        self.setzen(notiz)
        self.show_all()

    def setzen(self, n):
        if n is self.notiz:
            return
        self.notiz = n
        self.titel.set_text(n.titel)
        self.klein.set_text(wann(n.zeit) + "  " + (n.auszug or _("Kein weiterer Text")))
        self.klein.set_tooltip_text(None)
        if n.bild != self.bild_fuer:
            self.bild_fuer = n.bild
            self.bild.hide()
            if n.bild and bilder.masse(n.bild):
                s = self.get_scale_factor()

                def da(pb, soll=n.bild):
                    if pb is None or self.bild_fuer != soll:
                        return
                    k = min(pb.get_width(), pb.get_height())
                    teil = pb.new_subpixbuf((pb.get_width() - k) // 2, (pb.get_height() - k) // 2, k, k)
                    self.bild.set_from_surface(Gdk.cairo_surface_create_from_pixbuf(
                        teil.scale_simple(40 * s, 40 * s, 2), s, None))
                    self.bild.show()
                b, h = bilder.masse(n.bild)
                f = 40 * s / min(b, h)
                bilder.laden(n.bild, max(1, min(4000, round(b * f))), max(1, min(4000, round(h * f))), da)

    def ort_zeigen(self, text):
        self.ort.set_text(text or "")
        self.ort.set_visible(bool(text))

    def _maus(self, _w, ev):
        if ev.button == 3:
            self.fenster.notiz_menue(self, ev)
            return True
        return False


class Fenster(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=NAME)
        self.app, self.ablage, self.einst = app, app.ablage, app.einst
        self.pfad = None            # offene Notiz; None: neu und noch leer
        self.offen = False          # zeigt der Editor gerade eine Notiz?
        self.titel_alt = ""         # Titel beim Öffnen, für den Dateinamen
        self.anhaenge_alt = []
        self.stand = None           # was zuletzt gelesen oder gesichert wurde
        self.ordner = ALLE
        self.woerter = []
        self.zeilen = {}            # Pfad -> Zeile
        self.fehler = False
        self._waehlt = 0
        self._melde_uhr = 0
        self._bau = 0
        self.get_style_context().add_class("notizen")
        g = self.einst.get("groesse", [980, 640])
        schirm = self.get_display().get_primary_monitor() or self.get_display().get_monitor(0)
        platz = schirm.get_workarea() if schirm else None
        if platz and platz.width > 300:
            g = [min(g[0], platz.width), min(g[1], platz.height)]
        self.set_default_size(*g)
        self.set_size_request(620, 380)
        if self.einst.get("voll"):
            self.maximize()
        self._bauen()
        self._aktionen()
        self.connect("delete-event", lambda *_a: self.schliessen() or True)
        self.connect("focus-out-event", lambda *_a: self._zwischendurch() and False)
        self.show_all()
        self.warnung.hide()
        self.meldung.hide()
        self.ordnerleiste.set_visible(self.einst.get("ordnerleiste", True))
        self._leer_zeigen()
        try:
            self.ablage.anlegen()
        except OSError as e:
            self._warnen(_("Der Ordner für die Notizen lässt sich nicht anlegen: %s") % (e.strerror or e))
        self.ablage.geaendert = self.von_aussen_geaendert
        self.ablage.einlesen()
        self.ordner_auffrischen()
        self.liste_auffrischen()
        letzte = self.einst.get("letzte")
        if letzte and letzte in self.ablage.notizen:
            self.oeffnen(letzte)
        elif self.ablage.notizen:
            self.oeffnen(max(self.ablage.notizen.values(), key=lambda n: n.zeit).pfad)

    # ================================================================ Aufbau
    def _knopf(self, symbol, tipp, aktion, ziel=None):
        k = Gtk.Button.new_from_icon_name(symbol, Gtk.IconSize.BUTTON)
        k.set_tooltip_text(tipp)
        k.set_action_name(aktion)
        if ziel is not None:
            k.set_action_target_value(GLib.Variant("s", ziel))
        k.set_focus_on_click(False)
        k.set_valign(Gtk.Align.CENTER)
        k.get_accessible().set_name(tipp)
        return k

    def _bauen(self):
        haupt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(haupt)
        leiste = Gtk.Box(spacing=3)
        leiste.get_style_context().add_class("leiste")
        haupt.pack_start(leiste, False, False, 0)
        leiste.pack_start(self._knopf("view-dual-symbolic", _("Ordner zeigen (⌥⌘S)"), "win.ordnerleiste"), False, False, 0)
        leiste.pack_start(self._knopf("document-new-symbolic", _("Neue Notiz (⌘N)"), "win.neu"), False, False, 0)
        self.format_knopf = Gtk.MenuButton()
        self.format_knopf.add(Gtk.Label(label="Aa"))
        self.format_knopf.get_style_context().add_class("aa")
        self.format_knopf.set_tooltip_text(_("Format"))
        self.format_knopf.set_focus_on_click(False)
        self.format_knopf.set_valign(Gtk.Align.CENTER)
        self.format_knopf.set_popover(self._formatwahl())
        leiste.pack_start(self.format_knopf, False, False, 10)
        leiste.pack_start(self._knopf("object-select-symbolic", _("Checkliste (⇧⌘L)"), "win.art", "haken"), False, False, 0)
        leiste.pack_start(self._knopf("insert-image-symbolic", _("Bild oder Datei anhängen (⇧⌘A)"), "win.anhaengen"),
                          False, False, 0)
        teilen = Gtk.MenuButton()
        teilen.add(Gtk.Image.new_from_icon_name("emblem-shared-symbolic", Gtk.IconSize.BUTTON))
        teilen.set_menu_model(self.app.teilen_menue())
        teilen.set_tooltip_text(_("Teilen"))
        teilen.set_focus_on_click(False)
        teilen.set_valign(Gtk.Align.CENTER)
        self.teilen_knopf = teilen
        leiste.pack_start(teilen, False, False, 10)
        leiste.pack_start(self._knopf("user-trash-symbolic", _("Notiz löschen"), "win.loeschen"), False, False, 0)
        self.suche = Gtk.SearchEntry()
        self.suche.set_placeholder_text(_("Suchen"))
        self.suche.set_width_chars(22)
        self.suche.set_valign(Gtk.Align.CENTER)
        self.suche.connect("search-changed", lambda *_a: self._suchen())
        self.suche.connect("stop-search", lambda *_a: (self.suche.set_text(""), self.editor.grab_focus()))
        self.suche.connect("activate", lambda *_a: self._ersten_treffer())
        leiste.pack_end(self.suche, False, False, 0)
        self.warnung = Gtk.Label(xalign=0)
        self.warnung.set_line_wrap(True)
        self.warnung.get_style_context().add_class("warnung")
        haupt.pack_start(self.warnung, False, False, 0)

        mitte = Gtk.Box()
        haupt.pack_start(mitte, True, True, 0)
        # ------------------------------------------------ Ordner
        self.ordnerleiste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.ordnerleiste.get_style_context().add_class("ordnerleiste")
        self.ordnerleiste.set_size_request(184, -1)
        rollen = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.ordnerliste = Gtk.ListBox()
        self.ordnerliste.set_margin_top(8)
        self.ordnerliste.connect("row-selected", self._ordner_gewaehlt)
        rollen.add(self.ordnerliste)
        self.ordnerleiste.pack_start(rollen, True, True, 0)
        unten = Gtk.Box()
        unten.get_style_context().add_class("unten")
        k = Gtk.Button()
        kb = Gtk.Box(spacing=6)
        kb.pack_start(Gtk.Image.new_from_icon_name("list-add-symbolic", Gtk.IconSize.MENU), False, False, 0)
        kb.pack_start(Gtk.Label(label=_("Neuer Ordner")), False, False, 0)
        k.add(kb)
        k.set_action_name("win.ordner-neu")
        unten.pack_start(k, False, False, 0)
        self.ordnerleiste.pack_start(unten, False, False, 0)
        mitte.pack_start(self.ordnerleiste, False, False, 0)
        # ------------------------------------------------ Liste
        self.listenstapel = Gtk.Stack()
        self.listenstapel.get_style_context().add_class("notizliste")
        self.listenstapel.set_size_request(250, -1)
        rollen = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.liste = Gtk.ListBox()
        self.liste.set_sort_func(self._ordnen)
        self.liste.set_filter_func(self._passt)
        self.liste.set_header_func(self._gruppen)
        self.liste.connect("row-selected", self._notiz_gewaehlt)
        self.liste.connect("key-press-event", self._listentaste)
        rollen.add(self.liste)
        self.listenstapel.add_named(rollen, "liste")
        self.liste_leer = Gtk.Label()
        self.liste_leer.set_line_wrap(True)
        self.liste_leer.set_justify(Gtk.Justification.CENTER)
        self.liste_leer.set_max_width_chars(20)
        self.liste_leer.get_style_context().add_class("leer")
        self.listenstapel.add_named(self.liste_leer, "leer")
        mitte.pack_start(self.listenstapel, False, False, 0)
        # ------------------------------------------------ Notiz
        ueber = Gtk.Overlay()
        mitte.pack_start(ueber, True, True, 0)
        self.blatt = Gtk.Stack()
        self.blatt.get_style_context().add_class("blatt")
        if bewegung():
            self.blatt.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
            self.blatt.set_transition_duration(120)
        ueber.add(self.blatt)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.datum = Gtk.Label()
        self.datum.get_style_context().add_class("datum")
        box.pack_start(self.datum, False, False, 0)
        self.rollen = Gtk.ScrolledWindow()
        self.rollen.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.editor = Editor()
        self.editor.get_accessible().set_name(_("Notiz"))
        self.rollen.add(self.editor)
        box.pack_start(self.rollen, True, True, 0)
        self.blatt.add_named(box, "notiz")
        leer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        leer.set_valign(Gtk.Align.CENTER)
        bild = Gtk.Image.new_from_icon_name("boskoop-notizen", Gtk.IconSize.DIALOG)
        bild.set_pixel_size(96)
        leer.pack_start(bild, False, False, 4)
        self.leer_text = Gtk.Label(label=_("Klick auf „Neue Notiz“ und schreib los.\nGesichert wird von selbst."))
        self.leer_text.set_justify(Gtk.Justification.CENTER)
        self.leer_text.get_style_context().add_class("leer")
        leer.pack_start(self.leer_text, False, False, 0)
        k = Gtk.Button(label=_("Neue Notiz"))
        k.set_action_name("win.neu")
        k.set_halign(Gtk.Align.CENTER)
        leer.pack_start(k, False, False, 4)
        self.blatt.add_named(leer, "leer")
        self.meldung = Gtk.Box(spacing=12)
        self.meldung.get_style_context().add_class("meldung")
        self.meldung.set_halign(Gtk.Align.CENTER)
        self.meldung.set_valign(Gtk.Align.END)
        self.meldung.set_margin_bottom(18)
        self.meldung_text = Gtk.Label()
        self.meldung_knopf = Gtk.Button()
        self.meldung_knopf.connect("clicked", self._meldung_tun)
        self.meldung.pack_start(self.meldung_text, False, False, 0)
        self.meldung.pack_start(self.meldung_knopf, False, False, 0)
        ueber.add_overlay(self.meldung)

        e = self.editor
        e.connect("stand", lambda _e, text: self.sichern(text))
        e.connect("adresse", lambda _e, url: self._adresse(url))
        e.connect("bild-oeffnen", lambda _e, feld: self._bild_oeffnen(feld))
        e.connect("bild-menue", self._bild_menue)
        e.connect("dateien", lambda _e, pfade: self.dateien_anhaengen(pfade))
        e.connect("bilddaten", lambda _e, pb: self._bilddaten(pb))
        e.connect("populate-popup", self._kontextmenue)

    def _formatwahl(self):
        po = Gtk.Popover()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        box.set_border_width(8)
        box.get_style_context().add_class("formatwahl")
        reihe = Gtk.Box(spacing=2, homogeneous=True)
        self.stilknoepfe, self.artknoepfe = {}, {}
        for stil, text, tipp in (("fett", "<b>%s</b>" % _("F"), _("Fett (⌘B)")),
                                 ("kursiv", "<i>%s</i>" % _("K"), _("Kursiv (⌘I)")),
                                 ("unter", "<u>%s</u>" % _("U"), _("Unterstrichen (⌘U)")),
                                 ("durch", "<s>%s</s>" % _("D"), _("Durchgestrichen"))):
            k = Gtk.ToggleButton()
            la = Gtk.Label()
            la.set_markup(text)
            k.add(la)
            k.set_tooltip_text(tipp)
            k.get_accessible().set_name(tipp)
            k.connect("toggled", lambda _k, s=stil: None if self._waehlt else self.editor.stil_umschalten(s))
            self.stilknoepfe[stil] = k
            reihe.pack_start(k, True, True, 0)
        box.pack_start(reihe, False, False, 0)
        box.pack_start(Gtk.Separator(), False, False, 5)
        for art, text, klasse in (("titel", _("Titel"), "gross"), ("kopf", _("Überschrift"), "mittel"),
                                  ("zwischen", _("Zwischenüberschrift"), "fett"), ("text", _("Text"), None),
                                  ("code", _("Feste Zeichenbreite"), "fest"), ("zitat", _("Zitat"), None),
                                  (None, None, None),
                                  ("haken", "☐  " + _("Checkliste"), None), ("punkt", "•  " + _("Punkteliste"), None),
                                  ("zahl", "1. " + _("Nummerierte Liste"), None)):
            if art is None:
                box.pack_start(Gtk.Separator(), False, False, 5)
                continue
            k = Gtk.ToggleButton()
            la = Gtk.Label(label=text, xalign=0)
            if klasse:
                la.get_style_context().add_class(klasse)
            k.add(la)
            k.connect("toggled", self._art_aus_wahl, art)
            self.artknoepfe[art] = k
            box.pack_start(k, False, False, 0)
        po.add(box)
        box.show_all()
        po.connect("map", self._format_stand)
        po.connect("closed", lambda *_a: self.editor.grab_focus())
        self.formatpopover = po
        return po

    def _format_stand(self, *_a):
        self._waehlt += 1
        art, stile = self.editor.stile_jetzt()
        for a, k in self.artknoepfe.items():
            k.set_active(a == art)
        for s, k in self.stilknoepfe.items():
            k.set_active(s in stile)
        self._waehlt -= 1

    def _art_aus_wahl(self, _k, art):
        if not self._waehlt:
            self.editor.arten_setzen(art)
            self.formatpopover.popdown()

    def _aktionen(self):
        def dazu(name, fn, art=None):
            a = Gio.SimpleAction.new(name, GLib.VariantType.new(art) if art else None)
            a.connect("activate", lambda _a, p: fn(p.unpack()) if art else fn())
            self.add_action(a)
            return a
        e = self.editor
        immer = (("neu", self.neu), ("ordner-neu", self.ordner_neu), ("schliessen", self.schliessen),
                 ("importieren", self.importieren), ("suchen", self.suche.grab_focus),
                 ("ordnerleiste", self._ordnerleiste_umschalten),
                 ("ausschneiden", lambda: self._feld("cut_clipboard", e.ausschneiden)),
                 ("kopieren", lambda: self._feld("copy_clipboard", e.kopieren)),
                 ("einsetzen", lambda: self._feld("paste_clipboard", e.einsetzen)),
                 ("alles", lambda: self._feld("select_all", e.alles_auswaehlen)))
        for name, fn in immer:
            dazu(name, fn)
        self.nur_mit_notiz = [
            dazu(name, fn) for name, fn in (
                ("drucken", self.drucken), ("anhaengen", self.anhaengen), ("widerrufen", e.widerrufen),
                ("wiederholen", e.wiederholen), ("einsetzen-text", lambda: e.einsetzen(True)), ("link", self.link),
                ("erledigt", e.haken_umschalten), ("einruecken", lambda: e.einruecken(1)),
                ("ausruecken", lambda: e.einruecken(-1)), ("pdf", self.pdf), ("anheften", self.anheften),
                ("zeigen", self.zeigen), ("loeschen", self.loeschen))]
        self.nur_mit_notiz += [dazu("art", self._art, "s"), dazu("stil", e.stil_umschalten, "s"),
                               dazu("teilen", self.teilen, "s")]

    def _art(self, art):
        self.editor.arten_setzen(art)
        self.editor.grab_focus()

    def _feld(self, methode, sonst):
        """⌘C und Co. gelten dem Suchfeld, wenn der Zeiger dort steht"""
        f = self.get_focus()
        if isinstance(f, Gtk.Entry):
            f.select_region(0, -1) if methode == "select_all" else getattr(f, methode)()
        elif self.offen:
            sonst()

    def _ordnerleiste_umschalten(self):
        an = not self.ordnerleiste.get_visible()
        self.ordnerleiste.set_visible(an)
        self.einst.set("ordnerleiste", an)

    # ================================================================ Ordner
    def ordner_auffrischen(self):
        self._waehlt += 1
        for z in self.ordnerliste.get_children():
            self.ordnerliste.remove(z)
        zahl = {}
        for p in self.ablage.notizen:
            o = self.ablage.ordner_von(p)
            zahl[o] = zahl.get(o, 0) + 1
        if self.ordner != ALLE and self.ordner and self.ordner not in self.ablage.ordner:
            self.ordner = ALLE
        for rel, name, symbol in [(ALLE, _("Alle Notizen"), "view-list-symbolic"), ("", _("Ohne Ordner"), "text-x-generic-symbolic")] + \
                [(o, os.path.basename(o), "folder-symbolic") for o in self.ablage.ordner]:
            z = Gtk.ListBoxRow()
            z.rel = rel
            feld = Gtk.EventBox()
            feld.set_visible_window(False)
            box = Gtk.Box(spacing=8)
            box.set_margin_start(14 * rel.count(os.sep))
            box.pack_start(Gtk.Image.new_from_icon_name(symbol, Gtk.IconSize.MENU), False, False, 0)
            la = Gtk.Label(label=name, xalign=0)
            la.set_ellipsize(Pango.EllipsizeMode.END)
            la.set_max_width_chars(14)
            box.pack_start(la, True, True, 0)
            n = len(self.ablage.notizen) if rel == ALLE else zahl.get(rel, 0)
            la = Gtk.Label(label=str(n))
            la.get_style_context().add_class("anzahl")
            box.pack_end(la, False, False, 0)
            feld.add(box)
            z.add(feld)
            feld.connect("button-press-event", self._ordner_maus, z)
            if rel != ALLE:
                feld.drag_dest_set(Gtk.DestDefaults.ALL, [Gtk.TargetEntry.new("boskoop/notiz", Gtk.TargetFlags.SAME_APP, 1)],
                                   Gdk.DragAction.MOVE)
                feld.connect("drag-motion", lambda _w, _c, _x, _y, _t, r=z: r.get_style_context().add_class("ziel") or False)
                feld.connect("drag-leave", lambda _w, _c, _t, r=z: r.get_style_context().remove_class("ziel"))
                feld.connect("drag-data-received", lambda _w, _c, _x, _y, d, _i, _t, r=rel:
                             GLib.idle_add(lambda p=d.get_data().decode(): self.verschieben(p, r) and False))
            self.ordnerliste.add(z)
            z.show_all()
            if rel == self.ordner:
                self.ordnerliste.select_row(z)
        self._waehlt -= 1

    def _ordner_gewaehlt(self, _l, z):
        if z is None or self._waehlt or z.rel == self.ordner:
            return
        self.ordner = z.rel
        self.liste.invalidate_filter()
        self._orte_zeigen()
        self.liste.invalidate_headers()
        self._liste_stand()

    def _ordner_maus(self, _w, ev, z):
        if ev.button != 3 or not z.rel or z.rel == ALLE:
            return False
        self._menue_zeigen(ev, [(_("Umbenennen …"), lambda: self.ordner_umbenennen(z.rel)),
                                (_("Neuer Unterordner …"), lambda: self.ordner_neu(z.rel)),
                                (_("In Spürnase zeigen"), lambda: self._zeigen(os.path.join(self.ablage.wurzel, z.rel))),
                                None, (_("Ordner löschen …"), lambda: self.ordner_loeschen(z.rel))])
        return True

    def _menue_zeigen(self, ev, eintraege):
        m = Gtk.Menu()
        self._offenes_menue(m, eintraege)
        m.attach_to_widget(self, None)
        m.connect("selection-done", lambda *_a: GLib.idle_add(m.destroy))
        m.popup_at_pointer(ev)

    def _offenes_menue(self, m, eintraege):
        for e in eintraege:
            if e is None:
                i = Gtk.SeparatorMenuItem()
            else:
                i = Gtk.MenuItem(label=e[0])
                if isinstance(e[1], list):
                    unter = Gtk.Menu()
                    self._offenes_menue(unter, e[1])
                    i.set_submenu(unter)
                elif e[1] is None:
                    i.set_sensitive(False)
                else:
                    i.connect("activate", lambda _i, f=e[1]: f())
            i.show()
            m.append(i)

    def _fragen(self, titel, knopf, vorgabe="", platzhalter=""):
        d = Gtk.Dialog(title=titel, transient_for=self, modal=True)
        d.add_button(_("Abbrechen"), Gtk.ResponseType.CANCEL)
        d.add_button(knopf, Gtk.ResponseType.OK).get_style_context().add_class("suggested-action")
        d.set_default_response(Gtk.ResponseType.OK)
        e = Gtk.Entry(text=vorgabe, placeholder_text=platzhalter, activates_default=True, width_chars=34)
        b = d.get_content_area()
        b.set_border_width(12)
        b.set_spacing(8)
        la = Gtk.Label(label=titel, xalign=0)
        b.add(la)
        b.add(e)
        b.show_all()
        ok = d.run() == Gtk.ResponseType.OK
        t = e.get_text().strip()
        d.destroy()
        return t if ok else None

    def _sicher(self, frage, text, knopf):
        d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION, text=frage,
                              secondary_text=text)
        d.add_button(_("Abbrechen"), Gtk.ResponseType.CANCEL)
        d.add_button(knopf, Gtk.ResponseType.OK).get_style_context().add_class("destructive-action")
        ok = d.run() == Gtk.ResponseType.OK
        d.destroy()
        return ok

    def ordner_neu(self, in_ordner=""):
        name = self._fragen(_("Neuer Ordner"), _("Anlegen"), platzhalter=_("Name des Ordners"))
        if name:
            self._versuchen(lambda: self._ordner_anlegen(name, in_ordner))

    def _ordner_anlegen(self, name, in_ordner):
        rel = self.ablage.ordner_neu(name, in_ordner)
        self.ablage.einlesen()
        self.ordner = rel
        self.ordner_auffrischen()
        self.liste_auffrischen()

    def ordner_umbenennen(self, rel):
        name = self._fragen(_("Ordner umbenennen"), _("Umbenennen"), os.path.basename(rel))
        if not name:
            return

        def tun():
            self.editor.ruhe_jetzt()
            war = self.ordner == rel
            neu = self.ablage.ordner_umbenennen(rel, name)
            alt_p = os.path.join(self.ablage.wurzel, rel) + os.sep
            if self.pfad and self.pfad.startswith(alt_p):
                self.pfad = os.path.join(self.ablage.wurzel, neu, self.pfad[len(alt_p):])
                self.editor.ordner = os.path.dirname(self.pfad)
            if war:
                self.ordner = neu
            self.ordner_auffrischen()
            self.liste_auffrischen()
        self._versuchen(tun)

    def ordner_loeschen(self, rel):
        n = sum(1 for p in self.ablage.notizen if (self.ablage.ordner_von(p) + os.sep).startswith(rel + os.sep))
        if n and not self._sicher(_("Ordner „%s“ löschen?") % os.path.basename(rel),
                                  anz(n, "%d Notiz kommt mit in den Papierkorb.", "%d Notizen kommen mit in den Papierkorb."),
                                  _("In den Papierkorb")):
            return

        def tun():
            self.verlassen()
            self.ablage.ordner_loeschen(rel)
            if self.pfad and self.pfad not in self.ablage.notizen:
                self._leer_zeigen()
            self.ordner_auffrischen()
            self.liste_auffrischen()
        self._versuchen(tun)

    def _versuchen(self, fn):
        try:
            fn()
            return True
        except (OSError, GLib.Error) as e:
            self._warnen(_("Das hat nicht geklappt: %s") % (getattr(e, "strerror", None) or getattr(e, "message", None) or e))
            return False

    # ================================================================ Liste
    def _ordnen(self, a, b):
        x, y = (not self.ablage.ist_fest(a.notiz.pfad), -a.notiz.zeit), (not self.ablage.ist_fest(b.notiz.pfad), -b.notiz.zeit)
        return (x > y) - (x < y)

    def _passt(self, z):
        n = z.notiz
        if self.woerter:            # gesucht wird immer überall
            return all(w in n.suche for w in self.woerter)
        return self.ordner == ALLE or self.ablage.ordner_von(n.pfad) == self.ordner

    def _gruppen(self, z, davor):
        def g(x):
            return _("Angeheftet") if self.ablage.ist_fest(x.notiz.pfad) else gruppe(x.notiz.zeit)
        name = g(z)
        if davor is not None and g(davor) == name:
            z.set_header(None)
            return
        kopf = z.get_header()
        if kopf is None:
            kopf = Gtk.Label(xalign=0)
            kopf.get_style_context().add_class("gruppe")
            kopf.show()
            z.set_header(kopf)
        kopf.set_text(name)

    def liste_auffrischen(self):
        """Zeilen an die Ablage angleichen; viele neue Zeilen kommen portionsweise, damit das Fenster nie hängt"""
        da = self.ablage.notizen
        self._waehlt += 1
        for p in [p for p in self.zeilen if p not in da]:
            self.liste.remove(self.zeilen.pop(p))
        for p, z in self.zeilen.items():
            z.setzen(da[p])
        self._waehlt -= 1
        self._fehlende = sorted((n for p, n in da.items() if p not in self.zeilen), key=lambda n: -n.zeit)
        self._portion(40)
        if self._fehlende and not self._bau:
            self._bau = GLib.idle_add(self._weiter)
        self._orte_zeigen()
        self.liste.invalidate_sort()
        self.liste.invalidate_filter()
        self.liste.invalidate_headers()
        self._auswahl_zeigen()
        self._liste_stand()

    def _portion(self, n):
        for notiz in self._fehlende[:n]:
            if notiz.pfad in self.ablage.notizen and notiz.pfad not in self.zeilen:
                z = Zeile(self, self.ablage.notizen[notiz.pfad])
                self.zeilen[notiz.pfad] = z
                self.liste.add(z)
        del self._fehlende[:n]

    def _weiter(self):
        self._portion(25)
        if self._fehlende:
            return True
        self._bau = 0
        self._orte_zeigen()
        self._auswahl_zeigen()
        self._liste_stand()
        return False

    def _orte_zeigen(self):
        ueberall = bool(self.woerter) or self.ordner == ALLE
        for p, z in self.zeilen.items():
            o = self.ablage.ordner_von(p)
            z.ort_zeigen("▸ " + o.replace(os.sep, " ▸ ") if ueberall and o else None)

    def _liste_stand(self):
        sichtbar = any(self._passt(z) for z in self.zeilen.values())
        self.liste_leer.set_text(_("Nichts gefunden") if self.woerter else _("Noch keine Notizen"))
        self.listenstapel.set_visible_child_name("liste" if sichtbar else "leer")

    def _auswahl_zeigen(self):
        self._waehlt += 1
        z = self.zeilen.get(self.pfad) if self.offen else None
        if z:
            self.liste.select_row(z)
        else:
            self.liste.unselect_all()
        self._waehlt -= 1

    def _notiz_gewaehlt(self, _l, z):
        if z is None or self._waehlt or z.notiz.pfad == self.pfad and self.offen:
            return
        self.oeffnen(z.notiz.pfad)

    def _listentaste(self, _w, ev):
        k = ev.get_keyval()[1]
        if k in (Gdk.KEY_Delete, Gdk.KEY_BackSpace):
            self.loeschen()
            return True
        if k in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_Tab):
            self.editor.grab_focus()
            return True
        return False

    def _suchen(self):
        self.woerter = [w for w in self.suche.get_text().casefold().split() if w]
        self.liste.invalidate_filter()
        self._orte_zeigen()
        self.liste.invalidate_headers()
        self._liste_stand()
        if self.offen:
            self.editor.fundstellen(self.woerter, True)

    def _ersten_treffer(self):
        for i in range(len(self.zeilen)):
            z = self.liste.get_row_at_index(i)
            if z and self._passt(z):
                self.liste.select_row(z)
                return

    def notiz_menue(self, zeile, ev):
        self.liste.select_row(zeile)
        p = zeile.notiz.pfad
        hier = self.ablage.ordner_von(p)
        orte = [(_("Ohne Ordner") if not o else o.replace(os.sep, " ▸ "),
                 (lambda o=o: self.verschieben(p, o)) if o != hier else None) for o in [""] + self.ablage.ordner]
        self._menue_zeigen(ev, [
            (_("Notiz lösen") if self.ablage.ist_fest(p) else _("Notiz anheften"), self.anheften),
            (_("Bewegen nach"), orte), None,
            (_("Teilen"), [(_("Per Mail"), lambda: self.teilen("mail")),
                           (_("Mit der Brieftaube"), lambda: self.teilen("brieftaube")),
                           (_("Aufs iPhone"), lambda: self.teilen("iphone"))]),
            (_("In Spürnase zeigen"), self.zeigen), None, (_("Notiz löschen"), self.loeschen)])

    # ================================================================ Notiz öffnen, sichern, verlassen
    def _leer_zeigen(self):
        self.offen, self.pfad, self.stand = False, None, None
        self.editor.laden("", self.ablage.wurzel)
        self.blatt.set_visible_child_name("leer")
        self.set_title(NAME)
        self._bedienbar()

    def _bedienbar(self):
        for a in self.nur_mit_notiz:
            a.set_enabled(self.offen)
        self.format_knopf.set_sensitive(self.offen)
        self.teilen_knopf.set_sensitive(self.offen)

    def neu(self):
        self.verlassen()
        if self.woerter:
            self.suche.set_text("")
        self.pfad, self.offen, self.stand = None, True, ""
        self.titel_alt, self.anhaenge_alt = "", []
        self.editor.laden("", self._ordner_pfad())
        self.blatt.set_visible_child_name("notiz")
        self.datum.set_text(lang_wann(time.time()))
        self.set_title(_("Neue Notiz"))
        self._auswahl_zeigen()
        self._bedienbar()
        self.editor.grab_focus()

    def _ordner_pfad(self):
        return os.path.join(self.ablage.wurzel, "" if self.ordner == ALLE else self.ordner)

    def oeffnen(self, pfad, zeiger=0):
        if self.offen and pfad == self.pfad:
            return
        self.verlassen()
        try:
            text = lesen(pfad)
        except OSError as e:
            self._warnen(_("Die Notiz lässt sich nicht öffnen: %s") % (e.strerror or e))
            return
        n = self.ablage.notizen.get(pfad) or self.ablage.auffrischen(pfad)
        self.pfad, self.offen, self.stand = pfad, True, text
        self.titel_alt = n.titel if n else ""
        self.anhaenge_alt = self.ablage.anhaenge(text)
        self.editor.laden(text, os.path.dirname(pfad), zeiger)
        self.blatt.set_visible_child_name("notiz")
        self.set_title(self.titel_alt or NAME)
        self.datum.set_text(lang_wann(n.zeit) if n else "")
        self.einst.set("letzte", pfad)
        if self.woerter:
            self.editor.fundstellen(self.woerter, True)
        else:
            GLib.idle_add(lambda: self.rollen.get_vadjustment().set_value(0) and False)
        self._auswahl_zeigen()
        self._bedienbar()

    def sichern(self, text):
        """Kommt vom Editor, kurz nachdem jemand zu tippen aufhört"""
        if not self.offen or text == self.stand:
            return True
        titel = self.editor.titel()
        try:
            if self.pfad is None:
                if not text.strip():
                    return True
                self.pfad = self.ablage.neuer_pfad(os.path.relpath(self.editor.ordner, self.ablage.wurzel), titel)
                self.titel_alt = titel or _("Neue Notiz")
                neu = True
            else:
                neu = not os.path.exists(self.pfad)
                self._fremde_fassung()
            self.ablage.schreiben(self.pfad, text)
        except OSError as e:
            if self.stand == "" and self.pfad not in self.ablage.notizen:
                self.pfad = None
            self.fehler = True
            self._warnen(_("Die Notiz konnte nicht gesichert werden (%s). Sie bleibt offen, "
                           "und boskoop versucht es gleich noch einmal.") % (e.strerror or e))
            GLib.timeout_add_seconds(5, self._nochmal)
            return False
        self.stand = text
        if self.fehler:
            self.fehler = False
            self.warnung.hide()
        n = self.ablage.notizen.get(self.pfad)
        self.set_title(titel or NAME)
        if n:
            self.datum.set_text(lang_wann(n.zeit))
        if neu:
            self.einst.set("letzte", self.pfad)
            self.ordner_auffrischen()
            self.liste_auffrischen()
        elif n and self.pfad in self.zeilen:
            z = self.zeilen[self.pfad]
            z.setzen(n)
            z.changed()
            self.liste.invalidate_headers()
        return True

    def _nochmal(self):
        if self.fehler and self.offen:
            self.sichern(self.editor.markdown())
        return False

    def _fremde_fassung(self):
        """Hat ein anderes Programm die Datei seit dem Lesen geändert? Dann dessen Fassung aufheben."""
        try:
            fremd = lesen(self.pfad)
        except OSError:
            return
        if fremd != self.stand:
            stamm, endung = os.path.splitext(self.pfad)
            p = ab.freier_pfad(os.path.dirname(self.pfad), os.path.basename(stamm) + " " + _("(andere Fassung)"), endung)
            ab.sicher_schreiben(p, fremd)
            self.ablage.auffrischen(p)
            self.stand = fremd
            GLib.idle_add(lambda: self.liste_auffrischen() and False)
            self.melden(_("Ein anderes Programm hat diese Notiz geändert. Beide Fassungen sind da."))

    def _zwischendurch(self):
        """Fenster nicht mehr vorn: gleich sichern"""
        self.editor.ruhe_jetzt()

    def verlassen(self):
        """Vor dem Wechsel: sichern, Datei wie die erste Zeile nennen, nicht mehr gebrauchte Bilder wegräumen"""
        if not self.offen:
            return True
        self.editor.ruhe_jetzt()
        gut = not self.fehler or self.sichern(self.editor.markdown())
        if not gut or not self.pfad or self.stand is None:
            return gut
        try:
            jetzt = self.ablage.anhaenge(self.stand)
            weg = [a for a in self.anhaenge_alt if a not in jetzt]
            weg += [a for a in getattr(self, "neue_anhaenge", []) if a not in jetzt and a not in weg]
            if weg:
                self.ablage.aufraeumen(os.path.dirname(self.pfad), weg)
            self.neue_anhaenge = []
            titel = self.editor.titel()
            if titel and titel != self.titel_alt:
                alt, neu = self.pfad, self.ablage.passend_benennen(self.pfad, self.titel_alt, titel)
                if neu != alt:
                    self.pfad = neu
                    self.zeilen[neu] = self.zeilen.pop(alt, None) or Zeile(self, self.ablage.notizen[neu])
                    if self.zeilen[neu].get_parent() is None:
                        self.liste.add(self.zeilen[neu])
                    self.zeilen[neu].setzen(self.ablage.notizen[neu])
                    self.einst.set("letzte", neu)
                self.titel_alt = titel
        except OSError:
            pass            # nur der Dateiname, der Inhalt ist gesichert
        return gut

    def von_aussen_geaendert(self):
        """Spürnase, Abgleich oder ein anderes Programm hat im Ordner etwas geändert"""
        vorher = dict(self.ablage.notizen)
        ordner = list(self.ablage.ordner)
        self.ablage.einlesen()
        if self.ablage.notizen == vorher and self.ablage.ordner == ordner:
            return
        if self.offen and self.pfad:
            if self.pfad not in self.ablage.notizen:
                if not self.editor.uhr and not os.path.exists(self.pfad):
                    self._leer_zeigen()
            elif not self.editor.uhr and not self.fehler:
                try:
                    text = lesen(self.pfad)
                except OSError:
                    text = self.stand
                if text != self.stand:
                    self.stand = text
                    self.anhaenge_alt = self.ablage.anhaenge(text)
                    self.editor.laden(text, os.path.dirname(self.pfad), self.editor.puffer.props.cursor_position)
        self.ordner_auffrischen()
        self.liste_auffrischen()

    def von_aussen(self, pfade):
        """boskoop-notizen DATEI: liegt sie bei den Notizen, öffnen; sonst als Kopie übernehmen"""
        eigene = [os.path.realpath(p) for p in pfade if self.ablage.drin(p)]
        fremde = [p for p in pfade if not self.ablage.drin(p)]
        if fremde:
            self._uebernehmen(fremde)
        elif eigene and os.path.isfile(eigene[0]):
            self.ordner = ALLE
            self.ordner_auffrischen()
            self.oeffnen(eigene[0])
            self.liste_auffrischen()

    def schliessen(self):
        if not self.verlassen() and not self._sicher(
                _("Die Notiz ist nicht gesichert."),
                _("Der Text lässt sich gerade nicht schreiben, zum Beispiel weil der Speicher voll ist. "
                  "Beim Schließen gehen die letzten Änderungen verloren."), _("Trotzdem schließen")):
            return
        voll = self.is_maximized()
        self.einst.set("voll", voll)
        if not voll:
            self.einst.set("groesse", list(self.get_size()))
        self._meldung_weg()
        self.offen = False
        self.app.fenster = None
        self.ablage.geaendert = None
        self.destroy()

    # ================================================================ Mit einer Notiz tun
    def anheften(self):
        self.editor.ruhe_jetzt()
        if self.pfad:
            self.ablage.anheften(self.pfad, not self.ablage.ist_fest(self.pfad))
            self.liste.invalidate_sort()
            self.liste.invalidate_headers()

    def verschieben(self, pfad, ordner):
        def tun():
            offen = self.offen and pfad == self.pfad
            if offen:
                if not self.verlassen():
                    return
                neu = self.ablage.verschieben(self.pfad, ordner)
                self.offen = False
            else:
                neu = self.ablage.verschieben(pfad, ordner)
            self.ordner_auffrischen()
            self.liste_auffrischen()
            if offen:
                self.oeffnen(neu)
        self._versuchen(tun)

    def loeschen(self):
        if not self.offen:
            return
        self.editor.ruhe_jetzt()
        pfad = self.pfad
        if pfad is None:
            self._leer_zeigen()
            return
        text = self.editor.markdown()
        fest = self.ablage.ist_fest(pfad)
        # die nächste sichtbare Notiz danach zeigen
        z = self.zeilen.get(pfad)
        sichtbar = [self.liste.get_row_at_index(i) for i in range(len(self.zeilen))]
        sichtbar = [x for x in sichtbar if x and self._passt(x)]
        i = sichtbar.index(z) if z in sichtbar else 0
        rest = [x.notiz.pfad for x in sichtbar[i + 1:i + 2] + sichtbar[max(0, i - 1):i]]
        # Bilder bleiben, solange man das Löschen noch zurücknehmen kann
        if not self._versuchen(lambda: Gio.File.new_for_path(pfad).trash(None)):
            return
        self.ablage.anheften(pfad, False)
        self.ablage.notizen.pop(pfad, None)
        self._leer_zeigen()
        self.ordner_auffrischen()
        self.liste_auffrischen()
        if rest:
            self.oeffnen(rest[0])

        def zurueck():
            def tun():
                ziel = pfad if not os.path.exists(pfad) else self.ablage.neuer_pfad(self.ablage.ordner_von(pfad), md.kurz(text)[0])
                os.makedirs(os.path.dirname(ziel), exist_ok=True)
                self.ablage.schreiben(ziel, text)
                self.ablage.anheften(ziel, fest)
                self.ordner_auffrischen()
                self.liste_auffrischen()
                self.oeffnen(ziel)
            self._versuchen(tun)

        def endgueltig():
            self.ablage.aufraeumen(os.path.dirname(pfad), self.ablage.anhaenge(text))
        self.melden(_("Notiz liegt im Papierkorb."), _("Widerrufen"), zurueck, endgueltig)

    def zeigen(self):
        self.editor.ruhe_jetzt()
        self._zeigen(self.pfad or self._ordner_pfad())

    def _zeigen(self, pfad):
        try:
            Gio.DBusProxy.new_for_bus_sync(
                Gio.BusType.SESSION, Gio.DBusProxyFlags.NONE, None, "org.freedesktop.FileManager1",
                "/org/freedesktop/FileManager1", "org.freedesktop.FileManager1", None
            ).call("ShowItems", GLib.Variant("(ass)", ([Gio.File.new_for_path(pfad).get_uri()], "")),
                   Gio.DBusCallFlags.NONE, 5000, None, None)
        except GLib.Error:
            self._starten(["xdg-open", os.path.dirname(pfad)])

    @staticmethod
    def _starten(befehl):
        try:
            subprocess.Popen(befehl, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
        except OSError:
            pass

    def _pdf_schreiben(self, ziel):
        druck.pdf(self.editor.absaetze(), self.editor.ordner, ziel)

    def teilen(self, wie):
        """Als PDF, das kann jeder öffnen und die Bilder sind drin"""
        if not shutil.which("boskoop-teilen"):
            self.melden(_("Teilen geht nur mit boskoop."))
            return

        def tun():
            d = os.path.join(GLib.get_user_cache_dir(), "boskoop", "notizen")
            shutil.rmtree(d, ignore_errors=True)
            os.makedirs(d, mode=0o700, exist_ok=True)
            ziel = os.path.join(tempfile.mkdtemp(dir=d), ab.dateiname(self.editor.titel()) + ".pdf")
            self._pdf_schreiben(ziel)
            self._starten(["boskoop-teilen", wie, ziel])
        self._versuchen(tun)

    def pdf(self):
        d = Gtk.FileChooserNative.new(_("Als PDF sichern"), self, Gtk.FileChooserAction.SAVE, _("Sichern"), _("Abbrechen"))
        d.set_do_overwrite_confirmation(True)
        d.set_current_name(ab.dateiname(self.editor.titel()) + ".pdf")
        if d.run() == Gtk.ResponseType.ACCEPT:
            self._versuchen(lambda: self._pdf_schreiben(d.get_filename()))
        d.destroy()

    def drucken(self):
        self._versuchen(lambda: druck.drucken(self, self.editor.absaetze(), self.editor.ordner, self.editor.titel()))

    # ================================================================ Bilder, Dateien, Links
    def anhaengen(self):
        d = Gtk.FileChooserNative.new(_("Bild oder Datei anhängen"), self, Gtk.FileChooserAction.OPEN,
                                      _("Anhängen"), _("Abbrechen"))
        d.set_select_multiple(True)
        bild = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES)
        if bild:
            d.set_current_folder(bild)
        pfade = d.get_filenames() if d.run() == Gtk.ResponseType.ACCEPT else []
        d.destroy()
        self.dateien_anhaengen(pfade)

    def dateien_anhaengen(self, pfade):
        if not self.offen:
            self.neu()
        rel = os.path.relpath(self.editor.ordner, self.ablage.wurzel)
        for p in pfade:
            def tun(p=p):
                v = self.ablage.anhang_kopieren(p, "" if rel == "." else rel)
                self.neue_anhaenge = getattr(self, "neue_anhaenge", []) + [v]
                self.editor.anhang_einfuegen(v, "" if v.lower().endswith(".png") else os.path.basename(p))
            self._versuchen(tun)
        self.editor.grab_focus()

    def _bilddaten(self, pb):
        rel = os.path.relpath(self.editor.ordner, self.ablage.wurzel)

        def tun():
            v = self.ablage.bild_sichern(pb, "" if rel == "." else rel)
            self.neue_anhaenge = getattr(self, "neue_anhaenge", []) + [v]
            self.editor.anhang_einfuegen(v)
        self._versuchen(tun)

    def link(self):
        url = self._fragen(_("Link hinzufügen"), _("Hinzufügen"), platzhalter="https://…")
        if url:
            if "://" not in url and not url.startswith("mailto:"):
                url = "mailto:" + url if "@" in url and "/" not in url else "https://" + url
            self.editor.link_setzen(url)

    def _adresse(self, url):
        if url.startswith(("https://", "http://", "mailto:", "tel:")):
            self._oeffnen(url)
            return
        # Anhang: nur Dateien, die wirklich im Ordner Anhänge dieser Notiz liegen
        p = os.path.realpath(os.path.join(self.editor.ordner, url))
        if os.path.basename(os.path.dirname(p)) in ab.ANHAENGE and self.ablage.drin(p) and os.path.isfile(p):
            self._oeffnen(Gio.File.new_for_path(p).get_uri())
        else:
            self.melden(_("Dieser Link führt nirgendwohin."))

    def _oeffnen(self, uri):
        ctx = self.get_display().get_app_launch_context()
        ctx.set_timestamp(Gtk.get_current_event_time())
        self._versuchen(lambda: Gio.AppInfo.launch_default_for_uri(uri, ctx))

    def _bild_oeffnen(self, feld):
        p = feld.pfad()
        if p and os.path.isfile(p):
            self._oeffnen(Gio.File.new_for_path(p).get_uri())

    def _bild_menue(self, _e, feld, ev):
        p = feld.pfad()
        da = bool(p and os.path.isfile(p))

        def kopieren():
            try:
                from gi.repository import GdkPixbuf
                self.get_clipboard(Gdk.SELECTION_CLIPBOARD).set_image(GdkPixbuf.Pixbuf.new_from_file(p))
            except GLib.Error:
                pass
        self._menue_zeigen(ev, [(_("Öffnen"), (lambda: self._bild_oeffnen(feld)) if da else None),
                                (_("Bild kopieren"), kopieren if da else None),
                                (_("In Spürnase zeigen"), (lambda: self._zeigen(p)) if da else None),
                                None, (_("Bild entfernen"), lambda: self.editor.bild_entfernen(feld))])

    def _kontextmenue(self, _e, menue):
        if isinstance(menue, Gtk.Menu):
            self._offenes_menue(menue, [None, (_("Checkliste"), lambda: self._art("haken")),
                                        (_("Link hinzufügen …"), self.link),
                                        (_("Bild oder Datei anhängen …"), self.anhaengen)])

    # ================================================================ Importieren
    def importieren(self):
        d = Gtk.FileChooserNative.new(_("Notizen importieren (Markdown oder Text)"), self, Gtk.FileChooserAction.OPEN,
                                      _("Importieren"), _("Abbrechen"))
        d.set_select_multiple(True)
        f = Gtk.FileFilter()
        f.set_name(_("Notizen (Markdown, Text)"))
        for e in ab.ENDUNGEN:
            f.add_pattern("*" + e)
        d.add_filter(f)
        pfade = d.get_filenames() if d.run() == Gtk.ResponseType.ACCEPT else []
        d.destroy()
        if pfade:
            self._uebernehmen(pfade)

    def _uebernehmen(self, pfade):
        ordner = "" if self.ordner == ALLE else self.ordner
        da = []
        for p in pfade:
            self._versuchen(lambda p=p: da.append(self.ablage.uebernehmen(p, ordner)))
        if da:
            self.ordner_auffrischen()
            self.liste_auffrischen()
            self.oeffnen(da[0])
            self.melden(anz(len(da), "%d Notiz übernommen.", "%d Notizen übernommen."))

    # ================================================================ Meldungen
    def _warnen(self, text):
        self.warnung.set_text(text)
        self.warnung.show()
        if not self.fehler:
            GLib.timeout_add_seconds(9, lambda: (self.fehler or self.warnung.hide()) and False)

    def melden(self, text, knopf=None, tun=None, danach=None):
        self._meldung_weg()
        self._meldung = (tun, danach)       # danach: wenn die Meldung verschwindet, ohne dass jemand klickt
        self.meldung_text.set_text(text)
        self.meldung_text.show()
        self.meldung_knopf.set_label(knopf or _("OK"))
        self.meldung_knopf.show()
        self.meldung.show()
        self._melde_uhr = GLib.timeout_add_seconds(8, self._meldung_ab)

    def _meldung_ab(self):
        self._melde_uhr = 0
        self._meldung_weg()
        return False

    def _meldung_weg(self):
        if self._melde_uhr:
            GLib.source_remove(self._melde_uhr)
            self._melde_uhr = 0
        self.meldung.hide()
        m, self._meldung = getattr(self, "_meldung", None), None
        if m and m[1]:
            m[1]()

    def _meldung_tun(self, *_a):
        m, self._meldung = self._meldung, None
        self._meldung_weg()
        if m and m[0]:
            m[0]()
