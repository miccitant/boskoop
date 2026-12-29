"""Dokumente, Seiten und das Zeichnen einer Seite.

Ein Dokument ist eine Liste von Seiten. Eine Seite zeigt auf ihre Quelle (eine PDF-Seite oder ein Bild);
Drehen, Umsortieren, Löschen und Zusammenführen ändern nur diese Liste, die Datei erst beim Sichern.
Markierungen liegen als Ebenen auf der Seite und bleiben bis zum Sichern einzeln änderbar.

Koordinaten einer PDF-Seite: "Grundlage" = so, wie Poppler sie zeigt (eigene /Rotate der Datei schon
angewendet), in Punkt (1/72 Zoll). Die zusätzliche Drehung (drehung) dreht diese Grundlage im Uhrzeigersinn.
"""
import copy
import math
import os
import threading

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Poppler", "0.18")
from gi.repository import GdkPixbuf, Gdk, GLib, Gio, Poppler  # noqa: E402
import cairo  # noqa: E402

from .markieren_modul import mk  # noqa: E402

BILD_ENDUNGEN = (".png", ".jpg", ".jpeg", ".jpe", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".heic", ".heif",
                 ".avif", ".ico", ".tga", ".svg", ".xpm", ".pnm", ".ppm", ".pgm", ".jxl")


def ist_pdf(pfad):
    if pfad.lower().endswith(".pdf"):
        return True
    try:
        with open(pfad, "rb") as d:
            return d.read(1024).lstrip()[:5] == b"%PDF-"
    except OSError:
        return False


def dreh_matrix(r, w, h):
    """Grundlage (Größe w×h) -> um r Grad im Uhrzeigersinn gedreht"""
    r %= 360
    if r == 90:
        return cairo.Matrix(0, 1, -1, 0, h, 0)
    if r == 180:
        return cairo.Matrix(-1, 0, 0, -1, w, h)
    if r == 270:
        return cairo.Matrix(0, -1, 1, 0, 0, w)
    return cairo.Matrix()


def gedreht(r, w, h):
    return (h, w) if r % 180 else (w, h)


# --------------------------------------------------------------------------- Quellen
class PdfQuelle:
    def __init__(self, pfad, passwort=None, doc=None, daten=None):
        """pfad: Datei; daten: stattdessen PDF-Bytes im Speicher (leere Seite, eingefügtes Bild, Datei ohne
        abgelöste Markierungen). datei=True: Grundlage beim Sichern (behält Inhaltsverzeichnis, Formular)"""
        self.pfad = pfad
        self.passwort = passwort
        self.daten = daten
        self.datei = pfad is not None
        self._griff = open(pfad, "rb") if pfad is not None and daten is None else None
        if doc is None:
            if daten is not None:
                doc = Poppler.Document.new_from_bytes(GLib.Bytes.new(daten), passwort)
            else:
                doc = Poppler.Document.new_from_file(GLib.filename_to_uri(pfad), passwort)
        self.doc = doc
        self.formular_geaendert = False
        self.version = 0               # steigt bei Formular-Eingaben und Texterkennung (neu rechnen)
        self._text = {}
        self._felder = {}

    def pdf_oeffnen(self):
        """mit pikepdf öffnen, und zwar den Stand, den das Fenster zeigt: Wird die Datei inzwischen neu gesichert,
        liegt unter demselben Namen etwas anderes (andere Seiten, schon gedreht). Der Griff hält den alten Stand."""
        import io
        import pikepdf
        pw = self.passwort or ""
        if self.daten is not None:
            return pikepdf.open(io.BytesIO(self.daten), password=pw)
        hier = os.fstat(self._griff.fileno())
        try:
            dort = os.stat(self.pfad)
            gleich = (hier.st_dev, hier.st_ino) == (dort.st_dev, dort.st_ino)
        except OSError:
            gleich = False
        if gleich:
            return pikepdf.open(self.pfad, password=pw)
        teile, stelle = [], 0
        while True:
            t = os.pread(self._griff.fileno(), 1 << 24, stelle)
            if not t:
                break
            teile.append(t)
            stelle += len(t)
        return pikepdf.open(io.BytesIO(b"".join(teile)), password=pw)

    def anzahl(self):
        return self.doc.get_n_pages()

    def seite(self, i):
        return self.doc.get_page(i)

    def groesse(self, i):
        w, h = self.doc.get_page(i).get_size()
        return w, h

    def text(self, i):
        """(text, [Poppler.Rectangle je Zeichen]) in Grundlage-Koordinaten, oben links = 0"""
        if i not in self._text:
            p = self.doc.get_page(i)
            t = p.get_text() or ""
            ok, rects = p.get_text_layout()
            rects = list(rects) if ok and rects else []
            if len(rects) != len(t):
                n = min(len(rects), len(t))
                t, rects = t[:n], rects[:n]
            self._text[i] = (t, rects)
            if len(self._text) > 40:
                self._text.pop(next(iter(self._text)))
        return self._text[i]

    def felder(self, i):
        """Formularfelder einer Seite: [(feld, (x0, y0, x1, y1) Grundlage oben links)]"""
        if i not in self._felder:
            p = self.doc.get_page(i)
            _w, h = p.get_size()
            aus = []
            try:
                for fm in p.get_form_field_mapping():
                    r = fm.area
                    aus.append((fm.field, (r.x1, h - r.y2, r.x2, h - r.y1)))
            except Exception:
                pass
            self._felder[i] = aus
        return self._felder[i]

    def neu_laden(self, daten):
        """nach Texterkennung: gleiche Seiten, neue Datei im Speicher"""
        self.daten = daten
        self.doc = Poppler.Document.new_from_bytes(GLib.Bytes.new(daten), self.passwort)
        self._text.clear()
        self._felder.clear()
        self.version += 1

    def verschluesselt(self):
        try:
            import pikepdf
            with pikepdf.open(self.pfad, password=self.passwort or "") as p:
                return p.is_encrypted
        except Exception:
            return False


class BildQuelle:
    """Ein Bild. Die cairo-Fläche wird erst geladen, wenn sie gebraucht wird (im Hintergrund)."""

    def __init__(self, pfad=None, flaeche=None):
        self.pfad = pfad
        self._flaeche = flaeche
        self.format = None
        self.laedt = False
        self.fehler = None
        if flaeche is not None:
            self.b, self.h = flaeche.get_width(), flaeche.get_height()
        else:
            info = GdkPixbuf.Pixbuf.get_file_info(pfad)
            fmt, b, h = info if info else (None, 0, 0)
            self.format = fmt.get_name() if fmt else None
            self.b, self.h = b or 800, h or 600
            if self.b and self.h and _exif_dreht(pfad):
                self.b, self.h = self.h, self.b

    def flaeche(self):
        return self._flaeche

    def laden(self, fertig):
        """lädt im Hintergrund; fertig() kommt im Hauptfaden"""
        if self._flaeche is not None or self.laedt:
            return
        self.laedt = True

        def los():
            try:
                pb = GdkPixbuf.Pixbuf.new_from_file(self.pfad)
                pb = pb.apply_embedded_orientation() or pb
            except Exception as e:     # noqa: BLE001
                pb, fehler = None, str(e)
            else:
                fehler = None

            def zurueck():
                self.laedt = False
                if pb is not None:
                    fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, pb.get_width(), pb.get_height())
                    c = cairo.Context(fl)
                    Gdk.cairo_set_source_pixbuf(c, pb, 0, 0)
                    c.paint()
                    self._flaeche = fl
                    self.b, self.h = fl.get_width(), fl.get_height()
                else:
                    self.fehler = fehler
                fertig()
                return False
            GLib.idle_add(zurueck)
        threading.Thread(target=los, daemon=True).start()

    def jetzt_laden(self):
        if self._flaeche is None:
            pb = GdkPixbuf.Pixbuf.new_from_file(self.pfad)
            pb = pb.apply_embedded_orientation() or pb
            fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, pb.get_width(), pb.get_height())
            c = cairo.Context(fl)
            Gdk.cairo_set_source_pixbuf(c, pb, 0, 0)
            c.paint()
            self._flaeche = fl
        return self._flaeche


def _exif_dreht(pfad):
    """True, wenn EXIF das Bild um 90/270 Grad dreht (für die Größe vor dem Laden)"""
    if not pfad.lower().endswith((".jpg", ".jpeg", ".jpe", ".heic", ".heif", ".tif", ".tiff")):
        return False
    try:
        from PIL import Image
        with Image.open(pfad) as im:
            return im.getexif().get(0x0112, 1) in (5, 6, 7, 8)
    except Exception:
        return False


# --------------------------------------------------------------------------- Ebenen und Seiten
class Ebene:
    """Markierungen einer Seite. formen liegen in Bildpunkten der Markieren-Fläche:
    Grundlage gedreht um drehung_bei, mal massstab (Pixel je Punkt). bild = diese Fläche, nur für Lupe und
    Verpixeln aufgehoben. Ebenen werden nie geändert, nur ersetzt (dann reichen flache Kopien im Verlauf)."""

    def __init__(self, formen, drehung_bei=0, massstab=1.0, bild=None):
        self.formen = formen
        self.drehung_bei = drehung_bei
        self.massstab = massstab
        self.bild = bild if any(f.art in ("lupe", "verpixeln") for f in formen) else None

    def schwaerzt(self):
        return any(f.art == "verpixeln" for f in self.formen)

    def malen(self, cr, w0, h0):
        """cr steht in Grundlage-Koordinaten"""
        if not self.formen:
            return
        cr.save()
        m = dreh_matrix(self.drehung_bei, w0, h0)
        m.invert()
        cr.transform(m)
        cr.scale(1 / self.massstab, 1 / self.massstab)
        alt = mk.BILD
        mk.BILD = self.bild
        try:
            for fo in self.formen:
                fo.malen(cr)
        finally:
            mk.BILD = alt
        cr.restore()


class Seite:
    _zaehler = 0

    def __init__(self, quelle, index=0, drehung=0, ebenen=None, arbeit=None):
        self.quelle = quelle
        self.index = index
        self.drehung = drehung
        self.ebenen = list(ebenen or [])
        self.arbeit = arbeit           # nur Bilder: bearbeitete Fläche statt der Datei
        Seite._zaehler += 1
        self.nummer = Seite._zaehler   # bleibt beim Kopieren für den Verlauf gleich

    @property
    def ist_pdf(self):
        return isinstance(self.quelle, PdfQuelle)

    def kopie(self):
        s = Seite(self.quelle, self.index, self.drehung, self.ebenen, self.arbeit)
        s.nummer = self.nummer
        return s

    def duplikat(self):
        return Seite(self.quelle, self.index, self.drehung, self.ebenen, self.arbeit)

    def grundgroesse(self):
        """Größe der Grundlage: PDF in Punkt, Bild in Pixeln"""
        if self.ist_pdf:
            return self.quelle.groesse(self.index)
        if self.arbeit is not None:
            return self.arbeit.get_width(), self.arbeit.get_height()
        return self.quelle.b, self.quelle.h

    def groesse(self):
        w, h = self.grundgroesse()
        return gedreht(self.drehung, w, h)

    def bildflaeche(self):
        if self.arbeit is not None:
            return self.arbeit
        return self.quelle.flaeche()

    def bereit(self):
        return self.ist_pdf or self.bildflaeche() is not None

    def schluessel(self):
        return (id(self.quelle), getattr(self.quelle, "version", 0), self.index, self.drehung, id(self.arbeit),
                tuple(id(e) for e in self.ebenen))

    def malen(self, cr, ohne_letzte_ebene=False, nur_inhalt=False):
        """Seite in cr malen, cr steht in Seitenkoordinaten (gedreht, Punkt bzw. Bildpixel)"""
        w0, h0 = self.grundgroesse()
        cr.save()
        cr.transform(dreh_matrix(self.drehung, w0, h0))
        if self.ist_pdf:
            cr.set_source_rgb(1, 1, 1)
            cr.rectangle(0, 0, w0, h0)
            cr.fill()
            self.quelle.seite(self.index).render(cr)
        else:
            fl = self.bildflaeche()
            if fl is not None:
                cr.set_source_surface(fl, 0, 0)
                cr.get_source().set_filter(cairo.FILTER_GOOD)
                cr.paint()
        if not nur_inhalt:
            ebenen = self.ebenen[:-1] if ohne_letzte_ebene else self.ebenen
            for e in ebenen:
                e.malen(cr, w0, h0)
        cr.restore()

    def rendern(self, m, ohne_letzte_ebene=False, nur_inhalt=False, alpha=False):
        """Fläche mit m Pixeln je Seiteneinheit"""
        w, h = self.groesse()
        b, hh = max(1, int(math.ceil(w * m))), max(1, int(math.ceil(h * m)))
        fl = cairo.ImageSurface(cairo.FORMAT_RGB24 if self.ist_pdf and not alpha else cairo.FORMAT_ARGB32, b, hh)
        cr = cairo.Context(fl)
        cr.scale(b / w, hh / h)
        self.malen(cr, ohne_letzte_ebene, nur_inhalt)
        return fl

    def fertiges_bild(self):
        """Bildseite: Fläche mit allen Markierungen in voller Größe"""
        fl = self.bildflaeche() or self.quelle.jetzt_laden()
        if not self.ebenen and not self.drehung:
            return fl
        return self.rendern(1.0)


# --------------------------------------------------------------------------- Dokumente
class Dokument:
    """art: "pdf" oder "bild". Ein Bild-Dokument hat genau eine Seite."""

    def __init__(self, art, pfad=None, seiten=None, titel=None):
        self.art = art
        self.pfad = pfad
        self.seiten = seiten or []
        self.titel = titel or (os.path.basename(pfad) if pfad else "")
        self.passwort_neu = None      # None = wie vorher; "" = ohne; sonst neues Passwort
        self.verlauf = [self._stand()]
        self.stelle = 0
        self.gesichert = 0            # Stelle im Verlauf, die der Datei entspricht
        self.formular = False         # Formularfelder geändert (zählt als ungesichert)
        self.bildtext = None          # Bilder: (Stand der Seite, Bildtext, Fläche und Ebenen dazu)
        self.ocr = {}                 # Seite.nummer -> Textschicht (PDF-Bytes) aus der Texterkennung

    @property
    def geaendert(self):
        return self.stelle != self.gesichert or self.formular or self.passwort_neu is not None

    def bildtext_jetzt(self):
        """erkannter Text eines Bildes, wenn er zum jetzigen Stand gehört (sonst None)"""
        bt = self.bildtext
        return bt[1] if bt and self.seiten and bt[0] == self.seiten[0].schluessel() else None

    def bildtext_setzen(self, seite, text):
        # Fläche und Ebenen festhalten: der Schlüssel besteht aus ihren Adressen, die sonst neu vergeben werden
        self.bildtext = (seite.schluessel(), text, seite.quelle, seite.arbeit, list(seite.ebenen))

    def _stand(self):
        return [s.kopie() for s in self.seiten]

    def merken(self):
        del self.verlauf[self.stelle + 1:]
        self.verlauf.append(self._stand())
        # höchstens 60 Schritte, und höchstens 4 verschiedene bearbeitete Bilder (Speicher!)
        while len(self.verlauf) > 1 and (len(self.verlauf) > 60 or len(
                {id(s.arbeit) for st in self.verlauf for s in st if s.arbeit is not None}) > 4):
            self.verlauf.pop(0)
            self.gesichert -= 1
        self.stelle = len(self.verlauf) - 1

    def kann_widerrufen(self):
        return self.stelle > 0

    def kann_wiederholen(self):
        return self.stelle < len(self.verlauf) - 1

    def widerrufen(self):
        if self.stelle > 0:
            self.stelle -= 1
            self.seiten = [s.kopie() for s in self.verlauf[self.stelle]]

    def wiederholen(self):
        if self.stelle < len(self.verlauf) - 1:
            self.stelle += 1
            self.seiten = [s.kopie() for s in self.verlauf[self.stelle]]

    def als_gesichert(self):
        self.verlauf = [self._stand()]
        self.stelle = self.gesichert = 0
        self.formular = False
        self.passwort_neu = None


def oeffnen(pfad, passwort=None):
    """Dokument aus Datei. Wirft PasswortNoetig bei verschlüsselten PDFs ohne (richtiges) Passwort."""
    if ist_pdf(pfad):
        try:
            q = PdfQuelle(pfad, passwort)
        except GLib.Error as e:
            if "assword" in (e.message or "") or e.code == 1 and passwort is None:
                raise PasswortNoetig(pfad) from e
            raise
        return Dokument("pdf", pfad, [Seite(q, i) for i in range(q.anzahl())])
    q = BildQuelle(pfad)
    return Dokument("bild", pfad, [Seite(q)])


class PasswortNoetig(Exception):
    pass


def neue_bildseite(flaeche):
    return Seite(BildQuelle(flaeche=flaeche))


def leere_pdf_seite(b=595.28, h=841.89):
    """leere Seite (A4) als eigene kleine PDF-Quelle im Speicher"""
    import io
    puffer = io.BytesIO()
    fl = cairo.PDFSurface(puffer, b, h)
    fl.show_page()
    fl.finish()
    return Seite(PdfQuelle(None, daten=puffer.getvalue()), 0)


def bild_als_pdf_seite(seite, b=None):
    """Bildseite in eine PDF-Seite umwandeln (zum Einfügen in ein PDF): Größe so, dass 150 dpi passen,
    höchstens A4-Breite, damit sie zu Dokumentseiten passt"""
    import io
    fl = seite.fertiges_bild()
    pw, ph = fl.get_width() * 72 / 150, fl.get_height() * 72 / 150
    if b:
        f = b / pw
        pw, ph = pw * f, ph * f
    puffer = io.BytesIO()
    pdf = cairo.PDFSurface(puffer, pw, ph)
    cr = cairo.Context(pdf)
    cr.scale(pw / fl.get_width(), ph / fl.get_height())
    cr.set_source_surface(fl, 0, 0)
    cr.paint()
    pdf.show_page()
    pdf.finish()
    return Seite(PdfQuelle(None, daten=puffer.getvalue()), 0)


def formen_kopie(formen):
    return copy.deepcopy(formen)


def datei_uri(pfad):
    return Gio.File.new_for_path(pfad).get_uri()
