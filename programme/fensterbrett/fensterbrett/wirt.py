"""Gemeinsames von Schreibtisch und Fensterbrett: Kacheln anlegen, entfernen, umbauen, Farben"""
import sys
import traceback

from gi.repository import Gdk, Gtk

from .basis import ALLE
from .kachel import Kachel, akzentfarbe, system_dunkel
from .kern import GROESSEN, animieren
from .maler import Farben
from . import raster

KLASSEN = {}


def klassen():
    if not KLASSEN:
        from . import widgets  # noqa: F401
        KLASSEN.update({c.art: c for c in ALLE})
    return KLASSEN


class Wirt:
    ORT = ""

    def __init__(self, app, lager):
        self.app, self.lager = app, lager
        self.kacheln = []
        self.bearbeiten = False
        self.akzent, self.dunkel = akzentfarbe(), system_dunkel()

    # ---- Aussehen
    def farben_neu(self):
        self.akzent, self.dunkel = akzentfarbe(), system_dunkel()
        for k in self.kacheln:
            k.neu()

    def farben(self, _kachel):
        s = self.lager.stil
        return Farben(s == "dunkel" or (s != "hell" and self.dunkel), self.akzent)

    def hintergrund(self, _kachel):
        return None

    def deckung(self, _kachel, _farben):
        return .97

    def darunter(self, _kachel, _cr):
        pass

    def tastenziel(self):
        return None

    def angefasst(self, kachel):
        pass

    # ---- Bildschirme
    def schirme(self):
        d = Gdk.Display.get_default()
        return [d.get_monitor(i) for i in range(d.get_n_monitors())]

    @staticmethod
    def schirmname(m):
        return m.get_model() or ""

    def rahmen(self, schirm):
        """nutzbare Fläche eines Bildschirms, bezogen auf dessen linke obere Ecke"""
        g, a = schirm.get_geometry(), schirm.get_workarea()
        x, y = max(0, a.x - g.x), max(0, a.y - g.y)
        return x, y, min(a.width, g.width - x), min(a.height, g.height - y)

    def rechteck(self, k):
        b, h = k.masse()
        return k.ix, k.iy, b, h

    def andere(self, k, schirm):
        return [self.rechteck(a) for a in self.kacheln if a is not k and a.schirm == schirm]

    # ---- Kacheln
    def bauen(self, teil):
        """Kachel zu einem Eintrag oder None, wenn es das Widget hier nicht gibt (der Eintrag bleibt stehen)"""
        k = klassen().get(teil["art"])
        if not k or not k.verfuegbar():
            return None
        if teil["groesse"] not in list(k.groessen):
            teil["groesse"] = k.groessen[0]
        try:
            return Kachel(teil, k, self)
        except Exception:
            traceback.print_exc(file=sys.stderr)
            return None

    def beginnen(self, k):
        try:
            k.w.start()
        except Exception:
            traceback.print_exc(file=sys.stderr)

    def dazu(self, teil, neu=True):
        raise NotImplementedError

    def abbauen(self, k):
        raise NotImplementedError

    def entfernen(self, k):
        self.lager.entfernen(k.teil)
        self.wegnehmen(k)
        self.app.geaendert()

    def wegnehmen(self, k, danach=None):
        k.w.stopp()
        if k in self.kacheln:
            self.kacheln.remove(k)

        def fertig():
            self.abbauen(k)
            if danach:
                danach()
            self.app.ende_pruefen()
        k.verschwinden(fertig)

    def wechseln(self, k):
        """Schreibtisch <-> Fensterbrett"""
        t = k.teil
        k.w.stopp()
        self.kacheln.remove(k)

        def fertig():
            self.abbauen(k)
            t.update(ort="brett" if self.ORT == "tisch" else "tisch", x=None, y=None, schirm="")
            self.lager.merken()
            self.app.legen(t)
        k.verschwinden(fertig)

    def groesse(self, k, g):
        if g == k.teil["groesse"]:
            return
        k.teil["groesse"] = g
        k.umbauen()
        self.lager.merken()
        self.einpassen(k)
        k.erscheinen()

    def einpassen(self, k):
        """nach dem Vergrößern: nichts verdecken, nichts abschneiden"""
        s = k.schirm
        b, h = k.masse()
        x, y = raster.einrasten(k.ix, k.iy, b, h, self.andere(k, s), self.rahmen(s), self.lager.zoom)
        self.hinlegen(k, x, y, s)
        k.teil.update(x=x, y=y)

    def hinlegen(self, k, x, y, schirm):
        raise NotImplementedError

    def gleiten(self, k, x, y, schirm, danach=None):
        x0, y0 = k.ix, k.iy
        if schirm is not k.schirm:
            g0, g1 = k.schirm.get_geometry(), schirm.get_geometry()
            x0, y0 = x0 + g0.x - g1.x, y0 + g0.y - g1.y
        animieren(k, .16, lambda t: self.hinlegen(k, round(x0 + (x - x0) * t), round(y0 + (y - y0) * t), schirm), danach)

    def umriss(self, k):
        """Form des Fensters einer Kachel, wenn es keine durchsichtigen Fenster gibt"""

    def bearbeiten_an(self, an):
        self.bearbeiten = an
        for k in self.kacheln:
            k.unter = None
            k._eingabeform()
            k.queue_draw()

    def einstellen(self, k):
        from .einstellen import Rueckseite
        Rueckseite(self.app, self, k)

    def alles_umbauen(self):
        """Vergrößerung geändert: Abstände mitwachsen lassen und neu einrasten"""
        z = self.lager.zoom
        for k in list(self.kacheln):
            alt = k.zoom
            k.umbauen()
            f = z / alt if alt else 1
            rx, ry, _b, _h = self.rahmen(k.schirm)
            k.teil["x"], k.teil["y"] = rx + (k.ix - rx) * f, ry + (k.iy - ry) * f
            k.ix, k.iy = round(k.teil["x"]), round(k.teil["y"])
        fertig = []
        alle, self.kacheln = self.kacheln, fertig
        for k in sorted(alle, key=lambda k: (k.iy, k.ix)):
            self.einpassen(k)
            fertig.append(k)
        self.lager.merken()

    @staticmethod
    def zeiger():
        """(Bildschirm, x, y) unter der Maus"""
        d = Gdk.Display.get_default()
        _s, x, y = d.get_default_seat().get_pointer().get_position()
        return d.get_monitor_at_point(x, y), x, y

    @staticmethod
    def kartenmasse(groesse, zoom):
        b, h = GROESSEN[groesse]
        return round(b * zoom), round(h * zoom)


def durchsichtig(fenster):
    """dem Fenster ein Bild mit Durchsicht geben; True, wenn Fenstereffekte laufen"""
    s = fenster.get_screen()
    v = s.get_rgba_visual()
    if v:
        fenster.set_visual(v)
    return bool(v and s.is_composited())


def nur_unten(fenster):
    """Fenster am Schreibtisch: unter allen anderen, auf allen Schreibtischen, nicht in Dock und ⌘Tab"""
    fenster.set_decorated(False)
    fenster.set_skip_taskbar_hint(True)
    fenster.set_skip_pager_hint(True)
    fenster.set_keep_below(True)
    fenster.stick()
    fenster.set_focus_on_map(False)
    fenster.set_resizable(False)
    fenster.set_app_paintable(True)
    fenster.set_type_hint(Gdk.WindowTypeHint.NORMAL)     # nicht UTILITY: xfwm4 hebt die über alle Fenster des Programms


def eigenes_vorne():
    return any(isinstance(w, Gtk.Window) and w.is_active() for w in Gtk.Window.list_toplevels())
