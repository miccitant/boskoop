#!/usr/bin/env python3
"""Prüft, dass im Schaukasten beim Sichern, Blättern und Schließen nichts verloren geht.
  python3 programme/schaukasten/pruefen.py [ORDNER]
ORDNER: Ordner, in dem das Modul „schaukasten“ liegt (Vorgabe: hier, zum Vergleichen mit einem alten Stand).
Läuft abgeschottet: eigenes HOME, eigener Bildschirm (Xvfb), eigener Sitzungsbus, kein Systembus."""
import os
import shutil
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
if os.environ.get("SCHAUKASTEN_PRUEFUNG") != "1":
    with tempfile.TemporaryDirectory(prefix="schaukasten-pruefung-") as h:
        u = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "DBUS_", "WAYLAND", "BOSKOOP_"))}
        u.update(HOME=h, XDG_CONFIG_HOME=h + "/config", XDG_DATA_HOME=h + "/daten", XDG_CACHE_HOME=h + "/cache",
                 XDG_RUNTIME_DIR=h, TMPDIR=h, GSETTINGS_BACKEND="memory", GIO_USE_VFS="local", NO_AT_BRIDGE="1",
                 DBUS_SYSTEM_BUS_ADDRESS="unix:path=/nicht/da", SCHAUKASTEN_PRUEFUNG="1", GDK_BACKEND="x11",
                 PYTHONDONTWRITEBYTECODE="1",
                 BOSKOOP_MARKIEREN=os.path.join(HIER, "..", "mac-gewohnheiten", "bildschirmfoto", "boskoop-markieren"))
        os.chmod(h, 0o700)
        sys.exit(subprocess.run(["xvfb-run", "-a", "-s", "-screen 0 1400x900x24", "dbus-run-session", "--",
                                 sys.executable, os.path.abspath(__file__)] + sys.argv[1:], env=u,
                                timeout=300).returncode)

sys.path.insert(0, os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else HIER)
import cairo  # noqa: E402
import pikepdf  # noqa: E402
from PIL import Image  # noqa: E402
from schaukasten import app as app_, modell, sichern  # noqa: E402
from schaukasten.fenster import Fenster  # noqa: E402
from gi.repository import Gtk  # noqa: E402

ORT = os.environ["HOME"]
schlecht = []


def pruefe(was, ok, dazu=""):
    print(("gut:    " if ok else "FEHLER: ") + was + ("" if ok or dazu == "" else "  (%s)" % (dazu,)), flush=True)
    if not ok:
        schlecht.append(was)


def warte(bis=None, sek=10.0):
    ende = time.time() + sek
    while time.time() < ende:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        if bis is not None and bis():
            return True
        time.sleep(0.01)
    return bis is None


def pdf(name, breiten):
    """PDF, dessen Seiten man an ihrer Breite erkennt"""
    p = os.path.join(ORT, name)
    fl = cairo.PDFSurface(p, breiten[0], 300)
    for b in breiten:
        fl.set_size(b, 300)
        c = cairo.Context(fl)
        c.rectangle(10, 10, 50, 50)
        c.fill()
        fl.show_page()
    fl.finish()
    return p


def breiten(p):
    with pikepdf.open(p) as d:
        return [round(float(s.mediabox[2])) for s in d.pages]


def bild(name, farbe):
    p = os.path.join(ORT, name)
    Image.new("RGB", (60, 40), farbe).save(p)
    return p


def farbe(p):
    with Image.open(p) as im:
        return im.convert("RGB").getpixel((5, 5))


def strich(f, quer=True):
    """im offenen Markieren-Modus eine Unterschrift einsetzen: ein langer Querstrich oder ein kurzer senkrechter"""
    f._unterschrift_einsetzen({"striche": [[(0, .5), (.5, .5), (1, .5)] if quer else [(.5, 0), (.5, .5), (.5, 1)]],
                               "verhaeltnis": 3})


fragen = []
Gtk.MessageDialog.run = lambda d: (fragen.append(d.get_property("text")), Gtk.ResponseType.CANCEL)[1]
ANW = app_.App()
ANW.register(None)


def fenster(*pfade):
    f = Fenster(ANW)
    f.win.show_all()
    f.oeffnen(list(pfade))
    warte(sek=0.6)
    return f


def sichern_und_warten(f):
    fertig = []
    f.sichern(danach=fertig.append)
    warte(lambda: fertig)
    warte(sek=0.3)
    return fertig


# 1. Seite von A nach B ziehen, erst A sichern, dann B
a, b = pdf("a.pdf", [200, 210, 220]), pdf("b.pdf", [400])
f = fenster(a, b)
da, db = f.dokumente
db.seiten.append(da.seiten.pop(0))
da.merken()
db.merken()
f.dokument_zeigen(da)
sichern_und_warten(f)
f.dokument_zeigen(db)
sichern_und_warten(f)
pruefe("verschobene Seite kommt im anderen PDF an", breiten(a) == [210, 220] and breiten(b) == [400, 200],
       (breiten(a), breiten(b)))
f.win.destroy()

# 2. Drehen, über das Original ausgeben, noch einmal sichern: nur einmal gedreht
c = pdf("c.pdf", [200])
f = fenster(c)
f.dok.seiten[0].drehung = 90
f.dok.merken()
sichern.pdf_schreiben(f.dok, c)
sichern_und_warten(f)
with pikepdf.open(c) as d:
    pruefe("Seite nach Export über das Original nur einmal gedreht", int(d.pages[0].obj.get("/Rotate", 0)) == 90,
           int(d.pages[0].obj.get("/Rotate", 0)))
f.win.destroy()

# 3. Farbe anpassen, weiterblättern, Fertig
rot, blau = bild("rot.png", (200, 0, 0)), bild("blau.png", (0, 0, 200))
f = fenster(rot, blau)
warte(lambda: f.dokumente[0].seiten[0].bereit())
f.farbe_anpassen()
warte(sek=0.3)
fa = f._farbe
f.dokument_zeigen(f.dokumente[1])
warte(lambda: f.dokumente[1].seiten[0].bereit())
warte(sek=0.3)
if fa.get_window():
    fa._ok()
warte(sek=1)
pruefe("Farbe anpassen: das zweite Bild bleibt, wie es ist", not f.dokumente[1].geaendert)
# dasselbe, wenn erst während des Rechnens geblättert wird
f.dokument_zeigen(f.dokumente[0])
f.farbe_anpassen()
warte(sek=0.3)
vorher = [d.stelle for d in f.dokumente]
f._farbe._ok()
f.dokument_zeigen(f.dokumente[1])
warte(sek=1)
nach = [d.stelle for d in f.dokumente]
pruefe("Farbe anpassen: Ergebnis landet im richtigen Bild", nach == [vorher[0] + 1, vorher[1]], (vorher, nach))
f.win.destroy()

# 4. Weiterarbeiten, während gesichert wird
e = pdf("e.pdf", [200, 210])
f = fenster(e)
f.drehen(90)
echt, halt = sichern.pdf_schreiben, [True]


def langsam(*x, **y):
    while halt[0]:
        time.sleep(0.01)
    return echt(*x, **y)


sichern.pdf_schreiben = langsam
fertig = []
f.sichern(danach=fertig.append)
warte(sek=0.2)
f.dok.seiten.pop(1)
f._geaendert([f.dok])
halt[0] = False
warte(lambda: fertig)
warte(sek=0.3)
sichern.pdf_schreiben = echt
pruefe("Änderung während des Sicherns bleibt erhalten", len(f.dok.seiten) == 1 and f.dok.geaendert,
       (len(f.dok.seiten), f.dok.geaendert))
sichern_und_warten(f)
with pikepdf.open(e) as d:
    pruefe("und kommt beim nächsten Sichern in die Datei, nur einmal gedreht",
           len(d.pages) == 1 and int(d.pages[0].obj.get("/Rotate", 0)) == 90,
           (len(d.pages), int(d.pages[0].obj.get("/Rotate", 0))))
pruefe("danach gilt alles als gesichert", not f.dok.geaendert)
f.win.destroy()

# 5. Schließen, während markiert wird
g = pdf("g.pdf", [300])
f = fenster(g)
f.markieren_starten()
warte(sek=0.3)
strich(f)
fragen.clear()
f.schliessen()
warte(sek=0.2)
pruefe("Schließen beim Markieren fragt nach", len(fragen) == 1, fragen)
if fragen:
    sichern_und_warten(f)

# 6. Gesicherte Unterschrift: sofort nach dem Öffnen weitermarkieren
if not fragen:              # alter Stand: die Datei mit Markierung eigens anlegen
    f = fenster(g)
    f.markieren_starten()
    warte(sek=0.3)
    strich(f)
    f._markieren_ende(True)
    sichern_und_warten(f)
f.win.destroy()


def schwarz(p):
    """Bildpunkte, die nicht weiß sind"""
    s = modell.oeffnen(p).seiten[0].rendern(2.0)
    return sum(1 for x in sichern.flaeche_zu_pil(s).convert("L").getdata() if x < 250)


mit = schwarz(g)
f = Fenster(ANW)
f.win.show_all()
f.oeffnen([g])
f.markieren_starten()       # noch bevor die alte Markierung im Hintergrund gelesen ist
warte(sek=1.5)
strich(f, quer=False)
f._markieren_ende(True)
sichern_und_warten(f)
pruefe("alte Markierung übersteht sofortiges Weitermarkieren", schwarz(g) > mit, (mit, schwarz(g)))
f.win.destroy()

# 7. Mehrseitiges TIFF: ⌘S darf die Datei nicht auf eine Seite kürzen
t = os.path.join(ORT, "fax.tif")
Image.new("RGB", (60, 40), "white").save(t, save_all=True, append_images=[Image.new("RGB", (60, 40), "gray")] * 2)
f = fenster(t)
warte(lambda: f.dok.seiten[0].bereit())
f.drehen(90)
unter = []
f.sichern_unter = lambda endung=None, danach=None: (unter.append(1), danach and danach(False))
sichern_und_warten(f)
with Image.open(t) as im:
    pruefe("mehrseitiges TIFF behält alle Seiten", im.n_frames == 3 and unter, im.n_frames)
f.win.destroy()

# 8. Gewöhnliches Bild sichern klappt weiter
r = bild("normal.png", (10, 200, 10))
f = fenster(r)
warte(lambda: f.dok.seiten[0].bereit())
f.drehen(90)
ok = sichern_und_warten(f)
with Image.open(r) as im:
    pruefe("einzelnes Bild wird wie bisher gesichert", ok == [True] and im.size == (40, 60) and not f.dok.geaendert,
           (ok, im.size))

# 9. Text im Bild: von selbst finden, mit der Maus markieren, kopieren; sonst bleibt alles wie vorher
if shutil.which("tesseract"):
    from gi.repository import Gdk

    def textbild(name, zeilen, b=900, h=300):
        fl_ = cairo.ImageSurface(cairo.FORMAT_RGB24, b, h)
        c_ = cairo.Context(fl_)
        c_.set_source_rgb(1, 1, 1)
        c_.paint()
        c_.set_source_rgb(0, 0, 0)
        c_.select_font_face("DejaVu Sans")
        c_.set_font_size(30)
        for n_, z_ in enumerate(zeilen):
            c_.move_to(40, 60 + 50 * n_)
            c_.show_text(z_)
        p_ = os.path.join(ORT, name)
        fl_.write_to_png(p_)
        return p_

    def maus(f, art, x, y):
        """x, y in Bildpixeln"""
        lx, ly, _b, _h = f.ansicht.lagen[0]
        ox, oy = f.ansicht.versatz()
        e = Gdk.Event.new(art)
        teil = e.motion if art == Gdk.EventType.MOTION_NOTIFY else e.button
        teil.window, teil.x, teil.y = f.ansicht.get_window(), lx - ox + x * f.ansicht.zoom, ly - oy + y * f.ansicht.zoom
        if art != Gdk.EventType.MOTION_NOTIFY:
            teil.button = 1
        {Gdk.EventType.MOTION_NOTIFY: f.ansicht._bewegung, Gdk.EventType.BUTTON_RELEASE: f.ansicht._los}.get(
            art, f.ansicht._druck)(f.ansicht, teil)

    def ziehen(f, x0, y0, x1, y1):
        maus(f, Gdk.EventType.BUTTON_PRESS, x0, y0)
        maus(f, Gdk.EventType.MOTION_NOTIFY, x1, y1)
        maus(f, Gdk.EventType.BUTTON_RELEASE, x1, y1)

    def ablage():
        return Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text()

    def erkannt(f):
        bt = f.dok.bildtext_jetzt()
        return bt is not None and bt.text

    f = fenster(textbild("text.png", ["Rechnung Nummer 4711", "Danke für die Bestellung"]))
    pruefe("Text im Bild wird von selbst gefunden", warte(lambda: erkannt(f), 20) and
           erkannt(f) == "Rechnung Nummer 4711\nDanke für die Bestellung", erkannt(f))
    pruefe("Knopf unten rechts erscheint", f.text_rahmen.get_reveal_child())
    bt = f.dok.bildtext_jetzt()
    n = bt.text.index("Nummer")
    a_, z_ = bt.rects[n], bt.rects[n + 5]
    ziehen(f, a_.x1 + 1, (a_.y1 + a_.y2) / 2, z_.x2 - 1, (a_.y1 + a_.y2) / 2)
    f.kopieren()
    pruefe("ein Wort mit der Maus markieren und kopieren", ablage() == "Nummer" and not f.ansicht.rechteck, ablage())
    maus(f, Gdk.EventType._2BUTTON_PRESS, bt.rects[1].x1 + 2, bt.rects[1].y1 + 5)
    pruefe("Doppelklick nimmt das Wort", f.ansicht.ausgewaehlter_text() == "Rechnung", f.ansicht.ausgewaehlter_text())
    ziehen(f, 500, 200, 700, 280)
    pruefe("neben dem Text: Rechteck wie bisher", f.ansicht.rechteck and not f.ansicht.textauswahl, f.ansicht.rechteck)
    f.alles_auswaehlen()
    pruefe("⌘A nimmt das ganze Bild", f.ansicht.rechteck == (0, 0, 900, 300), f.ansicht.rechteck)
    f.k_text.set_active(True)
    f.alles_auswaehlen()
    f.kopieren()
    pruefe("mit hervorgehobenem Text nimmt ⌘A den Text", ablage() == bt.text, ablage())
    warte(sek=0.3)
    f.drehen(90)
    pruefe("nach dem Drehen gilt der alte Text nicht mehr", not erkannt(f) and not f.ansicht.textauswahl and
           not f.k_text.get_active())
    f.widerrufen()
    pruefe("nach dem Widerrufen wieder da", warte(lambda: erkannt(f), 20))
    f.ansicht.rechteck = (0, 0, 900, 75)
    f.zuschneiden()
    pruefe("zugeschnitten: nur noch der sichtbare Text", warte(lambda: erkannt(f), 20) and
           erkannt(f) == "Rechnung Nummer 4711", erkannt(f))
    f.win.destroy()

    f = fenster(textbild("leer.png", []))
    warte(lambda: f.dok.bildtext_jetzt() is not None, 20)
    pruefe("ohne Text kein Knopf", f.dok.bildtext_jetzt() is not None and not f.text_rahmen.get_reveal_child())
    f.text_erkennen()
    pruefe("„Text erkennen“ sagt, dass keiner da ist", f.hinweis.get_reveal_child())
    f.win.destroy()

    f = fenster(textbild("eins.png", ["Erstes Bild"]), textbild("zwei.png", ["Zweites Bild"]))
    warte(lambda: f._text_lauf, 5)
    lauf = f._text_lauf and f._text_lauf[0]
    f.dokument_zeigen(f.dokumente[1])
    pruefe("Weiterblättern bricht die Erkennung ab", lauf and lauf.weg)
    pruefe("und liest dann das neue Bild", warte(lambda: erkannt(f), 20) and erkannt(f) == "Zweites Bild", erkannt(f))
    f.win.destroy()
else:
    print("übersprungen: Text im Bild (tesseract fehlt)")

print("%d Fehler" % len(schlecht))
sys.stdout.flush()
os._exit(1 if schlecht else 0)
