"""Knipskiste: Fotos und Videos mit der eingebauten Kamera, mit lustigen Effekten (wie Photo Booth am Mac).

Ein Fenster: oben das Live-Bild, darunter die letzten Aufnahmen, unten die Leiste mit Foto / 4 Bilder / Video,
dem roten Auslöser und dem Knopf „Effekte“ (neun Effekte live nebeneinander, drei Seiten).
"""
import os
import shutil
import subprocess
import time

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, Gio, GLib, GdkPixbuf  # noqa: E402

from .text import _, NAME  # noqa: E402
from . import ablage, effekte, kamera  # noqa: E402

ISIGHT = "/usr/local/sbin/boskoop-isight"
FACETIME = "/usr/local/sbin/boskoop-kamera"

CSS = b"""
.knipskiste .buehne { background-color: #141012; }
.knipskiste .leiste { padding: 8px 12px; border-top: 1px solid alpha(@theme_fg_color, 0.10);
    background-color: @theme_bg_color; }
.knipskiste .leiste .modus button { padding: 4px 10px; min-height: 0; }
.knipskiste .ausloeser { min-width: 54px; min-height: 54px; padding: 0; border-radius: 99px;
    background-image: none; background-color: #c8362b; border: 3px solid alpha(@theme_fg_color, 0.18);
    color: white; box-shadow: none; transition: background-color 120ms ease; }
.knipskiste .ausloeser:hover { background-color: #db4337; }
.knipskiste .ausloeser:active { background-color: #a42a21; }
.knipskiste .ausloeser:disabled { background-color: alpha(#c8362b, 0.45); }
.knipskiste .ausloeser.laeuft { background-color: #241519; }
.knipskiste .streifen { background-color: alpha(@theme_fg_color, 0.04); border-top: 1px solid alpha(@theme_fg_color, 0.08); }
.knipskiste .streifen button { padding: 2px; margin: 4px 2px; border-radius: 6px; border: 2px solid transparent;
    background-image: none; background-color: transparent; box-shadow: none; }
.knipskiste .streifen button:hover { background-color: alpha(@theme_fg_color, 0.08); }
.knipskiste .streifen button.gewaehlt { border-color: @theme_selected_bg_color; }
.knipskiste .streifen .leer { opacity: 0.55; padding: 0 14px; }
.knipskiste .zahl { font-size: 64px; font-weight: 700; color: white; background-color: alpha(#141012, 0.55);
    border-radius: 99px; min-width: 120px; min-height: 120px; }
.knipskiste .pille { background-color: alpha(#141012, 0.72); color: white; border-radius: 99px; padding: 6px 14px; }
.knipskiste .pille.rot { background-color: alpha(#c8362b, 0.92); }
.knipskiste .feld { background-image: none; background-color: transparent; border-radius: 0;
    border: 2px solid transparent; box-shadow: none; padding: 0; }
.knipskiste .feld:hover { border-color: alpha(white, 0.75); }
.knipskiste .feld.aktiv { border-color: @theme_selected_bg_color; }
.knipskiste .feld label { color: white; background-color: alpha(#141012, 0.62); border-radius: 99px;
    padding: 1px 9px; margin-bottom: 6px; font-size: 0.9em; }
.knipskiste .seitenpfeil { background-image: none; background-color: alpha(#141012, 0.55); color: white;
    border-radius: 99px; border: none; box-shadow: none; min-width: 32px; min-height: 32px; padding: 0; }
.knipskiste .leerseite { color: alpha(white, 0.92); }
.knipskiste .leerseite .titel { font-size: 1.35em; font-weight: 600; }
.knipskiste .leerseite .text { color: alpha(white, 0.70); }
.knipskiste .blitz { background-color: white; }
"""


def bewegung():
    return Gtk.Settings.get_default().get_property("gtk-enable-animations")


def ton(name):
    if shutil.which("canberra-gtk-play"):
        try:
            subprocess.Popen(["canberra-gtk-play", "-i", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            pass


def ueberblenden(w, ziel, dauer=180, fertig=None):
    """Weich ein- oder ausblenden; ohne Bewegung (Bedienungshilfen) sofort."""
    if not bewegung() or dauer <= 0:
        w.set_opacity(ziel)
        if fertig:
            fertig()
        return
    start, von = time.monotonic(), w.get_opacity()

    def schritt():
        t = min(1.0, (time.monotonic() - start) * 1000 / dauer)
        w.set_opacity(von + (ziel - von) * (1 - (1 - t) ** 2))
        if t >= 1.0:
            if fertig:
                fertig()
            return False
        return True
    GLib.timeout_add(16, schritt)


class Bildflaeche(Gtk.DrawingArea):
    """Zeigt ein Pixbuf eingepasst (Standbild beim Umschalten, ausgewählte Aufnahme)."""

    def __init__(self, hintergrund=True):
        super().__init__()
        self.pixbuf = None
        self.hintergrund = hintergrund
        self.connect("draw", self._zeichnen)

    def setzen(self, pixbuf):
        self.pixbuf = pixbuf
        self.queue_draw()

    def _zeichnen(self, w, cr):
        a = w.get_allocation()
        if self.hintergrund:
            cr.set_source_rgb(0.078, 0.063, 0.071)
            cr.paint()
        if not self.pixbuf:
            return
        pb = self.pixbuf
        f = min(a.width / pb.get_width(), a.height / pb.get_height())
        b, h = pb.get_width() * f, pb.get_height() * f
        cr.translate((a.width - b) / 2, (a.height - h) / 2)
        cr.scale(f, f)
        Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
        cr.paint()


class Fenster(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=NAME)
        self.app = app
        self.einst = app.einst
        self.set_default_size(*self.einst.get("groesse", [780, 660]))
        self.set_size_request(520, 460)
        self.get_style_context().add_class("knipskiste")
        self.set_icon_name("boskoop-fotobox")

        self.kameras = kamera.Kameras()
        self.kameras.connect("geaendert", lambda *a: GLib.timeout_add(400, self._kameras_geaendert))
        self.geraet_name = None
        self.kette = None
        self.effekt = self.einst.get("effekt", "normal")
        if not effekte.verfuegbar(self.effekt):
            self.effekt = "normal"
        self.seite = 0
        self.modus = self.einst.get("modus", "foto")
        self.beschaeftigt = False        # Countdown oder Serie läuft
        self.aufnahme = None             # Pfad des laufenden Videos
        self.aufnahme_start = 0
        self.gewaehlt = None             # ausgewählte Aufnahme (Pfad)
        self._lade_uhr = None

        wurzel = Gtk.Overlay()
        self.add(wurzel)
        haupt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        wurzel.add(haupt)
        self.blitz = Gtk.EventBox()
        self.blitz.get_style_context().add_class("blitz")
        self.blitz.set_no_show_all(True)
        wurzel.add_overlay(self.blitz)
        wurzel.set_overlay_pass_through(self.blitz, True)

        # ---------------------------------------------------------- Bühne
        self.stapel = Gtk.Stack()
        self.stapel.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stapel.set_transition_duration(160 if bewegung() else 0)
        self.stapel.get_style_context().add_class("buehne")
        haupt.pack_start(self.stapel, True, True, 0)

        live = Gtk.Overlay()
        self.bildplatz = Gtk.Box()
        self.bildplatz.get_style_context().add_class("buehne")
        live.add(self.bildplatz)
        self.standbild = Bildflaeche()
        self.standbild.set_no_show_all(True)
        live.add_overlay(self.standbild)
        live.set_overlay_pass_through(self.standbild, True)
        self.raster = self._raster_bauen()
        live.add_overlay(self.raster)
        self.zahl = Gtk.Label()
        self.zahl.get_style_context().add_class("zahl")
        self.zahl.set_halign(Gtk.Align.CENTER)
        self.zahl.set_valign(Gtk.Align.CENTER)
        self.zahl.set_no_show_all(True)
        live.add_overlay(self.zahl)
        live.set_overlay_pass_through(self.zahl, True)
        self.hinweis = Gtk.Box(spacing=8)
        self.hinweis.get_style_context().add_class("pille")
        self.hinweis.set_halign(Gtk.Align.CENTER)
        self.hinweis.set_valign(Gtk.Align.END)
        self.hinweis.set_margin_bottom(14)
        self.hinweis_rad = Gtk.Spinner()
        self.hinweis_text = Gtk.Label()
        self.hinweis.pack_start(self.hinweis_rad, False, False, 0)
        self.hinweis.pack_start(self.hinweis_text, False, False, 0)
        self.hinweis.set_no_show_all(True)
        live.add_overlay(self.hinweis)
        live.set_overlay_pass_through(self.hinweis, True)
        self.stapel.add_named(live, "kamera")

        self.leer = self._leerseite_bauen()
        self.stapel.add_named(self.leer, "leer")

        foto = Gtk.Overlay()
        self.fotoflaeche = Bildflaeche()
        foto.add(self.fotoflaeche)
        knoepfe = Gtk.Box(spacing=6)
        knoepfe.set_halign(Gtk.Align.END)
        knoepfe.set_valign(Gtk.Align.START)
        knoepfe.set_margin_top(10)
        knoepfe.set_margin_end(10)
        for symbol, tipp, aktion in (("camera-web-symbolic", _("Zurück zur Kamera (Esc)"), self.zur_kamera),
                                     ("document-open-symbolic", _("Öffnen"), lambda *a: self.oeffnen()),
                                     ("folder-open-symbolic", _("In Spürnase zeigen"), lambda *a: self.zeigen()),
                                     ("user-trash-symbolic", _("In den Papierkorb (⌘⌫)"), lambda *a: self.loeschen())):
            k = Gtk.Button.new_from_icon_name(symbol, Gtk.IconSize.BUTTON)
            k.set_tooltip_text(tipp)
            k.get_style_context().add_class("seitenpfeil")
            k.connect("clicked", aktion)
            knoepfe.pack_start(k, False, False, 0)
        foto.add_overlay(knoepfe)
        self.stapel.add_named(foto, "foto")

        # ---------------------------------------------------------- Streifen mit den letzten Aufnahmen
        rollen = Gtk.ScrolledWindow()
        rollen.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        rollen.set_size_request(-1, 86)
        rollen.get_style_context().add_class("streifen")
        self.streifen = Gtk.Box(spacing=0)
        self.streifen.set_margin_start(6)
        self.streifen.set_margin_end(6)
        rollen.add(self.streifen)
        self.rollen = rollen
        haupt.pack_start(rollen, False, False, 0)

        # ---------------------------------------------------------- Leiste
        leiste = Gtk.Box(spacing=10)
        leiste.get_style_context().add_class("leiste")
        haupt.pack_start(leiste, False, False, 0)
        modus = Gtk.Box()
        modus.get_style_context().add_class("linked")
        modus.get_style_context().add_class("modus")
        self.modus_knoepfe = {}
        gruppe = None
        for k, symbol, tipp in (("foto", "camera-photo-symbolic", _("Ein Foto")),
                                ("vier", "view-grid-symbolic", _("Vier Fotos als Fotostreifen")),
                                ("video", "camera-video-symbolic", _("Video"))):
            b = Gtk.RadioButton.new_from_widget(gruppe)
            gruppe = gruppe or b
            b.set_mode(False)
            b.set_image(Gtk.Image.new_from_icon_name(symbol, Gtk.IconSize.BUTTON))
            b.set_tooltip_text(tipp)
            b.connect("toggled", self._modus_gewaehlt, k)
            modus.pack_start(b, False, False, 0)
            self.modus_knoepfe[k] = b
        leiste.pack_start(modus, False, False, 0)
        links = Gtk.Box()
        leiste.pack_start(links, True, True, 0)
        self.ausloeser = Gtk.Button()
        self.ausloeser.get_style_context().add_class("ausloeser")
        self.ausloeser_bild = Gtk.Image.new_from_icon_name("camera-photo-symbolic", Gtk.IconSize.LARGE_TOOLBAR)
        self.ausloeser.add(self.ausloeser_bild)
        self.ausloeser.set_valign(Gtk.Align.CENTER)
        self.ausloeser.connect("clicked", lambda *a: self.ausloesen())
        leiste.pack_start(self.ausloeser, False, False, 0)
        rechts = Gtk.Box()
        leiste.pack_start(rechts, True, True, 0)
        self.uhr = Gtk.Label()
        self.uhr.get_style_context().add_class("pille")
        self.uhr.get_style_context().add_class("rot")
        self.uhr.set_no_show_all(True)
        rechts.pack_end(self.uhr, False, False, 0)
        self.effekt_knopf = Gtk.ToggleButton(label=_("Effekte"))
        self.effekt_knopf.set_tooltip_text(_("Alle Effekte nebeneinander sehen"))
        self.effekt_knopf.connect("toggled", self._effekte_umschalten)
        self.effekt_knopf.set_valign(Gtk.Align.CENTER)
        leiste.pack_start(self.effekt_knopf, False, False, 0)

        self.modus_knoepfe.get(self.modus, self.modus_knoepfe["foto"]).set_active(True)
        self._modus_gewaehlt(self.modus_knoepfe[self.modus], self.modus)
        self.connect("key-press-event", self._taste)
        self.connect("delete-event", self._schliessen)
        self.connect("focus-in-event", lambda *a: self._streifen_auffrischen(nur_wenn_anders=True))
        self.show_all()
        self.raster.hide()
        GLib.idle_add(self._streifen_auffrischen)
        GLib.idle_add(self._kamera_waehlen)

    # ================================================================== Kamera und Kette
    def _kamera_waehlen(self):
        liste = self.kameras.liste()
        if not liste:
            self._leer_zeigen()
            return False
        namen = [n for n, _g in liste]
        wunsch = self.geraet_name or self.einst.get("kamera")
        name = wunsch if wunsch in namen else namen[0]
        self.geraet_name = name
        self.geraet = dict(liste)[name]
        self.app.kameras_im_menue(namen, name)
        self.stapel.set_visible_child_name("kamera")
        self.neue_kette()
        return False

    def _kameras_geaendert(self):
        namen = [n for n, _g in self.kameras.liste()]
        if self.aufnahme:
            return False
        if self.geraet_name not in namen:
            if self.kette:
                self.kette.anhalten()
                self.kette = None
            self.geraet_name = None
            self._kamera_waehlen()
        else:
            self.app.kameras_im_menue(namen, self.geraet_name)
            if self.stapel.get_visible_child_name() == "leer":
                self._kamera_waehlen()
        return False

    def kamera_wechseln(self, name):
        if name == self.geraet_name or self.aufnahme:
            return
        self.einst.set("kamera", name)
        if self.kette:
            self.kette.anhalten()
            self.kette = None
        self.geraet_name = name
        self._kamera_waehlen()

    def neue_kette(self, art=None, ziel=None, ton_an=True):
        if art is None:
            art = "raster" if self.effekt_knopf.get_active() else "live"
        alt = self.kette
        if alt:
            pb = alt.bild()
            if pb is not None:
                self.standbild.setzen(pb)
                self.standbild.set_opacity(1)
                self.standbild.show()
            alt.anhalten()
        self.kette = None
        try:
            k = kamera.Kette(self.geraet, art=art, effekt=self.effekt, seite=self.seite, ziel=ziel, ton=ton_an)
        except (RuntimeError, GLib.Error) as e:
            self._leer_zeigen(_("Die Kamera lässt sich nicht starten."), str(e))
            return None
        k.connect("erstes-bild", self._erstes_bild)
        k.connect("fehler", self._kettenfehler)
        k.connect("fertig", self._video_fertig)
        for c in self.bildplatz.get_children():
            self.bildplatz.remove(c)
        w = k.sink.get_property("widget")
        w.set_hexpand(True)
        w.set_vexpand(True)
        self.bildplatz.pack_start(w, True, True, 0)
        w.show()
        self.kette = k
        self._ton_an = ton_an
        k.starten()
        if self._lade_uhr:
            GLib.source_remove(self._lade_uhr)
        self._lade_uhr = GLib.timeout_add(350, self._langsam)
        return k

    def _langsam(self):
        self._lade_uhr = None
        self._hinweis(_("Kamera wird eingeschaltet …"), rad=True)
        return False

    def _hinweis(self, text=None, rad=False):
        if not text:
            self.hinweis_rad.stop()
            self.hinweis.hide()
            return
        self.hinweis_text.set_text(text)
        self.hinweis_text.show()
        self.hinweis_rad.set_visible(rad)
        if rad:
            self.hinweis_rad.start()
        self.hinweis.show()

    def _erstes_bild(self, k):
        if k is not self.kette:
            return
        if self._lade_uhr:
            GLib.source_remove(self._lade_uhr)
            self._lade_uhr = None
        self._hinweis(None)
        if self.standbild.get_visible():
            ueberblenden(self.standbild, 0, 200, self.standbild.hide)
        if k.art == "video" and self.aufnahme:
            self.aufnahme_start = time.monotonic()      # die Uhr zählt ab dem ersten Bild
            ablage.video_miniatur_merken(self.aufnahme, k.bild())

    def _kettenfehler(self, k, text, art):
        if k is not self.kette:
            return
        if art == "ton" and k.art == "video" and self._ton_an:
            # Kein Mikrofon nutzbar: Video ohne Ton aufnehmen
            self.neue_kette("video", self.aufnahme, ton_an=False)
            return
        k.anhalten()
        self.kette = None
        if self.aufnahme:
            self._aufnahme_aufraeumen()
        if art == "belegt":
            self._leer_zeigen(_("Die Kamera wird gerade benutzt."),
                              _("Ein anderes Programm hat sie schon geöffnet. Schließe es und versuche es nochmal."),
                              neu=True)
        else:
            self._leer_zeigen(_("Die Kamera liefert kein Bild."), text, neu=True)

    # ================================================================== Leere Seite (keine Kamera)
    def _leerseite_bauen(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.get_style_context().add_class("leerseite")
        box.set_valign(Gtk.Align.CENTER)
        box.set_halign(Gtk.Align.CENTER)
        box.set_size_request(360, -1)
        bild = Gtk.Image.new_from_icon_name("boskoop-fotobox", Gtk.IconSize.DIALOG)
        bild.set_pixel_size(96)
        box.pack_start(bild, False, False, 6)
        self.leer_titel = Gtk.Label()
        self.leer_titel.get_style_context().add_class("titel")
        self.leer_text = Gtk.Label()
        self.leer_text.get_style_context().add_class("text")
        self.leer_text.set_line_wrap(True)
        self.leer_text.set_max_width_chars(46)
        self.leer_text.set_justify(Gtk.Justification.CENTER)
        box.pack_start(self.leer_titel, False, False, 0)
        box.pack_start(self.leer_text, False, False, 0)
        knoepfe = Gtk.Box(spacing=8)
        knoepfe.set_halign(Gtk.Align.CENTER)
        self.leer_knopf = Gtk.Button()
        self.leer_knopf.get_style_context().add_class("suggested-action")
        self.leer_knopf.connect("clicked", self._leer_knopf, 0)
        self.leer_knopf2 = Gtk.Button()
        self.leer_knopf2.connect("clicked", self._leer_knopf, 1)
        knoepfe.pack_start(self.leer_knopf, False, False, 0)
        knoepfe.pack_start(self.leer_knopf2, False, False, 0)
        self.leer_rad = Gtk.Spinner()
        self.leer_balken = Gtk.ProgressBar()
        self.leer_balken.set_size_request(300, -1)
        self.leer_balken.set_halign(Gtk.Align.CENTER)
        self.leer_balken.set_no_show_all(True)
        box.pack_start(knoepfe, False, False, 8)
        box.pack_start(self.leer_balken, False, False, 0)
        box.pack_start(self.leer_rad, False, False, 0)
        return box

    def _leer_zeigen(self, titel=None, text=None, neu=False, aktionen=None):
        """Seite ohne Bild. aktionen: [(Art, Knopftext)], höchstens zwei, der erste ist hervorgehoben."""
        self._hinweis(None)
        if self._lade_uhr:
            GLib.source_remove(self._lade_uhr)
            self._lade_uhr = None
        self.standbild.hide()
        if titel is None:
            titel, text = _("Keine Kamera gefunden"), _("Schließ eine Kamera an, dann geht es hier von selbst weiter.")
            zustand = self._befehl_zustand(ISIGHT)
            if zustand in ("fehlt", "laden"):
                titel = _("Die iSight-Kamera braucht noch ihre Firmware")
                text = _("Sie gehört Apple und steckt in Mac OS X. boskoop holt sie aus dem Mac OS X auf diesem Mac "
                         "oder, falls das schon gelöscht ist, aus Apples altem Update. Dafür ist einmal dein "
                         "Passwort nötig.")
                aktionen = [("isight", _("iSight einschalten"))]
            elif self._befehl_zustand(FACETIME) == "fehlt":
                titel = _("Die FaceTime-Kamera ist noch nicht eingerichtet")
                text = _("boskoop richtet den Treiber ein und holt die Firmware von Apple (etwa 18 MB).")
                aktionen = [("facetime", _("Kamera einrichten …"))]
        elif neu and not aktionen:
            aktionen = [("neu", _("Nochmal versuchen"))]
        self.leer_aktionen = aktionen or []
        self.leer_titel.set_text(titel)
        self.leer_text.set_text(text or "")
        self.leer_text.set_visible(bool(text))
        for i, k in enumerate((self.leer_knopf, self.leer_knopf2)):
            if i < len(self.leer_aktionen):
                k.set_label(self.leer_aktionen[i][1])
                k.show()
            else:
                k.hide()
            k.set_sensitive(True)
        self.leer_rad.stop()
        self.leer_rad.hide()
        self.leer_balken.hide()
        self.stapel.set_visible_child_name("leer")
        self._knoepfe_aktualisieren()

    @staticmethod
    def _befehl_zustand(befehl):
        if not os.access(befehl, os.X_OK):
            return ""
        try:
            return subprocess.run([befehl, "status"], capture_output=True, text=True, timeout=5).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""

    def _leer_knopf(self, _k, i):
        art = self.leer_aktionen[i][0] if i < len(self.leer_aktionen) else None
        if art == "neu":
            self._kamera_waehlen()
        elif art == "facetime":
            try:
                subprocess.Popen(["boskoop-kamera-fenster"])
            except OSError:
                pass
        elif art == "isight":
            self._isight_befehl(["einrichten"])
        elif art == "apple":
            self._isight_befehl(["laden"])
        elif art == "datei":
            self._datei_waehlen()

    def _apple_anbieten(self, text=None):
        self._leer_zeigen(_("Kein Mac OS X mehr auf diesem Mac"), text or _(
            "Dann holt boskoop die Firmware aus Apples altem Mac-OS-X-Update. Das sind rund 760 MB Download, "
            "danach wird alles wieder gelöscht. Je nach Internet dauert das 5 bis 20 Minuten. Hast du die Datei "
            "„AppleUSBVideoSupport“ von einer Sicherung, geht es auch damit."),
            aktionen=[("apple", _("Von Apple laden")), ("datei", _("Datei auswählen …"))])

    def _isight_befehl(self, argumente):
        """pkexec boskoop-isight ... ausführen, Fortschritt aus den Ausgabezeilen zeigen."""
        for k in (self.leer_knopf, self.leer_knopf2):
            k.hide()
        self.leer_rad.show()
        self.leer_rad.start()
        self.leer_text.set_text(_("Firmware wird gesucht …") if argumente[0] == "einrichten"
                                else _("Verbindung zu Apple …"))
        try:
            p = Gio.Subprocess.new(["pkexec", ISIGHT] + argumente,
                                   Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE)
        except GLib.Error:
            self._leer_zeigen()
            return
        self._isight_ausgabe = []
        strom = Gio.DataInputStream.new(p.get_stdout_pipe())
        strom.read_line_async(GLib.PRIORITY_DEFAULT, None, self._isight_zeile, (p, strom, argumente[0]))

    def _isight_zeile(self, strom, res, daten):
        p, _s, art = daten
        try:
            zeile, _n = strom.read_line_finish_utf8(res)
        except GLib.Error:
            zeile = None
        if zeile is None:
            p.wait_async(None, self._isight_fertig, art)
            return
        teile = zeile.split()
        if teile[:1] == ["laden"] and len(teile) == 3:
            geladen, gesamt = int(teile[1]), max(1, int(teile[2]))
            self.leer_rad.hide()
            self.leer_balken.show()
            self.leer_balken.set_fraction(geladen / gesamt)
            self.leer_text.set_text(_("Apples Update wird geladen: %d von %d MB") % (geladen >> 20, gesamt >> 20))
        elif teile[:1] == ["suchen"]:
            self.leer_balken.hide()
            self.leer_rad.show()
            self.leer_text.set_text(_("Firmware wird herausgesucht …"))
        elif teile[:1] == ["installieren"]:
            self.leer_text.set_text(_("7-Zip wird nachgeladen …"))
        elif zeile.strip() and teile[0] not in ("quelle", "fehler"):
            self._isight_ausgabe.append(zeile.strip())
        strom.read_line_async(GLib.PRIORITY_DEFAULT, None, self._isight_zeile, daten)

    def _isight_fertig(self, p, res, art):
        try:
            p.wait_finish(res)
        except GLib.Error:
            pass
        rc = p.get_exit_status()
        aus = " ".join(self._isight_ausgabe)
        self.leer_rad.stop()
        self.leer_balken.hide()
        if rc == 0:
            self.leer_rad.hide()
            self.leer_text.set_text(aus or _("Die iSight-Kamera ist eingeschaltet."))
            GLib.timeout_add(1500, self._kamera_waehlen)
            return
        if rc in (126, 127):        # Passwort abgebrochen
            self._leer_zeigen()
            return
        if rc == 2:                 # kein Mac OS X auf dem Mac
            self._apple_anbieten()
            return
        if rc == 3:                 # ausgewählte Datei passt nicht
            self._apple_anbieten(aus)
            return
        self._leer_zeigen(_("Das hat nicht geklappt"), aus or None,
                          aktionen=[("apple", _("Nochmal versuchen")), ("datei", _("Datei auswählen …"))])

    def _datei_waehlen(self):
        d = Gtk.FileChooserNative.new(_("Datei „AppleUSBVideoSupport“ auswählen"), self,
                                      Gtk.FileChooserAction.OPEN, _("Auswählen"), _("Abbrechen"))
        if d.run() == Gtk.ResponseType.ACCEPT:
            self._isight_befehl(["einrichten", d.get_filename()])
        d.destroy()

    # ================================================================== Effekte
    def _raster_bauen(self):
        rahmen = Gtk.AspectFrame(ratio=kamera.ZELLE_B / kamera.ZELLE_H, obey_child=False)
        rahmen.set_shadow_type(Gtk.ShadowType.NONE)
        over = Gtk.Overlay()
        rahmen.add(over)
        self.felder_gitter = Gtk.Grid(row_homogeneous=True, column_homogeneous=True)
        over.add(self.felder_gitter)
        self.felder = []
        for i in range(9):
            b = Gtk.Button()
            b.get_style_context().add_class("feld")
            lab = Gtk.Label()
            lab.set_valign(Gtk.Align.END)
            lab.set_halign(Gtk.Align.CENTER)
            b.add(lab)
            b.connect("clicked", self._feld_gewaehlt, i)
            self.felder_gitter.attach(b, i % 3, i // 3, 1, 1)
            self.felder.append((b, lab))
        self.pfeil_zurueck = Gtk.Button.new_from_icon_name("go-previous-symbolic", Gtk.IconSize.BUTTON)
        self.pfeil_weiter = Gtk.Button.new_from_icon_name("go-next-symbolic", Gtk.IconSize.BUTTON)
        for p, halign, schritt in ((self.pfeil_zurueck, Gtk.Align.START, -1), (self.pfeil_weiter, Gtk.Align.END, 1)):
            p.get_style_context().add_class("seitenpfeil")
            p.set_halign(halign)
            p.set_valign(Gtk.Align.CENTER)
            p.set_margin_start(8)
            p.set_margin_end(8)
            p.connect("clicked", lambda _b, s=schritt: self.seite_wechseln(s))
            over.add_overlay(p)
        return rahmen

    def _raster_beschriften(self):
        titel, felder = effekte.SEITEN[self.seite]
        for (b, lab), (k, n, _b) in zip(self.felder, felder):
            lab.set_text(n)
            b.set_sensitive(effekte.verfuegbar(k))
            b.set_tooltip_text(None if effekte.verfuegbar(k) else _("Dafür fehlt gstreamer1.0-plugins-bad"))
            ctx = b.get_style_context()
            (ctx.add_class if k == self.effekt else ctx.remove_class)("aktiv")
        self.pfeil_zurueck.set_sensitive(self.seite > 0)
        self.pfeil_weiter.set_sensitive(self.seite < len(effekte.SEITEN) - 1)

    def _effekte_umschalten(self, knopf):
        an = knopf.get_active()
        if an:
            for i, (_t, felder) in enumerate(effekte.SEITEN):
                if any(k == self.effekt for k, _n, _b in felder) and self.effekt != "normal":
                    self.seite = i
            self._raster_beschriften()
            self.raster.show()
        else:
            self.raster.hide()
        self.app.aktion_status("effekte", an)
        if self.kette or self.stapel.get_visible_child_name() == "kamera":
            self.neue_kette()
        self._knoepfe_aktualisieren()

    def seite_wechseln(self, schritt):
        s = max(0, min(len(effekte.SEITEN) - 1, self.seite + schritt))
        if s != self.seite:
            self.seite = s
            self._raster_beschriften()
            self.neue_kette("raster")

    def _feld_gewaehlt(self, _b, i):
        self.effekt_waehlen(effekte.SEITEN[self.seite][1][i][0])
        self.effekt_knopf.set_active(False)

    def effekt_waehlen(self, kennung):
        self.effekt = kennung
        self.einst.set("effekt", kennung)
        if self.kette and self.kette.art != "raster":
            self.kette.effekt_setzen(kennung)

    # ================================================================== Aufnehmen
    def _modus_gewaehlt(self, knopf, k):
        if not knopf.get_active():
            return
        self.modus = k
        self.einst.set("modus", k)
        self.ausloeser_bild.set_from_icon_name(
            "camera-video-symbolic" if k == "video" else "camera-photo-symbolic", Gtk.IconSize.LARGE_TOOLBAR)
        self.ausloeser.set_tooltip_text({"foto": _("Foto aufnehmen (⌘T)"), "vier": _("Vier Fotos aufnehmen (⌘T)"),
                                         "video": _("Video aufnehmen (⌘T)")}[k])

    def _knoepfe_aktualisieren(self):
        kamera_da = self.stapel.get_visible_child_name() != "leer"
        self.ausloeser.set_sensitive(kamera_da and (not self.beschaeftigt or bool(self.aufnahme)))
        for b in self.modus_knoepfe.values():
            b.set_sensitive(not self.beschaeftigt and not self.aufnahme)
        self.effekt_knopf.set_sensitive(kamera_da and not self.beschaeftigt and not self.aufnahme)

    def ausloesen(self):
        if self.aufnahme:
            self._video_beenden()
            return
        if self.beschaeftigt or not self.kette:
            return
        if self.stapel.get_visible_child_name() == "foto":
            self.zur_kamera()
        if self.effekt_knopf.get_active():
            self.effekt_knopf.set_active(False)
        self.beschaeftigt = True
        self._knoepfe_aktualisieren()
        weiter = {"foto": self._foto, "vier": self._vier, "video": self._video_starten}[self.modus]
        if self.einst.get("countdown", True):
            self._countdown(3, weiter)
        else:
            weiter()

    def _countdown(self, n, weiter):
        if n == 0:
            self.zahl.hide()
            weiter()
            return False
        self.zahl.set_text(str(n))
        self.zahl.show()
        ton("message")
        GLib.timeout_add(1000, self._countdown, n - 1, weiter)
        return False

    def _blitzen(self, danach):
        """Bildschirm kurz weiß (leuchtet das Gesicht aus), dabei das Bild holen."""
        if not self.einst.get("blitz", True):
            ton("camera-shutter")
            danach()
            return
        self.blitz.set_opacity(1)
        self.blitz.show()

        def holen():
            ton("camera-shutter")
            danach()
            ueberblenden(self.blitz, 0, 260, self.blitz.hide)
            return False
        GLib.timeout_add(170, holen)

    def _bild_sichern(self, pb, zusatz=""):
        """Platte voll oder Ordner weg: sagen, statt mit weißem Bildschirm und totem Auslöser stehen zu bleiben."""
        try:
            p = ablage.sichern(self.einst, pb, zusatz)
        except (OSError, GLib.Error) as e:
            print("Knipskiste:", e)
            self._hinweis(_("Das Bild konnte nicht gesichert werden."))
            GLib.timeout_add(4000, lambda: self._hinweis(None))
            return
        self._neu_im_streifen(p)

    def _foto(self):
        def holen():
            pb = self.kette.bild() if self.kette else None
            if pb:
                self._bild_sichern(pb)
            self.beschaeftigt = False
            self._knoepfe_aktualisieren()
        self._blitzen(holen)

    def _vier(self, bilder=None):
        bilder = bilder if bilder is not None else []

        def holen():
            pb = self.kette.bild() if self.kette else None
            if pb:
                bilder.append(pb)
            if len(bilder) < 4 and self.kette:
                GLib.timeout_add(900, lambda: self._vier(bilder) and False)
                return
            if bilder:
                self._bild_sichern(ablage.streifen(bilder), _(" (Fotostreifen)"))
            self.beschaeftigt = False
            self._knoepfe_aktualisieren()
        self._blitzen(holen)

    def _video_starten(self):
        try:
            self.aufnahme = ablage.neuer_name(self.einst, kamera.endung())
        except OSError as e:
            print("Knipskiste:", e)
            self.aufnahme = None
        self.aufnahme_start = time.monotonic()
        if self.aufnahme is None or self.neue_kette("video", self.aufnahme) is None:
            self.aufnahme = None
            self.beschaeftigt = False
            self._knoepfe_aktualisieren()
            return
        ton("camera-shutter")
        self.ausloeser.get_style_context().add_class("laeuft")
        self.ausloeser_bild.set_from_icon_name("media-playback-stop-symbolic", Gtk.IconSize.LARGE_TOOLBAR)
        self.ausloeser.set_tooltip_text(_("Aufnahme beenden (⌘T)"))
        self.uhr.set_text("0:00")
        self.uhr.show()
        GLib.timeout_add(500, self._uhr_stellen)
        self._knoepfe_aktualisieren()

    def _uhr_stellen(self):
        if not self.aufnahme:
            return False
        s = int(time.monotonic() - self.aufnahme_start)
        self.uhr.set_text("● %d:%02d" % (s // 60, s % 60))
        return True

    def _video_beenden(self):
        if not self.kette or self.kette.art != "video":
            return
        self.ausloeser.set_sensitive(False)
        self._hinweis(_("Video wird gesichert …"), rad=True)
        self.kette.aufnahme_beenden()

    def _video_fertig(self, k, pfad):
        if k is not self.kette:
            return
        self._hinweis(None)
        self.kette = None
        fertig = self.aufnahme
        self._aufnahme_aufraeumen()
        self.neue_kette("live")
        if fertig and os.path.exists(fertig) and os.path.getsize(fertig) > 0:
            self._neu_im_streifen(fertig)

    def _aufnahme_aufraeumen(self):
        self.aufnahme = None
        self.beschaeftigt = False
        self.uhr.hide()
        self.ausloeser.get_style_context().remove_class("laeuft")
        self._modus_gewaehlt(self.modus_knoepfe[self.modus], self.modus)
        self._knoepfe_aktualisieren()

    # ================================================================== Streifen und Auswahl
    def _streifen_auffrischen(self, nur_wenn_anders=False):
        liste = ablage.eintraege(self.einst)
        if nur_wenn_anders and liste == getattr(self, "_liste", None):
            return False
        self._liste = liste
        for c in self.streifen.get_children():
            c.destroy()
        if not liste:
            lab = Gtk.Label(label=_("Deine Fotos und Videos erscheinen hier. Sie liegen im Ordner „Bilder › %s“.")
                            % os.path.basename(ablage.ordner(self.einst)))
            lab.get_style_context().add_class("leer")
            self.streifen.pack_start(lab, False, False, 0)
            lab.show()
            return False
        knoepfe = []
        for pfad, ist_video in liste:
            b = Gtk.Button()
            b.set_tooltip_text(os.path.basename(pfad))
            platz = Gtk.Overlay()
            img = Gtk.Image.new_from_icon_name("camera-video-symbolic" if ist_video else "image-x-generic-symbolic",
                                               Gtk.IconSize.DND)
            img.set_size_request(84, 64)
            platz.add(img)
            if ist_video:
                f = Gtk.Image.new_from_icon_name("media-playback-start-symbolic", Gtk.IconSize.MENU)
                f.set_halign(Gtk.Align.START)
                f.set_valign(Gtk.Align.END)
                f.get_style_context().add_class("pille")
                platz.add_overlay(f)
            b.add(platz)
            b.connect("clicked", self._gewaehlt, pfad, ist_video)
            b.connect("button-press-event", self._streifen_klick, pfad)
            if pfad == self.gewaehlt:
                b.get_style_context().add_class("gewaehlt")
            self.streifen.pack_start(b, False, False, 0)
            knoepfe.append((img, pfad, ist_video))
        self.streifen.show_all()

        def laden():          # Miniaturen nach und nach, das Fenster bleibt flüssig
            if not knoepfe:
                return False
            img, pfad, ist_video = knoepfe.pop(0)
            pb = ablage.miniatur(pfad, ist_video, 64)
            if pb is not None and img.get_parent() is not None:
                img.set_from_pixbuf(pb)
                img.set_size_request(-1, -1)
            return True
        GLib.idle_add(laden)
        return False

    def _neu_im_streifen(self, pfad):
        self._streifen_auffrischen()
        adj = self.rollen.get_hadjustment()
        if adj:
            adj.set_value(0)

    def _gewaehlt(self, _b, pfad, ist_video):
        if ist_video:
            self.gewaehlt = pfad
            self.oeffnen()
            return
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file(pfad)
            pb = pb.apply_embedded_orientation() or pb
        except GLib.Error:
            return
        self.gewaehlt = pfad
        self.fotoflaeche.setzen(pb)
        for c in self.streifen.get_children():
            ctx = c.get_style_context()
            (ctx.add_class if c.get_tooltip_text() == os.path.basename(pfad) else ctx.remove_class)("gewaehlt")
        self.stapel.set_visible_child_name("foto")
        self.app.aktion_aktiv("auswahl", True)

    def _streifen_klick(self, b, ev, pfad):
        if ev.type == Gdk.EventType.BUTTON_PRESS and ev.button == 3:
            self.gewaehlt = pfad
            m = Gtk.Menu()
            for text, f in ((_("Öffnen"), self.oeffnen), (_("In Spürnase zeigen"), self.zeigen),
                            (_("In den Papierkorb legen"), self.loeschen)):
                i = Gtk.MenuItem(label=text)
                i.connect("activate", lambda *_a, f=f: f())
                m.append(i)
            m.show_all()
            m.attach_to_widget(b, None)
            m.popup_at_pointer(ev)
            return True
        if ev.type == Gdk.EventType._2BUTTON_PRESS and ev.button == 1:
            self.gewaehlt = pfad
            self.oeffnen()
            return True
        return False

    def zur_kamera(self, *a):
        self.gewaehlt = None
        for c in self.streifen.get_children():
            c.get_style_context().remove_class("gewaehlt")
        self.app.aktion_aktiv("auswahl", False)
        if self.kette or self.geraet_name:
            self.stapel.set_visible_child_name("kamera")
        else:
            self._leer_zeigen()

    def oeffnen(self):
        if self.gewaehlt:
            try:
                Gtk.show_uri_on_window(self, Gio.File.new_for_path(self.gewaehlt).get_uri(), Gdk.CURRENT_TIME)
            except GLib.Error:
                pass

    def zeigen(self):
        if not self.gewaehlt:
            return
        uri = Gio.File.new_for_path(self.gewaehlt).get_uri()
        try:
            Gio.bus_get_sync(Gio.BusType.SESSION, None).call_sync(
                "org.freedesktop.FileManager1", "/org/freedesktop/FileManager1", "org.freedesktop.FileManager1",
                "ShowItems", GLib.Variant("(ass)", ([uri], "")), None, Gio.DBusCallFlags.NONE, 3000, None)
        except GLib.Error:
            Gtk.show_uri_on_window(self, Gio.File.new_for_path(os.path.dirname(self.gewaehlt)).get_uri(),
                                   Gdk.CURRENT_TIME)

    def loeschen(self):
        if not self.gewaehlt:
            return
        if ablage.in_papierkorb(self.gewaehlt):
            ton("trash-empty")
            war_foto = self.stapel.get_visible_child_name() == "foto"
            self.gewaehlt = None
            self._streifen_auffrischen()
            if war_foto:
                self.zur_kamera()

    # ================================================================== Tasten, Schließen
    def _taste(self, w, ev):
        if ev.keyval == Gdk.KEY_Escape:
            if self.effekt_knopf.get_active():
                self.effekt_knopf.set_active(False)
                return True
            if self.stapel.get_visible_child_name() == "foto":
                self.zur_kamera()
                return True
        if self.effekt_knopf.get_active() and ev.keyval in (Gdk.KEY_Left, Gdk.KEY_Right):
            self.seite_wechseln(-1 if ev.keyval == Gdk.KEY_Left else 1)
            return True
        if ev.keyval == Gdk.KEY_space and not (ev.state & Gdk.ModifierType.CONTROL_MASK) \
                and not isinstance(self.get_focus(), Gtk.Button):
            self.ausloesen()
            return True
        return False

    def _schliessen(self, *a):
        b, h = self.get_size()
        self.einst.set("groesse", [b, h])
        if self.aufnahme and self.kette:
            # Video noch sauber abschließen, dann zu
            self.hide()
            self.kette.connect("fertig", lambda *x: self.destroy())
            self.kette.aufnahme_beenden()
            return True
        if self.kette:
            self.kette.anhalten()
            self.kette = None
        return False


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.boskoop.Knipskiste", flags=Gio.ApplicationFlags.FLAGS_NONE)
        GLib.set_application_name(NAME)
        GLib.set_prgname("boskoop-fotobox")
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

    # ------------------------------------------------------------------ Menüs
    def _aktion(self, name, f, tasten=None, zustand=None):
        if zustand is None:
            a = Gio.SimpleAction.new(name, None)
            a.connect("activate", lambda *x: f())
        else:
            a = Gio.SimpleAction.new_stateful(name, None, GLib.Variant("b", zustand))
            a.connect("change-state", f)
        self.add_action(a)
        if tasten:
            self.set_accels_for_action("app." + name, tasten)
        return a

    def _aktionen(self):
        fe = lambda: self.fenster  # noqa: E731
        self._aktion("ueber", self._ueber)
        self._aktion("beenden", self._beenden, ["<Primary>q"])
        self._aktion("ausloesen", lambda: fe().ausloesen(), ["<Primary>t"])
        self._aktion("ordner", self._ordner_zeigen)
        self._aktion("oeffnen", lambda: fe().oeffnen(), ["<Primary>o"])
        self._aktion("zeigen", lambda: fe().zeigen(), ["<Primary><Shift>r"])
        self._aktion("loeschen", lambda: fe().loeschen(), ["<Primary>BackSpace"])
        for n in ("oeffnen", "zeigen", "loeschen"):
            self.lookup_action(n).set_enabled(False)
        self._aktion("effekte", self._effekte_schalten, ["<Primary>e"], False)
        self._aktion("normal", lambda: fe().effekt_waehlen("normal"), ["<Primary><Shift>n"])
        self._aktion("blitz", self._schalter("blitz"), None, self.einst.get("blitz", True))
        self._aktion("countdown", self._schalter("countdown"), None, self.einst.get("countdown", True))
        a = Gio.SimpleAction.new_stateful("kamera", GLib.VariantType.new("s"), GLib.Variant("s", ""))
        a.connect("change-state", self._kamera_gewaehlt)
        self.add_action(a)
        for k, t in (("foto", "1"), ("vier", "2"), ("video", "3")):
            self._aktion("modus-" + k, lambda k=k: fe().modus_knoepfe[k].set_active(True), ["<Primary>" + t])
        self._aktion("fenster-zu", lambda: fe().close(), ["<Primary>w"])
        self._aktion("minimieren", lambda: fe().iconify(), ["<Primary>m"])

    def _schalter(self, schluessel):
        def f(a, v):
            a.set_state(v)
            self.einst.set(schluessel, v.get_boolean())
        return f

    def _effekte_schalten(self, a, v):
        if self.fenster:
            self.fenster.effekt_knopf.set_active(v.get_boolean())

    def aktion_status(self, name, an):
        a = self.lookup_action(name)
        if a and a.get_state().get_boolean() != an:
            a.set_state(GLib.Variant("b", an))

    def aktion_aktiv(self, gruppe, an):
        for n in ("oeffnen", "zeigen", "loeschen"):
            self.lookup_action(n).set_enabled(an)

    def _kamera_gewaehlt(self, a, v):
        a.set_state(v)
        if self.fenster and v.get_string():
            self.fenster.kamera_wechseln(v.get_string())

    def kameras_im_menue(self, namen, aktiv):
        self.kamera_menue.remove_all()
        for n in namen:
            self.kamera_menue.append(n, "app.kamera::" + n)
        self.lookup_action("kamera").set_state(GLib.Variant("s", aktiv))

    def _menue(self):
        m = Gio.Menu()
        prog = Gio.Menu()
        prog.append(_("Über die Knipskiste"), "app.ueber")
        prog.append(_("Knipskiste beenden"), "app.beenden")
        m.append_submenu(NAME, prog)
        ablage_m = Gio.Menu()
        ablage_m.append(_("Aufnehmen"), "app.ausloesen")
        a2 = Gio.Menu()
        a2.append(_("Öffnen"), "app.oeffnen")
        a2.append(_("In Spürnase zeigen"), "app.zeigen")
        a2.append(_("Ordner mit allen Aufnahmen"), "app.ordner")
        ablage_m.append_section(None, a2)
        a3 = Gio.Menu()
        a3.append(_("In den Papierkorb legen"), "app.loeschen")
        ablage_m.append_section(None, a3)
        m.append_submenu(_("Ablage"), ablage_m)
        dar = Gio.Menu()
        dar.append(_("Effekte zeigen"), "app.effekte")
        dar.append(_("Effekt ausschalten"), "app.normal")
        d2 = Gio.Menu()
        d2.append(_("Ein Foto"), "app.modus-foto")
        d2.append(_("Fotostreifen (4 Fotos)"), "app.modus-vier")
        d2.append(_("Video"), "app.modus-video")
        dar.append_section(None, d2)
        m.append_submenu(_("Darstellung"), dar)
        kam = Gio.Menu()
        self.kamera_menue = Gio.Menu()
        kam.append_section(None, self.kamera_menue)
        k2 = Gio.Menu()
        k2.append(_("Bildschirmblitz"), "app.blitz")
        k2.append(_("Countdown (3 Sekunden)"), "app.countdown")
        kam.append_section(None, k2)
        m.append_submenu(_("Kamera"), kam)
        fen = Gio.Menu()
        fen.append(_("Im Dock ablegen"), "app.minimieren")
        fen.append(_("Fenster schließen"), "app.fenster-zu")
        m.append_submenu(_("Fenster"), fen)
        return m

    def _ordner_zeigen(self):
        o = ablage.ordner(self.einst)
        os.makedirs(o, exist_ok=True)
        Gtk.show_uri_on_window(self.fenster, Gio.File.new_for_path(o).get_uri(), Gdk.CURRENT_TIME)

    def _ueber(self):
        d = Gtk.AboutDialog(transient_for=self.fenster, modal=True)
        d.set_program_name(NAME)
        d.set_logo_icon_name("boskoop-fotobox")
        d.set_comments(_("Fotos und Videos mit lustigen Effekten, wie Photo Booth am Mac. Teil von boskoop."))
        d.set_website("https://github.com/miccitant/boskoop")
        d.set_license_type(Gtk.License.GPL_3_0)
        d.run()
        d.destroy()

    def _beenden(self):
        if self.fenster and self.fenster._schliessen():
            return
        self.quit()


def main():
    return App().run(None)
