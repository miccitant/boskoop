"""Schnelleingabe: ein Satz, daraus wird ein Termin. Erkanntes leuchtet, darunter steht, was dabei herauskommt."""
import datetime as dt

from gi.repository import GLib, Gtk, Pango

from . import malen
from .felder import Menuknopf, ans_ende, kalender_liste, knopf
from .ical import Entwurf
from .karte import Blase, zeitraum
from .liste import etikett
from .schnell import verstehen
from .text import _


def entwurf_aus(h, fund, kal=None, vorgabe=None):
    """Fund der Schnelleingabe -> Entwurf mit den eingestellten Vorgaben"""
    from .fenster import vorgabe_wecker
    b, e, ganz = fund.zeiten(vorgabe, h.einst["dauer"])
    if fund.kalender:
        k = next((k for k in h.daten.schreibbare() if k.name.casefold().startswith(fund.kalender.casefold())), None)
        kal = k.uid if k else kal
    if kal is None:
        k = h.daten.standard()
        kal = k.uid if k else None
    if fund.wecker is None:
        w = vorgabe_wecker(h.einst, ganz)
    else:
        w = [("vor", fund.wecker if not ganz or fund.wecker % 1440 else fund.wecker - h.einst["ganztags_um"] * 60, None)]
    return Entwurf(titel=fund.titel, ort=fund.ort, beginn=b, ende=e, ganztags=ganz, regel=fund.regel, kal=kal, wecker=w)


class Schnell(Blase):
    def __init__(self, h, widget, rect, text=""):
        super().__init__(h, widget, rect)
        self.set_position(Gtk.PositionType.BOTTOM)
        self.fund = None
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.get_style_context().add_class("karte")
        box.set_size_request(420, -1)
        self.eingabe = Gtk.Entry(text=text, placeholder_text=_("Mittagessen mit Anna Freitag 12–13 Uhr im Café"))
        self.eingabe.get_style_context().add_class("titelfeld")
        self.eingabe.connect("changed", lambda *_a: self._lesen())
        self.eingabe.connect("activate", lambda *_a: self._fertig())
        box.pack_start(self.eingabe, False, False, 0)
        reihe = Gtk.Box(spacing=8)
        self.kal = Menuknopf(lambda: kalender_liste(h.daten), getattr(h.daten.standard(), "uid", None), nur_punkt=True)
        self.kal.connect("gewaehlt", lambda *_a: self._lesen())
        reihe.pack_start(self.kal, False, False, 0)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.was, self.wann = etikett("", "titel"), etikett("", "klein")
        v.pack_start(self.was, False, False, 0)
        v.pack_start(self.wann, False, False, 0)
        reihe.pack_start(v, True, True, 0)
        box.pack_start(reihe, False, False, 0)
        u = Gtk.Box(spacing=6)
        u.get_style_context().add_class("kartenfuss")
        u.pack_start(knopf(_("Mehr angeben …"), klasse="flach", tun=self._mehr), False, False, 0)
        self.ok = knopf(_("Hinzufügen"), klasse="suggested-action", tun=self._fertig)
        u.pack_end(self.ok, False, False, 0)
        box.pack_start(u, False, False, 0)
        self.add(box)
        box.show_all()
        self._lesen()
        self.connect("map", lambda *_a: GLib.idle_add(ans_ende, self.eingabe))

    def _entwurf(self):
        a = self.h.ansicht.tag
        vorgabe = a if a > dt.date.today() and self.fund.tag is None and self.fund.von is None else None
        return entwurf_aus(self.h, self.fund, self.kal.wert, vorgabe)

    def _lesen(self):
        text = self.eingabe.get_text()
        self.fund = f = verstehen(text)
        attr = Pango.AttrList()
        c = malen.lesbar(self.h.thema.akzent, self.h.thema.basis, self.h.thema.text)
        for a, b, _art in f.stellen:
            fg = Pango.attr_foreground_new(*(int(x * 65535) for x in c))
            fg.start_index, fg.end_index = len(text[:a].encode()), len(text[:b].encode())
            attr.insert(fg)
        self.eingabe.set_attributes(attr)
        e = self._entwurf()
        if e.kal != self.kal.wert:
            self.kal.setzen(e.kal)
        self.ok.set_sensitive(bool(text.strip()) and bool(e.kal))
        from .flaeche import neuer_geist
        g = neuer_geist(self.h, e.beginn, e.ende, e.ganztags)
        g.titel, g.ort, g.kal = e.titel, e.ort, e.kal
        if text.strip():
            z = zeitraum(g)
            teile = [z[0] + (" " if z[0].endswith("–") else ", ") + z[1]] + ([e.regel.worte()] if e.regel else []) + ([e.ort] if e.ort else [])
            self.was.set_text(e.titel or _("Neuer Termin"))
            self.wann.set_text("  ·  ".join(teile))
            self.wann.set_tooltip_text("\n".join(teile))
        else:
            self.was.set_text(_("Einfach drauflosschreiben"))
            self.wann.set_text(_("Tag, Uhrzeit, Ort und „jeden Montag“ werden erkannt."))
        self.h.entwurf_zeigen(g if text.strip() else None)

    def _mehr(self):
        e = self._entwurf()
        self._weg()
        self.h.entwurf_bearbeiten(e)

    def _fertig(self):
        if self.ok.get_sensitive():
            e = self._entwurf()
            self._weg()
            e.titel = e.titel or _("Neuer Termin")
            self.h.anlegen(e, zeigen=True)

    def _weg(self):
        self.h.entwurf_zeigen(None)
        self.popdown()

    def _zu(self, *a):
        self.h.entwurf_zeigen(None)
        super()._zu(*a)
