"""Daten für die Widgets. Jede Quelle gibt es nur einmal, egal wie viele Widgets sie zeigen, und sie arbeitet nur, solange
eines davon zu sehen ist. Netz: nur für sichtbare Widgets, mit Zwischenspeicher, ohne Konto."""
import glob
import hashlib
import os
import re
import sys
import time

from gi.repository import Gio, GLib, Gtk

from .kern import CACHE, DATEN, HEIM, KONF, SPRACHE, DEUTSCH, _, ausgabe, json_lesen, json_schreiben, netz
from .takt import TAKT

_alle = {}


def hole(klasse, *schluessel):
    k = (klasse, *schluessel)
    if k not in _alle:
        _alle[k] = klasse(*schluessel)
    return _alle[k]


class Quelle:
    TAKT = None             # Sekunden zwischen zwei Abfragen, None: meldet sich selbst

    def __init__(self, *_schluessel):
        self.hoerer = set()
        self.daten = None
        self.zeit = 0       # letzte Abfrage

    def an(self, w):
        erst = not self.hoerer
        self.hoerer.add(w)
        if erst:
            self.start()
        self.wach()

    def ab(self, w):
        self.hoerer.discard(w)
        if not self.hoerer:
            TAKT.ab(self)
            self.stopp()

    def start(self):
        pass

    def stopp(self):
        pass

    def sichtbar(self):
        return any(w.sichtbar() for w in self.hoerer)

    def wach(self):
        """ein Widget ist (wieder) zu sehen"""
        if self.TAKT and self.sichtbar():
            TAKT.an(self, max(time.time(), self.zeit + self.TAKT), self._dran)

    def _dran(self):
        if not self.sichtbar():
            return                  # wach() stellt den Takt wieder, sobald etwas zu sehen ist
        self.zeit = time.time()
        TAKT.an(self, self.zeit + self.TAKT, self._dran)
        self.fragen()

    def fragen(self):
        pass

    def melden(self):
        for w in list(self.hoerer):
            w.neu()


# ---------------------------------------------------------------- Netz mit Zwischenspeicher
class NetzQuelle(Quelle):
    TAKT = 1800
    FEHLER_TAKT = 120
    HALTBAR = 1800

    def __init__(self, *k):
        super().__init__(*k)
        name = hashlib.sha256(repr((type(self).__name__, *k)).encode()).hexdigest()[:20]
        self.datei = os.path.join(CACHE, "widgets", name + ".json")
        self.fehler, self.versuche = False, 0
        alt = json_lesen(self.datei)
        if isinstance(alt, dict) and "daten" in alt:
            self.daten = alt["daten"]
            self.zeit = alt.get("zeit", 0) if self.haltbar(alt.get("zeit", 0)) else 0

    def haltbar(self, zeit):
        return 0 <= time.time() - zeit < self.HALTBAR

    def url(self):
        raise NotImplementedError

    def lesen(self, roh):
        return roh

    ART = "json"

    def fragen(self):
        netz(self.url(), self._da, self.ART)

    def _da(self, roh):
        daten = None
        if roh is not None:
            try:
                daten = self.lesen(roh)
            except (KeyError, IndexError, TypeError, ValueError, AttributeError) as e:
                print("fensterbrett: %s: %r" % (type(self).__name__, e), file=sys.stderr)
        self.fehler = daten is None
        if daten is None:                                  # bald noch einmal versuchen, immer seltener; alte Daten bleiben
            self.zeit = time.time() - self.TAKT + min(self.TAKT, self.FEHLER_TAKT * 2 ** min(self.versuche, 5))
            self.versuche += 1
            if self.hoerer:
                self.wach()
        else:
            self.daten, self.versuche = daten, 0
            json_schreiben(self.datei, {"zeit": time.time(), "daten": daten})
        self.melden()


def alte_ablage_leeren():
    """Zwischengespeichertes, das seit 30 Tagen niemand mehr gebraucht hat"""
    for p in glob.glob(os.path.join(CACHE, "widgets", "*")):
        try:
            if time.time() - os.path.getmtime(p) > 30 * 86400:
                os.unlink(p)
        except OSError:
            pass


# ---------------------------------------------------------------- Ort
def zeitzone():
    z = os.environ.get("TZ", "").lstrip(":")
    if z:
        return z
    try:
        ziel = os.readlink("/etc/localtime")
        return ziel.split("zoneinfo/", 1)[1]
    except (OSError, IndexError):
        return "Europe/Vienna"


_deutsch = {"Vienna": "Wien", "Brussels": "Brüssel", "Copenhagen": "Kopenhagen", "Rome": "Rom", "Prague": "Prag",
            "Warsaw": "Warschau", "Athens": "Athen", "Moscow": "Moskau", "Lisbon": "Lissabon", "Zurich": "Zürich",
            "Bucharest": "Bukarest", "Belgrade": "Belgrad", "Tokyo": "Tokio", "Singapore": "Singapur", "Cairo": "Kairo",
            "Luxembourg": "Luxemburg"}


def vorgabe_ort():
    """Ort wie in der Mitteilungszentrale, sonst die Stadt der Zeitzone (kein Netz, keine Ortung)"""
    try:
        with open(os.path.join(KONF, "mitteilungen.conf"), encoding="utf-8") as f:
            for z in f:
                if z.startswith("ort="):
                    n, b, l = z[4:].strip().split(";")
                    return {"name": n, "breite": float(b), "laenge": float(l)}
    except (OSError, ValueError):
        pass
    zone = zeitzone()
    try:
        with open("/usr/share/zoneinfo/zone.tab", encoding="utf-8") as f:
            for z in f:
                t = z.rstrip("\n").split("\t")
                if len(t) > 2 and t[2] == zone:
                    m = re.match(r"([+-])(\d\d)(\d\d)(?:\d\d)?([+-])(\d{3})(\d\d)", t[1])
                    b = (int(m[2]) + int(m[3]) / 60) * (-1 if m[1] == "-" else 1)
                    l = (int(m[5]) + int(m[6]) / 60) * (-1 if m[4] == "-" else 1)
                    n = zone.split("/")[-1].replace("_", " ")
                    return {"name": _deutsch.get(n, n) if DEUTSCH else n, "breite": round(b, 3), "laenge": round(l, 3)}
    except (OSError, TypeError):
        pass
    return {"name": "Wien" if DEUTSCH else "Vienna", "breite": 48.21, "laenge": 16.37}


def ort_suchen(name, fertig):
    """fertig([{"name", "region", "breite", "laenge", "zone"}]) oder fertig(None) ohne Netz"""
    def da(d):
        if d is None:
            return fertig(None)
        aus = []
        for o in (d.get("results") or [])[:6]:
            try:
                aus.append({"name": str(o["name"]), "region": ", ".join(x for x in (o.get("admin1"), o.get("country")) if x),
                            "breite": round(float(o["latitude"]), 3), "laenge": round(float(o["longitude"]), 3),
                            "zone": o.get("timezone") or ""})
            except (KeyError, TypeError, ValueError):
                pass
        fertig(aus)
    netz("https://geocoding-api.open-meteo.com/v1/search?name=%s&count=6&language=%s&format=json" % (
        GLib.uri_escape_string(name, None, False), "de" if DEUTSCH else SPRACHE), da)


def zonen_suchen(text):
    """ohne Internet: die Städte aus der Zeitzonenliste des Systems"""
    aus, t = [], text.lower()
    try:
        with open("/usr/share/zoneinfo/zone.tab", encoding="utf-8") as f:
            for z in f:
                teile = z.rstrip("\n").split("\t")
                m = len(teile) > 2 and re.match(r"([+-])(\d\d)(\d\d)(?:\d\d)?([+-])(\d{3})(\d\d)", teile[1])
                if not m:
                    continue
                n = teile[2].split("/")[-1].replace("_", " ")
                name = _deutsch.get(n, n) if DEUTSCH else n
                if t in name.lower() or t in n.lower():
                    aus.append({"name": name, "region": teile[0], "zone": teile[2],
                                "breite": round((int(m[2]) + int(m[3]) / 60) * (-1 if m[1] == "-" else 1), 3),
                                "laenge": round((int(m[5]) + int(m[6]) / 60) * (-1 if m[4] == "-" else 1), 3)})
    except OSError:
        pass
    return sorted(aus, key=lambda o: not o["name"].lower().startswith(t))


# ---------------------------------------------------------------- Wetter, Luft (Open-Meteo, CC BY 4.0)
class Wetter(NetzQuelle):
    def __init__(self, breite, laenge):
        self.wo = (breite, laenge)
        super().__init__(breite, laenge)

    def url(self):
        return ("https://api.open-meteo.com/v1/forecast?latitude=%.3f&longitude=%.3f&timezone=auto&timeformat=unixtime"
                "&forecast_days=8&current=temperature_2m,apparent_temperature,weather_code,is_day,relative_humidity_2m,"
                "wind_speed_10m,wind_direction_10m,wind_gusts_10m,pressure_msl"
                "&hourly=temperature_2m,weather_code,precipitation_probability,precipitation,is_day,uv_index"
                "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset,"
                "uv_index_max" % self.wo)

    def lesen(self, d):
        j, st, t = d["current"], d["hourly"], d["daily"]
        z = lambda v, e=0: e if v is None else v          # noqa: E731
        return {
            "abstand": d.get("utc_offset_seconds", 0),
            "jetzt": {"temp": z(j["temperature_2m"]), "gefuehlt": z(j["apparent_temperature"]), "code": int(z(j["weather_code"])),
                      "tag": bool(j["is_day"]), "feuchte": z(j["relative_humidity_2m"]), "wind": z(j["wind_speed_10m"]),
                      "richtung": z(j["wind_direction_10m"]), "boeen": z(j["wind_gusts_10m"]), "druck": z(j["pressure_msl"])},
            "stunden": [{"zeit": st["time"][i], "temp": z(st["temperature_2m"][i]), "code": int(z(st["weather_code"][i])),
                         "regen": z(st["precipitation_probability"][i]), "menge": z(st["precipitation"][i]),
                         "tag": bool(st["is_day"][i]), "uv": z(st["uv_index"][i])} for i in range(len(st["time"]))],
            "tage": [{"zeit": t["time"][i], "code": int(z(t["weather_code"][i])), "hoch": z(t["temperature_2m_max"][i]),
                      "tief": z(t["temperature_2m_min"][i]), "regen": z(t["precipitation_probability_max"][i]),
                      "auf": t["sunrise"][i], "unter": t["sunset"][i], "uv": z(t["uv_index_max"][i])}
                     for i in range(len(t["time"]))]}


class Luft(NetzQuelle):
    TAKT = HALTBAR = 3600
    POLLEN = (("alder_pollen", _("Erle")), ("birch_pollen", _("Birke")), ("grass_pollen", _("Gräser")),
              ("mugwort_pollen", _("Beifuß")), ("olive_pollen", _("Olive")), ("ragweed_pollen", _("Ragweed")))

    def __init__(self, breite, laenge):
        self.wo = (breite, laenge)
        super().__init__(breite, laenge)

    def url(self):
        return ("https://air-quality-api.open-meteo.com/v1/air-quality?latitude=%.3f&longitude=%.3f&timezone=auto"
                "&current=european_aqi,pm2_5,pm10,ozone,nitrogen_dioxide,%s" % (*self.wo, ",".join(p for p, _n in self.POLLEN)))

    def lesen(self, d):
        j = d["current"]
        return {"index": j["european_aqi"], "pm25": j.get("pm2_5"), "pm10": j.get("pm10"), "ozon": j.get("ozone"),
                "no2": j.get("nitrogen_dioxide"), "pollen": [j.get(p) for p, _n in self.POLLEN]}


# ---------------------------------------------------------------- Geld (Europäische Zentralbank über frankfurter.dev)
class Kurse(NetzQuelle):
    TAKT = HALTBAR = 6 * 3600

    def url(self):
        return "https://api.frankfurter.dev/v1/latest"

    def lesen(self, d):
        k = {k: float(v) for k, v in d["rates"].items() if re.fullmatch("[A-Z]{3}", k) and float(v) > 0}
        k["EUR"] = 1.0
        return {"tag": str(d["date"]), "kurse": k}


class KursVerlauf(NetzQuelle):
    TAKT = HALTBAR = 6 * 3600

    def __init__(self, von, nach):
        self.paar = (von, nach)
        super().__init__(von, nach)

    def url(self):
        seit = time.strftime("%Y-%m-%d", time.localtime(time.time() - 92 * 86400))
        return "https://api.frankfurter.dev/v1/%s..?base=%s&symbols=%s" % (seit, *self.paar)

    def lesen(self, d):
        werte = [(t, float(k[self.paar[1]])) for t, k in sorted(d["rates"].items())]
        return {"werte": werte} if len(werte) > 1 else None


# ---------------------------------------------------------------- Wikipedia (CC BY-SA)
class HeuteVor(NetzQuelle):
    TAKT = 3600

    def haltbar(self, zeit):
        return time.localtime(zeit)[:3] == time.localtime()[:3]

    def fragen(self):
        if self.daten and self.daten.get("tag") == time.strftime("%m/%d"):
            return
        super().fragen()

    def url(self):
        return "https://%s.wikipedia.org/api/rest_v1/feed/onthisday/%s/%s" % (
            "de" if DEUTSCH else "en", "events" if DEUTSCH else "selected", time.strftime("%m/%d"))

    def lesen(self, d):
        aus = []
        for e in d.get("selected") or d.get("events") or []:
            seite = (e.get("pages") or [{}])[0]
            aus.append({"jahr": int(e["year"]), "text": str(e["text"])[:400],
                        "link": seite.get("content_urls", {}).get("desktop", {}).get("page", ""),
                        "bild": seite.get("thumbnail", {}).get("source", "")})
        aus.sort(key=lambda e: e["jahr"])
        return {"tag": time.strftime("%m/%d"), "ereignisse": aus[:80]} if aus else None


class BildDesTages(NetzQuelle):
    TAKT = 3600

    def haltbar(self, zeit):
        return time.localtime(zeit)[:3] == time.localtime()[:3]

    def fragen(self):
        if self.daten and self.daten.get("tag") == time.strftime("%Y-%m-%d") and os.path.exists(self.daten.get("datei", "")):
            return
        super().fragen()

    def url(self):
        return "https://en.wikipedia.org/api/rest_v1/feed/featured/" + time.strftime("%Y/%m/%d")

    def _da(self, roh):
        b = (roh or {}).get("image") or {}
        adresse = b.get("thumbnail", {}).get("source", "") if isinstance(b, dict) else ""
        if not re.match(r"https://[a-z]+\.wikimedia\.org/", adresse):         # upload. oder thumb.
            return super()._da(None)
        worte = b.get("structured", {}).get("captions", {})
        text = isinstance(worte, dict) and worte.get(SPRACHE) or b.get("description", {}).get("text", "") or b.get("title", "")
        von = " · ".join(str(x) for x in (b.get("artist", {}).get("text", ""), b.get("license", {}).get("type", "")) if x)
        ziel = os.path.join(CACHE, "widgets", "bild-des-tages.jpg")
        os.makedirs(os.path.dirname(ziel), exist_ok=True)

        def geladen(aus):
            if aus is None:
                return super(BildDesTages, self)._da(None)
            try:
                os.replace(ziel + ".neu", ziel)
            except OSError:
                return super(BildDesTages, self)._da(None)
            super(BildDesTages, self)._da({"tag": time.strftime("%Y-%m-%d"), "datei": ziel, "text": str(text)[:300],
                                           "von": von[:80],
                                           "link": b.get("file_page", "")})
        ausgabe(["curl", "-sfL", "-m", "60", "--proto", "=https", "--proto-redir", "=https", "--max-filesize", "12000000", "-A",
                 "boskoop-widgets/1 (https://github.com/miccitant/boskoop)", "-o", ziel + ".neu", "--", adresse], geladen)


# ---------------------------------------------------------------- Nachrichten (RSS und Atom)
class Nachrichten(NetzQuelle):
    ART = "text"
    TAKT = HALTBAR = 1200

    def __init__(self, adresse):
        self.adresse = adresse
        super().__init__(adresse)

    def url(self):
        return self.adresse

    def lesen(self, roh):
        import html
        import xml.etree.ElementTree as ET
        from email.utils import parsedate_to_datetime
        from datetime import datetime
        if "<!ENTITY" in roh:               # keine selbst gemachten Kürzel: könnten sich endlos aufblasen
            return None
        try:
            wurzel = ET.fromstring(roh.encode("utf-8"))
        except ET.ParseError:
            return None
        ohne = lambda e: e.tag.rsplit("}", 1)[-1]          # noqa: E731
        name, aus = "", []
        for e in wurzel.iter():
            if ohne(e) == "title" and not name:
                name = (e.text or "").strip()
            if ohne(e) not in ("item", "entry"):
                continue
            t, link, zeit = "", "", 0
            for k in e:
                n = ohne(k)
                if n == "title" and not t:
                    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", "", "".join(k.itertext())))).strip()
                elif n == "link" and not link:
                    link = (k.get("href") or k.text or "").strip()
                elif n in ("pubDate", "date", "published", "updated") and not zeit and k.text:
                    try:
                        zeit = (parsedate_to_datetime(k.text) if n == "pubDate" else
                                datetime.fromisoformat(k.text.strip().replace("Z", "+00:00"))).timestamp()
                    except (ValueError, TypeError):
                        pass
            if t:
                aus.append({"titel": t[:240], "link": link if link.startswith("https://") or link.startswith("http://") else "",
                            "zeit": zeit})
            if len(aus) >= 30:
                break
        return {"name": name[:60], "meldungen": aus} if aus else None


# ---------------------------------------------------------------- Mac: Prozessor, Speicher, Netz, Wärme
def _lies(pfad):
    try:
        with open(pfad) as f:
            return f.read()
    except OSError:
        return ""


class System(Quelle):
    """alle 2 Sekunden, solange sichtbar; hebt die letzten 60 Werte für die Kurven auf"""
    TAKT = 2
    N = 60

    def __init__(self):
        super().__init__()
        self.alt = None
        self.v = {k: [] for k in ("cpu", "ram", "rein", "raus", "temp")}
        self.fuehler = None

    def _sensoren(self):
        temp, luefter = [], []
        for h in glob.glob("/sys/class/hwmon/hwmon*"):
            n = _lies(h + "/name").strip()
            if n == "coretemp":
                temp.insert(0, sorted(glob.glob(h + "/temp*_input"))[:1])
            elif n in ("k10temp", "cpu_thermal"):
                temp.append(sorted(glob.glob(h + "/temp*_input"))[:1])
        for m in ("/sys/devices/platform/applesmc.*/", "/sys/class/hwmon/hwmon*/"):
            luefter = luefter or sorted(glob.glob(m + "fan*_input"))
        if not any(temp):
            temp = [sorted(glob.glob("/sys/class/thermal/thermal_zone*/temp"))[:1]]
        self.fuehler = ([p for t in temp for p in t][:1], luefter[:4])

    def fragen(self):
        if self.fuehler is None:
            self._sensoren()
        jetzt = time.monotonic()
        z = [int(x) for x in _lies("/proc/stat").split("\n", 1)[0].split()[1:9]]
        ges, leer = sum(z), z[3] + z[4]
        rein = raus = 0
        for l in _lies("/proc/net/dev").splitlines()[2:]:
            n, w = l.split(":", 1)
            n, w = n.strip(), w.split()
            if n != "lo" and not n.startswith(("veth", "docker", "br-", "virbr", "tun", "wg")):
                rein, raus = rein + int(w[0]), raus + int(w[8])
        mi = {l.split(":")[0]: int(l.split()[1]) * 1024 for l in _lies("/proc/meminfo").splitlines() if l}
        ram = 1 - mi.get("MemAvailable", 0) / max(1, mi.get("MemTotal", 1))
        d = {"cpu": 0.0, "ram": ram, "ram_gesamt": mi.get("MemTotal", 0), "ram_frei": mi.get("MemAvailable", 0),
             "auslagerung": mi.get("SwapTotal", 0) - mi.get("SwapFree", 0), "rein": 0.0, "raus": 0.0}
        if self.alt and jetzt - self.alt[0] < 30:
            dt = max(.1, jetzt - self.alt[0])
            d["cpu"] = max(0.0, min(1.0, 1 - (leer - self.alt[2]) / max(1, ges - self.alt[1])))
            d["rein"], d["raus"] = max(0, rein - self.alt[3]) / dt, max(0, raus - self.alt[4]) / dt
        elif self.alt is None:
            GLib.timeout_add(700, lambda: (self._dran() if self.hoerer else None, False)[1])   # gleich echte Werte zeigen
        self.alt = (jetzt, ges, leer, rein, raus)
        t = [int(_lies(p) or 0) / 1000 for p in self.fuehler[0]]
        d["temp"] = t[0] if t and t[0] > 0 else None
        d["luefter"] = [int(x) for x in (_lies(p).strip() for p in self.fuehler[1]) if x.isdigit()]
        d["last"] = _lies("/proc/loadavg").split()[:1]
        for k, liste in self.v.items():
            if d[k] is not None:
                liste.append(d[k])
                del liste[:-self.N]
        d["verlauf"] = self.v
        self.daten = d
        self.melden()


class Prozesse(Quelle):
    """die fünf Programme mit dem größten Hunger; alle 6 Sekunden, solange sichtbar"""
    TAKT = 6

    def __init__(self):
        super().__init__()
        self.alt = {}

    def fragen(self):
        neu, takt, uid = {}, os.sysconf("SC_CLK_TCK"), os.getuid()
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            try:
                if os.stat("/proc/" + pid).st_uid != uid:
                    continue
                with open("/proc/%s/stat" % pid) as f:
                    s = f.read()
                name, w = s[s.index("(") + 1:s.rindex(")")], s[s.rindex(")") + 2:].split()
                neu[pid] = (name, (int(w[11]) + int(w[12])) / takt, int(w[21]) * os.sysconf("SC_PAGE_SIZE"))
            except (OSError, ValueError, IndexError):
                continue
        jetzt = time.monotonic()
        summe = {}
        for pid, (name, zeit, ram) in neu.items():
            vor = self.alt.get(pid)
            anteil = (zeit - vor[1]) / max(.1, jetzt - self.wann) if vor and vor[0] == name else 0
            a, r = summe.get(name, (0, 0))
            summe[name] = (a + max(0, anteil), r + ram)
        self.alt, self.wann = neu, jetzt
        self.daten = sorted(((n, a, r) for n, (a, r) in summe.items()), key=lambda e: (-round(e[1], 2), -e[2]))[:8]
        self.melden()


class Platten(Quelle):
    TAKT = 60

    def fragen(self):
        aus, gesehen = [], set()
        for l in _lies("/proc/self/mounts").splitlines():
            t = l.split()
            if len(t) < 3 or not t[0].startswith("/dev/") or t[0] in gesehen or t[2] == "squashfs":
                continue
            ort = t[1].replace("\\040", " ")
            if ort != "/" and not ort.startswith(("/media/", "/run/media/", "/mnt/", "/home")):
                continue
            gesehen.add(t[0])
            try:
                s = os.statvfs(ort)
            except OSError:
                continue
            if s.f_blocks:
                aus.append({"name": _("Mac") if ort == "/" else os.path.basename(ort), "ort": ort,
                            "gesamt": s.f_blocks * s.f_frsize, "frei": s.f_bavail * s.f_frsize})
        aus.sort(key=lambda p: p["ort"] != "/")
        self.daten = aus or [{"name": _("Mac"), "ort": "/", "gesamt": 1, "frei": 1}]
        self.melden()


class WlanName(Quelle):
    TAKT = 20

    def fragen(self):
        ausgabe(["nmcli", "-t", "-e", "no", "-f", "TYPE,STATE,CONNECTION", "device"], self._da)

    def _da(self, text):
        d = {"art": "aus", "name": ""}
        for z in (text or "").splitlines():
            t = z.split(":", 2)
            if len(t) == 3 and t[1].startswith("connected") and t[0] in ("wifi", "ethernet"):
                d = {"art": "wlan" if t[0] == "wifi" else "kabel", "name": t[2]}
                if t[0] == "wifi":
                    break
        if d != self.daten:
            self.daten = d
            self.melden()


# ---------------------------------------------------------------- Batterien (UPower)
class Batterien(Quelle):
    ARTEN = {2: "laptop", 5: "mouse", 6: "keyboard", 8: "smartphone", 9: "music", 10: "tablet", 12: "gamepad-2", 17: "headphones",
             19: "headphones"}

    def start(self):
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        except GLib.Error:
            self.bus = None
            return
        self.ids = [self.bus.signal_subscribe("org.freedesktop.UPower", None, m, None, None, 0, self._etwas)
                    for m in ("PropertiesChanged", "DeviceAdded", "DeviceRemoved")]
        self.warten = 0
        self._holen()

    def stopp(self):
        for i in getattr(self, "ids", ()):
            self.bus.signal_unsubscribe(i)
        self.ids = ()

    def _etwas(self, *_a):
        if not self.warten:                     # mehrere Meldungen zusammenfassen
            self.warten = GLib.timeout_add(400, self._holen)

    def _holen(self):
        self.warten = 0
        self.bus.call("org.freedesktop.UPower", "/org/freedesktop/UPower", "org.freedesktop.UPower", "EnumerateDevices", None,
                      None, 0, 4000, None, self._liste)
        return False

    def _liste(self, bus, erg):
        try:
            pfade = bus.call_finish(erg).unpack()[0]
        except GLib.Error:
            self.daten = []
            self.melden()
            return
        aus, offen = [], [len(pfade)]

        def da(b, e, pfad):
            offen[0] -= 1
            try:
                w = b.call_finish(e).unpack()[0]
                if w.get("IsPresent") and w.get("Type") not in (0, 1) and not pfad.endswith("DisplayDevice"):
                    aus.append({"art": w["Type"], "name": w.get("Model") or "", "prozent": round(w.get("Percentage", 0)),
                                "laedt": w.get("State") in (1, 4), "strom": w.get("State") in (1, 4, 5),
                                "rest": w.get("TimeToEmpty") if w.get("State") == 2 else w.get("TimeToFull"),
                                "watt": w.get("EnergyRate", 0), "voll": w.get("EnergyFull", 0),
                                "neu": w.get("EnergyFullDesign", 0), "symbol": self.ARTEN.get(w["Type"], "battery")})
            except GLib.Error:
                pass
            if offen[0] <= 0:
                aus.sort(key=lambda g: (g["art"] != 2, g["name"]))
                for g in aus:
                    if g["art"] == 2:
                        g["name"] = _("Mac")
                if aus != self.daten:
                    self.daten = aus
                    self.melden()
        if not pfade:
            self.daten = []
            self.melden()
        for p in pfade:
            bus.call("org.freedesktop.UPower", p, "org.freedesktop.DBus.Properties", "GetAll",
                     GLib.Variant("(s)", ("org.freedesktop.UPower.Device",)), None, 0, 4000, None, da, p)


# ---------------------------------------------------------------- Musik (MPRIS)
class Musik(Quelle):
    PFAD, SPIELER = "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player"

    def start(self):
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.wer, self.werte, self.stelle = None, {}, (0, 0)
        self.ids = [self.bus.signal_subscribe(None, "org.freedesktop.DBus.Properties", "PropertiesChanged", self.PFAD, None, 0,
                                              lambda *_a: self._suchen()),
                    self.bus.signal_subscribe(None, self.SPIELER, "Seeked", self.PFAD, None, 0, lambda *_a: self._suchen()),
                    self.bus.signal_subscribe("org.freedesktop.DBus", "org.freedesktop.DBus", "NameOwnerChanged",
                                              "/org/freedesktop/DBus", "org.mpris.MediaPlayer2",
                                              Gio.DBusSignalFlags.MATCH_ARG0_NAMESPACE, lambda *_a: self._suchen())]
        self._suchen()

    def stopp(self):
        for i in self.ids:
            self.bus.signal_unsubscribe(i)

    def _suchen(self):
        self.bus.call("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListNames", None, None, 0, 3000,
                      None, self._namen)

    def _namen(self, bus, erg):
        try:
            namen = [n for n in bus.call_finish(erg).unpack()[0] if n.startswith("org.mpris.MediaPlayer2.")
                     and not n.endswith("playerctld")]
        except GLib.Error:
            return
        if not namen:
            self._setzen(None)
            return
        offen, aus = [len(namen)], []

        def da(b, e, name):
            offen[0] -= 1
            try:
                w = b.call_finish(e).unpack()[0]
                aus.append((name, w))
            except GLib.Error:
                pass
            if offen[0] <= 0:
                rang = {"Playing": 0, "Paused": 1}
                aus.sort(key=lambda a: (rang.get(a[1].get("PlaybackStatus"), 2), a[0] != self.wer))
                self._setzen(aus[0] if aus else None)
        for n in namen:
            bus.call(n, self.PFAD, "org.freedesktop.DBus.Properties", "GetAll", GLib.Variant("(s)", (self.SPIELER,)), None, 0,
                     3000, None, da, n)

    def _setzen(self, a):
        if a is None or not (a[1].get("Metadata") or {}):
            self.wer = a[0] if a else None
            if self.daten is not None:
                self.daten = None
                self.melden()
            return
        self.wer, w = a
        m = w.get("Metadata") or {}
        kuenstler = m.get("xesam:artist") or []
        self.daten = {"titel": str(m.get("xesam:title") or _("Unbekannter Titel")),
                      "von": ", ".join(kuenstler) if isinstance(kuenstler, (list, tuple)) else str(kuenstler),
                      "album": str(m.get("xesam:album") or ""), "bild": str(m.get("mpris:artUrl") or ""),
                      "laenge": int(m.get("mpris:length") or 0) / 1e6, "spielt": w.get("PlaybackStatus") == "Playing",
                      "stelle": int(w.get("Position") or 0) / 1e6, "seit": time.monotonic(), "spur": str(m.get("mpris:trackid") or ""),
                      "tempo": float(w.get("Rate") or 1), "springen": bool(w.get("CanSeek"))}
        self.melden()

    def jetzt(self):
        d = self.daten
        s = d["stelle"] + ((time.monotonic() - d["seit"]) * d["tempo"] if d["spielt"] else 0)
        return min(s, d["laenge"]) if d["laenge"] else s

    def tun(self, was, *werte):
        if self.wer:
            self.bus.call(self.wer, self.PFAD, self.SPIELER, was, GLib.Variant(*werte) if werte else None, None, 0, 3000, None,
                          None)

    def zeigen(self):
        if self.wer:
            self.bus.call(self.wer, self.PFAD, "org.mpris.MediaPlayer2", "Raise", None, None, 0, 3000, None, None)

    def springen(self, anteil):
        d = self.daten
        if d and d["springen"] and d["laenge"]:
            self.tun("SetPosition", "(ox)", (d["spur"] or "/", int(anteil * d["laenge"] * 1e6)))
            d["stelle"], d["seit"] = anteil * d["laenge"], time.monotonic()


# ---------------------------------------------------------------- Dateien beobachten
class DateiQuelle(Quelle):
    """liest neu, sobald sich die Datei oder der Ordner ändert"""

    def pfad(self):
        raise NotImplementedError

    def start(self):
        self.waechter, self.warten = None, 0
        try:
            f = Gio.File.new_for_path(self.pfad())
            self.waechter = (f.monitor_directory if os.path.isdir(self.pfad()) else f.monitor_file)(
                Gio.FileMonitorFlags.WATCH_MOVES, None)
            self.waechter.connect("changed", self._etwas)
        except GLib.Error:
            pass
        self._neu()

    def stopp(self):
        if self.waechter:
            self.waechter.cancel()

    def _etwas(self, *_a):
        if not self.warten:
            self.warten = GLib.timeout_add(250, self._neu)

    def _neu(self):
        self.warten = 0
        self.daten = self.lesen()
        self.melden()
        return False


class Kalenderdaten(DateiQuelle):
    """Termine und Aufgaben aus der Kalender-App (boskoop-kalender schreibt die Datei, siehe dort)"""

    def pfad(self):
        return os.path.join(CACHE, "kalender", "termine.json")

    def lesen(self):
        from datetime import date, datetime, timedelta
        d = json_lesen(self.pfad())
        if not isinstance(d, dict) or not d.get("kalender"):
            return None
        arten = {k.get("id"): k.get("art", "termine") for k in d["kalender"] if isinstance(k, dict)}
        aus = {"termine": [], "aufgaben": [], "namen": {k.get("id"): k.get("name", "") for k in d["kalender"]
                                                        if isinstance(k, dict)}}
        for t in d.get("termine") or []:
            try:
                if t.get("status") == "abgesagt":
                    continue
                if t.get("ganztags"):
                    a, e = date.fromisoformat(t["beginn"][:10]), date.fromisoformat(t["ende"][:10])
                    von, bis = datetime.combine(a, datetime.min.time()), datetime.combine(max(e, a + timedelta(days=1)),
                                                                                         datetime.min.time())
                else:
                    von = datetime.fromisoformat(t["beginn"]).astimezone().replace(tzinfo=None)
                    bis = datetime.fromisoformat(t["ende"]).astimezone().replace(tzinfo=None)
                farbe = t.get("farbe") or ""
                aus["termine"].append({"id": str(t.get("id", "")), "titel": str(t.get("titel") or _("Ohne Titel")), "von": von,
                                       "bis": bis, "ganztags": bool(t.get("ganztags")), "ort": str(t.get("ort") or ""),
                                       "farbe": farbe if re.fullmatch("#[0-9a-fA-F]{6}", farbe) else "#ff9500",
                                       "link": str(t.get("link") or ""), "art": arten.get(t.get("kalender"), "termine"),
                                       "kalender": t.get("kalender")})
            except (KeyError, TypeError, ValueError):
                continue
        for a in d.get("aufgaben") or []:
            try:
                farbe = a.get("farbe") or ""
                aus["aufgaben"].append({"id": str(a["id"]), "titel": str(a["titel"]), "erledigt": bool(a.get("erledigt")),
                                        "faellig": date.fromisoformat(a["faellig"][:10]) if a.get("faellig") else None,
                                        "farbe": farbe if re.fullmatch("#[0-9a-fA-F]{6}", farbe) else "#0a84ff"})
            except (KeyError, TypeError, ValueError):
                continue
        return aus


class Erinnerungen(DateiQuelle):
    """dieselbe Liste wie in der Mitteilungszentrale: eine Zeile je Erinnerung"""

    def pfad(self):
        return os.path.join(DATEN, "erinnerungen.txt")

    def lesen(self):
        try:
            with open(self.pfad(), encoding="utf-8") as f:
                return [z for z in f.read().split("\n") if z.strip()]
        except (OSError, UnicodeDecodeError):
            return []

    def _schreiben(self, zeilen):
        try:
            os.makedirs(DATEN, exist_ok=True)
            with open(self.pfad() + ".neu", "w", encoding="utf-8") as f:
                f.write("".join(z + "\n" for z in zeilen))
            os.replace(self.pfad() + ".neu", self.pfad())
        except OSError as e:
            print("fensterbrett: %s" % e, file=sys.stderr)
        self.daten = self.lesen()
        self.melden()

    def dazu(self, text):
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            self._schreiben(self.lesen() + [text])

    def weg(self, text):
        z = self.lesen()
        if text in z:
            z.remove(text)
            self._schreiben(z)


def dokumente():
    return GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS) or HEIM


class Notizen(DateiQuelle):
    """die neuesten Notizen aus dem Zettelkasten"""

    def pfad(self):
        e = json_lesen(os.path.join(KONF, "notizen.json"), {})
        ordner = e.get("ordner") if isinstance(e, dict) else None
        return ordner if ordner and os.path.isdir(ordner) else os.path.join(dokumente(), "Zettelkasten")

    def lesen(self):
        wurzel, aus = self.pfad(), []
        for ort, ordner, dateien in os.walk(wurzel):
            ordner[:] = [o for o in ordner if not o.startswith(".") and o != "Anhänge"]
            if ort.count(os.sep) - wurzel.count(os.sep) >= 3:
                ordner[:] = []
            for d in dateien:
                if d.endswith(".md") and not d.startswith("."):
                    p = os.path.join(ort, d)
                    try:
                        aus.append((os.path.getmtime(p), p))
                    except OSError:
                        pass
        aus.sort(reverse=True)
        erg = []
        for zeit, p in aus[:12]:
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    text = f.read(3000)
            except OSError:
                continue
            text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
            zeilen = []
            for z in text.splitlines():
                z = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", z)
                z = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", z)
                z = re.sub(r"^\s*(#+|[-*+]|\d+\.|>)\s+", "", z)
                haken = re.match(r"\[([ xX])\]\s+(.*)", z)
                z = ("☑ " if haken and haken[1] != " " else "☐ ") + haken[2] if haken else z
                z = re.sub(r"\*\*|__|~~|`|</?u>", "", z).strip()
                if z:
                    zeilen.append(z)
            titel = os.path.basename(p)[:-3]
            if zeilen and (zeilen[0] == titel or text.lstrip().startswith("#")):
                titel = zeilen.pop(0)
            erg.append({"titel": titel, "text": zeilen[:14], "datei": p, "zeit": zeit})
        return erg


class Zuletzt(Quelle):
    """zuletzt benutzte Dateien (Liste des Systems)"""

    def start(self):
        self.m = Gtk.RecentManager.get_default()
        self.id = self.m.connect("changed", lambda *_a: self._neu())
        self._neu()

    def stopp(self):
        self.m.disconnect(self.id)

    def _neu(self):
        aus = []
        for i in sorted(self.m.get_items(), key=lambda i: -i.get_modified()):
            if i.is_local() and i.exists() and not i.get_private_hint():
                pfad = i.get_uri_display()
                if pfad and os.path.isfile(pfad):
                    aus.append({"name": i.get_display_name(), "pfad": pfad, "art": i.get_mime_type(), "zeit": i.get_modified()})
            if len(aus) >= 12:
                break
        self.daten = aus
        self.melden()


class Ordnerinhalt(DateiQuelle):
    def __init__(self, ordner):
        super().__init__(ordner)
        self.ordner = ordner

    def pfad(self):
        return self.ordner

    def lesen(self):
        aus = []
        try:
            with os.scandir(self.ordner) as it:
                for e in it:
                    if not e.name.startswith(".") and not e.name.endswith((".part", ".crdownload")):
                        try:
                            aus.append({"name": e.name, "pfad": e.path, "ordner": e.is_dir(), "zeit": e.stat().st_mtime,
                                        "art": "inode/directory" if e.is_dir() else Gio.content_type_guess(e.name, None)[0]})
                        except OSError:
                            pass
        except OSError:
            return None
        aus.sort(key=lambda d: -d["zeit"])
        return aus[:12]


# ---------------------------------------------------------------- Bildschirmzeit (aus dem Anmelde-Protokoll)
class Bildschirmzeit(Quelle):
    TAKT = 300

    def fragen(self):
        ausgabe(["last", "--time-format", "iso", "-s", "-7days", GLib.get_user_name()], self._da)

    def _da(self, text):
        self.daten = nutzung(text or "", GLib.get_user_name())
        self.melden()


def nutzung(text, name, tage=7, jetzt=None):
    """Minuten je Tag, heute zuletzt (wie Systemeinstellungen > Bildschirmzeit)"""
    from datetime import datetime, timedelta
    jetzt = jetzt or datetime.now().astimezone()
    heute = jetzt.replace(hour=0, minute=0, second=0, microsecond=0)
    zeiten = []
    for z in text.splitlines():
        if not z.startswith(name + " ") or "system boot" in z:
            continue
        t = re.findall(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:?\d\d", z)
        try:
            von = datetime.fromisoformat(t[0])
            bis = datetime.fromisoformat(t[1]) if len(t) > 1 else (jetzt if "still logged in" in z else None)
        except (ValueError, IndexError):
            continue
        if bis:
            zeiten.append((von, bis))
    zeiten.sort()
    ganz = []                               # überlappende Sitzungen nur einmal zählen
    for von, bis in zeiten:
        if ganz and von <= ganz[-1][1]:
            ganz[-1][1] = max(ganz[-1][1], bis)
        else:
            ganz.append([von, bis])
    aus = []
    for i in range(tage):
        a = heute - timedelta(days=tage - 1 - i)
        e = a + timedelta(days=1)
        aus.append(sum(max(0, (min(b, e) - max(v, a)).total_seconds()) for v, b in ganz) / 60)
    return aus
