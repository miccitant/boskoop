"""Eine Kalenderdatei (.ics) hineinladen: zeigt, was darin steht, und fragt nach dem Kalender. Einladungen lassen sich beantworten."""
from gi.repository import Gtk

from . import ical
from .felder import Menuknopf, kalender_liste, knopf
from .ical import EIN_TAG, lokal
from .liste import Strich, etikett
from .text import C_, _, anz, tag_mittel, uhr


class Hinein(Gtk.Window):
    def __init__(self, h, text, k=None, name=""):
        super().__init__(title=_("Kalenderdatei"), transient_for=h, modal=True, window_position=Gtk.WindowPosition.CENTER_ON_PARENT,
                         default_width=440, resizable=False, type_hint=1)
        self.h = h
        self.eintraege, kname, self.methode, _zonen = ical.eintraege(text)
        if not self.eintraege:
            raise ValueError("leer")
        self.termine = [(u, cs) for u, cs in self.eintraege if cs[0].isa() == ical.I.ComponentKind.VEVENT_COMPONENT]
        self.aufgaben = [(u, cs) for u, cs in self.eintraege if cs[0].isa() != ical.I.ComponentKind.VEVENT_COMPONENT]
        self.get_style_context().add_class("kalender")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin=18)
        einladung = self.methode == "REQUEST" and len(self.termine) == 1
        absage = self.methode == "CANCEL" and self.termine
        g = ical.gemeinsames(self.eintraege[0][1][0])
        if einladung and g["organisator"]:
            kopf = _("Einladung von %s") % g["organisator"][0]
        elif absage:
            kopf = _("Abgesagt")
        elif len(self.eintraege) == 1:
            kopf = _("Diesen Eintrag hinzufügen?")
        else:
            kopf = _("%s hineinladen?") % " ".join(x for x in (
                anz(len(self.termine), "%d Termin", "%d Termine") if self.termine else "", _("und") if self.termine and self.aufgaben else "",
                anz(len(self.aufgaben), "%d Aufgabe", "%d Aufgaben") if self.aufgaben else "") if x)
        box.pack_start(etikett(kopf, "gross", brechen=True), False, False, 0)
        if kname and len(self.eintraege) > 1:
            box.pack_start(etikett(kname, "klein"), False, False, 0)
        li = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        for _u, cs in self.eintraege[:60]:
            li.pack_start(self._zeile(cs[0]), False, False, 0)
        if len(self.eintraege) > 60:
            li.pack_start(etikett(_("und %d weitere") % (len(self.eintraege) - 60), "klein"), False, False, 0)
        r = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True, max_content_height=260)
        r.add(li)
        box.pack_start(r, True, True, 0)
        # ---- wohin
        self.wahl = {}
        for art, liste, wort in (("Calendar", self.termine, C_("einer", "Kalender")), ("Task List", self.aufgaben, _("Liste"))):
            if not liste or absage:
                continue
            std = k if k and k.art == art else h.daten.standard(art)
            z = Gtk.Box(spacing=8)
            z.pack_start(etikett(wort, "beschriftung"), False, False, 0)
            m = Menuknopf(lambda art=art: kalender_liste(h.daten, art) + [None, ("neu", _("Neuer Kalender „%s“") % (kname or name or _("Importiert")))]
                          , std.uid if std else "neu")
            z.pack_start(m, False, False, 0)
            box.pack_start(z, False, False, 0)
            self.wahl[art] = m
        self.name = kname or name or _("Importiert")
        u = Gtk.Box(spacing=6)
        u.get_style_context().add_class("kartenfuss")
        if einladung:
            for wert, wort, kl in (("ACCEPTED", _("Zusagen"), "suggested-action"), ("TENTATIVE", _("Vielleicht"), None), ("DECLINED", _("Absagen"), None)):
                u.pack_end(knopf(wort, klasse=kl, tun=lambda w=wert: self._los(w)), False, False, 0)
        elif absage:
            u.pack_end(knopf(_("Aus dem Kalender entfernen"), klasse="suggested-action", tun=self._absage), False, False, 0)
        else:
            b = knopf(_("Hinzufügen"), klasse="suggested-action", tun=self._los)
            b.set_can_default(True)
            u.pack_end(b, False, False, 0)
            self.b = b
        u.pack_end(knopf(_("Abbrechen"), tun=self.destroy), False, False, 0)
        box.pack_start(u, False, False, 0)
        self.add(box)
        box.show_all()
        self.connect("key-press-event", lambda _w, ev: ev.keyval == 0xff1b and (self.destroy() or True))

    def _zeile(self, c):
        g = ical.gemeinsames(c)
        r = Gtk.Box(spacing=9)
        r.pack_start(Strich(g["farbe"] or "#8e8e93"), False, False, 0)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        v.pack_start(etikett(g["titel"] or _("Ohne Titel"), "titel"), False, False, 0)
        b, e = ical.anfang_ende(c)
        if c.isa() != ical.I.ComponentKind.VEVENT_COMPONENT:
            b = ical.lesen(c).faellig
            e = None
        w = ""
        if b is not None:
            b, e = lokal(b), lokal(e)
            if hasattr(b, "hour"):
                w = tag_mittel(b.date()) + ", " + uhr(b) + (" – " + uhr(e) if e and e.date() == b.date() else "")
            else:
                w = tag_mittel(b) + (" – " + tag_mittel(e - EIN_TAG) if e and e - EIN_TAG > b else "")
        r_ = c.get_first_property(ical.P.RRULE_PROPERTY)
        if r_:
            w += "  ·  " + ical.Regel.lesen(r_.get_value_as_string()).worte()
        v.pack_start(etikett("  ·  ".join(x for x in (w, g["ort"].replace("\n", ", ")) if x), "klein"), False, False, 0)
        r.pack_start(v, True, True, 0)
        return r

    def _los(self, antwort=None):
        h = self.h
        teile = [(art, m.wert, self.termine if art == "Calendar" else self.aufgaben) for art, m in self.wahl.items()]
        self.destroy()

        def hin(kal, liste):
            if antwort:
                meine = h.daten.meine_adressen(kal)
                for _u, cs in liste:
                    if not any([ical.antworten(c, meine, antwort) for c in cs]):
                        # unter keiner bekannten Adresse eingeladen: trotzdem eintragen
                        continue

            def fertig(s, f):
                h._nach(_("%d Einträge hinzugefügt") % len(liste) if len(liste) > 1 else _("Hinzugefügt"), s, f)
                if not f and antwort and liste:
                    b, _e = ical.anfang_ende(liste[0][1][0])
                    t = ical.Termin(kal=kal, uid=liste[0][0], rid="", organisator=ical.gemeinsames(liste[0][1][0])["organisator"],
                                    titel=ical.gemeinsames(liste[0][1][0])["titel"])
                    h._antwort_mail(t, antwort)
            h.daten.einfuegen(kal, liste, fertig)
            b, _e = ical.anfang_ende(liste[0][1][0])
            if b is not None and liste is self.termine:
                b = lokal(b)
                h.gehe(b.date() if hasattr(b, "hour") else b)
        for art, kal, liste in teile:
            if kal == "neu":
                from .malen import FARBEN
                h.daten.kalender_neu(self.name, FARBEN[5], art, None, lambda u, f, li=liste: h._nach(None, None, f) if f else self._wenn_da(u, li, hin))
            else:
                hin(kal, liste)

    def _wenn_da(self, uid, liste, hin):
        """Der neue Kalender taucht gleich in der Liste auf"""
        from gi.repository import GLib
        n = [0]

        def nachsehen():
            n[0] += 1
            if uid in self.h.daten.kalender:
                hin(uid, liste)
                return False
            return n[0] < 100
        GLib.timeout_add(60, nachsehen)

    def _absage(self):
        h, uids = self.h, {u for u, _c in self.termine}
        self.destroy()
        d = h.daten
        ts = [t for fach in d.cache.values() for li in fach.values() for t in li if t.uid in uids]
        if ts:
            h.loeschen(ts[:1], "alle")
        else:
            h.melden(_("Dieser Termin steht nicht im Kalender."))
