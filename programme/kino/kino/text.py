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

NAME = _("Sofakino")


def zeit(sekunden):
    s = max(0, int(sekunden or 0))
    if s >= 3600:
        return "%d:%02d:%02d" % (s // 3600, s // 60 % 60, s % 60)
    return "%d:%02d" % (s // 60, s % 60)
