"""Monat: Wochen als Zeilen, endlos rollbar; Balken über mehrere Tage, „+3 weitere“ und Ziehen auf andere Tage."""
import datetime as dt

from .anordnen import minuten, zeilen
from .flaeche import Flaeche, Treffer, an_uhr, geschoben, neuer_geist
from .malen import balken, masse, text, zeilenhoehe
from .text import DEUTSCH, MON, MONATE, TAGE, TG, _

SIEBEN = dt.timedelta(days=7)


class Monat(Flaeche):
    """pos: Nummer der obersten Woche (Kommazahl beim Rollen), reihen: wie viele Wochen zu sehen sind"""

    kantenzeiger = "ew-resize"

    def __init__(self, h):
        super().__init__(h)
        self.pos, self.reihen = 0.0, 6.0
        self.anker = dt.date.today()
        self.kopf = 30
        self._liste = {}
        self.setzen(self.anker, False)

    @property
    def spalten(self):
        return 7 if self.h.einst["wochenende"] else 5

    # ---------------------------------------------------------------- Wochen
    def _versatz(self):
        return self.h.einst["wochenbeginn"] % 7 if self.spalten == 7 else 0

    def woche(self, tag):
        return (tag.toordinal() - 1 - self._versatz()) // 7

    def montag(self, w):
        """erster Tag der Woche w"""
        return dt.date.fromordinal(max(1, int(w) * 7 + 1 + self._versatz()))

    def _lage(self, tag):
        erster = tag.replace(day=1)
        letzter = (erster + dt.timedelta(days=31)).replace(day=1) - dt.timedelta(days=1)
        if self.spalten == 5:               # beginnt der Monat am Wochenende, fängt die Ansicht am Montag danach an
            if erster.weekday() > 4:
                erster += dt.timedelta(days=7 - erster.weekday())
        a, b = self.woche(erster), self.woche(letzter)
        return a, b - a + 1

    @property
    def tag(self):
        return self.anker

    def setzen(self, tag, animiert=True):
        self.anker = tag
        a, n = self._lage(tag)
        if abs(a - self.pos) > 12 and animiert:
            self.pos = a - (6 if a > self.pos else -6)
        if not animiert or not self.get_mapped():
            if self._lauf:
                self._lauf.halt()
            self.pos, self.reihen = float(a), float(n)
            self.queue_draw()
            return
        p0, r0 = self.pos, self.reihen

        def lage(k):
            self.pos, self.reihen = p0 + (a - p0) * k, r0 + (n - r0) * k
            self.queue_draw()
        self.lauf(0.0, 1.0, lage, 280)

    def blaettern(self, r):
        m = self.anker.year * 12 + self.anker.month - 1 + r
        j, mo = m // 12, m % 12 + 1
        letzter = (dt.date(j, mo, 28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
        self.setzen(dt.date(j, mo, min(self.anker.day, letzter.day)))
        self.h.titel_neu()

    def mitte(self):
        """der Monat, der gerade am meisten zu sehen ist"""
        return self.montag(round(self.pos) + int(self.reihen) // 2 - (1 if self.reihen < 5 else 0)) + dt.timedelta(days=3)

    def titel(self):
        t = self.anker
        return "%s %d" % (MONATE[t.month - 1], t.year)

    def erster(self):
        return self.anker.replace(day=1)

    def neu_laden(self):
        self._liste = {}
        self.queue_draw()

    def hin(self, t):
        pass

    def oben(self):
        return self.kopf

    # ---------------------------------------------------------------- Zeichnen
    def _woche_holen(self, w):
        if w not in self._liste:
            if len(self._liste) > 30:
                self._liste.clear()
            a = self.montag(w)
            self._liste[w] = zeilen(self.h.eintraege(a, a + SIEBEN), a, self.spalten)
        return self._liste[w]

    def _malen(self, cr):
        th, e = self.h.thema, self.h.einst
        b, h = self.get_allocated_width(), self.get_allocated_height()
        kwb = 34 if e["kw"] else 0
        self.kwb = kwb
        n = self.spalten
        self.sb = sb = (b - kwb) / n
        self.rh = rh = (h - self.kopf) / self.reihen
        g = e["groesse"]
        self.treffer = []
        heute, fokus = self.heute(), (self.anker.year, self.anker.month)
        cr.set_source_rgb(*th.basis)
        cr.paint()
        cr.save()
        cr.rectangle(0, self.kopf, b, h - self.kopf)
        cr.clip()
        w0, w1 = int(self.pos // 1), int(-(-(self.pos + self.reihen) // 1))
        fz, fh = th.font(1.02 * g, 500), th.font(1.02 * g, 700)
        zahl_h = 27
        zh = zeilenhoehe(self, th.font(0.88 * g, 600)) + 3
        zug = self.zug
        geist = zug["geist"] if zug else self.entwurf
        for w in range(w0, w1):
            y = self.kopf + (w - self.pos) * rh
            a = self.montag(w)
            for i in range(n):
                tag, x = a + dt.timedelta(days=i), kwb + i * sb
                we = tag.weekday() not in e["arbeitstage"]
                if we:
                    cr.set_source_rgb(*th.neben)
                    cr.rectangle(x, y, sb, rh)
                    cr.fill()
            cr.set_line_width(1)
            cr.set_source_rgb(*th.linie)
            for i in range(1 if not kwb else 0, n):
                xx = round(kwb + i * sb) + 0.5
                cr.move_to(xx, y)
                cr.line_to(xx, y + rh)
            cr.move_to(0, round(y) + 0.5)
            cr.line_to(b, round(y) + 0.5)
            cr.stroke()
            if kwb:
                f = th.font(0.74)
                text(cr, th, str((a + dt.timedelta(days=(3 - a.weekday()) % 7)).isocalendar()[1]), kwb / 2, y + 8, f, th.leise, mitte=True)
            for i in range(n):
                tag, x = a + dt.timedelta(days=i), kwb + i * sb
                da = (tag.year, tag.month) == fokus
                fest = self.h.feiertag(tag)
                s = str(tag.day)
                rx = x + sb - 8
                if tag == heute:
                    zb, zzh = masse(self, s, fh)
                    r = max(11.5, zb / 2 + 5)
                    cr.set_source_rgb(*th.jetzt)
                    cr.arc(rx - r + 3, y + 14, r, 0, 6.3)
                    cr.fill()
                    text(cr, th, s, rx - r + 3, y + 14 - zzh / 2, fh, (1, 1, 1), mitte=True)
                else:
                    if tag.day == 1:
                        mo = MON[tag.month - 1]
                        if not DEUTSCH:
                            s = "%s %s" % (s, mo) if sb > 60 else s
                        else:
                            s = "%s. %s%s" % (s, mo, "" if mo == MONATE[tag.month - 1] else ".") if sb > 60 else s + "."
                    farbe = th.jetzt if fest else th.text if not tag.weekday() > 4 else th.leise
                    text(cr, th, s, rx, y + 14 - zeilenhoehe(self, fz) / 2, fz if tag.day > 1 else fh, farbe if da else
                         (*farbe, 0.42), rechts=True)
                self.treffer.append(Treffer(x + sb - 34, y, 34, zahl_h, tag, "tag"))
            platz = int((rh - zahl_h - 2) // zh)
            plan = self._woche_holen(w)
            if geist is not None:
                plan = self._mit_geist(plan, geist, a, zug)
            hoch = [0] * n
            for t, s0, s1, z in plan:
                for i in range(s0, s1 + 1):
                    hoch[i] = max(hoch[i], z + 1)
            versteckt = [0] * n
            zu_viel = [hoch[i] > platz for i in range(n)]
            # Die Vorschau eines neuen oder gezogenen Termins ist immer zu sehen; darunter bleibt Platz für „+3 weitere“.
            g0, g1, gz = next(((s0, s1, z) for t, s0, s1, z in plan if t is geist), (n, -1, 0))
            if any(zu_viel[g0:g1 + 1]):
                gz = min(gz, max(0, platz - 2))
            for t, s0, s1, z in plan:
                ist_geist = t is geist
                if ist_geist:
                    z = gz
                elif z >= platz - (1 if any(zu_viel[s0:s1 + 1]) else 0) or (z == gz and s0 <= g1 and s1 >= g0):
                    for i in range(s0, s1 + 1):
                        versteckt[i] += 1
                    continue
                links = t.erster_tag >= a + dt.timedelta(days=s0)
                rechts = t.letzter_tag <= a + dt.timedelta(days=s1)
                x = kwb + s0 * sb + (3 if links else -5)
                x1 = kwb + (s1 + 1) * sb - (4 if rechts else -5)
                yy = y + zahl_h + z * zh
                balken(cr, th, e, t if not ist_geist else t.kopie(titel=t.titel or _("Neuer Termin")), self.h.farbe(t), x, yy, x1 - x, zh - 2,
                       links=links, rechts=rechts, gewaehlt=ist_geist or (t.id in self.h.auswahl and not zug), zeit=True,
                       blass=bool(zug and zug["t"] and t.id == zug["t"].id and not zug["kopie"] and not ist_geist))
                self.treffer.append(Treffer(x, yy, x1 - x, zh - 1, t, "entwurf" if ist_geist else "termin", links, rechts))
            f = th.font(0.80 * g, 600)
            for i in range(n):
                if versteckt[i] and platz > 0 and not (g0 <= i <= g1 and gz >= platz - 1):
                    yy = y + zahl_h + (platz - 1) * zh
                    text(cr, th, _("+%d weitere") % versteckt[i] if sb > 90 else "+%d" % versteckt[i], kwb + i * sb + 13, yy + 1, f, th.leise,
                         sb - 18)
                    self.treffer.append(Treffer(kwb + i * sb, yy, sb, zh, a + dt.timedelta(days=i), "mehr"))
        cr.restore()
        # ---- Wochentage
        cr.set_source_rgb(*th.basis)
        cr.rectangle(0, 0, b, self.kopf)
        cr.fill()
        f = th.font(0.92)
        a = self.montag(w0)
        for i in range(n):
            wt = (a + dt.timedelta(days=i)).weekday()
            text(cr, th, TAGE[wt] if sb > 120 else TG[wt], kwb + (i + 1) * sb - 10, self.kopf / 2 - zeilenhoehe(self, f) / 2, f, th.leise,
                 rechts=True)
        cr.set_source_rgb(*th.linie)
        cr.rectangle(0, self.kopf - 1, b, 1)
        cr.fill()
        return False

    def _mit_geist(self, plan, g, a, zug):
        b = a + dt.timedelta(days=self.spalten - 1)
        if g.erster_tag > b or g.letzter_tag < a:
            return plan
        s0, s1 = max(0, (g.erster_tag - a).days), min(self.spalten - 1, (g.letzter_tag - a).days)
        if not g.als_balken:
            s1 = s0
        weg = zug["t"].id if zug and zug["t"] else None
        belegt = {z for t, x, y, z in plan if x <= s1 and y >= s0 and t.id != weg}
        z = next(z for z in range(999) if z not in belegt)
        return plan + [(g, s0, s1, z)]

    # ---------------------------------------------------------------- Maus
    def _tag_bei(self, x, y):
        if not hasattr(self, "rh"):
            return self.anker
        i = max(0, min(self.spalten - 1, int((x - self.kwb) // self.sb)))
        w = int((self.pos + (max(y, self.kopf) - self.kopf) / self.rh) // 1)
        return self.montag(w) + dt.timedelta(days=i)

    def zeit_bei(self, x, y):
        return self._tag_bei(x, y)

    def doppelt(self, x, y):
        self.h.neu_bei(self._tag_bei(x, y), None, self, None)

    def _kante(self, tr, x, y):
        if not tr or tr.art != "termin" or not tr.t.ganztags or tr.t.art != "termin" or tr.b < 30 or not self.h.schreibbar(tr.t):
            return None
        return "a" if tr.links and x < tr.x + 6 else "e" if tr.rechts and x > tr.x + tr.b - 6 else None

    def ziehen(self, x, y, ev):
        z, tag = self.zug, self._tag_bei(x, y)
        t, start = z["t"], z["start"]
        if z["art"] == "neu":
            a, b = sorted((start, tag))
            z["geist"] = neuer_geist(self.h, a, b + dt.timedelta(days=1), True)
        elif z["art"] == "bewegen":
            d = tag - start
            if t.ganztags:
                z["geist"] = geschoben(t, t.beginn + d, True)
            else:
                z["geist"] = geschoben(t, an_uhr(t.beginn.date() + d, minuten(t.beginn, t.beginn.date())), False)
        elif z["art"] == "anfang":
            z["geist"] = t.kopie(beginn=min(tag, t.ende - dt.timedelta(days=1)))
        else:
            z["geist"] = t.kopie(ende=max(tag, t.beginn) + dt.timedelta(days=1))

    def besonders(self, art, wert, tr, ev):
        if art == "tag":
            self.h.zeigen(wert, "tag")
        elif art == "mehr":
            self.h.tag_liste(wert, self, tr)

    # ---------------------------------------------------------------- Rollen
    def rollen(self, dx, dy, rad):
        if self._lauf:
            self._lauf.halt()
        if dx:
            if rad:
                self.blaettern(1 if dx > 0 else -1)
            else:
                self._quer = getattr(self, "_quer", 0) + dx
                if abs(self._quer) > 3 and not getattr(self, "_quer_da", False):
                    self._quer_da = True
                    self.blaettern(1 if self._quer > 0 else -1)
            return
        self.pos += dy * (1 if rad else (self.get_allocated_height() ** (2 / 3)) / self.rh)
        self._monat_folgt()
        self.queue_draw()

    def _monat_folgt(self):
        m = self.mitte()
        if (m.year, m.month) != (self.anker.year, self.anker.month):
            self.anker = m.replace(day=1)
            self.h.titel_neu()

    def ausrollen(self, achse):
        self._quer, self._quer_da = 0, False
        if achse == "x":
            return
        ziel = float(round(self.pos))

        def setzen(p):
            self.pos = p
            self.queue_draw()
        self.lauf(self.pos, ziel, setzen, 180)

    def zoomen(self, faktor, y=None):
        self.h.einst["groesse"] = max(0.8, min(1.6, round(self.h.einst["groesse"] + (0.05 if faktor > 1 else -0.05), 2)))
        self.h.alles_neu()

    def kneifen(self, faktor, y=None):
        if self._griff is None:
            self._griff = self.h.einst["groesse"]
        ziel = max(0.8, min(1.6, round(self._griff * faktor * 20) / 20))
        if ziel != self.h.einst["groesse"]:
            self.h.einst["groesse"] = ziel
            self.h.alles_neu()

    def gekniffen(self):
        self._griff = None
