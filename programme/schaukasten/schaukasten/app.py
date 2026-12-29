"""Das Programm: ein Prozess für alle Fenster (spart Speicher), Menüleiste wie am Mac."""
import json
import os
import sys
import time

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, Gio, GLib  # noqa: E402

from .text import _, NAME  # noqa: E402

KONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "boskoop",
                      "schaukasten.json")

CSS = b"""
.schaukasten .leiste { padding: 5px 8px; border-bottom: 1px solid alpha(@theme_fg_color, 0.10);
    background-color: @theme_bg_color; }
.schaukasten .leiste button { padding: 4px 7px; min-height: 0; min-width: 0; border-radius: 7px;
    background-image: none; background-color: transparent; border: 1px solid transparent; box-shadow: none; }
.schaukasten .leiste button:hover { background-color: alpha(@theme_fg_color, 0.08); }
.schaukasten .leiste button:checked { background-color: alpha(@theme_fg_color, 0.16); }
.schaukasten .leiste .titel { font-weight: 600; }
.schaukasten .untertitel { font-size: 0.85em; opacity: 0.6; }
.schaukasten .leiste entry { min-height: 24px; border-radius: 7px; }
.schaukasten .seitenleiste { background-color: alpha(@theme_fg_color, 0.035);
    border-right: 1px solid alpha(@theme_fg_color, 0.10); }
.schaukasten .seitenleiste list { background-color: transparent; }
.schaukasten .seitenleiste row.miniatur { border-radius: 8px; margin: 2px 8px; padding: 0;
    border: 2px solid transparent; transition: background-color 120ms ease; }
.schaukasten .seitenleiste row.miniatur:selected { background-color: alpha(@theme_selected_bg_color, 0.22);
    color: @theme_fg_color; }
.schaukasten .seitenleiste row.miniatur:selected .nummer { color: @theme_selected_bg_color; font-weight: 600; }
.schaukasten .seitenleiste row.davor { border-top: 2px solid @theme_selected_bg_color; }
.schaukasten .seitenleiste row.danach { border-bottom: 2px solid @theme_selected_bg_color; }
.schaukasten .seitenleiste .nummer { font-size: 0.8em; opacity: 0.75; }
.schaukasten .seitenleiste .dok-titel { font-size: 0.8em; font-weight: 600; opacity: 0.6; margin: 10px 12px 2px 12px; }
.schaukasten .seitenleiste treeview { background-color: transparent; }
.schaukasten .pille { background-color: alpha(@theme_bg_color, 0.94); border-radius: 99px; padding: 6px 16px;
    border: 1px solid alpha(@theme_fg_color, 0.14); box-shadow: 0 2px 8px alpha(black, 0.15); }
.schaukasten .textknopf { padding: 7px; min-height: 0; min-width: 0; border-radius: 99px; background-image: none;
    background-color: alpha(@theme_bg_color, 0.94); color: @theme_fg_color; box-shadow: 0 1px 5px alpha(black, 0.25);
    border: 1px solid alpha(@theme_fg_color, 0.14); }
.schaukasten .textknopf:hover { background-color: @theme_bg_color; }
.schaukasten .textknopf:checked { background-color: @theme_selected_bg_color; color: @theme_selected_fg_color; }
.schaukasten .gross { font-size: 1.3em; font-weight: 600; }
"""


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.boskoop.Schaukasten", flags=Gio.ApplicationFlags.HANDLES_OPEN)
        GLib.set_application_name(NAME)
        GLib.set_prgname("boskoop-vorschau")
        self.ablage = []          # kopierte PDF-Seiten (zwischen Fenstern)
        self._einst = None

    # ---------------------------------------------------------------- Einstellungen
    def einstellung(self, k, vorgabe):
        if self._einst is None:
            try:
                with open(KONFIG) as d:
                    self._einst = json.load(d)
            except (OSError, ValueError):
                self._einst = {}
        return self._einst.get(k, vorgabe)

    def einstellung_setzen(self, k, v):
        self.einstellung(k, None)
        if self._einst.get(k) == v:
            return
        self._einst[k] = v
        try:
            os.makedirs(os.path.dirname(KONFIG), exist_ok=True)
            with open(KONFIG + ".neu", "w") as d:
                json.dump(self._einst, d)
            os.replace(KONFIG + ".neu", KONFIG)
        except OSError:
            pass

    # ---------------------------------------------------------------- Start
    def do_startup(self):
        Gtk.Application.do_startup(self)
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        Gtk.Window.set_default_icon_name("boskoop-vorschau")
        for aktion, tasten in (
                ("win.oeffnen", ["<Primary>o"]), ("win.neu-zwischenablage", ["<Primary>n"]),
                ("win.schliessen", ["<Primary>w"]), ("win.sichern", ["<Primary>s"]),
                ("win.sichern-unter", ["<Primary><Shift>s"]), ("win.drucken", ["<Primary>p"]),
                ("win.widerrufen", ["<Primary>z"]), ("win.wiederholen", ["<Primary><Shift>z", "<Primary>y"]),
                ("win.kopieren", ["<Primary>c"]), ("win.einsetzen", ["<Primary>v"]), ("win.alles", ["<Primary>a"]),
                ("win.suchen", ["<Primary>f"]), ("win.seitenleiste", ["<Primary><Alt>s"]),
                ("win.zoom-rein", ["<Primary>plus", "<Primary>equal", "<Primary>KP_Add"]),
                ("win.zoom-raus", ["<Primary>minus", "<Primary>KP_Subtract"]),
                ("win.originalgroesse", ["<Primary>0"]), ("win.passend", ["<Primary>9"]),
                ("win.diashow", ["<Primary><Shift>f"]), ("win.vorige", ["<Alt>Up"]), ("win.naechste", ["<Alt>Down"]),
                ("win.erste", ["<Alt>Home"]), ("win.letzte", ["<Alt>End"]), ("win.gehe-zu", ["<Primary><Alt>g"]),
                ("win.markieren", ["<Primary><Shift>a"]), ("win.links-drehen", ["<Primary>l"]),
                ("win.rechts-drehen", ["<Primary>r"]), ("win.zuschneiden", ["<Primary>k"]),
                ("win.farbe", ["<Primary><Alt>c"]), ("win.info", ["<Primary>i"]),
                ("win.duplizieren", ["<Primary>d"]), ("app.beenden", ["<Primary>q"]),
                ("app.ausblenden", ["<Primary>h"]), ("app.minimieren", ["<Primary>m"]),
                ("win.neues-fenster", ["<Primary><Alt>n"])):
            self.set_accels_for_action(aktion, tasten)
        a = Gio.SimpleAction.new("beenden", None)
        a.connect("activate", lambda *_: self._alle_schliessen())
        self.add_action(a)
        a = Gio.SimpleAction.new("ueber", None)
        a.connect("activate", lambda *_: self._ueber())
        self.add_action(a)
        # mit Zustand: das aktive Fenster hat im Menü Fenster eine Marke, wie am Mac
        a = Gio.SimpleAction.new_stateful("fenster-zeigen", GLib.VariantType.new("u"), GLib.Variant("u", 0))
        a.connect("change-state", lambda _a, v: self._fenster_zeigen(v.get_uint32()))
        self.add_action(a)
        self.fenster_aktion = a
        self.connect("window-added", lambda *_: self.fensterliste_neu())
        self.connect("window-removed", lambda *_: self.fensterliste_neu())
        for name, fn in (("ausblenden", lambda: [w.iconify() for w in self.get_windows()]),
                         ("minimieren", lambda: self.get_active_window() and self.get_active_window().iconify()),
                         ("zoomen", self._zoomen)):
            a = Gio.SimpleAction.new(name, None)
            a.connect("activate", lambda _a, _p, f=fn: f())
            self.add_action(a)
        # Als App-Menü: die Leiste oben zeigt es unter dem fetten Programmnamen (wie am Mac), für jedes
        # Fenster gleich; ohne globales Menü setzt GTK es als erstes Menü ins Fenster
        self.set_app_menu(self._app_menue())
        self.set_menubar(self._menue())
        # "Unterschreiben oder markieren" im Finder-Rechtsklick: Datei öffnen und gleich markieren
        a = Gio.SimpleAction.new("markieren", GLib.VariantType.new("as"))
        a.connect("activate", lambda _a, v: self._markieren_von_aussen(v.unpack()))
        self.add_action(a)

    def fensterliste_neu(self):
        if not hasattr(self, "fensterliste"):
            return
        self.fensterliste.remove_all()
        for w in sorted(self.get_windows(), key=lambda w: w.get_id() if hasattr(w, "get_id") else 0):
            if getattr(w, "_schaukasten", None) is not None and hasattr(w, "get_id"):
                self.fensterliste.append(w.get_title() or NAME, "app.fenster-zeigen(uint32 %d)" % w.get_id())

    def _fenster_zeigen(self, nummer):
        w = self.get_window_by_id(nummer)
        if w:
            w.present()

    def fenster_aktiv(self, w):
        if w.is_active() and hasattr(w, "get_id"):
            self.fenster_aktion.set_state(GLib.Variant("u", w.get_id()))

    def _zoomen(self):
        w = self.get_active_window()
        if w:
            w.unmaximize() if w.is_maximized() else w.maximize()

    def _abschnitt(self, *eintraege):
        m = Gio.Menu()
        for e in eintraege:
            if isinstance(e, tuple) and isinstance(e[1], Gio.Menu):
                m.append_submenu(e[0], e[1])
                continue
            item = Gio.MenuItem.new(e[0], e[1])
            tasten = self.get_accels_for_action(e[1])
            if tasten:      # die Leiste oben liest das Kürzel nur aus dem Menü selbst
                item.set_attribute_value("accel", GLib.Variant("s", tasten[0]))
            m.append_item(item)
        return m

    def _app_menue(self):
        m = Gio.Menu()
        m.append_section(None, self._abschnitt((_("Über %s") % NAME, "app.ueber")))
        m.append_section(None, self._abschnitt((_("%s ausblenden") % NAME, "app.ausblenden")))
        m.append_section(None, self._abschnitt((_("%s beenden") % NAME, "app.beenden")))
        return m

    def _menue(self):
        abschnitt = self._abschnitt

        def menue(*abschnitte):
            m = Gio.Menu()
            for a in abschnitte:
                m.append_section(None, a)
            return m
        leiste = Gio.Menu()
        foto = abschnitt((_("Aus Auswahl …"), "win.foto-auswahl"), (_("Aus Fenster …"), "win.foto-fenster"),
                         (_("Ganzer Bildschirm"), "win.foto-ganz"))
        leiste.append_submenu(_("Ablage"), menue(
            abschnitt((_("Öffnen …"), "win.oeffnen"), (_("Neu aus der Zwischenablage"), "win.neu-zwischenablage"),
                      (_("Neues Fenster"), "win.neues-fenster"), (_("Bildschirmfoto aufnehmen"), foto)),
            abschnitt((_("Schließen"), "win.schliessen"), (_("Sichern"), "win.sichern"),
                      (_("Sichern unter …"), "win.sichern-unter"), (_("Exportieren …"), "win.exportieren"),
                      (_("Als PDF exportieren …"), "win.als-pdf")),
            abschnitt((_("Passwort …"), "win.passwort"), (_("Dateigröße reduzieren …"), "win.verkleinern")),
            abschnitt((_("Teilen per Mail"), "win.teilen-mail"), (_("Mit Brieftaube senden"), "win.teilen-brieftaube"),
                      (_("Im Ordner zeigen"), "win.im-ordner")),
            abschnitt((_("Drucken …"), "win.drucken"))))
        leiste.append_submenu(_("Bearbeiten"), menue(
            abschnitt((_("Widerrufen"), "win.widerrufen"), (_("Wiederholen"), "win.wiederholen")),
            abschnitt((_("Kopieren"), "win.kopieren"), (_("Ganzen Text kopieren"), "win.text-kopieren"),
                      (_("Einsetzen"), "win.einsetzen"),
                      (_("Alles auswählen"), "win.alles")),
            abschnitt((_("Seite duplizieren"), "win.duplizieren"), (_("Leere Seite einfügen"), "win.leere-seite"),
                      (_("Seiten aus Datei einfügen …"), "win.seiten-einfuegen"),
                      (_("Seiten löschen"), "win.loeschen")),
            abschnitt((_("Suchen"), "win.suchen"))))
        leiste.append_submenu(_("Darstellung"), menue(
            abschnitt((_("Seitenleiste"), "win.seitenleiste")),
            abschnitt((_("Originalgröße"), "win.originalgroesse"), (_("Passende Größe"), "win.passend"),
                      (_("Vergrößern"), "win.zoom-rein"), (_("Verkleinern"), "win.zoom-raus")),
            abschnitt((_("Diashow"), "win.diashow"))))
        leiste.append_submenu(_("Gehe zu"), menue(
            abschnitt((_("Vorherige Seite"), "win.vorige"), (_("Nächste Seite"), "win.naechste")),
            abschnitt((_("Erste Seite"), "win.erste"), (_("Letzte Seite"), "win.letzte"),
                      (_("Gehe zu Seite …"), "win.gehe-zu"))))
        leiste.append_submenu(_("Werkzeuge"), menue(
            abschnitt((_("Markieren"), "win.markieren"), (_("Unterschreiben …"), "win.unterschrift")),
            abschnitt((_("Nach links drehen"), "win.links-drehen"), (_("Nach rechts drehen"), "win.rechts-drehen"),
                      (_("Horizontal spiegeln"), "win.spiegeln-h"), (_("Vertikal spiegeln"), "win.spiegeln-v")),
            abschnitt((_("Auf Auswahl zuschneiden"), "win.zuschneiden"), (_("Größe anpassen …"), "win.groesse"),
                      (_("Farbe anpassen …"), "win.farbe"), (_("Hintergrund entfernen"), "win.hintergrund")),
            abschnitt((_("Text erkennen"), "win.ocr")),
            abschnitt((_("Informationen"), "win.info"))))
        self.fensterliste = Gio.Menu()      # offene Fenster, wie am Mac
        fm = menue(abschnitt((_("Im Dock ablegen"), "app.minimieren"), (_("Zoomen"), "app.zoomen")),
                   abschnitt((_("Neues Fenster"), "win.neues-fenster")))
        fm.append_section(None, self.fensterliste)
        leiste.append_submenu(_("Fenster"), fm)
        return leiste

    def _markieren_von_aussen(self, pfade):
        self._markiert_um = time.monotonic()
        self.oeffnen(pfade, markieren=True)

    def do_activate(self):
        # gleich nach "--markieren" von außen kommt noch ein activate: das neue Fenster bleibt vorn
        if time.monotonic() - getattr(self, "_markiert_um", -9) < 2:
            return
        w = self.get_active_window()
        if w:
            w.present()
            return
        f = self.neues_fenster()
        GLib.idle_add(lambda: f.oeffnen_dialog() and False)

    def do_open(self, dateien, _n, _hinweis):
        pfade = [d.get_path() for d in dateien if d.get_path()]
        self.oeffnen(pfade)

    def oeffnen(self, pfade, markieren=False):
        if not pfade:
            return
        markieren = markieren or getattr(self, "markieren_danach", False)
        self.markieren_danach = False
        f = self._leeres_fenster() or self.neues_fenster()
        if not f.oeffnen(pfade):
            if not f.dokumente:
                f.win.destroy()
        else:
            f.win.present()
            if markieren:
                self._markieren_wenn_bereit(f, 0)

    def _markieren_wenn_bereit(self, f, versuch):
        """Bilder laden im Hintergrund: kurz warten, bis die Seite da ist"""
        if f.dok and (f.dok.art == "pdf" or f.dok.seiten[0].bereit()):
            f.markieren_starten()
        elif versuch < 100:
            GLib.timeout_add(100, lambda: self._markieren_wenn_bereit(f, versuch + 1) and False)
        return False

    def _leeres_fenster(self):
        for w in self.get_windows():
            f = getattr(w, "_schaukasten", None)
            if f is not None and not f.dokumente:
                return f
        return None

    def neues_fenster(self):
        from .fenster import Fenster
        f = Fenster(self)
        f.win._schaukasten = f
        # neue Fenster leicht versetzt, wie am Mac
        alt = [w for w in self.get_windows() if w is not f.win]
        if alt:
            x, y = alt[0].get_position()
            f.win.move(x + 24, y + 24)
        return f

    def _alle_schliessen(self):
        for w in list(self.get_windows()):
            f = getattr(w, "_schaukasten", None)
            if f is not None:
                f.schliessen()
            else:
                w.destroy()

    def _ueber(self):
        d = Gtk.AboutDialog(transient_for=self.get_active_window(), modal=True)
        d.set_program_name(NAME)
        d.set_logo_icon_name("boskoop-vorschau")
        d.set_comments(_("Bilder und PDFs ansehen, markieren, unterschreiben und bearbeiten. Teil von boskoop."))
        d.set_website("https://github.com/miccitant/boskoop")
        d.set_license_type(Gtk.License.GPL_3_0)
        d.run()
        d.destroy()


def main():
    argv = list(sys.argv)
    if len(argv) == 3 and argv[1] == "--text-kopieren":      # vom Vorschaubild eines Bildschirmfotos
        from .bildtext import kopieren_befehl
        return kopieren_befehl(os.path.abspath(argv[2]))
    app = App()
    if "--markieren" in argv:
        argv.remove("--markieren")
        pfade = [os.path.abspath(p) for p in argv[1:] if not p.startswith("-")]
        app.register(None)
        if app.get_is_remote():
            # an die laufende App schicken; run() ohne Dateien meldet sich danach sauber vom D-Bus ab
            app.activate_action("markieren", GLib.Variant("as", pfade))
            return app.run(argv[:1])
        app.markieren_danach = True
    return app.run(argv)
