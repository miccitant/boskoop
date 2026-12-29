"""Sprache (deutsch als Quelle, sonst englisch über gettext-Domäne "boskoop") und Name des Programms."""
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


def anz(n, ein, mehr):
    """Einzahl/Mehrzahl: anz(3, "%d Seite", "%d Seiten")"""
    return _T.ngettext(ein, mehr, n) % n


NAME = _("Zettelkasten")
