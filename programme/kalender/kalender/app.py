"""Das Programm: ein Prozess, ein Fenster, Menüleiste wie am Mac; die Befehlszeile bedient auch Widgets und Erinnerungen."""
import datetime as dt
import os
import re
import signal
import sys

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

from .einst import Einstellungen  # noqa: E402
from .text import C_, NAME, _  # noqa: E402

VERSION = "1.0"
CSS = b"""
@define-color placeholder_text_color mix(@theme_text_color, @theme_base_color, 0.55);
@define-color kalender_link mix(@theme_selected_bg_color, @theme_fg_color, 0.35);
.kalender .leiste { padding: 5px 8px; border-bottom: 1px solid alpha(@theme_fg_color, 0.10); background-color: @theme_bg_color; }
.kalender .leiste button { padding: 4px 8px; min-height: 0; min-width: 0; border-radius: 7px;
    background-image: none; background-color: transparent; border: 1px solid transparent; box-shadow: none; }
.kalender .leiste button:hover { background-color: alpha(@theme_fg_color, 0.08); }
.kalender .leiste .monatstitel { font-size: 1.32em; }
.kalender .leiste entry { min-height: 24px; border-radius: 7px; }
.kalender .ansichten { background-color: alpha(@theme_fg_color, 0.07); border-radius: 8px; padding: 2px; }
.kalender .ansichten button { padding: 2px 11px; border-radius: 6px; }
.kalender .ansichten button:checked { background-color: @theme_base_color; color: @theme_text_color; font-weight: 600;
    box-shadow: 0 1px 2px alpha(black, 0.18); }
.kalender .blaettern button { padding: 4px 6px; }
.kalender .seite { background-color: alpha(@theme_fg_color, 0.045); border-right: 1px solid alpha(@theme_fg_color, 0.10); }
.kalender .minis { padding: 8px 12px 6px 12px; }
.kalender .kalenderliste { padding: 2px 8px 8px 8px; }
.kalender .kontokopf, .kalender .kontokopf-fest { padding: 2px 6px; margin-top: 9px; min-height: 0; font-size: 0.85em; font-weight: 700; color: alpha(@theme_fg_color, 0.62);
    background-image: none; background-color: transparent; border: none; box-shadow: none; }
.kalender .kontokopf image { opacity: 0; }
.kalender .kontokopf:hover image { opacity: 1; }
.kalender .kalenderzeile { border-radius: 6px; }
.kalender .kalenderzeile:hover { background-color: alpha(@theme_fg_color, 0.07); }
.kalender .anmelden { background-image: none; background-color: alpha(#ff9500, 0.18); border: none; box-shadow: none; border-radius: 8px; padding: 6px 9px; }
.kalender .unten { padding: 5px 6px; border-top: 1px solid alpha(@theme_fg_color, 0.08); }
.kalender button.flach, popover.kalender button.flach { padding: 3px 8px; min-height: 0; min-width: 0; border-radius: 7px; background-image: none;
    background-color: transparent; border: none; box-shadow: none; }
.kalender button.flach:hover, popover.kalender button.flach:hover { background-color: alpha(@theme_fg_color, 0.08); }
.kalender button.kreis { padding: 0; min-height: 0; min-width: 0; border: none; background: none; box-shadow: none; border-radius: 99px; }
.kalender button.link { padding: 0; min-height: 0; border: none; background: none; box-shadow: none; color: @kalender_link; font-size: 0.9em; }
.kalender label link { color: @kalender_link; }
.kalender entry placeholder, .kalender entry { caret-color: @theme_text_color; }
.kalender button.link:hover { text-decoration: underline; }
.kalender button.klein-knopf { padding: 2px 10px; min-height: 0; border-radius: 99px; font-size: 0.9em; }
.kalender .klein { font-size: 0.88em; opacity: 0.68; }
.kalender .leise { opacity: 0.55; }
.kalender .rot { color: #ff453a; opacity: 1; }
.kalender .gruen { color: #34c759; }
.kalender .gelb { color: #ff9500; }
.kalender .gross { font-size: 1.18em; font-weight: 700; }
.kalender .leer { opacity: 0.55; font-size: 1.1em; }
.kalender .agenda { padding: 6px 22px 24px 22px; background-color: @theme_base_color; }
.kalender .agenda list { background-color: transparent; }
.kalender .agenda row, .kalender .karte row { border-radius: 8px; padding: 7px 9px; margin: 1px 0; }
.kalender row.termin .titel { font-weight: 600; }
.kalender row.termin .uhr { font-weight: 500; }
.kalender row.vorbei { opacity: 0.55; }
.kalender .agenda row:hover, .kalender .karte row:hover { background-color: alpha(@theme_fg_color, 0.05); }
.kalender .agenda row:selected { background-color: alpha(@theme_selected_bg_color, 0.22); color: @theme_fg_color; }
.kalender .monatskopf { font-size: 1.5em; font-weight: 700; padding: 18px 9px 2px 9px; }
.kalender .tageskopf { padding: 13px 9px 4px 9px; border-bottom: 1px solid alpha(@theme_fg_color, 0.09); }
.kalender .tageskopf .heute { font-weight: 700; color: #ff453a; }
.kalender .tageskopf .vor { font-weight: 700; }
.kalender .gruppe { font-size: 1.12em; font-weight: 700; padding: 18px 9px 4px 9px; }
.kalender .neuzeile { padding: 12px 9px 4px 9px; }
.kalender .neuzeile entry { border-radius: 9px; min-height: 32px; }
.kalender .karte { padding: 14px; }
.kalender .kartenfuss { padding-top: 6px; }
.kalender .kartenfuss button { border-radius: 8px; }
.kalender button.breit { border-radius: 8px; padding: 6px; }
.kalender entry.titelfeld { font-size: 1.22em; font-weight: 600; border: none; box-shadow: none; background: none; padding: 2px 2px; min-height: 30px; }
.kalender entry.still { border: 1px solid transparent; box-shadow: none; background-color: alpha(@theme_fg_color, 0.055); border-radius: 7px; min-height: 28px; }
.kalender entry.still:focus { border-color: alpha(@theme_selected_bg_color, 0.7); }
.kalender .feld, .kalender .wahl { border: 1px solid transparent; background-image: none; box-shadow: none; background-color: alpha(@theme_fg_color, 0.055);
    border-radius: 7px; padding: 3px 9px; min-height: 22px; min-width: 0; }
.kalender .feld:hover, .kalender .wahl:hover { background-color: alpha(@theme_fg_color, 0.10); }
.kalender .notizfeld { background-color: alpha(@theme_fg_color, 0.055); border-radius: 7px; }
.kalender .notizfeld textview, .kalender .notizfeld textview text { background-color: transparent; }
.kalender .beschriftung { opacity: 0.6; font-size: 0.93em; min-width: 82px; }
.kalender .wochentag { padding: 2px 0; min-width: 33px; min-height: 22px; border-radius: 7px; }
.kalender .ansichtsknopf { padding: 2px 10px; min-height: 22px; border-radius: 7px; }
.kalender .zeiten row { padding: 4px 9px; }
.kalender .meldung { background-color: alpha(#241c1f, 0.93); color: white; border-radius: 99px; padding: 6px 8px 6px 16px; }
.kalender .meldung button { color: white; background-image: none; background-color: alpha(white, 0.16); border: none;
    box-shadow: none; border-radius: 99px; padding: 2px 12px; min-height: 0; text-shadow: none; }
.kalender .empfang { background-color: @theme_bg_color; border: 1px solid alpha(@theme_fg_color, 0.14); border-radius: 13px; padding: 14px;
    box-shadow: 0 5px 18px alpha(black, 0.25); }
.kalender .einstleiste { background-color: alpha(@theme_fg_color, 0.045); border-right: 1px solid alpha(@theme_fg_color, 0.10); padding: 10px 8px; }
.kalender .einstleiste row { padding: 6px 8px; border-radius: 7px; margin: 1px 0; }
.kalender .problem { background-color: alpha(#ff9500, 0.13); }
.kalender .kachel.gewaehlt { border-color: @theme_selected_bg_color; background-color: alpha(@theme_selected_bg_color, 0.10); }
.kalender .einstseite { padding: 6px 20px 20px 20px; }
.kalender .einstgruppe { background-color: alpha(@theme_fg_color, 0.045); border-radius: 10px; }
.kalender .einstzeile { padding: 8px 12px; min-height: 30px; }
.kalender .einstzeile + .einstzeile { border-top: 1px solid alpha(@theme_fg_color, 0.07); }
.kalender .einstkopf { font-weight: 700; padding: 16px 4px 5px 4px; }
.kalender .schrittzahl { min-width: 20px; min-height: 20px; border-radius: 99px; font-weight: 700; font-size: 0.85em; background-color: alpha(@theme_fg_color, 0.11); }
.kalender .kachel { border-radius: 12px; padding: 12px; background-image: none; background-color: alpha(@theme_fg_color, 0.055); border: 1px solid transparent; box-shadow: none; }
.kalender .kachel:hover { background-color: alpha(@theme_fg_color, 0.10); }
"""

TASTEN = (
    ("win.neu", ["<Primary>n"], _("Neuer Termin")), ("win.neue-aufgabe", ["<Primary><Shift>n"], _("Neue Aufgabe")),
    ("win.neuer-kalender", ["<Primary><Alt>n"], _("Neuer Kalender")),
    ("win.heute", ["<Primary>t"], _("Heute")), ("win.gehe-zu", ["<Primary><Shift>t"], _("Gehe zu Datum")),
    ("win.zurueck", ["<Primary>Left"], C_("blättern", "Zurück")), ("win.vor", ["<Primary>Right"], C_("blättern", "Weiter")),
    ("win.ansicht::tag", ["<Primary>1"], C_("Ansicht", "Tag")), ("win.ansicht::woche", ["<Primary>2"], _("Woche")),
    ("win.ansicht::monat", ["<Primary>3"], _("Monat")), ("win.ansicht::jahr", ["<Primary>4"], C_("Ansicht", "Jahr")),
    ("win.ansicht::liste", ["<Primary>5"], _("Liste")), ("win.ansicht::aufgaben", ["<Primary>6"], _("Aufgaben")),
    ("win.ansicht::tage", ["<Primary>7"], _("Mehrere Tage")),
    ("win.suchen", ["<Primary>f"], _("Suchen")), ("win.abgleichen", ["<Primary>r"], _("Jetzt abgleichen")),
    ("win.bearbeiten", ["<Primary>e"], _("Termin bearbeiten")), ("win.duplizieren", ["<Primary>d"], _("Duplizieren")),
    ("win.widerrufen", ["<Primary>z"], _("Widerrufen")), ("win.wiederholen", ["<Primary><Shift>z"], _("Wiederholen")),
    ("win.ausschneiden", ["<Primary>x"], _("Ausschneiden")), ("win.kopieren", ["<Primary>c"], _("Kopieren")),
    ("win.einsetzen", ["<Primary>v"], _("Einsetzen")), ("win.alles", ["<Primary>a"], _("Alles auswählen")),
    ("win.groesser", ["<Primary>plus", "<Primary>equal", "<Primary>KP_Add"], _("Größer")),
    ("win.kleiner", ["<Primary>minus", "<Primary>KP_Subtract"], _("Kleiner")),
    ("win.seitenleiste", ["<Primary><Alt>s"], _("Seitenleiste")), ("win.drucken", ["<Primary>p"], _("Drucken")),
    ("win.importieren", ["<Primary>o"], _("Kalenderdatei öffnen")), ("win.einstellungen", ["<Primary>comma"], _("Einstellungen")),
    ("win.schliessen", ["<Primary>w"], _("Fenster schließen")),
    ("app.beenden", ["<Primary>q"], None), ("app.ausblenden", ["<Primary>h"], None), ("app.minimieren", ["<Primary>m"], None),
)


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.boskoop.Kalender", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        GLib.set_application_name(NAME)
        GLib.set_prgname("boskoop-kalender")
        self.fenster = self.daten = None
        self.auftraege = []             # was nach dem Laden zu tun ist

    def do_startup(self):
        Gtk.Application.do_startup(self)
        from .daten import Daten
        from .feiertage import Feiertage
        self.einst = Einstellungen()
        self.feiertage = Feiertage(self.einst, lambda: self.fenster and self.fenster.feiertage_neu())
        self.daten = Daten(self.einst)
        self.daten.feiertage = self.feiertage
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        Gtk.Window.set_default_icon_name("boskoop-kalender")
        for aktion, tasten, _n in TASTEN:
            self.set_accels_for_action(aktion, tasten)
        for name, fn in (("beenden", self.beenden), ("ueber", self._ueber), ("ausblenden", lambda: self.fenster and self.fenster.iconify()),
                         ("minimieren", lambda: self.fenster and self.fenster.iconify()), ("zoomen", self._zoomen),
                         ("neuer-termin", lambda: self._tun("schnell", "")), ("heute", lambda: self._tun("tag", dt.date.today()))):
            a = Gio.SimpleAction.new(name, None)
            a.connect("activate", lambda _a, _p, f=fn: f())
            self.add_action(a)
        self.set_app_menu(self._app_menue())
        self.set_menubar(self._menue())
        for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            GLib.unix_signal_add(GLib.PRIORITY_HIGH, s, lambda *_a: self.beenden() or False)
        self.daten.start()
        GLib.timeout_add_seconds(3, self._dienst)

    def _dienst(self):
        """Der Hintergrunddienst läuft ab der Anmeldung nur, wenn es etwas zu erinnern gibt; ab jetzt schon"""
        hier = os.path.join(os.path.dirname(os.path.realpath(sys.argv[0])), "boskoop-kalender-dienst")
        if not os.environ.get("BOSKOOP_KALENDER_OHNE_DIENST"):
            try:
                Gio.Subprocess.new([hier if os.path.exists(hier) else "boskoop-kalender-dienst"], Gio.SubprocessFlags.STDERR_SILENCE)
            except GLib.Error:
                pass
        return False

    # ================================================================ Befehlszeile
    def do_command_line(self, cl):
        a = cl.get_arguments()[1:]
        i, etwas = 0, False
        while i < len(a):
            w, mehr = a[i], a[i + 1] if i + 1 < len(a) else None
            i += 1
            if w == "--erledigt" and mehr:
                self._erledigt(mehr)
                return 0
            if w in ("--tag", "--neu") and mehr and zeit(mehr) is not None:
                self._tun("tag" if w == "--tag" else "neu", zeit(mehr))
                i += 1
            elif w == "--neu":
                self._tun("schnell", "")
            elif w == "--schnell":
                self._tun("schnell", mehr or "")
                i += 1
            elif w == "--termin" and mehr:
                self._tun("termin", mehr)
                i += 1
            elif w in ("--konto", "--einstellungen"):
                self._tun(w[2:], None)
            elif re.match(r"webcals?://", w):
                self._tun("abo", w)
            elif not w.startswith("-"):
                f = cl.create_file_for_arg(w)
                if f.get_path():
                    self._tun("datei", f.get_path())
            else:
                continue
            etwas = True
        if not etwas:
            self.do_activate()
        return 0

    def do_activate(self):
        if self.fenster is None:
            from .fenster import Fenster
            self.fenster = Fenster(self)
        self.fenster.present_with_time(Gdk.CURRENT_TIME)

    def _tun(self, art, wert):
        self.do_activate()
        self.auftraege.append((art, wert))
        if self.daten.registry:
            self.bereit(self.fenster)

    def bereit(self, f):
        """Der Dienst antwortet: jetzt die Aufträge der Befehlszeile"""
        auf, self.auftraege = self.auftraege, []

        def los():
            for art, w in auf:
                if art == "tag":
                    f.zeigen(w if not isinstance(w, dt.datetime) else w.date(), f.art if f.art in ("tag", "tage", "woche", "monat") else "tag")
                elif art == "neu":
                    f.neu_bei(w, None, f, None)
                elif art == "schnell":
                    f.schnell(w)
                elif art == "termin":
                    self._termin(f, w)
                elif art == "datei":
                    f.datei_oeffnen(w)
                elif art == "abo":
                    f.konto_neu(("abo", w))
                elif art == "konto":
                    f.konto_neu()
                elif art == "einstellungen":
                    f.einstellungen()
            return False
        if auf:
            GLib.timeout_add(120, los)

    def _termin(self, f, kennung):
        """Kennung aus der Widget-Datei oder einer Erinnerung: Kalender|uid|Vorkommen"""
        self.daten.finden(kennung, lambda t, _f: f.gefunden(t) if t else f.melden(_("Diesen Termin gibt es nicht mehr.")))

    def _erledigt(self, kennung):
        """Aus dem Widget abhaken, ohne ein Fenster zu öffnen"""
        self.hold()
        uid = kennung.split("|")

        def fertig(*_a):
            GLib.timeout_add(300, lambda: self.release() or False)

        def suchen(n=[0]):      # noqa: B006 - Zähler
            n[0] += 1
            t = next((t for li in self.daten.liste_aufgaben.values() for t in li if t.id == kennung or t.id.split("|")[:2] == uid[:2]), None)
            if t:
                self.daten.abhaken(t, not t.erledigt, fertig)
                return False
            if n[0] > 100:
                self.release()
                return False
            return True
        GLib.timeout_add(80, suchen)

    # ================================================================ Ende
    def fenster_zu(self, f):
        """Der rote Knopf schließt das Fenster und damit das Programm: die Erinnerungen macht der Dienst"""
        f.destroy()
        self.fenster = None
        self.quit()

    def beenden(self):
        if self.fenster:
            self.fenster.schliessen()
        else:
            self.quit()

    def do_shutdown(self):
        if self.daten:
            self.daten.ende()
        Gtk.Application.do_shutdown(self)

    def _zoomen(self):
        w = self.fenster
        if w:
            w.unmaximize() if w.is_maximized() else w.maximize()

    # ================================================================ Menüs
    def _abschnitt(self, *eintraege):
        m = Gio.Menu()
        for text, ziel in eintraege:
            if isinstance(ziel, Gio.Menu):
                m.append_submenu(text, ziel)
                continue
            item = Gio.MenuItem.new(text, ziel)
            tasten = self.get_accels_for_action(ziel)
            if tasten:          # die Leiste oben liest das Kürzel nur aus dem Menü selbst
                item.set_attribute_value("accel", GLib.Variant("s", tasten[0]))
            m.append_item(item)
        return m

    def _app_menue(self):
        m = Gio.Menu()
        m.append_section(None, self._abschnitt((_("Über %s") % NAME, "app.ueber")))
        m.append_section(None, self._abschnitt((_("Einstellungen …"), "win.einstellungen"), (_("Konto hinzufügen …"), "win.konto")))
        m.append_section(None, self._abschnitt((_("%s ausblenden") % NAME, "app.ausblenden")))
        m.append_section(None, self._abschnitt((_("%s beenden") % NAME, "app.beenden")))
        return m

    def _menue(self):
        def menue(*abschnitte):
            m = Gio.Menu()
            for a in abschnitte:
                m.append_section(None, self._abschnitt(*a))
            return m
        leiste = Gio.Menu()
        leiste.append_submenu(_("Ablage"), menue(
            ((_("Neuer Termin …"), "win.neu"), (_("Neue Aufgabe …"), "win.neue-aufgabe")),
            ((_("Neuer Kalender …"), "win.neuer-kalender"), (_("Kalender abonnieren …"), "win.abo")),
            ((_("Kalenderdatei öffnen …"), "win.importieren"), (_("Kalender sichern …"), "win.exportieren")),
            ((_("Drucken …"), "win.drucken"), (_("Fenster schließen"), "win.schliessen"))))
        leiste.append_submenu(_("Bearbeiten"), menue(
            ((_("Widerrufen"), "win.widerrufen"), (_("Wiederholen"), "win.wiederholen")),
            ((_("Ausschneiden"), "win.ausschneiden"), (_("Kopieren"), "win.kopieren"), (_("Einsetzen"), "win.einsetzen"),
             (_("Alles auswählen"), "win.alles")),
            ((_("Termin bearbeiten …"), "win.bearbeiten"), (_("Duplizieren"), "win.duplizieren"), (_("Löschen"), "win.loeschen")),
            ((_("Suchen"), "win.suchen"),)))
        leiste.append_submenu(_("Darstellung"), menue(
            ((C_("Ansicht", "Tag"), "win.ansicht::tag"), (_("Mehrere Tage"), "win.ansicht::tage"), (_("Woche"), "win.ansicht::woche"), (_("Monat"), "win.ansicht::monat"),
             (C_("Ansicht", "Jahr"), "win.ansicht::jahr"), (_("Liste"), "win.ansicht::liste"), (_("Aufgaben"), "win.ansicht::aufgaben")),
            ((_("Heute"), "win.heute"), (_("Gehe zu Datum …"), "win.gehe-zu"), (C_("blättern", "Zurück"), "win.zurueck"), (C_("blättern", "Weiter"), "win.vor")),
            ((_("Größer"), "win.groesser"), (_("Kleiner"), "win.kleiner")),
            ((_("Seitenleiste ein- oder ausblenden"), "win.seitenleiste"), (_("Jetzt abgleichen"), "win.abgleichen"))))
        leiste.append_submenu(_("Fenster"), menue(((_("Im Dock ablegen"), "app.minimieren"), (_("Zoomen"), "app.zoomen"))))
        leiste.append_submenu(_("Hilfe"), menue(((C_("Fenster", "Tastenkürzel"), "win.tasten"),)))
        return leiste

    def _ueber(self):
        d = Gtk.AboutDialog(program_name=NAME, logo_icon_name="boskoop-kalender", version=VERSION, transient_for=self.fenster, modal=True,
                            comments=_("Alle Termine an einem Ort: iCloud, Google, Microsoft, Nextcloud und mehr. Teil von boskoop."),
                            website="https://github.com/miccitant/boskoop", license_type=Gtk.License.GPL_3_0)
        d.connect("response", lambda w, _r: w.destroy())
        d.present()


def tasten_fenster(h):
    """Alle Kürzel auf einen Blick"""
    w = Gtk.Window(title=C_("Fenster", "Tastenkürzel"), transient_for=h, modal=True, resizable=False, window_position=Gtk.WindowPosition.CENTER_ON_PARENT)
    w.get_style_context().add_class("kalender")
    g = Gtk.Grid(column_spacing=12, row_spacing=5, margin=20)
    zeichen = (("<Primary>", "⌘"), ("<Shift>", "⇧"), ("<Alt>", "⌥"), ("comma", ","), ("plus", "+"), ("minus", "−"), ("Left", "←"), ("Right", "→"))
    liste = [(t[0], n) for _a, t, n in TASTEN if n] + [
        ("⌫", _("Gewählte Termine löschen")), ("⇥", _("Nächster Termin")), ("⌥↑ ⌥↓", _("Termin früher oder später")),
        ("⌥← ⌥→", _("Termin einen Tag rücken")), ("⏎", _("Termin anzeigen")), (_("⌥ beim Ziehen"), _("Kopie statt verschieben"))]
    halb = (len(liste) + 1) // 2
    from .liste import etikett
    for i, (t, n) in enumerate(liste):
        for a, b in zeichen:
            t = t.replace(a, b)
        t = t.upper() if len(t) < 5 else t
        g.attach(etikett(t, "titel", x=1.0), i // halb * 2, i % halb, 1, 1)
        g.attach(etikett(n), i // halb * 2 + 1, i % halb, 1, 1)
    w.add(g)
    w.connect("key-press-event", lambda _w, ev: ev.keyval == Gdk.KEY_Escape and (w.destroy() or True))
    w.show_all()


def zeit(text):
    """JJJJ-MM-TT oder JJJJ-MM-TTTHH:MM"""
    from .ical import ortszone
    try:
        if text in ("heute", "today"):
            return dt.date.today()
        if len(text) == 10:
            return dt.date.fromisoformat(text)
        d = dt.datetime.fromisoformat(text)
        return d.astimezone(ortszone()) if d.tzinfo else d.replace(tzinfo=ortszone())
    except ValueError:
        return None


def main():
    if "--version" in sys.argv:
        print("boskoop-kalender", VERSION)
        return 0
    os.environ.setdefault("GTK_OVERLAY_SCROLLING", "1")
    return App().run(sys.argv)
