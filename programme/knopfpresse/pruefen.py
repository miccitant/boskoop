#!/usr/bin/python3
"""Prüft die Knopfpresse:  /usr/bin/python3 programme/knopfpresse/pruefen.py [einsetzen] [fenster] [apps] [englisch]

einsetzen  Bilder landen im richtigen Ordner, GTK nimmt sie in jedem Thema und jeder Größe, falsche Eingaben werden
           abgelehnt, der Kalender wechselt jede Nacht, und nach dem Zurücksetzen ist alles wie vorher.
fenster    Das echte Programm in einer eigenen Sitzung: Zeichenprogramme laufen, kein Netz, Merkzettel überlebt den
           Neustart, ein Programm und der ganze Satz werden eingesetzt und wieder zurückgesetzt. Aus dem Icon einer
           App werden Entwürfe, und die App bekommt den gewählten.
apps       „Alle Apps umwandeln“: Übersicht, Weglassen, anderer Entwurf, alles einsetzen, Stil wechseln, alles zurück.
englisch   In der englischen Fassung bleibt in keinem Schritt, Reiter oder Fenster ein deutscher Text stehen.
Braucht python3-gi, GTK 3, gir1.2-webkit2-4.1, Xvfb; mit xfconf und xfsettingsd wird auch das Auffrischen geprüft.
Die Teile laufen nebeneinander, zusammen etwa eine Minute.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HIER = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HIER))
sys.path.insert(0, HIER)
FEHLER = []
ANFANG = time.time()


def ok(bed, text, mehr=""):
    print(("%4.0f s" % (time.time() - ANFANG) if os.environ.get("ZEIT") else "") + ("  ok      " if bed else "  FEHLER  ") + text + ("" if bed else "  %r" % (mehr,)), flush=True)
    if not bed:
        FEHLER.append(text)


def welt(o):
    """Ein leeres Konto und ein System mit WhiteSur, Feinschliff und den Einträgen für eigene Icons."""
    icons = os.path.join(o, "share", "icons")
    for t in ("WhiteSur", "WhiteSur-dark"):
        for d in ("apps/scalable", "apps/16", "places@2x/scalable"):
            os.makedirs(os.path.join(icons, t, d))
        with open(os.path.join(icons, t, "index.theme"), "w") as f:
            f.write("[Icon Theme]\nName=%s\nInherits=hicolor\nDirectories=apps/16,apps/scalable\n"
                    "ScaledDirectories=places@2x/scalable\n\n[apps/16]\nSize=16\nType=Fixed\n\n[apps/scalable]\n"
                    "Size=128\nMinSize=8\nMaxSize=512\nType=Scalable\n\n[places@2x/scalable]\nSize=64\nScale=2\n"
                    "MinSize=8\nMaxSize=512\nType=Scalable\n" % t)
        rot = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><path d="M0 0h10v10z" fill="red"/></svg>'
        for d, n in (("apps/scalable", "firefox"), ("apps/scalable", "fremd"), ("places@2x/scalable", "user-trash")):
            with open(os.path.join(icons, t, d, n + ".svg"), "w") as f:
                f.write(rot)
    # was die Programme selbst mitbringen: weißes Dreieck auf blauer Kachel, und ein Firefox, der nicht der aus dem Thema ist
    eigen = os.path.join(icons, "hicolor", "scalable", "apps")
    os.makedirs(eigen)
    for n, w in (("muster", '<rect width="96" height="96" rx="20" fill="#1a5fd0"/><path d="M30 20v56l46-28z" fill="#fff"/>'),
                 ("firefox", '<circle cx="48" cy="48" r="44" fill="#0a0"/>'),
                 ("hypnotix", '<circle cx="48" cy="48" r="40" fill="#08c"/>')):
        with open(os.path.join(eigen, n + ".svg"), "w") as f:
            f.write('<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 96 96">%s</svg>' % w)
    ps = os.path.join(REPO, "programme", "pixel-symbole")
    with open(os.path.join(ps, "einrichten.sh"), encoding="utf-8") as f:
        s = f.read()
    q = os.path.join(o, "share", "boskoop", "pixel-symbole")
    shutil.copytree(os.path.join(ps, "symbole"), os.path.join(q, "symbole"))
    shutil.copy(os.path.join(ps, "namen.txt"), q)
    # nur die Funktion, die ein Thema umbaut; der Rest des Skripts ist für das echte System
    teil = s[s.index("\nGROESSEN=") + 1:s.index("\ndock_neu()")]
    subprocess.run(["sh", "-c", 'Q=%s\n%s\nfor t in "$@"; do setze "$t"; setze "$t"; done' % (q, teil), "sh",
                    icons + "/WhiteSur", icons + "/WhiteSur-dark"], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["sh", os.path.join(REPO, "programme", "feinschliff-symbole", "thema-bauen.sh"), icons], check=True,
                   stdout=subprocess.DEVNULL)
    apps = os.path.join(o, "share", "applications")
    heim = os.path.join(o, "heim")
    os.makedirs(apps)
    os.makedirs(heim + "/.local/share/applications")
    datei = os.path.join(o, "share", "bild.svg")            # ein lesbares Icon als feste Datei
    shutil.copy(os.path.join(eigen, "muster.svg"), datei)
    for wo, n, name, icon, art in ((apps, "firefox", "Firefox", "firefox", ""), (apps, "fest", "Festes Bild", datei, ""),
                                   (apps, "muster", "Muster", "muster", ""), (apps, "muster2", "Muster 2", "muster", ""),
                                   (apps, "maus", "Maus einstellen", "muster", "Settings;"),
                                   (apps, "blatt", "Kalender", "boskoop-kalender", "Office;"),
                                   (apps, "hypnotix", "Hypnotix", "hypnotix", "Video;"),
                                   (heim + "/.local/share/applications", "thunar", "Sniffer", datei, "System;"),
                                   (heim + "/.local/share/applications", "bild", "Foto-AppImage", datei, "Graphics;"),
                                   (heim + "/.local/share/applications", "meins", "Mein AppImage", "/x/y.png", "")):
        with open(os.path.join(wo, n + ".desktop"), "w") as f:
            f.write("[Desktop Entry]\nType=Application\nName=%s\nExec=true\nIcon=%s\nCategories=%s\n\n"
                    "[Desktop Action a]\nName=A\nExec=true\nIcon=bleibt\n" % (name, icon, art))
    os.makedirs(o + "/lauf", mode=0o700)
    os.environ.update(HOME=heim, XDG_DATA_HOME=heim + "/.local/share", XDG_CONFIG_HOME=heim + "/.config",
                      XDG_DATA_DIRS=o + "/share:/usr/share", XDG_RUNTIME_DIR=o + "/lauf", XDG_CURRENT_DESKTOP="XFCE",
                      NO_AT_BRIDGE="1", LIBGL_ALWAYS_SOFTWARE="1", GSETTINGS_BACKEND="memory")
    return heim


def baum(o):
    return sorted((os.path.relpath(os.path.join(w, n), o), os.readlink(os.path.join(w, n))
                   if os.path.islink(os.path.join(w, n)) else "") for w, d, f in os.walk(o) for n in d + f)


def png(p, farbe=0x20C040FF):
    from gi.repository import GdkPixbuf
    b = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, True, 8, p, p)
    b.fill(farbe)
    return bytes(b.save_to_bufferv("png", [], [])[1])


# ------------------------------------------------------------------ Teil 1
def teil_einsetzen(o):
    heim = welt(o)
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import Gtk
    from knopfpresse import einsetzen as E
    satz = {p: png(p) for p in E.PIXEL}
    ok(subprocess.run([sys.executable, os.path.join(HIER, "quelle", "daten.py"), "--pruefen"]).returncode == 0,
       "web/daten.js passt zum boskoop-Satz")
    ok(set(E.themen()) >= {"WhiteSur", "WhiteSur-dark", "boskoop-feinschliff", "boskoop-feinschliff-dark"},
       "alle vier Themen kennen eigene Icons", E.themen())
    vorher = baum(heim)

    def fund(thema, name, groesse, mal):
        t = Gtk.IconTheme.new()
        t.set_custom_theme(thema)
        i = t.lookup_icon_for_scale(name, groesse, mal, 0)
        return i.get_filename() if i else ""

    E.einsetzen(["firefox", "user-trash", "fremd"], satz, "Test", {"a": 1}, "Firefox")
    for t in ("WhiteSur", "WhiteSur-dark", "boskoop-feinschliff", "boskoop-feinschliff-dark"):
        falsch = [(n, g, m, f) for n in ("firefox", "user-trash", "fremd") for m in (1, 2)
                  for g in (16, 18, 20, 22, 24, 28, 32, 36, 40, 48, 57, 64, 72, 96, 128, 240, 256, 512)
                  for f in [fund(t, n, g, m)] if "boskoop-eigene" not in f]
        ok(not falsch, "%s: das eigene Icon gewinnt in 18 Größen, Maßstab 1 und 2" % t, falsch[:4])
        ok("boskoop-eigene" not in fund(t, "org.xfce.terminal", 48, 1), "%s: andere Icons bleiben" % t)
    laeuft, eile = Gtk.IconTheme.new(), []      # ein offenes Programm: Einsetzen und Zurück in derselben Sekunde
    laeuft.set_custom_theme("WhiteSur")
    for tun in (lambda: None, lambda: E.einsetzen(["eile"], satz, "Eile"), lambda: E.zuruecksetzen(["eile"])) * 2:
        tun()
        E.melden()
        laeuft.rescan_if_needed()
        eile.append(laeuft.has_icon("eile"))
    ok(eile == [False, True, False] * 2, "offene Programme merken auch zwei Wechsel in derselben Sekunde", eile)
    ok(len({os.stat(os.path.join(E.bilder(), "512", n + ".png")).st_ino for n in ("firefox", "fremd")}) == 1,
       "gleiches Bild unter mehreren Namen belegt den Platz nur einmal")
    E.einsetzen(["firefox"], {p: png(p, 0xFF0000FF) for p in E.PIXEL}, "Neu")
    ok(open(os.path.join(E.bilder(), "16", "fremd.png"), "rb").read() == satz[16], "ein neues Bild ändert nur seinen Namen")

    for was, f in (("Pfad statt Name", lambda: E.einsetzen(["../../x"], satz)),
                   ("versteckter Name", lambda: E.einsetzen([".x"], satz)),
                   ("falsche Größe", lambda: E.einsetzen(["x"], {**satz, 16: png(17)})),
                   ("kein PNG", lambda: E.einsetzen(["x"], {**satz, 16: b"<svg/>" * 20})),
                   ("fremder Programmeintrag", lambda: E.einsetzen(["x"], satz, eintrag=o + "/share/applications/fest.desktop"))):
        try:
            f()
            ok(False, was + " wird abgelehnt")
        except E.Fehler:
            ok(True, was + " wird abgelehnt")
    E.zuruecksetzen(["x"])

    meins = heim + "/.local/share/applications/meins.desktop"
    alt = open(meins).read()
    E.einsetzen(["boskoop-eigen-meins"], satz, eintrag=meins)
    E.einsetzen(["boskoop-eigen-meins"], satz, eintrag=meins)
    ok(open(meins).read() == alt.replace("Icon=/x/y.png", "Icon=boskoop-eigen-meins"), "AppImage: nur die eine Zeile getauscht")
    E.einsetzen(["boskoop-eigen-meins"], satz, gruppe="apps")       # neues Bild, der Eintrag nennt schon den Namen
    ok(E.stand()["boskoop-eigen-meins"].get("vorher") == "/x/y.png", "AppImage: die alte Zeile bleibt vermerkt")
    E.einsetzen(["ganz"], satz, gruppe="apps")
    ok(E.zuruecksetzen("apps") == 2 and open(meins).read() == alt and "firefox" in E.stand() and E.zuruecksetzen("apps") == 0,
       "alle umgewandelten Apps zurück, einzeln Ausgesuchtes bleibt")
    E.einsetzen(["boskoop-eigen-meins"], satz, eintrag=meins)

    tage = {t: {p: png(p, (t * 8) << 24 | 0xFF) for p in E.PIXEL} for t in range(1, 32)}
    E.kalender_einsetzen(["boskoop-kalender", "x-office-calendar"], tage, titel="Kalender", gruppe="satz")
    heute, morgen = datetime.date.today().day, datetime.date.today().day % 28 + 1
    k = os.path.join(E.bilder(), "48", "boskoop-kalender.png")
    ok(open(k, "rb").read() == tage[heute][48], "Kalender zeigt das Blatt von heute")
    with open(os.path.join(REPO, "programme", "pixel-symbole", "boskoop-kalender-heute"), encoding="utf-8") as f:
        s = f.read()
    # als Konto (ohne Systemrechte) und mit dem Datum von morgen
    s = s.replace('[ "$(id -u)" != 0 ] && ', "").replace("tag=$(date +%-d)", "tag=%d" % morgen)
    subprocess.run(["sh", "-c", s, "sh", "--konto"], check=True)
    ok(open(k, "rb").read() == tage[morgen][48], "Kalender wechselt über Nacht")
    E.einsetzen(["boskoop-kalender"], satz)
    ok(open(E.ordner("kalender", "namen")).read() == "x-office-calendar\n", "ein eigenes Kalender-Icon bleibt über Nacht")

    ok(E.zuruecksetzen(["firefox"]) == 1 and "boskoop-eigene" not in fund("WhiteSur", "firefox", 48, 1),
       "Firefox hat wieder das Original")
    ok(E.zuruecksetzen() == 5 and open(meins).read() == alt, "alles zurückgesetzt, auch das AppImage")
    danach = [z for z in baum(heim) if z not in vorher]
    ok({z[0] for z in danach} <= {".local/share/boskoop", ".local/share/boskoop/knopfpresse", ".local/share/icons",
                                  ".local/share/boskoop/knopfpresse/eingesetzt.json"}, "im Konto bleibt nichts liegen", danach)

    # wie am MintBook: das Thema selbst liegt im Konto
    shutil.move(o + "/share/icons/WhiteSur", heim + "/.local/share/icons/WhiteSur")
    E.einsetzen(["firefox"], satz)
    ok("boskoop-eigene" in fund("WhiteSur", "firefox", 48, 2), "Thema im Konto: das eigene Icon gewinnt")
    E.zuruecksetzen()
    ok(os.path.exists(heim + "/.local/share/icons/WhiteSur/index.theme") and "boskoop-pixel" in fund("WhiteSur", "firefox", 48, 2),
       "Thema im Konto: nach dem Zurücksetzen unversehrt")
    ok(E.AUFFRISCHEN not in E.themen(), "das Hilfsthema zählt nicht als Thema")


# ------------------------------------------------------------------ das Programm im Fenster
class Lauf:
    def __init__(self):
        from knopfpresse import app
        from gi.repository import Gio, GLib
        self.A, self.GLib = app, GLib
        self.app = app.App()
        self.app.set_flags(Gio.ApplicationFlags.NON_UNIQUE | Gio.ApplicationFlags.HANDLES_OPEN)
        self.app.register()
        self.auf()

    def auf(self):
        self.app.activate()
        self.w = self.app.fenster
        self.da = self.js("for (let i = 0; i < 200 && !(window.Knopfpresse && Knopfpresse.P && Knopfpresse.stand().fertig); i++)"
                          " await new Promise(r => setTimeout(r, 50)); return !!Knopfpresse.stand().fertig")

    def warten(self, bed=lambda: False, sek=20):
        ende = time.time() + sek
        while time.time() < ende:
            while self.GLib.MainContext.default().iteration(False):
                pass
            if bed():
                return True
            time.sleep(0.005)
        return False

    def js(self, text, sek=120):
        self.warten(lambda: not self.w.web.is_loading())
        r = {}

        def da(web, erg):
            try:
                r["w"] = json.loads(web.call_async_javascript_function_finish(erg).to_string())
            except self.GLib.Error as e:
                r["w"] = "FEHLER " + e.message
        self.w.web.call_async_javascript_function(
            "const w = await (async () => {" + text + "})(); return JSON.stringify(w === undefined ? null : w)", -1,
            None, None, None, None, da)
        self.warten(lambda: "w" in r, sek)
        return r.get("w", "keine Antwort")


def symbolthema():
    """Das Thema wie auf einem echten boskoop einstellen und verteilen lassen, soweit die Werkzeuge da sind."""
    auffrischen = bool(shutil.which("xfconf-query")) and subprocess.run(
        ["xfconf-query", "-c", "xsettings", "-p", "/Net/IconThemeName", "-n", "-t", "string", "-s", "WhiteSur-dark"],
        stderr=subprocess.DEVNULL).returncode == 0
    if auffrischen and shutil.which("xfsettingsd"):
        subprocess.Popen(["xfsettingsd", "--no-daemon"], stderr=subprocess.DEVNULL)
        time.sleep(0.6)
    return auffrischen


BESCHAEFTIGT = """
import gi, time
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk
t, n = Gtk.IconTheme.get_default(), []
t.connect("changed", lambda *_: (n.append(1), Gtk.main_quit()))
t.has_icon("firefox")
GLib.timeout_add(200, lambda: print("los", flush=True) or time.sleep(1.5))
GLib.timeout_add(9000, Gtk.main_quit)
Gtk.main()
print("neu" if n else "alt")
"""


def teil_fenster(o):
    heim = welt(o)
    auffrischen = symbolthema()
    L = Lauf()
    from gi.repository import Gtk
    from knopfpresse import einsetzen as E
    ok(L.da is True, "die Seite startet", L.da)
    r = L.js("for (let i = 0; i < 100 && document.body.classList.contains('laedt'); i++) await new Promise(r => setTimeout(r, 30));"
             " const s = e => getComputedStyle(document.querySelector(e)), q = [s('main').visibility, s('#moment').display];"
             " document.body.classList.add('laedt'); q.push(s('main').visibility, s('#moment').visibility);"
             " document.body.classList.remove('laedt'); return q")
    ok(r == ["visible", "none", "hidden", "visible"], "beim Start erst alles fertig, dann sichtbar", r)
    ok(L.js('return document.fonts.check("15px Figtree") && [...document.fonts].some(f => f.status === "loaded")') is True,
       "die Schrift liegt bei")
    r = L.js("const e = []; for (const b of BEISPIELE) { Knopfpresse.oeffne(b); await new Promise(r => Knopfpresse.fertigDann(r));"
             " if (Knopfpresse.stand().fehler) e.push(b.titel + ': ' + Knopfpresse.stand().fehler); } return e")
    ok(r == [], "alle Zeichenprogramme laufen", r)
    r = L.js("const w = async f => { try { await f(); return 'offen'; } catch { return 'zu'; } }; return [await w(() => "
             "fetch('https://github.com')), await w(() => fetch('file:///etc/passwd')), await new Promise(r => { const i = new "
             "Image(); i.onload = () => r('offen'); i.onerror = () => r('zu'); i.src = 'https://github.com/favicon.ico'; })]")
    ok(r == ["zu", "zu", "zu"], "Netz und Dateien sind für die Seite zu", r)
    r = L.js("try { await Heimat.ruf('merken', { k: 'anderes', v: 'x' }); return 'ging'; } catch (e) { return e.message; }")
    ok(r != "ging", "der Merkzettel nimmt nur eigene Einträge", r)
    r = L.js("try { await Heimat.ruf('klick', { knopf: 'x' }); return 'ging'; } catch (e) { return e.message; }")
    ok(r != "ging", "die Seite erreicht nur die vorgesehenen Dienste", r)

    # sichern, mit nachgemachtem Dialog
    ziel = os.path.join(heim, "bild.svg")

    class Dialog:
        @staticmethod
        def new(*_a):
            return Dialog()

        def __getattr__(self, _n):
            return lambda *_a: None

        def connect(self, _s, f):
            self.f = f

        def get_filename(self):
            return ziel

        def show(self):
            L.GLib.idle_add(lambda: self.f(self, Gtk.ResponseType.ACCEPT) and False)
    echt, Gtk.FileChooserNative = Gtk.FileChooserNative, Dialog
    L.js("Knopfpresse.oeffne({ ...BIBLIOTHEK.find(r => r.name === 'musik'), titel: 'Meine Größe' }); "
         "await Ausgabe.sichern('a.svg', Knopfpresse.svgJetzt())")
    Gtk.FileChooserNative = echt
    ok(open(ziel).read().startswith("<svg") if os.path.exists(ziel) else False, "Sichern schreibt die Datei")

    # neu starten: das offene und die eigenen Icons sind noch da
    L.js("Knopfpresse.sichern(); await new Promise(r => setTimeout(r, 200))")
    L.w.close()
    L.warten(lambda: L.app.fenster is None, 5)
    L.auf()
    r = L.js("return [Knopfpresse.stand().rez.titel, Knopfpresse.eigene().length]")
    ok(r == ["Meine Größe", 1], "nach dem Neustart ist alles noch da", r)

    # Schritt 5 -> Im System benutzen -> Firefox
    klick = ("const k = [...document.querySelectorAll('button.ziel')].find(b => b.textContent === %s); k.click(); for (let i = 0; "
             "i < 300 && !document.querySelector('#eingesetzt button'); i++) await new Promise(r => setTimeout(r, 30)); "
             "return document.querySelector('#eingesetzt').textContent")
    L.js("Knopfpresse.P.geh(5); await new Promise(r => setTimeout(r, 100)); document.querySelector('#benutzen').click(); for (let i = 0; "
         "i < 100 && !document.querySelector('.zielwand'); i++) await new Promise(r => setTimeout(r, 50))")
    r = L.js("return Object.fromEntries([...document.querySelectorAll('button.ziel')].map(b => [b.textContent, b.disabled]))")
    ok(r.get("Firefox") is False and r.get("Mein AppImage") is False and r.get("Festes Bild") is True and
       r.get("Papierkorb leer") is False, "Auswahl: Programme, AppImage, Ordner; feste Bilder grau", r)
    ok("trägt jetzt dein Icon" in L.js(klick % '"Firefox"'), "Firefox trägt das eigene Icon")
    wer = lambda n: (Gtk.IconTheme.get_default().lookup_icon(n, 48, 0) or 0) and Gtk.IconTheme.get_default(  # noqa: E731
        ).lookup_icon(n, 48, 0).get_filename()
    if auffrischen:
        L.warten(lambda: "boskoop-eigene" in str(wer("firefox")), 8)
        ok("boskoop-eigene" in str(wer("firefox")), "ein laufendes Programm sieht das neue Icon", wer("firefox"))
        L.warten(lambda: E.xfconf() == "WhiteSur-dark", 8)
        ok(E.xfconf() == "WhiteSur-dark", "das Symbolthema ist wieder das alte", E.xfconf())
        # ein Programm, das beim Umschalten gerade keine Zeit hat, wie auf einem alten Mac
        p = subprocess.Popen([sys.executable, "-c", BESCHAEFTIGT], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        p.stdout.readline()
        E.auffrischen()
        ok(p.communicate(timeout=20)[0].strip() == "neu", "auch ein beschäftigtes Programm liest die Icons neu")

    # eine App als Vorlage: Entwürfe, nachbessern, zurück an die App
    r = L.js("""const K = Knopfpresse, warte = async f => { for (let i = 0; i < 300 && !f(); i++) await new Promise(r => setTimeout(r, 30)); };
      const alle = s => [...document.querySelectorAll(s)];
      const farbe = async p => { const { bild } = await Heimat.ruf('vorbild', { programm: p }), i = new Image(); i.src = bild; await i.decode();
        const c = document.createElement('canvas'); c.width = c.height = 96; const g = c.getContext('2d'); g.drawImage(i, 0, 0, 96, 96);
        return [i.naturalWidth, ...g.getImageData(48, 14, 1, 1).data]; };
      K.P.geh(1); alle('#vonapp')[0].click(); await warte(() => alle('.zielwand')[0]); const namen = alle('button.ziel').map(b => b.textContent);
      alle('button.ziel').find(b => b.textContent === 'Muster').click(); await warte(() => alle('.entwurf').length && !alle('.entwurf.leer').length);
      const zahl = alle('.entwurf').length, gefeilt = async () => { const q = alle('img').filter(i => K.grob.has(i.getAttribute('src'))); await warte(() => !alle('img').some(i => K.grob.has(i.getAttribute('src')))); return [q.length, q.every(i => i.naturalWidth && !K.grob.has(i.getAttribute('src')))]; };
      const fein = await gefeilt(); alle('.entwurf')[0].click(); await warte(() => K.stand().fertig && alle('.vorher')[0]);
      const R = K.stand().rez, stifte = alle('.stifte button').length, m = Kern.messen(R);
      return { namen, zahl, fein, stifte, fuer: R.fuer, farben: R.farben, kachel: R.kachel.farbe, hand: R.hand, m: [m.b, m.h, m.stuecke.length],
        links: R.bild.map(z => z.indexOf('#')), fox: await farbe('firefox.desktop') }""")
    ok(isinstance(r, dict) and "Muster" in r["namen"] and "Mein AppImage" not in r["namen"],
       "Vorlage: Apps mit lesbarem Icon stehen zur Wahl", r)
    if isinstance(r, dict):
        ok(r["fox"] == [256, 0, 170, 0, 255], "Vorlage ist das Icon der App, nicht das aus dem Symbolthema", r["fox"])
        ok(r["fein"][0] > 0 and r["fein"][1], "Entwürfe im Feinschliff werden nebenher fein nachgezeichnet", r["fein"])
        ok(r["zahl"] >= 3 and r["stifte"] == len(r["farben"]) and r["hand"] == 1 and r["fuer"]["id"] == "muster.desktop",
           "mehrere Entwürfe mit Heidis Hand", r)
        blau = [int(r["kachel"][i:i + 2], 16) for i in (1, 3, 5)]
        ok(max(abs(a - b) for a, b in zip(blau, (0x1a, 0x5f, 0xd0))) < 12 and r["farben"]["#"] == "#fff4dc" and
           r["m"][2] == 1 and 9 <= r["m"][1] <= 12 and max(r["links"]) <= 2, "blaue Kachel bleibt, das Dreieck wird eine Figur", r)
    r = L.js("""Knopfpresse.P.geh(5); await new Promise(r => setTimeout(r, 100)); document.querySelector('#gleich').click();
      for (let i = 0; i < 300 && !document.querySelector('#eingesetzt button'); i++) await new Promise(r => setTimeout(r, 30));
      return document.querySelector('#eingesetzt').textContent""")
    ok("Muster trägt jetzt dein Icon" in str(r) and "muster" in E.stand(), "ein Klick, und die App trägt ihren Entwurf", r)
    laenge = "return (await Heimat.ruf('vorbild', { programm: 'muster.desktop' })).bild.length"
    mit = L.js(laenge)
    L.js("await Heimat.ruf('zurueck', { namen: ['muster'] })")
    ok(mit == L.js(laenge) and "muster" not in E.stand(), "das eigene Icon wird nicht zur Vorlage", mit)

    # Material Einlegearbeit: der Satz „Feinschliff“ und geschliffene Entwürfe
    r = L.js("""const K = Knopfpresse, warte = async f => { for (let i = 0; i < 400 && !f(); i++) await new Promise(r => setTimeout(r, 30)); }, fertig = () => new Promise(r => K.fertigDann(r));
      document.getElementById('fenster').close(); const e = {}, pixel = s => (s.match(/<rect /g) || []).length;
      const alle = [...BIBLIOTHEK].map(R => { const q = Kern.voll({ ...R, ...Schliff.wechsel(R, 'einlage') }); return [R.name, Schliff.motiv(q), pixel(Kern.svg(q, true))]; });
      e.ungelegt = alle.filter(a => a[0] !== a[1]).map(a => a[0]); e.pixel = alle.filter(a => a[2] !== 1).map(a => a[0]);
      const musik = BIBLIOTHEK.find(r => r.name === 'musik'); K.oeffne(musik); K.setze(Schliff.wechsel(musik, 'einlage')); await fertig();
      const eins = K.stand().rez; e.gelegt = K.gelegt(); e.licht = eins.licht; e.farbe = eins.kachel.farbe !== musik.kachel.farbe; K.setze(Schliff.wechsel(eins, 'flach')); await fertig();
      e.heim = K.stand().rez.kachel.farbe === musik.kachel.farbe && K.stand().rez.licht === (musik.licht ?? 135);
      K.setze(Schliff.wechsel(musik, 'einlage')); K.abmalen(); await fertig(); e.frei = !K.gelegt() && K.stand().rez.material === 'einlage';
      const a = Kern.svg(K.stand().rez), b = Kern.svg({ ...K.stand().rez, schliff: 0 }), c = Kern.svg({ ...K.stand().rez, roh: [100, 100] }); e.schliff = a !== b && a !== c && [a, b, c].every(s => pixel(s) === 1);
      K.vonApp(); await warte(() => document.querySelector('.zielwand')); [...document.querySelectorAll('button.ziel')].find(b => b.textContent === 'Muster').click();
      await warte(() => document.querySelector('.entwurf') && !document.querySelector('.entwurf.leer'));
      e.reihen = [...document.querySelectorAll('.stile h3')].map(h => h.textContent); document.querySelector('.stile .entwurf').click(); await fertig(); e.wie = K.stand().rez.material; e.fuer = K.stand().rez.fuer?.id; return e""")
    ok(isinstance(r, dict), "das Material Einlegearbeit läuft", r)
    if isinstance(r, dict):
        ok(r["ungelegt"] == [] and r["pixel"] == [], "jedes Motiv des Satzes ist gelegt und hat genau ein rohes Pixel", r)
        ok(r["gelegt"] and r["licht"] == 60 and r["farbe"] and r["heim"], "das Material bringt seine Farben mit und gibt die alten zurück", r)
        ok(r["frei"] and r["schliff"], "als Zeichnung: Schliff und rohes Pixel lassen sich verstellen", r)
        ok(r["reihen"] == ["Im Feinschliff", "Mit Heidis Hand"] and r["wie"] == "einlage" and r["fuer"] == "muster.desktop",
           "eine App im Feinschliff, der offene Stil steht vorn", r)

    # der ganze Satz
    t = time.time()
    r = L.js("document.getElementById('fenster').close(); Knopfpresse.setze({ material: 'papier' }); await new Promise(r => "
             "Knopfpresse.fertigDann(r)); document.getElementById('satz').click(); const k = [...document.querySelectorAll('#finhalt button')]"
             ".find(b => b.textContent === 'Im ganzen System einsetzen'); k.click(); for (let i = 0; i < 1800 && (i < 5 || k.disabled); i++) "
             "await new Promise(r => setTimeout(r, 50)); return document.getElementById('meldung').textContent", 110)
    s = E.stand()
    ok("ganzes System" in str(r), "ganzer Satz eingesetzt (%.0f s)" % (time.time() - t), r)
    ok(len(s) > 95 and not s["firefox"].get("satz") and s["user-trash"].get("satz"), "Firefox behält das einzelne Icon", len(s))
    ok(len(os.listdir(E.ordner("kalender"))) == 32, "31 Kalenderblätter liegen bereit")
    r = L.js("await Knopfpresse.alleZurueck(); return document.getElementById('meldung').textContent")
    ok(not E.stand() and not os.path.exists(E.bilder()), "alle Originale zurück", r)

    # Doppelklick auf ein gesichertes Rezept
    from gi.repository import Gio
    rz = os.path.join(heim, "r.json")
    with open(rz, "w") as f:
        json.dump({"titel": "Aus Datei", "bild": ["##", "#."], "farben": {"#": "#ffffff"}}, f)
    L.app.open([Gio.File.new_for_path(rz)], "")
    ok(L.js("for (let i = 0; i < 60 && Knopfpresse.stand().rez.titel !== 'Aus Datei'; i++) await new Promise(r => setTimeout(r, 50)); "
            "return Knopfpresse.stand().rez.titel") == "Aus Datei", "ein gesichertes Rezept öffnet sich")
    L.js("Knopfpresse.oeffne(BIBLIOTHEK[0])")
    L.w.close()
    L.warten(lambda: L.app.fenster is None, 5)
    L.app.open([Gio.File.new_for_path(rz)], "")
    L.w = L.app.fenster
    ok(L.js("for (let i = 0; i < 60 && window.Knopfpresse?.stand().rez?.titel !== 'Aus Datei'; i++) await new Promise(r => setTimeout(r, 50)); "
            "return Knopfpresse.stand().rez.titel") == "Aus Datei", "auch wenn das Programm damit erst startet")
    L.w.close()


def teil_apps(o):
    heim = welt(o)
    import ast
    if not symbolthema() or not shutil.which("xfsettingsd"):
        return ok(True, "übersprungen, braucht xfconf und xfsettingsd")
    # dieser Teil läuft wie auf einem alten Mac ohne Grafikchip, der Teil „fenster“ mit
    os.environ["KNOPFPRESSE_GRAFIK"] = "0"
    L = Lauf()
    from knopfpresse import einsetzen as E
    regel = L.w.web.get_settings().get_hardware_acceleration_policy().value_nick
    del os.environ["KNOPFPRESSE_GRAFIK"]
    alt, neu = os.path.join(o, "cpu-2008"), os.path.join(o, "cpu-2013")
    for p, k in ((alt, "sse2 ssse3 cx16 sse4_1 lahf_lm"), (neu, "sse2 ssse3 cx16 sse4_1 sse4_2 popcnt aes avx f16c avx2")):
        with open(p, "w", encoding="utf-8") as f:
            f.write("model name\t: Test\nflags\t\t: fpu mmx %s\nbugs\t\t: avx_x\n" % k)
    w = [L.A.grafik_schonen(p) for p in (alt, neu, os.path.join(o, "fehlt"))]
    ok(regel == "never" and w == [True, False, False], "alte Macs zeichnen ohne den Grafikchip", [regel, w])
    with open(os.path.join(REPO, "programme", "obstkorb", "boskoop-obstkorb"), encoding="utf-8") as f:
        korb = {z.targets[0].id: z.value for z in ast.parse(f.read()).body if isinstance(z, ast.Assign) and
                isinstance(z.targets[0], ast.Name)}
    falsch = [n for n in ("OBEN", "NUR_SUCHE", "PROGRAMM_KATEGORIEN", "NUR_SUCHE_ID", "NIE")
              if ast.literal_eval(korb[n]) != getattr(L.A, n)]
    ok(not falsch, "dieselben Listen wie im Obstkorb", falsch)
    hilfe = """const K = Knopfpresse, $ = s => document.querySelector(s), alle = s => [...document.querySelectorAll(s)];
      const warte = async f => { for (let i = 0; i < 1500 && !f(); i++) await new Promise(r => setTimeout(r, 30)); };
      const bereit = () => warte(() => $('.apps') && !$('.app.wartet') && !/Noch|von .* …/.test($('#allelos').textContent));
      const klick = t => alle('#fenster button, #tafelp button').find(b => b.textContent === t).click();
      const app = n => alle('.app').find(a => a.querySelector('b').textContent === n);
      const seite = () => ({ apps: alle('.app').map(a => a.querySelector('b').textContent + ': ' + a.querySelector('small').textContent),
        kleine: alle('#alleapp h3').map(h => h.textContent.split(',')[0] + ': ' + [...h.nextSibling.querySelectorAll('[title]')].map(i => i.title).join()),
        los: $('#allelos').textContent, aus: $('#allelos').disabled, stil: alle('#allestil [aria-pressed=true]')[0].textContent });
      """
    L.js("await Heimat.ruf('einsetzen', { namen: ['firefox'], bilder: await Knopfpresse.bildsatz(Knopfpresse.svgJetzt()), titel: 'x', ziel: 'x' })")
    r = L.js(hilfe + "K.P.geh(1); $('#alleapps').click(); await warte(() => $('.app.wartet')); await new Promise(requestAnimationFrame);"
             " const n = document.getAnimations().length, w = alle('.app.wartet').length; await bereit();"
             " return [n, w, alle('.neu img').every(i => i.src.startsWith('data:image/png'))]")
    ok(isinstance(r, list) and r[0] <= 1 < r[1] and r[2], "beim Warten bewegt sich höchstens eine Karte, Entwürfe sind fertige Bilder", r)
    r = L.js(hilfe + "return seite()")
    r = r if isinstance(r, dict) else {"apps": [], "kleine": [], "los": r}
    namen = [z.split(":")[0] for z in r["apps"]]
    ok("Muster" in namen and "Foto-AppImage" in namen and not {"Muster 2", "Maus einstellen", "Mein AppImage", "Kalender",
       "Firefox", "Festes Bild"} & set(namen), "Übersicht: echte Apps, jedes Icon einmal", r)
    ok([z for z in r["kleine"] if z.startswith("Bleiben") and "Firefox" in z] and
       [z for z in r["kleine"] if z.startswith("Passen schon") and "Kalender" in z] and
       [z for z in r["kleine"] if z.startswith("Gehen nicht") and "Festes Bild" in z],
       "eigene Icons bleiben, gezeichnete passen schon, feste Dateien stehen dabei", r["kleine"])
    ok(r.get("stil") == "Mit Heidis Hand" and r["los"] == "%d Apps umwandeln" % len(namen), "ein Knopf für alle", r)

    # Feinschliff: anderen Entwurf nehmen, einen nachbessern, Fremdes weglassen, einsetzen
    r = L.js(hilfe + """klick('Im Feinschliff'); await bereit(); $('#allenein').click(); const e = { leer: seite().los };
      for (const n of ['Muster', 'Kalender', 'Foto-AppImage']) app(n).querySelector('.haken').click(); e.drei = seite().los;
      app('Muster').querySelector('.paar').click(); await warte(() => $('.entwurf') && !$('.entwurf.leer')); e.ist = alle('.entwurf[aria-pressed=true]').map(b => b.textContent);
      klick('Randvoll'); klick('Zurück zu allen Apps'); await bereit();
      app('Foto-AppImage').querySelector('.paar').click(); await warte(() => $('.entwurf') && !$('.entwurf.leer')); klick('Im Bauplan nachbessern');
      await warte(() => K.stand().rez.fuer?.id === 'bild.desktop' && $('.vorher')); K.setze({ fuge: 12 }); await new Promise(r => K.fertigDann(r));
      K.P.geh(5); await new Promise(r => setTimeout(r, 80)); e.gleich = !!$('#gleich'); klick('Fertig, zurück zu allen Apps'); await bereit(); e.wieder = seite().los;
      $('#allelos').click(); e.waehrend = alle('.haken').every(b => b.disabled); await bereit(); e.nach = seite(); e.sagt = $('#meldung').textContent; return e""")
    s = E.stand()
    ok(isinstance(r, dict) and r["leer"] == "Nichts ausgewählt" and r["drei"] == r["wieder"] == "3 Apps umwandeln" and
       r["ist"] == ["Wie der Feinschliff-Satz"] and not r["gleich"] and r["waehrend"], "weglassen, anderer Entwurf, Bauplan und zurück", r)
    ok({n for n, w in s.items() if w.get("apps")} == {"muster", "boskoop-kalender", "boskoop-eigen-bild"} and
       s["muster"]["rezept"]["modul"] > 2.2 and s["boskoop-eigen-bild"]["rezept"]["fuge"] == 12 and not s["firefox"].get("apps"),
       "genau die drei sind eingesetzt, mit dem gewählten Entwurf", {n: sorted(w) for n, w in s.items()})
    bild = heim + "/.local/share/applications/bild.desktop"
    ok("Icon=boskoop-eigen-bild\n" in open(bild).read() and len(os.listdir(E.ordner("kalender"))) == 32,
       "AppImage umgestellt, der Kalender hat alle 31 Blätter")
    ok(isinstance(r, dict) and r["nach"]["los"] == "Alles umgewandelt" and r["nach"]["aus"] and "neuen Icons" in r["sagt"], "danach ist nichts mehr offen", r)

    r = L.js(hilfe + """const g = Math.round(80 * devicePixelRatio), { apps } = await Heimat.ruf('sammlung'), l = [];
      for (const q of apps.filter(q => q.stand?.apps)) { const i = app(q.name).querySelector('.neu img'), { rezept } = q.stand;
        const soll = 'data:image/png;base64,' + Heimat.b64(await Ausgabe.png(Kern.svg(K.pruefRezept(rezept)), g));
        l.push([q.name, i.naturalWidth === g && i.width === 80, i.src === soll]); } return l""")
    ok(isinstance(r, list) and len(r) == 3 and all(q[1] and q[2] for q in r), "Entwürfe in voller Feinheit und pixelgenau", r)

    # neu öffnen, Stil wechseln, eine App zurück
    r = L.js(hilfe + """document.getElementById('fenster').close(); K.alleApps(); await bereit(); const e = { auf: seite() }; klick('Mit Heidis Hand'); await bereit();
      app('Muster').querySelector('.haken').click(); e.misch = seite().los; $('#allelos').click(); await bereit(); e.nach = seite(); return e""")
    s = E.stand()
    ok(isinstance(r, dict) and r["auf"]["stil"] == "Im Feinschliff" and r["auf"]["los"] == "Alles umgewandelt", "beim nächsten Öffnen weiß es, was umgewandelt ist", r)
    ok(isinstance(r, dict) and r["misch"] == "2 umwandeln, 1 zurück" and "muster" not in s and
       s["boskoop-eigen-bild"]["rezept"].get("material") != "einlage" and s["boskoop-eigen-bild"].get("vorher"), "Stil gewechselt, eine App zurück", r)
    r = L.js(hilfe + "klick('Alle wieder zurück'); await warte(() => /Original-Icon/.test($('#meldung').textContent)); await bereit(); return seite()")
    ok(set(E.stand()) == {"firefox"} and "bild.svg" in open(bild).read() and not os.path.exists(E.ordner("kalender")) and
       isinstance(r, dict) and any("Kalender" in z for z in r["kleine"]), "alle wieder zurück, das einzeln ausgesuchte Icon bleibt", r)

    # Von Hand gelegte Motive gehen vor, erkannt am Symbolnamen (Hypnotix) oder am Eintrag (Spürnase, feste Bilddatei)
    r = L.js(hilfe + """klick('Im Feinschliff'); await bereit(); $('#allenein').click(); for (const n of ['Sniffer', 'Hypnotix']) app(n).querySelector('.haken').click();
      $('#allelos').click(); await bereit(); const e = { nach: seite().los }; app('Hypnotix').querySelector('.paar').click(); await warte(() => $('.entwurf') && !$('.entwurf.leer'));
      e.ist = alle('.entwurf[aria-pressed=true]').map(b => b.textContent); klick('Zurück zu allen Apps'); await bereit();
      e.fehlt = Object.keys(NURFEIN).filter(m => !Feinsatz[m] || Schliff.motiv(Kern.voll(K.pruefRezept(Schliff.rezept(m)))) !== m); return e""")
    s = {n: w["rezept"].get("gelegt") for n, w in E.stand().items() if w.get("apps")}
    ok(s == {"boskoop-eigen-thunar": "finder", "hypnotix": "fernsehen"} and isinstance(r, dict) and r["ist"] == ["Von Hand gelegt"] and
       r["nach"] == "Alles umgewandelt" and not r["fehlt"], "was es von Hand gelegt gibt, wird genommen", [s, r])
    # Entwurf: glatte Umrisse gehen mit, auch nach dem Nachbessern. Entwürfe einer früheren Fassung entstehen neu, bearbeitete bleiben
    r = L.js(hilfe + """const e = {}, { bild } = await Heimat.ruf('vorbild', { programm: 'muster.desktop' }), r = Vorlage.FEIN[0].zeichne(Vorlage.zerlegen(await K.punkte(bild), K.GROSS), 'Muster', Vorlage.FEIN[0]), q = K.pruefRezept(r);
      const b = [...q.bild]; b[3] = b[3].slice(0, -1) + '#'; e.glatt = JSON.stringify(q.formen) === JSON.stringify(r.formen) && q.fassung === Vorlage.FASSUNG;
      e.anders = new Set([q, { ...q, bild: b }, { ...q, bild: b, formen: undefined }].map(r => Kern.svg(r))).size; const { fassung, formen, ...alt } = q;
      for (const [n, name] of [['muster', 'a-muster'], ['boskoop-eigen-bild', 'e1']]) await Heimat.ruf('einsetzen', { namen: [n], bilder: await K.bildsatz(Kern.svg(alt)), titel: n, ziel: n, rezept: { ...alt, name }, gruppe: 'apps' });
      localStorage.removeItem('knopfpresse-alleapps'); return e""")
    ok(isinstance(r, dict) and r["glatt"] and r["anders"] == 3, "Entwürfe behalten ihre glatten Umrisse, auch nachgebessert", r)
    L.w.close()
    L.warten(lambda: L.app.fenster is None, 5)
    L.auf()
    L.warten(lambda: L.da and L.w.web.get_estimated_load_progress() == 1)
    r = L.js(hilfe + "await K.alleApps(); await bereit(); return seite().apps")
    ok(isinstance(r, list) and "Muster: " in r and "Foto-AppImage: Umgewandelt" in r and "Hypnotix: Umgewandelt" in r,
       "Entwürfe einer früheren Fassung entstehen neu, bearbeitete bleiben", [L.da, r])
    L.w.close()


ALLE_TEXTE = """
const warte = ms => new Promise(r => setTimeout(r, ms)), da = new Set(), $ = id => document.getElementById(id);
const lies = () => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); while (w.nextNode()) {
  const e = w.currentNode.parentElement; if (!e.closest('script,style,textarea,pre,.api')) da.add(w.currentNode.data.trim()); }
  for (const e of document.querySelectorAll('[title],[aria-label],[placeholder],[alt],[aria-valuetext]')) if (!e.closest('.api'))
    for (const a of ['title', 'aria-label', 'placeholder', 'alt', 'aria-valuetext']) if (e.hasAttribute(a)) da.add(e.getAttribute(a).trim()); };
const K = Knopfpresse;
"""


def teil_englisch(o):
    welt(o)
    L = Lauf()
    ok(L.da is True, "die Seite startet auf Englisch", L.da)
    en = json.load(open(os.path.join(HIER, "web", "en.json"), encoding="utf-8"))
    import hashlib
    alt = [n for n, w in en.items() if hashlib.sha256(open(os.path.join(HIER, "web", n), "rb").read()).hexdigest() != w["sha256"]]
    ok(not alt, "web/en.json passt zu den Quellen (sonst: node quelle/englisch.mjs)", alt)
    texte = set(L.js(ALLE_TEXTE + """
    for (const i of [K.APFEL, BIBLIOTHEK[2], BEISPIELE[0]]) { K.oeffne(i); await new Promise(r => K.fertigDann(r));
      for (const n of [1, 2, 3, 4, 5]) { K.P.geh(n); await warte(60); lies(); } }
    for (const m of Object.keys(Kern.MATERIALIEN)) { K.oeffne({ ...BIBLIOTHEK[4], material: m, licht: 45 }); await new Promise(r => K.fertigDann(r)); lies(); }
    K.P.geh(1); [...$('tafelp').querySelectorAll('button')].forEach(b => /yourself/.test(b.textContent) && b.click()); await warte(80); lies();
    for (const id of ['hand', 'material', 'form', 'f:#', 'bewegung']) { try { K.P.oeffne?.(id); } catch {} await warte(40); lies(); }
    for (const frei of [0, 1]) { const m = BIBLIOTHEK[4]; K.oeffne({ ...m, ...Schliff.wechsel(m, 'einlage'), frei }); await new Promise(r => K.fertigDann(r));
      for (const n of [1, 2, 3, 4, 5]) { K.P.geh(n); await warte(60); lies(); }
      for (const id of ['hand', 'material', 'form', 'bewegung']) { try { K.P.oeffne?.(id); } catch {} await warte(40); lies(); }
      for (const [k, v] of [['fuge', 3], ['fuge', 5], ['fuge', 8], ['fuge', 13], ['fuge', 22], ['schliff', 0], ['schliff', .3], ['schliff', .6], ['schliff', .9]]) { K.setze({ [k]: v }); await warte(40); lies(); } }
    $('icons').click(); await warte(80); lies(); $('fenster').close();
    return [...da]""")) | set(L.js(ALLE_TEXTE + """
    $('anleitung').click(); await warte(150); lies(); $('fenster').open && $('fenster').close();
    $('ansicht').click(); await warte(150); lies();
    for (const i of [BIBLIOTHEK[4], { ...BIBLIOTHEK[4], ...Schliff.wechsel(BIBLIOTHEK[4], 'einlage') }, BEISPIELE[0]]) { K.oeffne(i); await new Promise(r => K.fertigDann(r));
      for (const b of [...$('reiter').children]) { b.click(); await warte(60); lies(); } }
    for (const id of ['satz', 'wuerfeln', 'foto']) { $(id).click(); await warte(250); lies(); $('fenster').close(); }
    K.auswahl(); await warte(900); lies(); $('fenster').close();
    return [...da]""")) | set(L.js(ALLE_TEXTE + """
    const bis = async f => { for (let i = 0; i < 300 && !f(); i++) await warte(30); }, q = s => document.querySelector(s);
    $('ansicht').click(); K.P.geh(1);
    for (const n of ['Muster', 'Firefox']) { K.vonApp(); lies(); await bis(() => q('.zielwand')); lies();
      [...document.querySelectorAll('button.ziel')].find(b => b.textContent === n).click(); await bis(() => q('.entwurf')); lies();
      await bis(() => !q('.entwurf.leer')); lies(); }
    q('.entwurf').click(); await warte(200); lies(); K.P.geh(5); await warte(80); lies(); K.auswahl({ id: 'fest.desktop' }); await warte(900); lies(); $('fenster').close();
    K.alleApps(); lies(); await bis(() => q('.app')); lies(); await bis(() => !q('.app.wartet')); lies(); $('allenein').click(); lies();
    const app = [...document.querySelectorAll('.app')].find(a => a.textContent.includes('Muster')); app.querySelector('.haken').click(); lies(); app.querySelector('.paar').click(); await bis(() => q('.entwurf') && !q('.entwurf.leer')); lies();
    [...document.querySelectorAll('.vornach button')][0].click(); await warte(300); lies(); K.P.geh(5); await warte(80); lies(); [...document.querySelectorAll('#tafelp button')].find(b => /all apps/.test(b.textContent)).click(); await warte(200);
    $('allelos').click(); await bis(() => /converted|didn/.test($('allelos').textContent) && !$('allezurueck').disabled); lies(); [...document.querySelectorAll('.app')].find(a => a.textContent.includes('Muster')).querySelector('.haken').click(); lies(); $('allezurueck').click(); await warte(900); lies();
    return [...da]""")) - {""}
    deutsch = re.compile(r"[äöüßÄÖÜ„]|\b(der|die|das|ein|eine|einen|und|nicht|dein|deine|mit|von|ist|kein|keine|zum|zur|aus|bei|für|im|den|"
                         r"Schritt|Farbe|Größe|Tiefe|Licht|Regler|Knopf|Ordner|Programme|Zeile|sichern|Modul|Bild|Klick|Tipp|Zieh)\b")
    rest = sorted(t for t in texte if deutsch.search(t) and not t.startswith("Festes Bild") and "regler(" not in t)
    ok(len(texte) > 330, "%d Texte gesehen" % len(texte))
    ok(not rest, "kein deutscher Text übrig", rest[:20])
    ok(any("Heidi’s hand" in t for t in texte) and "Button Press" == L.w.get_title(), "Name und Texte sind englisch", L.w.get_title())
    ok(not any("," in t for t in texte if re.fullmatch(r"[\d.,]+", t)), "Zahlen mit Punkt")
    L.w.close()


TEILE = {"einsetzen": teil_einsetzen, "fenster": teil_fenster, "apps": teil_apps, "englisch": teil_englisch}


def haupt(namen):
    laeufe = []
    for n in namen:
        r, w = os.pipe()
        x = subprocess.Popen(["Xvfb", "-displayfd", str(w), "-screen", "0", "1280x900x24", "-nolisten", "tcp"], pass_fds=[w],
                             stderr=subprocess.DEVNULL)
        os.close(w)
        with os.fdopen(r) as f:
            anzeige = f.readline().strip()
        en = n == "englisch"
        um = dict(os.environ, DISPLAY=":" + anzeige, LANG="C.UTF-8", LC_ALL="", LANGUAGE="en" if en else "de",
                  BOSKOOP_LOCALEDIR=os.path.join(tempfile.gettempdir(), "kp-sprachen"))
        kopf = ["dbus-run-session", "--"] if shutil.which("dbus-run-session") else []
        laeufe.append((n, x, subprocess.Popen(kopf + [sys.executable, os.path.abspath(__file__), "--teil", n], env=um,
                                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)))
    schlecht = 0
    for n, x, p in laeufe:
        try:
            aus, err = p.communicate(timeout=170)
        except subprocess.TimeoutExpired:
            p.kill()
            aus, err = p.communicate()
            aus += "  FEHLER  Zeit abgelaufen\n"
        x.terminate()
        print(n + ":\n" + aus, end="")
        if p.returncode or "FEHLER" in aus or " ok " not in aus:
            schlecht += 1
            print("".join("    " + z + "\n" for z in err.splitlines()
                          if not re.search("dbus-daemon|dbind|libupower|^$|connection to the bus", z))[-3000:])
    print("Alles in Ordnung." if not schlecht else "Es gab Fehler.")
    return 1 if schlecht else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--teil"]:
        ordner = tempfile.mkdtemp(prefix="knopfpresse-")
        try:
            TEILE[sys.argv[2]](ordner)
        finally:
            subprocess.run(["pkill", "-P", str(os.getpid())], check=False)
            shutil.rmtree(ordner, ignore_errors=True)
        sys.exit(1 if FEHLER else 0)
    for po in ("en",):                      # frische Übersetzung für die Menüs
        z = os.path.join(tempfile.gettempdir(), "kp-sprachen", po, "LC_MESSAGES")
        os.makedirs(z, exist_ok=True)
        if shutil.which("msgfmt"):
            subprocess.run(["msgfmt", "-o", os.path.join(z, "boskoop.mo"), os.path.join(REPO, "sprachen", po + ".po")], check=False)
    sys.exit(haupt([a for a in sys.argv[1:] if a in TEILE] or list(TEILE)))
