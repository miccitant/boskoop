"""Was jedes Widget kann. Ein Widget zeichnet sich mit dem Maler und sagt, wann es das nächste Mal dran ist."""
import math
import time

from .kern import _, GROESSEN
from . import quellen
from .takt import TAKT


class Option:
    """Eine Einstellung auf der Rückseite.
    art: wahl (auswahl=[(wert, name)]), schalter, text, zahl (von, bis), ort, orte, datum, farbe, ordner, programme"""

    def __init__(self, schluessel, name, art, vorgabe=None, **mehr):
        self.schluessel, self.name, self.art, self.vorgabe, self.mehr = schluessel, name, art, vorgabe, mehr


class Widget:
    art = ""
    name = ""
    text = ""               # ein Satz für die Bibliothek
    gruppe = "zeit"
    symbol = "layout-grid"
    farbe = "#0a84ff"
    groessen = "s"
    suche = ""              # weitere Suchwörter
    optionen = ()
    tastatur = False        # braucht den Tastaturfokus
    eigener_grund = False   # malt die ganze Karte selbst (Himmel, Foto, Papier)
    hell = None             # True/False: Farben erzwingen, wenn eigener_grund
    sperrt_zug = False

    def __init__(self, opt=None, groesse="s", probe=False):
        self.opt = opt if opt is not None else {}
        self.groesse, self.probe = groesse, probe
        self.b, self.h = GROESSEN[groesse]
        self.kachel = None
        self._quellen = []
        self.laeuft = False

    # ---- Einstellungen
    @classmethod
    def verfuegbar(cls):
        return True

    def o(self, schluessel):
        for o in self.optionen:
            if o.schluessel == schluessel:
                v = self.opt.get(schluessel, o.vorgabe)
                if o.art == "wahl" and v not in [w for w, _n in o.mehr["auswahl"]]:
                    v = o.vorgabe
                return v() if callable(v) else v
        return self.opt.get(schluessel)

    def setze(self, schluessel, wert):
        self.opt[schluessel] = wert
        if self.kachel:
            self.kachel.gemerkt()

    # ---- Daten
    def quelle(self, klasse, *schluessel):
        """Daten holen; in der Bibliothek Beispieldaten"""
        if self.probe:
            return _Probe(klasse, self)
        q = quellen.hole(klasse, *schluessel)
        if q not in self._quellen:
            self._quellen.append(q)
            if self.laeuft:
                q.an(self)
        return q

    def anfang(self):
        """Quellen bestellen (self.quelle(...)); wird bei jeder Änderung der Einstellungen neu aufgerufen"""

    def start(self):
        if self.laeuft or self.probe:
            return
        self.anfang()
        self.laeuft = True
        for q in list(self._quellen):
            q.an(self)
        self.planen()

    def stopp(self):
        self.laeuft = False
        TAKT.ab(self)
        for q in self._quellen:
            q.ab(self)
        self._quellen = []
        self.ende()

    def ende(self):
        pass

    def neu_einrichten(self):
        """Einstellungen haben sich geändert"""
        if self.laeuft:
            self.stopp()
            self.start()
        self.neu()

    def beschaeftigt(self):
        """läuft etwas, das auch bei geschlossenem Fensterbrett weitergehen soll (Wecker, Geräusch)?"""
        return bool(self.opt.get("ende")) and self.laeuft

    def sichtbar(self):
        return self.laeuft and self.kachel is not None and self.kachel.zu_sehen()

    # ---- Zeichnen
    def malen(self, m):
        raise NotImplementedError

    def takt(self):
        """Unixzeit, zu der neu gemalt werden soll, oder None"""
        return None

    def planen(self):
        t = self.takt() if self.sichtbar() else None
        if t is None:
            TAKT.ab(self)
        else:
            TAKT.an(self, t, self._dran)

    def _dran(self):
        self.neu()
        self.planen()

    def neu(self):
        if self.kachel:
            self.kachel.neu()

    def aufwachen(self):
        """wieder zu sehen"""
        for q in self._quellen:
            q.wach()
        self.neu()
        self.planen()

    # ---- Bedienung
    def klick(self):
        """Klick auf eine freie Stelle"""

    def taste(self, ev, zeichen):
        return False

    def scrollen(self, dy):
        return False

    def kinder(self):
        """echte Eingabefelder: [(Gtk.Widget, x, y, b, h)]"""
        return []

    def menue(self):
        """zusätzliche Einträge im Rechtsklick: [(Text, Funktion)]"""
        return []

    # ---- Zeitpunkte
    @staticmethod
    def naechste_sekunde():
        return math.floor(time.time()) + 1

    @staticmethod
    def naechste_minute(n=1):
        t = time.time()
        return (math.floor(t / (60 * n)) + 1) * 60 * n

    @staticmethod
    def mitternacht():
        t = time.localtime()
        return time.mktime((t.tm_year, t.tm_mon, t.tm_mday + 1, 0, 0, 1, 0, 0, -1))


class _Probe:
    """steht in der Bibliothek an der Stelle der Quelle"""
    fehler = False

    def __init__(self, klasse, w):
        self.daten = beispiel(klasse)
        self.klasse = klasse

    def jetzt(self):
        return self.daten["stelle"]

    def __getattr__(self, _name):
        return lambda *_a, **_k: None


ALLE = []


def dabei(cls):
    """Widget in die Bibliothek aufnehmen"""
    ALLE.append(cls)
    return cls


def beispiel(klasse):
    from . import proben
    return proben.fuer(klasse.__name__)


GRUPPEN = [("zeit", _("Uhr und Zeit"), "clock"), ("tag", _("Kalender und Aufgaben"), "calendar"),
           ("wetter", _("Wetter und Himmel"), "cloud-sun"), ("mac", _("Dein Mac"), "laptop"),
           ("medien", _("Musik und Fotos"), "music"), ("alltag", _("Helfer"), "calculator"),
           ("wissen", _("Wissen und Welt"), "globe"), ("spass", _("Zum Vergnügen"), "smile")]
