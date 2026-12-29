"""Entdecken: Heute vor …, Bild des Tages, Nachrichten, Wechselkurs, Sprichwort, Apfelsorte"""
import math
import time
from datetime import date

from . import bilder
from .basis import Option, Widget, dabei
from .kern import _, BLAU, BRAUN, GRUEN, KOMMA, LILA, ORANGE, ROT, SPRACHE, mischen, oeffnen, rgb
from .quellen import BildDesTages, HeuteVor, Kurse, KursVerlauf, Nachrichten


class MitBild(Widget):
    """lädt Bilder im Hintergrund, eines nach dem anderen merkt es sich"""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.bild = (None, None)

    def holen(self, adresse, kante):
        """Cairo-Bild oder None (kommt dann später)"""
        if self.bild[0] != adresse:
            self.bild = (adresse, None)
            if adresse:
                def da(fl, _farbe):
                    if self.bild[0] == adresse:
                        self.bild = (adresse, fl)
                        self.neu()
                bilder.adresse_laden(adresse, kante, da)
        return self.bild[1]


@dabei
class HeuteVorWidget(MitBild):
    art, gruppe, symbol, farbe, groessen = "heutevor", "wissen", "history", BRAUN, "ml"
    name = _("Heute vor …")
    text = _("Was an diesem Tag früher geschah, aus der Wikipedia. Blättern mit dem Mausrad.")
    suche = "history geschichte wikipedia on this day"

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.nr = None

    def anfang(self):
        self.q = self.quelle(HeuteVor)

    def takt(self):
        return self.mitternacht() + 5

    def liste(self):
        d = (self.quelle(HeuteVor) if self.probe else self.q).daten
        return (d or {}).get("ereignisse") or []

    def stelle(self, n):
        return (date.today().toordinal() * 7) % n if self.nr is None else self.nr % n

    def weiter(self, d):
        l = self.liste()
        if l:
            self.nr = (self.stelle(len(l)) + d) % len(l)
            self.neu()

    def scrollen(self, dy):
        self.weiter(1 if dy > 0 else -1)
        return True

    def malen(self, m):
        l = self.liste()
        m.kopf("history", _("Heute vor …"), BRAUN)
        if not l:
            f = not self.probe and self.q.fehler
            return m.text(m.b / 2, m.h / 2, _("Keine Verbindung ins Internet") if f else _("Wird geladen …"), 13, m.f.text2, ausrichtung="m")
        i = 0 if self.probe else self.stelle(len(l))
        for nr, (s, d) in enumerate((("chevron-left", -1), ("chevron-right", 1))):
            z = m.flaeche(s, m.b - 62 + nr * 26, 6, 26, 28, lambda d=d: self.weiter(d))
            m.symbol(s, m.b - 57 + nr * 26, 12, 16, m.f.text if z else m.f.text2, 2.4)
        jahr = date.today().year if not self.probe else 2026

        def einer(e, y, h, gross):
            fl = self.holen(e["bild"], 480) if gross else None
            rechts = m.b - 20
            if fl:
                if self.groesse == "m":
                    m.bild(fl, m.b - 116, 42, 100, 106, 12)
                    rechts = m.b - 128
                else:
                    m.bild(fl, 16, y, m.b - 32, 128, 14)
                    y, h = y + 134, h - 134
            z = m.flaeche("e%d" % y, 10, y, rechts - 4, h, lambda: oeffnen(e["link"])) if e["link"] else 0
            n = jahr - e["jahr"]
            tb = m.text(18, y, n, 32 if gross else 22, BRAUN, "fett", ziffern=True)[0]
            m.text(24 + tb, y + (17 if gross else 9), _("Jahren") if n != 1 else _("Jahr"), 13, BRAUN, "halbfett")
            tb2 = m.messen(_("Jahren"), 13, "halbfett")[0]
            m.text(34 + tb + tb2, y + (17 if gross else 9), "· %d" % e["jahr"], 13, m.f.text2, ziffern=True)
            oben = y + (42 if gross else 29)
            m.text(18, oben, e["text"], 13.5 if gross else 12.5, m.f.akzent if z else None, breite=rechts - 22,
                   zeilen=max(1, int((h - (oben - y)) / 17)))
        if self.groesse == "m":
            return einer(l[i], 34, 122, True)
        mit = bool(l[i]["bild"])
        einer(l[i], 40, 222 if mit else 130, True)
        for k in range(1, 2 if mit else 3):
            e, y = l[(i + k) % len(l)], (268 if mit else 172 + (k - 1) * 82)
            m.linie(18, y - 6, m.b - 18, y - 6)
            einer(e, y, 70, False)


@dabei
class BildDesTagesWidget(MitBild):
    art, gruppe, symbol, farbe, groessen = "bildtages", "wissen", "sparkles", LILA, "mlx"
    groessen = ("m", "l", "xl")
    name = _("Bild des Tages")
    text = _("Jeden Tag ein neues, besonders gutes Foto aus Wikimedia Commons.")
    suche = "picture of the day foto wikipedia"
    eigener_grund, hell = True, False

    def anfang(self):
        self.q = self.quelle(BildDesTages)

    def takt(self):
        return self.mitternacht() + 30

    def klick(self):
        d = not self.probe and self.q.daten
        if d and d["link"]:
            oeffnen(d["link"])

    def malen(self, m):
        d = (self.quelle(BildDesTages) if self.probe else self.q).daten
        m.grund("#2b5876", "#4e4376", "#e0896b", schraeg=True)
        if self.probe:
            wiese(m)
        if not d:
            return m.leer("image", _("Keine Verbindung ins Internet") if self.q.fehler else _("Wird geladen …"))
        fl = self.holen("file://" + d["datei"] + "#" + d["tag"], 1400) if d["datei"] else None
        if fl:
            m.bild(fl, 0, 0, m.b, m.h)
        m.cr.rectangle(0, m.h - 90, m.b, 90)
        m.cr.set_source(m.verlauf(0, m.h - 90, 0, m.h, (0, 0, 0, 0), (0, 0, 0, .72)))
        m.cr.fill()
        z = 2 if self.groesse != "m" else 1
        _b, h = m.messen(d["text"], 13, "halbfett", breite=m.b - 36, zeilen=z)
        y = m.h - 14 - h - (17 if d["von"] else 0)
        m.text(18, y, d["text"], 13, "#ffffff", "halbfett", m.b - 36, z)
        if d["von"]:
            m.text(18, y + h + 1, d["von"], 11, (1, 1, 1, .72), breite=m.b - 36)

    def holen(self, adresse, kante):
        # die Datei heißt jeden Tag gleich: am Tag erkennen
        if self.bild[0] != adresse:
            self.bild = (adresse, None)

            def da(fl, _farbe):
                if self.bild[0] == adresse:
                    self.bild = (adresse, fl)
                    self.neu()
            bilder.laden(adresse[7:].rsplit("#", 1)[0], kante, da)
        return self.bild[1]


def wiese(m):
    """gemalte Landschaft für die Vorschauen"""
    cr = m.cr
    m.grund("#f7c59f", "#f29e7a", "#8e6c9b")
    m.kreis(m.b * .68, m.h * .42, m.h * .13, "#fff1d6")
    m.schein(m.b * .68, m.h * .42, m.h * .5, "#fff1d6", .5)
    for k, (f, y, a) in enumerate((("#6d5a8c", .55, .10), ("#4d4a78", .66, .08), ("#2f3b5e", .78, .06))):
        cr.move_to(0, m.h)
        for i in range(41):
            x = i / 40
            cr.line_to(x * m.b, m.h * (y - a * (math.sin(x * 7 + k * 2) + .5 * math.sin(x * 17 + k))))
        cr.line_to(m.b, m.h)
        cr.close_path()
        m.farbe(f)
        cr.fill()


SENDER = [("orf", "ORF.at", "https://rss.orf.at/news.xml"), ("tagesschau", "tagesschau", "https://www.tagesschau.de/index~rss2.xml"),
          ("srf", "SRF News", "https://www.srf.ch/news/bnf/rss/1646"), ("dw", "Deutsche Welle", "https://rss.dw.com/xml/rss-de-all"),
          ("bbc", "BBC News", "https://feeds.bbci.co.uk/news/rss.xml"), ("dwen", "DW English", "https://rss.dw.com/rdf/rss-en-all"),
          ("heise", "heise online", "https://www.heise.de/rss/heise-atom.xml")]


@dabei
class NachrichtenWidget(Widget):
    art, gruppe, symbol, farbe, groessen = "nachrichten", "wissen", "newspaper", ROT, "ml"
    name = _("Nachrichten")
    text = _("Schlagzeilen aus einer Quelle deiner Wahl, ohne Werbung. Auch jeder andere RSS-Kanal geht.")
    suche = "news rss schlagzeilen orf tagesschau bbc feed"
    optionen = (Option("sender", _("Quelle"), "wahl", lambda: "bbc" if SPRACHE != "de" else "orf",
                       auswahl=[(k, n) for k, n, _u in SENDER] + [("eigen", _("Eigener RSS-Kanal"))]),
                Option("adresse", _("Adresse (https://…)"), "text", "", nur=("sender", "eigen")))

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.seite = 0

    def wahl(self):
        v = self.opt.get("sender")
        return v if v in [k for k, _n, _u in SENDER] + ["eigen"] else self.optionen[0].vorgabe()

    def adresse(self):
        w = self.wahl()
        return self.o("adresse").strip() if w == "eigen" else {k: u for k, _n, u in SENDER}[w]

    def anfang(self):
        a = self.adresse()
        self.q = self.quelle(Nachrichten, a) if a.startswith("https://") else None

    def scrollen(self, dy):
        self.seite = max(0, self.seite + (1 if dy > 0 else -1))
        self.neu()
        return True

    def malen(self, m):
        q = self.quelle(Nachrichten) if self.probe else self.q
        w = self.wahl()
        name = _("Nachrichten") if self.probe else {k: n for k, n, _u in SENDER}.get(w) or (q and q.daten or {}).get("name") or _("Nachrichten")
        m.kopf("newspaper", name, ROT)
        if not q:
            return m.leer("newspaper", _("Welcher Kanal?"), None, _("Einrichten"), lambda: self.kachel.einstellen())
        if not q.daten:
            return m.text(m.b / 2, m.h / 2, _("Keine Verbindung zu dieser Quelle") if q.fehler else _("Wird geladen …"), 13, m.f.text2, ausrichtung="m")
        alle = q.daten["meldungen"]
        n, h = (3, 40) if self.groesse == "m" else (6, 50)
        self.seite = min(self.seite, max(0, (len(alle) - 1) // n))
        for i, e in enumerate(alle[self.seite * n:self.seite * n + n]):
            y = 36 + i * h
            z = m.flaeche("n%d" % i, 8, y, m.b - 16, h, lambda e=e: oeffnen(e["link"])) if e["link"] else 0
            if z:
                m.kasten(8, y + 1, m.b - 16, h - 2, 9, m.f.flaeche)
            alt = (time.time() - e["zeit"]) / 60 if e["zeit"] else 0
            wann = "" if not 0 < alt < 1440 else _("{m} Min.").format(m=int(alt)) if alt < 60 else _("{h} Std.").format(h=int(alt / 60))
            r = m.text(m.b - 16, y + 5, wann, 10.5, m.f.text3, ausrichtung="r")[0] + 8 if wann else 0
            m.text(16, y + 3, e["titel"], 12.5, None, "mittel", m.b - 32 - r, 2, abstand=-1)
            if i:
                m.linie(16, y, m.b - 16, y)
        if self.groesse == "l" and len(alle) > n:
            s = min(5, (len(alle) + n - 1) // n)
            for i in range(s):
                m.kreis(m.b / 2 + (i - (s - 1) / 2) * 11, m.h - 9, 2.5, m.f.text2 if i == min(self.seite, s - 1) else m.f.flaeche2)


WAEHRUNGEN = [("EUR", _("Euro")), ("USD", _("US-Dollar")), ("CHF", _("Schweizer Franken")), ("GBP", _("Britisches Pfund")),
              ("CZK", _("Tschechische Krone")), ("HUF", _("Ungarischer Forint")), ("PLN", _("Polnischer Złoty")), ("SEK", _("Schwedische Krone")),
              ("NOK", _("Norwegische Krone")), ("DKK", _("Dänische Krone")), ("TRY", _("Türkische Lira")), ("JPY", _("Japanischer Yen")),
              ("CAD", _("Kanadischer Dollar")), ("AUD", _("Australischer Dollar")), ("THB", _("Thailändischer Baht"))]


@dabei
class Kurs(Widget):
    art, gruppe, symbol, farbe, groessen = "kurs", "wissen", "coins", GRUEN, "sm"
    name = _("Wechselkurs")
    text = _("Zwei Währungen im Vergleich, mit Verlauf über drei Monate. Kurse der Europäischen Zentralbank.")
    suche = "currency währung euro dollar franken exchange rate"
    optionen = (Option("von", _("Von"), "wahl", "EUR", auswahl=WAEHRUNGEN), Option("nach", _("Nach"), "wahl", "USD", auswahl=WAEHRUNGEN))

    def paar(self):
        a, b = self.o("von"), self.o("nach")
        return (a, b) if a != b else (a, "USD" if a != "USD" else "EUR")

    def anfang(self):
        self.k, self.v = self.quelle(Kurse), self.quelle(KursVerlauf, *self.paar())

    def umdrehen(self):
        a, b = self.paar()
        self.opt["von"] = b
        self.setze("nach", a)
        self.neu_einrichten()

    def malen(self, m):
        k, v = (self.quelle(Kurse), self.quelle(KursVerlauf)) if self.probe else (self.k, self.v)
        a, b = self.paar()
        werte = [w for _t, w in (v.daten or {}).get("werte", [])]
        kurse = (k.daten or {}).get("kurse", {})
        jetzt = kurse[b] / kurse[a] if a in kurse and b in kurse else werte[-1] if werte else None
        m.kopf("coins", "%s → %s" % (a, b), GRUEN)
        z = m.flaeche("um", m.b - 40, 6, 32, 28, self.umdrehen)
        m.symbol("arrow-left-right", m.b - 31, 13, 14, m.f.text if z else m.f.text2, 2.2)
        if jetzt is None:
            return m.text(m.b / 2, m.h / 2, _("Keine Verbindung ins Internet") if k.fehler else _("Wird geladen …"), 12, m.f.text2, ausrichtung="m")
        txt = ("%.*f" % (4 if jetzt < 10 else 2, jetzt)).replace(".", KOMMA)
        m.text(16, 34, txt, 27, None, "halbfett", ziffern=True)
        auf = True
        if len(werte) > 1:
            d = (werte[-1] / werte[0] - 1) * 100
            auf = d >= 0
            f = GRUEN if auf else ROT
            m.symbol("trending-up" if auf else "trending-down", 16, 71, 13, f, 2.4)
            m.text(33, 70, ("%+.1f %%" % d).replace(".", KOMMA).replace("-", "−"), 12, f, "halbfett", ziffern=True)
            if self.groesse == "s":
                m.kurve(0, 98, m.b, 66, werte, f)
            else:
                m.kurve(140, 44, m.b - 156, 84, werte, f)
                m.text(140, 138, _("vor 3 Monaten"), 10.5, m.f.text3)
                m.text(m.b - 16, 138, _("jetzt"), 10.5, m.f.text3, ausrichtung="r")
        if self.groesse == "m":
            m.text(16, 108, "10 %s = %s %s" % (a, ("%.2f" % (jetzt * 10)).replace(".", KOMMA), b), 11, m.f.text2, breite=118)
            m.text(16, 125, "100 %s = %s %s" % (a, ("%.0f" % (jetzt * 100)), b), 11, m.f.text2, breite=118)


SPRUECHE = [
    _("Morgenstund hat Gold im Mund."), _("Übung macht den Meister."), _("Der Apfel fällt nicht weit vom Stamm."), _("Wer rastet, der rostet."),
    _("Aller Anfang ist schwer."), _("In der Ruhe liegt die Kraft."), _("Steter Tropfen höhlt den Stein."), _("Wer nicht wagt, der nicht gewinnt."),
    _("Kleinvieh macht auch Mist."), _("Ende gut, alles gut."), _("Viele Köche verderben den Brei."), _("Lachen ist die beste Medizin."),
    _("Gut Ding will Weile haben."), _("Was du heute kannst besorgen, das verschiebe nicht auf morgen."), _("Stille Wasser sind tief."),
    _("Man soll den Tag nicht vor dem Abend loben."), _("Alte Liebe rostet nicht."), _("Kleider machen Leute."), _("Hunger ist der beste Koch."),
    _("Geteilte Freude ist doppelte Freude."), _("Wo ein Wille ist, ist auch ein Weg."), _("Reden ist Silber, Schweigen ist Gold."),
    _("Rom wurde auch nicht an einem Tag erbaut."), _("Doppelt hält besser."), _("Auf Regen folgt Sonnenschein."),
    _("Einem geschenkten Gaul schaut man nicht ins Maul."), _("Vorsicht ist die Mutter der Porzellankiste."), _("Wer zuletzt lacht, lacht am besten."),
    _("Andere Länder, andere Sitten."), _("Der Weg ist das Ziel."), _("Es ist noch kein Meister vom Himmel gefallen."),
    _("Was lange währt, wird endlich gut.")]


@dabei
class Spruch(Widget):
    art, gruppe, symbol, farbe, groessen = "spruch", "wissen", "quote", ORANGE, "sm"
    name = _("Spruch des Tages")
    text = _("Jeden Tag eine alte Weisheit. Ein Klick bringt die nächste.")
    suche = "quote zitat sprichwort proverb weisheit"
    eigener_grund, hell = True, False
    FARBEN = [("#ff9a5a", "#e2533d"), ("#5b86e5", "#36439c"), ("#36c5a8", "#13716b"), ("#b06ab3", "#4568dc"), ("#f7971e", "#c8501d"),
              ("#6a85b6", "#3b4a72"), ("#ee6a8c", "#8a2f63")]

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.plus = 0

    def takt(self):
        return self.mitternacht()

    def klick(self):
        self.plus += 1
        self.neu()

    def malen(self, m):
        n = (0 if self.probe else date.today().toordinal() * 5) + self.plus
        m.grund(*self.FARBEN[n % len(self.FARBEN)], schraeg=True)
        t = SPRUECHE[n % len(SPRUECHE)]
        m.symbol("quote", m.b - 74, -14, 92, (1, 1, 1, .13), 1.6, voll=True)
        gr = 24 if self.groesse == "m" else 18
        while gr > 11 and m.messen(t, gr, "halbfett", breite=m.b - 36, zeilen=9)[1] > m.h - 40:
            gr -= 1
        m.text(18, m.h / 2, t, gr, "#ffffff", "halbfett", m.b - 36, 6, mitte_y=True)


# Name, Farbe links/oben und rechts/unten, Herkunft, ein Satz
AEPFEL = [
    ("Boskoop", "#c8a24a", "#b5452c", _("Niederlande, 1856"), _("Säuerlich, fest und rau. Der beste Apfel für den Strudel, und Namensgeber dieses Systems.")),
    ("McIntosh", "#7fae3f", "#a3172c", _("Kanada, 1811"), _("Nach ihm hat ein Obstfreund 1979 seinen Computer benannt, nur anders geschrieben.")),
    ("Gravensteiner", "#e8c33f", "#d8472f", _("Nordschleswig, 17. Jahrhundert"), _("Duftet so stark, dass man ihn im ganzen Haus riecht.")),
    ("Cox Orange", "#d99a35", "#c1502a", _("England, um 1830"), _("Gezogen von einem Bierbrauer im Ruhestand. Würzig, mit einem Hauch Nuss.")),
    ("Kronprinz Rudolf", "#a9c94f", "#cf3a35", _("Steiermark, um 1860"), _("Klein, knackig und nach dem Sohn von Kaiserin Elisabeth benannt.")),
    ("Granny Smith", "#8fc742", "#6fae2f", _("Australien, 1868"), _("Wuchs aus weggeworfenen Kernen im Garten von Maria Ann Smith.")),
    ("Golden Delicious", "#e9d25a", "#d5b93a", _("West Virginia, um 1900"), _("Ein Zufallssämling, der zu einem der meistgepflanzten Äpfel der Welt wurde.")),
    ("Goldparmäne", "#e0b03c", "#cf6a2c", _("Frankreich, sehr alt"), _("Schon vor Jahrhunderten in ganz Europa beliebt. Schmeckt nussig.")),
    (_("Klarapfel"), "#eef0b4", "#dfe48c", _("Baltikum, 19. Jahrhundert"), _("Der Erste im Jahr, reif schon im Juli. Schnell essen, er wird rasch mehlig.")),
    ("Jonathan", "#c9413a", "#8f1826", _("New York, um 1826"), _("Leuchtend rot und Vater vieler Sorten, auch von Jonagold und Idared.")),
    ("Jonagold", "#e6b947", "#cc3b2e", _("New York, 1943 gekreuzt"), _("Ein Kind von Golden Delicious und Jonathan. Groß, saftig und süß.")),
    ("Elstar", "#e7bf4c", "#d4402f", _("Niederlande, 1955 gekreuzt"), _("Süß und säuerlich zugleich. Einer der beliebtesten Äpfel im deutschen Sprachraum.")),
    ("Braeburn", "#cfa343", "#b3312c", _("Neuseeland, um 1950"), _("Ein Zufallsfund am Wegrand. Hält sich im Keller bis zum Frühling.")),
    ("Gala", "#ecc058", "#d9512f", _("Neuseeland, 1930er"), _("Mild und süß, darum der Liebling vieler Kinder.")),
    ("Fuji", "#e3ab63", "#c8453f", _("Japan, 1930er"), _("Benannt nach der Stadt Fujisaki und einer der süßesten Äpfel überhaupt.")),
    ("Berlepsch", "#d9a63d", "#bb4a2e", _("Rheinland, um 1880"), _("Steckt voller Vitamin C und wird im Lager immer aromatischer.")),
    (_("Weißer Winterkalvill"), "#eadf86", "#d8c968", _("Frankreich, 16. Jahrhundert"), _("Einst der teuerste Tafelapfel, an Königshöfen serviert.")),
    ("Gloster", "#b82a35", "#7a1323", _("Altes Land, 1951 gekreuzt"), _("Dunkelrot und hoch gebaut wie ein kleiner Turm.")),
    ("Idared", "#c8b64c", "#bb2a30", _("Idaho, 1942"), _("Bleibt monatelang knackig und ist gut für Kuchen.")),
    ("Topaz", "#e8b545", "#cb4a2c", _("Böhmen, 1984"), _("Von Natur aus gegen Schorf gewappnet, darum im Bio-Garten beliebt.")),
]


def apfel(m, x, y, r, oben, unten):
    """gemalter Apfel, Mitte x, y"""
    cr = m.cr
    cr.save()
    cr.translate(x, y)
    cr.scale(r, r)
    cr.save()
    cr.translate(0, 1.02)
    cr.scale(.8, .10)
    cr.arc(0, 0, 1, 0, 2 * math.pi)
    cr.restore()
    m.farbe((0, 0, 0, .16))
    cr.fill()
    cr.move_to(0, -.62)
    cr.curve_to(.25, -.95, 1.02, -.92, 1.0, -.12)
    cr.curve_to(.98, .55, .55, 1.02, .24, .98)
    cr.curve_to(.10, .96, .08, .90, 0, .90)
    cr.curve_to(-.08, .90, -.10, .96, -.24, .98)
    cr.curve_to(-.55, 1.02, -.98, .55, -1.0, -.12)
    cr.curve_to(-1.02, -.92, -.25, -.95, 0, -.62)
    cr.close_path()
    cr.set_source(m.verlauf(-.8, -.7, .7, .9, oben, mischen(oben, unten, .55), unten))
    cr.fill_preserve()
    cr.save()
    cr.clip()
    for i in range(26):                                     # feine Punkte auf der Schale
        w, d = i * 2.4, .25 + .7 * ((i * 37) % 26) / 26
        cr.arc(math.cos(w) * d, math.sin(w) * d * .95 + .05, .016, 0, 2 * math.pi)
        m.farbe((1, 1, .85, .45))
        cr.fill()
    m.schein(.25, .9, 1.0, "#000000", .20)
    m.schein(-.45, -.38, .55, "#ffffff", .55)
    cr.restore()
    cr.new_path()
    cr.set_line_width(.10)
    cr.move_to(0, -.60)
    cr.curve_to(.02, -.85, .06, -1.0, .16, -1.16)
    m.farbe("#6b4a2b")
    cr.stroke()
    cr.move_to(.10, -.88)
    cr.curve_to(.30, -1.32, .75, -1.28, .92, -1.14)
    cr.curve_to(.75, -.80, .38, -.72, .10, -.88)
    cr.close_path()
    cr.set_source(m.verlauf(.1, -1.2, .9, -.8, "#8ccf55", "#3f8f3a"))
    cr.fill()
    cr.restore()


@dabei
class Apfelsorte(Widget):
    art, gruppe, symbol, farbe, groessen = "apfelsorte", "wissen", "apple", "#c1432e", "sm"
    name = _("Apfel des Tages")
    text = _("Alte und neue Sorten mit ihrer Geschichte. Was wäre boskoop ohne Äpfel?")
    suche = "apple obst sorte boskoop"

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.plus = 0

    def takt(self):
        return self.mitternacht()

    def klick(self):
        self.plus += 1
        if self.kachel:
            self.kachel.animieren(.5, self.huepfen, None)

    def huepfen(self, t):
        self.hub = math.sin(t * math.pi) * 9
        self.neu()
    hub = 0

    def malen(self, m):
        n = (0 if self.probe else date.today().toordinal()) + self.plus
        name, a, b, her, satz = AEPFEL[n % len(AEPFEL)]
        if self.groesse == "s":
            apfel(m, 82, 74 - self.hub, 42, a, b)
            m.text(82, 124, name, 14, None, "halbfett", ausrichtung="m") if m.messen(name, 14, "halbfett")[0] < 150 else \
                m.text(8, 125, name, 12, None, "halbfett", 148, ausrichtung="m")
            m.text(8, 142, her, 10.5, m.f.text2, breite=148, ausrichtung="m")
            return
        apfel(m, 78, 88 - self.hub, 48, a, b)
        m.text(150, 20, name, 18, None, "fett", m.b - 166)
        m.text(150, 43, her, 12, mischen(b, "#ffffff" if m.f.dunkel else "#000000", .25), "halbfett", m.b - 166)
        m.text(150, 64, satz, 12.5, m.f.text2, breite=m.b - 166, zeilen=5)
