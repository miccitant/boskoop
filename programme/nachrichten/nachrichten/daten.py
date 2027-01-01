"""Unterhaltungen ordnen und beschriften, ohne GTK."""
import datetime
import re
from html import escape
from urllib.parse import urlsplit

from .text import _, DEUTSCH

TAGE = (_("Montag"), _("Dienstag"), _("Mittwoch"), _("Donnerstag"), _("Freitag"), _("Samstag"), _("Sonntag"))
MONATE = (_("Januar"), _("Februar"), _("März"), _("April"), _("Mai"), _("Juni"), _("Juli"), _("August"),
          _("September"), _("Oktober"), _("November"), _("Dezember"))
PAUSE = 3600        # nach so vielen Sekunden steht wieder eine Uhrzeit zwischen den Blasen
NAH = 120           # so dicht folgende Blasen derselben Person rücken zusammen


def zeit(text):
    """BlueFerrys Zeitangabe als Sekunden; ohne Zeitzone gilt die des Macs"""
    try:
        return datetime.datetime.fromisoformat((text or "").replace("Z", "+00:00")).timestamp()
    except (ValueError, OverflowError, OSError):
        return 0.0


def _tage(z, heute=None):
    return ((heute or datetime.date.today()) - datetime.date.fromtimestamp(z)).days


def _datum(d, mit_jahr):
    if DEUTSCH:
        return "%d. %s%s" % (d.day, MONATE[d.month - 1], " %d" % d.year if mit_jahr else "")
    return "%d %s%s" % (d.day, MONATE[d.month - 1], " %d" % d.year if mit_jahr else "")


def kurz(z):
    """Für die Liste: heute die Uhrzeit, sonst Gestern, Wochentag oder Datum"""
    if not z:
        return ""
    t, d = _tage(z), datetime.datetime.fromtimestamp(z)
    if t <= 0:
        return d.strftime("%H:%M")
    if t == 1:
        return _("Gestern")
    return TAGE[d.weekday()] if t < 7 else d.strftime("%d.%m.%y" if DEUTSCH else "%d/%m/%y")


def trenner(z):
    """Zwischen den Blasen: (Tag, Uhrzeit)"""
    t, d = _tage(z), datetime.datetime.fromtimestamp(z)
    tag = _("Heute") if t <= 0 else _("Gestern") if t == 1 else TAGE[d.weekday()] if t < 7 else \
        _datum(d, d.year != datetime.date.today().year)
    return tag, d.strftime("%H:%M")


# ---------------------------------------------------------------- Namen
def anfang(name):
    """Zwei Buchstaben für das runde Bild, leer bei reinen Nummern"""
    worte = [w for w in re.split(r"[\s\-_.]+", name or "") if w and w[0].isalpha()]
    if not worte or "@" in name:
        return worte[0][0].upper() if worte else ""
    return (worte[0][0] + (worte[-1][0] if len(worte) > 1 else "")).upper()


def ist_adresse(text):
    """Telefonnummer oder Mailadresse, wie man sie in „An:“ tippt"""
    t = (text or "").strip()
    if re.fullmatch(r"[^\s@<>\"]+@[^\s@<>\"]+\.[^\s@<>\"]+", t):
        return True
    return bool(re.fullmatch(r"\+?[\d\s()/.\-]+", t)) and 3 <= len(re.sub(r"\D", "", t)) <= 15


# ---------------------------------------------------------------- Text
_NETZ = re.compile(r"(?<![\w@/])(?:https?://|www\.)[^\s<>\"„“”»«]+", re.I)
# Steuerzeichen für die Schreibrichtung könnten eine Adresse anders aussehen lassen, als sie ist
_RICHTUNG = re.compile("[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]")


def sichere_adresse(url):
    """Nur http(s), ohne Zugangsdaten und Tricks mit der Schreibrichtung"""
    if _RICHTUNG.search(url) or "\\" in url or any(ord(c) < 33 or ord(c) == 127 for c in url):
        return False
    try:
        t = urlsplit(url)
        return t.scheme.lower() in ("http", "https") and bool(t.hostname) and t.username is None and t.password is None
    except ValueError:
        return False


def auszeichnen(text):
    """Nachricht als Pango-Markup: alles wörtlich, nur Webadressen werden zu Links"""
    teile, bis = [], 0
    text = (text or "").replace("\0", "")
    for m in _NETZ.finditer(text):
        wort = m.group(0).rstrip(".,;:!?'…")
        while wort.endswith(")") and wort.count(")") > wort.count("("):
            wort = wort[:-1].rstrip(".,;:!?'…")
        ziel = wort if "://" in wort else "https://" + wort
        if not sichere_adresse(ziel):
            continue
        teile.append(escape(text[bis:m.start()], quote=True))
        teile.append('<a href="%s">%s</a>' % (escape(ziel, quote=True), escape(wort, quote=True)))
        bis = m.start() + len(wort)
    teile.append(escape(text[bis:], quote=True))
    return "".join(teile)


_CODEWORT = (r"(?:(?:\w*(?:bestätigungs|sicherheits|verifizierungs|anmelde|einmal|freigabe|aktivierungs|zugangs)[\w-]*"
             r"(?:code|kennwort|passwort|nummer))|[ms]?tan|otp|pin|code|passcode|verification|kennzahl)")
_ZAHL = r"(?<![\w.,/€$+-])(?:[A-Z]-)?(\d{3}[- ]\d{3}|\d{4,8})(?![\w/€$%]|[.,:-]\d| ?(?:€|EUR|USD|CHF|Uhr|Punkte|points))"
_CODE_VOR = re.compile(r"\b" + _CODEWORT + r"\b[^\n\d]{0,40}?" + _ZAHL, re.I)
_CODE_NACH = re.compile(_ZAHL + r"[^\n\d.]{0,40}?\b" + _CODEWORT + r"\b", re.I)


def code(text):
    """Ein Anmeldecode in der Nachricht oder None. Nur für den Knopf „kopieren“; das Kopieren von selbst macht BlueFerry."""
    m = _CODE_VOR.search(text or "") or _CODE_NACH.search(text or "")
    return re.sub(r"\D", "", m.group(1)) if m else None


def nur_emoji(text):
    """Ein bis drei Emoji ohne Text zeigt man groß und ohne Blase"""
    t = re.sub("[\ufe0f\u200d\U0001f3fb-\U0001f3ff\\s]", "", text or "")
    return 0 < len(t) <= 3 and all(ord(c) >= 0x1F000 or 0x2600 <= ord(c) <= 0x27BF or ord(c) == 0x2B50 for c in t)


# ---------------------------------------------------------------- Unterhaltungen
class Unterhaltung:
    def __init__(self, d):
        self.key = str(d.get("key") or "")
        self.name = str(d.get("name") or "") or _("Unbekannt")
        self.gruppe = d.get("is_group") is True
        self.an = [str(a) for a in d.get("recipients") or [] if a]
        self.bereit = d.get("reply_ready") is True
        self.oben = d.get("starred") is True
        self.bestaetigt = d.get("group_confirmed") is True
        self.weitere = {str(a) for a in d.get("aliases") or []}      # frühere Schlüssel derselben Unterhaltung
        # Woran BlueFerry erkennt, dass genau diese Teilnehmer bestätigt sind (group_confirmation_token)
        self.zeichen = "\n".join([str(d.get("roster_warning_id") or ""), *sorted(set(self.an))]) if self.gruppe else ""
        self.texte = [Text(t) for t in d.get("messages") or [] if isinstance(t, dict)]
        self.zeit = zeit(d.get("last_ts")) or (self.texte[-1].zeit if self.texte else 0.0)

    @property
    def neu(self):
        return sum(1 for t in self.texte if not t.von_mir and not t.gelesen)

    @property
    def vorschau(self):
        return " ".join(self.texte[-1].text.split())[:200] if self.texte else ""

    def passt(self, worte):
        alles = "\n".join([self.name, *self.an, *(t.text for t in self.texte)]).casefold()
        return all(w in alles for w in worte)


class Text:
    def __init__(self, d):
        self.id = str(d.get("handle") or "")
        self.text = str(d.get("body") or "")
        self.zeit = zeit(d.get("timestamp"))
        self.von_mir = d.get("outgoing") is True
        self.wer = str(d.get("sender") or "")
        self.gelesen = d.get("read") is True
        self.stand = ""         # nur bei eben geschriebenen: "geht", "fehler", "unklar"


def lesen(liste):
    us = [Unterhaltung(d) for d in liste or [] if isinstance(d, dict) and d.get("key")]
    return sorted(us, key=lambda u: -u.zeit)


def gliedern(texte, gruppe=False):
    """Zeilen für den Verlauf: ("zeit", Tag, Uhr) | ("wer", Name) | ("blase", Text, letzte_der_Folge)"""
    zeilen = []
    for i, t in enumerate(texte):
        davor = texte[i - 1] if i else None
        danach = texte[i + 1] if i + 1 < len(texte) else None
        pause = davor is None or t.zeit - davor.zeit >= PAUSE
        if pause and t.zeit:
            zeilen.append(("zeit",) + trenner(t.zeit))

        def folge(a, b):
            return a is not None and b is not None and a.von_mir == b.von_mir and a.wer == b.wer
        if gruppe and not t.von_mir and t.wer and (pause or not folge(davor, t)):
            zeilen.append(("wer", t.wer))
        zeilen.append(("blase", t, not (folge(t, danach) and danach.zeit - t.zeit < NAH)))
    return zeilen
