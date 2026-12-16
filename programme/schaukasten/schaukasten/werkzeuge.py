"""Bildwerkzeuge (Farbe anpassen, Größe, Hintergrund entfernen), Unterschriften und Texterkennung."""
import base64
import io
import json
import math
import os
import shutil
import subprocess
import tempfile
import threading

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, Gio  # noqa: E402
import cairo  # noqa: E402

from .text import _, anz  # noqa: E402
from .sichern import flaeche_zu_pil, pil_zu_flaeche  # noqa: E402

KONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "boskoop")


def im_hintergrund(arbeit, fertig, fehler=None):
    """arbeit() im Faden, fertig(ergebnis) danach im Hauptfaden"""
    def los():
        try:
            erg = arbeit()
        except Exception as e:     # noqa: BLE001
            if fehler:
                GLib.idle_add(lambda f=e: (fehler(f), False)[1])
            else:
                print("Schaukasten:", e)
            return
        GLib.idle_add(lambda: (fertig(erg), False)[1])
    threading.Thread(target=los, daemon=True).start()


# --------------------------------------------------------------------------- Farbe anpassen
REGLER = [  # name, Beschriftung, von, bis
    ("belichtung", _("Belichtung"), -2.0, 2.0),
    ("kontrast", _("Kontrast"), -1.0, 1.0),
    ("lichter", _("Lichter"), -1.0, 1.0),
    ("tiefen", _("Tiefen"), -1.0, 1.0),
    ("saettigung", _("Sättigung"), -1.0, 1.0),
    ("waerme", _("Farbtemperatur"), -1.0, 1.0),
    ("farbton", _("Farbton"), -1.0, 1.0),
    ("sepia", _("Sepia"), 0.0, 1.0),
    ("schaerfe", _("Schärfe"), -1.0, 1.0),
]


def anpassen(im, w):
    """PIL-Bild mit den Reglerwerten w (dict) bearbeiten"""
    from PIL import Image, ImageEnhance, ImageOps
    alpha = im.getchannel("A") if im.mode == "RGBA" else None
    rgb = im.convert("RGB")
    if w.get("auto"):
        rgb = ImageOps.autocontrast(rgb, cutoff=0.5)
    e = 2 ** w.get("belichtung", 0)
    li, ti = w.get("lichter", 0), w.get("tiefen", 0)
    wa, ft = w.get("waerme", 0), w.get("farbton", 0)
    kanal = (1 + 0.16 * wa, 1 - 0.08 * ft, 1 - 0.16 * wa)
    lut = []
    for k in range(3):
        for v in range(256):
            x = v / 255 * e
            x = x + ti * 0.6 * x * (1 - x) ** 2 * 4 if x < 1 else x       # Tiefen heben/senken
            x = x + li * 0.6 * x ** 2 * (1 - x) * 4 if x < 1 else x       # Lichter
            x = x * kanal[k]
            lut.append(max(0, min(255, int(round(x * 255)))))
    rgb = rgb.point(lut)
    if w.get("kontrast", 0):
        rgb = ImageEnhance.Contrast(rgb).enhance(1 + w["kontrast"] * (0.9 if w["kontrast"] > 0 else 1))
    if w.get("saettigung", 0):
        rgb = ImageEnhance.Color(rgb).enhance(1 + w["saettigung"])
    if w.get("sepia", 0):
        grau = ImageOps.grayscale(rgb)
        sep = ImageOps.colorize(grau, (40, 26, 13), (255, 240, 192))
        rgb = Image.blend(rgb, sep, w["sepia"])
    if w.get("schaerfe", 0):
        rgb = ImageEnhance.Sharpness(rgb).enhance(1 + w["schaerfe"] * 1.5)
    if alpha is not None:
        rgb = rgb.convert("RGBA")
        rgb.putalpha(alpha)
    return rgb


class FarbeAnpassen(Gtk.Window):
    """kleines schwebendes Fenster wie am Mac; Änderungen sieht man sofort im Bild"""

    def __init__(self, fenster, seite, fertig):
        super().__init__(title=_("Farbe anpassen"), transient_for=fenster.win)
        self.set_type_hint(Gdk.WindowTypeHint.UTILITY)
        self.set_resizable(False)
        self.fenster, self.seite, self.fertig = fenster, seite, fertig
        self.werte = {n: 0.0 for n, *_r in REGLER}
        self.werte["auto"] = False
        voll = seite.rendern(1.0)
        # Vorschau auf Bildschirmgröße verkleinert (schnell)
        f = min(1.0, 1400 / max(voll.get_width(), voll.get_height()))
        self.voll = voll
        self.klein = flaeche_zu_pil(voll)
        if f < 1:
            self.klein = self.klein.resize((max(1, int(voll.get_width() * f)), max(1, int(voll.get_height() * f))))
        self._laeuft = False
        self._nochmal = False
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_border_width(14)
        self.add(box)
        gitter = Gtk.Grid(column_spacing=10, row_spacing=6)
        self.skalen = {}
        for z, (name, text, von, bis) in enumerate(REGLER):
            lab = Gtk.Label(label=text, xalign=1)
            sk = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, von, bis, (bis - von) / 200)
            sk.set_draw_value(False)
            sk.set_value(0)
            sk.set_size_request(200, -1)
            sk.add_mark(0, Gtk.PositionType.BOTTOM, None)
            sk.connect("value-changed", self._geaendert, name)
            self.skalen[name] = sk
            gitter.attach(lab, 0, z, 1, 1)
            gitter.attach(sk, 1, z, 1, 1)
        box.pack_start(gitter, False, False, 0)
        knoepfe = Gtk.Box(spacing=6)
        auto = Gtk.Button(label=_("Automatisch"))
        auto.connect("clicked", self._auto)
        zur = Gtk.Button(label=_("Alles zurücksetzen"))
        zur.connect("clicked", self._zurueck)
        ok = Gtk.Button(label=_("Fertig"))
        ok.get_style_context().add_class("suggested-action")
        ok.connect("clicked", self._ok)
        ab = Gtk.Button(label=_("Abbrechen"))
        ab.connect("clicked", lambda *_: self.destroy())
        knoepfe.pack_start(auto, False, False, 0)
        knoepfe.pack_start(zur, False, False, 0)
        knoepfe.pack_end(ok, False, False, 0)
        knoepfe.pack_end(ab, False, False, 0)
        box.pack_start(knoepfe, False, False, 0)
        self.connect("destroy", lambda *_: self.fenster.ansicht.ueberschreiben.clear() or
                     self.fenster.ansicht.queue_draw())
        self.show_all()

    def _geaendert(self, sk, name):
        self.werte[name] = sk.get_value()
        self._rechnen()

    def _auto(self, *_a):
        self.werte["auto"] = not self.werte["auto"]
        self._rechnen()

    def _zurueck(self, *_a):
        for n, sk in self.skalen.items():
            sk.set_value(0)
        self.werte["auto"] = False
        self._rechnen()

    def _rechnen(self):
        if self._laeuft:
            self._nochmal = True
            return
        self._laeuft = True
        w = dict(self.werte)

        def fertig(im):
            self._laeuft = False
            if self.get_window() is None:
                return
            self.fenster.ansicht.ueberschreiben[0] = pil_zu_flaeche(im)
            self.fenster.ansicht.queue_draw()
            if self._nochmal:
                self._nochmal = False
                self._rechnen()
        im_hintergrund(lambda: anpassen(self.klein, w), fertig)

    def _ok(self, *_a):
        w = dict(self.werte)
        self.hide()
        self.fenster.arbeitet(_("Farben werden angewendet …"))

        def fertig(fl):
            self.fenster.arbeitet(None)
            self.fertig(fl)
            self.destroy()
        im_hintergrund(lambda: pil_zu_flaeche(anpassen(flaeche_zu_pil(self.voll), w)), fertig)


# --------------------------------------------------------------------------- Größe anpassen
def groesse_dialog(fenster, seite, fertig):
    w0, h0 = seite.groesse()
    d = Gtk.Dialog(title=_("Größe anpassen"), transient_for=fenster.win, modal=True)
    d.add_buttons(_("Abbrechen"), Gtk.ResponseType.CANCEL, _("OK"), Gtk.ResponseType.OK)
    d.set_default_response(Gtk.ResponseType.OK)
    g = Gtk.Grid(column_spacing=10, row_spacing=8)
    g.set_border_width(14)
    d.get_content_area().add(g)
    einheit = Gtk.ComboBoxText()
    for k, t in (("px", _("Pixel")), ("%", _("Prozent")), ("cm", _("cm (bei 300 dpi)"))):
        einheit.append(k, t)
    einheit.set_active_id("px")
    b = Gtk.SpinButton.new_with_range(1, 100000, 1)
    h = Gtk.SpinButton.new_with_range(1, 100000, 1)
    b.set_value(w0)
    h.set_value(h0)
    prop = Gtk.CheckButton(label=_("Proportional skalieren"))
    prop.set_active(True)
    info = Gtk.Label(xalign=0)
    info.get_style_context().add_class("dim-label")
    g.attach(Gtk.Label(label=_("Breite:"), xalign=1), 0, 0, 1, 1)
    g.attach(b, 1, 0, 1, 1)
    g.attach(einheit, 2, 0, 1, 2)
    g.attach(Gtk.Label(label=_("Höhe:"), xalign=1), 0, 1, 1, 1)
    g.attach(h, 1, 1, 1, 1)
    g.attach(prop, 1, 2, 2, 1)
    g.attach(info, 0, 3, 3, 1)
    zustand = {"sperre": False}

    def in_px(v, achse):
        e = einheit.get_active_id()
        basis = w0 if achse == 0 else h0
        return v if e == "px" else (basis * v / 100 if e == "%" else v / 2.54 * 300)

    def von_px(px, achse):
        e = einheit.get_active_id()
        basis = w0 if achse == 0 else h0
        return px if e == "px" else (px / basis * 100 if e == "%" else px / 300 * 2.54)

    def info_neu():
        nb, nh = round(in_px(b.get_value(), 0)), round(in_px(h.get_value(), 1))
        info.set_text(_("Neue Größe: %d × %d Pixel (vorher %d × %d)") % (nb, nh, w0, h0))

    def geaendert(sp, achse):
        if zustand["sperre"]:
            return
        if prop.get_active():
            zustand["sperre"] = True
            px = in_px(sp.get_value(), achse)
            f = px / (w0 if achse == 0 else h0)
            andere = h if achse == 0 else b
            andere.set_value(von_px((h0 if achse == 0 else w0) * f, 1 - achse))
            zustand["sperre"] = False
        info_neu()

    def einheit_neu(*_a):
        zustand["sperre"] = True
        e = einheit.get_active_id()
        for sp in (b, h):
            sp.set_digits(0 if e == "px" else 1)
        b.set_value(von_px(zustand.get("pb", w0), 0))
        h.set_value(von_px(zustand.get("ph", h0), 1))
        zustand["sperre"] = False
        info_neu()

    def merken(*_a):
        zustand["pb"], zustand["ph"] = in_px(b.get_value(), 0), in_px(h.get_value(), 1)

    b.connect("value-changed", geaendert, 0)
    h.connect("value-changed", geaendert, 1)
    for sp in (b, h):
        sp.connect("value-changed", merken)
        sp.set_activates_default(True)
    einheit.connect("changed", einheit_neu)
    info_neu()
    d.show_all()
    if d.run() == Gtk.ResponseType.OK:
        nb, nh = max(1, round(in_px(b.get_value(), 0))), max(1, round(in_px(h.get_value(), 1)))
        d.destroy()
        if (nb, nh) == (round(w0), round(h0)):
            return
        voll = seite.rendern(1.0)
        fenster.arbeitet(_("Größe wird geändert …"))

        def arbeit():
            from PIL import Image
            return pil_zu_flaeche(flaeche_zu_pil(voll).resize((nb, nh), Image.LANCZOS))

        def fertig2(fl):
            fenster.arbeitet(None)
            fertig(fl)
        im_hintergrund(arbeit, fertig2)
    else:
        d.destroy()


# --------------------------------------------------------------------------- Hintergrund entfernen
def hintergrund_entfernen(fl, toleranz=34):
    """einfarbigen Hintergrund (vom Rand her zusammenhängend) durchsichtig machen"""
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    im = flaeche_zu_pil(fl).convert("RGBA")
    rgb = im.convert("RGB")
    b, h = rgb.size
    maske = Image.new("L", (b + 2, h + 2), 0)
    # Rand einen Pixel breit mit der jeweiligen Randfarbe, dann von außen füllen
    gross = Image.new("RGB", (b + 2, h + 2))
    gross.paste(rgb, (1, 1))
    marke = (1, 2, 3)
    punkte = [(x, 1) for x in range(1, b + 1, max(1, b // 40))] + [(x, h) for x in range(1, b + 1, max(1, b // 40))] + \
             [(1, y) for y in range(1, h + 1, max(1, h // 40))] + [(b, y) for y in range(1, h + 1, max(1, h // 40))]
    for p in punkte:
        if gross.getpixel(p) != marke:
            ImageDraw.floodfill(gross, p, marke, thresh=toleranz)
    weg = Image.eval(ImageChops.difference(gross, Image.new("RGB", gross.size, marke)).convert("L"),
                     lambda v: 255 if v == 0 else 0)
    maske = ImageChops.invert(weg).crop((1, 1, b + 1, h + 1)).filter(ImageFilter.GaussianBlur(0.8))
    a = ImageChops.multiply(im.getchannel("A"), maske)
    im.putalpha(a)
    return pil_zu_flaeche(im)


# --------------------------------------------------------------------------- Unterschriften
DATEI_UNTERSCHRIFTEN = os.path.join(KONFIG, "unterschriften.json")


def unterschriften_lesen():
    try:
        with open(DATEI_UNTERSCHRIFTEN) as d:
            liste = json.load(d)
    except (OSError, ValueError):
        return []
    for u in liste:
        if "png" in u:
            u["png"] = base64.b64decode(u["png"])
    return liste


def unterschriften_schreiben(liste):
    aus = []
    for u in liste:
        u = dict(u)
        if "png" in u:
            u["png"] = base64.b64encode(u["png"]).decode()
        aus.append(u)
    os.makedirs(KONFIG, exist_ok=True)
    with open(DATEI_UNTERSCHRIFTEN + ".neu", "w") as d:
        json.dump(aus, d)
    os.chmod(DATEI_UNTERSCHRIFTEN + ".neu", 0o600)
    os.replace(DATEI_UNTERSCHRIFTEN + ".neu", DATEI_UNTERSCHRIFTEN)


def unterschrift_malen(cr, u, b, h, farbe=(0.08, 0.10, 0.25)):
    """Vorschau einer Unterschrift in b×h"""
    v = u.get("verhaeltnis", 3)
    if b / h > v:
        uw, uh = h * v, h
    else:
        uw, uh = b, b / v
    x0, y0 = (b - uw) / 2, (h - uh) / 2
    if "png" in u:
        try:
            fl = cairo.ImageSurface.create_from_png(io.BytesIO(u["png"]))
        except Exception:
            return
        cr.save()
        cr.translate(x0, y0)
        cr.scale(uw / fl.get_width(), uh / fl.get_height())
        cr.set_source_surface(fl, 0, 0)
        cr.paint()
        cr.restore()
        return
    cr.set_source_rgb(*farbe)
    cr.set_line_width(max(1.0, uw * u.get("staerke", 0.008)))
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    for s in u["striche"]:
        if not s:
            continue
        cr.move_to(x0 + s[0][0] * uw, y0 + s[0][1] * uh)
        for p in s[1:]:
            cr.line_to(x0 + p[0] * uw, y0 + p[1] * uh)
        cr.stroke()


class UnterschriftNeu(Gtk.Dialog):
    """Unterschrift mit Trackpad oder Maus zeichnen (oder aus einem Foto übernehmen)"""

    def __init__(self, eltern):
        super().__init__(title=_("Neue Unterschrift"), transient_for=eltern, modal=True)
        self.set_default_size(560, -1)
        self.striche = []
        self.png = None
        box = self.get_content_area()
        box.set_spacing(8)
        box.set_border_width(14)
        hinweis = Gtk.Label(label=_("Unterschreibe mit gedrückter Taste auf dem Trackpad (oder mit der Maus) "
                                    "auf der Linie."), xalign=0)
        hinweis.set_line_wrap(True)
        box.pack_start(hinweis, False, False, 0)
        self.blatt = Gtk.DrawingArea()
        self.blatt.set_size_request(520, 200)
        self.blatt.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_MOTION_MASK |
                              Gdk.EventMask.BUTTON_RELEASE_MASK)
        self.blatt.connect("draw", self._malen)
        self.blatt.connect("button-press-event", self._druck)
        self.blatt.connect("motion-notify-event", self._zug)
        rahmen = Gtk.Frame()
        rahmen.add(self.blatt)
        box.pack_start(rahmen, True, True, 0)
        leiste = Gtk.Box(spacing=6)
        weg = Gtk.Button(label=_("Löschen"))
        weg.connect("clicked", self._leeren)
        foto = Gtk.Button(label=_("Aus einem Foto …"))
        foto.set_tooltip_text(_("Unterschrift auf weißem Papier fotografieren oder scannen, dann hier wählen."))
        foto.connect("clicked", self._foto)
        leiste.pack_start(weg, False, False, 0)
        leiste.pack_start(foto, False, False, 0)
        box.pack_start(leiste, False, False, 0)
        self.add_buttons(_("Abbrechen"), Gtk.ResponseType.CANCEL, _("Fertig"), Gtk.ResponseType.OK)
        self.set_response_sensitive(Gtk.ResponseType.OK, False)
        self.show_all()

    def _malen(self, w, cr):
        a = w.get_allocation()
        cr.set_source_rgb(1, 1, 1)
        cr.paint()
        cr.set_source_rgba(0, 0, 0, 0.25)
        cr.set_line_width(1)
        cr.move_to(30, a.height * 0.72 + 0.5)
        cr.line_to(a.width - 30, a.height * 0.72 + 0.5)
        cr.stroke()
        if self.png:
            unterschrift_malen(cr, {"png": self.png, "verhaeltnis": self.verhaeltnis}, a.width, a.height)
            return
        cr.set_source_rgb(0.08, 0.10, 0.25)
        cr.set_line_width(2.6)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        for s in self.striche:
            cr.move_to(*s[0])
            if len(s) == 1:
                cr.line_to(s[0][0] + 0.1, s[0][1])
            for i in range(1, len(s) - 1):
                mx, my = (s[i][0] + s[i + 1][0]) / 2, (s[i][1] + s[i + 1][1]) / 2
                cr.curve_to(s[i][0], s[i][1], s[i][0], s[i][1], mx, my)
            if len(s) > 1:
                cr.line_to(*s[-1])
            cr.stroke()

    def _druck(self, w, e):
        if self.png:
            self.png = None
        self.striche.append([(e.x, e.y)])
        self.set_response_sensitive(Gtk.ResponseType.OK, True)
        w.queue_draw()

    def _zug(self, w, e):
        if self.striche and e.state & Gdk.ModifierType.BUTTON1_MASK:
            p = self.striche[-1][-1]
            if math.hypot(e.x - p[0], e.y - p[1]) >= 1.5:
                self.striche[-1].append((e.x, e.y))
                w.queue_draw()

    def _leeren(self, *_a):
        self.striche, self.png = [], None
        self.set_response_sensitive(Gtk.ResponseType.OK, False)
        self.blatt.queue_draw()

    def _foto(self, *_a):
        d = Gtk.FileChooserNative.new(_("Foto der Unterschrift wählen"), self, Gtk.FileChooserAction.OPEN, None, None)
        f = Gtk.FileFilter()
        f.add_pixbuf_formats()
        d.set_filter(f)
        if d.run() != Gtk.ResponseType.ACCEPT:
            return
        pfad = d.get_filename()
        try:
            self.png, self.verhaeltnis = foto_zu_unterschrift(pfad)
        except Exception as e:      # noqa: BLE001
            print("Schaukasten: Unterschrift aus Foto:", e)
            return
        self.striche = []
        self.set_response_sensitive(Gtk.ResponseType.OK, True)
        self.blatt.queue_draw()

    def ergebnis(self):
        if self.png:
            return {"png": self.png, "verhaeltnis": self.verhaeltnis}
        pkte = [p for s in self.striche for p in s]
        x0, y0 = min(p[0] for p in pkte), min(p[1] for p in pkte)
        x1, y1 = max(p[0] for p in pkte), max(p[1] for p in pkte)
        rand = 4
        x0, y0, x1, y1 = x0 - rand, y0 - rand, x1 + rand, y1 + rand
        b, h = max(x1 - x0, 1), max(y1 - y0, 1)
        return {"striche": [[(round((p[0] - x0) / b, 4), round((p[1] - y0) / h, 4)) for p in s] for s in self.striche],
                "verhaeltnis": b / h, "staerke": 2.6 / b}


def foto_zu_unterschrift(pfad):
    """dunkle Tinte auf hellem Papier -> PNG mit durchsichtigem Hintergrund, auf die Schrift zugeschnitten"""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(pfad)).convert("L")
    im.thumbnail((1600, 1600))
    im = ImageOps.autocontrast(im, cutoff=1)
    # Tinte = dunkel; weiche Kante zwischen 150 und 215
    alpha = im.point(lambda v: 255 if v < 150 else (0 if v > 215 else int((215 - v) / 65 * 255)))
    box = alpha.getbbox()
    if not box:
        raise ValueError("keine Schrift gefunden")
    alpha = alpha.crop(box)
    tinte = Image.new("RGBA", alpha.size, (20, 26, 64, 0))
    tinte.putalpha(alpha)
    puffer = io.BytesIO()
    tinte.save(puffer, "PNG")
    return puffer.getvalue(), alpha.width / max(alpha.height, 1)


class UnterschriftKnopf(Gtk.MenuButton):
    """Knopf in der Markieren-Leiste: gespeicherte Unterschriften einsetzen, neue anlegen"""

    def __init__(self, fenster, einsetzen):
        super().__init__()
        self.fenster, self.einsetzen = fenster, einsetzen
        self.set_tooltip_text(_("Unterschrift"))
        bild = Gtk.DrawingArea()
        bild.set_size_request(24, 20)
        bild.connect("draw", self._symbol)
        self.add(bild)
        self.pop = Gtk.Popover()
        self.pop.get_style_context().add_class("markieren-pop")
        self.set_popover(self.pop)
        self.connect("toggled", lambda k: k.get_active() and self._fuellen())

    def _symbol(self, w, cr):
        f = w.get_style_context().get_color(w.get_state_flags())
        cr.set_source_rgba(f.red, f.green, f.blue, f.alpha)
        cr.set_line_width(1.6)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.move_to(3, 13)
        cr.curve_to(6, 3, 9, 3, 8, 11)
        cr.curve_to(7, 17, 11, 10, 13, 9)
        cr.curve_to(15, 8, 14, 13, 17, 12)
        cr.curve_to(19, 11, 20, 10, 21, 10)
        cr.stroke()
        cr.set_line_width(1)
        cr.move_to(3, 17.5)
        cr.line_to(21, 17.5)
        cr.stroke()

    def _fuellen(self):
        for k in self.pop.get_children():
            self.pop.remove(k)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.set_border_width(6)
        liste = unterschriften_lesen()
        for n, u in enumerate(liste):
            zeile = Gtk.Box(spacing=4)
            k = Gtk.Button()
            k.get_style_context().add_class("wahl")
            d = Gtk.DrawingArea()
            d.set_size_request(200, 60)
            d.connect("draw", lambda w, cr, u=u: unterschrift_malen(cr, u, w.get_allocated_width(),
                                                                   w.get_allocated_height()))
            k.add(d)
            k.connect("clicked", lambda _k, u=u: (self.pop.popdown(), self.einsetzen(u)))
            weg = Gtk.Button.new_from_icon_name("window-close-symbolic", Gtk.IconSize.MENU)
            weg.set_relief(Gtk.ReliefStyle.NONE)
            weg.set_valign(Gtk.Align.CENTER)
            weg.set_tooltip_text(_("Unterschrift löschen"))
            weg.connect("clicked", self._loeschen, n)
            zeile.pack_start(k, True, True, 0)
            zeile.pack_start(weg, False, False, 0)
            box.pack_start(zeile, False, False, 0)
        if not liste:
            lab = Gtk.Label(label=_("Noch keine Unterschrift gesichert."))
            lab.get_style_context().add_class("dim-label")
            lab.set_margin_top(6)
            lab.set_margin_bottom(6)
            box.pack_start(lab, False, False, 0)
        neu = Gtk.ModelButton(text=_("Unterschrift erstellen …"))
        neu.connect("clicked", lambda *_: GLib.idle_add(self._neu))
        box.pack_start(Gtk.Separator(), False, False, 2)
        box.pack_start(neu, False, False, 0)
        box.show_all()
        self.pop.add(box)

    def _loeschen(self, _k, n):
        liste = unterschriften_lesen()
        if 0 <= n < len(liste):
            del liste[n]
            unterschriften_schreiben(liste)
        self._fuellen()

    def _neu(self):
        d = UnterschriftNeu(self.fenster.win)
        if d.run() == Gtk.ResponseType.OK:
            u = d.ergebnis()
            liste = unterschriften_lesen()
            liste.append(u)
            unterschriften_schreiben(liste)
            d.destroy()
            self.einsetzen(u)
        else:
            d.destroy()
        return False


# --------------------------------------------------------------------------- Texterkennung
def tesseract_da():
    return shutil.which("tesseract") is not None


def ocr_sprachen():
    try:
        r = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True, timeout=10)
        da = set(r.stdout.split()[1:]) if r.returncode == 0 else set()
    except Exception:
        da = set()
    wahl = [s for s in ("deu", "eng") if s in da]
    return "+".join(wahl or ["eng"])


def ocr_bild_text(fl):
    """Text eines Bildes (Bildschirmfoto, Foto eines Zettels)"""
    with tempfile.TemporaryDirectory(prefix="schaukasten-ocr-") as t:
        png = os.path.join(t, "s.png")
        im = flaeche_zu_pil(fl)
        if im.mode == "RGBA":
            from .sichern import _weiss
            im = _weiss(im)
        im.convert("RGB").save(png)
        r = subprocess.run(["tesseract", png, "stdout", "-l", ocr_sprachen()], capture_output=True, text=True,
                           timeout=600)
        return r.stdout.strip()


def ocr_pdf_quelle(q, indizes, fortschritt=None):
    """Textschicht (unsichtbar) für die Seiten indizes einer PdfQuelle; gibt neue PDF-Bytes zurück.
    Wie bei OCRmyPDF: Seite mit 300 dpi rechnen, tesseract macht ein reines Text-PDF, das kommt unter die Seite."""
    import pikepdf
    import gi as _gi
    _gi.require_version("Poppler", "0.18")
    sprachen = ocr_sprachen()
    with tempfile.TemporaryDirectory(prefix="schaukasten-ocr-") as t:
        if q.daten is not None:
            pdf = pikepdf.open(io.BytesIO(q.daten), password=q.passwort or "")
        else:
            pdf = pikepdf.open(q.pfad, password=q.passwort or "")
        for n, i in enumerate(indizes):
            if fortschritt:
                GLib.idle_add(fortschritt, n, len(indizes))
            seite = q.seite(i)
            w, h = seite.get_size()
            m = 300 / 72
            fl = cairo.ImageSurface(cairo.FORMAT_RGB24, int(w * m), int(h * m))
            cr = cairo.Context(fl)
            cr.set_source_rgb(1, 1, 1)
            cr.paint()
            cr.scale(m, m)
            seite.render_for_printing(cr)
            png = os.path.join(t, "s%d.png" % i)
            fl.write_to_png(png)
            del fl, cr
            aus = os.path.join(t, "s%d" % i)
            r = subprocess.run(["tesseract", png, aus, "-l", sprachen, "--dpi", "300", "-c", "textonly_pdf=1", "pdf"],
                               capture_output=True, text=True, timeout=900)
            os.remove(png)
            if r.returncode != 0 or not os.path.exists(aus + ".pdf"):
                continue
            tp = pikepdf.open(aus + ".pdf")
            pdf.pages[i].add_underlay(tp.pages[0])
        puffer = io.BytesIO()
        pdf.save(puffer)
        pdf.close()
        return puffer.getvalue()


def paket_installieren(pakete, fertig, eltern=None):
    """Zusatzpakete über das boskoop-Passwortfenster nachladen (pkexec apt-get), ohne Terminal"""
    try:
        p = Gio.Subprocess.new(["pkexec", "env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install", "-y",
                                "--no-install-recommends"] + pakete,
                               Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_PIPE)
    except GLib.Error as e:
        fertig(False, e.message)
        return

    def ende(proc, res):
        try:
            ok, _aus, fehler = proc.communicate_utf8_finish(res)
        except GLib.Error as e:
            fertig(False, e.message)
            return
        fertig(proc.get_successful(), fehler or "")
    p.communicate_utf8_async(None, None, ende)


__all__ = ["anz"]
