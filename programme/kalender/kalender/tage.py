"""Tag, Woche und mehrere Tage: ein Zeitraster mit ganztägigem Bereich oben. Rollt senkrecht durch den Tag und
waagrecht weich durch die Wochen."""
import datetime as dt

from gi.repository import GLib

from . import malen
from .anordnen import minuten, spalten, zeilen
from .flaeche import Flaeche, Treffer, an_uhr, geschoben, nach, neuer_geist
from .ical import ortszone
from .malen import balken, block, masse, rund, text, zeilenhoehe
from .text import MONATE, TAGE, TG, ZWOELF, _, uhr

GANZ_MAX = 3        # so viele ganztägige Zeilen, der Rest auf Klick


class Tage(Flaeche):
    """n Spalten; die Lage pos ist die Nummer der linken Spalte und darf beim Rollen zwischen zwei Tagen stehen"""

    def __init__(self, h, art):
        super().__init__(h)
        self.art = art                      # tag, woche oder tage
        self.rolle = None                   # Pixel, um die das Raster nach oben gerollt ist
        self.auf = False                    # alle ganztägigen Zeilen zeigen
        self.ganz_h = 0.0
        self.kopf = 40
        self.pos = 0.0
        self.basis = 0                      # Seite, von der das waagrechte Rollen ausging
        self._gleiten = False
        self._liste = self._tag = None
        self._rand_uhr = self._blatt_uhr = 0
        self.anker = dt.date.today()
        self.setzen(self.anker, False)

    # ================================================================ Spalten und Tage
    @property
    def ohne_we(self):
        return self.art != "tag" and not self.h.einst["wochenende"]

    @property
    def n(self):
        return 1 if self.art == "tag" else (5 if self.ohne_we else 7) if self.art == "woche" else max(2, int(self.h.einst["tage_anzahl"]))

    def nummer(self, tag):
        o = tag.toordinal() - 1             # 0 = ein Montag
        return o // 7 * 5 + min(o % 7, 4) if self.ohne_we else o

    def tag_von(self, i):
        o = i // 5 * 7 + i % 5 if self.ohne_we else i
        return dt.date.fromordinal(max(1, min(o + 1, 3652058)))

    def _seite(self, tag):
        """Nummer der linken Spalte, wenn dieser Tag zu sehen sein soll"""
        if self.art != "woche":
            return self.nummer(tag)
        zurueck = (tag.weekday() - self.h.einst["wochenbeginn"]) % 7
        erster = tag - dt.timedelta(days=zurueck)
        if self.ohne_we and erster.weekday() > 4:
            erster += dt.timedelta(days=7 - erster.weekday())
        return self.nummer(erster)

    def erster(self):
        return self.tag_von(round(self.pos))

    def tage(self):
        p = round(self.pos)
        return [self.tag_von(p + i) for i in range(self.n)]

    @property
    def tag(self):
        return self.anker

    def setzen(self, tag, animiert=True):
        self.anker = tag
        ziel = self._seite(tag)
        if self.art == "tage" and round(self.pos) <= ziel < round(self.pos) + self.n and self.get_mapped():
            ziel = round(self.pos)          # schon zu sehen
        self.auf = False
        self._zu(ziel, animiert)

    def _zu(self, ziel, animiert=True):
        self.basis = ziel
        ferne = ziel - self.pos
        if animiert and abs(ferne) > self.n * 1.5:      # weit weg: nur das letzte Stück gleiten
            self.pos = ziel - self.n * (1 if ferne > 0 else -1)
        if not animiert or not self.get_mapped():
            if self._lauf:
                self._lauf.halt()
            self.pos = float(ziel)
            self.queue_draw()
            return
        self.lauf(self.pos, float(ziel), self._pos_setzen, 260)

    def _pos_setzen(self, p):
        self.pos = p
        self.queue_draw()

    def blaettern(self, r):
        if self.art == "woche":
            self.anker += dt.timedelta(days=7 * r)
            self._zu(self.basis + r * self.n)
        else:
            self._zu(self.basis + r * self.n)
            self.anker = self.tag_von(self.basis)
        self.h.titel_neu()

    def titel(self):
        ts = self.tage()
        if self.art == "tag":
            return "%s %s" % (MONATE[ts[0].month - 1], ts[0].year)
        a, b = ts[0], ts[-1]
        if (a.year, a.month) == (b.year, b.month):
            return "%s %d" % (MONATE[a.month - 1], a.year)
        if a.year == b.year:
            return "%s – %s %d" % (MONATE[a.month - 1], MONATE[b.month - 1], a.year)
        return "%s %d – %s %d" % (MONATE[a.month - 1], a.year, MONATE[b.month - 1], b.year)

    # ================================================================ Maße
    @property
    def stunde(self):
        return self._hoehe or self.h.einst["stunde"]

    def oben(self):
        """Oberkante des Rasters"""
        return self.kopf + int(self.ganz_h) + 1

    def rand(self):
        th = self.h.thema
        f = th.font(0.78)
        b = max(masse(self, "12 AM" if ZWOELF[0] else "00:00", f)[0], 30) + 14
        return b * (1 + len(self.h.einst["zonen"]))

    def _begrenzt(self, r):
        return max(0, min(r, max(0, 24 * self.stunde + 8 - (self.get_allocated_height() - self.oben()))))

    def _rolle_erstmals(self):
        platz = self.get_allocated_height() - self.oben()
        jetzt = dt.datetime.now(ortszone())
        if self.h.einst["start"] == "jetzt" and dt.date.today() in self.tage():
            m = jetzt.hour * 60 + jetzt.minute
            self.rolle = self._begrenzt(m / 60 * self.stunde - platz * 0.35)
        else:
            self.rolle = self._begrenzt((self.h.einst["arbeit_von"] - 0.5) * self.stunde)

    def y_von(self, min_):
        return self.oben() + min_ / 60 * self.stunde - self.rolle

    def neu_laden(self):
        self._liste = self._tag = None
        self.queue_draw()

    def hin(self, t):
        """so rollen, dass dieser Termin zu sehen ist"""
        if t.als_balken or self.rolle is None:
            return
        y = minuten(t.beginn, t.erster_tag) / 60 * self.stunde
        platz = self.get_allocated_height() - self.oben()
        if not self.rolle + 20 <= y <= self.rolle + platz - 80:
            self.lauf(self.rolle, self._begrenzt(y - platz * 0.3), self._rolle_setzen)

    def _rolle_setzen(self, r):
        self.rolle = r
        self.queue_draw()

    # ================================================================ Zeichnen
    def _holen(self, p0, p1):
        von, bis = self.tag_von(p0), self.tag_von(p1) + dt.timedelta(days=1)
        if self._liste is None or self._liste[:2] != (von, bis):
            alle = self.h.eintraege(von, bis)
            self._liste = (von, bis, [t for t in alle if t.als_balken], [t for t in alle if not t.als_balken])
            self._tag = {}
        return self._liste

    def _spalten_am(self, tag):
        if tag not in self._tag:
            ts = [t for t in self._liste[3] if t.erster_tag <= tag <= t.letzter_tag]
            self._tag[tag] = spalten(ts, tag, self.stunde, zeilenhoehe(self, self.h.thema.font(0.8 * self.h.einst["groesse"], 600)) + 2)
        return self._tag[tag]

    def _malen(self, cr):
        th, e = self.h.thema, self.h.einst
        b, h = self.get_allocated_width(), self.get_allocated_height()
        rand, n = self.rand(), self.n
        sb = (b - rand) / n
        self.sb = sb
        p0, p1 = int(self.pos // 1), int(-(-(self.pos + n) // 1)) - 1
        _v, _b, ganze, _z = self._holen(p0, p1)
        heute = self.heute()
        jetzt = dt.datetime.now(ortszone())
        self.treffer = []
        g = e["groesse"]
        # ---- Höhe des ganztägigen Bereichs
        zh = zeilenhoehe(self, th.font(0.88 * g, 600)) + 5
        self._zh = zh
        plan = self._ganz_plan(ganze, p0, p1)
        hoch = max((z for _t, _a, _b2, z in plan), default=-1) + 1
        extra = self.zug["geist"] if self.zug else self.entwurf
        if extra is not None and extra.als_balken and not self.zug:
            hoch = max(hoch, self._geist_zeile(plan, extra, p0, p1) + 1)
        sicht = hoch if self.auf or hoch <= GANZ_MAX else GANZ_MAX
        soll = max(1 if self.zug else 0, sicht) * zh + 5 + (0 if self.auf or hoch <= GANZ_MAX else zh * 0.85)
        soll = min(soll if hoch or self.zug else 6, h * 0.45)
        if not self._gleiten:
            if self.rolle is None or not self.get_mapped() or self.ganz_h == 0:
                self.ganz_h = soll
            elif abs(soll - self.ganz_h) > 0.6:
                self._gleiten = True
                malen.Lauf(self, self.ganz_h, soll, self._ganz_setzen, 160, self._ganz_fertig)
        if self.rolle is None and h > 50:
            self._rolle_erstmals()
        self.rolle = self._begrenzt(self.rolle or 0)
        oben = self.oben()
        # ---- Grund
        cr.set_source_rgb(*th.basis)
        cr.paint()
        cr.save()
        cr.rectangle(rand, oben, b - rand, h - oben)
        cr.clip()
        for i in range(p0, p1 + 1):
            x, tag = rand + (i - self.pos) * sb, self.tag_von(i)
            frei = tag.weekday() not in e["arbeitstage"]
            cr.set_source_rgb(*th.neben)
            if frei and n > 1:
                cr.rectangle(x, oben, sb, h - oben)
            else:
                cr.rectangle(x, oben, sb, self.y_von(e["arbeit_von"] * 60) - oben)
                cr.rectangle(x, self.y_von(e["arbeit_bis"] * 60), sb, h)
            cr.fill()
        cr.set_line_width(1)
        cr.set_source_rgb(*th.linie)
        erste, letzte = int(self.rolle // self.stunde), int((self.rolle + h - oben) // self.stunde) + 1
        for s in range(max(1, erste), min(24, letzte) + 1):
            y = round(self.y_von(s * 60)) + 0.5
            cr.move_to(rand, y)
            cr.line_to(b, y)
        cr.stroke()
        if self.stunde >= 78:
            cr.set_source_rgb(*th.linie_schwach)
            for s in range(erste, min(23, letzte) + 1):
                y = round(self.y_von(s * 60 + 30)) + 0.5
                cr.move_to(rand, y)
                cr.line_to(b, y)
            cr.stroke()
        cr.set_source_rgb(*th.linie)
        for i in range(p0, p1 + 1):
            x = round(rand + (i - self.pos) * sb) + 0.5
            if x > rand + 1:
                cr.move_to(x, oben)
                cr.line_to(x, h)
        cr.stroke()
        # ---- Termine
        zug = self.zug
        versteckt = zug["t"].id if zug and zug["t"] else None
        for i in range(p0, p1 + 1):
            tag, x = self.tag_von(i), rand + (i - self.pos) * sb
            for t, a, e_, s, anz_, breite in self._spalten_am(tag):
                y0, y1 = self.y_von(a), self.y_von(e_)
                if y1 < oben or y0 > h:
                    continue
                platz = sb - 5
                x0 = x + 2 + platz * s / anz_
                bb = platz * breite / anz_ - (2 if s + breite < anz_ else 0)
                farbe = self.h.farbe(t)
                if t.reise and t.erster_tag == tag:
                    self._reise(cr, t, x0, y0, bb, farbe)
                block(cr, th, e, t, farbe, x0, y0 + 1, bb, y1 - y0 - 2, gewaehlt=t.id in self.h.auswahl and not versteckt,
                      blass=t.id == versteckt and not zug["kopie"])
                self.treffer.append(Treffer(x0, y0, bb, y1 - y0, t))
        # ---- jetzt
        if any(self.tag_von(i) == heute for i in range(p0, p1 + 1)):
            y = self.y_von(jetzt.hour * 60 + jetzt.minute)
            x = rand + (self.nummer(heute) - self.pos) * sb
            cr.set_source_rgba(*th.jetzt, 0.35)
            cr.set_line_width(1)
            cr.move_to(rand, round(y) + 0.5)
            cr.line_to(b, round(y) + 0.5)
            cr.stroke()
            cr.set_source_rgb(*th.jetzt)
            cr.rectangle(x, round(y) - 0.5, sb, 2)
            cr.fill()
            if n > 1:
                cr.arc(x + 1, round(y) + 0.5, 4, 0, 6.3)
                cr.fill()
        if extra is not None and not extra.als_balken:
            self._geist_malen(cr, extra, rand, sb, p0, p1)
        cr.restore()
        self._uhrzeiten(cr, rand, oben, h, jetzt, heute, p0, p1)
        self._kopf_malen(cr, plan, hoch, rand, sb, b, p0, p1, heute)
        # ---- Rollbalken, nur beim Rollen
        if self._achse == "y":
            ges = 24 * self.stunde
            sicht_h = h - oben
            if ges > sicht_h:
                l_ = max(30, sicht_h * sicht_h / ges)
                rund(cr, b - 8, oben + 3 + (sicht_h - l_ - 6) * self.rolle / (ges - sicht_h + 8), 5, l_, 2.5)
                cr.set_source_rgba(*th.text, 0.35)
                cr.fill()
        return False

    def _ganz_setzen(self, w):
        alt = self.ganz_h
        self.ganz_h = w
        if self.rolle is not None:
            self.rolle = max(0, self.rolle + int(w) - int(alt))
        self.queue_draw()

    def _ganz_fertig(self):
        self._gleiten = False
        self.queue_draw()

    def _reise(self, cr, t, x, y, b, farbe):
        h = t.reise / 60 * self.stunde
        c = malen.rgb(farbe)
        rund(cr, x, y - h, b, h + 4, 5)
        cr.set_source_rgba(*c, 0.10)
        cr.fill()
        malen.schraffur(cr, x, y - h, b, h, (*c, 0.22), 6, 1.4)
        if h > 14:
            th = self.h.thema
            text(cr, th, _("%d Min. Anfahrt") % t.reise, x + 7, y - h + 1, th.font(0.76), th.leise, b - 10)

    def _uhrzeiten(self, cr, rand, oben, h, jetzt, heute, p0, p1):
        th = self.h.thema
        cr.set_source_rgb(*th.basis)
        cr.rectangle(0, oben, rand, h - oben)
        cr.fill()
        cr.save()
        cr.rectangle(0, oben - 1, rand, h - oben + 1)
        cr.clip()
        f = th.font(0.78)
        fh = zeilenhoehe(self, f)
        zonen = self._zonen()
        sb = rand / (len(zonen) + 1)
        yj = self.y_von(jetzt.hour * 60 + jetzt.minute)
        ist_da = any(self.tag_von(i) == heute for i in range(p0, p1 + 1))
        erster = self.tag_von(round(self.pos))
        for s in range(max(0, int(self.rolle // self.stunde)), 25):
            y = self.y_von(s * 60)
            if y > h + 10 or s == 24:
                break
            if s == 0 and not zonen:
                continue
            if ist_da and abs(y - yj) < fh * 0.8:
                pass
            else:
                text(cr, th, uhr(dt.time(s), ZWOELF[0]), rand - 8, y - fh / 2, f, th.leise, rechts=True)
            for k, z in enumerate(zonen):
                w = an_uhr(erster, s * 60).astimezone(z)
                text(cr, th, uhr(w, ZWOELF[0]), sb * (k + 1) - 4, y - fh / 2, f, (*th.leise, 0.75), rechts=True)
        if ist_da and yj > oben - fh:
            t = "%d:%02d" % ((jetzt.hour % 12 or 12) if ZWOELF[0] else jetzt.hour, jetzt.minute)
            text(cr, th, t, rand - 8, yj - fh / 2, th.font(0.78, 700), th.jetzt, rechts=True)
        cr.restore()

    def _zonen(self):
        from .ical import zone
        return [z for z in (zone(n) for n in self.h.einst["zonen"]) if z]

    # ---------------------------------------------------------------- Kopf und ganztägige
    def _ganz_plan(self, ganze, p0, p1):
        """[(Termin, erste Spalte, letzte Spalte, Zeile)], Spalten als Nummern"""
        von, tage = self.tag_von(p0), (self.tag_von(p1) - self.tag_von(p0)).days + 1
        aus = []
        zug = self.zug
        weg = zug["t"].id if zug and zug["t"] and not zug["kopie"] and zug["t"].als_balken else None
        for t, a, b, z in zeilen([t for t in ganze if t.id != weg], von, tage):
            if self.ohne_we:
                ta, tb = von + dt.timedelta(days=a), von + dt.timedelta(days=b)
                if ta.weekday() > 4 and (tb - ta).days < 7 - ta.weekday():
                    continue                    # nur am Wochenende
                a_, b_ = self.nummer(ta) + (ta.weekday() > 4), self.nummer(tb)
            else:
                a_, b_ = p0 + a, p0 + b
            aus.append((t, a_, b_, z))
        return aus

    def _geist_zeile(self, plan, g, p0, p1):
        a, b = max(p0, self.nummer(g.erster_tag)), min(p1, self.nummer(g.letzter_tag))
        belegt = {z for _t, x, y, z in plan if x <= b and y >= a}
        return next(z for z in range(99) if z not in belegt)

    def _kopf_malen(self, cr, plan, hoch, rand, sb, b, p0, p1, heute):
        th, e, n = self.h.thema, self.h.einst, self.n
        oben = self.oben()
        cr.set_source_rgb(*th.basis)
        cr.rectangle(0, 0, b, oben)
        cr.fill()
        cr.save()
        cr.rectangle(rand, 0, b - rand, oben)
        cr.clip()
        fz, fw = th.font(1.18, 500), th.font(1.0)
        for i in range(p0, p1 + 1):
            tag, x = self.tag_von(i), rand + (i - self.pos) * sb
            ist, fest = tag == heute, self.h.feiertag(tag)
            wt = TAGE[tag.weekday()] if sb > 150 else TG[tag.weekday()]
            zahl = str(tag.day)
            wb, wh = masse(self, wt, fw)
            zb, zhoehe = masse(self, zahl, fz)
            ges = wb + 7 + max(zb, 14)
            x0 = x + 12 if n == 1 else x + (sb - ges) / 2
            y = self.kopf / 2
            grau = th.leise if not (tag.weekday() in (5, 6) or fest) else malen.mischen(th.leise, th.basis, 0.12)
            text(cr, th, wt, x0, y - wh / 2, fw, th.jetzt if ist else grau)
            if ist:
                r = 13.5
                cx = x0 + wb + 7 + max(zb, 14) / 2 + 2
                cr.set_source_rgb(*th.jetzt)
                cr.arc(cx, y, r, 0, 6.3)
                cr.fill()
                text(cr, th, zahl, cx, y - zhoehe / 2, th.font(1.18, 600), (1, 1, 1), mitte=True)
            else:
                text(cr, th, zahl, x0 + wb + 7, y - zhoehe / 2, fz, malen.rgb(malen.hexa(th.jetzt)) if fest else
                     th.leise if tag.weekday() in (5, 6) else th.text)
            self.treffer.append(Treffer(x, 0, sb, self.kopf, tag, "tag"))
        # ganztägige
        y0 = self.kopf + 2
        zug = self.zug
        zeilen_ = GANZ_MAX if hoch > GANZ_MAX and not self.auf else 99
        mehr = {}
        for t, a, b_, z in plan:
            if z >= zeilen_:
                for i in range(a, b_ + 1):
                    mehr[i] = mehr.get(i, 0) + 1
                continue
            links, rechts = self.nummer(t.erster_tag) >= a, self.nummer(t.letzter_tag) <= b_
            x = rand + (a - self.pos) * sb + (2 if links else -4)
            x1 = rand + (b_ + 1 - self.pos) * sb - (3 if rechts else -4)
            y = y0 + z * self._zh
            # der Titel bleibt beim Rollen im Bild
            if x < rand and x1 > rand + 60:
                x, links = max(x, rand - 5), links and x > rand - 5
            balken(cr, th, e, t, self.h.farbe(t), x, y, x1 - x, self._zh - 2, links=links, rechts=rechts,
                   gewaehlt=t.id in self.h.auswahl and not zug, blass=bool(zug and zug["t"] and zug["t"].id == t.id))
            self.treffer.append(Treffer(x, y, x1 - x, self._zh - 1, t, links=links, rechts=rechts))
        for i, k in mehr.items():
            x = rand + (i - self.pos) * sb
            f = th.font(0.8, 600)
            text(cr, th, _("+%d weitere") % k if sb > 70 else "+%d" % k, x + 7, y0 + GANZ_MAX * self._zh, f, th.leise, sb - 8)
            self.treffer.append(Treffer(x, y0 + GANZ_MAX * self._zh, sb, self._zh, None, "mehr"))
        g = zug["geist"] if zug else self.entwurf
        if g is not None and g.als_balken:
            a, b_ = self.nummer(g.erster_tag), self.nummer(g.letzter_tag)
            z = min(self._geist_zeile(plan, g, p0, p1), zeilen_)
            x, x1 = rand + (a - self.pos) * sb + 2, rand + (b_ + 1 - self.pos) * sb - 3
            balken(cr, th, e, g.kopie(titel=g.titel or _("Neuer Termin")), self.h.farbe(g), x, y0 + z * self._zh, x1 - x, self._zh - 2,
                   gewaehlt=True)
            self.treffer.append(Treffer(x, y0 + z * self._zh, x1 - x, self._zh - 1, g, "entwurf"))
        cr.restore()
        if hoch and self.ganz_h > self._zh:
            f = th.font(0.72)
            if hoch > GANZ_MAX:
                self._pfeil(cr, rand / 2 + 6, y0 + self._zh / 2, self.auf)
                self.treffer.append(Treffer(0, self.kopf, rand, self.ganz_h, None, "mehr"))
        if self.art != "tag" and e["kw"]:
            kw = self.tag_von(round(self.pos) + min(3, n - 1)).isocalendar()[1]
            f = th.font(0.76)
            text(cr, th, _("KW %d") % kw, rand - 8, self.kopf / 2 - zeilenhoehe(self, f) / 2, f, th.leise, rechts=True)
        cr.set_source_rgb(*th.linie)
        cr.rectangle(0, oben - 1, b, 1)
        cr.fill()

    def _pfeil(self, cr, x, y, auf):
        cr.set_source_rgb(*self.h.thema.leise)
        cr.set_line_width(1.6)
        d = -2.5 if auf else 2.5
        cr.move_to(x - 4, y - d / 2)
        cr.line_to(x, y + d / 2 + d * 0.3)
        cr.line_to(x + 4, y - d / 2)
        cr.stroke()

    # ================================================================ Ziehen
    def zeit_bei(self, x, y, raster=None):
        i = int((x - self.rand()) // self.sb + 0) if hasattr(self, "sb") else 0
        i = max(0, min(self.n - 1, i))
        tag = self.tag_von(round(self.pos) + i)
        if y < self.oben():
            return tag
        raster = raster or self.h.einst["raster"]
        m = (y - self.oben() + self.rolle) / self.stunde * 60
        return an_uhr(tag, max(0, min(1440 - raster, m // raster * raster)))

    def _minute(self, y):
        return (y - self.oben() + self.rolle) / self.stunde * 60

    def _kante(self, tr, x, y):
        if not tr or tr.art != "termin" or tr.t.art != "termin" or not self.h.schreibbar(tr.t):
            return None
        if tr.t.als_balken:
            if tr.t.ganztags and tr.b > 24:
                self.kantenzeiger = "ew-resize"
                return "a" if tr.links and x < tr.x + 6 else "e" if tr.rechts and x > tr.x + tr.b - 6 else None
            return None
        self.kantenzeiger = "ns-resize"
        rand_ = 6 if tr.h > 26 else 3
        return "e" if y > tr.y + tr.h - rand_ else "a" if y < tr.y + rand_ and tr.h > 20 else None

    def ziehen(self, x, y, ev):
        z, raster = self.zug, self.h.einst["raster"]
        i = max(0, min(self.n - 1, int((x - self.rand()) // self.sb)))
        tag = self.tag_von(round(self.pos) + i)
        t = z["t"]
        if z["art"] == "neu":
            if not isinstance(z["start"], dt.datetime):
                a, b = sorted((z["start"], tag))
                z["geist"] = neuer_geist(self.h, a, b + dt.timedelta(days=1), True)
            else:
                m0 = minuten(z["start"], z["start"].date())
                m1 = self._minute(y)
                if m1 >= m0:
                    a, b = m0, max(m0 + raster, round(m1 / raster) * raster)
                else:
                    a, b = max(0, min(m0, round(m1 / raster) * raster)), m0 + raster
                d = z["start"].date()
                z["geist"] = neuer_geist(self.h, an_uhr(d, a), an_uhr(d, min(1440, b)), False)
        elif z["art"] == "bewegen":
            if t.art == "termin" and t.als_balken and not t.ganztags:       # mehrtägig mit Uhrzeit: nur um Tage
                d = (tag - (z["start"].date() if isinstance(z["start"], dt.datetime) else z["start"])).days
                z["geist"] = t.kopie(beginn=an_uhr(t.beginn.date() + dt.timedelta(days=d), minuten(t.beginn, t.beginn.date())),
                                     ende=an_uhr(t.ende.date() + dt.timedelta(days=d), minuten(t.ende, t.ende.date())))
            elif y < self.oben():
                z["geist"] = geschoben(t, tag - (dt.timedelta(days=(z["start"] - t.beginn).days) if t.ganztags and not isinstance(
                    z["start"], dt.datetime) else dt.timedelta(0)), True)
            else:
                m = self._minute(y - (z["dy"] if not t.ganztags else 10))
                m = round(m / raster) * raster
                z["geist"] = geschoben(t, an_uhr(tag, max(0, min(1440 - raster, m))), False)
        elif t.ganztags:
            if z["art"] == "anfang":
                z["geist"] = t.kopie(beginn=min(tag, t.ende - dt.timedelta(days=1)))
            else:
                z["geist"] = t.kopie(ende=max(tag, t.beginn) + dt.timedelta(days=1))
        else:
            m = round(self._minute(y) / raster) * raster
            if z["art"] == "anfang":
                w = an_uhr(t.beginn.date(), max(0, m))
                z["geist"] = t.kopie(beginn=min(w, nach(t.ende, -raster)))
            else:
                w = an_uhr(z["tr_tag"] if "tr_tag" in z else t.letzter_tag, min(1440, m))
                z["geist"] = t.kopie(ende=max(w, nach(t.beginn, raster)))
        self._am_rand(x, y)

    def _am_rand(self, x, y):
        """Nahe am Rand rollt das Raster mit; seitlich blättert es nach kurzem Warten weiter"""
        nah = (y < self.oben() + 24 and y > self.oben() - 6) or y > self.get_allocated_height() - 24
        if nah and not self._rand_uhr:
            self._rand_uhr = GLib.timeout_add(16, self._rand_rollen)
        seite = -1 if x < self.rand() + 8 else 1 if x > self.get_allocated_width() - 8 else 0
        if seite and self.zug["art"] == "bewegen" and not self._blatt_uhr:
            self._blatt_uhr = GLib.timeout_add(700, self._rand_blaettern, seite)
        elif not seite and self._blatt_uhr:
            GLib.source_remove(self._blatt_uhr)
            self._blatt_uhr = 0

    def _rand_rollen(self):
        if not self.zug:
            self._rand_uhr = 0
            return False
        y, u = self.zug["y"], self.get_allocated_height() - 24
        o = self.oben() + 24
        d = -(o - y) / 3 if o - 30 < y < o else (y - u) / 3 if y > u else 0
        if not d:
            self._rand_uhr = 0
            return False
        self.rolle = self._begrenzt(self.rolle + max(-12, min(12, d)))
        self.ziehen(self.zug["x"], y, None)
        self.queue_draw()
        return True

    def _rand_blaettern(self, seite):
        self._blatt_uhr = 0
        if self.zug:
            self.blaettern(seite)
        return False

    def ziehen_ende(self):
        for u in ("_rand_uhr", "_blatt_uhr"):
            if getattr(self, u):
                GLib.source_remove(getattr(self, u))
                setattr(self, u, 0)

    def _geist_malen(self, cr, g, rand, sb, p0, p1):
        th, e = self.h.thema, self.h.einst
        for i in range(p0, p1 + 1):
            tag = self.tag_von(i)
            if not g.erster_tag <= tag <= g.letzter_tag:
                continue
            x = rand + (i - self.pos) * sb
            a, b = max(0, minuten(g.beginn, tag)), min(1440, max(minuten(g.ende, tag), minuten(g.beginn, tag) + 20))
            y0, y1 = self.y_von(a), self.y_von(b)
            for k in range(3):                  # weicher Schatten
                rund(cr, x + 1 - k, y0 + 1 - k + 2, sb - 5 + 2 * k, y1 - y0 - 2 + 2 * k, 6 + k)
                cr.set_source_rgba(0, 0, 0, 0.07)
                cr.fill()
            block(cr, th, e, g.kopie(titel=g.titel or _("Neuer Termin")), self.h.farbe(g), x + 1, y0 + 1, sb - 5, y1 - y0 - 2, gewaehlt=True,
                  zeit=uhr(g.beginn) + "–" + uhr(g.ende))
            self.treffer.append(Treffer(x + 1, y0 + 1, sb - 5, y1 - y0 - 2, g, "entwurf"))

    # ================================================================ Klicks, Rollen, Zoom
    def besonders(self, art, wert, tr, ev):
        if art == "tag":
            if self.art != "tag":
                self.h.zeigen(wert, "tag")
        elif art == "mehr":
            self.auf = not self.auf
            self.queue_draw()

    def rollen(self, dx, dy, rad):
        if dy:
            if self._lauf:
                self._lauf.halt()
            self.rolle = self._begrenzt(self.rolle + dy * (self.get_allocated_height() ** (2 / 3)))
            self.queue_draw()
        elif dx:
            if rad:
                self.blaettern(1 if dx > 0 else -1)
                return
            if self._lauf:
                self._lauf.halt()
            neu = self.pos + dx * (self.get_allocated_width() ** (2 / 3)) / self.sb
            if self.art != "tage":              # höchstens eine Seite je Wisch
                neu = max(self.basis - self.n, min(self.basis + self.n, neu))
            self.pos = neu
            self.queue_draw()

    def ausrollen(self, achse):
        if achse == "x" and self.pos != self.basis:
            d = self.pos - self.basis
            if self.art == "tage":
                ziel = round(self.pos)
                ziel += (d > 0) - (d < 0) if ziel == self.basis and abs(d) > 0.2 else 0
            else:
                ziel = self.basis + (self.n if d > self.n * 0.15 else -self.n if d < -self.n * 0.15 else 0)
            if ziel != self.basis:
                self.anker = self.tag_von(ziel) if self.art != "woche" else self.anker + dt.timedelta(days=7 if d > 0 else -7)
            self._zu(ziel)
            self.h.titel_neu()
        self.queue_draw()

    def zoomen(self, faktor, y=None):
        alt = self.stunde
        neu = max(24, min(200, round(alt * faktor) or alt))
        if neu == alt:
            neu = max(24, min(200, alt + (1 if faktor > 1 else -1)))
        y = self.oben() + 60 if y is None or y < self.oben() else y
        m = self._minute(y)
        self.h.einst["stunde"] = neu
        self._einrasten(m, y)

    def _einrasten(self, m, y):
        """Minute m bleibt genau unter y stehen"""
        self._tag = {}
        self.rolle = self._begrenzt(m / 60 * self.stunde - (y - self.oben()))
        self.queue_draw()

    def kneifen(self, faktor, y=None):
        if self._griff is None:
            y = self.oben() + 60 if y is None or y < self.oben() else y
            if self._lauf:
                self._lauf.halt()
            self._griff = (self.stunde, self._minute(y), y)
        alt, m, y = self._griff
        self._hoehe = max(24, min(200, alt * faktor))       # gesichert wird erst am Ende
        self._einrasten(m, y)

    def gekniffen(self):
        if self._griff:
            _alt, m, y = self._griff
            neu, self._griff, self._hoehe = round(self._hoehe), None, None
            self.h.einst["stunde"] = neu
            self._einrasten(m, y)
