"""Feiertage ohne Internet (daten/feiertage.zip) und Schulferien (openholidaysapi.org, wird gemerkt). Ohne GTK.

Verhält sich wie ein eigener Kalender: nur lesen, ein- und ausblenden, eigene Farbe."""
import datetime
import json
import os
import threading
import time
import urllib.parse
import urllib.request
import zipfile

from .ical import EIN_TAG, Termin
from .text import _, DEUTSCH

HIER = os.path.dirname(os.path.abspath(__file__))
ARCHIV = next((p for p in (os.path.join(HIER, "feiertage.zip"),
                           os.path.join(os.path.dirname(HIER), "daten", "feiertage.zip")) if os.path.exists(p)), "")
FERIEN_LAENDER = ("AT", "BE", "BG", "CH", "CZ", "DE", "EE", "ES", "FR", "HR", "HU", "IE", "IT", "LI", "LT", "LU", "LV", "MC", "MT", "NL",
                  "PL", "PT", "RO", "SI", "SK", "SM")
FERIEN = "https://openholidaysapi.org/"
MERKORT = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "boskoop", "kalender")


def _lesen(name):
    try:
        with zipfile.ZipFile(ARCHIV) as z:
            return json.loads(z.read(name))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        return {}


def laender():
    """[(Kürzel, Name)] in der Sprache des Systems"""
    aus = [(c, n.split("|")[0 if DEUTSCH else 1]) for c, n in _lesen("index.json").get("laender", {}).items()]
    return sorted(aus, key=lambda x: x[1].casefold().translate(str.maketrans("äöü", "aou")))


def regionen(land):
    return sorted(_lesen(land + ".json").get("r", {}).items(), key=lambda x: x[1].casefold())


def land_hier():
    """Land aus der Zeitzone, sonst aus der Sprache"""
    from .ical import ortszone
    try:
        with open("/usr/share/zoneinfo/zone.tab", encoding="utf-8") as d:
            for z in d:
                t = z.rstrip("\n").split("\t")
                if len(t) > 2 and t[2] == ortszone().key:
                    return t[0]
    except OSError:
        pass
    teile = os.environ.get("LANG", "").split(".")[0].split("_")
    return teile[1] if len(teile) > 1 else ""


class Feiertage:
    """wahl: [[Land, Region], …], ferien: [[Land, Regionskürzel], …]; Farbe und Sichtbarkeit aus den Einstellungen"""

    def __init__(self, einst, geaendert=None):
        self.einst, self.geaendert = einst, geaendert
        self._monate = {}
        self._land = {}
        self._holt = set()

    def vergessen(self):
        self._monate.clear()

    @property
    def farbe(self):
        return self.einst.get("feiertage_farbe") or "#ff5f45"

    @property
    def ferien_farbe(self):
        return self.einst.get("ferien_farbe") or "#30b0c7"

    def termine(self, monat):
        if monat not in self._monate:
            aus = []
            if self.einst.get("feiertage_an", True):
                aus += self._feiertage(monat)
            if self.einst.get("ferien_an", True):
                aus += self._ferien(monat)
            self._monate[monat] = aus
        return self._monate[monat]

    def _feiertage(self, monat):
        j, m = monat
        tage = {}
        wahl = self.einst.get("feiertage") or []
        for land, region in wahl:
            if land not in self._land:
                self._land[land] = _lesen(land + ".json")
            d = self._land[land]
            grund = {(t, n) for t, n in d.get("d", {}).get(str(j), [])}
            dazu, weg = d.get("x", {}).get(region or "", {}).get(str(j), [[], []])
            for t, n in sorted({(t, n) for t, n in grund if t not in weg} | {(t, n) for t, n in dazu}):
                tag = datetime.date(j, 1, 1) + datetime.timedelta(days=t - 1)
                if tag.month != m:
                    continue
                orts, de, en = d["t"][n].split("|")
                name = (de or orts) if DEUTSCH else (en or orts)
                tage.setdefault((tag, name), set()).add(land)
        return [self._termin(tag, tag + EIN_TAG, name, self.farbe, "feiertage",
                             ", ".join(sorted(ls)) if len({w[0] for w in wahl}) > 1 else "") for (tag, name), ls in sorted(tage.items())]

    def _termin(self, a, b, name, farbe, kal, ort=""):
        return Termin(kal=kal, uid="%s-%s-%s" % (kal, a.isoformat(), name), rid="", titel=name, ort=ort, notiz="", url="", link="", beginn=a,
                      ende=b, ganztags=True, farbe=farbe, status="fest", frei=True, privat=False, serie=False, ausnahme=False, wecker=False,
                      gaeste=(), antwort="", organisator=None, reise=0, kategorien=(), art="feiertag", erledigt=False, prio=0,
                      fortschritt=0, seq=0)

    def feiertag(self, tag):
        """Name des Feiertags oder None (für die Farbe der Tageszahl)"""
        return next((t.titel for t in self.termine((tag.year, tag.month)) if t.kal == "feiertage" and t.beginn == tag), None)

    def suchen(self, text):
        text, heute, aus = text.casefold(), datetime.date.today(), {}
        for i in range(24):
            m = heute.month - 1 + i
            for t in self.termine((heute.year + m // 12, m % 12 + 1)):
                if text in t.titel.casefold() and t.ende > heute:
                    aus.setdefault(t.titel, t)
        return list(aus.values())

    # ---------------------------------------------------------------- Schulferien
    def _ferien(self, monat):
        a = datetime.date(monat[0], monat[1], 1)
        b = datetime.date(monat[0] + monat[1] // 12, monat[1] % 12 + 1, 1)
        aus, gesehen = [], set()
        for land, region in self.einst.get("ferien") or []:
            for von, bis, name in self._ferien_jahr(land, region, monat[0]):
                v, e = datetime.date.fromisoformat(von), datetime.date.fromisoformat(bis) + EIN_TAG
                if v < b and e > a and (von, name) not in gesehen:
                    gesehen.add((von, name))
                    aus.append(self._termin(v, e, name, self.ferien_farbe, "ferien"))
        return aus

    def _ferien_jahr(self, land, region, jahr):
        datei = os.path.join(MERKORT, "ferien-%s-%s-%d.json" % (land, "".join(c for c in region if c.isalnum() or c == "-"), jahr))
        alter = None
        liste = []
        try:
            alter = time.time() - os.path.getmtime(datei)
            with open(datei, encoding="utf-8") as d:
                liste = [x for x in json.load(d) if len(x) == 3]
        except (OSError, ValueError, TypeError):
            pass
        if (alter is None or alter > 14 * 86400) and abs(jahr - datetime.date.today().year) <= 2 and datei not in self._holt:
            self._holt.add(datei)
            threading.Thread(target=self._ferien_holen, args=(land, region, jahr, datei), daemon=True).start()
        return liste

    def _ferien_holen(self, land, region, jahr, datei):
        try:
            roh = _netz("SchoolHolidays", countryIsoCode=land, languageIsoCode="DE" if DEUTSCH else "EN", subdivisionCode=region,
                        validFrom="%d-01-01" % jahr, validTo="%d-12-31" % jahr)
            liste = []
            for x in roh:
                namen = {n.get("language", "").upper(): n.get("text", "") for n in x.get("name", []) if isinstance(n, dict)}
                name = namen.get("DE" if DEUTSCH else "EN") or next(iter(namen.values()), "") or _("Schulferien")
                von, bis = str(x["startDate"])[:10], str(x["endDate"])[:10]
                datetime.date.fromisoformat(von), datetime.date.fromisoformat(bis)
                liste.append([von, bis, " ".join(str(name).split())[:80]])
            os.makedirs(MERKORT, exist_ok=True)
            with open(datei + ".neu", "w", encoding="utf-8") as d:
                json.dump(liste, d, ensure_ascii=False)
            os.replace(datei + ".neu", datei)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return              # ohne Internet: beim nächsten Start wieder
        from gi.repository import GLib

        def da():
            self.vergessen()
            if self.geaendert:
                self.geaendert()
            return False
        GLib.idle_add(da)


def _netz(pfad, **fragen):
    u = FERIEN + pfad + "?" + urllib.parse.urlencode({k: v for k, v in fragen.items() if v})
    r = urllib.request.Request(u, headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"})
    with urllib.request.urlopen(r, timeout=15) as a:
        aus = json.loads(a.read(2_000_000))
    if not isinstance(aus, list):
        raise ValueError
    return aus


def ferien_regionen(land):
    """[(Kürzel, Name)] vom Dienst; Nebenfaden, OSError/ValueError ohne Internet"""
    aus = []
    for x in _netz("Subdivisions", countryIsoCode=land, languageIsoCode="DE" if DEUTSCH else "EN"):
        n = next((y.get("text") for y in x.get("name", []) if isinstance(y, dict)), None)
        if x.get("code") and n:
            aus.append((str(x["code"]), str(n)))
    return sorted(aus, key=lambda x: x[1].casefold())
