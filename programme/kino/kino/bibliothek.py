"""Was es zu sehen und zu hören gibt: Ordner Videos, Musik, Bilder, angesteckte Platten und verbundene Server, dazu die
Mediathek von Rhythmbox (Interpreten, Alben, Wiedergabelisten). Läuft in einem Hintergrund-Faden, ohne GTK."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET
from collections import namedtuple

from gi.repository import GLib

FILM = {".mp4", ".m4v", ".mov", ".mkv", ".avi", ".mpg", ".mpeg", ".webm", ".wmv", ".flv", ".ts", ".m2ts", ".mts",
        ".vob", ".ogv", ".3gp", ".divx", ".asf", ".dv", ".rmvb"}
MUSIK = {".mp3", ".m4a", ".aac", ".flac", ".ogg", ".oga", ".opus", ".wav", ".aif", ".aiff", ".wma", ".alac", ".ape",
         ".mpc", ".m4b"}
BILD = {".jpg", ".jpeg", ".jpe", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".heic", ".heif", ".avif"}
ARTEN = {"film": FILM, "musik": MUSIK, "foto": BILD}
CACHE = os.path.join(GLib.get_user_cache_dir(), "boskoop", "kino")
STAND = os.path.join(GLib.get_user_data_dir(), "boskoop", "kino.json")

Titel = namedtuple("Titel", "pfad titel kuenstler album nr dauer album_kuenstler")
# Pakete, die auf der Platte wie Ordner aussehen (Mediatheken von Apple, Programme): nicht hineinschauen
PAKETE = (".app", ".photoslibrary", ".photolibrary", ".fcpbundle", ".imovielibrary", ".tvlibrary", ".musiclibrary",
          ".itlp", ".lrdata", ".backupdb")


def zahlenrichtig(text):
    """Folge 2 vor Folge 10, Ä bei A"""
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return [(0, int(t), "") if t.isdigit() else (1, 0, t.casefold()) for t in re.split(r"(\d+)", text) if t]


def schoen(name, film=False):
    """Dateiname -> Titel: "Der.dritte.Mann.1949.1080p.BluRay.x264" wird zu "Der dritte Mann (1949)"."""
    t = os.path.splitext(name)[0]
    t = t.encode("utf-8", "surrogateescape").decode("utf-8", "replace")
    roh = " " not in t                 # so heißen Dateien aus dem Netz, nicht die eigenen
    if roh:
        t = re.sub(r"[._]+", " ", t)
    if film:
        k = re.search(r"[\s([]+(\d{3,4}[pi]|x26[45]|h ?26[45]|hevc|xvid|divx|blu-?ray|bdrip|brrip|dvd-?rip|web-?dl|"
                      r"webrip|hdtv|4k|uhd)\b", t, re.I)
        if k and k.start() > 1:
            t, roh = t[:k.start()], True
        if roh:
            t = re.sub(r"^(.{2,}?)[\s(\[]+((?:19|20)\d\d)[)\]]?\s*$", r"\1 (\2)", t)
    return t.strip(" -_") or name


def _art(name, endungen):
    return os.path.splitext(name)[1].lower() in endungen


def _lesen(pfad):
    """(Ordner, Dateien) ohne Verstecktes; leer, wenn der Ordner weg oder gesperrt ist."""
    ordner, dateien = [], []
    try:
        with os.scandir(pfad) as es:
            for e in es:
                if e.name.startswith((".", "$RECYCLE", "System Volume Information")):
                    continue
                try:
                    if e.is_dir():
                        if not e.name.lower().endswith(PAKETE):
                            ordner.append(e.path)
                    else:
                        dateien.append(e.path)
                except OSError:
                    pass
    except OSError:
        pass
    return ordner, dateien


def enthaelt(pfad, art, tiefe=4, zeit=1.5):
    """Liegt irgendwo darin etwas Passendes? Bei sehr großen Ordnern im Zweifel ja."""
    ende = time.monotonic() + zeit
    ebene = [pfad]
    while ebene and tiefe >= 0:
        naechste = []
        for p in ebene:
            if time.monotonic() > ende:
                return True
            o, d = _lesen(p)
            if any(_art(x, ARTEN[art]) for x in d):
                return True
            naechste += [x for x in o if not os.path.islink(x)]
        ebene, tiefe = naechste, tiefe - 1
    return False


def inhalt(pfad, art):
    """(Unterordner mit Passendem, passende Dateien), beide sortiert wie in der Spürnase."""
    o, d = _lesen(pfad)
    o = sorted((x for x in o if enthaelt(x, art)), key=lambda x: zahlenrichtig(os.path.basename(x)))
    d = sorted((x for x in d if _art(x, ARTEN[art])), key=lambda x: zahlenrichtig(os.path.basename(x)))
    return o, d


def alle(pfade, art, grenze=20000):
    """Alle passenden Dateien darin, Ordner für Ordner sortiert."""
    aus, gesehen = [], set()

    def geh(p, tiefe):
        try:
            k = os.stat(p)
        except OSError:
            return
        if (k.st_dev, k.st_ino) in gesehen or tiefe > 12 or len(aus) >= grenze:
            return
        gesehen.add((k.st_dev, k.st_ino))
        o, d = _lesen(p)
        aus.extend(sorted((x for x in d if _art(x, ARTEN[art])), key=lambda x: zahlenrichtig(os.path.basename(x))))
        for x in sorted(o, key=lambda x: zahlenrichtig(os.path.basename(x))):
            geh(x, tiefe + 1)
    for p in pfade:
        geh(p, 0)
    return aus[:grenze]


def eigener_ordner(art):
    d = {"film": GLib.UserDirectory.DIRECTORY_VIDEOS, "musik": GLib.UserDirectory.DIRECTORY_MUSIC,
         "foto": GLib.UserDirectory.DIRECTORY_PICTURES, "downloads": GLib.UserDirectory.DIRECTORY_DOWNLOAD}[art]
    p = GLib.get_user_special_dir(d)
    return p if p and os.path.realpath(p) != os.path.realpath(os.path.expanduser("~")) and os.path.isdir(p) else None


def platten():
    """[(Name, Pfad)]: angesteckte Sticks und Platten, verbundene Server (Spürnase > Netzwerk)."""
    aus = []
    name = GLib.get_user_name()
    for wurzel in ("/media/" + name, "/run/media/" + name):
        for p in _lesen(wurzel)[0]:
            if os.path.ismount(p):
                aus.append((os.path.basename(p), p))
    for p in _lesen(os.path.join(GLib.get_user_runtime_dir(), "gvfs"))[0]:
        n = os.path.basename(p)
        if n.startswith(("smb-share", "afp-volume", "nfs", "sftp", "dav")):
            m = re.search(r"(?:share|volume)=([^,]+)", n) or re.search(r"host=([^,]+)", n)
            aus.append((urllib.parse.unquote(m.group(1)) if m else n, p))
    return sorted(aus, key=lambda x: zahlenrichtig(x[0]))


# ------------------------------------------------------------------ Rhythmbox
def _pfad(uri):
    if not uri or not uri.startswith("file://"):
        return None
    return os.fsdecode(urllib.parse.unquote_to_bytes(uri[7:]))


def rhythmbox(ordner=None):
    """{"titel": [Titel], "listen": [(Name, [Titel])]} aus der Mediathek des Musikprogramms; leer, wenn es keine gibt."""
    ordner = ordner or os.path.join(GLib.get_user_data_dir(), "rhythmbox")
    titel = []
    try:
        for _e, el in ET.iterparse(os.path.join(ordner, "rhythmdb.xml")):
            if el.tag != "entry":
                continue
            w = {k.tag: (k.text or "").strip() for k in el}
            art = el.get("type")
            el.clear()
            p = _pfad(w.get("location"))
            if art != "song" or not p or w.get("hidden") == "1":
                continue

            def z(k):
                return int(w[k]) if w.get(k, "").isdigit() else 0
            titel.append(Titel(p, w.get("title") or schoen(os.path.basename(p)), _bekannt(w.get("artist")),
                               _bekannt(w.get("album")), z("disc-number") * 1000 + z("track-number"), z("duration"),
                               _bekannt(w.get("album-artist")) or _bekannt(w.get("artist"))))
    except (OSError, ET.ParseError):
        pass
    listen = []
    if titel:
        nach_pfad = {t.pfad: t for t in titel}
        try:
            for l in ET.parse(os.path.join(ordner, "playlists.xml")).getroot():
                if l.get("type") == "static":
                    ts = [nach_pfad[p] for p in (_pfad(x.text) for x in l.findall("location")) if p in nach_pfad]
                    if ts:
                        listen.append((l.get("name") or "?", ts))
        except (OSError, ET.ParseError):
            pass
    return {"titel": titel, "listen": listen}


def _bekannt(t):
    return "" if not t or t in ("Unbekannt", "Unknown") else t


def _wort(t):
    """The Beatles steht unter B, wie am iPod."""
    return zahlenrichtig(re.sub(r"^(the|die|der|das)\s+", "", t, flags=re.I) if t else "\uffff")


def gruppen(titel, feld):
    """[(Name, [Titel])], sortiert; Alben in der Reihenfolge der CD. Gleichnamige Alben ("Greatest Hits") verschiedener
    Interpreten bleiben getrennt."""
    g = {}
    for t in titel:
        name = getattr(t, feld)
        g.setdefault((name, t.album_kuenstler) if feld == "album" else (name, ""), []).append(t)
    for ts in g.values():
        ts.sort(key=(lambda t: (t.nr, zahlenrichtig(t.titel))) if feld == "album"
                else (lambda t: (_wort(t.album), t.nr, zahlenrichtig(t.titel))))
    return [(k[0], ts) for k, ts in sorted(g.items(), key=lambda x: (_wort(x[0][0]), _wort(x[0][1])))]


def aus_dateien(pfade):
    return [Titel(p, schoen(os.path.basename(p)), "", os.path.basename(os.path.dirname(p)), 0, 0, "") for p in pfade]


# ------------------------------------------------------------------ Weiterschauen
class Stand:
    """Wo man in welchem Film war."""

    def __init__(self, datei=STAND):
        self.datei = datei
        try:
            with open(datei) as f:
                self.d = json.load(f)
            if not isinstance(self.d, dict):
                self.d = {}
        except (OSError, ValueError):
            self.d = {}

    def holen(self, pfad):
        """(Sekunde, Länge) oder None"""
        w = self.d.get(pfad)
        try:
            return (float(w["bei"]), float(w["von"])) if w else None
        except (KeyError, TypeError, ValueError):
            return None

    def setzen(self, pfad, bei, von):
        k = pfad
        if von <= 0:
            return
        # Vorspann: lohnt nicht. Abspann (letzte 5 %, höchstens 5 Minuten): gesehen.
        if bei < 60 or bei > von - min(300, von * 0.05):
            if k not in self.d:
                return
            del self.d[k]
        else:
            self.d[k] = {"bei": round(bei, 1), "von": round(von, 1), "wann": int(time.time())}
            if len(self.d) > 300:
                for alt in sorted(self.d, key=lambda x: self.d[x].get("wann", 0))[:-300]:
                    del self.d[alt]
        self._sichern()

    def angefangen(self, n=8):
        nach = sorted(self.d.items(), key=lambda x: -x[1].get("wann", 0) if isinstance(x[1], dict) else 0)
        return [k for k, _w in nach if os.path.exists(k)][:n]

    def _sichern(self):
        try:
            os.makedirs(os.path.dirname(self.datei), exist_ok=True)
            neu = self.datei + ".neu"
            with open(neu, "w") as f:
                json.dump(self.d, f)
            os.replace(neu, self.datei)
        except OSError:
            pass


# ------------------------------------------------------------------ Bilder zu Filmen und Alben
_ffmpeg = threading.Lock()          # immer nur ein Bild auf einmal: alte Macs sollen nicht schwitzen


def _nebenan(ordner, namen):
    """Bilddatei im selben Ordner, Groß- und Kleinschreibung egal."""
    da = {os.path.basename(x).lower(): x for x in _lesen(ordner)[1]}
    for n in namen:
        for e in (".jpg", ".jpeg", ".png", ".webp"):
            if n.lower() + e in da:
                return da[n.lower() + e]
    return None


def _merkname(pfad):
    try:
        k = os.stat(pfad)
    except OSError:
        return None
    m = hashlib.sha1(("%s|%d|%d" % (pfad, k.st_mtime_ns, k.st_size)).encode("utf-8", "surrogateescape")).hexdigest()
    return os.path.join(CACHE, m + ".jpg")


def _rechnen(ziel, *versuche):
    """ffmpeg-Aufrufe der Reihe nach, bis ein Bild da ist. Kein Bild möglich: leere Datei merkt sich das."""
    if not shutil.which("ffmpeg"):
        return None
    os.makedirs(CACHE, exist_ok=True)
    tmp = ziel + ".%d.jpg" % os.getpid()
    with _ffmpeg:
        for v in versuche:
            try:
                subprocess.run(["nice", "-n", "15", "ffmpeg", "-nostdin", "-v", "quiet", "-y", "-threads", "1", *v,
                                "-frames:v", "1", "-q:v", "4", tmp], timeout=30, stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except (OSError, subprocess.TimeoutExpired):
                pass
            if os.path.exists(tmp) and os.path.getsize(tmp):
                os.replace(tmp, ziel)
                return ziel
    try:
        os.path.exists(tmp) and os.unlink(tmp)
        open(ziel, "w").close()
    except OSError:
        pass
    return None


def filmbild(pfad):
    ordner, name = os.path.split(pfad)
    daneben = _nebenan(ordner, [os.path.splitext(name)[0], os.path.splitext(name)[0] + "-poster"])
    if daneben:
        return daneben
    ziel = _merkname(pfad)
    if not ziel:
        return None
    if os.path.exists(ziel):
        return ziel if os.path.getsize(ziel) else None
    f = "scale='min(960,iw)':-2"
    return _rechnen(ziel, *(["-ss", s, "-i", "file:" + pfad, "-an", "-sn", "-vf", f] for s in ("120", "20", "0")))


def cover(pfad):
    """Albumbild: aus dem Ordner oder aus der Datei selbst."""
    daneben = _nebenan(os.path.dirname(pfad), ["cover", "folder", "front", "album", "albumart"])
    if daneben:
        return daneben
    ziel = _merkname(pfad)
    if not ziel:
        return None
    if os.path.exists(ziel):
        return ziel if os.path.getsize(ziel) else None
    return _rechnen(ziel, ["-i", "file:" + pfad, "-an", "-vf", "scale='min(960,iw)':-2"])


def ordnerbild(pfad, art):
    """Ein Bild für einen Ordner: Poster darin, sonst das erste Foto, der erste Film oder das erste Cover."""
    p = _nebenan(pfad, ["poster", "folder", "cover"])
    if p:
        return p
    erste = alle([pfad], art, grenze=1)
    if not erste:
        return None
    return erste[0] if art == "foto" else filmbild(erste[0]) if art == "film" else cover(erste[0])


def aufraeumen(behalten=400):
    """Alte Vorschaubilder wegwerfen (nur eigene, nur aus dem eigenen Zwischenspeicher)."""
    try:
        ds = [os.path.join(CACHE, n) for n in os.listdir(CACHE) if n.endswith(".jpg")]
        for p in sorted(ds, key=os.path.getmtime)[:-behalten]:
            os.unlink(p)
    except OSError:
        pass
