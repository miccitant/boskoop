"""Schnelleingabe: „Mittagessen mit Anna Fr 12-13:30 im Café Central“ wird ein Termin. Deutsch und Englisch, ohne GTK.

verstehen(text) -> Fund mit Titel, Zeit, Ort, Wiederholung, Erinnerung und den erkannten Stellen (zum Einfärben)."""
import datetime as dt
import re

from .ical import mitternacht, ortszone
from .regel import Regel

W = {"montag": 0, "dienstag": 1, "mittwoch": 2, "donnerstag": 3, "freitag": 4, "samstag": 5, "sonnabend": 5, "sonntag": 6,
     "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}
W_KURZ = {"mo": 0, "di": 1, "mi": 2, "do": 3, "fr": 4, "sa": 5, "so": 6, "mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
M = {}
for _i, _n in enumerate(("januar jänner jan january", "februar feber feb february", "märz mär mrz maerz march mar", "april apr",
                         "mai may", "juni jun june", "juli jul july", "august aug", "september sep sept", "oktober okt october oct",
                         "november nov", "dezember dez december dec"), 1):
    for _x in _n.split():
        M[_x] = _i
ZAHL = {"ein": 1, "eine": 1, "einer": 1, "einem": 1, "einen": 1, "a": 1, "an": 1, "one": 1, "zwei": 2, "two": 2, "drei": 3, "three": 3,
        "vier": 4, "four": 4, "fünf": 5, "five": 5, "sechs": 6, "six": 6, "sieben": 7, "seven": 7, "acht": 8, "eight": 8, "neun": 9,
        "nine": 9, "zehn": 10, "ten": 10, "elf": 11, "eleven": 11, "zwölf": 12, "twelve": 12, "halben": 0.5, "halbe": 0.5, "half": 0.5}
TZ = {"früh": 8, "morgens": 8, "vormittag": 10, "vormittags": 10, "mittag": 12, "mittags": 12, "nachmittag": 15, "nachmittags": 15,
      "abend": 19, "abends": 19, "nacht": 22, "nachts": 22, "morning": 9, "noon": 12, "afternoon": 15, "evening": 19, "tonight": 20,
      "night": 21, "midnight": 0, "mitternacht": 0}
WT = "|".join(sorted(W, key=len, reverse=True))
WK = "|".join(sorted(W_KURZ, key=len, reverse=True))
MN = "|".join(sorted(M, key=len, reverse=True))
ZW = r"\d+(?:[.,]\d+)?|" + "|".join(sorted(ZAHL, key=len, reverse=True))
A, E_ = r"(?<![\w.:/@#-])", r"(?![\w:@/-])"
UHR = r"(?P<%sh>[01]?\d|2[0-4])(?:[:.](?P<%sm>[0-5]\d))?\s*(?P<%sx>uhr|h\b|am\b|pm\b|a\.m\.|p\.m\.)?(?:\s*(?P<%sn>[0-5]\d)(?=\s|$))?"


class Fund:
    def __init__(self):
        self.titel = self.ort = self.kalender = ""
        self.tag = self.bis_tag = self.von = self.bis = self.regel = self.dauer = self.wecker = None
        self.stellen = []           # [(von, bis, Art)] im eingegebenen Text

    @property
    def ganztags(self):
        return self.von is None

    def zeiten(self, vorgabe=None, dauer=60, jetzt=None):
        """(beginn, ende, ganztags); vorgabe: Tag, wenn keiner genannt ist"""
        jetzt = jetzt or dt.datetime.now(ortszone())
        tag = self.tag or vorgabe
        if self.von is None:
            tag = tag or jetzt.date()
            return tag, (self.bis_tag or tag) + dt.timedelta(days=1), True
        h, m = self.von
        if tag is None:
            tag = jetzt.date()
            if (h, m) < (jetzt.hour, jetzt.minute):
                tag += dt.timedelta(days=1)
        b = mitternacht(tag).replace(hour=h % 24, minute=m) + dt.timedelta(days=h // 24)
        if self.bis is not None:
            e = mitternacht(self.bis_tag or tag).replace(hour=self.bis[0] % 24, minute=self.bis[1]) + dt.timedelta(days=self.bis[0] // 24)
            if e <= b:
                e += dt.timedelta(days=1)
        else:
            e = b + dt.timedelta(minutes=self.dauer or dauer)
        return b, e, False


def _zahl(t):
    t = t.lower()
    return ZAHL[t] if t in ZAHL else float(t.replace(",", "."))


def verstehen(text, heute=None):
    heute = heute or dt.date.today()
    f = Fund()
    rest = [text]           # Text, in dem Erkanntes durch gleich viele \0 ersetzt ist: so bleiben die Stellen gültig

    def nimm(muster, art, tun, *, alle=False):
        while True:
            m = re.search(muster, rest[0], re.I | re.X)
            if not m or tun(m) is False:
                return False
            a, b = m.span()
            while b > a and rest[0][b - 1].isspace():
                b -= 1
            f.stellen.append((a, b, art))
            rest[0] = rest[0][:a] + "\0" * (b - a) + rest[0][b:]
            if not alle:
                return True

    def tag_setzen(d, bis=None):
        if d is None or f.tag is not None:
            return False
        f.tag, f.bis_tag = d, bis
        return None

    def datum(t, m, j=None):
        try:
            j = int(j) if j else None
            if j is not None and j < 100:
                j += 2000
            d = dt.date(j or heute.year, int(m), int(t))
        except ValueError:
            return None
        # ohne Jahr ist der nächste gemeint, nicht der vergangene
        return d if j or d >= heute else d.replace(year=d.year + 1) if (d.month, d.day) != (2, 29) else None

    # ---- Kalender (#Arbeit) und Erinnerung
    def kal(m):
        f.kalender = m.group(1)
    nimm(r"(?:(?<=\s)|^)[#](\w[\w-]*)", "kalender", kal)

    def wecker(m):
        n, e = _zahl(m.group("n")), m.group("e").lower()
        f.wecker = int(n * (1 if e.startswith("m") else 60 if e.startswith(("st", "h")) else 1440))
    nimm(A + r"(?:(?:mit\s+)?(?:erinnerung|erinnere\s+mich|alarm|remind\s+me|alert|reminder)\s+)(?P<n>%s)\s*(?P<e>min\w*|std|stunden?|h|hours?|tage?n?|days?)(?:\s+(?:vorher|davor|before|early|earlier))?" % ZW + E_,
         "wecker", wecker)

    # ---- Wiederholung
    def jeden(m):
        if f.regel:
            return False
        n = 1
        if m.group("n"):
            n = 2 if m.group("n").lower() in ("zweite", "zweiten", "zweiter", "zweites", "other", "2.", "second") else int(_zahl(m.group("n")))
        w = m.group("w").lower()
        lang = [W.get(x.lower(), W_KURZ.get(x.lower())) for x in re.split(r"\s*(?:,|und|and|&|\+)\s*", w)]
        if all(x is not None for x in lang):
            f.regel = Regel("WEEKLY", n, tage=[(0, x) for x in sorted(set(lang))])
            f._start = min((x - heute.weekday()) % 7 for x in lang)
        elif w.startswith(("werktag", "weekday", "wochentag")):
            f.regel = Regel("WEEKLY", tage=[(0, i) for i in range(5)])
            f._start = 0 if heute.weekday() < 5 else 7 - heute.weekday()
        else:
            f.regel = Regel("DAILY" if w.startswith(("tag", "day")) else "WEEKLY" if w.startswith(("woche", "week")) else
                            "MONTHLY" if w.startswith("mon") else "YEARLY", n)
        return None
    liste = r"(?:%s|%s)(?:\s*(?:,|und|and|&|\+)\s*(?:%s|%s))*" % (WT, WK, WT, WK)

    def monatlich(m):
        n = {"erst": 1, "zwei": 2, "drit": 3, "vier": 4, "letz": -1, "firs": 1, "seco": 2, "thir": 3, "four": 4, "last": -1}[m.group("n").lower()[:4]]
        w = m.group("w").lower()
        w = W.get(w, W_KURZ.get(w))
        f.regel = Regel("MONTHLY", tage=[(n, w)])
        j, mo = heute.year, heute.month
        for _k in range(3):
            tage = [d for d in (dt.date(j, mo, 1) + dt.timedelta(days=i) for i in range(31)) if d.month == mo and d.weekday() == w]
            d = tage[n - 1 if n > 0 else -1]
            if d >= heute:
                f._start = (d - heute).days
                break
            j, mo = (j, mo + 1) if mo < 12 else (j + 1, 1)
    nimm(A + r"(?:jeden|jeder|every|each)\s+(?P<n>ersten|zweiten|dritten|vierten|letzten|first|second|third|fourth|last)\s+(?P<w>%s|%s)\s+(?:im\s+monat|des\s+monats|of\s+(?:the|each)\s+month|in\s+the\s+month)" % (WT, WK) + E_,
         "regel", monatlich)
    nimm(A + r"(?:jeden|jede|jeder|jedes|every|each|alle|immer)\s+(?:(?P<n>%s|zweiten?r?s?|other|second|2\.)\s+)?(?P<w>%s|werktags?|wochentag|weekday|tage?n?|days?|wochen?|weeks?|monate?|months?|jahre?|years?)" % (ZW, liste) + E_,
         "regel", jeden)

    def adverb(m):
        w = m.group(1).lower()
        if f.regel:
            return False
        if w.endswith("s") and w[:-1] in W:
            f.regel = Regel("WEEKLY", tage=[(0, W[w[:-1]])])
            f._start = (W[w[:-1]] - heute.weekday()) % 7
        elif w in ("werktags", "weekdays"):
            f.regel = Regel("WEEKLY", tage=[(0, i) for i in range(5)])
            f._start = 0 if heute.weekday() < 5 else 7 - heute.weekday()
        else:
            f.regel = Regel({"t": "DAILY", "d": "DAILY", "w": "WEEKLY", "m": "MONTHLY", "j": "YEARLY", "y": "YEARLY", "a": "YEARLY"}[w[0]])
        return None

    def mehrere(m):         # „Mo und Mi 17:00“
        if f.regel or any(x in W_KURZ and x not in W and not x[0].isupper() for x in re.split(r"\W+(?:und|and)?\W*", m.group(1)) if x):
            return False
        lang = [W.get(x.lower(), W_KURZ.get(x.lower())) for x in re.split(r"\s*(?:,|und|and|&|\+)\s*", m.group(1))]
        if len(set(lang)) < 2:
            return False
        f.regel = Regel("WEEKLY", tage=[(0, x) for x in sorted(set(lang))])
        f._start = min((x - heute.weekday()) % 7 for x in lang)
        return None
    nimm(A + r"((?:%s|%s)(?:\s*(?:,|und|and|&|\+)\s*(?:%s|%s))+)" % (WT, WK, WT, WK) + E_, "regel", mehrere)
    nimm(A + r"((?:%s)s|werktags|weekdays|täglich|daily|wöchentlich|weekly|monatlich|monthly|jährlich|yearly|annually)" % WT + E_, "regel", adverb)

    def regel_bis(m):
        if not f.regel:
            return False
        d = datum(m.group("t"), M[m.group("mn").lower()] if m.group("mn") else m.group("m"), m.group("j"))
        if d is None:
            return False
        f.regel.bis = d
        return None
    nimm(A + r"(?:bis|until|till)\s+(?:zum\s+)?(?P<t>\d{1,2})\.?\s*(?:(?P<m>\d{1,2})\.|(?P<mn>%s))\s*(?P<j>\d{4}|\d{2})?" % MN + E_, "regel", regel_bis)

    def mal(m):
        if not f.regel:
            return False
        f.regel.anzahl = int(m.group(1))
        return None
    nimm(A + r"(\d{1,3})\s*(?:x|mal|times)" + E_, "regel", mal)

    # ---- Datum
    J = r"(?:\s*(?P<j>\d{4}))?"
    nimm(A + r"(?:am\s+|von\s+|vom\s+|on\s+)?(?P<j>\d{4})-(?P<m>\d\d)-(?P<t>\d\d)" + E_, "tag",
         lambda m: tag_setzen(datum(m.group("t"), m.group("m"), m.group("j"))))

    def spanne(m):
        g = m.groupdict()
        m2 = M[g["n2"].lower()] if g.get("n2") else g["m2"]
        m1 = (M[g["n1"].lower()] if g.get("n1") else g.get("m1")) or m2
        for j in ([int(g["j"])] if g["j"] else [heute.year - 1, heute.year, heute.year + 1]):
            try:
                a, b = dt.date(j, int(m1), int(g["t1"])), dt.date(j, int(m2), int(g["t2"]))
                if b < a:                       # über Silvester
                    b = b.replace(year=j + 1)
            except ValueError:
                return False
            if b >= heute:                      # ein laufender Urlaub zählt noch
                break
        return tag_setzen(a, b)
    nimm(A + r"(?:vom?\s+|von\s+|from\s+)?(?P<t1>\d{1,2})\.\s*(?:(?P<m1>\d{1,2})\.|(?P<n1>%s)\.?)?\s*(?:-|–|bis|to|until)\s*(?:zum\s+)?(?P<t2>\d{1,2})\.\s*(?:(?P<m2>\d{1,2})\.?|(?P<n2>%s)\.?)" % (MN, MN) + J + E_,
         "tag", spanne)
    nimm(A + r"(?:am\s+|den\s+|on\s+)?(?P<t>\d{1,2})\.\s?(?P<m>\d{1,2})\.(?P<j>\d{4}|\d{2}(?!\s*[:.]\d|\s*uhr))?(?![\d])", "tag",
         lambda m: tag_setzen(datum(m.group("t"), m.group("m"), m.group("j"))))
    nimm(A + r"(?:am\s+|den\s+|on\s+(?:the\s+)?)?(?P<t>\d{1,2})(?:\.|st|nd|rd|th)?\s*(?:of\s+)?(?P<m>%s)\.?" % MN + J + E_, "tag",
         lambda m: tag_setzen(datum(m.group("t"), M[m.group("m").lower()], m.group("j"))))
    nimm(A + r"(?:on\s+)?(?P<m>%s)\.?\s+(?P<t>\d{1,2})(?:st|nd|rd|th)?(?:,?\s*(?P<j>\d{4}))?(?!\s*(?:uhr|h\b|:|am\b|pm\b))" % MN + E_, "tag",
         lambda m: tag_setzen(datum(m.group("t"), M[m.group("m").lower()], m.group("j"))))

    def wort(m):
        w = m.group(1).lower()
        n = {"vorgestern": -2, "gestern": -1, "yesterday": -1, "heute": 0, "today": 0, "tonight": 0, "morgen": 1, "tomorrow": 1,
             "übermorgen": 2}[w]
        if tag_setzen(heute + dt.timedelta(days=n)) is False:
            return False
        if w == "tonight" and f.von is None:
            f._tageszeit = 20
        return None
    nimm(A + r"(übermorgen|vorgestern|gestern|yesterday|heute|today|tonight|morgen(?!s)|tomorrow)" + E_, "tag", wort)

    def in_(m):
        n, e = _zahl(m.group("n")), m.group("e").lower()
        if e.startswith(("min", "st", "h")):
            jetzt = dt.datetime.now(ortszone())
            z = jetzt + dt.timedelta(minutes=n * (1 if e.startswith("min") else 60))
            f.von = (z.hour, z.minute)
            return tag_setzen(z.date())
        if e.startswith(("tag", "day")):
            return tag_setzen(heute + dt.timedelta(days=int(n)))
        if e.startswith(("woche", "week")):
            return tag_setzen(heute + dt.timedelta(days=int(n * 7)))
        mo = heute.month - 1 + int(n) * (12 if e.startswith(("jahr", "year")) else 1)
        j, mo = heute.year + mo // 12, mo % 12 + 1
        return tag_setzen(dt.date(j, mo, min(heute.day, ((dt.date(j, mo, 28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)).day)))
    nimm(A + r"in\s+(?P<n>%s)\s+(?P<e>min\w*|std|stunden?|h|hours?|tage?n?|days?|wochen?|weeks?|monate?n?|months?|jahre?n?|years?)" % ZW + E_, "tag", in_)

    def wochentag(m):
        w = m.group("w").lower()
        kurz = w in W_KURZ and w not in W
        # „Do“, „So“, „Sun“ nur großgeschrieben, sonst wird „so machen“ zum Sonntag
        if kurz and (m.group("w")[0].islower() or (w in ("so", "do", "mi") and not re.search(
                r"\s*(?:\.|$|\d|um\b|ab\b|von\b|früh|vor|nach|abend|mittag|\0)", rest[0][m.end():], re.I))):
            return False
        n = (W.get(w, W_KURZ.get(w)) - heute.weekday()) % 7
        v = (m.group("v") or "").lower()
        if v.startswith(("nächst", "next")) and n <= 0:
            n += 7
        elif v.startswith(("nächste", "next", "kommende")) and "woche" in v:
            n = 7 - heute.weekday() + W.get(w, W_KURZ.get(w))
        return tag_setzen(heute + dt.timedelta(days=n))
    if not (f.regel and hasattr(f, "_start")):
        nimm(A + r"(?:am\s+|on\s+)?(?P<v>nächste\s+woche\s+|next\s+week\s+|nächsten?r?\s+|kommenden?r?\s+|diesen?r?\s+|next\s+|this\s+)?(?P<w>%s|%s)\.?" % (WT, WK) + E_,
             "tag", wochentag)

    def woche(m):
        f._woche = True
        return tag_setzen(heute + dt.timedelta(days=7 - heute.weekday()))
    nimm(A + r"(nächste\s+woche|next\s+week)" + E_, "tag", woche)
    nimm(A + r"(?:am\s+)?(wochenende|weekend)" + E_, "tag",
         lambda m: tag_setzen(heute + dt.timedelta(days=(5 - heute.weekday()) % 7), heute + dt.timedelta(days=(5 - heute.weekday()) % 7 + 1)))
    nimm(A + r"(ganztägig|ganztags|den\s+ganzen\s+tag|all[\s-]day)" + E_, "tag", lambda m: setattr(f, "_ganz", True))

    # ---- Uhrzeit
    def zeit(m, v, nachmittag=False):
        g = m.groupdict()
        h, mi = int(g[v + "h"]), int(g.get(v + "m") or g.get(v + "n") or 0)
        x = (g.get(v + "x") or "").lower().replace(".", "")
        if x == "pm" and h < 12 or nachmittag and h < 12:
            h += 12
        elif x == "am" and h == 12:
            h = 0
        return (h, mi) if h < 24 or (h == 24 and mi == 0) else None

    def von_bis(m):
        a, b = zeit(m, "a"), zeit(m, "b")
        if a is None or b is None or f.von is not None:
            return False
        if (m.group("bx") or "").lower().startswith("p") and not m.group("ax") and a[0] < 12 and (a[0] + 12, a[1]) < b:
            a = (a[0] + 12, a[1])
        if not (m.group("ax") or m.group("bx") or m.group("am") or m.group("bm") or m.group("wort")) and b <= a:
            return False
        f.von, f.bis = a, b
        return None
    nimm(A + r"(?P<wort>(?:von|from|zwischen|between|um)\s+)?" + UHR % (("a",) * 4) + r"\s*(?:-|–|bis|to|until|till|und|and)\s*" + UHR % (("b",) * 4) + E_,
         "zeit", von_bis)

    def halb(m):
        if f.von is not None:
            return False
        h = _zahl(m.group("h"))
        d = {"halb": -30, "viertel vor": -15, "viertel nach": 15, "quarter to": -15, "quarter past": 15, "half past": 30,
             "dreiviertel": -15, "viertel": -45}[re.sub(r"\s+", " ", m.group("w").lower())]
        z = int(h) * 60 + d
        if h < 7 or (h == 7 and d < 0):     # „halb 4“ meint fast immer den Nachmittag
            z += 720
        f.von = (z // 60 % 24, z % 60)
        return None
    nimm(A + r"(?:um\s+|at\s+)?(?P<w>halb|viertel\s+vor|viertel\s+nach|dreiviertel|viertel|quarter\s+to|quarter\s+past|half\s+past)\s+(?P<h>1[0-2]|[1-9]|%s)(?:\s*uhr)?" % "|".join(
        k for k, v in ZAHL.items() if v >= 1 and k not in ("a", "an", "ein", "eine", "einer", "einem", "einen")) + E_, "zeit", halb)

    def um(m):
        z = zeit(m, "a")
        if z is None or f.von is not None:
            return False
        f.von = z
        return None
    nimm(A + r"(?:um|ab|at|gegen|from|@)\s*" + UHR % (("a",) * 4) + E_, "zeit", um)
    nimm(A + r"(?P<ah>[01]?\d|2[0-3]):(?P<am>[0-5]\d)\s*(?P<ax>uhr|h\b|am\b|pm\b)?" + E_, "zeit", um)
    nimm(A + r"(?P<ah>[01]?\d|2[0-4])(?:[.](?P<am>[0-5]\d))?\s*(?P<ax>uhr|h|am|pm|a\.m\.|p\.m\.)(?:\s*(?P<an>[0-5]\d)(?=\s|$))?" + E_, "zeit", um)

    def dauer(m):
        if f.dauer or f.bis:
            return False
        n, e = _zahl(m.group("n")), m.group("e").lower()
        if e.startswith(("tag", "day")):
            if f.von is not None or f.bis_tag:
                return False
            f._tage = int(n)
        else:
            f.dauer = max(5, int(n * (1 if e.startswith("min") else 60)))
        return None
    nimm(A + r"(?:für\s+|for\s+)?(?P<n>%s)\s*(?P<e>min(?:uten?|utes?|s|\.)?|std\.?|stunden?|h|hrs?|hours?)" % ZW + E_, "dauer", dauer)
    nimm(A + r"(?:für|for)\s+(?P<n>%s)\s*(?P<e>tage?|days?)" % ZW + E_, "dauer", dauer)

    def tageszeit(m):
        w = m.group("w").lower()
        if f.von is not None:       # „morgen 8 Uhr abends“, „um 8 abends“
            if TZ[w] >= 15 and f.von[0] < 12:
                f.von = (f.von[0] + 12, f.von[1])
                if f.bis and f.bis[0] < 12:
                    f.bis = (f.bis[0] + 12, f.bis[1])
            return None
        if f.tag is None and not f.regel and w not in ("mittags", "abends", "nachmittags", "vormittags", "morgens", "nachts", "noon"):
            return False            # „Mittagessen“ steht schon draußen, „Abend mit Freunden“ bleibt Titel
        f.von = (TZ[w], 0)
        return None
    nimm(A + r"(?:am\s+|in\s+the\s+|this\s+|zu\s+|at\s+)?(?P<w>%s)" % "|".join(sorted(TZ, key=len, reverse=True)) + E_, "zeit", tageszeit)

    if getattr(f, "_tageszeit", None) and f.von is None:
        f.von = (f._tageszeit, 0)
    if f.tag is None and f.regel and hasattr(f, "_start"):
        f.tag = heute + dt.timedelta(days=f._start)
    if getattr(f, "_tage", 0) and f.von is None:
        f.tag = f.tag or heute
        f.bis_tag = f.tag + dt.timedelta(days=f._tage - 1)
    if getattr(f, "_woche", False) and f.von is None and not f.regel and f.tag:
        f.bis_tag = f.tag + dt.timedelta(days=6)
    if getattr(f, "_ganz", False):
        f.von = f.bis = f.dauer = None
    if f.regel and f.regel.freq == "WEEKLY" and not f.regel.tage and f.tag:
        f.regel.tage = []           # ergibt sich aus dem Tag

    # ---- Ort: „@Café“ oder „im Café Central“ direkt nach einer Zeitangabe
    def ort(m):
        f.ort = m.group(1).replace("\0", " ").strip(" ,.;")
        return None if f.ort else False
    if not nimm(r"(?:(?<=\s)|^)@\s?([^\0#]+)", "ort", ort):
        nimm(r"(?<=\0)\s*,?\s*(?:im|in\s+der|in\s+den|in|bei|beim|at\s+the|at|auf\s+der|auf\s+dem|am)\s+([^\0#]+?)\s*(?=\0|$)", "ort",
             lambda m: ort(m) if rest[0][:m.start()].replace("\0", "").strip() else False)
    t = re.sub(r"\0+", " ", rest[0])
    t = re.sub(r"\s+", " ", t).strip(" ,;-–")
    t = re.sub(r"(?i)(?:\s+(?:am|um|von|bis|vom|ab|on|at|from|der|den))+$", "", t)
    t = re.sub(r"(?i)^(?:am|um|vom|on|at)\s+(?=\S)", "", t) if f.stellen and f.stellen[0][0] <= 3 else t
    f.titel = t.strip(" ,;-–")
    f.stellen.sort()
    return f
