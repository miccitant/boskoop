"""Fensterbrett und Schreibtisch-Widgets in einem Programm: läuft nur, solange es etwas zu zeigen gibt"""
import os
import signal
import sys
import time

from .lager import Lager

HILFE = """boskoop-fensterbrett                 Fensterbrett auf oder zu
  --taste=MILLISEKUNDEN               dasselbe für ein Tastenkürzel: Halten zählt nur einmal
  --bibliothek                       Widgets aussuchen
  --dazu ART[:GROESSE] [--brett]     Widget dazulegen (am Schreibtisch oder am Fensterbrett)
  --setze NAME=WERT ...              stil=auto|hell|dunkel|glas  zoom=0.85|1|1.2  tisch=1|0
  --dienst                           bei der Anmeldung: Widgets am Schreibtisch zeigen
  --beenden                          alles schließen (kommt beim nächsten Anmelden wieder)"""


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--hilfe" in argv or "--help" in argv or "-h" in argv:
        print(HILFE)
        return 0
    if argv == ["--dienst"]:
        # Wer keine Widgets am Schreibtisch hat, soll bei der Anmeldung nichts davon merken: kein GTK laden
        if not Lager().gebraucht():
            return 0
        time.sleep(float(os.environ.get("FENSTERBRETT_WARTEN", "1.5")))     # Leiste und Dock zuerst
    return _programm(argv)


CSS = b"""
.brett { background-color: rgba(14, 16, 26, 0.46); }
.brettdeckend { background-image: linear-gradient(to bottom, #2b3550, #4b4462); }
.brettknopf { background-image: none; background-color: rgba(255, 255, 255, 0.20); color: white; border: 1px solid rgba(255, 255, 255, 0.28);
    border-radius: 99px; padding: 7px 18px; box-shadow: none; text-shadow: none; font-weight: 600; }
.brettknopf:hover { background-color: rgba(255, 255, 255, 0.32); }
.zettelfeld, .zettelfeld text { background-color: transparent; background-image: none; color: #2a2a2c; caret-color: #2a2a2c; }
.zettelfeld text selection { background-color: rgba(0, 0, 0, 0.22); color: #1a1a1c; }
entry.widgetfeld { background-color: transparent; background-image: none; border: none; box-shadow: none; padding: 0 2px; min-height: 0; }
.rueckseite { background-color: @theme_bg_color; border-radius: 18px; border: 1px solid alpha(@theme_fg_color, 0.18); margin: 6px; min-width: 300px;
    box-shadow: 0 2px 5px rgba(0, 0, 0, 0.35); }
.rueckseite.eckig { border-radius: 0; margin: 0; }
.rueckkopf { padding: 14px 16px 10px 16px; font-weight: 700; }
.rueckliste { padding: 4px 16px 8px 16px; }
.rueckfuss { padding: 10px 16px 14px 16px; }
.rueckfuss .linked button { padding: 4px 11px; min-width: 0; }
.farbpunkt { padding: 3px; min-width: 0; min-height: 0; border: none; background: none; box-shadow: none; }
.farbpunkt:focus { box-shadow: 0 0 0 2px @theme_selected_bg_color; border-radius: 99px; }
.treffer button { padding: 5px 8px; border-radius: 7px; }
.kleinliste button { padding: 2px; min-width: 22px; min-height: 22px; }
.bibliothek .seitenleiste { background-color: alpha(@theme_fg_color, 0.045); border-right: 1px solid alpha(@theme_fg_color, 0.09); padding: 14px 10px; }
.bibliothek .seitenleiste entry { border-radius: 9px; margin: 0 2px 10px 2px; }
.bibliothek .seitenleiste list { background-color: transparent; }
.bibliothek .seitenleiste row { padding: 6px 8px; border-radius: 8px; margin: 1px 0; }
.bibliothek .seitenleiste row:selected { background-color: alpha(@theme_selected_bg_color, 0.24); color: @theme_fg_color; }
.bibliothek .hinweis { font-size: 0.86em; opacity: 0.6; padding: 6px 8px; }
.bibliothek .kopf { padding: 14px 22px 12px 22px; }
.bibliothek .grosstitel { font-size: 1.55em; font-weight: 700; }
.bibliothek .abschnitt { font-size: 1.12em; font-weight: 700; padding: 8px 0 10px 0; }
.bibliothek .seite { padding: 2px 22px 60px 22px; }
.bibliothek flowboxchild { padding: 0; background: none; }
.bibliothek .kartenname { font-weight: 700; padding: 5px 2px 0 4px; }
.bibliothek .kartentext { font-size: 0.9em; opacity: 0.66; padding: 0 4px; }
.bibliothek .groesse { padding: 1px 7px; min-width: 0; min-height: 0; border-radius: 99px; font-size: 0.8em; font-weight: 700; border: none;
    background-image: none; background-color: transparent; box-shadow: none; opacity: 0.6; margin-top: 5px; }
.bibliothek .groesse:hover { background-color: alpha(@theme_fg_color, 0.08); }
.bibliothek .groesse:checked { background-color: alpha(@theme_selected_bg_color, 0.26); color: @theme_fg_color; opacity: 1; }
.bibliothek .satz { padding: 0; border-radius: 18px; border: none; background: none; box-shadow: none; }
.bibliothek .satz:focus { box-shadow: 0 0 0 3px @theme_selected_bg_color; }
.bibliothek .meldung { background-color: rgba(30, 30, 34, 0.93); color: white; border-radius: 99px; padding: 7px 8px 7px 18px; margin: 14px; }
.bibliothek .meldung button { color: white; background-image: none; background-color: rgba(255, 255, 255, 0.18); border: none; box-shadow: none;
    border-radius: 99px; padding: 3px 14px; min-height: 0; text-shadow: none; }
"""


def _programm(argv):
    from . import kern                      # noqa: F401  (legt die GTK-Fassung fest)
    from gi.repository import Gdk, Gio, GLib, Gtk
    from . import bilder, quellen, raster
    from .kern import _
    from .taste import Taste

    class Programm(Gtk.Application):
        def __init__(self):
            super().__init__(application_id="at.macfixer.boskoop.fensterbrett", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
            self.lager = self.tisch = self.brett = self.bib = None
            self.taste = Taste(self.ende_pruefen)
            self.gehalten = False

        def do_startup(self):
            Gtk.Application.do_startup(self)
            p = Gtk.CssProvider()
            p.load_from_data(CSS)
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
            from .tisch import Tisch
            from .brett import Brett
            self.lager = Lager()
            self.tisch, self.brett = Tisch(self, self.lager), Brett(self, self.lager)
            s = Gtk.Settings.get_default()
            for n in ("gtk-theme-name", "gtk-application-prefer-dark-theme", "gtk-font-name"):
                s.connect("notify::" + n, self._aussehen_neu)
            Gtk.IconTheme.get_default().connect("changed", bilder.symbole_vergessen)
            for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
                GLib.unix_signal_add(GLib.PRIORITY_HIGH, sig, self.beenden)
            self._tisch_zeigen()
            GLib.timeout_add_seconds(90, lambda: (quellen.alte_ablage_leeren(), False)[1])

        def _aussehen_neu(self, *_a):
            from . import maler
            maler._schrift[0] = None

            def spaeter():
                self.tisch.farben_neu()
                self.brett.farben_neu()
                return False
            GLib.timeout_add(250, spaeter)

        def do_command_line(self, zeile):
            a = zeile.get_arguments()[1:]
            if "--beenden" in a:
                self.beenden()
            elif "--dienst" in a:
                pass
            elif "--bibliothek" in a:
                self.bibliothek()
            elif "--setze" in a:
                self._setzen_text([x for x in a if "=" in x])
            elif "--dazu" in a:
                self._dazu_text(a)
            elif not a:
                self.brett.umschalten()
            elif a[0].startswith("--taste="):
                if self.taste.neu(int(a[0][8:]) if a[0][8:].isdecimal() else int(time.time() * 1000)):
                    self.brett.umschalten()
            else:
                zeile.printerr(HILFE + "\n")
                return 1
            self.ende_pruefen()
            return 0

        # ---- Leben
        def beenden(self, *_a):
            self.lager.sichern()
            self.tisch.alles_weg()
            self.brett.leeren()
            self.quit()
            return False

        def ende_pruefen(self):
            """Gibt es nichts mehr zu zeigen, beendet sich das Programm"""
            braucht = bool(self.tisch.kacheln or self.brett.offen or self.brett.kacheln or self.taste.wach)
            if braucht != self.gehalten:
                self.gehalten = braucht
                if braucht:
                    self.hold()
                else:
                    self.lager.sichern() if self.lager.uhr else None
                    self.release()

        def _tisch_zeigen(self):
            if self.lager.tisch:
                for t in self.lager.am("tisch"):
                    self.tisch.dazu(t, neu=False)
            self._wecker()

        def _wecker(self):
            """läuft am Fensterbrett ein Wecker, muss er auch ohne offenes Fensterbrett klingeln"""
            jetzt = time.time()
            for t in self.lager.am("brett"):
                if isinstance(t["opt"].get("ende"), (int, float)) and t["opt"]["ende"] > jetzt and not self.brett.offen:
                    self.brett.schlafend(t)

        # ---- Widgets
        def legen(self, teil, neu=True):
            if teil["ort"] == "tisch":
                if not self.lager.tisch:
                    self.setzen(tisch=True)             # legt alles hin, auch das Neue
                    return next((k for k in self.tisch.kacheln if k.teil is teil), None)
                k = self.tisch.dazu(teil, neu)
            else:
                k = self.brett.dazu(teil, neu)
            self.ende_pruefen()
            return k

        def neues(self, art, groesse, ort, stelle=None):
            opt = {}
            if art == "zettel":                         # jeder neue Zettel hat eine andere Farbe
                n = sum(t["art"] == "zettel" for t in self.lager.teile)
                opt["farbe"] = ("gelb", "rosa", "blau", "gruen", "lila")[n % 5]
            t = self.lager.dazu(art, groesse, ort, opt=opt)
            if stelle:
                wirt = self.tisch if ort == "tisch" else self.brett
                if ort == "tisch" or self.brett.offen:
                    s = Gdk.Display.get_default().get_monitor_at_point(*stelle) if ort == "tisch" else self.brett.schirm
                    g = s.get_geometry()
                    b, h = wirt.kartenmasse(groesse, self.lager.zoom)
                    x, y = raster.einrasten(stelle[0] - g.x - b / 2, stelle[1] - g.y - h / 2, b, h,
                                            [wirt.rechteck(k) for k in wirt.kacheln if k.schirm == s], wirt.rahmen(s), self.lager.zoom)
                    t.update(x=x, y=y, schirm=wirt.schirmname(s) if ort == "tisch" else "")
            k = self.legen(t)
            if k and self.bib:
                k.wirt.bearbeiten_an(True)
            return k

        def neuer_satz(self, teile, ordnung, ort):
            """mehrere Widgets als Block, wo er am besten hinpasst"""
            plaetze, b, h = ordnung
            wirt = self.tisch if ort == "tisch" else self.brett
            s = wirt.zeiger()[0]
            if ort == "brett" and not self.brett.offen:
                for a, g in teile:
                    self.lager.dazu(a, g, ort)
                return
            if ort == "tisch" and not self.lager.tisch:
                self.setzen(tisch=True)
            da = [wirt.rechteck(k) for k in wirt.kacheln if k.schirm == s]
            ra = wirt.rahmen(s)
            x0, y0 = raster.freier_platz(b, h, da, ra, self.lager.zoom, ort == "brett")
            passt = b <= ra[2] and h <= ra[3] and not any(raster.ueberlappt((x0, y0, b, h), r) for r in da)
            for i, ((a, g), (x, y)) in enumerate(zip(teile, plaetze)):
                t = self.lager.dazu(a, g, ort)
                if passt:
                    t.update(x=x0 + x, y=y0 + y, schirm=wirt.schirmname(s) if ort == "tisch" else "")
                k = wirt.dazu(t, True)
                if k:
                    k.erscheinen(True, warten=i * .07)
            wirt.bearbeiten_an(self.bib is not None)
            self.ende_pruefen()

        def zurueckholen(self, teil):
            self.lager.zurueckholen(teil)
            self.legen(teil)

        def geaendert(self):
            if self.bib:
                self.bib.geaendert()

        # ---- Einstellungen
        def setzen(self, stil=None, zoom=None, tisch=None):
            la = self.lager
            if stil is not None and stil != la.stil:
                la.stil = stil
                self.tisch.farben_neu()
                self.brett.farben_neu()
            if zoom is not None and zoom != la.zoom:
                la.zoom = zoom
                self.tisch.alles_umbauen()
                self.brett.alles_umbauen()
            if tisch is not None and tisch != la.tisch:
                la.tisch = tisch
                if tisch:
                    for t in la.am("tisch"):
                        self.tisch.dazu(t, False)
                else:
                    self.tisch.alles_weg()
            la.merken()
            self.ende_pruefen()

        def _setzen_text(self, werte):
            from .lager import STILE, ZOOM
            for w in werte:
                k, _g, v = w.partition("=")
                if k == "stil" and v in STILE:
                    self.setzen(stil=v)
                elif k == "zoom" and v.replace(".", "", 1).isdigit():
                    self.setzen(zoom=min(ZOOM, key=lambda z: abs(z - float(v))))
                elif k == "tisch":
                    self.setzen(tisch=v in ("1", "true", "an"))
            self.lager.sichern()

        def _dazu_text(self, a):
            from .wirt import klassen
            i = a.index("--dazu") + 1
            art, _g, g = (a[i] if i < len(a) else "").partition(":")
            k = klassen().get(art)
            if k:
                self.neues(art, g if g in list(k.groessen) else k.groessen[0], "brett" if "--brett" in a else "tisch")

        # ---- Bibliothek
        def bibliothek(self, ort=None):
            ort = ort or ("brett" if self.brett.offen else "tisch")
            if not self.bib:
                from .bibliothek import Bibliothek
                self.bib = Bibliothek(self, ort)
                self.tisch.bearbeiten_an(True)
                self.brett.bearbeiten_an(True)
            self.bib.ort_zeigen(ort)
            self.bib.fenster.set_keep_above(self.brett.offen)
            self.bib.fenster.present_with_time(Gdk.CURRENT_TIME)

        def bibliothek_zu(self):
            if self.bib:
                b, self.bib = self.bib, None
                b.fenster.destroy()
                self.tisch.bearbeiten_an(False)
                self.brett.bearbeiten_an(False)
                if self.brett.offen:
                    self.brett.fenster.present_with_time(Gdk.CURRENT_TIME)

        def schreibtisch_zeigen(self):
            """alle Fenster beiseite, damit man das neue Widget sieht"""
            if self.brett.offen:
                self.brett.schliessen()
            if self.tisch.wnck:
                self.tisch.wnck.toggle_showing_desktop(True)
    GLib.set_prgname("boskoop-fensterbrett")
    GLib.set_application_name(_("Fensterbrett"))
    return Programm().run([sys.argv[0]] + argv)
