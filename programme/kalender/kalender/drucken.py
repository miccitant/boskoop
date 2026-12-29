"""Drucken und als PDF sichern: Tag, Woche, Monat, Jahr wie auf dem Bildschirm (immer hell), Liste und Aufgaben als Tabelle."""
import datetime as dt

import gi
gi.require_version("PangoCairo", "1.0")
from gi.repository import GLib, Gtk, Pango, PangoCairo  # noqa: E402

from . import malen
from .felder import Menuknopf
from .jahr import Jahr
from .karte import zeitraum
from .liste import etikett
from .monat import Monat
from .tage import Tage
from .text import C_, _, tag_lang

HELL = {"theme_base_color": (1, 1, 1), "theme_text_color": (0.1, 0.1, 0.12), "theme_bg_color": (1, 1, 1), "theme_selected_bg_color": (0, 0.48, 1),
        "theme_selected_fg_color": (1, 1, 1)}


class HellesThema(malen.Thema):
    """Papier ist weiß, egal wie der Bildschirm aussieht"""

    def lesen(self):
        super().lesen()
        self.basis, self.text, self.grund = HELL["theme_base_color"], HELL["theme_text_color"], HELL["theme_bg_color"]
        self.akzent, self.dunkel = HELL["theme_selected_bg_color"], False
        self.leise = malen.mischen(self.basis, self.text, 0.6)
        self.linie = malen.mischen(self.basis, self.text, 0.2)
        self.linie_schwach = malen.mischen(self.basis, self.text, 0.1)
        self.neben = malen.mischen(self.basis, self.text, 0.03)
        self._stile = {}


class Vertreter:
    """Tut vor den Ansichten so, als wäre er das Fenster, mit eigenen Farben und Einstellungen"""

    def __init__(self, h, **einst):
        self._h = h
        self.thema = HellesThema(h)
        self.einst = dict(h.einst, vergangenes=False, **einst)
        self.auswahl, self.gewaehlt, self.blase = set(), [], None

    def __getattr__(self, n):
        return getattr(self._h, n)


def _ansicht(v, art, tag, b, h):
    w = Tage(v, art) if art in ("tag", "tage", "woche") else Monat(v) if art == "monat" else Jahr(v)
    w.druck = True
    w.get_allocated_width, w.get_allocated_height = lambda: int(b), lambda: int(h)
    w.setzen(tag, False)
    return w


def _naechste(art, tag, n, anzahl):
    """Beginn der n-ten Seite"""
    if art == "tag":
        return tag + dt.timedelta(days=n)
    if art == "tage":
        return tag + dt.timedelta(days=n * anzahl)
    if art == "woche":
        return tag + dt.timedelta(days=7 * n)
    if art == "monat":
        m = tag.year * 12 + tag.month - 1 + n
        return dt.date(m // 12, m % 12 + 1, 1)
    return dt.date(tag.year + n, 1, 1)


class Druck:
    def __init__(self, h):
        self.h = h
        self.art = h.art
        self.tag = h.ansicht.tag if h.art != "aufgaben" else dt.date.today()
        self.menge = 1 if h.art != "liste" else 30
        self.zeilen = None
        self.versuche = 0
        op = self.op = Gtk.PrintOperation(job_name=C_("einer", "Kalender"), unit=Gtk.Unit.POINTS, use_full_page=False, embed_page_setup=True, n_pages=1,
                                          custom_tab_label=C_("einer", "Kalender"))
        s = Gtk.PageSetup()
        s.set_paper_size_and_default_margins(Gtk.PaperSize.new(None))
        if self.art in ("woche", "monat", "jahr", "tage"):
            s.set_orientation(Gtk.PageOrientation.LANDSCAPE)
        op.set_default_page_setup(s)
        op.connect("create-custom-widget", self._wahl)
        op.connect("begin-print", self._beginnen)
        op.connect("paginate", self._einteilen)
        op.connect("draw-page", self._seite)

    def _wahl(self, _op):
        """Reiter im Druckdialog: was gedruckt wird"""
        from .fenster import ansicht_name
        g = Gtk.Grid(row_spacing=10, column_spacing=12, margin=18)
        arten = [(a, ansicht_name(a, self.h.einst)) for a in ("tag", "tage", "woche", "monat", "jahr", "liste", "aufgaben")]

        def mengen():
            if self.art == "liste":
                return [(n, _("%d Tage") % n) for n in (7, 14, 30, 60, 90, 180, 365)]
            return [(n, str(n)) for n in (1, 2, 3, 4, 6, 8, 12)]
        m = Menuknopf(mengen, self.menge)
        wort = etikett("", x=1.0)

        def nachziehen():
            wort.set_text(_("Zeitraum") if self.art == "liste" else _("Seiten"))
            wort.set_visible(self.art != "aufgaben")
            m.set_visible(self.art != "aufgaben")

        def art(_w, a):
            self.art = a
            self.menge = 30 if a == "liste" else 1
            m.setzen(self.menge)
            nachziehen()
        a = Menuknopf(lambda: arten, self.art)
        a.connect("gewaehlt", art)
        m.connect("gewaehlt", lambda _w, n: setattr(self, "menge", n))
        for w in (a, m):
            w.set_halign(Gtk.Align.START)
        g.attach(etikett(_("Ansicht"), x=1.0), 0, 0, 1, 1)
        g.attach(a, 1, 0, 1, 1)
        g.attach(wort, 0, 1, 1, 1)
        g.attach(m, 1, 1, 1, 1)
        g.attach(etikett(_("Ausgeblendete Kalender werden nicht gedruckt. Quer- oder Hochformat steht unter „Seite einrichten“."), "klein", brechen=True, breite=52),
                 0, 2, 2, 1)
        g.get_style_context().add_class("kalender")
        g.show_all()
        nachziehen()
        return g

    # ---------------------------------------------------------------- Daten
    def _spanne(self):
        if self.art == "liste":
            return self.tag, self.tag + dt.timedelta(days=self.menge)
        if self.art == "monat":
            a = _naechste("monat", self.tag, 0, 0)
            return a - dt.timedelta(days=7), _naechste("monat", self.tag, self.menge, 0) + dt.timedelta(days=14)
        if self.art == "jahr":
            return dt.date(self.tag.year, 1, 1), dt.date(self.tag.year + self.menge, 1, 1)
        n = self.h.einst["tage_anzahl"]
        a = self.tag - dt.timedelta(days=7 if self.art == "woche" else 0)
        return a, _naechste(self.art, self.tag, self.menge, n) + dt.timedelta(days=7)

    def _beginnen(self, op, ctx):
        self.zeilen = None
        self.versuche = 0
        if self.art not in ("liste", "aufgaben"):
            op.set_n_pages(self.menge)
        elif self.art == "liste":
            self.h.eintraege(*self._spanne())      # anstoßen

    def _einteilen(self, op, ctx):
        """Wird gerufen, bis alles geladen ist"""
        self.versuche += 1
        if self.art != "aufgaben":
            a, b = self._spanne()
            self.h.daten.termine(a, b)
            if not self.h.daten.geladen(a, b) and self.versuche < 400:
                GLib.usleep(15000)
                while GLib.MainContext.default().pending() and self.versuche % 2:
                    GLib.MainContext.default().iteration(False)
                return False
            self.h._cache.clear()
        if self.art in ("liste", "aufgaben"):
            self._umbrechen(op, ctx)
        return True

    # ---------------------------------------------------------------- Seiten
    def _kopf(self, cr, v, titel, b):
        """Titel links, Kalender mit ihren Farben rechts; liefert die Höhe"""
        th = v.thema
        malen.text(cr, th, titel, 0, 0, th.font(1.9, 700), th.text, b * 0.55)
        ks = [k for k in self.h.daten.kalender.values() if k.sichtbar and k.konto_art != "contacts" and k.aufgaben == (self.art == "aufgaben")]
        x, y, f = b, 5, th.font(0.88)
        for k in sorted(ks, key=lambda k: k.name.casefold(), reverse=True)[:14]:
            br, ho = malen.masse(th.widget, k.name, f)
            if x - br - 16 < b * 0.56:
                x, y = b, y + ho + 1
            if y > 24:
                break
            x -= br
            malen.text(cr, th, k.name, x, y, f, th.leise)
            cr.new_path()
            cr.arc(x - 7, y + ho / 2, 3.4, 0, 6.3)
            cr.set_source_rgb(*malen.rgb(k.farbe))
            cr.fill()
            x -= 22
        return 42

    def _seite(self, _op, ctx, nr):
        cr = ctx.get_cairo_context()
        pb, ph = ctx.get_width(), ctx.get_height()
        if self.art in ("liste", "aufgaben"):
            self._liste_malen(cr, nr, pb)
            return
        # So viele Bildpunkte breit, dass die Schrift auf Papier etwa 8 bis 9 Punkt hat
        masst = 0.72
        cr.scale(masst, masst)
        b, h = pb / masst, ph / masst
        v = Vertreter(self.h)
        tag = _naechste(self.art, self.tag, nr, self.h.einst["tage_anzahl"])
        w = _ansicht(v, self.art, tag, b, h - 42)
        if self.art in ("tag", "tage", "woche"):
            self._stunden(v, w, h - 42)
        titel = w.titel() if self.art != "tag" else tag_lang(tag)
        if self.art == "woche" and v.einst["kw"]:
            titel += "   " + _("KW %d") % w.tage()[0].isocalendar()[1]
        k = self._kopf(cr, v, titel, b)
        cr.translate(0, k)
        cr.rectangle(0, 0, b, h - k)
        cr.clip()
        w._malen(cr)
        cr.set_source_rgb(*v.thema.linie)
        cr.set_line_width(1)
        cr.rectangle(0.5, 0.5, b - 1, h - k - 1)
        cr.stroke()
        w.destroy()

    def _stunden(self, v, w, h):
        """Nur die Stunden, in denen etwas ist, mindestens die Arbeitszeit"""
        ts = w.tage()
        von, bis = v.einst["arbeit_von"], v.einst["arbeit_bis"]
        for t in self.h.eintraege(ts[0], ts[-1] + dt.timedelta(days=1)):
            if not t.als_balken and isinstance(t.beginn, dt.datetime):
                von = min(von, t.beginn.hour if t.beginn.date() == t.letzter_tag else 0)
                bis = max(bis, min(24, t.ende.hour + 1) if t.beginn.date() == t.ende.date() else 24)
        w.auf = True
        v.einst["stunde"] = 40
        import cairo
        probe = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 4, 4))
        w._malen(probe)                     # danach steht fest, wie hoch der ganztägige Teil ist
        v.einst["stunde"] = max(14, (h - w.oben() - 16) / (bis - von))
        w._tag = {}
        w.rolle = von * v.einst["stunde"] - 10 if von else 0

    # ---------------------------------------------------------------- Liste und Aufgaben
    def _umbrechen(self, op, ctx):
        pb, ph = ctx.get_width(), ctx.get_height()
        seiten, y = [[]], 40
        zeilen = []
        if self.art == "liste":
            a, b = self._spanne()
            tage = {}
            for t in self.h.eintraege(a, b):
                d = max(t.erster_tag, a)
                while d <= t.letzter_tag and d < b:
                    tage.setdefault(d, []).append(t)
                    d += dt.timedelta(days=1)
            for d in sorted(tage):
                zeilen.append(("tag", tag_lang(d), None))
                zeilen += [("termin", t, d) for t in tage[d]]
        else:
            for t in self.h.daten.aufgaben(self.h.einst["erledigte"]):
                zeilen.append(("aufgabe", t, None))
        for z in zeilen:
            hoehe = 25 if z[0] == "tag" else self._hoehe(ctx, z, pb)
            if y + hoehe + (22 if z[0] == "tag" else 0) > ph and seiten[-1]:
                seiten.append([])
                y = 40
            seiten[-1].append((y, z))
            y += hoehe
        self.zeilen = seiten
        op.set_n_pages(len(seiten))

    def _layout(self, cr_oder_ctx, text, groesse, dicke=400, breite=None):
        la = PangoCairo.create_layout(cr_oder_ctx) if not hasattr(cr_oder_ctx, "create_pango_layout") else cr_oder_ctx.create_pango_layout()
        f = Pango.FontDescription(self.h.get_pango_context().get_font_description().get_family() or "Sans")
        f.set_absolute_size(groesse * Pango.SCALE)
        f.set_weight(Pango.Weight(dicke))
        la.set_font_description(f)
        la.set_text(text, -1)
        if breite:
            la.set_width(int(breite * Pango.SCALE))
            la.set_wrap(Pango.WrapMode.WORD_CHAR)
        return la

    def _worte(self, z):
        t = z[1]
        titel = t.titel or _("Ohne Titel")
        if z[0] == "aufgabe":
            from .text import tag_mittel, uhr
            f = t.faellig
            unter = "" if f is None else tag_mittel(f.date()) + ", " + uhr(f) if isinstance(f, dt.datetime) else tag_mittel(f)
            return "", titel, unter
        wann = _("ganztägig") if t.als_balken else (zeitraum(t)[1] or zeitraum(t)[0]).split("  ·")[0]
        return wann, titel, t.ort.replace("\n", ", ")

    def _hoehe(self, ctx, z, pb):
        _w, titel, unter = self._worte(z)
        n = self._layout(ctx, titel, 10.5, 500, pb - 128).get_pixel_size()[1]
        return n + (self._layout(ctx, unter, 8.5, 400, pb - 128).get_pixel_size()[1] if unter else 0) + 5

    def _liste_malen(self, cr, nr, pb):
        def hin(text, x, y, groesse, dicke=400, farbe=(0.1, 0.1, 0.12), breite=None):
            la = self._layout(cr, text, groesse, dicke, breite)
            cr.move_to(x, y)
            cr.set_source_rgb(*farbe)
            PangoCairo.show_layout(cr, la)
            return la.get_pixel_size()[1]
        hin(_("Aufgaben") if self.art == "aufgaben" else _("Termine ab %s") % tag_lang(self.tag), 0, 0, 17, 700)
        for y, z in self.zeilen[nr]:
            if z[0] == "tag":
                hin(z[1], 0, y + 7, 10.5, 700)
                cr.set_line_width(0.5)
                cr.set_source_rgb(0.75, 0.75, 0.77)
                cr.move_to(0, y + 23)
                cr.line_to(pb, y + 23)
                cr.stroke()
                continue
            wann, titel, unter = self._worte(z)
            cr.new_path()
            cr.set_source_rgb(*malen.rgb(self.h.farbe(z[1])))
            if z[0] == "aufgabe":
                cr.set_line_width(1)
                cr.arc(10, y + 8, 4.2, 0, 6.3)
                cr.fill() if z[1].erledigt else cr.stroke()
                x = 24
            else:
                cr.rectangle(0, y + 2, 2.4, 12)
                cr.fill()
                hin(wann, 9, y + 1.5, 9, 400, (0.35, 0.35, 0.38), 112)
                x = 124
            n = hin(titel, x, y, 10.5, 500, breite=pb - x)
            if unter:
                hin(unter, x, y + n, 8.5, 400, (0.4, 0.4, 0.43), pb - x)


def drucken(h, datei=None):
    """Druckdialog; mit datei gleich als PDF (für die Prüfung)"""
    d = Druck(h)
    if datei:
        d.op.set_export_filename(datei)
    h._druck = d            # am Leben halten
    try:
        d.op.run(Gtk.PrintOperationAction.EXPORT if datei else Gtk.PrintOperationAction.PRINT_DIALOG, h)
    except GLib.Error as f:
        h.fehler(_("Das Drucken klappt nicht."), f)
    return d
