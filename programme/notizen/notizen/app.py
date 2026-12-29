"""Das Programm: ein Prozess, ein Fenster, Menüleiste wie am Mac."""
import os
import signal
import sys

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, Gio, GLib  # noqa: E402

from .text import _, NAME  # noqa: E402
from .ablage import Ablage, Einstellungen  # noqa: E402

CSS = b"""
.notizen .leiste { padding: 5px 8px; border-bottom: 1px solid alpha(@theme_fg_color, 0.10);
    background-color: @theme_bg_color; }
.notizen .leiste button { padding: 4px 8px; min-height: 0; min-width: 0; border-radius: 7px;
    background-image: none; background-color: transparent; border: 1px solid transparent; box-shadow: none; }
.notizen .leiste button:hover { background-color: alpha(@theme_fg_color, 0.08); }
.notizen .leiste button:checked { background-color: alpha(@theme_fg_color, 0.16); }
.notizen .leiste button.aa { font-weight: 600; }
.notizen .leiste entry { min-height: 24px; border-radius: 7px; }
.notizen .ordnerleiste { background-color: alpha(@theme_fg_color, 0.045); }
.notizen .ordnerleiste list, .notizen .notizliste list { background-color: transparent; }
.notizen .ordnerleiste row { border-radius: 7px; margin: 1px 8px; padding: 5px 8px; }
.notizen .ordnerleiste row:selected, .notizen .notizliste row:selected {
    background-color: alpha(@theme_selected_bg_color, 0.24); color: @theme_fg_color; }
.notizen .ordnerleiste row.ziel { background-color: @theme_selected_bg_color; color: @theme_selected_fg_color; }
.notizen .ordnerleiste .anzahl { font-size: 0.88em; opacity: 0.55; }
.notizen .notizliste { background-color: alpha(@theme_base_color, 0.6);
    border-left: 1px solid alpha(@theme_fg_color, 0.08); border-right: 1px solid alpha(@theme_fg_color, 0.10); }
.notizen .notizliste row { border-radius: 8px; margin: 1px 8px; padding: 7px 9px; }
.notizen .notizliste .titel { font-weight: 600; }
.notizen .notizliste .klein { font-size: 0.88em; opacity: 0.68; }
.notizen .notizliste .gruppe { font-size: 0.85em; font-weight: 700; opacity: 0.6; padding: 10px 17px 3px 17px; }
.notizen .unten { padding: 5px 8px; border-top: 1px solid alpha(@theme_fg_color, 0.08); }
.notizen .unten button { padding: 3px 8px; min-height: 0; border-radius: 7px; background-image: none;
    background-color: transparent; border: none; box-shadow: none; }
.notizen .unten button:hover { background-color: alpha(@theme_fg_color, 0.08); }
.notizen .datum { font-size: 0.85em; opacity: 0.5; padding-top: 8px; }
.notizen .schreiben, .notizen .schreiben text, .notizen .blatt { background-color: @theme_base_color; }
.notizen .leer { opacity: 0.6; }
.notizen .meldung { background-color: alpha(#241c1f, 0.92); color: white; border-radius: 99px; padding: 6px 8px 6px 16px; }
.notizen .meldung button { color: white; background-image: none; background-color: alpha(white, 0.16); border: none;
    box-shadow: none; border-radius: 99px; padding: 2px 12px; min-height: 0; text-shadow: none; }
.notizen .warnung { background-color: #b3372c; color: white; padding: 7px 14px; }
popover .formatwahl button { padding: 5px 12px; min-height: 0; border: none; box-shadow: none; background-image: none;
    background-color: transparent; border-radius: 7px; }
popover .formatwahl button:hover { background-color: alpha(@theme_fg_color, 0.08); }
popover .formatwahl button:checked { background-color: alpha(@theme_selected_bg_color, 0.26); color: @theme_fg_color; }
popover .formatwahl .gross { font-size: 1.4em; font-weight: 700; }
popover .formatwahl .mittel { font-size: 1.18em; font-weight: 700; }
popover .formatwahl .fett { font-weight: 700; }
popover .formatwahl .fest { font-family: monospace; }
"""

TASTEN = (
    ("win.neu", ["<Primary>n"]), ("win.ordner-neu", ["<Primary><Shift>n"]), ("win.schliessen", ["<Primary>w"]),
    ("win.drucken", ["<Primary>p"]), ("win.anhaengen", ["<Primary><Shift>a"]),
    ("win.widerrufen", ["<Primary>z"]), ("win.wiederholen", ["<Primary><Shift>z"]),
    ("win.ausschneiden", ["<Primary>x"]), ("win.kopieren", ["<Primary>c"]), ("win.einsetzen", ["<Primary>v"]),
    ("win.einsetzen-text", ["<Primary><Shift><Alt>v"]), ("win.alles", ["<Primary>a"]),
    ("win.suchen", ["<Primary>f", "<Primary><Alt>f"]), ("win.link", ["<Primary>k"]),
    ("win.art::titel", ["<Primary><Shift>t"]), ("win.art::kopf", ["<Primary><Shift>h"]),
    ("win.art::zwischen", ["<Primary><Shift>j"]), ("win.art::text", ["<Primary><Shift>b"]),
    ("win.art::code", ["<Primary><Shift>m"]), ("win.art::haken", ["<Primary><Shift>l"]),
    ("win.art::punkt", ["<Primary><Shift>7", "<Primary>slash"]), ("win.art::zahl", ["<Primary><Shift>9"]),
    ("win.erledigt", ["<Primary><Shift>u"]),
    ("win.stil::fett", ["<Primary>b"]), ("win.stil::kursiv", ["<Primary>i"]), ("win.stil::unter", ["<Primary>u"]),
    ("win.ordnerleiste", ["<Primary><Alt>s"]),
    ("app.beenden", ["<Primary>q"]), ("app.ausblenden", ["<Primary>h"]), ("app.minimieren", ["<Primary>m"]),
)


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.boskoop.Notizen", flags=Gio.ApplicationFlags.HANDLES_OPEN)
        GLib.set_application_name(NAME)
        GLib.set_prgname("boskoop-notizen")
        self.einst = Einstellungen()
        self.ablage = Ablage(self.einst)
        self.fenster = None
        self.gleich_neu = False

    def do_startup(self):
        Gtk.Application.do_startup(self)
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        Gtk.Window.set_default_icon_name("boskoop-notizen")
        for aktion, tasten in TASTEN:
            self.set_accels_for_action(aktion, tasten)
        for name, fn in (("beenden", self._beenden), ("ueber", self._ueber),
                         ("neue-notiz", self._neue_notiz),
                         ("ausblenden", lambda: self.fenster and self.fenster.iconify()),
                         ("minimieren", lambda: self.fenster and self.fenster.iconify()),
                         ("zoomen", self._zoomen)):
            a = Gio.SimpleAction.new(name, None)
            a.connect("activate", lambda _a, _p, f=fn: f())
            self.add_action(a)
        self.set_app_menu(self._app_menue())
        self.set_menubar(self._menue())
        for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):     # Abmelden: erst sichern
            GLib.unix_signal_add(GLib.PRIORITY_HIGH, s, lambda *_a: self._beenden() or False)

    def _beenden(self):
        if self.fenster:
            self.fenster.schliessen()
        else:
            self.quit()

    def _zoomen(self):
        w = self.fenster
        if w:
            w.unmaximize() if w.is_maximized() else w.maximize()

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
        m.append_section(None, self._abschnitt((_("%s ausblenden") % NAME, "app.ausblenden")))
        m.append_section(None, self._abschnitt((_("%s beenden") % NAME, "app.beenden")))
        return m

    def teilen_menue(self):
        return self._abschnitt((_("Per Mail"), "win.teilen::mail"), (_("Mit der Brieftaube"), "win.teilen::brieftaube"),
                               (_("Aufs iPhone"), "win.teilen::iphone"), (_("Als PDF sichern …"), "win.pdf"))

    def _menue(self):
        ab = self._abschnitt

        def menue(*abschnitte):
            m = Gio.Menu()
            for a in abschnitte:
                m.append_section(None, a)
            return m
        leiste = Gio.Menu()
        leiste.append_submenu(_("Ablage"), menue(
            ab((_("Neue Notiz"), "win.neu"), (_("Neuer Ordner …"), "win.ordner-neu")),
            ab((_("Bild oder Datei anhängen …"), "win.anhaengen"), (_("Notizen importieren …"), "win.importieren")),
            ab((_("Notiz anheften"), "win.anheften"), (_("In Spürnase zeigen"), "win.zeigen"),
               (_("Teilen"), self.teilen_menue())),
            ab((_("Notiz löschen"), "win.loeschen")),
            ab((_("Schließen"), "win.schliessen"), (_("Drucken …"), "win.drucken"))))
        leiste.append_submenu(_("Bearbeiten"), menue(
            ab((_("Widerrufen"), "win.widerrufen"), (_("Wiederholen"), "win.wiederholen")),
            ab((_("Ausschneiden"), "win.ausschneiden"), (_("Kopieren"), "win.kopieren"), (_("Einsetzen"), "win.einsetzen"),
               (_("Ohne Formatierung einsetzen"), "win.einsetzen-text"), (_("Alles auswählen"), "win.alles")),
            ab((_("Link hinzufügen …"), "win.link")),
            ab((_("In allen Notizen suchen"), "win.suchen"))))
        leiste.append_submenu(_("Format"), menue(
            ab((_("Titel"), "win.art::titel"), (_("Überschrift"), "win.art::kopf"),
               (_("Zwischenüberschrift"), "win.art::zwischen"), (_("Text"), "win.art::text"),
               (_("Feste Zeichenbreite"), "win.art::code"), (_("Zitat"), "win.art::zitat")),
            ab((_("Checkliste"), "win.art::haken"), (_("Als erledigt markieren"), "win.erledigt"),
               (_("Punkteliste"), "win.art::punkt"), (_("Nummerierte Liste"), "win.art::zahl")),
            ab((_("Fett"), "win.stil::fett"), (_("Kursiv"), "win.stil::kursiv"),
               (_("Unterstrichen"), "win.stil::unter"), (_("Durchgestrichen"), "win.stil::durch")),
            ab((_("Weiter einrücken"), "win.einruecken"), (_("Weniger einrücken"), "win.ausruecken"))))
        leiste.append_submenu(_("Darstellung"), menue(ab((_("Ordner zeigen"), "win.ordnerleiste"))))
        leiste.append_submenu(_("Fenster"), menue(ab((_("Im Dock ablegen"), "app.minimieren"), (_("Zoomen"), "app.zoomen"))))
        return leiste

    def _zeigen(self):
        if not self.fenster:
            from .fenster import Fenster
            self.fenster = Fenster(self)
        self.fenster.present()
        return self.fenster

    def do_activate(self):
        f = self._zeigen()
        if self.gleich_neu:
            self.gleich_neu = False
            f.neu()

    def _neue_notiz(self):
        self._zeigen().neu()

    def do_open(self, dateien, _n, _hinweis):
        pfade = [d.get_path() for d in dateien if d.get_path()]
        self._zeigen().von_aussen(pfade)

    def _ueber(self):
        d = Gtk.AboutDialog(transient_for=self.fenster, modal=True)
        d.set_program_name(NAME)
        d.set_logo_icon_name("boskoop-notizen")
        d.set_comments(_("Notizen mit Ordnern, Bildern und Checklisten. Teil von boskoop."))
        d.set_website("https://github.com/miccitant/boskoop")
        d.set_license_type(Gtk.License.GPL_3_0)
        d.run()
        d.destroy()


def main():
    argv = list(sys.argv)
    app = App()
    if "--neu" in argv:
        argv.remove("--neu")
        app.register(None)
        if app.get_is_remote():
            app.activate_action("neue-notiz", None)
            return app.run([argv[0]])       # meldet sich sauber ab
        app.gleich_neu = True
    return app.run([argv[0]] + [os.path.abspath(p) for p in argv[1:] if not p.startswith("-")])
