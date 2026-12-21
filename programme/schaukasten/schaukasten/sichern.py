"""Sichern und Exportieren. Läuft im Hintergrund (Faden): nur pikepdf/PIL/cairo, keine GTK-Aufrufe.

PDF: Seiten kommen aus ihren Quellen (Reihenfolge, Drehung), Markierungen als Vektor-Überlagerung
(der Text der Seite bleibt auswählbar). Seiten mit Verpixeln werden als Bild gesichert, damit der
verdeckte Text wirklich weg ist. Die Formen werden zusätzlich als JSON auf der Seite abgelegt
(/BoskoopMarkierung), so lassen sie sich nach dem erneuten Öffnen wieder einzeln ändern.
"""
import base64
import io
import mmap
import json
import os
import shutil
import subprocess
import tempfile

import cairo

from .modell import PdfQuelle, dreh_matrix

SCHLUESSEL = "/BoskoopMarkierung"


# --------------------------------------------------------------------------- Formen <-> JSON
def formen_json(formen):
    aus = []
    for fo in formen:
        d = {}
        for k, v in fo.__dict__.items():
            if k.startswith("_"):
                continue
            if isinstance(v, bytes):
                d[k] = {"b64": base64.b64encode(v).decode()}
            else:
                d[k] = v
        aus.append(d)
    return json.dumps(aus)


def formen_aus_json(text, mk):
    formen = []
    for d in json.loads(text):
        fo = mk.Form.__new__(mk.Form)
        for k, v in d.items():
            if isinstance(v, dict) and "b64" in v:
                v = base64.b64decode(v["b64"])
            elif k in ("farbe",):
                v = tuple(v)
            elif k == "punkte":
                v = [tuple(p) for p in v]
            elif k == "striche":
                v = [[tuple(q) for q in s] for s in v]
            setattr(fo, k, v)
        formen.append(fo)
    return formen


# --------------------------------------------------------------------------- PDF
def _ueberlagerung(seite):
    """einseitiges PDF in Grundlage-Größe mit allen Ebenen (Vektoren)"""
    w0, h0 = seite.grundgroesse()
    puffer = io.BytesIO()
    fl = cairo.PDFSurface(puffer, w0, h0)
    cr = cairo.Context(fl)
    for e in seite.ebenen:
        e.malen(cr, w0, h0)
    fl.show_page()
    fl.finish()
    return puffer.getvalue()


def _als_bild_seite(seite, dpi=200):
    """ganze Seite (mit Markierungen) als Bild in ein einseitiges PDF; gedreht wie angezeigt"""
    w, h = seite.groesse()
    bild = seite.rendern(dpi / 72.0)
    puffer = io.BytesIO()
    fl = cairo.PDFSurface(puffer, w, h)
    cr = cairo.Context(fl)
    cr.scale(w / bild.get_width(), h / bild.get_height())
    cr.set_source_surface(bild, 0, 0)
    cr.paint()
    fl.show_page()
    fl.finish()
    return puffer.getvalue()


def _quelle_oeffnen(q, offen, tmp):
    import pikepdf
    if id(q) in offen:
        return offen[id(q)]
    if q.formular_geaendert:
        ziel = os.path.join(tmp, "formular-%d.pdf" % len(offen))
        q.doc.save(_uri(ziel))
        p = pikepdf.open(ziel, password=q.passwort or "")
    else:
        p = q.pdf_oeffnen()
    offen[id(q)] = p
    return p


def _uri(pfad):
    from gi.repository import GLib
    return GLib.filename_to_uri(os.path.abspath(pfad))


def pdf_schreiben(dok, ziel, ocr=None):
    """dok -> ziel (atomar). ocr: {seite.nummer: textschicht-pdf-bytes}"""
    import pikepdf
    ocr = ocr or dok.ocr
    tmp = tempfile.mkdtemp(prefix="schaukasten-")
    offen = {}
    try:
        seiten = dok.seiten
        # Grundlage: die Datei der ersten PDF-Seite (behält Inhaltsverzeichnis, Formular, Metadaten)
        haupt = next((s.quelle for s in seiten if s.ist_pdf and s.quelle.datei), None)
        if haupt is not None:
            aus = _quelle_oeffnen(haupt, offen, tmp)
            original = list(aus.pages)
        else:
            aus = pikepdf.new()
            original = []
        neue = []
        benutzt = set()
        for s in seiten:
            if s.ist_pdf and any(e.schwaerzt() for e in s.ebenen):
                seite = pikepdf.open(io.BytesIO(_als_bild_seite(s))).pages[0]
                neue.append(("fremd", seite, s, True))
                continue
            if not s.ist_pdf:
                from .modell import bild_als_pdf_seite
                t = bild_als_pdf_seite(s)
                seite = pikepdf.open(io.BytesIO(t.quelle.daten)).pages[0]
                neue.append(("fremd", seite, s, True))
                continue
            q = s.quelle
            if q is haupt:
                o = original[s.index]
                if id(o.obj) in benutzt:          # dieselbe Seite zweimal: Kopie
                    neue.append(("kopie", o, s, False))
                else:
                    benutzt.add(id(o.obj))
                    neue.append(("eigen", o, s, False))
            else:
                neue.append(("fremd", _quelle_oeffnen(q, offen, tmp).pages[s.index], s, False))
        # Seitenbaum neu füllen
        while len(aus.pages):
            del aus.pages[-1]
        for art, p, s, fertig in neue:
            if art == "eigen":
                aus.pages.append(p)
            elif art == "kopie":
                aus.pages.append(pikepdf.Page(aus.make_indirect(pikepdf.Dictionary(p.obj))))
            else:
                aus.pages.append(p)
            np = aus.pages[-1]
            if fertig:
                continue
            if SCHLUESSEL in np.obj:
                del np.obj[SCHLUESSEL]
            if s.ebenen:
                ov = pikepdf.open(io.BytesIO(_ueberlagerung(s)))
                name = np.add_overlay(ov.pages[0])
                np.obj[SCHLUESSEL] = pikepdf.Dictionary(
                    Ebenen=pikepdf.String(json.dumps([{"drehung_bei": (e.drehung_bei - s.drehung) % 360, "massstab": e.massstab,
                                                        "formen": formen_json(e.formen)} for e in s.ebenen])),
                    Name=name)
            text = ocr.get(s.nummer)
            if text:
                tp = pikepdf.open(io.BytesIO(text))
                np.add_underlay(tp.pages[0])
            if s.drehung:
                np.Rotate = (int(np.obj.get("/Rotate", 0)) + s.drehung) % 360
        # verwaiste Formularfelder (gelöschte Seiten) aufräumen
        if "/AcroForm" in aus.Root and "/Fields" in aus.Root.AcroForm:
            da = set()
            for p in aus.pages:
                for a in p.obj.get("/Annots", []):
                    da.add(a.objgen)
            felder = aus.Root.AcroForm.Fields
            aus.Root.AcroForm.Fields = pikepdf.Array([f for f in felder if _feld_da(f, da)])
        verschl = None
        pw = dok.passwort_neu
        if pw is None:                              # wie vorher
            alt = haupt.passwort if haupt is not None else None
            if alt:
                pw = alt
        if pw:
            verschl = pikepdf.Encryption(owner=pw, user=pw, R=6)
        teil = ziel + ".schaukasten-teil"
        # mit Markierungen ohne Objekt-Streams sichern: so findet markierungen_lesen den Schlüssel schnell
        mit_markierung = any(SCHLUESSEL in p.obj for p in aus.pages)
        aus.save(teil, encryption=verschl or False,
                 object_stream_mode=pikepdf.ObjectStreamMode.disable if mit_markierung
                 else pikepdf.ObjectStreamMode.preserve)
        for p in offen.values():
            p.close()
        offen.clear()
        os.replace(teil, ziel)
    finally:
        for p in offen.values():
            try:
                p.close()
            except Exception:
                pass
        shutil.rmtree(tmp, ignore_errors=True)


def _feld_da(f, da):
    if f.objgen in da:
        return True
    for k in f.get("/Kids", []):
        if _feld_da(k, da):
            return True
    return False


def markierungen_lesen(pdf_pfad, passwort, mk):
    """{seitenindex: ([(formen, drehung_bei, massstab)], inhalt_teil)} aus einer mit dem Schaukasten
    gesicherten Datei"""
    # billige Vorprüfung: ohne den Schlüssel in der Datei pikepdf gar nicht erst laden (spart beim
    # Öffnen fast eine Sekunde auf alten Macs). Der Schaukasten sichert markierte PDFs ohne
    # Objekt-Streams, der Name steht dann lesbar in der Datei (Namen werden auch nicht verschlüsselt).
    try:
        with open(pdf_pfad, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
            if m.find(SCHLUESSEL.encode()) < 0:
                return {}
    except (OSError, ValueError):
        return {}
    import pikepdf
    erg = {}
    try:
        with pikepdf.open(pdf_pfad, password=passwort or "") as p:
            for i, pg in enumerate(p.pages):
                m = pg.obj.get(SCHLUESSEL)
                if m is None:
                    continue
                ebenen = [(formen_aus_json(e["formen"], mk), e["drehung_bei"], e["massstab"])
                          for e in json.loads(str(m.Ebenen))]
                erg[i] = (ebenen, str(m.get("/Name", "")))
    except Exception:
        return {}
    return erg


def markierungen_abloesen(pdf_pfad, passwort, seiten):
    """Kopie der Datei (Bytes) ohne die Überlagerungen der genannten Seiten {index: xobject-name}"""
    import pikepdf
    with pikepdf.open(pdf_pfad, password=passwort or "") as p:
        for i, name in seiten.items():
            pg = p.pages[i]
            befehle = list(pikepdf.parse_content_stream(pg))
            op = [str(x.operator) for x in befehle]
            weg = False
            for k, x in enumerate(befehle):
                if op[k] == "Do" and x.operands and str(x.operands[0]) == name:
                    von, bis = k, k + 1
                    if k >= 2 and op[k - 1] == "cm" and op[k - 2] == "q" and k + 1 < len(op) and op[k + 1] == "Q":
                        von, bis = k - 2, k + 2
                    del befehle[von:bis]
                    weg = True
                    break
            neu = befehle
            if weg:
                pg.obj.Contents = p.make_stream(pikepdf.unparse_content_stream(neu))
                xo = pg.obj.Resources.get("/XObject")
                if xo is not None and name in xo:
                    del xo[name]
            del pg.obj[SCHLUESSEL]
        puffer = io.BytesIO()
        p.save(puffer)
        return puffer.getvalue()


# --------------------------------------------------------------------------- Bilder
FORMATE = {  # Endung -> (Name, PIL-Format)
    "png": ("PNG", "PNG"), "jpg": ("JPEG", "JPEG"), "jpeg": ("JPEG", "JPEG"), "heic": ("HEIC", None),
    "webp": ("WebP", "WEBP"), "tif": ("TIFF", "TIFF"), "tiff": ("TIFF", "TIFF"), "bmp": ("BMP", "BMP"),
    "gif": ("GIF", "GIF"), "pdf": ("PDF", None),
}


def flaeche_zu_pil(fl):
    from PIL import Image
    fl.flush()
    im = Image.frombuffer("RGBA", (fl.get_width(), fl.get_height()), bytes(fl.get_data()), "raw", "BGRa",
                          fl.get_stride(), 1)
    if fl.get_format() == cairo.FORMAT_RGB24:
        im = im.convert("RGB")
    return im


def pil_zu_flaeche(im):
    if im.mode != "RGBA":
        im = im.convert("RGBA")
    daten = bytearray(im.convert("RGBa").tobytes("raw", "BGRa"))
    return cairo.ImageSurface.create_for_data(daten, cairo.FORMAT_ARGB32, im.width, im.height, im.width * 4)


def hat_transparenz(im):
    if im.mode != "RGBA":
        return False
    lo, _hi = im.getchannel("A").getextrema()
    return lo < 255


def mehrere_bilder(pfad):
    """mehrseitiges TIFF, animiertes WebP oder PNG?"""
    from PIL import Image
    try:
        with Image.open(pfad) as im:
            return getattr(im, "n_frames", 1) > 1
    except Exception:      # noqa: BLE001
        return False


def bild_schreiben(fl, ziel, format_=None, qualitaet=88, exif_von=None):
    """cairo-Fläche -> Datei (atomar). format_: Endung ohne Punkt, sonst aus ziel"""
    endung = (format_ or os.path.splitext(ziel)[1][1:]).lower()
    teil = ziel + ".schaukasten-teil"
    if endung == "png":
        fl.write_to_png(teil)
    elif endung == "pdf":
        b, h = fl.get_width() * 72 / 150, fl.get_height() * 72 / 150
        pdf = cairo.PDFSurface(teil, b, h)
        cr = cairo.Context(pdf)
        cr.scale(b / fl.get_width(), h / fl.get_height())
        cr.set_source_surface(fl, 0, 0)
        cr.paint()
        pdf.finish()
    elif endung in ("heic", "heif", "avif"):
        png = teil + ".png"
        fl.write_to_png(png)
        try:
            prog = shutil.which("heif-enc")
            if not prog:
                raise RuntimeError("HEIC: heif-enc fehlt (Paket libheif-examples)")
            befehl = [prog, "-q", str(qualitaet), "-o", teil, png]
            if endung == "avif":
                befehl.insert(1, "--avif")
            r = subprocess.run(befehl, capture_output=True, text=True, timeout=600)
            if r.returncode != 0 or not os.path.exists(teil):
                raise RuntimeError(r.stderr.strip() or "heif-enc")
        finally:
            if os.path.exists(png):
                os.remove(png)
    else:
        im = flaeche_zu_pil(fl)
        pil_format = FORMATE.get(endung, (None, endung.upper()))[1]
        opt = {}
        if pil_format in ("JPEG", "BMP") or (pil_format == "JPEG"):
            if hat_transparenz(im):
                hinten = _weiss(im)
                im = hinten
            im = im.convert("RGB")
        if pil_format == "JPEG":
            opt.update(quality=qualitaet, optimize=True)
            exif = _exif_ohne_drehung(exif_von)
            if exif:
                opt["exif"] = exif
        elif pil_format == "WEBP":
            opt.update(quality=qualitaet, method=4)
        elif pil_format == "TIFF":
            opt.update(compression="tiff_deflate")
        elif pil_format == "GIF":
            im = im.convert("RGB").convert("P", palette=1, colors=256)
        im.save(teil, pil_format, **opt)
    os.replace(teil, ziel)


def _weiss(im):
    from PIL import Image
    hinten = Image.new("RGBA", im.size, (255, 255, 255, 255))
    hinten.alpha_composite(im)
    return hinten


def _exif_ohne_drehung(pfad):
    if not pfad:
        return None
    try:
        from PIL import Image
        with Image.open(pfad) as alt:
            ex = alt.getexif()
            if not ex:
                return None
            ex[0x0112] = 1
            return ex.tobytes()
    except Exception:
        return None


def bilder_als_pdf(seiten, ziel):
    """mehrere Bildseiten -> ein PDF (je Bild eine Seite, 150 dpi)"""
    teil = ziel + ".schaukasten-teil"
    pdf = None
    for s in seiten:
        fl = s.fertiges_bild()
        b, h = fl.get_width() * 72 / 150, fl.get_height() * 72 / 150
        if pdf is None:
            pdf = cairo.PDFSurface(teil, b, h)
        else:
            pdf.set_size(b, h)
        cr = cairo.Context(pdf)
        cr.scale(b / fl.get_width(), h / fl.get_height())
        cr.set_source_surface(fl, 0, 0)
        cr.paint()
        pdf.show_page()
    pdf.finish()
    os.replace(teil, ziel)


def seiten_als_bilder(seiten, ordner, stamm, endung, dpi=150, qualitaet=88):
    """PDF-Seiten als Bilder exportieren; gibt die Dateinamen zurück"""
    namen = []
    for n, s in enumerate(seiten, 1):
        m = dpi / 72.0 if isinstance(s.quelle, PdfQuelle) else 1.0
        fl = s.rendern(m)
        name = os.path.join(ordner, "%s-%d.%s" % (stamm, n, endung) if len(seiten) > 1 else "%s.%s" % (stamm, endung))
        bild_schreiben(fl, name, endung, qualitaet)
        namen.append(name)
    return namen


def pdf_verkleinern(quelle, ziel):
    """mit Ghostscript (wenn da): Bilder auf 150 dpi, wie "Dateigröße reduzieren" am Mac"""
    gs = shutil.which("gs")
    if not gs:
        raise RuntimeError("Ghostscript fehlt")
    teil = ziel + ".schaukasten-teil"
    r = subprocess.run([gs, "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.6",
                        "-dPDFSETTINGS=/ebook", "-sOutputFile=" + teil, quelle], capture_output=True, text=True,
                       timeout=1800)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[:300] or "gs")
    os.replace(teil, ziel)


def seite_dreh_matrix(seite):
    w0, h0 = seite.grundgroesse()
    return dreh_matrix(seite.drehung, w0, h0)
