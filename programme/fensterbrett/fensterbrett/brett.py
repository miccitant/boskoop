"""Das Fensterbrett: Widgets, die sich über den Schreibtisch legen und mit Esc oder einem Klick daneben wieder gehen"""
from gi.repository import Gdk, GdkX11, GLib, Gtk  # noqa: F401  (GdkX11: Fensternummern)

from . import raster
from .kern import _, ABSTAND, animieren, ruhig, zeitlupe
from .wirt import Wirt, durchsichtig, eigenes_vorne

# erstes Öffnen: ein kleiner, bunter Anfang
ANFANG = [("uhr", "s"), ("wetter", "m"), ("musik", "s"), ("kalender", "s"), ("rechner", "s"), ("zettel", "m"), ("mond", "s"), ("batterie", "s"),
          ("apfelsorte", "m"), ("umrechner", "m"), ("baum", "s")]


class Brett(Wirt):
    ORT = "brett"
    WECHSEL = _("Auf den Schreibtisch legen")

    def __init__(self, app, lager):
        super().__init__(app, lager)
        self.fenster = None
        self.offen = self.war_vorne = False
        self.ziel = None
        self.zuletzt = None                 # zuletzt angefasste Kachel mit Tastatur
        self.schirm = None

    # ---- auf und zu
    def umschalten(self):
        self.schliessen() if self.offen else self.oeffnen()

    def oeffnen(self):
        if self.offen:
            return self.fenster.present_with_time(Gdk.CURRENT_TIME)
        self.offen, self.war_vorne = True, False
        self.schirm = self.zeiger()[0]
        if self.fenster is None:
            self._bauen()
        self.fenster.set_opacity(0 if self.effekte and not ruhig() else 1)
        g = self.schirm.get_geometry()
        self.fenster.move(g.x, g.y)
        self.fenster.fullscreen_on_monitor(self.fenster.get_screen(), self._schirmnummer())
        self.fenster.show()
        self.fenster.present_with_time(Gdk.CURRENT_TIME)
        self.fuellen()
        if self.fenster.get_opacity() < 1:
            animieren(self.fenster, .20 * zeitlupe(self.fenster), lambda t: (self.fenster.set_opacity(t), self.app.tisch.blass(1 - t)))
        else:
            self.app.tisch.blass(0)

    def _schirmnummer(self):
        return next((i for i, m in enumerate(self.schirme()) if m is self.schirm), 0)

    def schliessen(self, *_a):
        if not self.offen:
            return
        self.offen = False
        self.app.bibliothek_zu()
        self.lager.sichern()

        def fertig():
            if self.offen:
                return
            self.fenster.hide()
            if not any(k.w.beschaeftigt() for k in self.kacheln):
                self.leeren()               # läuft ein Wecker, bleiben die Kacheln im Hintergrund stehen
            self.app.ende_pruefen()
        if self.effekte and not ruhig():
            von = self.fenster.get_opacity()
            animieren(self.fenster, .15 * zeitlupe(self.fenster), lambda t: (self.fenster.set_opacity(von * (1 - t)), self.app.tisch.blass(t)), fertig)
        else:
            self.app.tisch.blass(1)
            fertig()

    def leeren(self):
        for k in list(self.kacheln):
            k.w.stopp()
            self.abbauen(k)
        self.kacheln.clear()

    def _bauen(self):
        f = self.fenster = Gtk.Window(title=_("Fensterbrett"), decorated=False, skip_taskbar_hint=True,
                                                 skip_pager_hint=True, app_paintable=True, icon_name="boskoop-fensterbrett")
        f.set_keep_above(True)
        self.effekte = durchsichtig(f)
        ueber = Gtk.Overlay()
        grund = Gtk.EventBox()
        grund.get_style_context().add_class("brett" if self.effekte else "brettdeckend")
        grund.connect("button-press-event", self._daneben)
        self.flaeche = Gtk.Fixed()
        grund.add(self.flaeche)
        ueber.add(grund)
        unten = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER, valign=Gtk.Align.END, margin_bottom=26)
        knopf = Gtk.Button(can_focus=False)
        innen = Gtk.Box(spacing=7)
        innen.pack_start(Gtk.Label(label="+"), False, False, 0)
        innen.pack_start(Gtk.Label(label=_("Widgets")), False, False, 0)
        knopf.add(innen)
        knopf.get_style_context().add_class("brettknopf")
        knopf.set_tooltip_text(_("Bibliothek öffnen: Widgets dazulegen, vergrößern oder wegnehmen"))
        knopf.connect("clicked", lambda _b: self.app.bibliothek(ort="brett"))
        unten.pack_start(knopf, False, False, 0)
        ueber.add_overlay(unten)
        f.add(ueber)
        f.connect("key-press-event", self._taste)
        f.connect("notify::is-active", self._vorne)
        f.connect("delete-event", lambda *_a: self.schliessen() or True)
        ueber.show_all()

    def _daneben(self, w, e):
        if e.window != w.get_window() or e.button != 1:
            return False
        if self.bearbeiten:
            self.app.bibliothek_zu()
        else:
            self.schliessen()
        return True

    def _vorne(self, f, _p):
        if f.is_active():
            self.war_vorne = True
        elif self.war_vorne:
            # ein fremdes Fenster ist vorne (⌘Tab, Dock); Bibliothek und Einstellungen zählen nicht
            GLib.timeout_add(120, self._fokus_pruefen)

    def _fokus_pruefen(self):
        """Eine Kurzbefehl-Taste nimmt den Fokus weg, solange sie gedrückt ist; für die Fensterverwaltung bleibt das
        Fensterbrett vorne. Ginge es da schon zu, machte der Befehl der Taste es gleich wieder auf (wie beim Obstkorb)."""
        if not self.offen or eigenes_vorne():
            return False
        vorne, eigenes = self.fenster.get_screen().get_active_window(), self.fenster.get_window()
        if vorne and eigenes and vorne.get_xid() == eigenes.get_xid():
            GLib.timeout_add(100, self._fokus_pruefen)
        else:
            self.schliessen()
        return False

    # ---- Kacheln
    def fuellen(self):
        if self.lager.erst:
            self.lager.erst = False
            if not self.lager.am("brett"):
                self._anfang()
        da = {id(k.teil) for k in self.kacheln}
        teile = [t for t in self.lager.am("brett") if id(t) not in da]
        if any(t.pop("alt", None) for t in teile):          # Plätze der ersten Fassung passen nicht mehr: neu ordnen
            self._ordnen(teile)
        teile.sort(key=lambda t: ((t["x"] or 0) + (t["y"] or 0)))
        for n, t in enumerate(teile):
            k = self._legen(t)
            if k:
                k.erscheinen(False, warten=min(n, 12) * .028)
        for k in self.kacheln:
            if id(k.teil) in da:
                k.w.aufwachen()

    def _anfang(self):
        from .wirt import klassen
        for art, g in ANFANG:
            if klassen()[art].verfuegbar():
                self.lager.dazu(art, g, "brett")
        self._ordnen(self.lager.am("brett"))

    def _ordnen(self, teile):
        """als Mosaik in die Mitte legen"""
        z = self.lager.zoom
        ra = self.rahmen(self.schirm)
        a = round(ABSTAND * z)
        masse = [self.kartenmasse(t["groesse"], z) for t in teile]
        breite = min(ra[2] - 60, max(round(1060 * z), max((b for b, _h in masse), default=0)))
        plaetze, b, h = raster.anordnen(masse, breite, a)
        x0, y0 = ra[0] + (ra[2] - b) / 2, ra[1] + max(10, (ra[3] - 60 - h) / 2)
        for t, (x, y) in zip(teile, plaetze):
            t.update(x=round(x0 + x), y=round(y0 + y))
        self.lager.merken()

    def _legen(self, teil):
        k = self.bauen(teil)
        if not k:
            return None
        k.schirm, k.ix, k.iy = self.schirm, 0, 0
        b, h = k.masse()
        ra = self.rahmen(self.schirm)
        if teil["x"] is None or teil["y"] is None:
            x, y = raster.freier_platz(b, h, self.andere(k, self.schirm), (ra[0], ra[1], ra[2], ra[3] - 70), self.lager.zoom, mitte=True)
            teil.update(x=x, y=y)
            self.lager.merken()
        else:
            x, y = (round(v) for v in raster.klemmen(teil["x"], teil["y"], b, h, ra))
        self.kacheln.append(k)
        self.flaeche.put(k, 0, 0)
        self.hinlegen(k, x, y, self.schirm)
        k.show_all()
        self.beginnen(k)
        return k

    def schlafend(self, teil):
        """Kachel anlegen, ohne das Fensterbrett zu zeigen (nach der Anmeldung läuft noch ein Wecker)"""
        self.schirm = self.schirm or self.zeiger()[0]
        if self.fenster is None:
            self._bauen()
        self._legen(teil)

    def dazu(self, teil, neu=True):
        if not self.offen:
            return None                     # liegt beim nächsten Öffnen da
        k = self._legen(teil)
        if k:
            k.erscheinen(neu)
        return k

    def abbauen(self, k):
        k.destroy()

    def hinlegen(self, k, x, y, schirm):
        k.ix, k.iy, k.schirm = x, y, self.schirm
        r = k.rand()
        self.flaeche.move(k, x - r, y - r)

    def zu_sehen(self, _k):
        return self.offen and self.fenster is not None and self.fenster.get_visible()

    def angefasst(self, k):
        self.zuletzt = k
        if not isinstance(self.fenster.get_focus(), (Gtk.Entry, Gtk.TextView)):
            return
        self.fenster.set_focus(None)

    def tastenziel(self):
        """Ziffern gehen an den Rechner, auch ohne ihn vorher anzuklicken"""
        mit = [k for k in self.kacheln if k.w.tastatur and not k.kinder]
        return self.zuletzt if self.zuletzt in mit else next((k for k in mit if k.teil["art"] == "rechner"), mit[-1] if mit else None)

    def _taste(self, _f, e):
        if e.keyval == Gdk.KEY_Escape:
            if self.bearbeiten:
                self.app.bibliothek_zu()
            else:
                self.schliessen()
            return True
        if isinstance(self.fenster.get_focus(), (Gtk.Entry, Gtk.TextView)):
            return False
        k = self.tastenziel()
        return bool(k and k.tasten(e))

    # ---- Ziehen
    def zug_an(self, k):
        self.start = (k.ix, k.iy)
        k.get_window().raise_()

    def zug(self, k, dx, dy, _rx, _ry):
        b, h = k.masse()
        x, y = raster.klemmen(self.start[0] + dx, self.start[1] + dy, b, h, (0, 0, *self._flaeche()))
        self.hinlegen(k, round(x), round(y), self.schirm)
        self.ziel = raster.einrasten(k.ix, k.iy, b, h, self.andere(k, self.schirm), self.rahmen(self.schirm), self.lager.zoom)

    def _flaeche(self):
        g = self.schirm.get_geometry()
        return g.width, g.height

    def zug_aus(self, k):
        k.teil.update(x=self.ziel[0], y=self.ziel[1])
        self.lager.merken()
        self.gleiten(k, *self.ziel, self.schirm)
