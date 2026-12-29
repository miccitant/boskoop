"""Wiederholungen: RRULE lesen, schreiben und in Worten sagen. Ohne GTK."""
import datetime

from .text import C_, _, DEUTSCH, MONATE, TAGE, anz

KUERZEL = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
EINHEIT = {"DAILY": 0, "WEEKLY": 1, "MONTHLY": 2, "YEARLY": 3}
BEKANNT = {"FREQ", "INTERVAL", "BYDAY", "BYMONTHDAY", "BYMONTH", "COUNT", "UNTIL", "WKST"}


class Regel:
    """Eine Wiederholung. tage: [(n, wochentag)], n = 0 heißt jede Woche, 2 der zweite, -1 der letzte im Monat."""

    def __init__(self, freq="WEEKLY", abstand=1, tage=(), monatstage=(), monate=(), anzahl=None, bis=None):
        self.freq, self.abstand = freq, max(1, int(abstand))
        self.tage, self.monatstage, self.monate = list(tage), list(monatstage), list(monate)
        self.anzahl, self.bis = anzahl, bis         # bis: date oder datetime (UTC)
        self.rest = []                              # was diese Oberfläche nicht kennt, bleibt erhalten

    @classmethod
    def lesen(cls, text):
        r = cls()
        for teil in (text or "").strip().split(";"):
            k, _x, w = teil.partition("=")
            k = k.upper()
            if k == "FREQ":
                r.freq = w.upper()
            elif k == "INTERVAL":
                r.abstand = max(1, int(w))
            elif k == "COUNT":
                r.anzahl = int(w)
            elif k == "UNTIL":
                r.bis = _zeit(w)
            elif k == "BYDAY":
                r.tage = [(int(t[:-2] or 0), KUERZEL.index(t[-2:].upper())) for t in w.split(",") if t[-2:].upper() in KUERZEL]
            elif k == "BYMONTHDAY":
                r.monatstage = [int(x) for x in w.split(",")]
            elif k == "BYMONTH":
                r.monate = [int(x) for x in w.split(",") if x.isdigit()]
            elif k and k != "WKST":
                r.rest.append(teil)
        # "der zweite Dienstag" kommt je nach Programm als BYDAY=2TU oder BYDAY=TU;BYSETPOS=2
        if len(r.rest) == 1 and r.rest[0].upper().startswith("BYSETPOS=") and len(r.tage) == 1 and r.tage[0][0] == 0 \
                and r.freq in ("MONTHLY", "YEARLY"):
            try:
                r.tage = [(int(r.rest[0][9:]), r.tage[0][1])]
                r.rest = []
            except ValueError:
                pass
        return r

    def schreiben(self):
        t = ["FREQ=" + self.freq]
        if self.abstand > 1:
            t.append("INTERVAL=%d" % self.abstand)
        if self.tage:
            t.append("BYDAY=" + ",".join("%s%s" % (n or "", KUERZEL[w]) for n, w in self.tage))
        if self.monatstage:
            t.append("BYMONTHDAY=" + ",".join(map(str, self.monatstage)))
        if self.monate:
            t.append("BYMONTH=" + ",".join(map(str, self.monate)))
        t += self.rest
        if self.anzahl:
            t.append("COUNT=%d" % self.anzahl)
        elif self.bis:
            t.append("UNTIL=" + (self.bis.strftime("%Y%m%dT%H%M%SZ") if isinstance(self.bis, datetime.datetime)
                                 else self.bis.strftime("%Y%m%d")))
        return ";".join(t)

    def kopie(self):
        return Regel.lesen(self.schreiben())

    def __eq__(self, a):
        return isinstance(a, Regel) and self.schreiben() == a.schreiben()

    def einfach(self):
        """Kann der Editor sie ohne Verlust zeigen?"""
        return self.freq in EINHEIT and not self.rest and not (self.freq == "DAILY" and (self.tage or self.monatstage or self.monate))

    def verschieben(self, alt, neu):
        """Der Termin rückt von Tag alt auf Tag neu: Wochentag und Monatstag gehen mit, wenn sie eindeutig sind."""
        if alt == neu:
            return
        d = (neu - alt).days
        if self.freq == "WEEKLY" and self.tage:
            self.tage = sorted({(n, (w + d) % 7) for n, w in self.tage}, key=lambda x: x[1])
        elif self.freq in ("MONTHLY", "YEARLY"):
            if len(self.monatstage) == 1 and self.monatstage[0] == alt.day:
                self.monatstage = [neu.day]
            if len(self.tage) == 1 and self.tage[0][0]:
                self.tage = [(wievielter(neu, self.tage[0][0] < 0), neu.weekday())]
            if len(self.monate) == 1 and self.monate[0] == alt.month:
                self.monate = [neu.month]

    # ------------------------------------------------------------------ Worte
    def worte(self, beginn=None):
        n = self.abstand
        s = {"DAILY": _("Alle %d Tage") % n if n > 1 else _("Jeden Tag"),
             "WEEKLY": _("Alle %d Wochen") % n if n > 1 else _("Jede Woche"),
             "MONTHLY": _("Alle %d Monate") % n if n > 1 else _("Jeden Monat"),
             "YEARLY": _("Alle %d Jahre") % n if n > 1 else _("Jedes Jahr")}.get(self.freq, _("Nach eigener Regel"))
        if self.rest or self.freq not in EINHEIT:
            return s if self.freq not in EINHEIT else s + " " + _("(eigene Regel)")
        w = [t for _n, t in self.tage]
        if self.freq == "WEEKLY" and self.tage:
            if sorted(w) == [0, 1, 2, 3, 4]:
                s = _("Jeden Werktag") if n == 1 else s + " " + _("an Werktagen")
            elif len(w) == 1 and n == 1:
                s = (_("Jeden %s")) % TAGE[w[0]]
            else:
                s += " " + C_("Wochentag", "am") + " " + und([TAGE[x] for x in sorted(w)])
        elif self.freq in ("MONTHLY", "YEARLY") and self.tage and self.tage[0][0]:
            s += " " + und([C_("der wievielte", "am") + " " + ordnung(a) + " " + TAGE[b] for a, b in self.tage])
            if self.freq == "YEARLY" and self.monate:
                s += " " + _("im") + " " + und([MONATE[m - 1] for m in self.monate])
        elif self.freq == "MONTHLY" and self.monatstage:
            s += " " + C_("der wievielte", "am") + " " + und([_("letzten Tag") if t == -1 else zaehlwort(t) for t in self.monatstage])
        elif self.freq == "YEARLY" and self.monate and len(self.monate) > 1:
            s += " " + _("im") + " " + und([MONATE[m - 1] for m in self.monate])
        if self.anzahl:
            s += ", " + anz(self.anzahl, "%d Mal", "%d Mal")
        elif self.bis:
            b = self.bis
            if isinstance(b, datetime.datetime):
                b = b.replace(tzinfo=datetime.timezone.utc).astimezone().date()
            s += ", " + _("bis %s") % (("%d. %s %d" if DEUTSCH else "%d %s %d") % (b.day, MONATE[b.month - 1], b.year))
        return s


def _zeit(w):
    w = w.strip()
    if len(w) == 8:
        return datetime.datetime.strptime(w, "%Y%m%d").date()
    return datetime.datetime.strptime(w.rstrip("Z"), "%Y%m%dT%H%M%S")


def und(liste):
    liste = list(liste)
    return liste[0] if len(liste) == 1 else ", ".join(liste[:-1]) + " " + _("und") + " " + liste[-1]


def ordnung(n):
    return {1: _("ersten"), 2: _("zweiten"), 3: _("dritten"), 4: _("vierten"), 5: _("fünften"), -1: _("letzten"),
            -2: _("vorletzten")}.get(n) or zaehlwort(n)


def zaehlwort(n):
    """15. oder 15th"""
    if DEUTSCH:
        return "%d." % n
    return "%d%s" % (n, "th" if 10 < abs(n) % 100 < 14 else {1: "st", 2: "nd", 3: "rd"}.get(abs(n) % 10, "th"))


def wievielter(tag, vom_ende=False):
    """Der wievielte Dienstag im Monat ist dieser Tag? vom_ende: -1 für den letzten"""
    if vom_ende:
        naechster = (tag.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
        return -(((naechster - tag).days - 1) // 7 + 1)
    return (tag.day - 1) // 7 + 1


def vorschlaege(tag):
    """Die häufigen Wiederholungen für einen Termin an diesem Tag"""
    return [(None, _("Nie")),
            (Regel("DAILY"), _("Jeden Tag")),
            (Regel("WEEKLY", tage=[(0, i) for i in range(5)]), _("Jeden Werktag")),
            (Regel("WEEKLY"), _("Jede Woche")),
            (Regel("WEEKLY", 2), _("Alle 2 Wochen")),
            (Regel("MONTHLY"), _("Jeden Monat")),
            (Regel("MONTHLY", tage=[(wievielter(tag), tag.weekday())]),
             _("Jeden %(n)s %(tag)s im Monat") % {"n": ordnung(wievielter(tag)), "tag": TAGE[tag.weekday()]}),
            (Regel("YEARLY"), _("Jedes Jahr"))]
