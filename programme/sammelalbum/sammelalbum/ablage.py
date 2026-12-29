"""Wo die Seiten des Sammelalbums liegen: ein ganz normaler Ordner „Dokumente/Sammelalbum“, kein verstecktes Archiv.

Jede Seite ist eine Datei: Text als .txt, Bild als Bilddatei, Link als .desktop-Verknüpfung (dieselbe Art, die beim
Ziehen eines Links auf den Schreibtisch entsteht). Es gibt keine Liste daneben, die kaputtgehen könnte: Reihenfolge
ist das Änderungsdatum, die Webseite zu einem Text steht im Dateiattribut user.xdg.origin.url. Was man in der Spürnase
in den Ordner legt, ist also auch im Album. Dieses Modul kommt ohne GTK aus (die Lupe legt damit Text ab).
"""
import json
import os
import re
import subprocess
import time
import urllib.parse

from .text import _

KONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "boskoop",
                      "sammelalbum.json")
TEXT = (".txt", ".md")
BILD = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".svg", ".heic", ".heif", ".avif")
LINK = (".desktop", ".url")
HERKUNFT = "user.xdg.origin.url"
TEXT_MAX = 5 * 1024 * 1024
WEB = ("http", "https", "mailto")


class Einstellungen:
    def __init__(self):
        try:
            with open(KONFIG, encoding="utf-8") as d:
                self.w = json.load(d)
        except (OSError, ValueError):
            self.w = {}
        if not isinstance(self.w, dict):
            self.w = {}

    def get(self, k, vorgabe=None):
        return self.w.get(k, vorgabe)

    def set(self, k, v):
        if self.w.get(k) == v:
            return
        self.w[k] = v
        try:
            os.makedirs(os.path.dirname(KONFIG), exist_ok=True)
            with open(KONFIG + ".neu", "w", encoding="utf-8") as d:
                json.dump(self.w, d)
            os.replace(KONFIG + ".neu", KONFIG)
        except OSError:
            pass


def ordner(einst=None):
    """Beim ersten Mal gemerkt, damit ein Wechsel der Sprache das Album nicht verschwinden lässt."""
    einst = einst or Einstellungen()
    o = einst.get("ordner")
    if not o:
        try:
            dok = subprocess.run(["xdg-user-dir", "DOCUMENTS"], capture_output=True, text=True,
                                 timeout=5).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            dok = ""
        o = os.path.join(dok or os.path.expanduser("~"), _("Sammelalbum"))
        einst.set("ordner", o)
    os.makedirs(o, exist_ok=True)
    return o


def web_adresse(text):
    """Die Adresse, wenn der Text genau eine Web- oder Mailadresse ist, sonst None."""
    t = text.strip()
    if not t or re.search(r"[\s\x00-\x1f]", t):
        return None
    try:
        u = urllib.parse.urlsplit(t)
    except ValueError:
        return None
    if u.scheme.lower() in ("http", "https") and u.netloc or u.scheme.lower() == "mailto" and "@" in u.path:
        return t
    return None


# ---------------------------------------------------------------- Dateinamen
def sauber(name, vorgabe):
    """Aus einer Textzeile oder einem Seitentitel ein Dateiname, höchstens 60 Zeichen."""
    n = re.sub(r"[/\\:*?\"<>|\x00-\x1f\x7f]", " ", name)
    n = re.sub(r"\s+", " ", n).strip().lstrip(".").strip()
    if len(n) > 60:
        n = (n[:60].rsplit(" ", 1)[0] if " " in n[30:60] else n[:60]).rstrip(" ,;-")
    while len(n.encode("utf-8")) > 180:
        n = n[:-1]
    return n.rstrip(". ") or vorgabe


def anlegen(verzeichnis, stamm, endung, daten):
    """Neue Datei, überschreibt nie etwas. Geht etwas schief (Platte voll), bleibt nichts Halbes liegen."""
    n = 1
    while True:
        p = os.path.join(verzeichnis, stamm + (" %d" % n if n > 1 else "") + endung)
        try:
            fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
            break
        except FileExistsError:
            n += 1
    try:
        with os.fdopen(fd, "wb") as d:
            d.write(daten)
    except OSError:
        os.remove(p)
        raise
    return p


def _herkunft_merken(pfad, url):
    if url and web_adresse(url):
        try:
            os.setxattr(pfad, HERKUNFT, url.encode("utf-8")[:2000])
        except OSError:
            pass


# ---------------------------------------------------------------- Ablegen
def text_ablegen(text, quelle=None):
    """Text ablegen; ist er nur eine Webadresse, wird es ein Link. Gibt den Pfad zurück, None bei leerem Text."""
    text = text.replace("\0", "")
    if not text.strip():
        return None
    url = web_adresse(text)
    if url:
        return link_ablegen(url)
    erste = next(z for z in text.splitlines() if z.strip())
    p = anlegen(ordner(), sauber(erste, _("Text")), ".txt", text.encode("utf-8", "replace"))
    _herkunft_merken(p, quelle)
    return p


def link_inhalt(url, titel):
    def maske(s):
        return s.replace("\\", "\\\\").replace("\n", " ").replace("\r", " ").replace("\t", " ")
    return ("[Desktop Entry]\nVersion=1.0\nType=Link\nName=%s\nIcon=web-browser\nURL=%s\n"
            % (maske(titel), maske(url))).encode("utf-8")


def link_ablegen(url, titel=None):
    titel = re.sub(r"\s+", " ", titel or "").strip()
    if not titel or titel == url:
        titel = kurz_adresse(url)
    return anlegen(ordner(), sauber(titel, _("Link")), ".desktop", link_inhalt(url, titel))


def bild_ablegen(daten, endung, name=None, quelle=None):
    stamm = sauber(name or "", "") or time.strftime(_("Bild %Y-%m-%d um %H.%M.%S"))
    p = anlegen(ordner(), stamm, endung, daten)
    _herkunft_merken(p, quelle)
    return p


def art_von(name):
    e = os.path.splitext(name)[1].lower()
    return "text" if e in TEXT else "bild" if e in BILD else "link" if e in LINK else None


def datei_ablegen(pfad):
    """Eine Datei ins Album kopieren. None, wenn es weder Text noch Bild noch Link ist."""
    name = os.path.basename(pfad)
    art = art_von(name)
    if not art or not os.path.isfile(pfad):
        return None
    if art == "link":
        url, titel = link_lesen(pfad)
        return link_ablegen(url, titel) if url else None
    if art == "text" and os.path.getsize(pfad) > TEXT_MAX:
        return None
    with open(pfad, "rb") as d:
        daten = d.read()
    stamm, endung = os.path.splitext(name)
    return anlegen(ordner(), sauber(stamm, _("Text") if art == "text" else _("Bild")), endung.lower(), daten)


# ---------------------------------------------------------------- Lesen
def kurz_adresse(url):
    u = urllib.parse.urlsplit(url)
    if u.scheme.lower() == "mailto":
        return urllib.parse.unquote(u.path)
    return (u.hostname or url).removeprefix("www.") + (u.path if len(u.path) > 1 else "")


def link_lesen(pfad):
    """(Adresse, Titel); (None, …) bei Programmstartern und allem, was keine Web- oder Mailadresse ist."""
    url = titel = None
    try:
        with open(pfad, encoding="utf-8", errors="replace") as d:
            for z in d.read(65536).splitlines():
                k, gleich, w = z.partition("=")
                k = k.strip()
                if gleich and k == "URL" and url is None:
                    url = web_adresse(w.replace("\\\\", "\\"))
                elif gleich and k == "Name" and titel is None:
                    titel = w.strip().replace("\\\\", "\\")
    except OSError:
        pass
    return url, titel or os.path.splitext(os.path.basename(pfad))[0]


def text_lesen(pfad, hoechstens=TEXT_MAX):
    try:
        with open(pfad, "rb") as d:
            return d.read(hoechstens).decode("utf-8", "ignore" if hoechstens < TEXT_MAX else "replace")
    except OSError:
        return ""


class Seite:
    def __init__(self, pfad, art, zeit):
        self.pfad, self.art, self.zeit = pfad, art, zeit
        self.url = None
        self.titel = os.path.splitext(os.path.basename(pfad))[0]
        self._suche = None

    @property
    def schluessel(self):
        return self.pfad, self.zeit

    def quelle(self):
        try:
            return web_adresse(os.getxattr(self.pfad, HERKUNFT).decode("utf-8", "replace"))
        except OSError:
            return None

    def passt(self, frage):
        if self._suche is None:
            inhalt = text_lesen(self.pfad, 200000) if self.art == "text" else self.url or ""
            self._suche = "\n".join((self.titel, inhalt, self.quelle() or "")).casefold()
        return all(w in self._suche for w in frage.casefold().split())


def seiten(verzeichnis, bekannt=None):
    """Alle Seiten, neueste zuerst. bekannt = {schluessel: Seite} vom letzten Mal, spart das erneute Lesen."""
    bekannt = bekannt or {}
    liste = []
    try:
        eintraege = list(os.scandir(verzeichnis))
    except OSError:
        return []
    for e in eintraege:
        art = art_von(e.name)
        if not art or e.name.startswith("."):
            continue
        try:
            if not e.is_file():
                continue
            zeit = e.stat().st_mtime_ns
        except OSError:
            continue
        s = bekannt.get((e.path, zeit))
        if s is None:
            s = Seite(e.path, art, zeit)
            if art == "link":
                s.url, s.titel = link_lesen(e.path)
                if not s.url:
                    continue
        liste.append(s)
    liste.sort(key=lambda s: (s.zeit, s.pfad), reverse=True)
    return liste
