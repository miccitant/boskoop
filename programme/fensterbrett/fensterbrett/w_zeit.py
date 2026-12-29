"""Uhren und Zeit"""
import math
import time
from datetime import date, datetime, timedelta

import cairo

from .basis import Option, Widget, dabei
from .kern import (_, AUSWAHLFARBEN, BLAU, DEUTSCH, GELB, GRUEN, INDIGO, LILA, MONATE, ORANGE, PINK, ROT, TAGE, TAGE_KURZ, dauer,
                   datum_kurz, mischen, rgb, starten, uhr24, uhrzeit)
from . import himmel, quellen
from .takt import TAKT
from .weltkarte import OBEN, SCHRITT, SPALTEN, ZEILEN

FARBWAHL = dict(AUSWAHLFARBEN)


def zeiger(cr, x, y, winkel, laenge, dicke, farbe, hinten=0.0, rund=True):
    cr.save()
    cr.translate(x, y)
    cr.rotate(winkel)
    cr.set_line_width(dicke)
    cr.set_line_cap(cairo.LineCap.ROUND if rund else cairo.LineCap.BUTT)
    cr.set_source_rgba(*rgb(farbe))
    cr.move_to(0, hinten)
    cr.line_to(0, -laenge)
    cr.stroke()
    cr.restore()


@dabei
class Uhr(Widget):
    art, gruppe, symbol, farbe, groessen = "uhr", "zeit", "clock", "#1c1c1e", "sl"
    name = _("Uhr")
    text = _("Eine Zeigeruhr in fünf Stilen, auch für andere Städte.")
    suche = "clock analog zeiger zeit time"
    STILE = [("hell", _("Hell")), ("dunkel", _("Dunkel")), ("bahnhof", _("Bahnhof")), ("schlicht", _("Schlicht")),
             ("farbe", _("Systemfarbe"))]
    optionen = (Option("stil", _("Zifferblatt"), "wahl", "hell", auswahl=STILE),
                Option("sekunden", _("Sekundenzeiger"), "schalter", True),
                Option("ort", _("Stadt"), "ort", None, leer=_("Hier")))

    def lage(self):
        ort = self.o("ort")
        if ort and ort.get("zone"):
            from zoneinfo import ZoneInfo
            try:
                return datetime.now(ZoneInfo(ort["zone"])), ort["name"]
            except (KeyError, ValueError, OSError):
                pass
        return datetime.now(), ""

    def takt(self):
        return self.naechste_sekunde() if self.o("sekunden") else self.naechste_minute()

    def malen(self, m):
        cr, st = m.cr, self.o("stil")
        t, stadt = (datetime(2026, 1, 1, 10, 9, 36), "") if self.probe else self.lage()
        x, y, r = m.b / 2, m.h / 2, m.b / 2 - m.b * .075
        k = r / 70
        tinte, blatt, sek = {"hell": ("#17171a", "#ffffff", "#ff5a36"), "dunkel": ("#f4f4f6", "#1d1d21", ORANGE),
                             "bahnhof": ("#111114", "#fdfdfd", "#e3231b"), "schlicht": (m.f.text, None, m.f.akzent),
                             "farbe": ("#ffffff", m.f.akzent, "#ffffff")}[st]
        if blatt:
            m.schein(x, y + 3 * k, r * 1.12, "#000000", .28)
            cr.new_sub_path()
            cr.arc(x, y, r, 0, 2 * math.pi)
            cr.set_source(m.verlauf(0, y - r, 0, y + r, mischen(blatt, "#ffffff", .10), mischen(blatt, "#000000", .07)))
            cr.fill()
        wink = 2 * math.pi / 60
        if st == "bahnhof":
            for i in range(60):
                lang = (20 if i % 15 == 0 else 16) if i % 5 == 0 else 5.5
                zeiger(cr, x + math.sin(i * wink) * (r - 5 * k - lang * k), y - math.cos(i * wink) * (r - 5 * k - lang * k), i * wink,
                       lang * k, (6 if i % 5 == 0 else 2) * k, tinte, rund=False)
        elif st == "schlicht":
            for i in range(12):
                m.kreis(x + math.sin(i * 5 * wink) * r * .93, y - math.cos(i * 5 * wink) * r * .93, (3 if i % 3 == 0 else 1.7) * k,
                        m.f.text if i % 3 == 0 else m.f.text3)
        else:
            for i in range(60):
                if i % 5 or m.b > 200:
                    zeiger(cr, x + math.sin(i * wink) * (r - 6.5 * k), y - math.cos(i * wink) * (r - 6.5 * k), i * wink, 3 * k,
                           (1.6 if i % 5 == 0 else .8) * k, rgb(tinte, .75 if i % 5 == 0 else .35), rund=False)
            for z in range(1, 13):
                m.text(x + math.sin(z * 5 * wink) * r * .77, y - math.cos(z * 5 * wink) * r * .77, z, 14.5 * k, tinte, "mittel",
                       ausrichtung="m", mitte_y=True)
        if stadt:
            m.text(x, y + r * .33, stadt, 8.5 * k, rgb(tinte, .7), "mittel", ausrichtung="m", mitte_y=True)
        hm = (t.hour % 12 + t.minute / 60) * 5 * wink
        mm = (t.minute + (t.second / 60 if self.o("sekunden") else 0)) * wink
        if st == "bahnhof":
            zeiger(cr, x, y, hm, r * .62, 9 * k, tinte, r * .16, rund=False)
            zeiger(cr, x, y, mm, r * .90, 6.5 * k, tinte, r * .16, rund=False)
        else:
            for w, l, d in ((hm, .50, 6), (mm, .76, 6)):         # schlanker Hals, runder Zeiger
                zeiger(cr, x, y, w, r * .16, 2.6 * k, tinte)
                cr.save()
                cr.translate(x, y)
                cr.rotate(w)
                m.rund(-d * k / 2, -r * l, d * k, r * (l - .14), d * k / 2)
                cr.set_source_rgba(*rgb(tinte))
                cr.fill()
                cr.restore()
            m.kreis(x, y, 4.2 * k, tinte)
        if self.o("sekunden"):
            zeiger(cr, x, y, t.second * wink, r * (.66 if st == "bahnhof" else .84), (2.4 if st == "bahnhof" else 1.5) * k, sek,
                   r * .2)
            if st == "bahnhof":
                m.kreis(x + math.sin(t.second * wink) * r * .66, y - math.cos(t.second * wink) * r * .66, 6.4 * k, sek)
            m.kreis(x, y, 2.6 * k, sek)
            if st != "bahnhof":
                m.kreis(x, y, 1.1 * k, blatt or m.f.karte)


@dabei
class Klappuhr(Widget):
    art, gruppe, symbol, farbe, groessen = "klappuhr", "zeit", "clock", "#2b2b30", "sml"
    name = _("Klappuhr")
    text = _("Große Ziffern wie bei den Klappzahlen-Weckern der Siebziger.")
    suche = "digital flip clock zeit"
    eigener_grund, hell = True, False
    optionen = (Option("ton", _("Farbe"), "wahl", "nacht", auswahl=[("nacht", _("Schwarz")), ("creme", _("Creme")),
                                                                    ("orange", _("Orange")), ("gruen", _("Grün"))]),
                Option("datum", _("Datum zeigen"), "schalter", True))
    TOENE = {"nacht": ("#26262b", "#121215", "#2f2f36", "#f3f3f5"), "creme": ("#efe6d6", "#ddd0ba", "#fffaf0", "#2c2620"),
             "orange": ("#f47b20", "#d9581a", "#fff4e6", "#33210f"), "gruen": ("#2f6b57", "#1f4a3d", "#f1f7ee", "#1c3029")}

    def takt(self):
        return self.naechste_minute()

    def malen(self, m):
        t = datetime(2026, 5, 14, 10, 28) if self.probe else datetime.now()
        o, u, blatt, tinte = self.TOENE[self.o("ton")]
        m.grund(o, u)
        std = t.hour if uhr24() else (t.hour - 1) % 12 + 1
        paare = ["%02d" % std, "%02d" % t.minute]
        mit = self.o("datum")
        g = {"s": (8, 68, 90 if mit else 104), "m": (12, 128, 106 if mit else 128), "l": (14, 146, 190)}[self.groesse]
        lu, b, h = g
        x, y = (m.b - 2 * b - lu) / 2, (m.h - h - (22 if mit else 0)) / 2
        fuss = tinte if self.o("ton") == "creme" else "#ffffff"
        for p in paare:
            self.klappe(m, x, y, b, h, p, blatt, tinte)
            x += b + lu
        if mit:
            d = (TAGE_KURZ if m.b < 200 else TAGE)[t.weekday()] + ", " + datum_kurz(t)
            m.text(m.b / 2, y + h + (10 if m.h < 200 else 18), d, 12 if m.h < 200 else 17, rgb(fuss, .75), "mittel", ausrichtung="m")

    @staticmethod
    def klappe(m, x, y, b, h, text, blatt, tinte):
        cr, r = m.cr, b * .1
        m.kasten(x, y + 3, b, h, r, "#000000", .28)
        m.rund(x, y, b, h, r)
        cr.set_source(m.verlauf(0, y, 0, y + h, mischen(blatt, "#ffffff", .10), (.495, blatt), (.505, mischen(blatt, "#000000", .10)),
                                blatt))
        cr.fill()
        gr = m.passend(text, h * .86, "halbfett", b * .86, eng=-1, ziffern=True)
        m.text(x + b / 2, y + h / 2, text, gr, tinte, "halbfett", ausrichtung="m", mitte_y=True, ziffern=True, eng=-1)
        m.linie(x, y + h / 2, x + b, y + h / 2, (0, 0, 0, .5), 1.6)
        m.linie(x, y + h / 2 + 1.4, x + b, y + h / 2 + 1.4, (1, 1, 1, .10), 1)
        for s in (x + 1.5, x + b - 4.5):
            m.kasten(s, y + h / 2 - 5, 3, 10, 1.2, (0, 0, 0, .45))


STADT_VORGABE = [("Wien" if DEUTSCH else "Vienna", 48.21, 16.37, "Europe/Vienna"), ("New York", 40.71, -74.01, "America/New_York"),
                 ("Tokio" if DEUTSCH else "Tokyo", 35.69, 139.69, "Asia/Tokyo"), ("Sydney", -33.87, 151.21, "Australia/Sydney")]


def stadt_vorgabe():
    return [{"name": n, "breite": b, "laenge": l, "zone": z} for n, b, l, z in STADT_VORGABE]


@dabei
class Weltuhr(Widget):
    art, gruppe, symbol, farbe, groessen = "weltuhr", "zeit", "globe", "#0b2a4a", ("m", "l", "xl")
    name = _("Weltuhr")
    text = _("Wo ist gerade Tag, wo Nacht? Dazu die Uhrzeit in deinen Städten.")
    suche = "world clock zeitzone timezone map karte tag nacht"
    eigener_grund, hell = True, False
    optionen = (Option("orte", _("Städte"), "orte", stadt_vorgabe, hoechstens=6),)

    def takt(self):
        return self.naechste_minute()

    def malen(self, m):
        from zoneinfo import ZoneInfo
        jetzt = 1778748480 if self.probe else time.time()
        m.grund("#0d2742", "#081322")
        orte = [o for o in self.o("orte") if isinstance(o, dict) and o.get("zone")][:6 if m.b > 400 else 4]
        streifen = 0 if self.groesse == "m" else 74 if self.groesse == "xl" else 116
        kb, kh = m.b - 24, m.h - streifen - 24
        s = min(kb / SPALTEN, kh / len(ZEILEN))
        x0, y0 = (m.b - s * SPALTEN) / 2, 12 + (kh - s * len(ZEILEN)) / 2
        self.karte(m, x0, y0, s, jetzt)
        zeiten = []
        for o in orte:
            try:
                zeiten.append((o, datetime.fromtimestamp(jetzt, ZoneInfo(o["zone"]))))
            except (KeyError, ValueError, OSError):
                continue
        hier = datetime.fromtimestamp(jetzt)
        for i, (o, t) in enumerate(zeiten):
            x = x0 + (o["laenge"] + 180) / SCHRITT * s
            y = y0 + (OBEN - o["breite"]) / SCHRITT * s
            tag = himmel.sonnenhoehe(jetzt, o["breite"], o["laenge"]) > -.8
            f = "#ffcf4a" if tag else "#8fb4ff"
            m.schein(x, y, 11, f, .7)
            m.kreis(x, y, 3.1, f)
            m.kreis(x, y, 1.3, "#ffffff")
            if self.groesse == "m":
                txt = uhrzeit(t.timetuple())
                b, _h = m.messen(txt, 11, "halbfett", ziffern=True)
                tx = min(max(x - b / 2 - 5, 6), m.b - b - 16)
                ty = y + 7 if y < m.h - 40 else y - 25
                m.kasten(tx, ty, b + 10, 17, 8.5, (.03, .07, .13, .82))
                m.text(tx + 5, ty + 8.5, txt, 11, "#ffffff", "halbfett", ziffern=True, mitte_y=True)
        if not streifen or not zeiten:
            return
        spalten = len(zeiten) if self.groesse == "xl" else 2
        b = (m.b - 32) / spalten
        zeilen = math.ceil(len(zeiten) / spalten)
        y0 = m.h - streifen + (2 if self.groesse == "xl" else 6)
        for i, (o, t) in enumerate(zeiten):
            x, y = 16 + i % spalten * b, y0 + i // spalten * (54 if zeilen > 1 else 60)
            tag = himmel.sonnenhoehe(jetzt, o["breite"], o["laenge"]) > -.8
            m.symbol("sun" if tag else "moon", x, y + 6, 14, "#ffcf4a" if tag else "#8fb4ff", 2.2)
            m.text(x + 20, y, uhrzeit(t.timetuple()), 21, "#ffffff", "halbfett", ziffern=True)
            std = (t.utcoffset().total_seconds() - (hier.astimezone().utcoffset().total_seconds())) / 3600
            ab = "" if not std else (" %+g" % std).replace(".", ",") + _(" Std.")
            m.text(x + 20, y + 26, o["name"] + ab, 11.5, (1, 1, 1, .62), breite=b - 26)

    @staticmethod
    def karte(m, x0, y0, s, jetzt):
        cr = m.cr
        sb, sl = himmel.sonnenort(jetzt)
        sb = math.radians(sb)
        gruppen = {}
        for z, zeile in enumerate(ZEILEN):
            bits = int(zeile, 16)
            lat = math.radians(OBEN - (z + .5) * SCHRITT)
            si, co = math.sin(lat) * math.sin(sb), math.cos(lat) * math.cos(sb)
            for sp in range(SPALTEN):
                if bits >> (SPALTEN - 1 - sp) & 1:
                    h = si + co * math.cos(math.radians(-180 + (sp + .5) * SCHRITT - sl))
                    gruppen.setdefault(max(0, min(6, int((h + .16) / .32 * 6))), []).append((sp, z))
        for stufe, punkte in gruppen.items():           # sieben Helligkeiten: weiche Dämmerung mit wenig Zeichenarbeit
            cr.set_source_rgba(*mischen("#2b4a73", "#ffe2a0", stufe / 6))
            r = s * .39
            for sp, z in punkte:
                cr.rectangle(x0 + (sp + .5) * s - r, y0 + (z + .5) * s - r, 2 * r, 2 * r)
            cr.fill()


@dabei
class Kurzzeit(Widget):
    art, gruppe, symbol, farbe, groessen = "kurzzeit", "zeit", "timer", ORANGE, "sm"
    name = _("Kurzzeitwecker")
    text = _("Für Tee, Nudeln oder eine Pause. Meldet sich mit einem Ton, auch wenn das Fensterbrett zu ist.")
    suche = "timer eieruhr countdown küche tee"
    WAHL = [1, 3, 5, 10, 15, 20, 30, 45, 60, 90]
    optionen = (Option("name", _("Name"), "text", ""),)

    def stand(self):
        """(Rest, Dauer, läuft)"""
        d = max(1, int(self.opt.get("dauer") or 300))
        if self.probe:
            return 222, 300, True
        if self.opt.get("ende"):
            return max(0, self.opt["ende"] - time.time()), d, True
        if self.opt.get("rest"):
            return self.opt["rest"], d, False
        return d, d, False

    def start(self):
        super().start()
        self.wecker()

    def ende(self):
        TAKT.ab(("wecker", id(self)))

    def wecker(self):
        if (self.opt.get("ende") or 0) < time.time() - 120:     # der Mac war aus: nicht Stunden später klingeln
            self.opt.pop("ende", None)
        if self.opt.get("ende") and not self.probe:
            TAKT.an(("wecker", id(self)), self.opt["ende"], self.klingeln)
        else:
            TAKT.ab(("wecker", id(self)))

    def klingeln(self):
        self.opt.pop("ende", None)
        self.opt.pop("rest", None)
        self.setze("dauer", self.opt.get("dauer") or 300)
        starten("notify-send", "-i", "boskoop-fensterbrett", "-u", "critical", "-t", "20000", "--",
                self.o("name") or _("Die Zeit ist um"), _("{d} sind vorbei.").format(d=dauer(self.opt["dauer"])))
        starten("canberra-gtk-play", "-i", "alarm-clock-elapsed", "-d", "Fensterbrett")
        self.neu()
        self.planen()

    def takt(self):
        return self.naechste_sekunde() if self.opt.get("ende") else None

    def los(self):
        rest, _d, laeuft = self.stand()
        if laeuft:
            self.opt["rest"] = max(1, rest)
            self.setze("ende", None)
        else:
            self.opt["rest"] = None
            self.setze("ende", time.time() + rest)
        self.wecker()
        self.neu()
        self.planen()

    def zurueck(self):
        self.opt["rest"] = None
        self.setze("ende", None)
        self.wecker()
        self.neu()
        self.planen()

    def dauer(self, minuten):
        self.opt["rest"] = self.opt["ende"] = None
        self.setze("dauer", minuten * 60)
        self.los()

    def anders(self, vz):
        rest, d, laeuft = self.stand()
        if laeuft:
            self.setze("ende", self.opt["ende"] + 60 * vz)
            self.setze("dauer", max(60, d + 60 * vz))
            self.wecker()
        else:
            minuten = d // 60 + vz * (1 if d < 900 or (d == 900 and vz < 0) else 5)
            self.opt["rest"] = None
            self.setze("dauer", max(1, min(600, minuten)) * 60)
        self.neu()

    def scrollen(self, dy):
        if self.opt.get("ende"):
            return False
        self.anders(-1 if dy > 0 else 1)
        return True

    def malen(self, m):
        rest, d, laeuft = self.stand()
        angehalten = not laeuft and self.opt.get("rest")
        x, y, r = 82, 82, 60
        m.ring(x, y, r, rest / d if laeuft or angehalten else 1, ORANGE, 8, verlauf=(ORANGE, "#ffb340"))
        txt = dauer(math.ceil(rest))
        m.text(x, y - 11, txt, 25 if len(txt) < 6 else 20, None, "halbfett", ausrichtung="m", mitte_y=True, ziffern=True)
        m.knopf("los", x - 15, y + 8, 30, 30, self.los, symbol="pause" if laeuft else "play", farbe=ORANGE, voll=True,
                symbolgroesse=13)
        if self.groesse == "m":
            m.text(166, 18, self.o("name") or _("Kurzzeitwecker"), 13, None, "halbfett", 160)
            if laeuft or angehalten:
                m.text(166, 38, _("fertig um {z}").format(z=uhrzeit(time.time() + rest)) if laeuft else _("angehalten"), 12, m.f.text2)
                m.knopf("weniger", 166, 72, 74, 30, lambda: self.anders(-1), _("−1 Min."), groesse=12)
                m.knopf("mehr", 248, 72, 74, 30, lambda: self.anders(1), _("+1 Min."), groesse=12)
                m.knopf("weg", 166, 110, 156, 30, self.zurueck, _("Zurücksetzen"), groesse=12)
            else:
                m.text(166, 38, _("Minuten antippen, los geht’s"), 11.5, m.f.text2, breite=164)
                for i, n in enumerate((1, 3, 5, 10, 15, 20, 30, 60)):
                    m.knopf("w%d" % n, 166 + i % 4 * 40, 66 + i // 4 * 42, 34, 34, lambda n=n: self.dauer(n), str(n),
                            groesse=13, r=17)
        elif angehalten:
            m.knopf("weg", 128, 10, 26, 26, self.zurueck, symbol="rotate-ccw", symbolgroesse=13)
        elif not laeuft:
            m.knopf("weniger", 10, 128, 26, 26, lambda: self.anders(-1), symbol="minus", symbolgroesse=13)
            m.knopf("mehr", 128, 128, 26, 26, lambda: self.anders(1), symbol="plus", symbolgroesse=13)


@dabei
class Stoppuhr(Widget):
    art, gruppe, symbol, farbe, groessen = "stoppuhr", "zeit", "timer", "#30b0c7", "sm"
    name = _("Stoppuhr")
    text = _("Start, Stopp und Rundenzeiten.")
    suche = "stopwatch sport runden laps"

    def zeit(self):
        if self.probe:
            return 83.42
        return (self.opt.get("summe") or 0) + (time.time() - self.opt["seit"] if self.opt.get("seit") else 0)

    def takt(self):
        return time.time() + .1 if self.opt.get("seit") else None

    def los(self):
        if self.opt.get("seit"):
            self.opt["summe"] = self.zeit()
            self.setze("seit", None)
        else:
            self.setze("seit", time.time())
        self.neu()
        self.planen()

    def runde(self):
        if self.opt.get("seit"):
            self.setze("runden", [round(self.zeit(), 2)] + (self.opt.get("runden") or [])[:20])
        else:
            self.opt["summe"] = 0
            self.setze("runden", [])
        self.neu()

    def malen(self, m):
        t, laeuft = self.zeit(), bool(self.opt.get("seit")) or self.probe
        x, y, r = 82, 68, 46
        cr = m.cr
        for i in range(60):
            an = i <= t % 60
            zeiger(cr, x + math.sin(i * math.pi / 30) * (r - 5), y - math.cos(i * math.pi / 30) * (r - 5), i * math.pi / 30, 6,
                   1.8, "#30b0c7" if an and t else m.f.flaeche2)
        txt = dauer(t)
        m.text(x, y - 5, txt, 20 if len(txt) < 6 else 15, None, "halbfett", ausrichtung="m", mitte_y=True, ziffern=True)
        m.text(x, y + 14, "%02d" % (t * 100 % 100), 12, m.f.text2, "mittel", ausrichtung="m", mitte_y=True, ziffern=True)
        m.knopf("los", 86, 124, 64, 28, self.los, _("Stopp") if laeuft else _("Start"), farbe=ROT if laeuft else GRUEN, groesse=12)
        m.knopf("runde", 14, 124, 64, 28, self.runde, _("Runde") if laeuft else _("Null"), groesse=12)
        if self.groesse == "m":
            runden = [83.42, 55.1, 27.8] if self.probe else self.opt.get("runden") or []
            m.linie(168, 16, 168, 148)
            if not runden:
                m.text(256, 82, _("Runden stehen hier"), 12, m.f.text3, ausrichtung="m", mitte_y=True)
            einzeln = [a - b for a, b in zip(runden, runden[1:] + [0])]
            for i, r_ in enumerate(einzeln[:6]):
                y = 16 + i * 22
                f = GRUEN if len(einzeln) > 1 and r_ == min(einzeln) else ROT if len(einzeln) > 1 and r_ == max(einzeln) else m.f.text
                m.text(182, y, _("Runde {n}").format(n=len(runden) - i), 12.5, m.f.text2)
                m.text(328, y, dauer(r_) + ",%02d" % (r_ * 100 % 100), 12.5, f, "mittel", ausrichtung="r", ziffern=True)


@dabei
class Countdown(Widget):
    art, gruppe, symbol, farbe, groessen = "countdown", "zeit", "hourglass", PINK, "sm"
    name = _("Vorfreude")
    text = _("Zählt die Tage bis zum Urlaub, zum Geburtstag oder zu Weihnachten.")
    suche = "countdown tage bis urlaub geburtstag weihnachten"
    eigener_grund, hell = True, False
    BILDER = [("gift", _("Geschenk")), ("cake", _("Torte")), ("plane", _("Reise")), ("heart", _("Herz")), ("star", _("Stern")),
              ("snowflake", _("Winter")), ("sun", _("Sommer")), ("target", _("Ziel"))]
    optionen = (Option("titel", _("Worauf freust du dich?"), "text", ""),
                Option("tag", _("Datum"), "datum", None),
                Option("jedes_jahr", _("Jedes Jahr"), "schalter", False),
                Option("bild", _("Symbol"), "wahl", "gift", auswahl=BILDER),
                Option("farbe", _("Farbe"), "farbe", "pink"))
    VERLAUF = {"rot": ("#ff6a5b", "#c01f3a"), "orange": ("#ffb03a", "#f0591e"), "gelb": ("#ffd75e", "#f09a14"),
               "gruen": ("#5bd98a", "#128a5c"), "blau": ("#55b7ff", "#1b5fd6"), "indigo": ("#8b8bff", "#3f35b8"),
               "lila": ("#cf8bff", "#7a2fc4"), "pink": ("#ff86b5", "#d6246e")}

    def takt(self):
        return self.mitternacht()

    def malen(self, m):
        a, b = self.VERLAUF.get(self.o("farbe"), self.VERLAUF["pink"])
        m.grund(a, b, schraeg=True)
        gr = 150 if self.groesse == "m" else 116
        m.symbol(self.o("bild"), m.b - gr * .78, m.h - gr * .74, gr, (1, 1, 1, .17), 1.6)
        heute = date(2026, 5, 14) if self.probe else date.today()
        try:
            tag = date(2026, 6, 20) if self.probe else date.fromisoformat(self.o("tag"))
        except (TypeError, ValueError):
            tag = date(heute.year, 12, 24)
        titel = self.o("titel") or (_("Urlaub am Meer") if self.probe else _("Heiliger Abend") if not self.o("tag") else
                                    datum_kurz(tag))
        if self.o("jedes_jahr") or not self.o("tag"):
            for j in (heute.year, heute.year + 1):
                try:
                    tag = tag.replace(year=j)
                except ValueError:                      # 29. Februar
                    tag = date(j, 3, 1)
                if tag >= heute:
                    break
        n = (tag - heute).days
        w = "#ffffff"
        m.text(16, 14, titel, 14, w, "halbfett", m.b - 32, 2)
        zahl = str(abs(n)) if n else _("Heute!")
        g = m.passend(zahl, 60 if n else 38, "fett", m.b - 32, eng=-1.5)
        m.text(15, m.h - 38 - g * 1.16, zahl, g, w, "fett", eng=-1.5)
        unter = (_("Tag") if n == 1 else _("Tage")) if n > 0 else (_("Tag her") if n == -1 else _("Tage her")) if n else _("Es ist so weit")
        m.text(16, m.h - 34, unter + (" · " + datum_kurz(tag) if self.groesse == "m" and n else ""), 13, (1, 1, 1, .85), "mittel")


@dabei
class Jahr(Widget):
    art, gruppe, symbol, farbe, groessen = "jahr", "zeit", "activity", GRUEN, "sm"
    name = _("Jahr in Punkten")
    text = _("Jeder Tag ein Punkt: So viel vom Jahr, Monat und Tag ist schon um.")
    suche = "year progress fortschritt jahr"
    optionen = (Option("farbe", _("Farbe"), "farbe", "gruen"),)

    def takt(self):
        return self.naechste_minute(30)

    def malen(self, m):
        t = datetime(2026, 5, 14, 15, 0) if self.probe else datetime.now()
        n = (date(t.year + 1, 1, 1) - date(t.year, 1, 1)).days
        i = (t.date() - date(t.year, 1, 1)).days
        f = FARBWAHL.get(self.o("farbe"), GRUEN)
        anteil = (i + (t.hour * 60 + t.minute) / 1440) / n
        m.text(16, 14, t.year, 14, f, "fett")
        m.text(m.b - 16, 14, "%d %%" % (anteil * 100), 14, m.f.text2, "mittel", ausrichtung="r", ziffern=True)
        spalten = 23 if self.groesse == "s" else 46
        zeilen = math.ceil(n / spalten)
        sb, sh = (m.b - 30) / spalten, (m.h - (66 if self.groesse == "s" else 72)) / zeilen
        r = min(sb, sh) * .36
        for d in range(n):
            x, y = 15 + (d % spalten + .5) * sb, 40 + (d // spalten + .5) * sh
            if d == i:
                m.kreis(x, y, r * 2.2, f, .3)
                m.kreis(x, y, r * 1.35, f)
            else:
                m.kreis(x, y, r, f if d < i else m.f.flaeche2, .8 if d < i else 1)
        if self.groesse == "s":
            m.text(16, m.h - 25, _("noch {n} Tage").format(n=n - i - 1), 11, m.f.text2)
        else:
            tage = (date(t.year + t.month // 12, t.month % 12 + 1, 1) - date(t.year, t.month, 1)).days
            teile = [(MONATE[t.month - 1], (t.day - 1 + t.hour / 24) / tage), (_("Woche"), (t.weekday() + t.hour / 24) / 7),
                     (_("Heute"), (t.hour * 60 + t.minute) / 1440)]
            b = (m.b - 32 - 28) / 3
            for k, (name, a) in enumerate(teile):
                x = 16 + k * (b + 14)
                m.text(x, m.h - 33, name, 10.5, m.f.text2, breite=b - 30)
                m.text(x + b, m.h - 33, "%d %%" % (a * 100), 10.5, m.f.text2, ausrichtung="r", ziffern=True)
                m.balken(x, m.h - 16, b, 4, a, f)


class MitOrt(Widget):
    optionen = (Option("ort", _("Ort"), "ort", None, leer=_("Wie in der Mitteilungszentrale")),)

    def ort(self):
        o = self.o("ort")
        if self.probe:
            return {"name": "Wien" if DEUTSCH else "Vienna", "breite": 48.21, "laenge": 16.37}
        return o if isinstance(o, dict) and "breite" in o and "laenge" in o else quellen.vorgabe_ort()


@dabei
class Sonne(MitOrt):
    art, gruppe, symbol, farbe, groessen = "sonne", "wetter", "sunrise", "#ff9f0a", "sm"
    name = _("Sonnenstand")
    text = _("Aufgang, Untergang und wo die Sonne gerade steht. Rechnet selbst, ohne Internet.")
    suche = "sunrise sunset sonne aufgang untergang tageslicht"
    eigener_grund, hell = True, False

    def takt(self):
        return self.naechste_minute(5)

    def malen(self, m):
        o = self.ort()
        jetzt = 1778767200 if self.probe else time.time()
        l = time.localtime(jetzt)
        mn = time.mktime((l.tm_year, l.tm_mon, l.tm_mday, 0, 0, 0, 0, 0, -1))
        auf, unter, mittag = himmel.sonnenzeiten(mn, o["breite"], o["laenge"])
        hoch = himmel.sonnenhoehe(jetzt, o["breite"], o["laenge"])
        if hoch > 8:
            f = ("#2f7fd6", "#7cc0f2")
        elif hoch > -1:
            f = ("#5a4a94", "#e8795a", "#ffc26b")
        elif hoch > -10:
            f = ("#1c2352", "#5b4386", "#c0697a")
        else:
            f = ("#0a1030", "#1d2856")
        m.grund(*f)
        cr = m.cr
        oben = 40 if self.groesse == "s" else 34
        x0, x1, boden, spitze = 0, m.b, m.h * .64, oben + 8
        # Kurve der Sonnenhöhe über den ganzen Tag
        hoehen = [himmel.sonnenhoehe(mn + i * 1800, o["breite"], o["laenge"]) for i in range(49)]
        lo, hi = min(hoehen), max(hoehen)
        ab = lambda h: boden - h / hi * (boden - spitze) if h > 0 and hi > 0 else boden + h / min(-1, lo) * (m.h - 48 - boden + 14)  # noqa: E731
        cr.new_path()
        for i, h in enumerate(hoehen):
            (cr.line_to if i else cr.move_to)(x0 + (x1 - x0) * i / 48, ab(h))
        cr.set_line_width(2.2)
        cr.set_source_rgba(1, 1, 1, .38)
        cr.stroke()
        m.linie(0, boden, m.b, boden, (1, 1, 1, .28), 1)
        x = x0 + (x1 - x0) * (jetzt - mn) / 86400
        y = ab(hoch)
        if hoch > -.8:
            m.schein(x, y, 34, "#fff1b8", .75)
            m.kreis(x, y, 8, "#fff6d8")
        else:
            m.kreis(x, y, 6, (1, 1, 1, .55))
        tag_ = (unter - auf) if auf and unter else (86400 if hoch > 0 else 0)
        if auf and unter:
            naechst = ("sunrise", _("Aufgang"), auf) if jetzt < auf else ("sunset", _("Untergang"), unter) if jetzt < unter \
                else ("sunrise", _("Aufgang"), himmel.sonnenzeiten(mn + 86400, o["breite"], o["laenge"])[0] or auf)
        else:
            naechst = None
        w = "#ffffff"
        if self.groesse == "s":
            m.symbol(naechst[0] if naechst else "sun", 16, 14, 15, w, 2.2)
            m.text(36, 13, naechst[1] if naechst else o["name"], 12.5, w, "halbfett", m.b - 48)
            m.text(16, m.h - 40, uhrzeit(naechst[2]) if naechst else (_("Polartag") if hoch > 0 else _("Polarnacht")), 24 if naechst else 16,
                   w, "halbfett", ziffern=True)
        else:
            m.text(16, 13, o["name"], 13, w, "halbfett", 180)
            m.text(m.b - 16, 13, _("Tageslicht {d}").format(d=dauer(tag_ // 60 * 60)[:-3]), 12, (1, 1, 1, .8), ausrichtung="r",
                   ziffern=True)
            if auf and unter:
                for sym, z, xx in (("sunrise", auf, 16), ("sun", mittag, m.b / 2 - 34), ("sunset", unter, m.b - 84)):
                    m.symbol(sym, xx, m.h - 33, 16, (1, 1, 1, .85), 2.1)
                    m.text(xx + 21, m.h - 34, uhrzeit(z), 14, w, "halbfett", ziffern=True)


FLECKEN = [(-.30, -.38, .30, .24, .17), (.22, -.42, .20, .18, .15), (.40, -.12, .20, .17, .14), (-.48, .02, .26, .36, .15),
           (.62, -.30, .10, .13, .12), (-.12, .34, .22, .16, .10), (.05, -.08, .16, .11, .08), (.36, .22, .15, .20, .09),
           (-.30, .55, .07, .07, .07)]


def mond_malen(m, x, y, r, phase, sued=False):
    """Mondscheibe mit Flecken und Schattengrenze"""
    cr = m.cr
    cr.save()
    m.schein(x, y, r * 1.55, "#cfd8ff", .28 * (1 - abs(phase - .5) * 1.6))
    cr.translate(x, y)
    if sued:
        cr.rotate(math.pi)
    cr.arc(0, 0, r, 0, 2 * math.pi)
    cr.clip()
    cr.set_source_rgb(.11, .12, .19)                    # Erdschein auf der dunklen Seite
    cr.paint()

    def hell():
        g = cairo.RadialGradient(-r * .2, -r * .25, r * .1, 0, 0, r * 1.05)
        g.add_color_stop_rgb(0, .985, .97, .92)
        g.add_color_stop_rgb(.75, .87, .86, .83)
        g.add_color_stop_rgb(1, .70, .70, .71)
        cr.set_source(g)
        cr.paint()
        for fx, fy, fb, fh, a in FLECKEN:
            cr.save()
            cr.translate(fx * r, fy * r)
            cr.scale(fb * r, fh * r)
            g = cairo.RadialGradient(0, 0, .3, 0, 0, 1)
            g.add_color_stop_rgba(0, .36, .37, .42, a * 2.5)
            g.add_color_stop_rgba(1, .36, .37, .42, 0)
            cr.set_source(g)
            cr.arc(0, 0, 1, 0, 2 * math.pi)
            cr.fill()
            cr.restore()
        for kx, ky, kr in ((-.12, .74, .07), (.55, .42, .05), (-.62, -.28, .05), (.08, .12, .045), (-.42, -.62, .04), (.3, .66, .05)):
            cr.set_source_rgba(1, 1, 1, .20)
            cr.arc(kx * r, ky * r, kr * r, 0, 2 * math.pi)
            cr.fill()
            cr.set_source_rgba(.3, .3, .36, .20)
            cr.arc(kx * r + kr * r * .18, ky * r + kr * r * .2, kr * r * .8, 0, 2 * math.pi)
            cr.fill()
    # beleuchteter Teil: halber Kreis und halbe Ellipse
    zu = phase < .5
    k = math.cos(2 * math.pi * phase)                   # 1 Neumond, -1 Vollmond
    cr.save()
    if not zu:
        cr.scale(-1, 1)
    cr.new_path()
    cr.arc(0, 0, r, -math.pi / 2, math.pi / 2)
    n = 28
    for i in range(n + 1):
        w = math.pi / 2 - i / n * math.pi
        cr.line_to(k * r * math.cos(w), r * math.sin(w))
    cr.close_path()
    if not zu:
        cr.scale(-1, 1)
    cr.clip()
    hell()
    cr.restore()
    cr.restore()


@dabei
class Mond(MitOrt):
    art, gruppe, symbol, farbe, groessen = "mond", "wetter", "moon", INDIGO, "sm"
    name = _("Mond")
    text = _("Der Mond von heute Nacht und wann er wieder voll ist. Rechnet selbst, ohne Internet.")
    suche = "moon phase vollmond neumond"
    eigener_grund, hell = True, False
    NAMEN = [_("Neumond"), _("Zunehmende Sichel"), _("Erstes Viertel"), _("Zunehmender Mond"), _("Vollmond"),
             _("Abnehmender Mond"), _("Letztes Viertel"), _("Abnehmende Sichel")]

    def takt(self):
        return self.naechste_minute(60)

    @classmethod
    def phasenname(cls, p):
        for i, mitte in enumerate((0, .25, .5, .75)):
            if abs((p - mitte + .5) % 1 - .5) < .017:
                return cls.NAMEN[i * 2]
        return cls.NAMEN[1 + 2 * int(p * 4)]

    def malen(self, m):
        jetzt = 1779400000 if self.probe else time.time()
        p, hell, _alter = himmel.mond(jetzt)
        m.grund("#0b0f26", "#1c2450")
        for i in range(34 if self.groesse == "m" else 18):             # Sterne: immer dieselben
            sx, sy = (i * 73.7 + 11) % m.b, (i * 41.3 + 7) % m.h
            m.kreis(sx, sy, .6 + i % 3 * .35, (1, 1, 1, .25 + i % 4 * .12))
        sued = self.ort()["breite"] < 0
        voll = himmel.naechste_phase(jetzt, .5)
        tage = (date.fromtimestamp(voll) - date.fromtimestamp(jetzt)).days
        wann = _("heute") if tage == 0 else _("morgen") if tage == 1 else _("in {n} Tagen").format(n=tage)
        if self.groesse == "s":
            mond_malen(m, 82, 64, 44, p, sued)
            m.text(8, 118, self.phasenname(p), 12.5, "#ffffff", "halbfett", 148, ausrichtung="m")
            m.text(8, 136, _("Vollmond {w}").format(w=wann), 11, (1, 1, 1, .65), breite=148, ausrichtung="m")
        else:
            mond_malen(m, 84, 82, 58, p, sued)
            m.text(164, 26, self.phasenname(p), 16, "#ffffff", "halbfett", 166, 2)
            neu = himmel.naechste_phase(jetzt, 0)
            for i, (a, b) in enumerate(((_("Beleuchtet"), "%d %%" % round(hell * 100)), (_("Vollmond"), datum_kurz(date.fromtimestamp(voll))),
                                        (_("Neumond"), datum_kurz(date.fromtimestamp(neu))))):
                m.text(164, 72 + i * 22, a, 12.5, (1, 1, 1, .62))
                m.text(328, 72 + i * 22, b, 12.5, "#ffffff", "mittel", ausrichtung="r", ziffern=True)
