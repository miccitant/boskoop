"""Text in Bildern: erkennen, wo welcher Buchstabe steht, damit man ihn mit der Maus markieren kann.

Gerechnet wird mit tesseract in einem eigenen Prozess mit niedrigster Priorität und nur einem Kern, damit
auch ein Core 2 Duo flüssig bleibt. Nichts verlässt den Computer. Dieses Modul braucht kein Fenster
(auch „Text kopieren“ am Vorschaubild eines Bildschirmfotos benutzt es: --text-kopieren).
"""
import math
import os
import subprocess
from collections import namedtuple

HOECHSTENS = 8_000_000      # so viele Pixel bekommt tesseract, mehr bringt kaum etwas und dauert nur
KLEIN = 1_500_000           # darunter doppelt so groß rechnen: hilft bei kleiner Schrift
SICHER = 55                 # Zeilen mit weniger Sicherheit (0-100) sind meist Muster im Foto, kein Text

Kasten = namedtuple("Kasten", "x1 y1 x2 y2")

SCHMAL, BREIT = set("iljtfrI.,:;'|!()[]/\\-„“”‚‘’\"°"), set("mwMWÄÖÜÆŒ@%—€")


def _gewicht(z):
    return 0.55 if z in SCHMAL else 1.45 if z in BREIT else 1.2 if z.isupper() else 1.0


class Bildtext:
    """text und rects (ein Kasten je Zeichen) wie bei einer PDF-Seite, in Bildpixeln der gezeigten Seite"""

    def __init__(self):
        self.text = ""
        self.rects = []
        self.zeilen = []          # [(Kasten, von, bis)] Zeichenbereich je Zeile
        self.flaechen = []        # Kästen zum Hervorheben (gerade Zeile: einer, schräge: je Wort)

    def treffer(self, x, y):
        """steht hier Text? (mit etwas Luft ringsum, damit man den Zeilenanfang leicht erwischt)"""
        for k, von, bis in self.zeilen:
            luft = min(12, (k.y2 - k.y1) * 0.3)
            if not (k.x1 - luft <= x <= k.x2 + luft and k.y1 - luft / 2 <= y <= k.y2 + luft / 2):
                continue
            for r in self.rects[von:bis]:
                if r.x1 - luft <= x <= r.x2 + luft and r.y1 - luft / 2 <= y <= r.y2 + luft / 2:
                    return True
        return False


def massstab(b, h):
    """Verkleinerung (oder Verdopplung) vor dem Erkennen"""
    n = max(1, b * h)
    m = math.sqrt(HOECHSTENS / n) if n > HOECHSTENS else 2.0 if n < KLEIN else 1.0
    return min(m, 30000 / max(b, h, 1))


def aus_tsv(tsv, m):
    """tesseracts Tabelle -> Bildtext; m: Maßstab, mit dem gerechnet wurde"""
    zeilen, reihe = {}, []
    for z in tsv.split("\n")[1:]:
        f = z.split("\t", 11)
        if len(f) < 11:
            continue
        nr = (int(f[1]), int(f[2]), int(f[3]), int(f[4]))
        x, y, b, h = (int(v) / m for v in f[6:10])
        if f[0] == "4":
            zeilen[nr] = (Kasten(x, y, x + b, y + h), [])
            reihe.append(nr)
        elif f[0] == "5" and nr in zeilen and len(f) > 11 and f[11].strip():
            zeilen[nr][1].append((f[11].strip(), float(f[10]), Kasten(x, y, x + b, y + h)))
    aus, text, vor = Bildtext(), [], None
    for nr in reihe:
        zk, worte = zeilen[nr]
        zeichen = sum(len(w[0]) for w in worte)
        if not zeichen or sum(w[1] * len(w[0]) for w in worte) / zeichen < SICHER or \
                not any(c.isalnum() for w in worte for c in w[0]):
            continue
        if vor is not None:       # Zeilenende; zwischen Absätzen eine leere Zeile
            ende = aus.rects[-1]
            for _n in range(1 if nr[:3] == vor[:3] else 2):
                text.append("\n")
                aus.rects.append(Kasten(ende.x2, ende.y1, ende.x2, ende.y2))
        vor = nr
        hoehen = sorted(w[2].y2 - w[2].y1 for w in worte)
        schraeg = zk.y2 - zk.y1 > 1.7 * hoehen[-1]
        worte.sort(key=lambda w: w[2].x1)
        von, ende = len(aus.rects), None
        for wort, _s, k in worte:
            y1, y2 = (k.y1, k.y2) if schraeg else (zk.y1, zk.y2)
            if ende is not None:
                text.append(" ")
                aus.rects.append(Kasten(min(ende, k.x1), y1, k.x1, y2))
            summe, x = sum(_gewicht(c) for c in wort), k.x1
            for c in wort:
                x2 = x + (k.x2 - k.x1) * _gewicht(c) / summe
                text.append(c)
                aus.rects.append(Kasten(x, y1, x2, y2))
                x = x2
            ende = k.x2
            if schraeg:
                aus.flaechen.append(k)
        if not schraeg:
            aus.flaechen.append(Kasten(worte[0][2].x1, zk.y1, ende, zk.y2))
        aus.zeilen.append((zk, von, len(aus.rects)))
    aus.text = "".join(text)
    return aus


class Lauf:
    """eine Erkennung; rechnen() läuft im Faden, abbrechen() von außen (anderes Bild, Fenster zu)"""

    def __init__(self):
        self.weg = False
        self._p = None

    def abbrechen(self):
        self.weg = True
        p = self._p
        if p is not None and p.poll() is None:
            p.kill()

    def rechnen(self, fl, sprachen, m_vorher=1.0):
        """fl: cairo-Fläche (ARGB32/RGB24, vorher flush()), schon um m_vorher verkleinert. None = abgebrochen.
        Liest nur die Pixel und benutzt cairo nicht, während das Fenster dieselbe Fläche zeichnet."""
        from PIL import Image, ImageChops
        import cairo
        b, h = fl.get_width(), fl.get_height()
        im = Image.frombuffer("RGBA", (b, h), fl.get_data(), "raw", "RGBA", fl.get_stride(), 1)
        grau = im.convert("L")
        if fl.get_format() == cairo.FORMAT_ARGB32:      # Durchsichtiges steht auf Weiß
            grau = ImageChops.add(grau, ImageChops.invert(im.getchannel("A")))
        m = massstab(b, h)
        if m != 1.0:
            grau = grau.resize((max(1, round(b * m)), max(1, round(h * m))),
                               Image.LANCZOS if m < 1 else Image.BICUBIC, reducing_gap=2.0 if m < 1 else None)
        if self.weg:
            return None
        daten = b"P5 %d %d 255\n" % grau.size + grau.tobytes()
        self._p = subprocess.Popen(["nice", "-n", "19", "tesseract", "stdin", "stdout", "-l", sprachen, "tsv"],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                   env=dict(os.environ, OMP_THREAD_LIMIT="1"))
        if self.weg:
            self._p.kill()
        try:
            aus, _f = self._p.communicate(daten, timeout=300)
        except subprocess.TimeoutExpired:
            self._p.kill()
            self._p.communicate()
            raise
        if self.weg:
            return None
        if self._p.returncode:
            raise RuntimeError("tesseract: %d" % self._p.returncode)
        return aus_tsv(aus.decode("utf-8", "replace"), m * m_vorher)


def kopieren_befehl(pfad):
    """boskoop-vorschau --text-kopieren BILD: Text in die Zwischenablage, kurze Mitteilung, kein Fenster"""
    import html
    import shutil
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gdk, GLib, Gtk
    from . import modell, werkzeuge
    from .text import _, NAME

    def melden(titel, text=""):
        if shutil.which("notify-send"):
            subprocess.Popen(["notify-send", "-a", NAME, "-i", "boskoop-vorschau", "--", titel, html.escape(text)])
    if not werkzeuge.tesseract_da():
        melden(_("Die Texterkennung fehlt noch."), _("Öffne das Bild im Schaukasten und wähle Werkzeuge › Text erkennen."))
        return 1
    try:
        fl = modell.BildQuelle(pfad).jetzt_laden()
        fl.flush()
        text = Lauf().rechnen(fl, werkzeuge.ocr_sprachen()).text
    except Exception as e:      # noqa: BLE001
        print("Schaukasten:", e)
        melden(_("Der Text ließ sich nicht lesen."))
        return 1
    if not text:
        melden(_("Kein Text gefunden."))
        return 0
    cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
    cb.set_text(text, -1)
    kurz = " ".join(text.split())
    melden(_("Text kopiert"), kurz if len(kurz) < 120 else kurz[:118] + " …")
    if Gdk.Display.get_default().supports_clipboard_persistence():
        cb.store()
        return 0
    # niemand übernimmt die Zwischenablage: dableiben, bis etwas anderes kopiert wird
    GLib.idle_add(lambda: cb.connect("owner-change", lambda *_a: Gtk.main_quit()) and False)
    Gtk.main()
    return 0
