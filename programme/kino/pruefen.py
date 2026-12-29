#!/usr/bin/env python3
"""Prüft das Sofakino ohne Mac und ohne Fernbedienung (rund 20 Sekunden).

  python3 programme/kino/pruefen.py

1. Bibliothek: Titel, Ordner, Rhythmbox-Mediathek, Weiterschauen, Vorschaubilder.
2. Fernbedienung: Bytes, wie sie der Kern liefert, werden zu den richtigen Tasten.
3. Das ganze Programm mit kleinen Testdateien: Film, Optionen, Musik, Diashow, Zurück.
Braucht python3-gi, GTK 3, libmpv2, ffmpeg, dbus und ein Display (sonst startet es Xvfb, falls vorhanden)."""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
FEHLER = []


def ok(bed, text):
    print(("  ok      " if bed else "  FEHLER  ") + text, flush=True)
    if not bed:
        FEHLER.append(text)


def umgebung():
    """Eigenes leeres Konto, eigener Sitzungsbus, eigener Bildschirm; startet sich darin noch einmal."""
    t = tempfile.mkdtemp(prefix="kino-pruefen-")
    env = dict(os.environ, HOME=t, XDG_RUNTIME_DIR=t + "/run", LANGUAGE="de", LANG="C.UTF-8", BOSKOOP_KINO_STUMM="1",
               BOSKOOP_KINO_FENSTER="960x600", KINO_PRUEFEN=t, NO_AT_BRIDGE="1", PYTHONDONTWRITEBYTECODE="1")
    for k in list(env):
        if k.startswith("XDG_") and k != "XDG_RUNTIME_DIR":
            del env[k]
    os.mkdir(t + "/run", 0o700)
    befehl = ["dbus-run-session", "--", sys.executable, os.path.abspath(__file__)]
    xvfb = None
    if shutil.which("Xvfb"):
        # Nummer vom Server selbst vergeben lassen: "xvfb-run -a" teilt bei gleichzeitigen Läufen manchmal einen Bildschirm
        lesen, schreiben = os.pipe()
        xvfb = subprocess.Popen(["Xvfb", "-displayfd", str(schreiben), "-screen", "0", "960x600x24", "-nolisten", "tcp",
                                 "-noreset"], pass_fds=[schreiben], stderr=subprocess.DEVNULL)
        os.close(schreiben)
        with os.fdopen(lesen) as f:
            env["DISPLAY"] = ":" + f.readline().strip()
    try:
        return subprocess.call(befehl, env=env, timeout=170)
    finally:
        if xvfb:
            xvfb.terminate()
            xvfb.wait()
        shutil.rmtree(t, ignore_errors=True)


def testdateien(t):
    for o in ("Videos/Serie", "Musik/Album", "Bilder/Urlaub/Tag 2", "Bilder/Einzeln", ".config", "Videos/Leer"):
        os.makedirs(os.path.join(t, o))
    with open(t + "/.config/user-dirs.dirs", "w") as f:
        f.write('XDG_VIDEOS_DIR="$HOME/Videos"\nXDG_MUSIC_DIR="$HOME/Musik"\nXDG_PICTURES_DIR="$HOME/Bilder"\n')

    def ff(*a):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
    ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=10:d=400", "-f", "lavfi", "-i", "sine=300:d=400", "-f", "lavfi", "-i",
       "sine=500:d=400", "-map", "0", "-map", "1", "-map", "2", "-metadata:s:a:0", "language=ger", "-metadata:s:a:1",
       "language=eng", "-c:v", "mpeg4", "-g", "10", "-c:a", "mp2", t + "/Videos/Der.lange.Film.1999.720p.x264.mkv")
    ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=10:d=3", "-c:v", "mpeg4", t + "/Videos/Serie/Folge 2.mp4")
    shutil.copy(t + "/Videos/Serie/Folge 2.mp4", t + "/Videos/Serie/Folge 10.mp4")
    ff("-i", t + "/Videos/Serie/Folge 2.mp4", "-frames:v", "1", t + "/Bilder/Urlaub/a.png")
    for z in ("Bilder/Urlaub/Tag 2/b.png", "Bilder/Einzeln/c.png", "Musik/Album/cover.png"):
        shutil.copy(t + "/Bilder/Urlaub/a.png", os.path.join(t, z))
    for i in (1, 2, 3):
        ff("-f", "lavfi", "-i", "sine=440:d=20", "-metadata", "title=Lied %d" % i, "-metadata", "artist=Band",
           "-c:a", "flac", t + "/Musik/Album/%d.flac" % i)
    for p in ("Videos/Kaputt.mp4", "Bilder/Einzeln/kaputt.jpg", "Videos/.versteckt.mp4"):
        with open(os.path.join(t, p), "w") as f:
            f.write("kein Film")


def bibliothek_pruefen(t):
    from kino import bibliothek as b
    print("Bibliothek:")
    for datei, soll in (("Der.dritte.Mann.1949.1080p.BluRay.x264.mkv", "Der dritte Mann (1949)"),
                        ("Urlaub 2024.mov", "Urlaub 2024"), ("2012.mkv", "2012"), ("1917 (2019).mkv", "1917 (2019)"),
                        ("folge_03.avi", "folge 03"), ("Mein Film.mp4", "Mein Film"), ("4K Demo.mp4", "4K Demo")):
        ist = b.schoen(datei, True)
        ok(ist == soll, "Titel: %s -> %s" % (datei, ist))
    o, d = b.inhalt(t + "/Videos", "film")
    ok([os.path.basename(x) for x in o] == ["Serie"], "leere Ordner erscheinen nicht")
    ok([os.path.basename(x) for x in d] == ["Der.lange.Film.1999.720p.x264.mkv", "Kaputt.mp4"], "Versteckte Dateien auch nicht")
    ok([os.path.basename(x) for x in b.inhalt(t + "/Videos/Serie", "film")[1]] == ["Folge 2.mp4", "Folge 10.mp4"],
       "Folge 2 kommt vor Folge 10")
    os.symlink(t + "/Bilder", t + "/Bilder/Urlaub/Schleife")
    ok(len(b.alle([t + "/Bilder"], "foto")) == 4, "alle Fotos, auch wenn ein Ordner auf sich selbst zeigt")
    os.unlink(t + "/Bilder/Urlaub/Schleife")
    film = t + "/Videos/Der.lange.Film.1999.720p.x264.mkv"
    p = b.filmbild(film)
    ok(bool(p) and os.path.getsize(p) > 500, "Vorschaubild aus dem Film")
    ok(b.filmbild(t + "/Videos/Kaputt.mp4") is None, "kaputter Film: kein Bild, kein Absturz")
    ok(b.cover(t + "/Musik/Album/1.flac").endswith("cover.png"), "Albumbild aus dem Ordner")
    kaputt = os.fsdecode(b"/tmp/alt\xe4.mp4")
    s = b.Stand(t + "/stand.json")
    s.setzen(film, 30, 5400)
    ok(s.holen(film) is None, "Weiterschauen: Vorspann zählt nicht")
    s.setzen(film, 1200, 5400)
    s.setzen(kaputt, 100, 5400)
    s = b.Stand(t + "/stand.json")
    ok(s.holen(film) == (1200.0, 5400.0) and s.holen(kaputt) == (100.0, 5400.0), "gemerkt, auch bei Dateinamen mit alter Kodierung")
    ok(s.angefangen() == [film], "nur Filme, die es noch gibt")
    s.setzen(film, 5390, 5400)
    ok(b.Stand(t + "/stand.json").holen(film) is None, "zu Ende gesehen: vergessen")
    with open(t + "/stand.json", "w") as f:
        f.write("[kaputt")
    ok(b.Stand(t + "/stand.json").d == {}, "beschädigte Merkdatei schadet nicht")
    rb = t + "/rb"
    os.mkdir(rb)
    e = ('<entry type="song"><title>%s</title><artist>%s</artist><album>%s</album><track-number>%d</track-number>'
         '<duration>200</duration><location>file:///x/%s.mp3</location></entry>')
    with open(rb + "/rhythmdb.xml", "w") as f:
        f.write('<?xml version="1.0"?><rhythmdb version="2.0">' + e % ("Zwei", "Die Ärzte", "Rot", 2, "zw%C3%A9i")
                + e % ("Eins", "Die Ärzte", "Rot", 1, "eins") + e % ("Hey", "The Beatles", "Hits", 1, "hey")
                + e % ("Hits2", "Abba", "Hits", 1, "h2")
                + '<entry type="iradio"><title>Radio</title><location>http://x</location></entry></rhythmdb>')
    with open(rb + "/playlists.xml", "w") as f:
        f.write('<rhythmdb-playlists><playlist name="Party" type="static"><location>file:///x/hey.mp3</location>'
                '<location>file:///x/weg.mp3</location></playlist><playlist name="Neu" type="automatic"/></rhythmdb-playlists>')
    m = b.rhythmbox(rb)
    ok(len(m["titel"]) == 4 and m["titel"][0].pfad == "/x/zwéi.mp3", "Rhythmbox: Lieder ohne Radiosender, Umlaute im Pfad")
    ok([n for n, _t in b.gruppen(m["titel"], "album_kuenstler")] == ["Abba", "Die Ärzte", "The Beatles"], "Interpreten: The/Die zählen nicht")
    ok([(n, len(x)) for n, x in b.gruppen(m["titel"], "album")] == [("Hits", 1), ("Hits", 1), ("Rot", 2)]
       and b.gruppen(m["titel"], "album")[2][1][0].titel == "Eins", "gleichnamige Alben getrennt, Lieder in Reihenfolge der CD")
    ok([(n, [x.titel for x in ts]) for n, ts in m["listen"]] == [("Party", ["Hey"])], "Wiedergabelisten")
    ok(b.rhythmbox(t + "/gibtsnicht") == {"titel": [], "listen": []}, "ohne Mediathek: leer")


def fernbedienung_pruefen(t):
    from kino import fernbedienung as f
    print("Fernbedienung:")
    s = t + "/sys/event7/device"
    os.makedirs(s + "/id")
    for n, w in (("id/vendor", "05ac"), ("id/product", "8242"), ("name", "Apple Computer, Inc. IR Receiver")):
        with open(os.path.join(s, n), "w") as d:
            d.write(w + "\n")
    os.makedirs(t + "/sys/event1/device/id")
    ok(f.suchen(t + "/sys", "/dev/input") == "/dev/input/event7", "Empfänger gefunden")
    env = dict(os.environ, BOSKOOP_SYS_INPUT=t + "/sys")
    skript = os.path.join(HIER, "boskoop-fernbedienung")

    def ruf(*a):
        return subprocess.run([skript, *a], env=env, capture_output=True, text=True).stdout.strip()
    ok(ruf("status") == "an", "Schalter: ab Werk an")
    ruf("aus")
    ok(ruf("status") == "aus" and os.path.exists(f.AUS) and not f.Fernbedienung(print).an(), "Schalter: aus")
    ruf("an")
    ok(ruf("status") == "an", "Schalter: wieder an")
    env["BOSKOOP_SYS_INPUT"] = t + "/leer"
    ok(ruf("status") == "fehlt", "Mac ohne Empfänger: fehlt")
    tasten = []
    fb = f.Fernbedienung(lambda n, z: tasten.append((n, z)))
    fb.verarbeiten(b"".join(struct.pack(f.FORMAT, 0, 0, a, c, w) for a, c, w in (
        (1, 139, 1), (0, 0, 0), (1, 139, 0), (1, 115, 1), (1, 115, 2), (1, 115, 0), (1, 159, 1), (1, 158, 1), (1, 28, 1),
        (1, 164, 1), (1, 114, 1), (1, 30, 1))))
    ok(tasten == [("menue", 1), ("menue", 0), ("hoch", 1), ("hoch", 2), ("hoch", 0), ("rechts", 1), ("links", 1), ("ok", 1),
                  ("spielen", 1), ("runter", 1)], "alle sieben Tasten, gehalten und losgelassen")


def programm_pruefen(t):
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, GLib
    from kino import app, bibliothek as b
    print("Programm:")
    GLib.set_prgname("boskoop-kino")
    fehler = []
    sys.excepthook = lambda *a: (fehler.append(a[1]), sys.__excepthook__(*a))
    p = app.Programm()
    p.register(None)
    k = p.kino = app.Kino(p)
    k.lautstaerke = lambda r: None

    def lauf(s):
        ende = time.monotonic() + s
        while time.monotonic() < ende:
            while Gtk.events_pending():
                Gtk.main_iteration_do(False)
            time.sleep(0.005)

    def bis(bed, s=8):
        ende = time.monotonic() + s
        while time.monotonic() < ende:
            lauf(0.03)
            if bed():
                return True
        return False

    def t_(*namen):
        for n in namen:
            k.taste(n, 1)
            k.taste(n, 0)
            lauf(0.05)

    def titel():
        return [e.titel for e in k.seiten[-1].eintraege]

    def geladen():
        return bis(lambda: not k.seiten[-1].laedt)
    ok(titel() == ["Filme", "Musik", "Fotos", "Beenden"], "Hauptseite")
    t_("ok")
    geladen()
    ok(titel() == ["Serie", "Der lange Film (1999)", "Kaputt"], "Filmliste: %s" % titel())
    t_("runter", "spielen")
    ok(bis(lambda: k.mpv.zahl("time-pos") > 0.5) and k.ort() == "film", "Film läuft")
    ok(k.wach.an and k.mpris_stand()["status"] == "Playing", "Bildschirmschoner wartet, Wiedergabetasten wissen Bescheid")
    k.mpv.befehl("seek", 100, "absolute")
    ok(bis(lambda: k.mpv.zahl("time-pos") > 95), "Springen")
    t_("ok")
    ok("Ton: Deutsch" in titel() and "Ton: Englisch" in titel() and k.pausiert and not k.wach.an, "Optionen: %s" % titel())
    k.waehlen(titel().index("Ton: Englisch"))
    t_("ok")
    ok(k.ort() == "film" and not k.pausiert and bis(lambda: k.mpv.holen("aid") == "2"), "anderer Ton, Film geht weiter")
    t_("spielen")
    ok(k.pausiert and k.mpris_stand()["status"] == "Paused", "Pause")
    t_("menue")
    s = k.stand.holen(t + "/Videos/Der.lange.Film.1999.720p.x264.mkv")
    ok(k.ort() == "menue" and s and s[0] > 95, "zurück in der Liste, Stelle gemerkt: %s" % (s,))
    t_("ok")
    ok(titel()[1:] == ["Von vorn"] and titel()[0].startswith("Weiter ab 1:4"), "Frage: %s" % titel())
    t_("ok")
    ok(bis(lambda: k.mpv.zahl("time-pos") > 95), "geht dort weiter")
    k.mpv.befehl("seek", 399, "absolute")
    ok(bis(lambda: k.ort() == "menue") and titel()[k.seiten[-1].wahl] == "Kaputt" and not k.stand.d,
       "Ende des Films: Liste, nächster Eintrag, nichts mehr gemerkt")
    t_("ok")
    ok(bis(lambda: k.seiten[-1].leer.startswith("Dieser Film")), "kaputter Film: verständliche Meldung")
    t_("menue", "menue", "runter", "ok")
    geladen()
    ok(titel() == ["Zufällige Wiedergabe", "Album"], "Musikordner: %s" % titel())
    t_("runter", "ok")
    geladen()
    k.waehlen(2)
    t_("ok")
    ok(bis(lambda: k.lw.spieler and k.lw.spieler["titel"] == "Lied 2") and k.lw.spieler["kuenstler"] == "Band",
       "Lied 2 läuft, Angaben aus der Datei")
    t_("rechts")
    ok(bis(lambda: k.lw.spieler["titel"] == "Lied 3"), "nächstes Lied")
    t_("links")
    ok(bis(lambda: k.lw.spieler["titel"] == "Lied 2"), "voriges Lied")
    t_("links")
    ok(bis(lambda: k.lw.spieler["titel"] == "Lied 1"), "auch vor das gewählte")
    t_("menue", "menue", "menue")
    ok(titel()[0] == "Läuft gerade" and k.art == "musik", "Musik spielt weiter, Hauptseite zeigt sie: %s" % titel())
    k.waehlen(titel().index("Fotos"))
    t_("ok")
    geladen()
    ok(titel() == ["Alle Fotos", "Zufällige Diashow", "Einzeln", "Urlaub"], "Fotos: %s" % titel())
    t_("ok")
    ok(bis(lambda: k.ort() == "foto") and k.art == "musik" and len(k.fotos) == 4, "Diashow mit Musik")
    n = k.foto_i
    t_("rechts")
    ok(bis(lambda: k.foto_i != n), "nächstes Foto")
    t_("spielen")
    ok(not k.foto_an and k.foto_uhr is None and "Pause" in k.lw.foto_text, "Diashow hält an")
    t_("menue")
    ok(k.ort() == "menue" and not k.wach.an, "zurück")
    # eine sehr lange Liste zeichnen und durchblättern
    viele = app.Seite("Viele", [app.Eintrag("Titel %d" % i, lambda: None, "Band") for i in range(20000)])
    k.oeffnen(viele)
    t0 = time.monotonic()
    for i in range(0, 20000, 500):
        k.waehlen(i)
        lauf(0.001)
    ok(time.monotonic() - t0 < 4, "20000 Einträge blättern: %.1f s" % (time.monotonic() - t0))
    k.beenden()
    ok(k.mpv is None and not fehler, "sauber beendet, keine Ausnahme unterwegs: %s" % fehler)
    ok(os.path.isdir(b.CACHE) and b.CACHE.startswith(t), "Vorschaubilder nur im eigenen Zwischenspeicher")


if __name__ == "__main__":
    T = os.environ.get("KINO_PRUEFEN")
    if not T:
        sys.exit(umgebung())
    sys.path.insert(0, HIER)
    testdateien(T)
    bibliothek_pruefen(T)
    fernbedienung_pruefen(T)
    programm_pruefen(T)
    print("Alles in Ordnung." if not FEHLER else "%d Fehler." % len(FEHLER))
    sys.exit(bool(FEHLER))
