#!/usr/bin/env python3
"""Prüft die Knipskiste ohne Kamera und die iSight-Firmware ohne Mac.

  python3 programme/knipskiste/pruefen.py

1. Jeder Effekt läuft (GStreamer, 30 Bilder) und ist billig genug.
2. boskoop-isight liest die Firmware aus einem nachgebauten Apple-Treiber (auch weit hinten, wie bei 10.6/10.7)
   genau so aus wie ift-extract, und lehnt fremde Dateien ab.
3. Das Programm mit Testbild: Foto, Fotostreifen, Video werden gesichert und sind lesbar.
Braucht python3-gi, GStreamer (good, bad), GTK 3 und ein Display (sonst startet es Xvfb, falls vorhanden).
"""
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HIER, "..", ".."))
sys.path.insert(0, HIER)
FEHLER = []


def ok(bed, text):
    print(("  ok    " if bed else "  FEHLER ") + text)
    if not bed:
        FEHLER.append(text)


def effekte_pruefen():
    import gi
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst
    Gst.init(None)
    from knipskiste import effekte
    print("Effekte:")
    kennungen = set()
    for titel, felder in effekte.SEITEN:
        ok(len(felder) == 9 and felder[4][0] == "normal", "Seite %s: 9 Felder, Normal in der Mitte" % titel)
        for k, n, b in felder:
            if k == "normal":
                continue
            ok(k not in kennungen, "Effekt %s nur einmal" % k)
            kennungen.add(k)
            p = Gst.parse_launch("videotestsrc num-buffers=30 ! video/x-raw,width=640,height=480 ! videoconvert ! "
                                 "%s ! videoconvert ! fakesink" % b)
            t = time.time()
            p.set_state(Gst.State.PLAYING)
            m = p.get_bus().timed_pop_filtered(30 * Gst.SECOND, Gst.MessageType.EOS | Gst.MessageType.ERROR)
            dauer = (time.time() - t) / 30 * 1000
            p.set_state(Gst.State.NULL)
            ok(m is not None and m.type == Gst.MessageType.EOS and dauer < 25,
               "%-12s %-13s %4.1f ms/Bild" % (k, n, dauer))
    for verboten in ("shagadelictv", "radioactv", "optv", "vertigotv", "strobe"):
        ok(not any(verboten in b for _t, f in effekte.SEITEN for _k, _n, b in f), "kein Blink-Effekt %s" % verboten)


def isight_pruefen():
    print("iSight-Firmware:")
    prog = os.path.join(REPO, "programme", "kamera", "boskoop-isight")
    korrektur = [(0x2352, b"\xef\x02\x01"), (0x2373, b"\x08\x0b\x00"), (0x2377, b"\x0e\x03\x00"),
                 (0x2364, b"\x0e\x02\x00"), (0x2380, b"\x0e\x01\x00"), (0x23c6, b"\x0e\x02\x00")]
    rnd = random.Random(7)
    with tempfile.TemporaryDirectory() as t:
        for name, vorne in (("10.5", 0x3000), ("10.7-zwei-architekturen", 0x24000)):
            d = bytearray(rnd.randbytes(vorne)) + bytes([0xC2, 0x34, 0x06, 0x7E, 5, 0, 0, 0])
            saetze, adr = bytearray(), 0
            while adr < 0x2600:
                n = rnd.choice((16, 50, 64, 200, 512))
                s = bytes([n >> 8, n & 255, adr >> 8, adr & 255]) + rnd.randbytes(n)
                d += s
                saetze += s
                adr += n
            d += bytes(4) + bytes([0x80, 1, 0, 0]) + rnd.randbytes(5000)
            open(os.path.join(t, name), "wb").write(d)
            for o, w in korrektur:
                saetze[o:o + 3] = w
            r = subprocess.run([sys.executable, prog, "auslesen", os.path.join(t, name), os.path.join(t, "fw")])
            fw = open(os.path.join(t, "fw"), "rb").read() if r.returncode == 0 else b""
            ok(fw == bytes(saetze), "Treiber wie Mac OS X %s: Firmware gleich wie ift-extract (%d Bytes)" % (name, len(fw)))
        open(os.path.join(t, "fremd"), "wb").write(rnd.randbytes(80000))
        r = subprocess.run([sys.executable, prog, "auslesen", os.path.join(t, "fremd"), os.path.join(t, "x")])
        ok(r.returncode == 3, "fremde Datei wird abgelehnt")
        r = subprocess.run([sys.executable, prog, "status"], capture_output=True, text=True,
                           env=dict(os.environ, ISIGHT_WURZEL=t))
        ok(r.stdout.strip() == "keine", "status ohne iSight: keine")


def programm_pruefen():
    print("Programm mit Testbild:")
    heim = tempfile.mkdtemp()
    bild = os.path.join(heim, "test.png")
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    pb = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 640, 480)
    pb.fill(0x4A96E0FF)
    pb.savev(bild, "png", [], [])
    code = r'''
import sys, gi
gi.require_version("Gtk", "3.0")
from gi.repository import GLib
sys.path.insert(0, %r)
from knipskiste import app as A
a = A.App()
schritte = [("effekt", "strudel"), ("ausloesen", "foto"), ("warte", 4500), ("ausloesen", "vier"), ("warte", 9000),
            ("ausloesen", "video"), ("warte", 6000), ("stopp", None), ("warte", 3000)]
def weiter(i=0):
    f = a.fenster
    if i >= len(schritte):
        a.quit(); return False
    art, w = schritte[i]
    if art == "warte":
        GLib.timeout_add(w, weiter, i + 1); return False
    if art == "effekt": f.effekt_waehlen(w)
    if art == "ausloesen":
        f.modus_knoepfe[w].set_active(True); f.ausloesen()
    if art == "stopp": f.ausloesen()
    GLib.timeout_add(100, weiter, i + 1); return False
a.connect("activate", lambda *x: GLib.timeout_add(1500, weiter))
a.run(None)
''' % HIER
    env = dict(os.environ, HOME=heim, XDG_CONFIG_HOME=os.path.join(heim, ".config"),
               XDG_CACHE_HOME=os.path.join(heim, ".cache"), KNIPSKISTE_TESTBILD=bild, LANG="de_DE.UTF-8")
    env.pop("XDG_PICTURES_DIR", None)
    r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=120)
    ordner = None
    for wurzel, _d, dateien in os.walk(heim):
        if os.path.basename(wurzel) == "Knipskiste":
            ordner = wurzel
    dateien = sorted(os.listdir(ordner)) if ordner else []
    ok(r.returncode == 0, "Programm lief durch" + ("" if r.returncode == 0 else ": " + r.stderr[-400:]))
    fotos = [d for d in dateien if d.endswith(".jpg") and "Fotostreifen" not in d]
    streifen = [d for d in dateien if "Fotostreifen" in d]
    videos = [d for d in dateien if d.endswith((".mp4", ".webm"))]
    ok(len(fotos) == 1, "ein Foto gesichert")
    if streifen:
        s = GdkPixbuf.Pixbuf.new_from_file(os.path.join(ordner, streifen[0]))
        ok(s.get_height() > 4 * 400, "Fotostreifen mit vier Bildern (%d × %d)" % (s.get_width(), s.get_height()))
    else:
        ok(False, "Fotostreifen gesichert")
    if videos and shutil.which("ffprobe"):
        p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                            os.path.join(ordner, videos[0])], capture_output=True, text=True)
        try:
            dauer = float(p.stdout.strip())
        except ValueError:
            dauer = 0
        ok(dauer > 1, "Video lesbar (%.1f s)" % dauer)
    else:
        ok(bool(videos), "Video gesichert")
    shutil.rmtree(heim, ignore_errors=True)


def main():
    xvfb = None
    if not os.environ.get("DISPLAY") and shutil.which("Xvfb"):
        xvfb = subprocess.Popen(["Xvfb", ":93", "-screen", "0", "1280x900x24"], stderr=subprocess.DEVNULL)
        os.environ["DISPLAY"] = ":93"
        time.sleep(1)
    try:
        effekte_pruefen()
        isight_pruefen()
        programm_pruefen()
    finally:
        if xvfb:
            xvfb.terminate()
    print("\n%s" % ("Alles in Ordnung." if not FEHLER else "%d Fehler." % len(FEHLER)))
    return 1 if FEHLER else 0


if __name__ == "__main__":
    sys.exit(main())
