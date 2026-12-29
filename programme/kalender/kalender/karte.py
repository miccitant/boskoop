"""Karte zu einem Termin: alles Wichtige auf einen Blick, zusagen, beitreten, bearbeiten."""
import datetime as dt
import html
import html.parser
import re

from gi.repository import Gdk, GLib, Gtk

from .felder import gast_zeile, knopf, wecker_worte, zonen_name
from .ical import NETZ, lokal
from .liste import Strich, Zeile, etikett
from .text import _, anz, dauer, tag_lang, uhr

LINK = re.compile(NETZ.pattern + r"|(?<![\w@.])[\w.+-]+@[\w-]+\.[\w.-]+[a-z]", re.I)


class _OhneHtml(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.aus, self.still = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.still += 1
        elif tag in ("br", "p", "div", "tr", "li", "h1", "h2", "h3"):
            self.aus.append("\n" + ("• " if tag == "li" else ""))

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.still = max(0, self.still - 1)
        elif tag in ("p", "div", "ul"):
            self.aus.append("\n")

    def handle_data(self, d):
        if not self.still:
            self.aus.append(d)


def klartext(t):
    """Google und Outlook schreiben Notizen als HTML"""
    if re.search(r"<(?:br|p|div|a|html|b|i|ul|span|table)[\s>/]", t or "", re.I):
        p = _OhneHtml()
        p.feed(t)
        t = "".join(p.aus)
    return re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+", "\n\n", t or "").strip()


def mit_links(t):
    """Text als Pango-Markup mit anklickbaren Adressen"""
    aus, i = [], 0
    for m in LINK.finditer(t):
        a = m.group(0).rstrip(".,;:!?")
        aus.append(html.escape(t[i:m.start()]))
        ziel = a if "://" in a else "mailto:" + a
        aus.append('<a href="%s">%s</a>' % (html.escape(ziel, True), html.escape(a if len(a) < 60 else a[:57] + "…")))
        i = m.start() + len(a)
    return "".join(aus) + html.escape(t[i:])


def zeitraum(t):
    """(erste Zeile, zweite Zeile)"""
    if t.ganztags:
        n = (t.ende - t.beginn).days
        if n <= 1:
            return tag_lang(t.beginn), _("ganztägig")
        return "%s –" % tag_lang(t.beginn, t.beginn.year != t.letzter_tag.year), tag_lang(t.letzter_tag) + "  ·  " + anz(n, "%d Tag", "%d Tage")
    if t.beginn.date() == t.ende.date() or t.dauer_minuten < 1440 and t.letzter_tag == t.beginn.date():
        d = t.dauer_minuten
        return tag_lang(t.beginn), uhr(t.beginn) + (" – " + uhr(t.ende) + "  ·  " + dauer(d) if d else "")
    return "%s, %s –" % (tag_lang(t.beginn, False), uhr(t.beginn)), "%s, %s" % (tag_lang(t.ende), uhr(t.ende))


class Blase(Gtk.Popover):
    """Blase am Termin; es ist immer nur eine offen"""

    def __init__(self, h, widget, rect):
        super().__init__(relative_to=widget, modal=True)
        self.h = h
        self.set_pointing_to(rect)
        b, x = widget.get_allocated_width(), rect.x + rect.width / 2
        breit = rect.width > b * 0.45
        self.set_position(Gtk.PositionType.BOTTOM if breit else Gtk.PositionType.RIGHT if x < b / 2 else Gtk.PositionType.LEFT)
        self.set_constrain_to(Gtk.PopoverConstraint.WINDOW)
        self.get_style_context().add_class("kalender")
        self.connect("closed", self._zu)

    def _zu(self, *_a):
        self.h.blase_zu(self)
        GLib.idle_add(lambda: self.destroy() and False)


class Karte(Blase):
    def __init__(self, h, t, widget, rect):
        super().__init__(h, widget, rect)
        self.t = t
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
        self.box.get_style_context().add_class("karte")
        self.box.set_size_request(312, -1)
        self.add(self.box)
        kal = h.daten.kalender.get(t.kal)
        # ---- Kopf
        kopf = Gtk.Box(spacing=11)
        kopf.pack_start(Strich(h.farbe(t)), False, False, 0)
        m = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        titel = etikett(t.titel or _("Ohne Titel"), "gross", brechen=True, breite=26)
        titel.set_selectable(True)
        titel.set_can_focus(False)
        m.pack_start(titel, False, False, 0)
        art = kal.name if kal else _("Schulferien") if t.kal == "ferien" else _("Feiertag") if t.art == "feiertag" else ""
        if t.status == "abgesagt":
            art += "  ·  " + _("Abgesagt")
        elif t.status == "vorlaeufig":
            art += "  ·  " + _("Vorläufig")
        m.pack_start(etikett(art, "klein"), False, False, 0)
        kopf.pack_start(m, True, True, 0)
        self.box.pack_start(kopf, False, False, 0)
        # ---- wann
        a, b = zeitraum(t) if t.art != "aufgabe" else (tag_lang(t.beginn), uhr(t.beginn) if not t.ganztags else "")
        self.wann = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        self.wann.pack_start(etikett(a), False, False, 0)
        if b:
            self.wann.pack_start(etikett(b), False, False, 0)
        self._zeile("x-office-calendar-symbolic", self.wann)
        self.regel = etikett(_("Wiederholt sich") if t.serie else "", "klein", brechen=True, breite=34)
        if t.serie:
            self.wann.pack_start(self.regel, False, False, 0)
        # ---- Videotreffen
        if t.link:
            self.box.pack_start(knopf(_("Videotreffen beitreten"), "camera-web-symbolic", klasse="suggested-action breit",
                                      tun=lambda: (h.web(t.link), self.popdown())), False, False, 0)
        if t.ort and t.ort.strip() != t.link:
            o = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            e = etikett("", brechen=True, breite=32)
            e.set_markup(mit_links(t.ort))
            e.connect("activate-link", self._link)
            o.pack_start(e, False, False, 0)
            if not re.match(r"https?://", t.ort):
                k = knopf(_("Auf der Karte zeigen"), klasse="link", tun=lambda: h.karte_ort(t.ort))
                k.set_halign(Gtk.Align.START)
                o.pack_start(k, False, False, 0)
            self._zeile("mark-location-symbolic", o)
        self.wecker = etikett("", "klein", brechen=True, breite=34)
        self.wecker.set_no_show_all(True)
        self._zeile("alarm-symbolic", self.wecker)
        # ---- Einladung
        if t.gaeste:
            g = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            zu = sum(x[2] == "ACCEPTED" for x in t.gaeste)
            g.pack_start(etikett(anz(len(t.gaeste), "%d Person eingeladen", "%d Personen eingeladen") + ", " + anz(zu, "%d zugesagt", "%d zugesagt"),
                                 "klein"), False, False, 0)
            gl = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            for x in t.gaeste[:40]:
                gl.pack_start(gast_zeile(x, organisator=t.organisator and x[1] == t.organisator[1]), False, False, 0)
            if len(t.gaeste) > 5:
                r = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, min_content_height=116)
                r.add(gl)
                gl = r
            g.pack_start(gl, False, False, 0)
            self._zeile("system-users-symbolic", g)
        ich = h.daten.meine_adressen(t.kal) if kal else []
        if t.antwort and not (t.organisator and t.organisator[1] in ich) and kal and kal.schreibbar:
            r = Gtk.Box(homogeneous=True)
            r.get_style_context().add_class("linked")
            for wert, wort in (("ACCEPTED", _("Zusagen")), ("TENTATIVE", _("Vielleicht")), ("DECLINED", _("Absagen"))):
                b = knopf(wort, tun=lambda w=wert: (self.popdown(), h.antworten(t, w)))
                if t.antwort == wert:
                    b.get_style_context().add_class("suggested-action")
                r.pack_start(b, True, True, 0)
            self.box.pack_start(r, False, False, 0)
        # ---- Notiz und Adresse
        notiz = klartext(t.notiz)
        if notiz:
            e = etikett("", brechen=True, breite=36)
            e.set_markup(mit_links(notiz[:6000]))
            e.set_selectable(True)
            e.set_can_focus(False)
            e.connect("activate-link", self._link)
            if len(notiz) > 260 or notiz.count("\n") > 7:
                r = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, min_content_height=140)
                r.add(e)
                e = r
            self._zeile("text-x-generic-symbolic", e)
        if t.url and t.url != t.link and re.match(r"https?://", t.url):
            e = etikett("", breite=34)
            e.set_markup(mit_links(t.url))
            e.connect("activate-link", self._link)
            self._zeile("insert-link-symbolic", e)
        # ---- unten
        if t.art != "feiertag":
            u = Gtk.Box(spacing=6)
            u.get_style_context().add_class("kartenfuss")
            darf = h.schreibbar(t)
            if darf:
                b = knopf(_("Bearbeiten"), tun=lambda: h.bearbeiten(t, widget, rect))
                u.pack_start(b, True, True, 0)
                # Kein set_default_widget: Geht der Editor auf, während die Karte noch ausblendet, merkt sich GTK diesen Knopf als
                # vorigen Standardknopf des Fensters und stürzt später ab, weil es ihn nicht mehr gibt.
                self.connect("key-press-event", self._taste, b)
            else:
                u.pack_start(etikett(_("Dieser Kalender lässt sich nur lesen."), "klein", brechen=True, breite=24), True, True, 0)
            mehr = knopf(symbol="view-more-symbolic", tipp=_("Mehr"))
            mehr.connect("clicked", lambda b: h.termin_menue(t, b))
            u.pack_end(mehr, False, False, 0)
            if darf:
                u.pack_end(knopf(symbol="user-trash-symbolic", tipp=_("Löschen"), tun=lambda: (self.popdown(), h.loeschen([t]))), False, False, 0)
            self.box.pack_start(u, False, False, 0)
        self.box.show_all()
        if t.art != "feiertag" and (t.serie or t.wecker or not t.ganztags):
            h.daten.eintrag(t, self._mehr)

    def _taste(self, _w, ev, b):
        """Eingabetaste: bearbeiten, außer ein anderer Knopf ist gerade dran"""
        dran = self.h.get_focus()
        if ev.keyval not in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) or isinstance(dran, Gtk.Button) and dran is not b and dran.is_ancestor(self):
            return False
        b.clicked()
        return True

    def _zeile(self, symbol, w):
        r = Gtk.Box(spacing=10)
        b = Gtk.Image.new_from_icon_name(symbol, Gtk.IconSize.MENU)
        b.set_valign(Gtk.Align.START)
        b.get_style_context().add_class("leise")
        r.pack_start(b, False, False, 0)
        r.pack_start(w, True, True, 0)
        self.box.pack_start(r, False, False, 0)
        if w.get_no_show_all():
            r.set_no_show_all(True)
        return r

    def _link(self, _e, ziel):
        self.h.web(ziel)
        return True

    def _mehr(self, e, fehler):
        """Was erst beim Dienst nachgelesen werden muss: Regel, Erinnerungen, Zeitzone"""
        if fehler or e is None or not self.get_mapped() and not self.get_visible():
            return
        if e.regel:
            self.regel.set_text(e.regel.worte())
        if e.wecker:
            self.wecker.set_text("\n".join(wecker_worte(w, e.ganztags) for w in e.wecker[:4]))
            self.wecker.show()
            r = self.wecker.get_parent()
            r.set_no_show_all(False)
            r.show_all()
        z = e.beginn.tzinfo if isinstance(e.beginn, dt.datetime) else None
        if z is not None and getattr(z, "key", None) and e.beginn.utcoffset() != lokal(e.beginn).utcoffset() and z.key not in ("UTC", "Etc/UTC"):
            w = etikett("%s – %s %s" % (uhr(e.beginn), uhr(e.ende), zonen_name(z.key)), "klein")
            w.show()
            self.wann.pack_start(w, False, False, 0)


class Tagesblase(Blase):
    """Alles an einem Tag (aus Monat und Jahr)"""

    def __init__(self, h, tag, widget, rect):
        super().__init__(h, widget, rect)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.get_style_context().add_class("karte")
        box.set_size_request(300, -1)
        kopf = Gtk.Box(spacing=6)
        kopf.pack_start(etikett(tag_lang(tag), "gross"), True, True, 0)
        if h.kann_neu():
            kopf.pack_end(knopf(symbol="list-add-symbolic", tipp=_("Neuer Termin"), klasse="flach",
                                tun=lambda: (self.popdown(), h.neu_bei(tag, None, widget, None))), False, False, 0)
        box.pack_start(kopf, False, False, 0)
        f = h.feiertag(tag)
        if f:
            box.pack_start(etikett(f, "rot"), False, False, 0)
        ts = [t for t in h.eintraege(tag, tag + dt.timedelta(days=1)) if t.kal != "feiertage"]
        li = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        for t in ts:
            li.add(Zeile(h, t, tag))
        li.connect("row-activated", lambda _l, z: h.karte_zeigen(z.t, widget, rect))
        if ts:
            r = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True, max_content_height=300)
            r.add(li)
            box.pack_start(r, True, True, 0)
        else:
            box.pack_start(etikett(_("Keine Termine"), "leer", x=0.5), False, False, 14)
        b = knopf(_("Tag öffnen"), klasse="flach", tun=lambda: (self.popdown(), h.zeigen(tag, "tag")))
        box.pack_start(b, False, False, 0)
        self.add(box)
        box.show_all()
