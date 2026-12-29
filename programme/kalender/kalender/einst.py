"""Einstellungen: ~/.config/boskoop/kalender.json, sofort gesichert, mit Vorgaben passend zu Land und Sprache."""
import json
import os
import tempfile

from . import text
from .text import DEUTSCH

ORT = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "boskoop", "kalender.json")

VORGABEN = {
    "ansicht": "woche",             # tag, woche, tage, monat, jahr, liste, aufgaben
    "wochenbeginn": 0,              # 0 Montag … 6 Sonntag
    "wochenende": True,             # Samstag und Sonntag in Woche und Monat zeigen
    "ansichten": ["tag", "woche", "monat", "jahr", "liste", "aufgaben"],   # Knöpfe in der Leiste
    "tage_anzahl": 3,               # Ansicht „Mehrere Tage“
    "kw": DEUTSCH,                  # Kalenderwochen
    "stunde": 52,                   # Höhe einer Stunde in Pixeln
    "arbeit_von": 8, "arbeit_bis": 18, "arbeitstage": [0, 1, 2, 3, 4],
    "start": "jetzt",               # wohin die Woche beim Öffnen rollt: jetzt oder arbeit
    "raster": 15,                   # Minuten beim Ziehen
    "zonen": [],                    # weitere Zeitzonen neben der Uhrzeit
    "zonen_im_editor": False,
    "zwoelf": False,
    "dauer": 60,                    # neue Termine
    "wecker": 15, "wecker_ganztags": -1,     # Minuten vorher, -1 keine; ganztags: Tage vorher
    "ganztags_um": 9,               # Uhrzeit für Erinnerungen an ganztägige Termine
    "stil": "weich",                # weich, voll, strich
    "groesse": 1.0,                 # Schrift in den Ansichten
    "vergangenes": True,            # Vergangenes blasser
    "abgelehnte": False,
    "zeit_im_monat": True,
    "ort_zeigen": True,
    "aufgaben_im_kalender": True,
    "erledigte": False,
    "seitenleiste": True,
    "minimonate": 1,
    "saetze": [],                   # [[Name, [Kalender, …]], …]
    "reihenfolge": [],
    "zu": [],                       # eingeklappte Konten
    "standard": None, "standard_aufgaben": None,
    "feiertage": None, "feiertage_an": True, "feiertage_farbe": "#ff5f45",
    "ferien": [], "ferien_an": True, "ferien_farbe": "#30b0c7",
    "abgleich": 15,                 # Minuten
    "erinnern": True, "ton": True, "spaeter": 10, "bleiben": True,
    "meine_mail": "",
    "karte": "osm",                 # osm oder google
    "empfang_weg": False,
    "fenster": [1120, 740], "voll": False,
}


class Einstellungen(dict):
    def __init__(self, ort=ORT):
        super().__init__(VORGABEN)
        self.ort = ort
        self.neu = not os.path.exists(ort)
        self.lesen()
        if self["feiertage"] is None:
            from .feiertage import land_hier, laender
            land = land_hier()
            dict.__setitem__(self, "feiertage", [[land, ""]] if land in dict(laender()) else [])
        if self.neu and not DEUTSCH and os.environ.get("LANG", "").startswith("en_US"):
            dict.update(self, wochenbeginn=6, zwoelf=True)
        text.ZWOELF[0] = bool(self["zwoelf"])

    def lesen(self):
        try:
            with open(self.ort, encoding="utf-8") as d:
                roh = json.load(d)
        except (OSError, ValueError):
            return
        if isinstance(roh, dict):
            for k, w in roh.items():
                v = VORGABEN.get(k)
                if k in VORGABEN and (v is None or w is None and v is None or isinstance(w, type(v)) or
                                      isinstance(v, (int, float)) and not isinstance(v, bool) and isinstance(w, (int, float))):
                    dict.__setitem__(self, k, w)
        text.ZWOELF[0] = bool(self["zwoelf"])

    def __setitem__(self, k, w):
        if self.get(k) == w and k in self:
            return
        super().__setitem__(k, w)
        if k == "zwoelf":
            text.ZWOELF[0] = bool(w)
        self.sichern()

    def sichern(self):
        ordner = os.path.dirname(self.ort)
        try:
            os.makedirs(ordner, exist_ok=True)
            fd, neu = tempfile.mkstemp(dir=ordner, prefix=".kalender")
            with os.fdopen(fd, "w", encoding="utf-8") as d:
                json.dump({k: w for k, w in self.items() if w != VORGABEN.get(k)}, d, ensure_ascii=False, indent=1)
            os.replace(neu, self.ort)
        except OSError:
            pass
