"""Sofakino: Filme, Musik und Fotos im Vollbild, groß genug fürs Sofa, bedient mit sechs Tasten.

Steuerung überall gleich: hoch/runter wählt, Mitte öffnet, Menü geht zurück. Das können die alte Apple-Fernbedienung,
die Pfeiltasten mit ↩ und esc und die Maus."""
import os
import random
import shutil
import sys
import time

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkX11", "3.0")
from gi.repository import Gtk, Gdk, GdkX11, Gio, GLib  # noqa: E402,F401

from .text import _, NAME, zeit, sprache  # noqa: E402
from . import bibliothek as bib  # noqa: E402
from .fernbedienung import Fernbedienung, AUS  # noqa: E402
from .leinwand import Leinwand, Seite, Eintrag, im_faden, bild_laden  # noqa: E402
from .mpris import Mpris, Wach  # noqa: E402
from .mpv import Mpv, MpvFehlt  # noqa: E402

FOTO_DAUER = 6
S_FILM = "io.github.celluloid_player.Celluloid|celluloid|video-x-generic"
S_MUSIK = "org.gnome.Rhythmbox3|rhythmbox|audio-x-generic"
S_FOTO = "org.gnome.Shotwell|shotwell|image-x-generic"
S_ORDNER = "folder"

TASTEN = {"Up": "hoch", "KP_Up": "hoch", "Down": "runter", "KP_Down": "runter", "Left": "links", "KP_Left": "links",
          "Right": "rechts", "KP_Right": "rechts", "Return": "ok", "KP_Enter": "ok", "space": "spielen",
          "Escape": "menue", "BackSpace": "menue", "XF86MenuKB": "menue", "XF86AudioPlay": "spielen",
          "XF86AudioPause": "spielen", "XF86Forward": "rechts", "XF86AudioNext": "rechts", "XF86Back": "links",
          "XF86AudioPrev": "links"}


def bester_bildschirm(anzeige):
    """Der Fernseher, wenn einer dranhängt: der größte Bildschirm; bei unglaubwürdiger Größe (viele Fernseher melden
    Unsinn) gilt ein angesteckter als größer als der eingebaute."""
    def rang(i):
        m = anzeige.get_monitor(i)
        name = (m.get_model() or "").upper()
        innen = name.startswith(("EDP", "LVDS", "DSI"))
        b, h = m.get_width_mm(), m.get_height_mm()
        return b * h if b >= 200 and h >= 120 else (1 if innen else 10 ** 8), m.is_primary()
    return max(range(anzeige.get_n_monitors()), key=rang)


class Kino(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=NAME)
        self.set_icon_name("boskoop-kino")
        self.set_decorated(False)
        self.stand = bib.Stand()
        self.wach = Wach()
        self.seiten = []
        self.art = None                    # was der Spieler gerade hat: None, "film", "musik"
        self.film = None                   # Pfad
        self.lieder, self.lieder_name = [], ""
        self.fotos, self.foto_i, self.foto_an, self.foto_uhr, self.foto_lauf = [], 0, True, None, 0
        self.mpv = None
        self.pausiert = False
        self.gespult = False
        self.gedrueckt = {}                # Taste -> seit wann
        self.letzt_wdh = 0
        self.osd_bis = 0
        self.takt = None
        self.gesichert = 0
        self.maus_uhr = None
        self.bibliothek = None

        self.stapel = Gtk.Stack()
        self.stapel.set_transition_type(Gtk.StackTransitionType.NONE)
        self.add(self.stapel)
        self.lw = Leinwand(self)
        self.lw.connect("button-press-event", self._klick)
        self.lw.connect("motion-notify-event", self._maus)
        self.lw.connect("scroll-event", self._rad)
        self.stapel.add_named(self.lw, "bild")
        # Film: eigenes X-Fenster für mpv, darüber ein unsichtbares für die Maus
        self.schirm = Gtk.DrawingArea()
        self.schirm.connect("realize", self._schirm_echt)
        self.schirm.connect("draw", self._schwarz)
        kasten = Gtk.EventBox()
        kasten.set_above_child(True)
        kasten.set_visible_window(False)
        kasten.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK)
        kasten.connect("button-press-event", self._klick_film)
        kasten.connect("motion-notify-event", self._maus)
        kasten.add(self.schirm)
        self.stapel.add_named(kasten, "film")

        self.mpris = Mpris(self)
        self.fern = Fernbedienung(self.taste)
        self.connect("key-press-event", self._taste_runter)
        self.connect("key-release-event", self._taste_hoch)
        self.connect("notify::is-active", self._aktiv)
        self.connect("delete-event", lambda *_a: self.beenden())
        self.oeffnen(self.hauptseite())
        anzeige = Gdk.Display.get_default()
        if os.environ.get("BOSKOOP_KINO_FENSTER"):          # zum Testen: "1280x800"
            self.set_default_size(*map(int, os.environ["BOSKOOP_KINO_FENSTER"].split("x")))
        else:
            self.fullscreen_on_monitor(anzeige.get_default_screen(), bester_bildschirm(anzeige))
        self.show_all()
        self.stapel.set_visible_child_name("bild")
        self.lw.grab_focus()
        self._maus()
        GLib.timeout_add_seconds(20, lambda: (im_faden(bib.aufraeumen, lambda _e: None), False)[1])

    # ================================================================== Seiten
    def tiefe(self):
        return len(self.seiten)

    def hauptseite(self):
        laeuft = [Eintrag(_("Läuft gerade"), self.spieler_zeigen, symbol=S_MUSIK, pfeil=True,
                          bild=lambda: bib.cover(self.lieder[self._lied_nr()].pfad))] if self.art == "musik" else []
        return Seite(NAME, laeuft + [
            Eintrag(_("Filme"), self.filme, symbol=S_FILM, pfeil=True),
            Eintrag(_("Musik"), self.musik, symbol=S_MUSIK, pfeil=True),
            Eintrag(_("Fotos"), self.fotoseite, symbol=S_FOTO, pfeil=True),
            Eintrag(_("Beenden"), self.beenden, symbol="boskoop-kino"),
        ], symbol="boskoop-kino")

    def oeffnen(self, seite, lader=None):
        """Seite zeigen. lader: Generator-Funktion, die (im Hintergrund) Listen von Einträgen liefert, eine nach der
        anderen: das Schnelle ist gleich da, ein langsamer Server kommt nach."""
        self.seiten.append(seite)
        self.lw.zeigen("menue", seite, 1)
        self.stapel.set_visible_child_name("bild")
        if not lader:
            return
        seite.laedt = True

        def dazu(neu, fertig):
            seite.eintraege += neu
            if fertig:
                seite.laedt = False
            if self.seiten and self.seiten[-1] is seite and self.lw.szene == "menue":
                self.lw.gewaehlt()
                self.lw.bewegen()
            return False

        def lauf():
            try:
                for neu in lader():
                    GLib.idle_add(dazu, neu, False)
            finally:
                GLib.idle_add(dazu, [], True)
        im_faden(lauf, lambda _e: None)

    def zurueck(self):
        if len(self.seiten) <= 1:
            self.beenden()
            return
        self.seiten.pop()
        if len(self.seiten) == 1:          # "Läuft gerade" kommt und geht mit der Musik
            alt, neu = self.seiten[0], self.hauptseite()
            neu.wahl = max(0, min(len(neu.eintraege) - 1, alt.wahl + len(neu.eintraege) - len(alt.eintraege)))
            neu.balken = float(neu.wahl)
            self.seiten[0] = neu
        self.lw.zeigen("menue", self.seiten[-1], -1)

    def meldung(self, titel, text):
        self.oeffnen(Seite(titel, leer=text))

    # ------------------------------------------------------------------ Filme
    def filme(self):
        def lader():
            weiter = self.stand.angefangen()
            if weiter:
                yield [Eintrag(_("Weiterschauen"), lambda: self.oeffnen(Seite(
                    _("Weiterschauen"), [self._film_eintrag(p) for p in weiter], S_FILM)), unter=str(len(weiter)), symbol=S_FILM,
                    bild=lambda: bib.filmbild(weiter[0]), pfeil=True)]
            eigen = bib.eigener_ordner("film")
            if eigen:
                yield self._ordner_eintraege(eigen, "film")
            dl = bib.eigener_ordner("downloads")
            if dl and bib.enthaelt(dl, "film"):
                yield [self._ordner(dl, "film", _("Downloads"))]
            for name, p in bib.platten():
                if bib.enthaelt(p, "film"):
                    yield [self._ordner(p, "film", name)]
        self.oeffnen(Seite(_("Filme"), symbol=S_FILM, leer=_(
            "Hier ist noch nichts.\n\nLeg Filme in den Ordner „Videos“ oder steck eine Platte oder einen USB-Stick mit "
            "Filmen an.")), lader)

    def _ordner(self, pfad, art, name=None, unter=""):
        def auf():
            titel = name or bib.schoen(os.path.basename(pfad) + ".")

            def lader():
                if art == "musik":
                    lieder = bib.aus_dateien(bib.alle([pfad], "musik"))
                    if len(lieder) > 1:
                        yield [self._mischen(lieder, titel)]
                yield self._ordner_eintraege(pfad, art)
            self.oeffnen(Seite(titel, symbol={"film": S_FILM, "musik": S_MUSIK}[art], leer=_("Dieser Ordner ist leer.")),
                         lader)
        return Eintrag(name or bib.schoen(os.path.basename(pfad) + "."), auf, unter=unter, pfeil=True, symbol=S_ORDNER,
                       bild=lambda: bib.ordnerbild(pfad, art))

    def _ordner_eintraege(self, pfad, art):
        o, d = bib.inhalt(pfad, art)
        aus = [self._ordner(x, art) for x in o]
        if art == "film":
            return aus + [self._film_eintrag(x) for x in d]
        lieder = bib.aus_dateien(d)
        return aus + self._lieder(lieder, bib.schoen(os.path.basename(pfad) + "."))

    def _film_eintrag(self, pfad):
        def anteil():
            s = self.stand.holen(pfad)
            return s[0] / s[1] if s else None

        def los():
            s = self.stand.holen(pfad)
            if not s:
                self.film_starten(pfad)
                return
            self.oeffnen(Seite(bib.schoen(os.path.basename(pfad), True), [
                Eintrag(_("Weiter ab %s") % zeit(s[0]), lambda: self._film_aus_wahl(pfad, s[0]),
                        bild=lambda: bib.filmbild(pfad)),
                Eintrag(_("Von vorn"), lambda: self._film_aus_wahl(pfad, 0), bild=lambda: bib.filmbild(pfad))], S_FILM))
        return Eintrag(bib.schoen(os.path.basename(pfad), True), los, bild=lambda: bib.filmbild(pfad), symbol=S_FILM,
                       fortschritt=anteil)

    def _film_aus_wahl(self, pfad, ab):
        self.seiten.pop()             # danach geht es zurück in die Filmliste, nicht zur Frage
        self.film_starten(pfad, ab)

    # ------------------------------------------------------------------ Musik
    def musik(self):
        def lader():
            m = self.bibliothek = self.bibliothek or bib.rhythmbox()
            alle = m["titel"]
            if alle:
                interpreten = bib.gruppen(alle, "album_kuenstler")
                alben = bib.gruppen(alle, "album")
                titel = sorted(alle, key=lambda t: bib.zahlenrichtig(t.titel))
                aus = [self._mischen(alle, _("Alle Titel")),
                       Eintrag(_("Interpreten"), lambda: self.oeffnen(Seite(_("Interpreten"), [
                           self._interpret(n, ts) for n, ts in interpreten], S_MUSIK)), str(len(interpreten)),
                           symbol=S_MUSIK, pfeil=True),
                       Eintrag(_("Alben"), lambda: self.oeffnen(Seite(_("Alben"), [
                           self._album(n, ts, True) for n, ts in alben], S_MUSIK)), str(len(alben)), symbol=S_MUSIK,
                           pfeil=True)]
                if m["listen"]:
                    aus.append(Eintrag(_("Wiedergabelisten"), lambda: self.oeffnen(Seite(_("Wiedergabelisten"), [
                        self._album(n, ts) for n, ts in m["listen"]], S_MUSIK)), str(len(m["listen"])), symbol=S_MUSIK,
                        pfeil=True))
                aus.append(Eintrag(_("Alle Titel"), lambda: self.oeffnen(Seite(_("Alle Titel"), self._lieder(
                    titel, _("Alle Titel")), S_MUSIK)), str(len(titel)), symbol=S_MUSIK, pfeil=True))
                yield aus
            else:
                eigen = bib.eigener_ordner("musik")
                if eigen:
                    lieder = bib.aus_dateien(bib.alle([eigen], "musik"))
                    if len(lieder) > 1:
                        yield [self._mischen(lieder, _("Alle Titel"))]
                    yield self._ordner_eintraege(eigen, "musik")
            for name, p in bib.platten():
                if bib.enthaelt(p, "musik"):
                    yield [self._ordner(p, "musik", name)]
        self.oeffnen(Seite(_("Musik"), symbol=S_MUSIK, leer=_(
            "Hier ist noch nichts.\n\nLeg Musik in den Ordner „Musik“ oder steck eine Platte oder einen USB-Stick mit "
            "Musik an.")), lader)

    def _mischen(self, lieder, name):
        def los():
            neu = list(lieder)
            random.shuffle(neu)
            self.musik_starten(neu, 0, name)
        return Eintrag(_("Zufällige Wiedergabe"), los, symbol=S_MUSIK)

    def _lieder(self, lieder, name):
        return [Eintrag(t.titel, lambda i=i: self.musik_starten(lieder, i, name),
                        unter=t.kuenstler or (zeit(t.dauer) if t.dauer else ""), symbol=S_MUSIK,
                        bild=lambda t=t: bib.cover(t.pfad)) for i, t in enumerate(lieder)]

    def _album(self, name, lieder, mit_kuenstler=False):
        titel = name or _("Unbekanntes Album")
        return Eintrag(titel, lambda: self.oeffnen(Seite(titel, self._lieder(lieder, titel), S_MUSIK)),
                       unter=lieder[0].album_kuenstler if mit_kuenstler else str(len(lieder)), pfeil=True, symbol=S_MUSIK,
                       bild=lambda: bib.cover(lieder[0].pfad))

    def _interpret(self, name, lieder):
        titel = name or _("Unbekannter Interpret")

        def auf():
            alben = bib.gruppen(lieder, "album")
            eintraege = [self._mischen(lieder, titel)] if len(lieder) > 1 else []
            eintraege += [self._album(n, ts) for n, ts in alben]
            self.oeffnen(Seite(titel, eintraege, S_MUSIK))
        return Eintrag(titel, auf, unter=str(len(lieder)), pfeil=True, symbol=S_MUSIK,
                       bild=lambda: bib.cover(lieder[0].pfad))

    # ------------------------------------------------------------------ Fotos
    def fotoseite(self):
        def lader():
            eigen = bib.eigener_ordner("foto")
            if eigen:
                yield self._foto_eintraege(eigen, _("Alle Fotos"))
            for name, p in bib.platten():
                if bib.enthaelt(p, "foto"):
                    yield [self._foto_ordner(p, name)]
        self.oeffnen(Seite(_("Fotos"), symbol=S_FOTO, leer=_(
            "Hier ist noch nichts.\n\nLeg Fotos in den Ordner „Bilder“ oder steck eine Kamerakarte an.")), lader)

    def _foto_eintraege(self, pfad, alle_name):
        o, d = bib.inhalt(pfad, "foto")
        aus = []
        if o or d:
            aus = [Eintrag(alle_name, lambda: self.fotos_starten([pfad]), symbol=S_FOTO,
                           bild=lambda: bib.ordnerbild(pfad, "foto")),
                   Eintrag(_("Zufällige Diashow"), lambda: self.fotos_starten([pfad], True), symbol=S_FOTO)]
        return aus + [self._foto_ordner(x) for x in o]

    def _foto_ordner(self, pfad, name=None):
        titel = name or bib.schoen(os.path.basename(pfad) + ".")

        def auf():
            if any(bib.enthaelt(x, "foto", 1, 0.2) for x in bib._lesen(pfad)[0]):
                self.oeffnen(Seite(titel, symbol=S_FOTO), lambda: iter([self._foto_eintraege(pfad, _("Diashow"))]))
            else:
                self.fotos_starten([pfad])
        return Eintrag(titel, auf, symbol=S_ORDNER, pfeil=True, bild=lambda: bib.ordnerbild(pfad, "foto"))

    def fotos_starten(self, ordner, mischen=False):
        self.foto_lauf += 1
        lauf = self.foto_lauf

        def fertig(liste):
            if lauf != self.foto_lauf or not liste:
                return
            if mischen:
                random.shuffle(liste)
            self.fotos, self.foto_i, self.foto_an = liste, -1, True
            self.lw.foto_neu = self.lw.foto_alt = None
            self.lw.foto_text = ""
            self._foto_schritt(1)
        im_faden(lambda: bib.alle(ordner, "foto"), fertig)

    def _foto_schritt(self, richtung, versuche=0):
        """Nächstes Foto laden und erst zeigen, wenn es da ist; kaputte überspringen."""
        if self.foto_uhr:
            GLib.source_remove(self.foto_uhr)
            self.foto_uhr = None
        if not self.fotos:
            return
        self.foto_lauf += 1
        lauf = self.foto_lauf
        i = (self.foto_i + richtung) % len(self.fotos)
        a = self.lw.get_allocation()
        kante = max(a.width, a.height) * self.lw.get_scale_factor()

        def fertig(pb):
            if lauf != self.foto_lauf:
                return
            self.foto_i = i
            if pb is None:
                if versuche < min(50, len(self.fotos)):
                    self._foto_schritt(richtung, versuche + 1)
                else:
                    self.fotos_ende()
                return
            if self.lw.szene != "foto":
                self.lw.zeigen("foto")
            self.lw.foto_zeigen(pb)
            self._foto_planen()
            self._zustand()
        im_faden(lambda: bild_laden(self.fotos[i], kante), fertig)

    def _foto_planen(self):
        if self.foto_uhr:
            GLib.source_remove(self.foto_uhr)
            self.foto_uhr = None
        if self.foto_an and len(self.fotos) > 1:
            def weiter():
                self.foto_uhr = None
                self._foto_schritt(1)
                return False
            self.foto_uhr = GLib.timeout_add_seconds(FOTO_DAUER, weiter)

    def fotos_ende(self):
        self.foto_lauf += 1
        self.fotos = []
        if self.foto_uhr:
            GLib.source_remove(self.foto_uhr)
            self.foto_uhr = None
        if self.lw.szene == "foto":
            self.lw.zeigen("menue", self.seiten[-1], -1)
        self.lw.foto_neu = self.lw.foto_alt = None
        self._zustand()

    def _foto_pause(self):
        self.foto_an = not self.foto_an
        self.lw.foto_text = "" if self.foto_an else _("Pause  ·  %d von %d") % (self.foto_i + 1, len(self.fotos))
        self._foto_planen()
        self.lw.queue_draw()
        self._zustand()

    # ================================================================== Spieler
    def _schirm_echt(self, w):
        w.get_window().ensure_native()

    @staticmethod
    def _schwarz(_w, cr):
        cr.set_source_rgb(0, 0, 0)
        cr.paint()
        return True

    def spieler(self):
        if self.mpv is None:
            self.schirm.realize()
            self.get_display().sync()          # mpv spricht selbst mit dem X-Server: der muss das Fenster schon kennen
            spr = sprache()
            lang = {"de": "de,deu,ger", "en": "en,eng"}.get(spr, spr)
            try:
                extra = {"ao": "null"} if os.environ.get("BOSKOOP_KINO_STUMM") else {}      # nur zum Testen
                self.mpv = Mpv(self._ereignis, wid=self.schirm.get_window().get_xid(), config="no", terminal="no",
                               load_scripts="no", ytdl="no", osc="no", input_default_bindings="no",
                               input_vo_keyboard="no", input_cursor="no", input_media_keys="no", idle="yes",
                               force_window="no", keep_open="no", vo="gpu,xv,x11,", profile="fast", hwdec="auto-safe",
                               sub_auto="fuzzy", audio_display="no", osd_level="0", alang=lang, slang=lang,
                               subs_with_matching_audio="no", audio_client_name=NAME, title=NAME,
                               load_unsafe_playlists="no", ordered_chapters="no", prefetch_playlist="yes", **extra)
            except MpvFehlt as e:
                print("boskoop-kino: libmpv:", e, file=sys.stderr)
                self.meldung(NAME, _("Der Filmspieler (libmpv) lässt sich nicht starten. Meist hilft ein Softwareupdate."))
                return None
        return self.mpv

    def film_starten(self, pfad, ab=0):
        if not self.spieler():
            return
        self._musik_ende(False)
        self.mpris.andere_anhalten()
        self.art, self.film, self.pausiert = "film", pfad, False
        self.lw.spieler = None
        self.stapel.set_visible_child_name("film")
        # Das Bildfenster von mpv bleibt ab dem ersten Film offen. Beim Schließen setzt mpv die X-Fehlerbehandlung von GTK
        # zurück, danach beendet jeder harmlose X-Fehler das ganze Kino.
        self.mpv.setzen("force-window", True)
        self.mpv.setzen("vid", "auto")
        self.mpv.setzen("sid", "auto")
        self.mpv.setzen("aid", "auto")
        self.mpv.setzen("start", str(round(ab, 1)) if ab else "none")
        self.mpv.setzen("pause", False)
        self.mpv.befehl("loadfile", pfad, "replace")
        self.osd_bis = time.monotonic() + 3
        self.gesichert = time.monotonic()
        self._takten()
        self._zustand()

    def film_ende(self, gesehen=False):
        """Zurück in die Liste; die Stelle merken (oder vergessen, wenn er zu Ende ist)"""
        if self.art != "film":
            return
        self._stelle_merken(gesehen)
        self.art = None
        self.mpv.befehl("osd-overlay", "1", "none", "")
        self.mpv.befehl("stop")
        self.stapel.set_visible_child_name("bild")
        s = self.seiten[-1]
        if gesehen and s.wahl + 1 < len(s.eintraege):
            s.wahl += 1                # nächste Folge liegt schon bereit
        self.lw.zeigen("menue", s, -1)
        self.film = None
        self._zustand()

    def _stelle_merken(self, gesehen=False):
        von = self.mpv.zahl("duration")
        if gesehen:
            von = von or 1
            self.stand.setzen(self.film, von, von)
        elif von:
            self.stand.setzen(self.film, self.mpv.zahl("time-pos"), von)
        self.gesichert = time.monotonic()

    def film_optionen(self):
        """Mitte gedrückt halten (oder ↩ bei laufendem Film): Ton und Untertitel"""
        self.mpv.setzen("pause", True)
        self.pausiert = True
        spuren = []
        for i in range(int(self.mpv.zahl("track-list/count"))):
            def h(k, i=i):
                return self.mpv.holen("track-list/%d/%s" % (i, k)) or ""
            spuren.append((h("type"), h("id"), h("lang"), h("title"), h("selected") == "yes"))
        zeilen = [Eintrag(_("Weiter"), self._optionen_zu, symbol=S_FILM),
                  Eintrag(_("Von vorn"), lambda: (self.mpv.befehl("seek", 0, "absolute"), self._optionen_zu()), symbol=S_FILM)]

        def name(spr, titel, nr):
            if titel.startswith(os.path.splitext(os.path.basename(self.film))[0]):     # Datei neben dem Film
                titel = ""
            return " · ".join(t for t in (_sprachname(spr), titel) if t) or _("Spur %s") % nr
        ton = [s for s in spuren if s[0] == "audio"]
        if len(ton) > 1:
            zeilen += [Eintrag(_("Ton: %s") % name(l, t, nr), lambda nr=nr: self._spur("aid", nr), "✓" if an else "",
                               symbol=S_FILM) for _a, nr, l, t, an in ton]
        ut = [s for s in spuren if s[0] == "sub"]
        if ut:
            zeilen.append(Eintrag(_("Untertitel: aus"), lambda: self._spur("sid", "no"),
                                  "✓" if not any(s[4] for s in ut) else "", symbol=S_FILM))
            zeilen += [Eintrag(_("Untertitel: %s") % name(l, t, nr), lambda nr=nr: self._spur("sid", nr), "✓" if an else "",
                               symbol=S_FILM) for _a, nr, l, t, an in ut]
        s = Seite(bib.schoen(os.path.basename(self.film), True), zeilen, S_FILM)
        s.film_optionen = True
        self.oeffnen(s)
        self._zustand()

    def _spur(self, art, nr):
        self.mpv.setzen(art, nr)
        self._optionen_zu()

    def _optionen_zu(self, weiter=True):
        self.seiten.pop()
        if weiter:
            self.stapel.set_visible_child_name("film")
            self.pausiert = False
            self.mpv.setzen("pause", False)
            self.osd_bis = time.monotonic() + 2
            self._takten()
            self._zustand()
        else:
            self.film_ende()

    # ------------------------------------------------------------------ Musik
    def musik_starten(self, lieder, i, name):
        if not self.spieler():
            return
        self.mpris.andere_anhalten()
        self.art, self.lieder, self.lieder_name, self.pausiert = "musik", list(lieder), name, False
        self.mpv.setzen("vid", "no")
        self.mpv.setzen("sid", "no")
        self.mpv.setzen("start", "none")
        self.mpv.setzen("pause", False)
        # Das gewählte Lied zuerst (spielt sofort), dann der Rest dahinter und davor in die Liste
        self.mpv.befehl("loadfile", lieder[i].pfad, "replace")
        for t in lieder[i + 1:]:
            self.mpv.befehl("loadfile", t.pfad, "append")
        for n, t in enumerate(lieder[:i]):
            self.mpv.befehl("loadfile", t.pfad, "append")
            self.mpv.befehl("playlist-move", str(len(lieder) - i + n), str(n))
        self.spieler_zeigen()
        self._takten()

    def _lied_nr(self):
        i = int(self.mpv.zahl("playlist-pos", 0)) if self.mpv else 0
        return i if 0 <= i < len(self.lieder) else 0

    def spieler_zeigen(self):
        self._musik_stand()
        self.lw.zeigen("spieler", None, 1)
        self._zustand()

    def _musik_stand(self):
        if self.art != "musik":
            self.lw.spieler = None
            return
        i = self._lied_nr()
        t = self.lieder[i]
        alt = self.lw.spieler
        if not alt or alt["pfad"] != t.pfad:
            titel, kuenstler, album = t.titel, t.kuenstler, t.album
            sp = dict(pfad=t.pfad, titel=titel, kuenstler=kuenstler, album=album, bild=None, liste=self.lieder_name,
                      danach=self.lieder[i + 1].titel if i + 1 < len(self.lieder) else "")
            self.lw.spieler = sp

            def fertig(bild):
                sp["bild"] = bild
                self.lw.queue_draw()
                self.mpris.geaendert()
            im_faden(lambda: bib.cover(t.pfad), fertig)
        else:
            sp = alt
        if not t.kuenstler:            # nicht aus der Mediathek: Angaben aus der Datei selbst
            for feld, k in (("titel", "Title"), ("kuenstler", "Artist"), ("album", "Album")):
                w = self.mpv.holen("metadata/by-key/" + k)
                if w and self.mpv.holen("path") == t.pfad:
                    sp[feld] = w
        sp["stelle"], sp["dauer"] = self.mpv.zahl("time-pos"), self.mpv.zahl("duration") or t.dauer
        sp["laeuft"] = not self.pausiert

    def _musik_ende(self, zeigen=True):
        if self.art != "musik":
            return
        self.art = None
        self.lw.spieler = None
        self.mpv.befehl("stop")
        if zeigen and self.lw.szene == "spieler":
            self.lw.zeigen("menue", self.seiten[-1], -1)
        self._zustand()

    def _lied(self, richtung):
        if richtung < 0 and self.mpv.zahl("time-pos") > 4:
            self.mpv.befehl("seek", 0, "absolute")
        else:
            self.mpv.befehl("playlist-next" if richtung > 0 else "playlist-prev", "weak")
        self._musik_stand()
        self.lw.queue_draw()

    # ------------------------------------------------------------------ Gemeinsames
    def pause(self, an=None):
        self.pausiert = (not self.pausiert) if an is None else an
        self.mpv.setzen("pause", self.pausiert)
        if self.art == "film":
            self._stelle_merken()
            self.osd_bis = time.monotonic() + 2.5
            self._osd()
        else:
            self._musik_stand()
            self.lw.queue_draw()
        self._takten()
        self._zustand()

    def spulen(self, sekunden):
        self.mpv.befehl("seek", sekunden, "relative")
        if self.art == "film":
            self.osd_bis = time.monotonic() + 2.5
            GLib.timeout_add(60, lambda: (self._osd(), False)[1])
        self._takten()

    def lautstaerke(self, richtung):
        """Dieselbe Anzeige wie bei den Lautstärketasten"""
        if shutil.which("boskoop-hud"):
            befehl = ["boskoop-hud", "lauter" if richtung > 0 else "leiser"]
        else:
            befehl = ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+5%" if richtung > 0 else "-5%"]
        try:
            Gio.Subprocess.new(befehl, Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_SILENCE)
        except GLib.Error:
            pass

    def _ereignis(self, was, grund):
        if was == "geladen":
            self._musik_stand()
            self._zustand()
        elif was == "ende" and grund in ("ende", "fehler"):
            if self.art == "film":
                pfad = self.film
                self.film_ende(gesehen=grund == "ende")
                if grund == "fehler":
                    self.meldung(bib.schoen(os.path.basename(pfad), True), _(
                        "Dieser Film lässt sich nicht abspielen. Vielleicht ist die Datei beschädigt oder noch nicht "
                        "fertig geladen."))
            elif self.art == "musik":
                if self.mpv.holen("idle-active") == "yes" or int(self.mpv.zahl("playlist-pos", -1)) < 0:
                    self._musik_ende()
                else:
                    self._musik_stand()
                    self.lw.queue_draw()
                    self._zustand()

    def _takten(self):
        if self.takt is None:
            self.takt = GLib.timeout_add(500, self._takt)

    def _takt(self):
        if self.art == "film":
            if self.stapel.get_visible_child_name() != "film":
                self.takt = None
                return False
            self._osd()
            if not self.pausiert and time.monotonic() - self.gesichert > 20:
                self._stelle_merken()
            if self.pausiert and time.monotonic() > self.osd_bis + 1:
                self.takt = None
                return False
            return True
        if self.art == "musik":
            self._musik_stand()
            if self.lw.szene == "spieler":
                self.lw.queue_draw()
            if not self.pausiert:
                return True
        self.takt = None
        return False

    def _osd(self):
        """Balken über dem Film, von mpv selbst gezeichnet (kostet auf alten Grafikchips fast nichts)"""
        if self.art != "film":
            return
        if time.monotonic() > self.osd_bis and not self.pausiert:
            self.mpv.befehl("osd-overlay", "1", "none", "")
            return
        b, h = self.schirm.get_allocated_width(), self.schirm.get_allocated_height()
        bei, von = self.mpv.zahl("time-pos"), self.mpv.zahl("duration")
        self.mpv.befehl("osd-overlay", "1", "ass-events", self._osd_text(b, h, bei, von), str(b), str(h))

    def osd_masse(self, b, h):
        x, breite = b * 0.12, b * 0.76
        return x, h * 0.785, breite, h * 0.155

    def _osd_text(self, b, h, bei, von):
        x, y, w, hh = self.osd_masse(b, h)
        r = h * 0.022

        def farbe(rgb):
            return "&H%02X%02X%02X&" % tuple(int(c * 255) for c in reversed(rgb))

        def rund(x, y, b, h, r):
            r = min(r, b / 2, h / 2)
            k = r * 0.45
            return ("m %d %d l %d %d b %d %d %d %d %d %d l %d %d b %d %d %d %d %d %d l %d %d b %d %d %d %d %d %d l %d %d "
                    "b %d %d %d %d %d %d" % (
                        x + r, y, x + b - r, y, x + b - k, y, x + b, y + k, x + b, y + r, x + b, y + h - r,
                        x + b, y + h - k, x + b - k, y + h, x + b - r, y + h, x + r, y + h, x + k, y + h, x, y + h - k,
                        x, y + h - r, x, y + r, x, y + k, x + k, y, x + r, y))

        def form(pfad, rgb, alpha):
            return r"{\an7\pos(0,0)\bord0\shad0\1c%s\1a&H%02X&\p1}%s{\p0}" % (farbe(rgb), int((1 - alpha) * 255), pfad)

        def text(t, x, y, g, lage, alpha=1.0):
            t = t.replace("\\", "\u29f5").replace("{", "(").replace("}", ")").replace("\n", " ")
            return r"{\an%d\pos(%d,%d)\bord0\shad0\fn%s\fs%d\1c%s\1a&H%02X&\q2\clip(%d,0,%d,%d)}%s" % (
                lage, x, y, self.lw.schrift.replace("\\", ""), g, farbe((0.98, 0.95, 0.90)), int((1 - alpha) * 255),
                self.osd_masse(b, h)[0], self.osd_masse(b, h)[0] + self.osd_masse(b, h)[2], h, t)
        bx, bb, by, bd = x + w * 0.03, w * 0.94, y + hh * 0.56, h * 0.009
        anteil = min(1, bei / von) if von else 0
        name = bib.schoen(os.path.basename(self.film), True)
        return "\n".join([
            form(rund(x, y, w, hh, r), (0.06, 0.045, 0.055), 0.86),
            text(("❚❚  " if self.pausiert else "") + name, bx, y + hh * 0.29, h * 0.044, 4),
            form(rund(bx, by, bb, bd, bd), (0.98, 0.95, 0.90), 0.25),
            form(rund(bx, by, max(bd, bb * anteil), bd, bd), self.lw.akzent, 1),
            text(zeit(bei), bx, y + hh * 0.80, h * 0.032, 4, 0.8),
            text("-" + zeit(von - bei) if von else "", bx + bb, y + hh * 0.80, h * 0.032, 6, 0.8)])

    def _zustand(self):
        """Nach jeder Änderung: Bildschirmschoner und andere Programme wissen Bescheid"""
        film = self.art == "film" and not self.pausiert
        self.wach.setzen(film or (self.lw.szene == "foto" and self.foto_an), _("Film oder Diashow läuft"))
        self.mpris.geaendert()

    # ================================================================== MPRIS
    def mpris_stand(self):
        st = dict(status="Stopped", titel="", kuenstler="", album="", dauer=0, stelle=0, bild=None)
        if self.art and self.mpv:
            st.update(status="Paused" if self.pausiert else "Playing", dauer=self.mpv.zahl("duration"),
                      stelle=self.mpv.zahl("time-pos"))
            if self.art == "film":
                st["titel"] = bib.schoen(os.path.basename(self.film), True)
            elif self.lw.spieler:
                st.update({k: self.lw.spieler[k] for k in ("titel", "kuenstler", "album", "bild")})
        return st

    def mpris_befehl(self, was, wert):
        if was == "Raise":
            self.present()
        elif was == "Quit":
            self.beenden()
        elif not self.art:
            return
        elif was in ("PlayPause", "Play", "Pause"):
            if self.stapel.get_visible_child_name() == "bild" and self.art == "film" and was != "Pause":
                self._optionen_zu()
            else:
                self.pause({"Play": False, "Pause": True}.get(was))
        elif was == "Stop":
            self.film_ende() if self.art == "film" and not self._in_optionen() else self._musik_ende()
        elif was in ("Next", "Previous"):
            r = 1 if was == "Next" else -1
            self._lied(r) if self.art == "musik" else self.spulen(10 * r)
        elif was == "Seek":
            self.spulen(round(wert, 1))
        elif was == "SetPosition":
            self.mpv.befehl("seek", wert, "absolute")

    # ================================================================== Bedienung
    def _in_optionen(self):
        return bool(self.seiten) and getattr(self.seiten[-1], "film_optionen", False)

    def ort(self):
        if self.stapel.get_visible_child_name() == "film":
            return "film"
        return self.lw.szene

    def taste(self, name, zustand=1):
        """zustand: 1 gedrückt, 2 gehalten, 0 losgelassen (Fernbedienung und Tastatur gleich)"""
        jetzt = time.monotonic()
        if zustand == 1:
            self.gedrueckt[name] = jetzt
            self.gespult = False
        dauer = jetzt - self.gedrueckt.get(name, jetzt)
        ort = self.ort()
        if zustand == 0:
            self.gedrueckt.pop(name, None)
            if ort == "spieler" and name in ("links", "rechts") and not self.gespult:
                self._lied(1 if name == "rechts" else -1)
            return
        if zustand == 2:
            # Wiederholung bremsen: Fernbedienung und Tastatur liefern bis zu 30 je Sekunde
            takt = 0.045 if ort == "menue" and dauer > 1.5 else 0.09 if ort == "menue" else 0.22
            if jetzt - self.letzt_wdh < takt or dauer < 0.35:
                return
            self.letzt_wdh = jetzt
        getattr(self, "_" + ort)(name, zustand == 2, dauer)

    def _menue(self, name, gehalten, dauer):
        s = self.seiten[-1]
        if name in ("hoch", "runter"):
            i = s.wahl + (1 if name == "runter" else -1)
            if 0 <= i < len(s.eintraege):
                self.waehlen(i)
        elif gehalten:
            return
        elif name in ("menue", "links"):
            if self._in_optionen():
                self._optionen_zu(name == "links")
            elif name == "menue" or len(self.seiten) > 1:
                self.zurueck()
        elif name in ("ok", "spielen", "rechts") and s.eintraege:
            e = s.eintraege[s.wahl]
            if name != "rechts" or e.pfeil:
                e.aktion()

    def waehlen(self, i):
        s = self.seiten[-1]
        s.wahl = i
        self.lw.gewaehlt()
        self.lw.bewegen()

    def _spieler(self, name, gehalten, dauer):
        if name in ("hoch", "runter"):
            self.lautstaerke(1 if name == "hoch" else -1)
        elif name in ("links", "rechts"):
            if gehalten:             # kurz gedrückt: nächstes Lied, erst beim Loslassen
                self.gespult = True
                self.spulen((5 if dauer < 3 else 15) * (1 if name == "rechts" else -1))
        elif gehalten:
            return
        elif name == "menue":
            s = self.seiten[-1]
            self.lw.zeigen("menue", s, -1)
        else:
            self.pause()

    def _film(self, name, gehalten, dauer):
        if name in ("hoch", "runter"):
            self.lautstaerke(1 if name == "hoch" else -1)
        elif name in ("links", "rechts"):
            weit = 10 if dauer < 2 else 30 if dauer < 5 else 60
            self.spulen(weit * (1 if name == "rechts" else -1))
        elif name == "menue":
            if not gehalten:
                self.film_ende()
        elif name == "ok" and not gehalten:
            self.film_optionen()
        elif name == "spielen":
            if not gehalten:
                self.pause()
            elif dauer > 0.7:
                self.film_optionen()

    def _foto(self, name, gehalten, dauer):
        if name in ("hoch", "runter"):
            self.lautstaerke(1 if name == "hoch" else -1)
        elif name in ("links", "rechts"):
            self._foto_schritt(1 if name == "rechts" else -1)
            if not self.foto_an:
                self.lw.foto_text = ""
        elif gehalten:
            return
        elif name == "menue":
            self.fotos_ende()
        else:
            self._foto_pause()

    # ------------------------------------------------------------------ Tastatur und Maus
    def _taste_runter(self, _w, e):
        if e.state & Gdk.ModifierType.CONTROL_MASK and Gdk.keyval_name(e.keyval) in ("q", "w"):
            self.beenden()
            return True
        if e.state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.MOD1_MASK | Gdk.ModifierType.SUPER_MASK):
            return False
        name = TASTEN.get(Gdk.keyval_name(e.keyval))
        if name:
            self.taste(name, 2 if name in self.gedrueckt else 1)
        return bool(name)

    def _taste_hoch(self, _w, e):
        name = TASTEN.get(Gdk.keyval_name(e.keyval))
        if name and name in self.gedrueckt:
            self.taste(name, 0)
        return bool(name)

    def _klick(self, _w, e):
        if e.type != Gdk.EventType.BUTTON_PRESS:
            return True
        if e.button == 3 or e.button == 8:
            self.taste("menue")
            self.taste("menue", 0)
            return True
        if self.lw.szene == "foto":
            self._foto("rechts" if e.x > self.lw.get_allocated_width() / 3 else "links", False, 0)
            return True
        t = self.lw.treffer(e.x, e.y)
        if not t:
            return True
        if t[0] == "zurueck":
            self.taste("menue")
            self.taste("menue", 0)
        elif t[0] == "zeile":
            self.waehlen(t[1])
            self.seiten[-1].eintraege[t[1]].aktion()
        elif t[0] == "stelle":
            self.mpv.befehl("seek", round(t[1] * 100, 2), "absolute-percent")
            self._musik_stand()
            self.lw.queue_draw()
        elif t[0] == "mitte":
            self.pause()
        else:
            self._lied(1 if t[0] == "rechts" else -1)
        return True

    def _klick_film(self, w, e):
        if e.type != Gdk.EventType.BUTTON_PRESS:
            return True
        if e.button == 3 or e.button == 8:
            self.film_ende()
            return True
        b, h = w.get_allocated_width(), w.get_allocated_height()
        x, y, bb, hh = self.osd_masse(b, h)
        if time.monotonic() < self.osd_bis or self.pausiert:
            if x <= e.x <= x + bb and y <= e.y <= y + hh:
                self.mpv.befehl("seek", round(max(0, min(1, (e.x - x - bb * 0.03) / (bb * 0.94))) * 100, 2),
                                "absolute-percent")
                self.osd_bis = time.monotonic() + 2.5
                return True
        self.pause()
        return True

    def _rad(self, _w, e):
        if self.lw.szene != "menue":
            return True
        d, _dx, dy = e.get_scroll_deltas()
        if not d:
            dy = {Gdk.ScrollDirection.UP: -1, Gdk.ScrollDirection.DOWN: 1}.get(e.direction, 0)
        self._radrest = getattr(self, "_radrest", 0) + dy
        n = int(self._radrest)
        if n:
            self._radrest -= n
            s = self.seiten[-1]
            if s.eintraege:
                self.waehlen(max(0, min(len(s.eintraege) - 1, s.wahl + n)))
        return True

    def _maus(self, *_a):
        fe = self.get_window()
        if fe:
            fe.set_cursor(None)
        if self.art == "film" and _a and self.stapel.get_visible_child_name() == "film":
            self.osd_bis = time.monotonic() + 2.5
            self._osd()
            self._takten()
        if self.maus_uhr:
            GLib.source_remove(self.maus_uhr)

        def weg():
            self.maus_uhr = None
            if self.get_window():
                self.get_window().set_cursor(Gdk.Cursor.new_for_display(self.get_display(), Gdk.CursorType.BLANK_CURSOR))
            return False
        self.maus_uhr = GLib.timeout_add(2000, weg)

    # ------------------------------------------------------------------ Fenster
    def _aktiv(self, *_a):
        """Nur solange das Kino vorne ist, gehört ihm die Fernbedienung."""
        if self.is_active():
            self.fern.an()
        else:
            self.fern.aus()
            self.gedrueckt.clear()

    def beenden(self):
        self.fern.aus()
        if self.art == "film":
            self._stelle_merken()
        self.art = None
        self.wach.setzen(False)
        self.hide()
        if self.mpv:
            self.mpv.ende()
            self.mpv = None
        self.get_application().quit()
        return True


def _sprachname(kuerzel):
    namen = {"de": _("Deutsch"), "deu": _("Deutsch"), "ger": _("Deutsch"), "en": _("Englisch"), "eng": _("Englisch"),
             "fr": _("Französisch"), "fre": _("Französisch"), "fra": _("Französisch"), "it": _("Italienisch"),
             "ita": _("Italienisch"), "es": _("Spanisch"), "spa": _("Spanisch"), "ja": _("Japanisch"), "jpn": _("Japanisch"),
             "und": ""}
    return namen.get((kuerzel or "").split("-")[0].lower(), kuerzel)


class Programm(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.boskoop.kino", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.kino = None

    def do_command_line(self, zeile):
        args = zeile.get_arguments()[1:]
        if self.kino is None:
            self.kino = Kino(self)
        elif "--fernbedienung" in args and self.kino.is_active():
            # Menü-Taste, während wir vorne sind (nur wenn wir das Gerät nicht selbst lesen dürfen)
            self.kino.taste("menue")
            self.kino.taste("menue", 0)
        self.kino.present_with_time(Gdk.CURRENT_TIME)
        return 0


def main():
    if "--fernbedienung" in sys.argv and os.path.exists(AUS):
        return 0                       # Schalter "Apple-Fernbedienung" ist aus
    GLib.set_prgname("boskoop-kino")
    GLib.set_application_name(NAME)
    Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)
    return Programm().run(sys.argv)

