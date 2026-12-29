"""Sprache (deutsch als Quelle, sonst englisch über gettext-Domäne "boskoop"), Name, Datums- und Zeitwörter."""
import datetime
import gettext
import os


def sprache():
    for v in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        w = os.environ.get(v, "")
        if w:
            return w.split(":")[0].split(".")[0].split("@")[0].split("_")[0] or "en"
    return "en"


DEUTSCH = sprache() == "de"
_T = gettext.NullTranslations() if DEUTSCH else gettext.translation(
    "boskoop", os.environ.get("BOSKOOP_LOCALEDIR", "/usr/share/locale"), [sprache(), "en"], fallback=True)
_ = _T.gettext


def C_(kontext, text):
    """Dasselbe deutsche Wort, das auf Englisch zweierlei heißt: C_("Ansicht", "Tag")"""
    return _T.pgettext(kontext, text)


def anz(n, ein, mehr):
    """Einzahl/Mehrzahl: anz(3, "%d Termin", "%d Termine")"""
    return _T.ngettext(ein, mehr, n) % n


NAME = C_("einer", "Kalender")

MONATE = (_("Januar"), _("Februar"), _("März"), _("April"), _("Mai"), _("Juni"), _("Juli"), _("August"),
          _("September"), _("Oktober"), _("November"), _("Dezember"))
MON = tuple(m if len(m) <= 4 else m[:3] for m in MONATE)
TAGE = (_("Montag"), _("Dienstag"), _("Mittwoch"), _("Donnerstag"), _("Freitag"), _("Samstag"), _("Sonntag"))
TG = tuple(t[:2] if DEUTSCH else t[:3] for t in TAGE)

ZWOELF = [False]        # 12-Stunden-Uhr (Einstellung)


def uhr(t, kurz=False):
    """Uhrzeit: 15:00 oder 3 PM; kurz lässt volle Stunden ohne Minuten"""
    if ZWOELF[0]:
        h = t.hour % 12 or 12
        teil = "AM" if t.hour < 12 else "PM"
        return "%d %s" % (h, teil) if kurz and not t.minute else "%d:%02d %s" % (h, t.minute, teil)
    return "%d:%02d" % (t.hour, t.minute)


def tag_lang(d, jahr=True):
    """Mittwoch, 30. Dezember 2026"""
    if DEUTSCH:
        return "%s, %d. %s" % (TAGE[d.weekday()], d.day, MONATE[d.month - 1]) + (" %d" % d.year if jahr else "")
    return "%s, %d %s" % (TAGE[d.weekday()], d.day, MONATE[d.month - 1]) + (" %d" % d.year if jahr else "")


def tag_mittel(d, jahr=None):
    """Mi, 30. Dez. (das Jahr nur, wenn es ein anderes ist)"""
    if jahr is None:
        jahr = d.year != datetime.date.today().year
    if DEUTSCH:
        m = MON[d.month - 1]
        s = "%s, %d. %s%s" % (TG[d.weekday()], d.day, m, "." if m != MONATE[d.month - 1] else "")
    else:
        s = "%s, %d %s" % (TG[d.weekday()], d.day, MON[d.month - 1])
    return s + (" %d" % d.year if jahr else "")


def tag_worte(d):
    """Heute, Morgen, Gestern, sonst das Datum"""
    n = (d - datetime.date.today()).days
    return {0: _("Heute"), 1: _("Morgen"), -1: _("Gestern")}.get(n) or tag_mittel(d)


def dauer(minuten):
    """90 -> 1 Std. 30 Min."""
    minuten = int(minuten)
    t, r = divmod(minuten, 1440)
    h, m = divmod(r, 60)
    teile = []
    if t:
        teile.append(anz(t, "%d Tag", "%d Tage"))
    if h:
        teile.append(_("%d Std.") % h)
    if m or not teile:
        teile.append(_("%d Min.") % m)
    return " ".join(teile)
