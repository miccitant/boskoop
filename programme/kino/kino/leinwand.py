"""Alles Gezeichnete: Menüseiten, "Läuft gerade" und die Diashow. Eine einzige Fläche, die nur malt, was sich ändert;
Listen mit Tausenden Titeln kosten nicht mehr als kurze."""
import math
import threading
import time
from collections import OrderedDict

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf, Pango, PangoCairo  # noqa: E402
import cairo  # noqa: E402

from .text import _, zeit  # noqa: E402

CREME = (0.98, 0.95, 0.90)


def bewegung():
    return Gtk.Settings.get_default().get_property("gtk-enable-animations")


def im_faden(arbeit, fertig):
    """arbeit() in einem Hintergrund-Faden, fertig(ergebnis) wieder im GTK-Hauptfaden"""
    def lauf():
        try:
            erg = arbeit()
        except Exception as e:  # noqa: BLE001
            print("boskoop-kino:", type(e).__name__, e)
            erg = None
        GLib.idle_add(lambda: (fertig(erg), False)[1])
    threading.Thread(target=lauf, daemon=True).start()


def bild_laden(pfad, kante):
    """Pixbuf, richtig gedreht, höchstens kante × kante; None bei kaputten Dateien"""
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(pfad, kante, kante, True)
        return pb.apply_embedded_orientation() or pb
    except GLib.Error:
        return None


class Eintrag:
    def __init__(self, titel, aktion, unter="", bild=None, symbol=None, pfeil=False, fortschritt=None):
        """bild: Funktion ohne Argumente, die (im Hintergrund) einen Bildpfad liefert
        fortschritt: Funktion, die 0..1 oder None liefert (angefangener Film)"""
        self.titel, self.aktion, self.unter = titel, aktion, unter
        self.bild, self.symbol, self.pfeil, self.fortschritt = bild, symbol, pfeil, fortschritt


class Seite:
    def __init__(self, titel, eintraege=(), symbol=None, leer="", laedt=False):
        self.titel, self.eintraege = titel, list(eintraege)
        self.symbol, self.leer, self.laedt = symbol, leer, laedt
        self.wahl = 0
        self.balken = 0.0        # wo der Auswahlbalken gerade ist (gleitet zur Wahl)
        self.oben = 0.0          # oberste sichtbare Zeile (gleitet mit)
        self.seit = time.monotonic()


class Leinwand(Gtk.DrawingArea):
    """Zeichnet die Szene, die gerade dran ist: eine Seite, "spieler" (dict) oder "foto"."""
    ZEILEN = 8

    def __init__(self, kino):
        super().__init__()
        self.kino = kino
        self.szene = "menue"
        self.seite = None
        self.spieler = None                 # dict: titel, kuenstler, album, bild, stelle, dauer, laeuft, nummer
        self.foto_neu = self.foto_alt = None
        self.foto_text = ""
        self.foto_t0 = 0
        self.bilder = OrderedDict()         # Schlüssel -> (surface oder None)
        self.wartet = set()
        self.uebergang = None               # (altes Bild, Startzeit, Richtung)
        self.grund = None
        self._uhr = None
        self._bild_uhr = None
        self.set_can_focus(True)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.SCROLL_MASK
                        | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        self.connect("draw", self._malen)
        self.connect("style-updated", lambda *_a: self._stil())
        self._stil()

    def _stil(self):
        da, f = self.get_style_context().lookup_color("theme_selected_bg_color")
        self.akzent = (f.red, f.green, f.blue) if da else (0.78, 0.33, 0.17)
        self.schrift = Pango.FontDescription(
            Gtk.Settings.get_default().get_property("gtk-font-name") or "Sans").get_family() or "Sans"

    # ------------------------------------------------------------- Takt: läuft nur, solange sich etwas bewegt
    def bewegen(self):
        if self._uhr is None:
            self._uhr = self.add_tick_callback(self._takt)
            self._letzt = time.monotonic()
        self.queue_draw()

    def _takt(self, _w, _uhr):
        jetzt = time.monotonic()
        dt, self._letzt = min(0.1, jetzt - self._letzt), jetzt
        unruhig = False
        s = self.seite
        if self.szene == "menue" and s:
            unruhig |= self._gleiten(s, 1 - math.exp(-dt * 22))
            unruhig |= s.laedt and not s.eintraege
            unruhig |= jetzt - self._bild_da < 0.3
        if self.uebergang:
            if jetzt - self.uebergang[1] > 0.24:
                self.uebergang = None
            unruhig = True
        if self.foto_alt is not None:
            if jetzt - self.foto_t0 > 0.7:
                self.foto_alt = None
            unruhig = True
        self.queue_draw()
        if not unruhig:
            self._uhr = None
        return unruhig

    _bild_da = 0

    def _ziel_oben(self, s):
        n, z = len(s.eintraege), self.ZEILEN
        return float(max(0, min(n - z, s.wahl - z // 2 + 1))) if n > z else 0.0

    def _gleiten(self, s, anteil):
        ziel = self._ziel_oben(s)
        if not bewegung():
            anteil = 1
        s.balken += (s.wahl - s.balken) * anteil
        s.oben += (ziel - s.oben) * anteil
        if abs(s.wahl - s.balken) < 0.01 and abs(ziel - s.oben) < 0.01:
            s.balken, s.oben = float(s.wahl), ziel
            return False
        return True

    # ------------------------------------------------------------- Szenen wechseln
    def zeigen(self, szene, seite=None, richtung=0):
        if bewegung() and self.get_mapped() and self.szene != "foto" and szene != "foto":
            a = self.get_allocation()
            alt = self.get_window().create_similar_surface(cairo.CONTENT_COLOR, a.width, a.height)
            self.uebergang = None
            self._szene_malen(cairo.Context(alt), a.width, a.height)
            self.uebergang = (alt, time.monotonic(), richtung)
        self.szene = szene
        if seite is not None:
            self.seite = seite
            seite.seit = time.monotonic()
            if richtung >= 0:
                seite.balken, seite.oben = float(seite.wahl), self._ziel_oben(seite)
        self.gewaehlt()
        self.bewegen()

    def gewaehlt(self):
        """Nach jedem Wechsel der Auswahl: Bild links nachladen, aber erst, wenn der Balken kurz steht."""
        if self._bild_uhr:
            GLib.source_remove(self._bild_uhr)
            self._bild_uhr = None
        s = self.seite
        if self.szene != "menue" or not s or not s.eintraege:
            return
        e = s.eintraege[s.wahl]
        ak = self.get_accessible()
        if ak:
            ak.set_name("%s, %s" % (e.titel, e.unter) if e.unter else e.titel)
        if e.bild and id(e) not in self.bilder and id(e) not in self.wartet:
            def los():
                self._bild_uhr = None
                self.wartet.add(id(e))
                kante = self._kante()

                def fertig(pb):
                    self.wartet.discard(id(e))
                    self._merken(id(e), pb, e)
                    self._bild_da = time.monotonic()
                    self.bewegen()
                im_faden(lambda: (lambda p: bild_laden(p, kante) if p else None)(e.bild()), fertig)
                return False
            self._bild_uhr = GLib.timeout_add(160, los)

    def _kante(self):
        return max(64, int(self.get_allocated_height() * 0.52 * self.get_scale_factor()))

    def _merken(self, k, pb, halter=None):
        fl = Gdk.cairo_surface_create_from_pixbuf(pb, self.get_scale_factor(), self.get_window()) if pb else None
        self.bilder[k] = (fl, halter)       # halter hält den Eintrag am Leben, damit id() eindeutig bleibt
        while len(self.bilder) > 24:
            self.bilder.popitem(last=False)
        return fl

    def bild_datei(self, pfad):
        """Für "Läuft gerade": Bild aus einer Datei, sofort oder später"""
        if not pfad:
            return None
        if pfad in self.bilder:
            return self.bilder[pfad][0]
        if pfad not in self.wartet:
            self.wartet.add(pfad)
            kante = self._kante()

            def fertig(pb):
                self.wartet.discard(pfad)
                self._merken(pfad, pb)
                self.queue_draw()
            im_faden(lambda: bild_laden(pfad, kante), fertig)
        return None

    def _symbol(self, name):
        kante = int(self.get_allocated_height() * 0.44)
        k = ("symbol", name, kante, Gtk.Settings.get_default().get_property("gtk-icon-theme-name"))
        if k not in self.bilder:
            th, pb = Gtk.IconTheme.get_default(), None
            for n in name.split("|"):
                if th.has_icon(n):
                    try:
                        pb = th.load_icon_for_scale(n, kante, self.get_scale_factor(), Gtk.IconLookupFlags.FORCE_SIZE)
                        break
                    except GLib.Error:
                        pass
            self._merken(k, pb)
        return self.bilder[k][0]

    # ------------------------------------------------------------- Malen
    def _malen(self, _w, cr):
        a = self.get_allocation()
        u = self.uebergang
        if not u:
            self._szene_malen(cr, a.width, a.height)
            return
        t = min(1.0, (time.monotonic() - u[1]) / 0.24)
        t = 1 - (1 - t) ** 3
        self._hintergrund(cr, a.width, a.height)
        weg = a.width * 0.05 * u[2]
        cr.push_group()
        cr.translate(weg * (1 - t), 0)
        self._szene_malen(cr, a.width, a.height)
        cr.pop_group_to_source()
        cr.paint()
        if t < 1:
            cr.set_source_surface(u[0], -weg * t, 0)
            cr.paint_with_alpha(1 - t)

    def _hintergrund(self, cr, b, h):
        if self.grund is None or self.grund[0] != (b, h, self.akzent):
            fl = self.get_window().create_similar_surface(cairo.CONTENT_COLOR, b, h)
            c = cairo.Context(fl)
            v = cairo.LinearGradient(0, 0, 0, h)
            v.add_color_stop_rgb(0, 0.075, 0.055, 0.065)
            v.add_color_stop_rgb(1, 0.035, 0.028, 0.035)
            c.set_source(v)
            c.paint()
            # ein Hauch der eigenen Akzentfarbe, wie Licht von der Leinwand
            r = cairo.RadialGradient(b * 0.27, h * 0.48, 0, b * 0.27, h * 0.48, h * 0.75)
            r.add_color_stop_rgba(0, *self.akzent, 0.20)
            r.add_color_stop_rgba(1, *self.akzent, 0)
            c.set_source(r)
            c.paint()
            self.grund = ((b, h, self.akzent), fl)
        cr.set_source_surface(self.grund[1], 0, 0)
        cr.paint()

    def _szene_malen(self, cr, b, h):
        if self.szene == "foto":
            self._foto_malen(cr, b, h)
            return
        self._hintergrund(cr, b, h)
        if self.szene == "spieler" and self.spieler:
            self._spieler_malen(cr, b, h)
        elif self.seite:
            self._seite_malen(cr, b, h, self.seite)

    def _text(self, cr, text, x, y, groesse, breite=None, fett=False, alpha=1.0, rechts=False, farbe=CREME, mitte=False,
              zeilen=1):
        l = PangoCairo.create_layout(cr)
        fd = Pango.FontDescription()
        fd.set_family(self.schrift)
        fd.set_absolute_size(groesse * Pango.SCALE)
        fd.set_weight(Pango.Weight.SEMIBOLD if fett else Pango.Weight.NORMAL)
        l.set_font_description(fd)
        l.set_text(text, -1)
        if breite:
            l.set_width(int(max(1, breite) * Pango.SCALE))
            l.set_ellipsize(Pango.EllipsizeMode.END)
            if zeilen > 1:
                l.set_height(-zeilen)
                l.set_wrap(Pango.WrapMode.WORD_CHAR)
        if mitte:
            l.set_alignment(Pango.Alignment.CENTER)
        w, hh = l.get_pixel_size()
        cr.set_source_rgba(*farbe, alpha)
        cr.move_to(x - w if rechts else x, y - (hh / 2 if zeilen == 1 else 0))
        PangoCairo.show_layout(cr, l)
        return w, hh

    @staticmethod
    def _rund(cr, x, y, b, h, r):
        r = min(r, b / 2, h / 2)
        cr.new_sub_path()
        cr.arc(x + b - r, y + r, r, -math.pi / 2, 0)
        cr.arc(x + b - r, y + h - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        cr.close_path()

    def _bild_malen(self, cr, fl, mx, my, kante, alpha=1.0, rund=True):
        s = self.get_scale_factor()
        bb, bh = fl.get_width() / s, fl.get_height() / s
        f = min(kante / bb, kante / bh)
        cr.save()
        cr.translate(mx - bb * f / 2, my - bh * f / 2)
        cr.scale(f, f)
        if rund:
            self._rund(cr, 0, 0, bb, bh, 12 / f)
            cr.clip()
        cr.set_source_surface(fl, 0, 0)
        cr.paint_with_alpha(alpha)
        cr.restore()

    # --- Menüseite
    def masse(self, b, h):
        """(x der Liste, Breite, y der ersten Zeile, Zeilenhöhe)"""
        return b * 0.50, b * 0.44, h * 0.235, h * 0.082

    def _seite_malen(self, cr, b, h, s):
        x, breite, y0, zh = self.masse(b, h)
        tief = self.kino.tiefe() > 1
        self._text(cr, ("‹  " if tief else "") + s.titel, x + zh * 0.35, h * 0.135, h * 0.050, breite - zh * 0.7, fett=True)
        # links: Bild zum Eintrag, sonst das Symbol
        mx, my, kante = b * 0.27, h * 0.48, h * 0.52
        e = s.eintraege[s.wahl] if s.eintraege else None
        fl = self.bilder.get(id(e), (None,))[0] if e is not None and e.bild else None
        if fl:
            al = min(1.0, (time.monotonic() - self._bild_da) / 0.25) if bewegung() else 1.0
            self._bild_malen(cr, fl, mx, my, kante, al)
        else:
            fl = self._symbol((e and e.symbol) or s.symbol or "boskoop-kino")
            if fl:
                self._bild_malen(cr, fl, mx, my, h * 0.40, rund=False)
        if not s.eintraege:
            if s.laedt:
                if time.monotonic() - s.seit > 0.25:
                    self._warten(cr, x + zh * 0.8, y0 + zh / 2, zh * 0.24)
                    self._text(cr, _("Einen Moment …"), x + zh * 1.4, y0 + zh / 2, h * 0.032, breite - zh * 1.6, alpha=0.7)
            else:
                self._text(cr, s.leer, x + zh * 0.35, y0 + zh * 0.2, h * 0.032, breite - zh * 0.7, alpha=0.75, zeilen=8)
        else:
            self._liste_malen(cr, x, y0, breite, zh, h, s)
        self._fuss(cr, b, h, x, breite, zh, s)

    def _liste_malen(self, cr, x, y0, breite, zh, h, s):
        n = len(s.eintraege)
        cr.save()
        cr.rectangle(x - 4, y0 - 2, breite + 8, zh * self.ZEILEN + 4)
        cr.clip()
        self._rund(cr, x, y0 + (s.balken - s.oben) * zh + zh * 0.05, breite, zh * 0.90, zh * 0.22)
        cr.set_source_rgb(*self.akzent)
        cr.fill()
        hell = 0.299 * self.akzent[0] + 0.587 * self.akzent[1] + 0.114 * self.akzent[2] > 0.68
        erste = max(0, int(s.oben))
        for i in range(erste, min(n, erste + self.ZEILEN + 2)):
            e = s.eintraege[i]
            my = y0 + (i - s.oben + 0.5) * zh
            nah = max(0.0, 1 - abs(i - s.balken)) > 0.5
            farbe = (0.10, 0.07, 0.08) if nah and hell else CREME
            rest = breite - zh * 0.7
            if e.pfeil:
                self._text(cr, "›", x + breite - zh * 0.32, my, h * 0.036, alpha=0.9 if nah else 0.45, rechts=True, farbe=farbe)
                rest -= zh * 0.45
            if e.unter:
                w, _h = self._text(cr, e.unter, x + zh * 0.35 + rest, my, h * 0.025, None if len(e.unter) < 14 else rest * 0.4,
                                   alpha=0.85 if nah else 0.55, rechts=True, farbe=farbe)
                rest -= w + zh * 0.3
            t = e.fortschritt() if e.fortschritt else None
            hoch = zh * 0.08 if t is not None else 0
            self._text(cr, e.titel, x + zh * 0.35, my - hoch, h * 0.037, rest, alpha=1 if nah else 0.86, farbe=farbe)
            if t is not None:
                by, bb = my + zh * 0.27, rest * 0.5
                self._rund(cr, x + zh * 0.35, by, bb, h * 0.006, 9)
                cr.set_source_rgba(*farbe, 0.28)
                cr.fill()
                self._rund(cr, x + zh * 0.35, by, max(bb * t, h * 0.006), h * 0.006, 9)
                cr.set_source_rgba(*farbe, 0.95)
                cr.fill()
        cr.restore()
        if n > self.ZEILEN:             # Rollbalken: wo in der langen Liste
            ges = zh * self.ZEILEN
            lang = max(ges * self.ZEILEN / n, zh * 0.4)
            self._rund(cr, x + breite + h * 0.014, y0 + (ges - lang) * s.oben / (n - self.ZEILEN), h * 0.005, lang, 9)
            cr.set_source_rgba(*CREME, 0.35)
            cr.fill()

    def _fuss(self, cr, b, h, x, breite, zh, s):
        teile = []
        if len(s.eintraege) > self.ZEILEN:
            teile.append(_("%d von %d") % (s.wahl + 1, len(s.eintraege)))
        if s.laedt and s.eintraege:
            teile.append(_("sucht weiter …"))
        if teile:
            self._text(cr, "  ·  ".join(teile), x + breite - zh * 0.35, h * 0.945, h * 0.022, alpha=0.5, rechts=True)
        sp = self.spieler
        if sp:
            self._text(cr, "♪  " + " · ".join(t for t in (sp["titel"], sp["kuenstler"]) if t), x + zh * 0.35, h * 0.945,
                       h * 0.022, breite * 0.65, alpha=0.6)
        self._text(cr, time.strftime("%H:%M"), b * 0.27, h * 0.945, h * 0.022, alpha=0.5)

    def _warten(self, cr, x, y, r):
        ph = time.monotonic() if bewegung() else 0
        cr.set_line_width(r * 0.28)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_source_rgba(*CREME, 0.8)
        cr.new_sub_path()
        cr.arc(x, y, r, ph * 4, ph * 4 + 4.2)
        cr.stroke()

    # --- "Läuft gerade"
    def balken_masse(self, b, h):
        return b * 0.52, h * 0.60, b * 0.40, h * 0.010

    def _spieler_malen(self, cr, b, h):
        sp = self.spieler
        mx, my, kante = b * 0.27, h * 0.48, h * 0.52
        fl = self.bild_datei(sp["bild"])
        if fl:
            self._bild_malen(cr, fl, mx, my, kante)
        else:
            fl = self._symbol("org.gnome.Rhythmbox3|rhythmbox|audio-x-generic")
            if fl:
                self._bild_malen(cr, fl, mx, my, h * 0.40, rund=False)
        x, y, breite, dick = self.balken_masse(b, h)
        self._text(cr, "‹  " + sp["liste"], x, h * 0.135, h * 0.030, breite, alpha=0.7)
        y1 = h * 0.29
        _w, hh = self._text(cr, sp["titel"], x, y1, h * 0.050, breite, fett=True, zeilen=2)
        y1 += hh + h * 0.012
        for t, al in ((sp["kuenstler"], 0.9), (sp["album"], 0.6)):
            if t:
                _w, hh = self._text(cr, t, x, y1 + h * 0.02, h * 0.032, breite, alpha=al)
                y1 += hh + h * 0.008
        self._rund(cr, x, y, breite, dick, 9)
        cr.set_source_rgba(*CREME, 0.22)
        cr.fill()
        t = sp["stelle"] / sp["dauer"] if sp["dauer"] else 0
        self._rund(cr, x, y, max(dick, breite * min(1, t)), dick, 9)
        cr.set_source_rgb(*self.akzent)
        cr.fill()
        yy = y + h * 0.045
        self._text(cr, zeit(sp["stelle"]), x, yy, h * 0.024, alpha=0.7)
        if sp["dauer"]:
            self._text(cr, "-" + zeit(sp["dauer"] - sp["stelle"]), x + breite, yy, h * 0.024, alpha=0.7, rechts=True)
        # Pause / Spielt als großes Zeichen in der Mitte unter dem Balken
        cx, cy, r = x + breite / 2, h * 0.72, h * 0.026
        cr.set_source_rgba(*CREME, 0.92)
        if sp["laeuft"]:
            for dx in (-0.55, 0.15):
                self._rund(cr, cx + dx * r, cy - r * 0.8, r * 0.4, r * 1.6, r * 0.12)
            cr.fill()
        else:
            cr.move_to(cx - r * 0.55, cy - r * 0.85)
            cr.line_to(cx + r * 0.85, cy)
            cr.line_to(cx - r * 0.55, cy + r * 0.85)
            cr.close_path()
            cr.fill()
        for r0, dx in ((-1, -h * 0.11), (1, h * 0.11)):
            for k in (0, 1):
                px = cx + dx + r0 * (k * r * 0.75 - r * 0.7)
                cr.move_to(px, cy - r * 0.55)
                cr.line_to(px + r0 * r * 0.75, cy)
                cr.line_to(px, cy + r * 0.55)
                cr.close_path()
            cr.set_source_rgba(*CREME, 0.7)
            cr.fill()
        if sp["danach"]:
            self._text(cr, _("Danach: %s") % sp["danach"], x, h * 0.83, h * 0.024, breite, alpha=0.55)

    # --- Diashow
    def foto_zeigen(self, pb, weich=True):
        fl = Gdk.cairo_surface_create_from_pixbuf(pb, self.get_scale_factor(), self.get_window())
        self.foto_alt = self.foto_neu if weich and bewegung() else None
        self.foto_neu, self.foto_t0 = fl, time.monotonic()
        self.bewegen()

    def _foto_malen(self, cr, b, h):
        cr.set_source_rgb(0, 0, 0)
        cr.paint()
        s = self.get_scale_factor()
        t = min(1.0, (time.monotonic() - self.foto_t0) / 0.7) if self.foto_alt is not None else 1.0
        for fl, al in ((self.foto_alt, 1 - t), (self.foto_neu, t)):
            if fl is None or al <= 0:
                continue
            bb, bh = fl.get_width() / s, fl.get_height() / s
            f = min(b / bb, h / bh, 2)
            cr.save()
            cr.translate((b - bb * f) / 2, (h - bh * f) / 2)
            cr.scale(f, f)
            cr.set_source_surface(fl, 0, 0)
            cr.paint_with_alpha(al)
            cr.restore()
        if self.foto_text:
            cr.set_source_rgba(0, 0, 0, 0.55)
            l = h * 0.028
            self._rund(cr, b / 2 - h * 0.22, h * 0.90, h * 0.44, h * 0.055, 99)
            cr.fill()
            fd = Pango.FontDescription()
            fd.set_family(self.schrift)
            fd.set_absolute_size(l * Pango.SCALE)
            la = PangoCairo.create_layout(cr)
            la.set_font_description(fd)
            la.set_text(self.foto_text, -1)
            w, hh = la.get_pixel_size()
            cr.set_source_rgb(*CREME)
            cr.move_to((b - w) / 2, h * 0.9275 - hh / 2)
            PangoCairo.show_layout(cr, la)

    # ------------------------------------------------------------- Wohin wurde geklickt?
    def treffer(self, x, y):
        """("zeile", i), ("zurueck",), ("stelle", 0..1), ("mitte",), ("links",), ("rechts",) oder None"""
        b, h = self.get_allocated_width(), self.get_allocated_height()
        lx, breite, y0, zh = self.masse(b, h)
        if y < h * 0.19 and x >= lx:
            return ("zurueck",)
        if self.szene == "menue" and self.seite and lx <= x <= lx + breite and y0 <= y < y0 + zh * self.ZEILEN:
            i = int((y - y0) / zh + self.seite.oben)
            return ("zeile", i) if 0 <= i < len(self.seite.eintraege) else None
        if self.szene == "spieler":
            px, py, pb, _d = self.balken_masse(b, h)
            if px <= x <= px + pb and abs(y - py) < h * 0.03:
                return ("stelle", (x - px) / pb)
            if abs(y - h * 0.72) < h * 0.06:
                for name, dx in (("links", -h * 0.11), ("mitte", 0), ("rechts", h * 0.11)):
                    if abs(x - px - pb / 2 - dx) < h * 0.05:
                        return (name,)
        return None
