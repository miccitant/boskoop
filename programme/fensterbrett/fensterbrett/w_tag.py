"""Kalender, Termine, Aufgaben. Termine kommen aus der Kalender-App (boskoop-kalender)."""
import calendar
import ctypes
import time
from datetime import date, datetime, timedelta

from gi.repository import GLib, Gtk

from .basis import Option, Widget, dabei
from .kern import _, AUSWAHLFARBEN, BLAU, GRUEN, MONATE, ORANGE, ROT, TAGE, TAGE_KURZ, app_info, datum_kurz, hat, mischen, oeffnen, starten, \
    uhrzeit
from .quellen import Erinnerungen, Kalenderdaten

PROBE_TAG = datetime(2026, 5, 14, 10, 28)


def kalender_oeffnen(*was):
    """Kalender-App, sonst was das System als Kalender kennt"""
    if hat("boskoop-kalender"):
        starten("boskoop-kalender", *was)
        return
    a = app_info("org.gnome.Calendar.desktop", "thunderbird.desktop", "org.mozilla.Thunderbird.desktop", "net.thunderbird.Thunderbird.desktop")
    if a:
        a.launch([], None)


_erster = [None]


def erster_wochentag():
    """0 = Montag, nach der Regionseinstellung (glibc: _NL_TIME_FIRST_WEEKDAY, 1 = Sonntag)"""
    if _erster[0] is None:
        try:
            c = ctypes.CDLL(None)
            c.nl_langinfo.restype = ctypes.POINTER(ctypes.c_ubyte)
            w = c.nl_langinfo(0x20068)[0]
            _erster[0] = (w + 5) % 7 if 1 <= w <= 7 else 0
        except (OSError, AttributeError, ValueError):
            _erster[0] = 0
    return _erster[0]


class MitKalender(Widget):
    gruppe = "tag"

    def anfang(self):
        self.q = self.quelle(Kalenderdaten)

    def daten(self):
        return self.quelle(Kalenderdaten).daten if self.probe else self.q.daten if getattr(self, "q", None) else None

    def jetzt(self):
        return PROBE_TAG if self.probe else datetime.now()

    def am(self, tag):
        """Termine an diesem Tag"""
        a = datetime.combine(tag, datetime.min.time())
        e = a + timedelta(days=1)
        return [t for t in (self.daten() or {}).get("termine", ()) if t["von"] < e and (t["bis"] > a or t["von"] == t["bis"] >= a)]

    def takt(self):
        return self.mitternacht()


@dabei
class Monat(MitKalender):
    art, symbol, farbe, groessen = "kalender", "calendar-days", ROT, "sml"
    name = _("Kalender")
    text = _("Der ganze Monat auf einen Blick, mit Punkten für deine Termine.")
    suche = "calendar monat datum woche kw"
    tastatur = False
    optionen = (Option("kw", _("Kalenderwochen zeigen"), "schalter", False),)

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.versatz, self.gewaehlt = 0, None

    def _dran(self):
        self.versatz, self.gewaehlt = 0, None
        super()._dran()

    def blaettern(self, n):
        self.versatz += n
        self.neu()

    def scrollen(self, dy):
        jetzt = time.monotonic()
        if jetzt - getattr(self, "gerollt", 0) > .25:
            self.gerollt = jetzt
            self.blaettern(1 if dy > 0 else -1)
        return True

    def waehlen(self, tag):
        if self.gewaehlt == tag or self.groesse == "s":
            kalender_oeffnen("--tag", tag.isoformat())
        self.gewaehlt = tag
        self.neu()

    def malen(self, m):
        heute = self.jetzt().date()
        mo = heute.year * 12 + heute.month - 1 + self.versatz
        jahr, monat = mo // 12, mo % 12 + 1
        g = self.groesse
        if g == "s":
            self.monat(m, 12, 11, 140, 144, jahr, monat, heute, 11, titel=True)
        elif g == "m":
            m.text(20, 14, TAGE[heute.weekday()].upper(), 11.5, ROT, "fett", 130, eng=.4)
            m.text(18, 24, heute.day, 46, None, "leicht", ziffern=True, eng=-1)
            liste = [t for t in self.am(self.gewaehlt or heute) if t["bis"] > self.jetzt() or self.gewaehlt]
            if self.daten() is None:
                m.text(20, 88, _("KW {n}").format(n=heute.isocalendar()[1]), 13, m.f.text2, "mittel")
            elif not liste:
                m.text(20, 88, _("Heute frei"), 13, m.f.text2)
            for i, t in enumerate(liste[:2]):
                self.kurz(m, 20, 86 + i * 34, 146, t)
            self.monat(m, 186, 11, 146, 144, jahr, monat, heute, 11, titel=True)
        else:
            m.text(20, 14, MONATE[monat - 1], 20, None, "fett", 200)
            m.text(20 + m.messen(MONATE[monat - 1], 20, "fett")[0] + 7, 14, jahr, 20, ROT, "leicht", ziffern=True)
            m.knopf("vor", m.b - 44, 13, 26, 26, lambda: self.blaettern(1), symbol="chevron-right", symbolgroesse=14)
            m.knopf("zurueck", m.b - 76, 13, 26, 26, lambda: self.blaettern(-1), symbol="chevron-left", symbolgroesse=14)
            tag = self.gewaehlt or heute
            self.monat(m, 14, 48, m.b - 28, 206, jahr, monat, heute, 13.5, titel=False)
            m.linie(20, 262, m.b - 20, 262)
            liste = self.am(tag)
            wann = _("Heute") if tag == heute else datum_kurz(tag)
            if not liste:
                m.text(20, 272, wann, 12.5, None, "halbfett")
                m.text(20, 291, _("Keine Termine") if self.daten() is not None else _("Kalenderwoche {n}").format(n=tag.isocalendar()[1]), 12.5,
                       m.f.text2)
            for i, t in enumerate(liste[:2]):
                self.kurz(m, 20 + i * 156, 274, 148, t)
            if len(liste) > 2:
                m.text(m.b - 20, 316, _("+{n} weitere").format(n=len(liste) - 2), 11, m.f.text2, ausrichtung="r")

    @staticmethod
    def kurz(m, x, y, b, t):
        m.kasten(x, y + 1, 3, 28, 1.5, t["farbe"])
        m.text(x + 9, y, t["titel"], 12, None, "halbfett", b - 10)
        m.text(x + 9, y + 15, _("ganztägig") if t["ganztags"] else uhrzeit(t["von"].timetuple()), 11, m.f.text2, breite=b - 10, ziffern=True)

    def monat(self, m, x, y, b, h, jahr, monat, heute, gr, titel):
        erst = erster_wochentag()
        kw = self.o("kw") and self.groesse == "l"
        if kw:
            x, b = x + 24, b - 24
        sb = b / 7
        if titel:
            m.text(x + sb * .5 - 7, y, MONATE[monat - 1].upper(), 11.5, ROT, "fett", b - 20, eng=.3)
            y, h = y + 19, h - 19
        for i in range(7):
            wt = (erst + i) % 7
            m.text(x + (i + .5) * sb, y, TAGE_KURZ[wt][:1] if self.groesse != "l" else TAGE_KURZ[wt], gr * .82, m.f.text2 if wt < 5 else m.f.text3,
                   "halbfett", ausrichtung="m")
        y, h = y + gr * 1.35, h - gr * 1.35
        wochen = calendar.Calendar(erst).monthdatescalendar(jahr, monat)
        sh = h / 6 if self.groesse == "l" else h / max(5, len(wochen))
        for w, woche in enumerate(wochen):
            if kw:
                m.text(x - 12, y + (w + .5) * sh, woche[3].isocalendar()[1], 9.5, m.f.text3, ausrichtung="m", mitte_y=True, ziffern=True)
            for i, tag in enumerate(woche):
                innen = tag.month == monat
                if not innen and self.groesse != "l":
                    continue
                cx, cy = x + (i + .5) * sb, y + (w + .5) * sh
                z = m.flaeche("t" + tag.isoformat(), x + i * sb, y + w * sh, sb, sh, lambda t=tag: self.waehlen(t))
                r = min(sb, sh) * .47
                if tag == heute:
                    m.kreis(cx, cy, r, ROT)
                elif tag == self.gewaehlt or (z and self.groesse == "l"):
                    m.kreis(cx, cy, r, m.f.flaeche2)
                f = "#ffffff" if tag == heute else m.f.text3 if not innen else m.f.text if tag.weekday() < 5 else m.f.text2
                m.text(cx, cy, tag.day, gr, f, "fett" if tag == heute else "mittel", ausrichtung="m", mitte_y=True, ziffern=True)
                if self.groesse == "l":
                    farben = []
                    for t in self.am(tag):
                        if t["farbe"] not in farben:
                            farben.append(t["farbe"])
                    for k, fa in enumerate(farben[:3]):
                        m.kreis(cx + (k - (min(3, len(farben)) - 1) / 2) * 5.5, cy + r + (1.5 if tag == heute else -1), 1.9, fa)


@dabei
class Termine(MitKalender):
    art, symbol, farbe, groessen = "termine", "calendar-check", ORANGE, ("s", "m", "l", "xl")
    name = _("Termine")
    text = _("Was heute und in den nächsten Tagen ansteht, aus deinem Kalender.")
    suche = "events agenda kalender als nächstes up next"

    def takt(self):
        n = [self.mitternacht()]
        jetzt = time.time()
        for t in (self.daten() or {}).get("termine", ()):       # wenn ein Termin beginnt oder endet; kurz davor jede Minute
            for z in (t["von"].timestamp(), t["bis"].timestamp()):
                if z > jetzt:
                    n.append(z)
            if 0 < t["von"].timestamp() - jetzt < 3600:
                n.append(self.naechste_minute())
        return min(n)

    def klick(self):
        kalender_oeffnen()

    def malen(self, m):
        jetzt = self.jetzt()
        heute = jetzt.date()
        if self.daten() is None:
            return m.leer("calendar-days", _("Deine Termine"), _("Verbinde deinen Kalender, dann stehen sie hier."), _("Einrichten"),
                          kalender_oeffnen)
        g = self.groesse
        if g == "xl":
            return self.tage(m, heute, jetzt)
        x = 16
        m.text(x, 13, TAGE[heute.weekday()].upper(), 11, ROT, "fett", m.b - 32, eng=.4)
        m.text(x - 1, 24, heute.day, 30, None, "normal", ziffern=True)
        heutige = [t for t in self.am(heute) if t["ganztags"] or t["bis"] > jetzt]
        if g == "m":
            x, y, b, unten = 128, 14, m.b - 144, m.h - 12
            m.linie(112, 16, 112, m.h - 16)
            n = len(heutige)
            m.text(16, 66, _("Heute frei") if not n else _("1 Termin") if n == 1 else _("{n} Termine").format(n=n), 12, m.f.text2, breite=92)
            m.knopf("neu", 16, m.h - 44, 28, 28, lambda: kalender_oeffnen("--neu"), symbol="plus", symbolgroesse=15)
        else:
            y, b, unten = 66, m.b - 32, m.h - 12
        if g == "l":
            m.knopf("neu", m.b - 44, 16, 28, 28, lambda: kalender_oeffnen("--neu"), symbol="plus", symbolgroesse=15)
        zeilen = [("t", t) for t in heutige]
        if g != "s" or not heutige:
            for i in range(1, 60):
                tag = heute + timedelta(days=i)
                neu = [t for t in self.am(tag) if t["von"].date() == tag or (t["ganztags"] and i == 1)]
                if neu:
                    zeilen.append(("k", _("Morgen") if i == 1 else (TAGE[tag.weekday()] if i < 7 else "") + (", " if i < 7 else "") + datum_kurz(tag)))
                    zeilen += [("t", t) for t in neu]
                if len(zeilen) > 14:
                    break
        if not heutige and zeilen and g != "m":
            m.text(x, y, _("Heute frei"), 12, m.f.text2)
            y += 19
        if not zeilen:
            m.text(x, y, _("Nichts geplant"), 13, m.f.text2)
        hoch = 34 if g != "s" else 31
        gezeigt = 0
        for i, (art, t) in enumerate(zeilen):
            braucht = 18 + hoch if art == "k" else hoch - 4
            if y + braucht > unten:
                break
            if art == "k":
                m.text(x, y + 2, t, 11, m.f.text2, "halbfett", b)
                y += 20
            else:
                self.eintrag(m, x, y, b, t, jetzt, hoch)
                gezeigt += 1
                y += hoch + (4 if g == "l" else 1)
        rest = sum(1 for a, _t in zeilen if a == "t") - gezeigt
        if g == "s" and rest > 0 and heutige:
            m.text(m.b - 16, 38, "+%d" % rest, 12, m.f.text3, "mittel", ausrichtung="r")

    def eintrag(self, m, x, y, b, t, jetzt, h):
        laeuft = not t["ganztags"] and t["von"] <= jetzt < t["bis"]
        z = m.flaeche("e%s%s" % (t["id"], t["von"]), x, y - 2, b, h, lambda: kalender_oeffnen("--termin", t["id"]))
        if z or laeuft:
            m.kasten(x - 2, y - 2, b + 4, h, 7, mischen(t["farbe"], t["farbe"], 0)[:3] + (.16,) if laeuft else m.f.flaeche)
        m.kasten(x, y + 1, 3.5, h - 6, 1.75, t["farbe"])
        link = t["link"].startswith("https://") and not t["ganztags"] and -600 < (t["von"] - jetzt).total_seconds() < 900 or laeuft and t["link"]
        m.text(x + 10, y - .5, t["titel"], 12.5, None, "halbfett", b - 14 - (30 if link else 0))
        if t["ganztags"]:
            w = _("Geburtstag") if t["art"] == "geburtstage" else _("ganztägig")
        else:
            w = uhrzeit(t["von"].timetuple()) + (" – " + uhrzeit(t["bis"].timetuple()) if self.groesse != "s" else "")
            minuten = (t["von"] - jetzt).total_seconds() / 60
            if 0 < minuten <= 59:
                w = _("in {n} Min.").format(n=int(minuten + .99))
        if t["ort"] and self.groesse != "s":
            w += " · " + t["ort"]
        m.text(x + 10, y + 14.5, w, 11, m.f.text2, breite=b - 14, ziffern=True)
        if link:
            m.knopf("l" + t["id"], x + b - 28, y + 1, 26, 26, lambda: oeffnen(t["link"]), symbol="video", farbe=GRUEN, symbolgroesse=14)

    def tage(self, m, heute, jetzt):
        """fünf Tage nebeneinander"""
        n = 5
        b = (m.b - 24) / n
        for i in range(n):
            tag, x = heute + timedelta(days=i), 12 + i * b
            if i == 0:
                m.kasten(x + 2, 10, b - 4, m.h - 20, 14, m.f.flaeche)
            m.text(x + 12, 20, (_("Heute") if i == 0 else TAGE[tag.weekday()]).upper(), 10.5, ROT if i == 0 else m.f.text2, "fett", b - 20, eng=.3)
            m.text(x + 11, 33, tag.day, 26, None, "halbfett" if i == 0 else "normal", ziffern=True)
            z = m.flaeche("n%d" % i, x + b - 34, 36, 24, 24, lambda t=tag: kalender_oeffnen("--neu", t.isoformat()))
            m.symbol("plus", x + b - 29, 41, 14, m.f.text if z else m.f.text3, 2.4)
            y, liste = 74, self.am(tag)
            for k, t in enumerate(liste):
                if y + 40 > m.h - 16 and k < len(liste):
                    m.text(x + 12, y, _("+{n} weitere").format(n=len(liste) - k), 11, m.f.text2)
                    break
                z = m.flaeche("e%d%s" % (i, t["id"]), x + 8, y, b - 16, 42, lambda t=t: kalender_oeffnen("--termin", t["id"]))
                vorbei = not t["ganztags"] and t["bis"] < jetzt
                h = 42 if not t["ganztags"] else 26
                m.kasten(x + 8, y, b - 16, h, 7, mischen(t["farbe"], t["farbe"], 0)[:3] + (.28 if z else .10 if vorbei else .18,))
                m.kasten(x + 8, y + 5, 3, h - 10, 1.5, t["farbe"])
                m.text(x + 17, y + 5, t["titel"], 11.5, m.f.text2 if vorbei else None, "halbfett", b - 30)
                if not t["ganztags"]:
                    m.text(x + 17, y + 21, uhrzeit(t["von"].timetuple()), 11, m.f.text2, ziffern=True)
                y += h + 5
            if not liste:
                m.text(x + 12, y, _("frei"), 12, m.f.text3)


@dabei
class Heute(MitKalender):
    art, symbol, farbe, groessen = "heute", "calendar", ROT, "s"
    name = _("Heute")
    text = _("Das große Datum, wie auf dem Kalenderblatt in der Küche.")
    suche = "datum tag date abreisskalender"
    eigener_grund, hell = True, True

    def klick(self):
        kalender_oeffnen()

    def malen(self, m):
        t = self.jetzt().date()
        m.grund("#ffffff", "#f1f0ec")
        m.cr.rectangle(0, 0, m.b, 42)
        m.cr.set_source(m.verlauf(0, 0, 0, 42, "#ff5a4d", "#e23a30"))
        m.cr.fill()
        m.text(82, 21, MONATE[t.month - 1], 16, "#ffffff", "halbfett", ausrichtung="m", mitte_y=True)
        for x in (44, 120):
            m.kreis(x, 7, 3.2, (0, 0, 0, .28))
        m.text(82, 88, t.day, 74, "#1c1c1e", "halbfett", ausrichtung="m", mitte_y=True, eng=-2)
        m.text(82, 134, TAGE[t.weekday()], 13, "#e23a30" if t.weekday() == 6 else "#6b6b70", "mittel", ausrichtung="m")


@dabei
class Aufgaben(Widget):
    art, gruppe, symbol, farbe, groessen = "aufgaben", "tag", "list-checks", BLAU, "sml"
    name = _("Erinnerungen")
    text = _("Deine Liste zum Abhaken. Dieselbe wie in der Mitteilungszentrale oder aus deinem Kalender.")
    suche = "aufgaben todo reminders einkaufsliste liste tasks"
    optionen = (Option("titel", _("Name der Liste"), "text", ""),
                Option("woher", _("Liste"), "wahl", "eigene", auswahl=[("eigene", _("Mitteilungszentrale")), ("kalender", _("Kalender"))]),
                Option("farbe", _("Farbe"), "farbe", "blau"))
    tastatur = True

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.fertig, self.feld, self.rolle = {}, None, 0

    def anfang(self):
        self.q = self.quelle(Kalenderdaten if self.o("woher") == "kalender" else Erinnerungen)

    def liste(self):
        """[(Schlüssel, Text, Zusatz, Farbe)]"""
        f = dict(AUSWAHLFARBEN).get(self.o("farbe"), BLAU)
        if self.probe:
            return [(t, t, "", f) for t in self.quelle(Erinnerungen).daten]
        d = self.q.daten if getattr(self, "q", None) else None
        if self.o("woher") == "kalender":
            heute = date.today()
            offen = [a for a in (d or {}).get("aufgaben", ()) if not a["erledigt"] or a["id"] in self.fertig]
            offen.sort(key=lambda a: (a["faellig"] or date.max, a["titel"]))
            return [(a["id"], a["titel"], "" if not a["faellig"] else _("heute") if a["faellig"] == heute else datum_kurz(a["faellig"]), a["farbe"])
                    for a in offen]
        return [(t, t, "", f) for t in d or ()]

    def haken(self, k):
        if k in self.fertig:                                # noch einmal: doch nicht
            del self.fertig[k]
            if self.o("woher") == "kalender":
                starten("boskoop-kalender", "--erledigt", k)
        else:
            self.fertig[k] = time.time()
            if self.o("woher") == "kalender":
                starten("boskoop-kalender", "--erledigt", k)
            GLib.timeout_add(1600, self.weg, k)
        self.neu()

    def weg(self, k):
        if k in self.fertig and time.time() - self.fertig[k] > 1.4:
            if self.o("woher") != "kalender" and getattr(self, "q", None):
                self.q.weg(k)
            spaeter(lambda: (self.fertig.pop(k, None), self.neu()))
        return False

    def scrollen(self, dy):
        n = len(self.liste())
        alt = self.rolle
        self.rolle = max(0, min(max(0, n - 3), self.rolle + (1 if dy > 0 else -1)))
        self.neu()
        return alt != self.rolle

    def kinder(self):
        if self.groesse == "s" or self.o("woher") == "kalender":
            return []
        if self.feld is None:
            self.feld = Gtk.Entry(placeholder_text=_("Neue Erinnerung"), has_frame=False)
            self.feld.connect("activate", self.eingegeben)
        b, h = self.b, self.h
        return [(self.feld, 176 if self.groesse == "m" else 44, h - 42 if self.groesse == "l" else 122,
                 b - (192 if self.groesse == "m" else 60), 28)]

    def eingegeben(self, e):
        if e.get_text().strip():
            self.q.dazu(e.get_text())
            self.rolle = 0
        e.set_text("")

    def malen(self, m):
        liste, g = self.liste(), self.groesse
        f = dict(AUSWAHLFARBEN).get(self.o("farbe"), BLAU)
        titel = self.o("titel") or _("Erinnerungen")
        offen = sum(1 for z in liste if z[0] not in self.fertig)
        if g == "m":
            m.marke("list-checks", 16, 16, 30, f)
            m.text(16, 82, offen, 30, None, "fett", ziffern=True)
            m.text(16, 120, titel, 13, f, "halbfett", 128)
            x, y, b, unten = 156, 14, m.b - 172, 118 if self.o("woher") != "kalender" else 152
        else:
            m.text(16, 13, titel, 14 if g == "s" else 19, f, "fett", m.b - 62)
            m.text(m.b - 16, 11 if g == "s" else 12, offen, 18 if g == "s" else 22, None, "fett", ausrichtung="r", ziffern=True)
            x, y, b, unten = 14, 40 if g == "s" else 50, m.b - 28, m.h - (6 if g == "s" else 50)
        h = 27 if g == "s" else 30 if g == "l" else 26
        rolle = min(self.rolle, max(0, len(liste) - int((unten - y) / h)))
        for k, text, zusatz, farbe in liste[rolle:]:
            if y + h - 6 > unten:
                break
            fertig = k in self.fertig
            z = m.flaeche("h" + k, x - 4, y, b + 8, h, lambda k=k: self.haken(k))
            r = 7.5
            cx, cy = x + r + 1, y + h / 2 - 1
            if fertig:
                m.kreis(cx, cy, r, farbe)
                m.symbol("check", cx - 5, cy - 5, 10, "#ffffff", 3.4)
            else:
                m.cr.set_line_width(1.5)
                m.cr.new_sub_path()
                m.cr.arc(cx, cy, r, 0, 6.2832)
                m.farbe(farbe if z else m.f.text3)
                m.cr.stroke()
            zb = m.text(x + b, cy, zusatz, 10.5, m.f.text2, ausrichtung="r", mitte_y=True)[0] + 8 if zusatz and g != "s" else 0
            tb, _th = m.text(x + 24, cy, text, 12.5 if g != "l" else 13.5, m.f.text3 if fertig else None, breite=b - 24 - zb, mitte_y=True)
            if fertig:
                m.linie(x + 24, cy, x + 24 + min(tb, m.messen(text, 12.5 if g != "l" else 13.5)[0]), cy, m.f.text3, 1.2)
            y += h
        if not liste:
            m.symbol("circle-check", (x + b / 2 if g == "m" else m.b / 2) - 14, (y + unten) / 2 - 24, 28, m.f.text3, 1.6)
            m.text(x + b / 2, (y + unten) / 2 + 10, _("Alles erledigt"), 12.5, m.f.text2, ausrichtung="m")
        if g != "s" and self.o("woher") != "kalender":
            xx, yy = (156, 124) if g == "m" else (14, m.h - 40)
            m.symbol("plus", xx + 1, yy + 4, 14, f, 2.8)
            if self.probe or self.feld is None:
                m.text(xx + 24, yy + 4, _("Neue Erinnerung"), 12.5, m.f.text3)


def spaeter(fn):
    GLib.timeout_add(400, lambda: (fn(), False)[1])
