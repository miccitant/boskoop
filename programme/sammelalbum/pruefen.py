#!/usr/bin/python3
"""Prüft das Sammelalbum:  /usr/bin/python3 programme/sammelalbum/pruefen.py

1. Ablage: Dateinamen, nie überschreiben, Links, Reihenfolge, Suche.
2. Deuten: was Firefox, Chrome, Spürnase, LibreOffice und KeePassXC anbieten, wird richtig verstanden.
3. Das Programm in einer eigenen Sitzung (Xvfb): einsetzen, blättern, löschen, widerrufen, und mit der Maus auf
   ein Textfeld, einen Dateimanager (Thunar) und in das Album gezogen.
Braucht python3-gi, GTK 3; für Teil 3 Xvfb, xfwm4, xdotool, thunar, dbus-run-session (fehlt etwas, entfällt Teil 3).
"""
import http.server
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HIER = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.join(HIER, "boskoop-sammelalbum")
sys.path.insert(0, HIER)
FEHLER = []


def ok(bed, text, mehr=""):
    print(("  ok      " if bed else "  FEHLER  ") + text + ("" if bed else "  %r" % (mehr,)), flush=True)
    if not bed:
        FEHLER.append(text)


def warten(bed, sek=8):
    ende = time.time() + sek
    while time.time() < ende:
        w = bed()
        if w:
            return w
        time.sleep(0.05)
    return bed()


def png():
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    pb = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 64, 40)
    pb.fill(0x2F9A86FF)
    return pb.save_to_bufferv("png", [], [])[1]


def ablage_pruefen(A, o):
    print("Ablage:")
    p = A.text_ablegen("  Erste Zeile: a/b\\c?\nzweite", "https://example.org/x")
    ok(os.path.basename(p) == "Erste Zeile a b c.txt", "Dateiname aus der ersten Zeile", p)
    ok(open(p).read() == "  Erste Zeile: a/b\\c?\nzweite", "Text unverändert gespeichert")
    p2 = A.text_ablegen("Erste Zeile: a/b\\c?\nanderes")
    ok(p2 != p and p2.endswith(" 2.txt"), "gleicher Name überschreibt nichts", p2)
    ok(A.text_ablegen(" \n ") is None, "leerer Text wird nicht abgelegt")
    ok(not os.path.basename(A.text_ablegen("..versteckt")).startswith("."), "keine versteckten Dateien")
    ok(len(os.path.basename(A.text_ablegen("漢" * 300)).encode()) <= 200, "langer Name bleibt gültig")
    p = A.text_ablegen("https://www.example.org/pfad?a=1")
    ok(p.endswith(".desktop") and A.link_lesen(p) == ("https://www.example.org/pfad?a=1", "example.org/pfad"),
       "eine Adresse als Text wird ein Link", A.link_lesen(p))
    p = A.link_ablegen("https://example.org/a\\nExec=x", "Titel\nExec=boese")
    ok("\nExec" not in open(p).read(), "kein fremdes Feld in der Link-Datei", open(p).read())
    ok(A.web_adresse("javascript:alert(1)") is None and A.web_adresse("file:///etc/passwd") is None
       and A.web_adresse("zwei wörter") is None, "nur Web- und Mailadressen sind Links")
    with open(os.path.join(o, "Programm.desktop"), "w") as d:
        d.write("[Desktop Entry]\nType=Application\nName=X\nExec=xterm\n")
    with open(os.path.join(o, "notiz.pdf"), "w") as d:
        d.write("x")
    s = A.seiten(o)
    ok(not any("Programm" in x.pfad or x.pfad.endswith("pdf") for x in s), "Programmstarter und Fremdes sind keine Seiten")
    ok([x.zeit for x in s] == sorted((x.zeit for x in s), reverse=True) and s[0].art == "link", "neueste zuerst")
    ok([x.pfad for x in s if x.passt("ZWEITE erste")] == [x.pfad for x in s if x.titel == "Erste Zeile a b c"],
       "Suche im Inhalt, mehrere Wörter")
    q = next((x for x in s if x.titel == "Erste Zeile a b c")).quelle()
    ok(q in ("https://example.org/x", None), "Herkunft gemerkt" + ("" if q else " (Dateisystem kann es nicht)"), q)
    r = subprocess.run([sys.executable, STARTER, "--text"], input="aus der Lupe".encode(), timeout=20)
    ok(r.returncode == 0 and os.path.exists(os.path.join(o, "aus der Lupe.txt")), "--text legt ohne Fenster ab")


def deuten_pruefen(U):
    print("Deuten:")
    bild = png()
    u16 = lambda t: t.encode("utf-16-le")     # noqa: E731
    lone = b'<meta charset="utf-8"><img src="https://e.org/b.png" alt="Apfel">'
    for name, d, soll in (
            ("Datei aus der Spürnase", {"text/uri-list": b"file:///tmp/a%20b.png\r\nfile:///tmp/c.txt\r\n"},
             [("datei", "/tmp/a b.png"), ("datei", "/tmp/c.txt")]),
            ("Link aus Firefox", {"text/x-moz-url": u16("https://e.org/\nTitel"), "text/uri-list": b"https://e.org/",
                                  "text/plain": b"https://e.org/", "text/html": b'<a href="https://e.org/">Titel</a>'},
             [("link", "https://e.org/", "Titel")]),
            ("Link aus Chrome", {"_NETSCAPE_URL": b"https://e.org/\nTitel", "text/uri-list": b"https://e.org/"},
             [("link", "https://e.org/", "Titel")]),
            ("Bild von einer Webseite", {"text/html": lone, "text/uri-list": b"https://e.org/b.png",
                                         "_NETSCAPE_URL": b"https://e.org/seite\nS"},
             [("bild-laden", "https://e.org/b.png", "Apfel", ("link", "https://e.org/seite", "S"))]),
            ("Bild kopieren im Browser", {"image/png": bild, "text/html": lone}, [("bild", bild, None)]),
            ("Text mit Bild daneben (Tabelle)", {"image/png": bild, "UTF8_STRING": "a\tb".encode(),
                                                 "text/html": b"<table><tr><td>a</td></tr></table>"},
             [("text", "a\tb", None)]),
            ("Text aus Firefox mit Herkunft", {"UTF8_STRING": "Grüße".encode(),
                                               "text/x-moz-url-priv": u16("https://e.org/artikel")},
             [("text", "Grüße", "https://e.org/artikel")]),
            ("Passwort aus KeePassXC", {"x-kde-passwordManagerHint": b"secret", "UTF8_STRING": b"geheim"},
             [("geheim",)]),
            ("Bild mit Adresse file: im HTML", {"text/html": b'<img src="file:///etc/passwd">'}, []),
            ("nichts", {}, [])):
        r = U.deuten(d)
        ok(r == soll, name, r)
    ok(U.gewuenscht(["TARGETS", "STRING", "UTF8_STRING", "image/jpeg", "image/png"]) == ["UTF8_STRING", "image/png"],
       "das beste Format wird gewählt")
    ok(U.bild_pruefen(bild) == ".png" and U.bild_pruefen(b"<html>nein") is None, "Bilddaten werden geprüft")


# Ein Fenster, das zählt, was hineingezogen wird, und selbst etwas zum Ziehen anbietet
GEGENSTELLE = r'''
import sys, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk
w = Gtk.Window(title="Gegenstelle"); w.set_default_size(300, 400)
b = Gtk.Box(orientation=1); w.add(b)
t = Gtk.TextView(); t.set_wrap_mode(2); b.pack_start(t, True, True, 0)
t.get_buffer().connect("changed", lambda p: open(sys.argv[1], "w").write(p.get_text(*p.get_bounds(), True)))
e = Gtk.EventBox(); e.add(Gtk.Label(label="zieh mich")); b.pack_start(e, True, True, 0)
l = Gtk.TargetList.new([]); l.add_text_targets(0)
e.drag_source_set(Gdk.ModifierType.BUTTON1_MASK, [], Gdk.DragAction.COPY); e.drag_source_set_target_list(l)
e.connect("drag-data-get", lambda _w, c, s, i, z: s.set_text("Gezogener Satz äöü", -1))
w.show_all(); Gtk.main()
'''


class Bildserver(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path != "/weg.png" else 404)
        self.end_headers()
        self.wfile.write(png() if self.path == "/apfel.png" else b"<html>")

    def log_message(self, *a):
        pass


def programm_pruefen(heim, o):
    """Läuft in dbus-run-session mit eigenem Xvfb."""
    print("Programm:")

    def x(*a):
        return subprocess.run(["xdotool", *map(str, a)], capture_output=True, text=True).stdout.strip()

    def fenster(name):
        return warten(lambda: x("search", "--onlyvisible", "--name", name).split("\n")[0], 15)

    def taste(f, *t):
        x("windowactivate", "--sync", f)
        x("key", "--clearmodifiers", *t)

    def ziehen(x1, y1, x2, y2):
        x("mousemove", x1, y1)
        time.sleep(0.15)
        x("mousedown", 1)
        for i in range(1, 13):
            x("mousemove", x1 + (x2 - x1) * i // 12, y1 + (y2 - y1) * i // 12)
            time.sleep(0.03)
        for i in range(4):
            x("mousemove", x2 + i % 2, y2)
            time.sleep(0.08)
        x("mouseup", 1)
        time.sleep(0.3)

    def da(name):
        return lambda: os.path.exists(os.path.join(o, name))
    ziel = os.path.join(heim, "Ziel")
    os.mkdir(ziel)
    ausgabe = os.path.join(heim, "bekommen")
    for d in os.listdir(o):
        os.remove(os.path.join(o, d))
    log = open(os.path.join(heim, "log"), "w+")
    laeuft = [subprocess.Popen(["xfwm4", "--compositor=off"], stderr=subprocess.DEVNULL)]
    time.sleep(1)
    try:
        laeuft.append(subprocess.Popen([sys.executable, STARTER], stderr=log))
        f = fenster("^Sammelalbum$")
        ok(bool(f), "Fenster geht auf (leer)")
        x("windowsize", "--sync", f, 520, 460)
        x("windowmove", "--sync", f, 20, 40)
        laeuft.append(subprocess.Popen([sys.executable, "-c", GEGENSTELLE, ausgabe], stderr=log))
        g = fenster("^Gegenstelle$")
        x("windowmove", "--sync", g, 620, 40)
        ziehen(770, 360, 280, 250)
        ok(warten(da("Gezogener Satz äöü.txt")), "Text ins Album gezogen", os.listdir(o))
        time.sleep(0.4)
        ziehen(280, 250, 770, 120)
        ok(warten(lambda: os.path.exists(ausgabe) and open(ausgabe).read() == "Gezogener Satz äöü"),
           "Text in ein Textfeld gezogen", os.path.exists(ausgabe) and open(ausgabe).read())
        ok(da("Gezogener Satz äöü.txt")(), "die Seite bleibt im Album")

        x("windowmove", "--sync", g, 620, 560)
        laeuft.append(subprocess.Popen(["thunar", ziel], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL))
        t = fenster("Ziel")
        x("windowsize", "--sync", t, 560, 440)
        x("windowmove", "--sync", t, 620, 40)
        time.sleep(1.5)
        ziehen(280, 250, 1050, 380)
        z = os.path.join(ziel, "Gezogener Satz äöü.txt")
        ok(warten(lambda: os.path.exists(z) and open(z).read() == "Gezogener Satz äöü"),
           "Text als Datei in die Spürnase gezogen", os.listdir(ziel))

        with open(os.path.join(heim, "Bild.png"), "wb") as d:
            d.write(png())
        subprocess.run([sys.executable, STARTER, os.path.join(heim, "Bild.png")], timeout=20)
        ok(warten(da("Bild.png")), "Datei beim Start mitgegeben, landet im offenen Album")
        time.sleep(0.6)
        x("windowactivate", "--sync", f)
        ziehen(280, 250, 1050, 420)
        ok(warten(lambda: os.path.exists(os.path.join(ziel, "Bild.png"))), "Bild in die Spürnase gezogen", os.listdir(ziel))
        ok(da("Bild.png")(), "auch das Bild bleibt im Album (kopiert, nicht bewegt)")

        subprocess.run([sys.executable, STARTER, "--text"], input=b"https://example.org/seite", timeout=20)
        ok(warten(da("example.org seite.desktop")), "Link abgelegt, während das Fenster offen ist", os.listdir(o))
        time.sleep(0.6)
        taste(f, "Home")
        time.sleep(0.5)
        ziehen(280, 250, 1000, 400)
        l = os.path.join(ziel, "example.org seite.desktop")
        ok(warten(lambda: os.path.exists(l) and "URL=https://example.org/seite" in open(l).read()),
           "Link als Datei in die Spürnase gezogen", os.listdir(ziel))

        taste(f, "ctrl+c")
        time.sleep(0.4)
        taste(f, "ctrl+v")
        ok(warten(da("example.org seite 2.desktop")), "kopieren und wieder einsetzen", os.listdir(o))
        time.sleep(0.4)
        taste(f, "ctrl+BackSpace")
        ok(warten(lambda: not da("example.org seite 2.desktop")()), "löschen legt in den Papierkorb")
        time.sleep(0.4)
        taste(f, "ctrl+z")
        ok(warten(da("example.org seite 2.desktop")), "löschen widerrufen (braucht gvfs)")
        taste(f, "Right", "Right", "ctrl+2", "ctrl+f")
        time.sleep(0.3)
        x("type", "gezogener")
        time.sleep(0.8)
        x("key", "Escape")
        taste(f, "ctrl+1", "ctrl+w")
        ok(warten(lambda: laeuft[1].poll() is not None), "⌘W beendet das Programm, es läuft nichts weiter")
        log.seek(0)
        zeilen = [z for z in log.read().splitlines() if z.strip() and "dconf" not in z and "accessibility" not in z]
        ok(not zeilen, "keine Meldungen im Protokoll", zeilen[:6])
    finally:
        for p in reversed(laeuft):
            if p.poll() is None:
                p.terminate()


def laden_pruefen(o):
    print("Bild von einer Webseite:")
    from sammelalbum import app
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Bildserver)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    os.environ["no_proxy"] = "127.0.0.1"
    w = "http://127.0.0.1:%d/" % s.server_port
    link = ("link", "https://e.org/seite", "Seite")
    p = app.bild_laden(("bild-laden", w + "apfel.png", "", link))
    ok(os.path.basename(p) == "apfel.png", "geladen und benannt", p)
    ok(app.bild_laden(("bild-laden", w + "weg.png", "", link)).endswith(".desktop"), "nicht da: der Link bleibt")
    ok(app.bild_laden(("bild-laden", w + "seite.png", "", link)).endswith(".desktop"), "kein Bild: der Link bleibt")
    s.shutdown()


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--programm":
        programm_pruefen(*sys.argv[2:])
        return 1 if FEHLER else 0
    heim = tempfile.mkdtemp()
    o = os.path.join(heim, "Dokumente", "Sammelalbum")
    os.makedirs(o)
    os.makedirs(os.path.join(heim, ".config", "boskoop"))
    with open(os.path.join(heim, ".config", "boskoop", "sammelalbum.json"), "w") as d:
        d.write('{"ordner": "%s"}' % o)
    os.environ.update(HOME=heim, XDG_CONFIG_HOME=os.path.join(heim, ".config"),
                      XDG_DATA_HOME=os.path.join(heim, ".local", "share"), LANG="C.UTF-8", LANGUAGE="de")
    xvfb = None
    try:
        from sammelalbum import ablage, uebergabe
        ablage_pruefen(ablage, o)
        deuten_pruefen(uebergabe)
        laden_pruefen(o)
        fehlt = [b for b in ("Xvfb", "xfwm4", "xdotool", "thunar", "dbus-run-session") if not shutil.which(b)]
        if fehlt:
            print("Programm: übersprungen, es fehlt " + ", ".join(fehlt))
        else:
            r, w = os.pipe()
            xvfb = subprocess.Popen(["Xvfb", "-displayfd", str(w), "-screen", "0", "1280x1000x24"], pass_fds=[w],
                                    stderr=subprocess.DEVNULL)
            os.environ["DISPLAY"] = ":" + os.read(r, 20).decode().strip()
            os.environ.update(NO_AT_BRIDGE="1", GDK_BACKEND="x11")
            os.environ.pop("DBUS_SESSION_BUS_ADDRESS", None)
            e = subprocess.run(["dbus-run-session", "--", sys.executable, os.path.abspath(__file__), "--programm", heim, o],
                               stderr=subprocess.DEVNULL)
            if e.returncode:
                FEHLER.append("Programm")
    finally:
        if xvfb:
            xvfb.terminate()
        shutil.rmtree(heim, ignore_errors=True)
    print("\n%s" % ("Alles in Ordnung." if not FEHLER else "%d Fehler." % len(FEHLER)))
    return 1 if FEHLER else 0


if __name__ == "__main__":
    sys.exit(main())
