"""Hinein und heraus: was andere Programme beim Ziehen und Kopieren anbieten, und was das Album selbst anbietet.

Heraus bekommt jedes Programm, was es versteht: ein Textfeld den Text, ein Browser die Adresse, die Spürnase und der
Schreibtisch eine Datei (Bilder als Dateiverweis, Texte und Links über XDS, „XdndDirectSave0“: das Ziel nennt den
Speicherort, das Album schreibt die Datei dorthin).
"""
import ctypes
import html.parser
import os
import re
import urllib.parse
import urllib.request

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkX11", "3.0")
from gi.repository import Gtk, Gdk, GdkX11, GLib, GdkPixbuf  # noqa: E402

from . import ablage  # noqa: E402

XDS = "XdndDirectSave0"
GEHEIM = "x-kde-passwordManagerHint"
ADRESSEN = ("text/x-moz-url", "_NETSCAPE_URL")
QUELLEN = ("text/x-moz-url-priv", "chromium/x-source-url")
TEXTE = ("UTF8_STRING", "text/plain;charset=utf-8", "text/plain", "STRING", "TEXT", "COMPOUND_TEXT")
BILDER = ("image/png", "image/jpeg", "image/webp", "image/gif", "image/tiff", "image/bmp")
BILD_MAX = 40 * 1024 * 1024
PUNKTE_MAX = 120 * 1000 * 1000


# ================================================================== Hinein: was wird angeboten, was ist gemeint
def gewuenscht(ziele):
    """Aus den angebotenen Formaten die, die das Album lesen will (von Text und Bild je das beste)."""
    ziele = set(ziele)
    if GEHEIM in ziele:
        return [GEHEIM]
    w = [z for z in ("text/uri-list", "text/html") + ADRESSEN + QUELLEN if z in ziele]
    for gruppe in (TEXTE, BILDER):
        w += [z for z in gruppe if z in ziele][:1]
    return w


def _zeichen(b):
    """Browser liefern Adressen und HTML mal als UTF-8, mal als UTF-16."""
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        t = b.decode("utf-16", "replace")
    elif len(b) > 3 and b[1:2] == b"\0":
        t = b.decode("utf-16-le", "replace")
    else:
        t = b.decode("utf-8", "replace")
    return t.strip("\0")


class _Html(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.bilder, self.text, self.still = [], [], 0

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            a = dict(attrs)
            self.bilder.append((a.get("src") or "", a.get("alt") or ""))
        self.still += tag in ("style", "script", "title")

    def handle_endtag(self, tag):
        self.still -= tag in ("style", "script", "title") and self.still > 0

    def handle_data(self, d):
        if not self.still:
            self.text.append(d)


def _einzelnes_bild(quelltext):
    """(src, alt), wenn das HTML nur aus einem Bild besteht: dann wurde ein Bild gezogen, kein Text."""
    p = _Html()
    try:
        p.feed(quelltext)
    except Exception:       # noqa: BLE001  (kaputtes HTML ist einfach kein Bild)
        return None
    if len(p.bilder) == 1 and not "".join(p.text).strip():
        return p.bilder[0]
    return None


def deuten(d):
    """{Format: Bytes} -> Liste von Aufträgen:
    ("datei", Pfad) ("bild", Bytes, Quelle) ("bild-laden", Adresse, Name, Link als Ersatz) ("link", Adresse, Titel)
    ("text", Text, Quelle) ("geheim",)"""
    if GEHEIM in d:
        return [("geheim",)]
    quelle = next((ablage.web_adresse(_zeichen(d[q]).split("\n")[0]) for q in QUELLEN if d.get(q)), None)
    uris = [z.strip() for z in _zeichen(d.get("text/uri-list", b"")).splitlines()
            if z.strip() and not z.startswith("#")]
    dateien = []
    for u in uris:
        if u.lower().startswith("file:"):
            try:
                dateien.append(("datei", GLib.filename_from_uri(u)[0]))
            except GLib.Error:
                pass
    if dateien:
        return dateien
    link = None
    for a in ADRESSEN:
        if d.get(a):
            zeilen = _zeichen(d[a]).split("\n")
            if ablage.web_adresse(zeilen[0]):
                link = ("link", zeilen[0].strip(), zeilen[1].strip() if len(zeilen) > 1 else None)
                break
    if not link and uris and ablage.web_adresse(uris[0]):
        link = ("link", uris[0], None)
    text = next((_zeichen(d[t]) for t in TEXTE if d.get(t)), "")
    bilddaten = next((d[b] for b in BILDER if d.get(b)), None)
    allein = _einzelnes_bild(_zeichen(d["text/html"])) if d.get("text/html") else None
    if bilddaten and (allein or not text.strip()):
        return [("bild", bilddaten, quelle)]
    if allein and allein[0]:
        src = allein[0]
        if link and not re.match(r"[a-z][a-z0-9+.-]*:", src, re.I):
            src = urllib.parse.urljoin(link[1], src)
        if src.lower().startswith(("http://", "https://", "data:image/")):
            return [("bild-laden", src, allein[1], link)]
    if link:
        return [link]
    return [("text", text, quelle)] if text.strip() else []


def bild_pruefen(daten):
    """Endung, wenn die Bytes wirklich ein Bild sind, sonst None."""
    lader = GdkPixbuf.PixbufLoader()
    for schritt in (lambda: lader.write(daten[:262144]), lader.close):
        try:
            schritt()
        except GLib.Error:          # abgeschnitten ist erlaubt, es geht nur um die Art
            pass
    f = lader.get_format()
    if not f:
        return None
    e = "." + (f.get_extensions() or [f.get_name()])[0].lower()
    e = {".jpeg": ".jpg", ".jpe": ".jpg", ".tiff": ".tif"}.get(e, e)
    return e if e in ablage.BILD else None


def bild_holen(adresse):
    """Bild aus dem Netz oder aus einer data:-Adresse (im Hintergrund aufrufen). Fehler kommen als OSError/ValueError."""
    if not adresse.lower().startswith(("http://", "https://", "data:image/")):
        raise ValueError(adresse[:40])
    anfrage = urllib.request.Request(adresse, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) boskoop"})
    with urllib.request.urlopen(anfrage, timeout=20) as a:
        daten = a.read(BILD_MAX + 1)
    if len(daten) > BILD_MAX:
        raise ValueError("zu gross")
    return daten


def aus_zwischenablage():
    cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
    ja, atome = cb.wait_for_targets()
    d = {}
    for z in gewuenscht([a.name() for a in atome] if ja else []):
        s = cb.wait_for_contents(Gdk.Atom.intern(z, False))
        if s is not None:
            d[z] = daten_von(s, z)
    return deuten(d)


def daten_von(auswahl, ziel):
    if ziel in TEXTE:
        t = auswahl.get_text()          # wandelt auch Latin-1 (STRING) und COMPOUND_TEXT um
        return t.encode("utf-8") if t else b""
    return bytes(auswahl.get_data() or b"")


# ================================================================== Heraus
def ziele_fuer(seite):
    l = Gtk.TargetList.new([])
    if seite.art == "bild":
        # Nur die Datei (auch für Flatpak-Programme: Dateiportal), keine Bildformate: Chromium/Electron fragt beim
        # Drüberziehen alle nacheinander ab, langsam erzeugte Bilddaten landen in der Antwort mit dem
        # Portal-Schlüssel, und das Programm (z. B. Claude) stürzt ab. Siehe boskoop-miniatur.c.
        l.add_uri_targets(0)
        return l
    l.add(Gdk.Atom.intern(XDS, False), 0, 0)
    if seite.art == "link":
        for z in ("_NETSCAPE_URL", "text/x-moz-url", "text/html"):
            l.add(Gdk.Atom.intern(z, False), 0, 0)
    l.add_text_targets(0)
    return l


def kopf(seite):
    """Name der Datei, die beim Ziehen in einen Ordner entsteht."""
    return os.path.basename(seite.pfad)


def fuellen(seite, auswahl, ziel, kontext=None):
    """Die Seite in dem Format liefern, das das Ziel verlangt."""
    if ziel == XDS:
        auswahl.set(auswahl.get_target(), 8, xds_schreiben(seite, kontext))
    elif seite.art == "bild":
        auswahl.set_uris([GLib.filename_to_uri(seite.pfad)])
    elif seite.art == "link" and ziel == "_NETSCAPE_URL":
        auswahl.set(auswahl.get_target(), 8, ("%s\n%s" % (seite.url, seite.titel)).encode("utf-8"))
    elif seite.art == "link" and ziel == "text/x-moz-url":
        auswahl.set(auswahl.get_target(), 8, ("%s\n%s" % (seite.url, seite.titel)).encode("utf-16-le"))
    elif seite.art == "link" and ziel == "text/html":
        h = '<a href="%s">%s</a>' % (html.escape(seite.url), html.escape(seite.titel))
        auswahl.set(auswahl.get_target(), 8, h.encode("utf-8"))
    else:
        auswahl.set_text(seite.url if seite.art == "link" else ablage.text_lesen(seite.pfad), -1)


def kopieren(seite):
    """In die Zwischenablage; bleibt dort, auch wenn das Album danach geschlossen wird."""
    cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
    if seite.art == "bild":
        try:
            cb.set_image(GdkPixbuf.Pixbuf.new_from_file(seite.pfad))
        except GLib.Error:
            return False
    else:
        cb.set_text(seite.url if seite.art == "link" else ablage.text_lesen(seite.pfad), -1)
    cb.store()
    return True


# ---------------------------------------------------------------- XDS (Datei dort speichern, wo losgelassen wird)
_x = None


def _xlib():
    global _x
    if _x is None:
        lib = ctypes.CDLL("libX11.so.6")
        lib.XOpenDisplay.restype = ctypes.c_void_p
        lib.XOpenDisplay.argtypes = [ctypes.c_char_p]
        lib.XInternAtom.restype = ctypes.c_ulong
        lib.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        lib.XChangeProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_int,
                                        ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        lib.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.XGetWindowProperty.argtypes = [
            ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_long, ctypes.c_long, ctypes.c_int, ctypes.c_ulong,
            ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_ulong),
            ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_void_p)]
        lib.XFree.argtypes = [ctypes.c_void_p]
        _x = lib, lib.XOpenDisplay(None)
    return _x


def xds_anmelden(kontext, name):
    """Den gewünschten Dateinamen am Quellfenster hinterlegen (über Xlib, Gdk kann das aus Python nicht)."""
    lib, dpy = _xlib()
    if not dpy:
        return
    w = kontext.get_source_window()
    b = name.encode("utf-8")
    lib.XChangeProperty(dpy, GdkX11.X11Window.get_xid(w), lib.XInternAtom(dpy, XDS.encode(), 0),
                        lib.XInternAtom(dpy, b"text/plain", 0), 8, 0, b, len(b))
    lib.XSync(dpy, 0)


def _xds_ziel(kontext):
    """Die Adresse, die das Ziel anstelle des Dateinamens eingetragen hat."""
    lib, dpy = _xlib()
    if not dpy:
        raise OSError("X11")
    art, form, laenge, rest, wert = (ctypes.c_ulong(), ctypes.c_int(), ctypes.c_ulong(), ctypes.c_ulong(),
                                     ctypes.c_void_p())
    lib.XGetWindowProperty(dpy, GdkX11.X11Window.get_xid(kontext.get_source_window()),
                           lib.XInternAtom(dpy, XDS.encode(), 0), 0, 4096, 0, 0, ctypes.byref(art), ctypes.byref(form),
                           ctypes.byref(laenge), ctypes.byref(rest), ctypes.byref(wert))
    if not wert.value:
        raise OSError(XDS)
    b = ctypes.string_at(wert.value, laenge.value) if form.value == 8 else b""
    lib.XFree(wert)
    return b.decode("utf-8").strip("\0")


def xds_schreiben(seite, kontext):
    """Das Ziel hat die volle Adresse eingetragen. b"S" = gespeichert, b"E" = ging nicht. Überschreibt nie etwas."""
    try:
        pfad = GLib.filename_from_uri(_xds_ziel(kontext))[0]
        stamm, endung = os.path.splitext(os.path.basename(pfad))
        with open(seite.pfad, "rb") as d:
            ablage.anlegen(os.path.dirname(pfad), stamm, endung, d.read())
        return b"S"
    except (OSError, GLib.Error, TypeError, UnicodeError):
        return b"E"
