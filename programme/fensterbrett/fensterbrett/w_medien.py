"""Musik, Fotos, Geräusche"""
import math
import os
import random
import signal
import threading
import time

import cairo
from gi.repository import Gio, GLib

from . import bilder
from .basis import Option, Widget, dabei
from .kern import _, BLAU, HEIM, MINT, ORANGE, PINK, app_info, dauer, hat, helligkeit, mischen, oeffnen, rgb
from .quellen import Musik


@dabei
class Spielt(Widget):
    art, gruppe, symbol, farbe, groessen = "musik", "medien", "music", PINK, "sml"
    name = _("Musik")
    text = _("Was gerade läuft, mit Cover, Pause und Vor. Klappt mit Spotify, dem Browser und fast allen anderen Playern.")
    suche = "music spotify jetzt läuft now playing podcast radio"
    eigener_grund, hell = True, False

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.cover, self.cover_von, self.ton = None, "", (.80, .32, .36)

    def anfang(self):
        self.q = self.quelle(Musik)

    def quelle_(self):
        return self.quelle(Musik) if self.probe else getattr(self, "q", None)

    def takt(self):
        d = self.quelle_() and self.quelle_().daten
        return self.naechste_sekunde() if d and d["spielt"] and self.groesse != "s" else None

    def neu(self):
        d = self.quelle_() and self.quelle_().daten
        if d and not self.probe and d["bild"] != self.cover_von:
            self.cover_von = von = d["bild"]

            def da(fl, f):
                if von == self.cover_von:
                    self.cover, self.ton = fl, f if fl else (.80, .32, .36)
                    Widget.neu(self)
            if von:
                bilder.adresse_laden(von, 700, da)
            else:
                da(None, None)
        super().neu()
        self.planen()

    def klick(self):
        if self.quelle_() and self.quelle_().daten:
            self.quelle_().zeigen()

    def spieler(self):
        a = app_info("spotify.desktop", "com.spotify.Client.desktop", "org.gnome.Rhythmbox3.desktop", "rhythmbox.desktop")
        if a:
            a.launch([], None)
        else:
            oeffnen(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_MUSIC) or HEIM)

    def scheibe(self, m, x, y, g, r):
        """Cover oder, wenn es keines gibt, eine Schallplatte"""
        m.schein(x + g / 2, y + g * .62, g * .72, "#000000", .35)
        if self.cover:
            m.bild(self.cover, x, y, g, g, r)
            return
        m.rund(x, y, g, g, r)
        m.cr.set_source(m.verlauf(x, y, x + g, y + g, mischen(self.ton + (1,), "#ffffff", .25), mischen(self.ton + (1,), "#000000", .25)))
        m.cr.fill()
        cx, cy, k = x + g / 2, y + g / 2, g / 2
        m.kreis(cx, cy, k * .80, "#17171a")
        for i in range(5):
            m.cr.arc(cx, cy, k * (.72 - i * .085), 0, 2 * math.pi)
            m.cr.set_line_width(k * .012)
            m.farbe((1, 1, 1, .13))
            m.cr.stroke()
        for w in (-.7, math.pi - .7):                       # Lichtreflex
            m.cr.move_to(cx, cy)
            m.cr.arc(cx, cy, k * .79, w - .22, w + .22)
            m.cr.close_path()
            m.farbe((1, 1, 1, .10))
            m.cr.fill()
        m.kreis(cx, cy, k * .27, "#f4b53f")
        m.kreis(cx, cy, k * .05, "#17171a")

    def malen(self, m):
        q = self.quelle_()
        d = q.daten if q else None
        if not d:
            m.grund("#3a3a42", "#222227")
            return m.leer("music", _("Gerade still"), _("Starte Musik, dann erscheint sie hier.") if m.b > 200 else None, _("Musik öffnen"), self.spieler)
        t = self.ton + (1,)
        m.grund(mischen(t, "#101014", .30 if helligkeit(t) > .35 else .12), mischen(t, "#08080a", .68), schraeg=True)
        g, w2 = self.groesse, (1, 1, 1, .68)
        if g == "s":
            self.scheibe(m, 14, 14, 72, 8)
            m.knopf("pp", 108, 16, 40, 40, lambda: q.tun("PlayPause"), symbol="pause" if d["spielt"] else "play", farbe=(1, 1, 1, .20), auf="#ffffff",
                    voll=True, symbolgroesse=18)
            m.knopf("vor", 113, 62, 30, 26, lambda: q.tun("Next"), symbol="skip-forward", farbe=(1, 1, 1, 0), auf="#ffffff", voll=True, symbolgroesse=16)
            m.text(14, 98, d["titel"], 13, "#ffffff", "halbfett", 136, 2)
            hoch = m.messen(d["titel"], 13, "halbfett", breite=136, zeilen=2)[1]
            m.text(14, 98 + hoch + 1, d["von"], 11.5, w2, breite=136)
            return
        if g == "m":
            self.scheibe(m, 14, 14, 136, 12)
            x, b, y = 166, m.b - 182, 18
            m.text(x, y, d["titel"], 15, "#ffffff", "halbfett", b, 2 if m.messen(d["titel"], 15, "halbfett")[0] > b else 1)
            y += m.messen(d["titel"], 15, "halbfett", breite=b, zeilen=2)[1]
            m.text(x, y + 2, d["von"], 12.5, w2, breite=b)
            ky, ly = 116, 90
        else:
            gr = 190
            self.scheibe(m, (m.b - gr) / 2, 18, gr, 14)
            x, b = 26, m.b - 52
            m.text(x, 218, d["titel"], 17, "#ffffff", "halbfett", b, ausrichtung="m")
            m.text(x, 240, d["von"] + (" · " + d["album"] if d["album"] and d["von"] else d["album"]), 13, w2, breite=b, ausrichtung="m")
            ky, ly = 292, 268
        if d["laenge"]:
            s = q.jetzt()
            m.flaeche("stelle", x, ly - 7, b, 18, lambda ax, _ay: (q.springen(ax), self.neu()), ziehen=True)
            m.kasten(x, ly, b, 4, 2, (1, 1, 1, .24))
            m.kasten(x, ly, max(4, b * s / d["laenge"]), 4, 2, "#ffffff")
            m.text(x, ly + 7, dauer(s), 9.5, w2, ziffern=True)
            m.text(x + b, ly + 7, "−" + dauer(d["laenge"] - s), 9.5, w2, ausrichtung="r", ziffern=True)
        mitte = x + b / 2
        for name, sym, dx, gr, was in (("z", "skip-back", -52, 20, "Previous"), ("p", "pause" if d["spielt"] else "play", 0, 26, "PlayPause"),
                                       ("v", "skip-forward", 52, 20, "Next")):
            r = 19
            z = m.flaeche(name, mitte + dx - r, ky - 1, 2 * r, 2 * r, lambda w=was: q.tun(w))
            if z:
                m.kreis(mitte + dx, ky - 1 + r, r, (1, 1, 1, .16 if z == 1 else .30))
            m.symbol(sym, mitte + dx - gr / 2, ky - 1 + r - gr / 2, gr, "#ffffff", 1.6, voll=True)


BILD_ENDUNGEN = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".tif", ".tiff")


def bilderordner():
    return GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or HEIM


@dabei
class Fotos(Widget):
    art, gruppe, symbol, farbe, groessen = "fotos", "medien", "images", ORANGE, ("s", "m", "l", "xl")
    name = _("Fotos")
    text = _("Deine Bilder als Diaschau. Ein Klick zeigt das nächste.")
    suche = "photos bilder diashow slideshow rahmen"
    eigener_grund, hell = True, False
    optionen = (Option("ordner", _("Ordner"), "ordner", bilderordner),
                Option("wechsel", _("Neues Bild"), "wahl", 600, auswahl=[(60, _("Jede Minute")), (600, _("Alle 10 Minuten")), (3600, _("Jede Stunde")),
                                                                         (86400, _("Jeden Tag")), (0, _("Nur beim Klicken"))]),
                Option("name", _("Name des Albums zeigen"), "schalter", False))

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.liste, self.bild, self.alt, self.misch, self.suche_laeuft, self.pfad = None, None, None, 1.0, False, ""

    def anfang(self):
        if self.liste is None or getattr(self, "ordner", None) != self.o("ordner"):
            self.ordner, self.suche_laeuft = self.o("ordner"), True
            threading.Thread(target=self.sammeln, args=(self.ordner,), daemon=True).start()

    def sammeln(self, ordner):
        aus = []
        for ort, unter, dateien in os.walk(ordner or HEIM):
            unter[:] = [u for u in unter if not u.startswith(".")]
            if ort.count(os.sep) - ordner.count(os.sep) >= 4:
                unter[:] = []
            aus += [os.path.join(ort, d) for d in dateien if d.lower().endswith(BILD_ENDUNGEN) and not d.startswith(".")]
            if len(aus) > 5000:
                break
        random.shuffle(aus)

        def fertig():
            if ordner == self.ordner:
                self.liste, self.suche_laeuft = aus, False
                self.naechstes()
            return False
        GLib.idle_add(fertig)

    def naechstes(self, versuche=3):
        if not self.liste:
            self.bild = None
            self.neu()
            return
        pfad = self.liste.pop(0)
        self.liste.append(pfad)
        kante = 1.5 * max(self.b, self.h) * (self.kachel.massstab() if self.kachel else 1)

        def da(fl, _f):
            if fl is None:
                if versuche:
                    self.naechstes(versuche - 1)
                return
            self.alt, self.bild, self.pfad = self.bild, fl, pfad
            if self.kachel and self.alt:
                def schritt(t):
                    self.misch = t
                    self.neu()
                self.kachel.animieren(.5, schritt, lambda: setattr(self, "alt", None))
            else:
                self.misch, self.alt = 1.0, None
                self.neu()
        bilder.laden(pfad, int(kante), da)

    def takt(self):
        n = self.o("wechsel")
        return (time.time() // n + 1) * n if n and self.liste else None

    def _dran(self):
        self.naechstes()
        self.planen()

    def klick(self):
        if self.liste:
            self.naechstes()
        elif not self.suche_laeuft:
            self.kachel.einstellen()

    def menue(self):
        return [(_("Dieses Foto öffnen"), lambda: oeffnen(self.pfad)), (_("In der Spürnase zeigen"), lambda: im_ordner_zeigen(self.pfad))] \
            if self.pfad else []

    def malen(self, m):
        if self.probe:
            return self.landschaft(m)
        if not self.bild:
            m.grund("#5a4a78", "#2a2440")
            if self.suche_laeuft or self.liste:
                return m.leer("images", _("Fotos"), _("Blättert …"))
            return m.leer("images", _("Noch keine Fotos"), _("In diesem Ordner sind keine Bilder.") if m.b > 200 else None, _("Ordner wählen"),
                          lambda: self.kachel.einstellen())
        if self.alt:
            m.bild(self.alt, 0, 0, m.b, m.h)
        m.bild(self.bild, 0, 0, m.b, m.h, a=self.misch)
        if self.o("name"):
            m.cr.rectangle(0, m.h - 54, m.b, 54)
            m.cr.set_source(m.verlauf(0, m.h - 54, 0, m.h, (0, 0, 0, 0), (0, 0, 0, .55)))
            m.cr.fill()
            m.text(16, m.h - 30, os.path.basename(os.path.dirname(self.pfad)), 13, "#ffffff", "halbfett", m.b - 32)

    @staticmethod
    def landschaft(m):
        """Beispielbild: Abend im Hügelland"""
        m.grund("#3f5b95", (.45, "#e58a6b"), (.62, "#ffd08a"), "#ffd08a")
        m.schein(m.b * .66, m.h * .56, m.h * .5, "#fff0c0", .8)
        m.kreis(m.b * .66, m.h * .56, m.h * .07, "#fff6da")
        for i, (f, y, a) in enumerate((("#a5688a", .60, .05), ("#6f4a78", .70, .07), ("#3d3560", .80, .06), ("#1f2246", .90, .04))):
            m.cr.move_to(0, m.h)
            for k in range(41):
                x = k / 40
                m.cr.line_to(x * m.b, m.h * (y - a * math.sin(x * 6.3 * (1 + i * .35) + i * 1.9) - a * .5 * math.sin(x * 13 + i)))
            m.cr.line_to(m.b, m.h)
            m.cr.close_path()
            m.farbe(f)
            m.cr.fill()


def im_ordner_zeigen(pfad):
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        bus.call("org.freedesktop.FileManager1", "/org/freedesktop/FileManager1", "org.freedesktop.FileManager1", "ShowItems",
                 GLib.Variant("(ass)", ([GLib.filename_to_uri(pfad)], "")), None, 0, 5000, None, None)
    except GLib.Error:
        oeffnen(os.path.dirname(pfad))


@dabei
class Geraeusche(Widget):
    art, gruppe, symbol, farbe, groessen = "geraeusche", "medien", "waves", MINT, "sm"
    name = _("Geräusche")
    text = _("Regen, Meer oder Wind zum Konzentrieren und Einschlafen. Wird auf deinem Mac erzeugt, ohne Internet.")
    suche = "hintergrundgeräusche background sounds rauschen white noise schlafen fokus regen meer"
    eigener_grund, hell = True, False
    ARTEN = [("regen", "umbrella", _("Regen"), "anoisesrc=color=pink:amplitude=.5:r=44100,highpass=f=900,lowpass=f=9000,tremolo=f=.37:d=.12,volume=1.4",
              ("#2f4a66", "#5f86a3")),
             ("meer", "waves", _("Meer"), "anoisesrc=color=brown:amplitude=.9:r=44100,highpass=f=60,lowpass=f=1600,tremolo=f=.11:d=.82,volume=1.7",
              ("#0f5a78", "#39a7ad")),
             ("wind", "wind", _("Wind"), "anoisesrc=color=pink:amplitude=.8:r=44100,bandpass=f=420:w=500,tremolo=f=.17:d=.6,volume=1.6",
              ("#4a5f58", "#9ab59c")),
             ("bach", "droplets", _("Bach"), "anoisesrc=color=white:amplitude=.35:r=44100,bandpass=f=1500:w=1700,tremolo=f=5.3:d=.35,vibrato=f=.7:d=.4",
              ("#236b57", "#7cc08c")),
             ("rauschen", "sparkles", _("Rauschen"), "anoisesrc=color=brown:amplitude=.8:r=44100,volume=1.5", ("#41386b", "#8c7bc0"))]
    laeuft_was = None           # (Art, Prozess): es gibt nur ein Geräusch auf einmal
    alle = set()

    def start(self):
        super().start()
        if not self.probe:
            Geraeusche.alle.add(self)

    def ende(self):
        Geraeusche.alle.discard(self)
        if not Geraeusche.alle:
            self.aus()

    def beschaeftigt(self):
        return bool(self.laeuft_was)

    @classmethod
    def aus(cls):
        if cls.laeuft_was:
            cls.laeuft_was[1].send_signal(signal.SIGTERM)
            cls.laeuft_was = None

    @classmethod
    def an(cls, art):
        vorher = cls.laeuft_was[0] if cls.laeuft_was else None
        cls.aus()
        if vorher != art:
            filt = next(a[3] for a in cls.ARTEN if a[0] == art)
            try:
                p = Gio.Subprocess.new(["ffmpeg", "-hide_banner", "-loglevel", "quiet", "-nostdin", "-f", "lavfi", "-i", filt + ",afade=d=1.5",
                                        "-ac", "2", "-f", "pulse", "-name", "Fensterbrett", _("Geräusche")], Gio.SubprocessFlags.STDERR_SILENCE)
                cls.laeuft_was = (art, p)
            except GLib.Error:
                pass
        for w in cls.alle:
            w.opt["art"] = art
            if w.kachel:
                w.kachel.gemerkt()
            w.neu()

    def malen(self, m):
        an = ("meer" if self.groesse == "m" else "regen") if self.probe else self.laeuft_was and self.laeuft_was[0]
        zuletzt = an or self.opt.get("art") or "regen"
        eintrag = next((a for a in self.ARTEN if a[0] == zuletzt), self.ARTEN[0])
        m.grund(*(eintrag[4] if an else [mischen(f, "#3a3f48", .55) for f in eintrag[4]]))
        for i in range(4):                                  # Wellen
            m.cr.move_to(0, m.h)
            for k in range(33):
                x = k / 32
                hub = 9 if an else 3
                m.cr.line_to(x * m.b, m.h * (.62 + i * .10) + hub * math.sin(x * (m.b / 26) / (1 + i * .3) + i * 1.7))
            m.cr.line_to(m.b, m.h)
            m.cr.close_path()
            m.farbe((1, 1, 1, .06))
            m.cr.fill()
        if self.groesse == "s":
            m.text(16, 13, eintrag[2], 15, "#ffffff", "halbfett")
            m.knopf("pp", 57, 48, 50, 50, lambda: self.an(zuletzt), symbol="pause" if an else "play", farbe=(1, 1, 1, .22), auf="#ffffff", voll=True,
                    symbolgroesse=22)
            i = [a[0] for a in self.ARTEN].index(zuletzt)

            def weiter(n):
                neu = self.ARTEN[(i + n) % len(self.ARTEN)][0]
                if self.laeuft_was:
                    self.an(neu)
                else:
                    self.setze("art", neu)
                    self.neu()
            m.knopf("z", 14, 122, 30, 28, lambda: weiter(-1), symbol="chevron-left", farbe=(1, 1, 1, .16), auf="#ffffff")
            m.knopf("v", 120, 122, 30, 28, lambda: weiter(1), symbol="chevron-right", farbe=(1, 1, 1, .16), auf="#ffffff")
            for k in range(len(self.ARTEN)):
                m.kreis(82 + (k - 2) * 10, 136, 2.4, (1, 1, 1, .95 if k == i else .35))
            return
        m.text(18, 14, _("Geräusche"), 15, "#ffffff", "halbfett")
        m.text(m.b - 18, 16, eintrag[2] + _(" läuft") if an else _("Antippen zum Hören"), 12, (1, 1, 1, .75), ausrichtung="r")
        b = (m.b - 20) / 5
        for i, (a, sym, name, _f, _v) in enumerate(self.ARTEN):
            x = 10 + (i + .5) * b
            z = m.flaeche(a, x - b / 2, 48, b, 96, lambda a=a: self.an(a))
            m.kreis(x, 82, 25, "#ffffff" if a == an else (1, 1, 1, .30 if z else .18))
            m.symbol(sym if a != an else "pause", x - 12, 70, 24, eintrag[4][0] if a == an else "#ffffff", 1.9, voll=a == an)
            m.text(x, 116, name, 11.5, "#ffffff" if a == an else (1, 1, 1, .8), "halbfett" if a == an else "mittel", ausrichtung="m")
