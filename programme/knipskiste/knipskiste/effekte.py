"""Die Effekte: je Seite neun Felder wie am Mac, in der Mitte immer „Normal“.

Alle Effekte laufen auf dem Prozessor und sind billig (Farbtabellen, fest vorberechnete Verzerrungen), damit auch
ein MacBook von 2008 das Live-Bild flüssig zeigt. Nichts blinkt oder flackert: Effekte mit Lichtblitzen
(shagadelictv, radioactv, optv, vertigotv) sind absichtlich nicht dabei.
"""
import gi
gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

from .text import _

# (Kennung, Name, GStreamer-Beschreibung). "Normal" steht immer in der Mitte (Feld 5).
SEITEN = [
    (_("Farben"), [
        ("sepia", _("Sepia"), "coloreffects preset=sepia"),
        ("schwarzweiss", _("Schwarzweiß"), "videobalance saturation=0 contrast=1.15"),
        ("waerme", _("Wärmebild"), "coloreffects preset=heat"),
        ("roentgen", _("Röntgen"), "coloreffects preset=xray"),
        ("normal", _("Normal"), ""),
        ("comic", _("Kreide"), "edgetv"),
        ("pop", _("Knallbunt"), "coloreffects preset=xpro ! videobalance saturation=1.6"),
        ("altfilm", _("Alter Film"), "agingtv scratch-lines=3"),
        ("gelbblau", _("Gelb-Blau"), "coloreffects preset=yellowblue"),
    ]),
    (_("Verzerren"), [
        ("woelbung", _("Wölbung"), "bulge zoom=2.6"),
        ("delle", _("Delle"), "pinch intensity=0.6"),
        ("strudel", _("Strudel"), "twirl angle=2.6"),
        ("quetschen", _("Quetschen"), "stretch intensity=0.55"),
        ("normal", _("Normal"), ""),
        ("spiegel", _("Spiegel"), "mirror mode=left"),
        ("tunnel", _("Tunnel"), "tunnel"),
        ("fischauge", _("Fischauge"), "fisheye"),
        ("kaleidoskop", _("Kaleidoskop"), "kaleidoscope"),
    ]),
    (_("Spielerei"), [
        ("kugel", _("Kugel"), "sphere refraction=1.6"),
        ("wasser", _("Wasser"), "waterripple amplitude=6 wavelength=28"),
        ("marmor", _("Marmor"), "marble turbulence=0.8"),
        ("kacheln", _("Kacheln"), "square width=0.6 height=0.6 zoom=1.6"),
        ("normal", _("Normal"), ""),
        ("wuerfel", _("Würfel"), "dicetv square-bits=4"),
        ("wabern", _("Wabern"), "warptv"),
        ("schlieren", _("Schlieren"), "streaktv"),
        ("pfuetze", _("Pfütze"), "rippletv"),
    ]),
]

_ALLE = {}
for _titel, _felder in SEITEN:
    for _k, _n, _b in _felder:
        _ALLE[_k] = (_n, _b)


def name(kennung):
    return _ALLE.get(kennung, _ALLE["normal"])[0]


def beschreibung(kennung):
    return _ALLE.get(kennung, ("", ""))[1]


def _elemente(b):
    return [t.split()[0] for t in b.split("!") if t.strip()]


def verfuegbar(kennung):
    """Gibt es alle Bausteine (z. B. fehlt gstreamer1.0-plugins-bad)?"""
    b = beschreibung(kennung)
    return all(Gst.ElementFactory.find(e) is not None for e in _elemente(b))


def baustein(kennung):
    """Ein Bin mit einem Eingang und einem Ausgang (rohes Video), für „normal“ nur ein identity."""
    b = beschreibung(kennung)
    if not b or not verfuegbar(kennung):
        b = "identity"
    else:
        b = "videoconvert ! %s ! videoconvert" % b
    return Gst.parse_bin_from_description(b, True)
