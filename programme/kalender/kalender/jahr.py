"""Jahr: zwölf kleine Monate; je voller ein Tag, desto kräftiger die Farbe. Dazu der Mini-Monat der Seitenleiste."""
import datetime as dt
import math

from gi.repository import Gdk, Gtk

from . import malen
from .flaeche import Flaeche, Treffer, rechteck
from .malen import masse, mischen, text, zeilenhoehe
from .text import MONATE, TAGE, TG, anz, tag_lang

EIN = dt.timedelta(days=1)


def wochen(jahr, monat, beginn):
    """Raster eines Monats: 6 Wochen ab dem Wochenbeginn vor dem Ersten"""
    e = dt.date(jahr, monat, 1)
    return e - dt.timedelta(days=(e.weekday() - beginn) % 7)


class Jahr(Flaeche):
    def __init__(self, h):
        super().__init__(h)
        self.anker = dt.date.today()
        self.versatz = 0.0
        self.menge = {}
        self.fuer = None

    @property
    def tag(self):
        return self.anker

    def setzen(self, tag, animiert=True):
        self.anker = tag
        self.menge, self.fuer = {}, None
        self.queue_draw()

    def erster(self):
        return dt.date(self.anker.year, 1, 1)

    def blaettern(self, r):
        self.lauf(0.0, 1.0, lambda k: None, 1)
        t = self.anker
        self.setzen(t.replace(year=t.year + r, day=min(t.day, 28)))
        self.h.titel_neu()

    def titel(self):
        return str(self.anker.year)

    def neu_laden(self):
        self.menge, self.fuer = {}, None
        self.queue_draw()

    def hin(self, t):
        pass

    def zeit_bei(self, x, y):
        tr = self.bei(x, y)
        return tr.t if tr and tr.art == "tag" else None

    def _zaehlen(self):
        j = self.anker.year
        if self.fuer == j:
            return
        self.fuer, self.menge = j, {}
        for t in self.h.eintraege(dt.date(j, 1, 1), dt.date(j + 1, 1, 1)):
            if t.art in ("feiertag", "aufgabe"):
                continue
            # ein ganzer Tag zählt wie drei Stunden, damit Geburtstage nicht alles überstrahlen
            w = 180 if t.als_balken else max(30, min(600, t.dauer_minuten))
            d, n = max(t.erster_tag, dt.date(j, 1, 1)), 0
            while d <= t.letzter_tag and d.year == j and n < 366:
                a, k = self.menge.get(d, (0, 0))
                self.menge[d] = (a + w, k + 1)
                d, n = d + EIN, n + 1

    def _malen(self, cr):
        th = self.h.thema
        b, h = self.get_allocated_width(), self.get_allocated_height()
        cr.set_source_rgb(*th.basis)
        cr.paint()
        self._zaehlen()
        self.treffer = []
        sp = 4 if b > 760 else 3 if b > 520 else 2
        ze = math.ceil(12 / sp)
        rand, luft = 26, 26
        mb = min(330, (b - 2 * rand - (sp - 1) * luft) / sp)
        mh = (h - 24 - (ze - 1) * 10) / ze
        gb = sp * mb + (sp - 1) * luft
        x0 = (b - gb) / 2
        for m in range(12):
            self._monat(cr, th, x0 + m % sp * (mb + luft), 14 + m // sp * (mh + 10), mb, mh, m + 1)
        return False

    def _monat(self, cr, th, x, y, b, h, m):
        j, heute = self.anker.year, self.heute()
        fk = th.font(1.12, 700)
        jetzt = (j, m) == (heute.year, heute.month)
        text(cr, th, MONATE[m - 1], x + 3, y, fk, th.jetzt if jetzt else th.text)
        self.treffer.append(Treffer(x, y - 4, b, 24, dt.date(j, m, 1), "monat"))
        kh = zeilenhoehe(self, fk) + 5
        z = min(b / 7, (h - kh) / 7)
        zb = b / 7
        fw, ft = th.font(min(0.72, z / 24)), th.font(min(0.92, z / 23))
        wb = self.h.einst["wochenbeginn"]
        for i in range(7):
            w = (wb + i) % 7
            text(cr, th, TG[w][0], x + (i + 0.5) * zb, y + kh + z / 2 - zeilenhoehe(self, fw) / 2, fw, th.leise, mitte=True)
        a = wochen(j, m, wb)
        r = min(z, zb) / 2 - 1.2
        th_ = zeilenhoehe(self, ft)
        for i in range(42):
            d = a + dt.timedelta(days=i)
            if d.month != m or d.year != j:
                continue
            cx, cy = x + (i % 7 + 0.5) * zb, y + kh + (i // 7 + 1.5) * z
            menge = self.menge.get(d, (0, 0))[0]
            farbe = th.leise if d.weekday() > 4 else th.text
            if self.h.feiertag(d):
                farbe = th.jetzt
            if d == heute:
                cr.set_source_rgb(*th.jetzt)
                cr.arc(cx, cy, r, 0, 6.3)
                cr.fill()
                farbe = (1, 1, 1)
            elif menge:
                k = min(1.0, 0.13 + menge / 660)
                f = mischen(th.basis, th.akzent, k)
                malen.rund(cr, cx - r, cy - r, 2 * r, 2 * r, r * 0.55)
                cr.set_source_rgb(*f)
                cr.fill()
                if malen.kontrast(farbe, f) < 4:
                    farbe = (1, 1, 1) if malen.helligkeit(f) < 0.4 else (0, 0, 0)
            text(cr, th, str(d.day), cx, cy - th_ / 2, ft, farbe, mitte=True)
            self.treffer.append(Treffer(cx - zb / 2, cy - z / 2, zb, z, d, "tag"))

    def _tipp(self, _w, x, y, _k, tip):
        tr = self.bei(x, y)
        if not tr or tr.art != "tag":
            return False
        s = tag_lang(tr.t)
        f = self.h.feiertag(tr.t)
        n = self.menge.get(tr.t, (0, 0))[1]
        tip.set_text(s + ("\n" + f if f else "") + ("\n" + anz(n, "%d Termin", "%d Termine") if n else ""))
        tip.set_tip_area(rechteck(tr.x, tr.y, tr.b, tr.h))
        return True

    def besonders(self, art, wert, tr, ev):
        if art == "monat":
            self.h.zeigen(wert, "monat")
        elif art == "tag":
            self.h.tag_liste(wert, self, tr)

    def _druecken(self, w, ev):
        if ev.button == 1 and ev.type == Gdk.EventType._2BUTTON_PRESS:
            tr = self.bei(ev.x, ev.y)
            if tr and tr.art == "tag":
                self.h.karten_zu()
                self.h.zeigen(tr.t, "tag")
            return True
        return super()._druecken(w, ev)

    def rollen(self, dx, dy, rad):
        self._weg = getattr(self, "_weg", 0) + dx + dy
        if abs(self._weg) >= (1 if rad else 4) and not getattr(self, "_schon", False):
            self._schon = not rad
            self.blaettern(1 if self._weg > 0 else -1)
            self._weg = 0

    def ausrollen(self, achse):
        self._weg, self._schon = 0, False


class MiniMonat(Gtk.DrawingArea):
    """Kleiner Monat: klicken springt hin, ziehen und rollen blättert. Auch für die Datumsauswahl im Editor."""

    def __init__(self, thema, einst, gewaehlt, *, punkte=None, spanne=None, feiertag=None):
        super().__init__()
        self.thema, self.einst, self.gewaehlt = thema, einst, gewaehlt     # thema: Funktion
        self.punkte, self.spanne, self.feiertag = punkte, spanne, feiertag
        self.monat = dt.date.today().replace(day=1)
        self.tag = dt.date.today()
        self.unter = None
        self._weg = 0
        self.set_size_request(196, -1)
        self.set_can_focus(True)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.connect("draw", lambda _w, cr: self._malen(cr))
        self.connect("button-press-event", self._klick)
        self.connect("scroll-event", self._rollen)
        self.connect("motion-notify-event", self._maus)
        self.connect("leave-notify-event", self._maus)
        self.connect("key-press-event", self._taste)

    def do_get_preferred_height(self):
        return 190, 190

    def setzen(self, tag, monat=True):
        self.tag = tag
        if monat:
            self.monat = tag.replace(day=1)
        self.queue_draw()

    def blaettern(self, r):
        m = self.monat.year * 12 + self.monat.month - 1 + r
        self.monat = dt.date(max(1, m // 12), m % 12 + 1, 1)
        self.queue_draw()

    def _raster(self):
        b = self.get_allocated_width()
        return b / 7, 30, 22.5

    def _tag_bei(self, x, y):
        zb, oben, zh = self._raster()
        i, r = int(x // zb), int((y - oben - 17) // zh)
        if y < oben + 17 or not 0 <= i < 7 or not 0 <= r < 6:
            return None
        return wochen(self.monat.year, self.monat.month, self.einst["wochenbeginn"]) + dt.timedelta(days=r * 7 + i)

    def _malen(self, cr):
        th = self.thema()
        zb, oben, zh = self._raster()
        b = self.get_allocated_width()
        fk, f, fw = th.font(1.0, 700), th.font(0.88), th.font(0.72)
        heute = dt.date.today()
        ob, _oh = text(cr, th, MONATE[self.monat.month - 1], zb / 2 - 7, 5, fk, th.text)
        text(cr, th, str(self.monat.year), zb / 2 - 2 + ob, 5, th.font(1.0), th.leise)
        cr.set_line_width(1.8)
        cr.set_source_rgb(*th.leise)
        for x, d in ((b - 46, -1), (b - 16, 1)):
            cr.move_to(x - 2.5 * d, 9)
            cr.line_to(x + 2 * d, 14)
            cr.line_to(x - 2.5 * d, 19)
        cr.new_sub_path()
        cr.arc(b - 31, 14, 2.6, 0, 6.3)
        cr.stroke()
        wb = self.einst["wochenbeginn"]
        for i in range(7):
            text(cr, th, TG[(wb + i) % 7][0], (i + 0.5) * zb, oben, fw, th.leise, mitte=True)
        a = wochen(self.monat.year, self.monat.month, wb)
        volle = self.punkte(a, a + dt.timedelta(days=42)) if self.punkte else ()
        s0, s1 = self.spanne() if self.spanne else (self.tag, self.tag)
        fh = zeilenhoehe(self, f)
        for i in range(42):
            d = a + dt.timedelta(days=i)
            x, y = i % 7 * zb, oben + 17 + i // 7 * zh
            cx, cy = x + zb / 2, y + zh / 2
            if s0 <= d <= s1 and s0 != s1:
                cr.set_source_rgba(*th.text, 0.09)
                malen.rund(cr, x - (0 if d > s0 and i % 7 else -1), cy - 10, zb + (0 if d < s1 and i % 7 < 6 else -1), 20, 7,
                           d == s0 or i % 7 == 0, d == s1 or i % 7 == 6)
                cr.fill()
            elif d == self.tag and d != heute:
                cr.set_source_rgba(*th.text, 0.14)
                cr.arc(cx, cy, 10.5, 0, 6.3)
                cr.fill()
            elif d == self.unter and d != heute:
                cr.set_source_rgba(*th.text, 0.07)
                cr.arc(cx, cy, 10.5, 0, 6.3)
                cr.fill()
            farbe = th.leise if d.weekday() > 4 else th.text
            if self.feiertag and self.feiertag(d):
                farbe = th.jetzt
            if d == heute:
                cr.set_source_rgb(*th.jetzt)
                cr.arc(cx, cy, 10.5, 0, 6.3)
                cr.fill()
                farbe = (1, 1, 1)
            drin = d.month == self.monat.month
            text(cr, th, str(d.day), cx, cy - fh / 2 - 0.5, th.font(0.88, 600) if d in (heute, self.tag) else f,
                 farbe if drin or d == heute else (*farbe, 0.4), mitte=True)
            if d in volle and d != heute:
                cr.set_source_rgba(*th.leise, 0.9 if drin else 0.4)
                cr.arc(cx, cy + 9, 1.3, 0, 6.3)
                cr.fill()
        if self.has_visible_focus():
            Gtk.render_focus(self.get_style_context(), cr, 0, 0, b, self.get_allocated_height())
        return False

    def _klick(self, _w, ev):
        if ev.button != 1:
            return False
        b = self.get_allocated_width()
        if ev.y < 28:
            if ev.x > b - 62:
                if ev.x < b - 39:
                    self.blaettern(-1)
                elif ev.x < b - 23:
                    self.monat = dt.date.today().replace(day=1)
                    self.gewaehlt(dt.date.today(), False)
                else:
                    self.blaettern(1)
                self.queue_draw()
            return True
        d = self._tag_bei(ev.x, ev.y)
        if d:
            self.tag = d
            self.queue_draw()
            self.gewaehlt(d, ev.type == Gdk.EventType._2BUTTON_PRESS)
        return True

    def _maus(self, _w, ev):
        d = self._tag_bei(ev.x, ev.y) if ev.type == Gdk.EventType.MOTION_NOTIFY else None
        if d != self.unter:
            self.unter = d
            self.queue_draw()
        return False

    def _rollen(self, _w, ev):
        ok, dx, dy = ev.get_scroll_deltas()
        if not ok:
            r = ev.get_scroll_direction()[1]
            self.blaettern(-1 if r in (Gdk.ScrollDirection.UP, Gdk.ScrollDirection.LEFT) else 1)
            return True
        self._weg += dx + dy
        if abs(self._weg) > 2:
            self.blaettern(1 if self._weg > 0 else -1)
            self._weg = 0
        if ev.is_scroll_stop_event():
            self._weg = 0
        return True

    def _taste(self, _w, ev):
        d = {Gdk.KEY_Left: -1, Gdk.KEY_Right: 1, Gdk.KEY_Up: -7, Gdk.KEY_Down: 7}.get(ev.keyval)
        if d and not ev.state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.MOD1_MASK):
            self.setzen(self.tag + dt.timedelta(days=d))
            self.get_accessible().set_name(tag_lang(self.tag))
            return True
        if ev.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space):
            self.gewaehlt(self.tag, True)
            return True
        return False


__all__ = ["Jahr", "MiniMonat", "TAGE", "masse"]
