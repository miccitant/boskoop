"""Das Programm: ein Prozess, ein Fenster, Menüleiste wie am Mac."""
import json
import os
import signal
import sys

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

from . import dienst  # noqa: E402
from .text import _, DEUTSCH, NAME  # noqa: E402

CSS = b"""
@define-color placeholder_text_color mix(@theme_fg_color, @theme_base_color, 0.48);   /* das Thema nimmt dafuer Orange */
@define-color post_blau #0b74ee;      /* eigene Blasen immer blau, auch bei grauer Akzentfarbe: weisse Schrift bleibt lesbar */
.nachrichten .links { background-color: alpha(@theme_fg_color, 0.045); border-right: 1px solid alpha(@theme_fg_color, 0.10); }
.nachrichten .oben { padding: 8px 10px; }
.nachrichten .oben entry { min-height: 26px; border-radius: 8px; }
.nachrichten .oben button { padding: 4px 8px; min-height: 0; min-width: 0; border-radius: 7px; background-image: none;
    background-color: transparent; border: 1px solid transparent; box-shadow: none; }
.nachrichten .oben button:hover { background-color: alpha(@theme_fg_color, 0.08); }
.nachrichten .links list { background-color: transparent; }
.nachrichten .links row { border-radius: 9px; margin: 1px 8px; padding: 8px 8px 8px 4px; }
.nachrichten .links row:selected, .nachrichten .treffer row:selected { background-color: @theme_selected_bg_color;
    color: @theme_selected_fg_color; }
.nachrichten .links row:selected label, .nachrichten .treffer row:selected label, .nachrichten .rund.gewaehlt label {
    color: @theme_selected_fg_color; }
.nachrichten .links .name { font-weight: 600; }
.nachrichten .klein { font-size: 0.9em; opacity: 0.68; }
.nachrichten row:selected .klein, .nachrichten row:selected .blass { opacity: 0.9; }
.nachrichten .angeheftet { padding: 4px 8px 8px 8px; }
.nachrichten .rund { background-image: none; background-color: transparent; border: none; box-shadow: none; border-radius: 10px;
    padding: 8px 2px 6px 2px; font-size: 0.9em; }
.nachrichten .rund:hover { background-color: alpha(@theme_fg_color, 0.06); }
.nachrichten .rund.gewaehlt { background-color: @theme_selected_bg_color; color: @theme_selected_fg_color; }
.nachrichten .banner { padding: 8px 12px; border-top: 1px solid alpha(@theme_fg_color, 0.10); font-size: 0.92em; }
.nachrichten .banner button { padding: 3px 10px; min-height: 0; }
.nachrichten .rechts, .nachrichten .rechts viewport { background-color: @theme_base_color; }
.nachrichten .kopfzeile { padding: 8px 14px 7px 14px; border-bottom: 1px solid alpha(@theme_fg_color, 0.10); }
.nachrichten .kopfzeile entry { background: none; border: none; box-shadow: none; padding: 2px 0; }
.nachrichten .klein-titel { font-size: 0.9em; font-weight: 600; }
.nachrichten .verlauf { padding: 10px 16px 6px 16px; }
.nachrichten .zeit { font-size: 0.84em; opacity: 0.55; padding: 12px 0 8px 0; }
.nachrichten .wer { font-size: 0.84em; opacity: 0.6; padding: 2px 10px 2px 18px; }
.nachrichten .blase.ich label { color: white; }
.nachrichten .blase.ich label link { color: white; text-decoration-line: underline; }
.nachrichten .blase.ich label selection { background-color: alpha(white, 0.35); color: white; }
.nachrichten .blase.leer label { opacity: 0.65; font-style: italic; }
.nachrichten .blase.unterwegs { opacity: 0.62; }
.nachrichten .blase.gross label { font-size: 3em; }
.nachrichten .codeknopf { padding: 2px 10px; min-height: 0; border-radius: 99px; font-size: 0.9em; margin-left: 8px; }
.nachrichten .rot { color: #d03b2f; font-size: 0.9em; }
.nachrichten .melde { padding: 6px 20px; font-size: 0.92em; opacity: 0.75; }
.nachrichten .unten { padding: 8px 14px 12px 14px; }
.nachrichten .schreibfeld { border: 1px solid alpha(@theme_fg_color, 0.22); border-radius: 17px; padding: 3px 3px 3px 12px;
    min-height: 26px; }
.nachrichten .schreibfeld textview, .nachrichten .schreibfeld textview text { background-color: transparent; }
.nachrichten .schreibfeld button { padding: 2px 6px; min-height: 0; border-radius: 99px; }
.nachrichten .senden { padding: 0; min-width: 30px; min-height: 30px; border-radius: 99px; background-image: none; border: none;
    box-shadow: none; background-color: @post_blau; color: white; margin-bottom: 2px; }
.nachrichten .senden:disabled { background-color: alpha(@theme_fg_color, 0.14); color: alpha(@theme_fg_color, 0.45); }
.nachrichten .treffer { background-color: @theme_base_color; border: 1px solid alpha(@theme_fg_color, 0.16);
    border-radius: 9px; padding: 4px; }
.nachrichten .treffer row { padding: 5px 8px; border-radius: 6px; }
.nachrichten .blass { opacity: 0.66; }
.koppeln .titel { font-size: 1.5em; font-weight: 700; }
.koppeln .klein { font-size: 0.86em; }
.koppeln .code { font-size: 2.6em; font-weight: 600; }
.koppeln .schalter { font-weight: 600; }
.koppeln .geraete { border-radius: 10px; border: 1px solid alpha(@theme_fg_color, 0.12); }
.koppeln .geraete row { padding: 8px 12px; }
"""

TASTEN = (
    ("win.neu", ["<Primary>n"]), ("win.schliessen", ["<Primary>w"]), ("win.suchen", ["<Primary>f"]),
    ("win.loeschen", ["<Primary>BackSpace"]), ("win.naechste", ["<Primary>bracketright", "<Primary>Tab"]),
    ("win.vorige", ["<Primary>bracketleft", "<Primary><Shift>Tab"]),
    ("app.einstellungen", ["<Primary>comma"]), ("app.beenden", ["<Primary>q"]), ("app.ausblenden", ["<Primary>h"]),
    ("app.minimieren", ["<Primary>m"]),
)

# Darüber ruft BlueFerry das Programm, wenn jemand auf die Mitteilung einer neuen Nachricht klickt. Der Name ist der
# Platz für ein Fenster auf GTK-Basis; läuft keines, startet BlueFerry „blueferry-gtk“ (bei boskoop: dieses Programm).
RUF_NAME, RUF_PFAD = dienst.NAME + ".Client.Gtk", dienst.PFAD + "/Client"
RUF = """<node><interface name="io.weirdware.BlueFerry.Client"><method name="OpenMessage">
<arg name="handle" type="s" direction="in"/><arg name="token" type="s" direction="in"/></method></interface></node>"""


class Merker(dict):
    """Fenstergröße und letzte Unterhaltung in ~/.config/boskoop/nachrichten.json"""

    def __init__(self):
        super().__init__()
        self.ort = os.path.join(GLib.get_user_config_dir(), "boskoop", "nachrichten.json")
        try:
            with open(self.ort, encoding="utf-8") as d:
                e = json.load(d)
            self.update(e if isinstance(e, dict) else {})
        except (OSError, ValueError):
            pass
        g = self.get("groesse")
        if not (isinstance(g, list) and len(g) == 2 and all(type(x) is int and 200 < x < 20000 for x in g)):
            self.pop("groesse", None)

    def set(self, was, wert):
        if self.get(was) == wert and was in self:
            return
        self[was] = wert
        try:
            os.makedirs(os.path.dirname(self.ort), exist_ok=True)
            with open(os.open(self.ort + ".neu", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as d:
                json.dump(self, d)
            os.replace(self.ort + ".neu", self.ort)
        except OSError:
            pass


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.boskoop.Nachrichten", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        GLib.set_application_name(NAME)
        GLib.set_prgname("boskoop-nachrichten")
        self.einst = Merker()
        self.fenster = self.einstellfenster = None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        Gtk.Window.set_default_icon_name("boskoop-nachrichten")
        for aktion, tasten in TASTEN:
            self.set_accels_for_action(aktion, tasten)
        for name, tun in (("beenden", self._beenden), ("ueber", self._ueber), ("einstellungen", self._einstellungen),
                          ("ausblenden", lambda: self.fenster and self.fenster.iconify()),
                          ("minimieren", lambda: self.fenster and self.fenster.iconify()), ("zoomen", self._zoomen)):
            a = Gio.SimpleAction.new(name, None)
            a.connect("activate", lambda _a, _p, t=tun: t())
            self.add_action(a)
        self.set_app_menu(self._app_menue())
        self.set_menubar(self._menue())
        for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            GLib.unix_signal_add(GLib.PRIORITY_HIGH, s, lambda *_a: self._beenden() or False)
        bus = self.get_dbus_connection()
        if bus:
            bus.register_object(RUF_PFAD, Gio.DBusNodeInfo.new_for_xml(RUF).interfaces[0], self._gerufen, None, None)
            Gio.bus_own_name_on_connection(bus, RUF_NAME, Gio.BusNameOwnerFlags.DO_NOT_QUEUE, None, None)

    def _gerufen(self, _bus, _wer, _pfad, _schnitt, _methode, werte, antwort):
        nummer, token = werte.unpack()
        antwort.return_value(None)
        if len(nummer) <= 1024 and len(token) <= 4096:
            self._zeigen(token).zeige_nachricht(nummer)

    def do_command_line(self, zeile):
        args = zeile.get_arguments()[1:]
        f = self._zeigen()
        for i, a in enumerate(args):
            if a == "--neu":
                f.neu()
            elif a.startswith("--message"):
                nummer = a.partition("=")[2] or (args[i + 1] if i + 1 < len(args) else "")
                if nummer and len(nummer) <= 1024:
                    f.zeige_nachricht(nummer)
        return 0

    def _zeigen(self, token=""):
        if not self.fenster:
            from .fenster import Fenster
            self.fenster = Fenster(self)
        if token:
            self.fenster.set_startup_id(token)      # damit das Fenster nach vorne darf
        self.fenster.present()
        return self.fenster

    def _beenden(self):
        if self.fenster:
            self.fenster.schliessen()
        self.quit()

    def _zoomen(self):
        w = self.fenster
        if w:
            w.unmaximize() if w.is_maximized() else w.maximize()

    def zahl_zeigen(self, n):
        """Zahl der ungelesenen am Dock-Symbol"""
        bus = self.get_dbus_connection()
        if bus:
            bus.emit_signal(None, "/org/boskoop/Nachrichten", "com.canonical.Unity.LauncherEntry", "Update", GLib.Variant(
                "(sa{sv})", ("application://boskoop-nachrichten.desktop",
                             {"count": GLib.Variant("x", n), "count-visible": GLib.Variant("b", n > 0)})))

    # ---------------------------------------------------------------- Menüs
    def _abschnitt(self, *eintraege):
        m = Gio.Menu()
        for text, ziel in eintraege:
            item = Gio.MenuItem.new(text, ziel)
            tasten = self.get_accels_for_action(ziel)
            if tasten:          # die Leiste oben liest das Kürzel nur aus dem Menü selbst
                item.set_attribute_value("accel", GLib.Variant("s", tasten[0]))
            m.append_item(item)
        return m

    def _app_menue(self):
        m, ab = Gio.Menu(), self._abschnitt
        for teil in (ab((_("Über %s") % NAME, "app.ueber")), ab((_("Einstellungen …"), "app.einstellungen")),
                     ab((_("%s ausblenden") % NAME, "app.ausblenden")), ab((_("%s beenden") % NAME, "app.beenden"))):
            m.append_section(None, teil)
        return m

    def _menue(self):
        ab, leiste = self._abschnitt, Gio.Menu()

        def menue(name, *teile):
            m = Gio.Menu()
            for t in teile:
                m.append_section(None, t)
            leiste.append_submenu(name, m)
        menue(_("Ablage"), ab((_("Neue Nachricht"), "win.neu")), ab((_("Mit dem iPhone verbinden"), "win.verbinden")),
              ab((_("Schließen"), "win.schliessen")))
        menue(_("Bearbeiten"), ab((_("Suchen"), "win.suchen")))
        menue("Unterhaltung" if DEUTSCH else "Conversation",        # ohne _(): in en.po heißt das Wort schon „Entertainment“
               ab((_("Anheften oder lösen"), "win.anheften"), (_("Adresse kopieren"), "win.adresse")),
              ab((_("Unterhaltung löschen …"), "win.loeschen")))
        menue(_("Fenster"), ab((_("Im Dock ablegen"), "app.minimieren"), (_("Zoomen"), "app.zoomen")),
              ab((_("Nächste Unterhaltung"), "win.naechste"), (_("Vorige Unterhaltung"), "win.vorige")))
        return leiste

    # ---------------------------------------------------------------- Einstellungen
    def _einstellungen(self):
        if self.fenster and self.fenster.dienst:
            if not self.einstellfenster:
                from .einstellungen import Einstellungen
                self.einstellfenster = Einstellungen(self)
                self.einstellfenster.connect("destroy", lambda *_a: setattr(self, "einstellfenster", None))
            self.einstellfenster.present()

    def stand_geaendert(self):
        if self.einstellfenster:
            self.einstellfenster.zeigen()

    def _ueber(self):
        d = Gtk.AboutDialog(transient_for=self.fenster, modal=True)
        d.set_program_name(NAME)
        d.set_logo_icon_name("boskoop-nachrichten")
        d.set_comments(_("SMS und iMessage vom iPhone. Teil von boskoop.\nDie Verbindung hält das freie Programm BlueFerry."))
        d.set_website("https://github.com/erikwb/blueferry")
        d.set_website_label("BlueFerry")
        d.set_license_type(Gtk.License.GPL_3_0)
        d.run()
        d.destroy()


def main():
    return App().run(sys.argv)
