"""Wo die Fotos und Videos liegen: ein ganz normaler Ordner „Bilder/Knipskiste“, kein verstecktes Archiv.

Man findet alles auch ohne das Programm in Spürnase, kann es kopieren, in Fotos öffnen oder per Brieftaube schicken.
Für Videos merkt sich die Knipskiste ein kleines Vorschaubild in ~/.cache/boskoop/knipskiste.
"""
import json
import os
import time

from gi.repository import GLib, GdkPixbuf, Gio

from .text import _

KONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "boskoop",
                      "knipskiste.json")
CACHE = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "boskoop", "knipskiste")
BILD = (".jpg", ".jpeg", ".png")
VIDEO = (".mp4", ".webm", ".mkv", ".mov")


class Einstellungen:
    def __init__(self):
        try:
            with open(KONFIG) as d:
                self.w = json.load(d)
        except (OSError, ValueError):
            self.w = {}

    def get(self, k, vorgabe=None):
        return self.w.get(k, vorgabe)

    def set(self, k, v):
        if self.w.get(k) == v:
            return
        self.w[k] = v
        try:
            os.makedirs(os.path.dirname(KONFIG), exist_ok=True)
            with open(KONFIG + ".neu", "w") as d:
                json.dump(self.w, d)
            os.replace(KONFIG + ".neu", KONFIG)
        except OSError:
            pass


def ordner(einst):
    o = einst.get("ordner")
    if not o:
        bilder = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or os.path.expanduser("~/Bilder")
        o = os.path.join(bilder, _("Knipskiste"))
        einst.set("ordner", o)
    return o


def neuer_name(einst, endung, zusatz=""):
    """„Knipskiste 2026-12-17 um 20.15.03.jpg“ wie am Mac, nie überschreiben."""
    o = ordner(einst)
    os.makedirs(o, exist_ok=True)
    stamm = time.strftime(_("Knipskiste %Y-%m-%d um %H.%M.%S")) + zusatz
    p = os.path.join(o, stamm + endung)
    n = 2
    while os.path.exists(p):
        p = os.path.join(o, "%s %d%s" % (stamm, n, endung))
        n += 1
    return p


def eintraege(einst, hoechstens=80):
    """Neueste zuerst: [(Pfad, ist_video)]."""
    o = ordner(einst)
    try:
        namen = [e for e in os.scandir(o) if e.is_file() and not e.name.startswith(".")
                 and e.name.lower().endswith(BILD + VIDEO)]
    except OSError:
        return []
    namen.sort(key=lambda e: e.stat().st_mtime, reverse=True)
    return [(e.path, e.name.lower().endswith(VIDEO)) for e in namen[:hoechstens]]


def miniatur_pfad(video):
    return os.path.join(CACHE, os.path.basename(video) + ".jpg")


def miniatur(pfad, ist_video, hoehe):
    q = miniatur_pfad(pfad) if ist_video else pfad
    try:
        return GdkPixbuf.Pixbuf.new_from_file_at_scale(q, -1, hoehe, True)
    except GLib.Error:
        return None


def video_miniatur_merken(video, pixbuf):
    if pixbuf is None:
        return
    try:
        os.makedirs(CACHE, exist_ok=True)
        k = pixbuf.scale_simple(max(1, pixbuf.get_width() * 160 // pixbuf.get_height()), 160,
                                GdkPixbuf.InterpType.BILINEAR)
        k.savev(miniatur_pfad(video), "jpeg", ["quality"], ["85"])
    except GLib.Error:
        pass


def sichern(einst, pixbuf, zusatz=""):
    p = neuer_name(einst, ".jpg", zusatz)
    try:
        pixbuf.savev(p, "jpeg", ["quality"], ["93"])
    except GLib.Error:
        try:
            os.remove(p)            # halbes Bild (Platte voll) nicht liegen lassen
        except OSError:
            pass
        raise
    return p


def streifen(bilder):
    """Vier Bilder untereinander mit hellem Rand, wie aus dem Fotoautomaten."""
    b = min(p.get_width() for p in bilder)
    b = min(b, 640)
    skaliert = [p.scale_simple(b, max(1, p.get_height() * b // p.get_width()), GdkPixbuf.InterpType.HYPER)
                for p in bilder]
    rand = max(8, b // 18)
    hoehe = sum(p.get_height() for p in skaliert) + rand * (len(skaliert) + 1) + rand * 2
    ziel = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, b + 2 * rand, hoehe)
    ziel.fill(0xFFF4DCFF)       # boskoop-Creme
    y = rand
    for p in skaliert:
        p.copy_area(0, 0, p.get_width(), p.get_height(), ziel, rand, y)
        y += p.get_height() + rand
    return ziel


def in_papierkorb(pfad):
    try:
        Gio.File.new_for_path(pfad).trash(None)
    except GLib.Error:
        return False
    try:
        os.remove(miniatur_pfad(pfad))
    except OSError:
        pass
    return True
