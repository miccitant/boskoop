"""Grundlage der gezeichneten Ansichten: Treffer suchen, auswählen, ziehen, rollen."""
import datetime as dt

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from .ical import EIN_TAG, Termin, lokal, mitternacht  # noqa: E402
from .malen import Lauf  # noqa: E402

SCHWELLE = 5            # so weit muss die Maus wandern, bis aus einem Klick ein Ziehen wird


def zeiger(widget, name):
    w = widget.get_window()
    if w and getattr(widget, "_zeiger", None) != name:
        widget._zeiger = name
        w.set_cursor(Gdk.Cursor.new_from_name(widget.get_display(), name) if name else None)


def rechteck(x, y, b, h):
    r = Gdk.Rectangle()
    r.x, r.y, r.width, r.height = int(x), int(y), max(1, int(b)), max(1, int(h))
    return r


class Treffer:
    __slots__ = ("x", "y", "b", "h", "t", "links", "rechts", "art")

    def __init__(self, x, y, b, h, t, art="termin", links=True, rechts=True):
        self.x, self.y, self.b, self.h, self.t, self.art, self.links, self.rechts = x, y, b, h, t, art, links, rechts

    def drin(self, x, y):
        return self.x <= x < self.x + self.b and self.y <= y < self.y + self.h


class Flaeche(Gtk.DrawingArea):
    """h ist das Fenster (siehe fenster.py); es kennt Daten, Farben, Auswahl und führt Änderungen aus."""

    def __init__(self, h):
        super().__init__()
        self.h = h
        self.treffer = []
        self.entwurf = None             # Termin, der gerade im Editor entsteht
        self.zug = None                 # laufendes Ziehen: dict
        self._druck = None
        self._lauf = None
        self._roll_uhr = 0
        self._achse = None
        self.set_can_focus(True)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.POINTER_MOTION_MASK
                        | Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK
                        | Gdk.EventMask.TOUCHPAD_GESTURE_MASK)
        self.connect("draw", lambda _w, cr: self._malen(cr))
        self.connect("button-press-event", self._druecken)
        self.connect("button-release-event", self._loslassen)
        self.connect("motion-notify-event", self._bewegt)
        self.connect("leave-notify-event", lambda *_a: zeiger(self, None))
        self.connect("scroll-event", self._gerollt)
        # zwei Finger spreizen oder zusammenziehen (Trackpad oder Bildschirm)
        self._kneif = Gtk.GestureZoom(widget=self)
        self._kneif.connect("begin", self._kneif_an)
        self._kneif.connect("scale-changed", lambda _g, f: self.kneifen(f, self._kneif_y))
        self._kneif.connect("end", lambda *_a: self._kneif_aus())
        self._kneif.connect("cancel", lambda *_a: self._kneif_aus())
        self._kneif_y, self._kneif_seit = None, 0
        self.connect("query-tooltip", self._tipp)
        self.set_has_tooltip(True)

    # ---------------------------------------------------------------- was die Ansichten liefern
    _griff = _hoehe = None          # Stand zu Beginn der Zwei-Finger-Geste, Höhe einer Stunde währenddessen
    druck = False                   # auf Papier gibt es kein „Jetzt“

    def heute(self):
        return dt.date(1, 1, 8) if self.druck else dt.date.today()

    def _malen(self, cr):
        raise NotImplementedError

    def zeit_bei(self, x, y):
        """Zeitpunkt (datetime) oder Tag (date) an dieser Stelle"""
        raise NotImplementedError

    def leerer_klick(self, x, y, ev):
        pass

    def ziehen(self, x, y, ev):
        pass

    def besonders(self, art, wert, tr, ev):
        """Klick auf etwas anderes als einen Termin (Tageszahl, „+3 weitere“ …)"""

    # ---------------------------------------------------------------- gemeinsames
    def bei(self, x, y):
        for tr in reversed(self.treffer):
            if tr.drin(x, y):
                return tr
        return None

    def rect_von(self, t):
        """Wo steht dieser Termin? Bei mehreren Stellen die größte sichtbare."""
        beste = None
        for tr in self.treffer:
            if tr.t is not None and tr.art in ("termin", "entwurf") and (tr.t.id == t.id or tr.t is t):
                y0, y1 = max(tr.y, self.oben()), min(tr.y + tr.h, self.get_allocated_height())
                if y1 > y0 and (beste is None or tr.b * (y1 - y0) > beste.width * beste.height):
                    beste = rechteck(tr.x, y0, tr.b, y1 - y0)
        return beste

    def oben(self):
        return 0

    def lauf(self, von, nach, setzen, ms=240, fertig=None):
        if self._lauf:
            self._lauf.halt()
        self._lauf = Lauf(self, von, nach, setzen, ms, fertig)

    def _tipp(self, _w, x, y, _k, tip):
        if self.zug:
            return False
        tr = self.bei(x, y)
        if not tr or tr.t is None or tr.art != "termin":
            return False
        text = self.h.kurztext(tr.t)
        tip.set_text(text)
        tip.set_tip_area(rechteck(tr.x, tr.y, tr.b, tr.h))
        return True

    # ---------------------------------------------------------------- Maus
    def _druecken(self, _w, ev):
        self.grab_focus()
        tr = self.bei(ev.x, ev.y)
        if ev.button == 3 or (ev.button == 1 and ev.state & Gdk.ModifierType.MOD1_MASK and ev.state & Gdk.ModifierType.CONTROL_MASK):
            t = tr.t if tr and tr.art == "termin" else None
            if t and t.id not in self.h.auswahl:
                self.h.auswaehlen([t])
            self.h.menue(t, ev, self.zeit_bei(ev.x, ev.y), self)
            return True
        if ev.button != 1:
            return False
        if ev.type == Gdk.EventType._2BUTTON_PRESS:
            self._druck = None
            if tr and tr.art == "termin":
                self.h.bearbeiten(tr.t, self, rechteck(tr.x, tr.y, tr.b, tr.h))
            elif not tr:
                self.doppelt(ev.x, ev.y)
            return True
        if ev.type != Gdk.EventType.BUTTON_PRESS:
            return False
        self._druck = (ev.x, ev.y, tr, self._kante(tr, ev.x, ev.y))
        return True

    def doppelt(self, x, y):
        w = self.zeit_bei(x, y)
        if w is not None:
            self.h.neu_bei(w, None, self)

    def _kante(self, tr, x, y):
        """Greift die Maus Anfang oder Ende eines Termins? "a", "e" oder None"""
        return None

    def _bewegt(self, _w, ev):
        if self._druck and not self.zug:
            x, y, tr, kante = self._druck
            if abs(ev.x - x) + abs(ev.y - y) > SCHWELLE:
                self._anfangen(x, y, tr, kante, ev)
        if self.zug:
            self.zug["x"], self.zug["y"] = ev.x, ev.y
            self.zug["kopie"] = bool(ev.state & Gdk.ModifierType.MOD1_MASK) and self.zug["art"] == "bewegen"
            self.ziehen(ev.x, ev.y, ev)
            self.queue_draw()
            return True
        if not ev.state & Gdk.ModifierType.BUTTON1_MASK:
            tr = self.bei(ev.x, ev.y)
            k = self._kante(tr, ev.x, ev.y)
            zeiger(self, self.kantenzeiger if k else "pointer" if tr and tr.art not in ("termin", "entwurf") else None)
        return False

    kantenzeiger = "ns-resize"

    def _anfangen(self, x, y, tr, kante, ev):
        if tr and tr.art not in ("termin", "entwurf"):
            self._druck = None
            return
        t = tr.t if tr else None
        if t is not None and not self.h.schreibbar(t):
            self._druck = None
            return
        self.h.karten_zu()
        if t is None:
            w = self.zeit_bei(x, y)
            if w is None or not self.h.kann_neu():
                self._druck = None
                return
            self.zug = dict(art="neu", start=w, t=None, geist=None, kopie=False, x=x, y=y)
        else:
            self.zug = dict(art={"a": "anfang", "e": "ende"}.get(kante, "bewegen"), start=self.zeit_bei(x, y), t=t, geist=t.kopie(),
                            kopie=False, x=x, y=y, dx=x - tr.x, dy=y - tr.y, tr=tr)
            zeiger(self, self.kantenzeiger if kante else "grabbing")

    def _loslassen(self, _w, ev):
        if ev.button != 1:
            return False
        druck, self._druck = self._druck, None
        zug, self.zug = self.zug, None
        zeiger(self, None)
        if zug:
            self.ziehen_ende()
            g = zug["geist"]
            if g is None:
                self.queue_draw()
            elif zug["art"] == "neu":
                self.h.neu_bei(g.beginn, g.ende, self, g.ganztags)
            elif zug["kopie"] or (g.beginn, g.ende, g.ganztags) != (zug["t"].beginn, zug["t"].ende, zug["t"].ganztags):
                self.h.verschoben(zug["t"], g.beginn, g.ende, g.ganztags, zug["kopie"], self)
            self.queue_draw()
            return True
        if not druck:
            return False
        tr = druck[2]
        if tr is None:
            self.h.auswaehlen([])
            self.leerer_klick(ev.x, ev.y, ev)
        elif tr.art == "termin":
            dazu = bool(ev.state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK))
            if tr.t.art == "aufgabe" and ev.x < tr.x + 22 and self.h.schreibbar(tr.t) and not dazu:
                self.h.abhaken(tr.t)
                return True
            self.h.auswaehlen([tr.t], dazu)
            if not dazu:
                self.h.karte_zeigen(tr.t, self, rechteck(tr.x, max(tr.y, self.oben()), tr.b, tr.y + tr.h - max(tr.y, self.oben())))
        elif tr.art != "entwurf":
            self.besonders(tr.art, tr.t, tr, ev)
        return True

    def ziehen_ende(self):
        pass

    def abbrechen(self):
        """Esc während des Ziehens"""
        if self.zug or self._druck:
            self.zug = self._druck = None
            self.ziehen_ende()
            zeiger(self, None)
            self.queue_draw()
            return True
        return False

    # ---------------------------------------------------------------- Rollen
    def _gerollt(self, _w, ev):
        ok, dx, dy = ev.get_scroll_deltas()
        if not ok:
            _o, r = ev.get_scroll_direction()
            dx, dy = {Gdk.ScrollDirection.UP: (0, -1), Gdk.ScrollDirection.DOWN: (0, 1), Gdk.ScrollDirection.LEFT: (-1, 0),
                      Gdk.ScrollDirection.RIGHT: (1, 0)}.get(r, (0, 0))
        if ev.state & Gdk.ModifierType.CONTROL_MASK:
            if dy:
                self.zoomen(1 - max(-1, min(1, dy)) * 0.12, ev.y)
            return True
        if ev.state & Gdk.ModifierType.SHIFT_MASK and not dx:
            dx, dy = dy, 0
        if self._achse is None and (dx or dy):
            self._achse = "x" if abs(dx) > abs(dy) else "y"
        if self._achse == "x":
            dy = 0
        else:
            dx = 0
        if dx or dy:
            self.h.karten_zu()
            self.rollen(dx, dy, not ok)
        if self._roll_uhr:
            GLib.source_remove(self._roll_uhr)
            self._roll_uhr = 0
        if ev.is_scroll_stop_event():
            self._ausgerollt()
        else:
            self._roll_uhr = GLib.timeout_add(140, self._ausgerollt)
        return True

    def _ausgerollt(self):
        self._roll_uhr = 0
        achse, self._achse = self._achse, None
        self.ausrollen(achse)
        return False

    def rollen(self, dx, dy, rad):
        pass

    def ausrollen(self, achse):
        pass

    def zoomen(self, faktor, y=None):
        pass

    def _kneif_an(self, g, _folge):
        ok, _x, y = g.get_bounding_box_center()
        self._kneif_y = y if ok else None
        self._kneif_seit = GLib.get_monotonic_time()
        self.h.karten_zu()

    def _kneif_aus(self):
        self._kneif_seit = GLib.get_monotonic_time()
        self.gekniffen()

    def kneift(self):
        """Läuft die Geste gerade (oder eben noch)? Touchégg schickt dazu Tasten für „Größer“, die dann doppelt wären."""
        return self._kneif.is_active() or GLib.get_monotonic_time() - self._kneif_seit < 400000

    def kneifen(self, faktor, y=None):
        """faktor: seit Beginn der Geste"""

    def gekniffen(self):
        pass


def geschoben(t, beginn, ganztags):
    """Kopie des Termins mit neuem Beginn und derselben Dauer; Wechsel zwischen ganztägig und Uhrzeit möglich"""
    if ganztags:
        tage = (t.ende - t.beginn).days if t.ganztags else (t.letzter_tag - t.erster_tag).days + 1
        b = beginn if not isinstance(beginn, dt.datetime) else beginn.date()
        return t.kopie(beginn=b, ende=b + dt.timedelta(days=max(1, tage)), ganztags=True)
    if t.ganztags:
        return t.kopie(beginn=beginn, ende=nach(beginn, 60), ganztags=False)
    return t.kopie(beginn=beginn, ende=nach(beginn, (t.ende - t.beginn).total_seconds() / 60), ganztags=False)


def nach(zeit, minuten):
    return lokal(dt.datetime.fromtimestamp(zeit.timestamp() + minuten * 60, tz=zeit.tzinfo))


def an_uhr(tag, minuten):
    """Uhrzeit nach der Wanduhr: Minute des Tages, auch über Mitternacht hinaus"""
    t, m = divmod(int(minuten), 1440)
    return lokal(mitternacht(tag + dt.timedelta(days=t)).replace(hour=m // 60, minute=m % 60))


def neuer_geist(h, beginn, ende, ganztags):
    k = h.daten.standard()
    return Termin(kal=k.uid if k else "", uid="neu", rid="", titel="", ort="", beginn=beginn, ende=ende, ganztags=ganztags, farbe="",
                  status="fest", frei=False, antwort="", art="termin", serie=False, reise=0, link="", erledigt=False, gaeste=())


__all__ = ["Flaeche", "Treffer", "rechteck", "zeiger", "geschoben", "nach", "an_uhr", "neuer_geist", "EIN_TAG"]
