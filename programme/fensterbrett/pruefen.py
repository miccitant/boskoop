#!/usr/bin/env python3
"""Prüft Fensterbrett und Schreibtisch-Widgets ohne Mac und ohne Internet (etwa 30 Sekunden):

  python3 programme/fensterbrett/pruefen.py

1. Rechnen: Rechner, Umrechner, Sonne, Mond, Einrasten, Ablage und Übernahme der ersten Fassung, Netzdaten lesen.
2. Jedes Widget in jeder Größe mit Beispieldaten und „echt“ (ohne Netz, Batterie, Musik): nichts darf stolpern.
3. Bedienung mit xfwm4, wenn vorhanden: ablegen, ziehen, tippen, umdrehen, verdeckt = Ruhe, Bibliothek, Beenden.
Braucht python3-gi und GTK 3; ohne Display startet es Xvfb. Teil 3 braucht xfwm4, xdotool und xprop."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
if not os.environ.get("FENSTERBRETT_PRUEFUNG"):
    heim = tempfile.mkdtemp()
    um = dict(os.environ, FENSTERBRETT_PRUEFUNG="1", HOME=heim, LANGUAGE="de", LC_ALL="C.UTF-8", TZ="Europe/Vienna", NO_AT_BRIDGE="1", GTK_MODULES="",
              PYTHONDONTWRITEBYTECODE="1", GSETTINGS_BACKEND="memory", GDK_BACKEND="x11", FENSTERBRETT_ALLES="1",
              https_proxy="http://127.0.0.1:9", HTTPS_PROXY="http://127.0.0.1:9", ALL_PROXY="http://127.0.0.1:9")
    for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "GTK_THEME", "NO_PROXY", "no_proxy", "DISPLAY", "WAYLAND_DISPLAY"):
        um.pop(k, None)
    befehl = ["xvfb-run", "-a", "-s", "-screen 0 1280x800x24 +extension Composite", "dbus-run-session", "--", sys.executable, os.path.abspath(__file__)]
    try:
        sys.exit(subprocess.run(befehl, env=um).returncode)
    finally:
        shutil.rmtree(heim, ignore_errors=True)

sys.path.insert(0, HIER)
FEHLER = []


def pruefe(name, ist, soll=True):
    gut = ist == soll
    if not gut:
        FEHLER.append(name)
    if not gut or "-v" in sys.argv or name[0].isupper():
        print("  %s %s%s" % ("ok     " if gut else "FEHLER ", name, "" if gut else ": %r statt %r" % (ist, soll)))


# ================================================================ 1. Rechnen
print("Rechnen:")
from fensterbrett import himmel, kern, lager, quellen, raster, rechnen  # noqa: E402
for tasten, soll in (("12+3=", "15"), ("0.1+0.2=", "0.3"), ("2+3*4=", "20"), ("10/4=", "2.5"), ("1/3=", "0.333333333333"), ("5/0=", "?"),
                     ("200+10%=", "220"), ("50%", "0.5"), ("7=", "7"), ("5+=", "5"), ("3*4=+1=", "13"), ("99999999999999*99999999=", "1.000000e+22"),
                     ("8-8=", "0"), ("..5+1=", "1.5"), ("5/0=3+4=", "7")):
    w = rechnen.Rechenwerk()
    for t in tasten:
        a = w.taste(t)
    pruefe(tasten, a, soll)
w = rechnen.Rechenwerk()
for t in ("7", "pm", "+", "2", "="):
    a = w.taste(t)
pruefe("-7+2=", a, "-5")
pruefe("Rechenstreifen", w.zeile, "-7 + 2 = -5")
u = lambda *a: rechnen.zahl_text(rechnen.umrechnen(*a))      # noqa: E731
pruefe("Umrechner", [u(1, .0254, .01), u(100, "c", "f"), u(-40, "f", "c"), u(1, .01, 1000), u(3e9, 1, 1)], ["2,54", "212", "-40", "0,00001", "3000000000"])

T = 1782000000 // 86400 * 86400                         # 21. Juni 2026, 0 Uhr UTC
auf, unter = himmel.sonnenzeiten(T - 7200, 48.21, 16.37)[:2]
z = lambda t: time.strftime("%H:%M", time.localtime(t))      # noqa: E731
pruefe("Sonne in Wien am 21. Juni (Almanach 04:53 / 20:59)", abs(auf - (T - 7200 + 4 * 3600 + 53 * 60)) < 180 and abs(unter - (T - 7200 + 20 * 3600 + 59 * 60)) < 180)

ra = (0, 28, 1280, 720)
pruefe("Einrasten am Rand", raster.einrasten(9, 60, 164, 164, [], ra), (20, 48))
pruefe("Einrasten neben einem Nachbarn", raster.einrasten(205, 55, 164, 164, [(20, 48, 164, 164)], ra), (200, 48))
pruefe("frei bleibt frei", raster.einrasten(601, 333, 164, 164, [(20, 48, 164, 164)], ra), (601, 333))
r = raster.einrasten(60, 90, 164, 164, [(20, 48, 164, 164)], ra)
pruefe("nie übereinander", raster.ueberlappt((*r, 164, 164), (20, 48, 164, 164)), False)
teile = []
for b, h in ((164, 164), (344, 164), (344, 344), (164, 164), (344, 164)):
    teile.append((*raster.freier_platz(b, h, teile, ra), b, h))
pruefe("Freie Plätze ohne Überlappung", any(raster.ueberlappt(a, b, 15) for i, a in enumerate(teile) for b in teile[:i]), False)
pruefe("voller Schirm: trotzdem im Bild", all(0 <= v <= 1280 for v in raster.freier_platz(704, 344, [(0, 0, 1280, 800)], ra)))
p, b, h = raster.anordnen([(344, 164), (344, 344), (164, 164), (164, 164)], 704, 16)
pruefe("Mosaik füllt Lücken", (p, b, h), ([(0, 0), (360, 0), (0, 180), (180, 180)], 704, 344))

datei = os.path.join(tempfile.mkdtemp(), "f.json")
with open(datei, "w") as f:
    json.dump({"teile": [{"art": "uhr", "x": 3, "y": 4}, {"art": "zettel", "x": 9, "y": 9, "text": "Milch\nBrot", "farbe": "rosa"}, 7, {"x": 1}]}, f)
la = lager.Lager(datei)
pruefe("Übernahme der ersten Fassung", [(t["art"], t["ort"], t["opt"].get("text")) for t in la.teile], [("uhr", "brett", None), ("zettel", "brett", "Milch\nBrot")])
pruefe("ohne Widgets am Schreibtisch kein Start bei der Anmeldung", la.gebraucht(), False)
la.teile.append(dict(la.teile[0], ort="tisch"))
la.sichern()
lb = lager.Lager(datei)
pruefe("Sichern und laden", ([(t["art"], t["ort"]) for t in lb.teile], lb.gebraucht(), oct(os.stat(datei).st_mode)[-3:]),
       ([("uhr", "brett"), ("zettel", "brett"), ("uhr", "tisch")], True, "600"))
with open(datei, "w") as f:
    f.write("{kaputt")
pruefe("Kaputte Datei wird aufgehoben", (lager.Lager(datei).teile, os.path.exists(datei + ".kaputt")), ([], True))

rss = """<?xml version="1.0"?><rss><channel><title>Test</title><item><title>A &amp; B &lt;b&gt;fett&lt;/b&gt;</title><link>https://x.at/1</link>
<pubDate>Tue, 29 Dec 2026 10:00:00 +0100</pubDate></item><item><title>Zwei</title><link>javascript:alert(1)</link></item></channel></rss>"""
n = quellen.Nachrichten("https://x.at")
d = n.lesen(rss)
pruefe("RSS lesen", [(m["titel"], m["link"]) for m in d["meldungen"]], [("A & B fett", "https://x.at/1"), ("Zwei", "")])
pruefe("RSS mit eigenen Kürzeln wird abgelehnt", n.lesen('<!DOCTYPE a [<!ENTITY x "y">]><rss/>'), None)
pruefe("Atom lesen", n.lesen('<feed xmlns="http://www.w3.org/2005/Atom"><title>T</title><entry><title>E</title><link href="https://y.at"/>'
                             '<updated>2026-12-29T09:00:00Z</updated></entry></feed>')["meldungen"][0]["link"], "https://y.at")
pruefe("Kurse lesen", quellen.Kurse().lesen({"date": "2026-12-29", "rates": {"USD": 1.1, "x": 3}})["kurse"], {"USD": 1.1, "EUR": 1.0})


def wetterantwort(t0, versatz=3600):
    """wie api.open-meteo.com antwortet (timeformat=unixtime): ein Wintertag in Wien; t0 = Mitternacht vor Ort"""
    import math
    st = range(8 * 24)
    warm = [round(2.5 - 3.4 * math.cos((i % 24 - 3) / 24 * 2 * math.pi) - (i // 24) * .5, 1) for i in st]
    nass = [max(0, min(95, round(70 * math.sin((i - 20) / 26 * math.pi)))) for i in st]
    code = [3 if n < 30 else 61 if w > 1.5 else 73 for n, w in zip(nass, warm)]
    tage = range(8)
    return {"utc_offset_seconds": versatz,
            "current": {"time": t0 + 21 * 3600, "interval": 900, "temperature_2m": 1.4, "apparent_temperature": -2.1, "weather_code": 2,
                        "is_day": 0, "relative_humidity_2m": 78, "wind_speed_10m": 13.7, "wind_direction_10m": 292, "wind_gusts_10m": 31.3,
                        "pressure_msl": 1018.4},
            "hourly": {"time": [t0 + i * 3600 for i in st], "temperature_2m": warm, "weather_code": code, "precipitation_probability": nass,
                       "precipitation": [n / 80 if n > 40 else 0 for n in nass], "is_day": [int(8 <= i % 24 < 16) for i in st],
                       "uv_index": [None if i > 160 else .4 for i in st]},
            "daily": {"time": [t0 + i * 86400 for i in tage], "weather_code": [2, 61, 73, 71, 3, 1, 0, None],
                      "temperature_2m_max": [6.1, 5.2, 3.0, .8, 1.9, 3.3, 4.1, None], "temperature_2m_min": [-1.0, .4, -1.2, -4.4, -5.0, -3.1, -2.2, None],
                      "precipitation_probability_max": [18, 88, 70, 45, 10, 0, 0, None], "sunrise": [t0 + i * 86400 + 27900 for i in tage],
                      "sunset": [t0 + i * 86400 + 58080 for i in tage], "uv_index_max": [.8] * 7 + [None]}}


d = quellen.Wetter(48.208, 16.372).lesen(wetterantwort(T - 3600))
pruefe("Wetter lesen, auch mit Lücken", (d["jetzt"]["temp"], d["jetzt"]["tag"], len(d["stunden"]), len(d["tage"]), d["tage"][7]["hoch"]), (1.4, False, 192, 8, 0))
pruefe("Städte ohne Internet", quellen.zonen_suchen("wien")[0]["zone"], "Europe/Vienna")

# ================================================================ 2. alle Widgets
print("Widgets:")
import cairo  # noqa: E402
from gi.repository import GLib, Gtk  # noqa: E402
from fensterbrett.basis import ALLE, GRUPPEN  # noqa: E402
from fensterbrett.kachel import karte_malen  # noqa: E402
from fensterbrett.maler import Farben  # noqa: E402
from fensterbrett.symbole import SYMBOLE  # noqa: E402
from fensterbrett.wirt import klassen  # noqa: E402
klassen()


class Attrappe:
    """statt der Kachel"""
    def __getattr__(self, _n):
        return lambda *_a, **_k: True

    def massstab(self):
        return 1

    def hat_fokus(self):
        return False


def warten(sek=.05):
    ende = time.time() + sek
    while time.time() < ende:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        time.sleep(.005)


def malen(w, dunkel=False):
    fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, w.b + 36, w.h + 36)
    m = karte_malen(cairo.Context(fl), w, Farben(dunkel))
    return m


pruefe("Anzahl", len(ALLE) >= 40 and len({c.art for c in ALLE}) == len(ALLE))
pruefe("Alles beschrieben", [c.art for c in ALLE if not (c.name and c.text and c.symbol in SYMBOLE and c.gruppe in [g[0] for g in GRUPPEN])], [])
schlecht, drueber = [], []
for c in ALLE:
    for g in c.groessen:
        for probe in (True, False):
            try:
                w = c({}, g, probe=probe)
                w.kachel = Attrappe()
                w.start()
                m = malen(w, probe)
                w.takt()
                w.kinder()
                for k in m.knoepfe:
                    if k[1] < -1 or k[2] < -1 or k[1] + k[3] > w.b + 1 or k[2] + k[4] > w.h + 1:
                        drueber.append((c.art, g, k[0]))
                w.stopp()
            except Exception as e:
                schlecht.append((c.art, g, probe, repr(e)))
pruefe("Alle Widgets in allen Größen, mit und ohne Daten", schlecht, [])
pruefe("Klickflächen liegen auf der Karte", drueber, [])


def druecken(w, name):
    m = malen(w)
    next(k for k in m.knoepfe if k[0] == name)[5]()


arten = {c.art: c for c in ALLE}


def widget(art, g=None, **opt):
    w = arten[art](opt, g or arten[art].groessen[0])
    w.kachel = Attrappe()
    w.start()
    return w


w = widget("gewohnheiten")
druecken(w, "h0")
pruefe("Gewohnheit abhaken", (w.serie(0), w.serie(1)), (1, 0))
w = widget("fokus")
druecken(w, "los")
lief = bool(w.opt.get("ende"))
druecken(w, "los")
pruefe("Fokus starten und anhalten", (lief, w.opt.get("ende"), round(w.opt["rest"] / 60)), (True, None, 25))
w = widget("fokus", ende=time.time() - 9000)
pruefe("Alter Wecker klingelt nicht nach", w.opt["ende"], None)
w = widget("puzzle")
w.mischeln()
l = w.lage()
pruefe("Puzzle gemischt", sorted(l) == list(range(16)) and l != list(range(16)))
l = list(range(16))
l[15], l[14] = l[14], l[15]
w.opt["lage"] = l
w.schieben(15)
pruefe("Puzzle gelöst", w.geloest())
w = widget("baum")
w.opt["gepflanzt"] = "2020-01-01"
pruefe("Bäumchen wächst", w.alter() > 2000)
w = widget("umrechner", "l", wert="20", was=3)
druecken(w, "z1")
pruefe("Umrechner: Zeile antippen dreht um", (w.opt["wert"], w.opt["von"]), ("68", 1))

# ================================================================ 3. Bedienung
if not (shutil.which("xfwm4") and shutil.which("xdotool")):
    print("Bedienung: übersprungen (xfwm4 oder xdotool fehlt)")
else:
    print("Bedienung:")
    wm = subprocess.Popen(["xfwm4", "--vblank=off"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    konf = os.path.expanduser("~/.config/boskoop/fensterbrett.json")
    prot = tempfile.TemporaryFile("w+")
    PROG = [sys.executable, os.path.join(HIER, "boskoop-fensterbrett")]
    um = dict(os.environ, FENSTERBRETT_WARTEN="0")

    def rufen(*a):
        subprocess.run([*PROG, *a], env=um, stderr=subprocess.DEVNULL, timeout=20)
        time.sleep(.7)

    def x(*a):
        return subprocess.run(["xdotool", *map(str, a)], capture_output=True, text=True).stdout.strip()

    def stand():
        time.sleep(1)
        if not os.path.exists(konf):
            prot.seek(0)
            sys.exit("Programm läuft nicht: " + prot.read())
        with open(konf) as f:
            return json.load(f)

    def fenster(name):
        return x("search", "--onlyvisible", "--name", "^%s$" % name).split()

    p = subprocess.run([*PROG, "--dienst"], env=um, timeout=10)
    pruefe("Anmeldung ohne Widgets: gleich wieder fertig", p.returncode, 0)
    haupt = subprocess.Popen([*PROG, "--dazu", "zettel"], env=um, stderr=prot, stdin=subprocess.DEVNULL)
    time.sleep(2)
    rufen("--dazu", "stoppuhr")
    d = stand()["teile"]
    pruefe("Zwei Widgets abgelegt", [(t["art"], t["ort"], t["x"], t["y"]) for t in d], [("zettel", "tisch", 20, 20), ("stoppuhr", "tisch", 20, 200)])
    f = subprocess.Popen([sys.executable, "-c", "import gi\ngi.require_version('Gtk','3.0')\nfrom gi.repository import Gtk\nw=Gtk.Window(title='Gegenstelle')\n"
                          "w.set_default_size(700,600)\nw.connect('destroy',Gtk.main_quit)\nw.show()\nw.move(500,60)\nGtk.main()"], stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    rufen("--dazu", "mond")
    pruefe("Neues Widget nimmt anderen Fenstern nicht den Fokus", x("getactivewindow", "getwindowname"), "Gegenstelle")
    x("mousemove", 100, 100, "click", 1)
    time.sleep(.3)
    x("type", "Hallo")
    pruefe("Am Zettel tippen", stand()["teile"][0]["opt"].get("text"), "Hallo")
    x("mousemove", 100, 225, "mousedown", 1)
    for i in range(9):
        x("mousemove", 100 + i * 32, 225 - i * 22)
    x("mouseup", 1)
    t = stand()["teile"][1]
    pruefe("Ziehen rastet neben dem Nachbarn ein", (t["x"], t["y"]), (t["x"], 20))
    gid = fenster("Gegenstelle")[0]
    x("windowmove", gid, 0, 0, "windowsize", gid, 1280, 780, "windowactivate", gid)
    time.sleep(1)
    st = lambda: int(open("/proc/%d/status" % haupt.pid).read().split("voluntary_ctxt_switches:")[1].split()[0])     # noqa: E731
    v = st()
    time.sleep(4)
    pruefe("Verdeckt = Ruhe (Aufwachen in 4 s: %d)" % (st() - v), st() - v < 12)
    f.terminate()
    time.sleep(.8)
    x("key", "--clearmodifiers", "Escape")
    rufen()
    pruefe("Fensterbrett offen, mit Anfang gefüllt", (len(fenster("Fensterbrett")), sum(t["ort"] == "brett" for t in stand()["teile"]) > 6), (1, True))
    x("type", "12*4=")
    time.sleep(.3)
    x("key", "Escape")
    time.sleep(.8)
    pruefe("Esc schließt es", fenster("Fensterbrett"), [])
    # Tastenkürzel: eine gehaltene Taste zählt einmal, erst nach dem Loslassen wieder
    ms = lambda: "--taste=%d" % (time.time() * 1000)        # noqa: E731
    x("keydown", "F12")
    rufen(ms())
    halten = ms()
    rufen(halten)
    pruefe("Taste halten: Fensterbrett bleibt offen", len(fenster("Fensterbrett")), 1)
    x("keyup", "F12")
    time.sleep(.15)
    rufen(halten)
    pruefe("Verspätete Wiederholung zählt nicht", len(fenster("Fensterbrett")), 1)
    rufen(ms())
    pruefe("Noch einmal drücken schließt", fenster("Fensterbrett"), [])
    rufen(ms())
    griff = subprocess.run([sys.executable, "-c", "import ctypes,time\nx=ctypes.CDLL('libX11.so.6')\nx.XOpenDisplay.restype=ctypes.c_void_p\n"
                            "d=ctypes.c_void_p(x.XOpenDisplay(None))\nx.XDefaultRootWindow.restype=ctypes.c_ulong\n"
                            "print(x.XGrabKeyboard(d,ctypes.c_ulong(x.XDefaultRootWindow(d)),0,1,1,ctypes.c_ulong(0)))\nx.XFlush(d)\ntime.sleep(.6)"],
                           capture_output=True, text=True).stdout.strip()
    pruefe("Kurzbefehl-Taste nimmt den Fokus: bleibt offen", (griff, len(fenster("Fensterbrett"))), ("0", 1))
    rufen(ms())
    pruefe("Danach schließt die Taste", fenster("Fensterbrett"), [])
    rufen("--bibliothek")
    time.sleep(1.5)
    pruefe("Bibliothek offen", len(fenster("Widgets")), 1)
    zustand = subprocess.run(["xprop", "-id", fenster("Widgets")[0], "_NET_WM_STATE"], capture_output=True, text=True).stdout
    pruefe("Bibliothek macht kein Symbol im Dock", "SKIP_TASKBAR" in zustand)
    vorher = len(stand()["teile"])
    x("mousemove", 33, 33 - 10, "click", 1)                 # das Minus am Zettel
    d = stand()
    pruefe("Mit − wegnehmen, aufgehoben zum Zurückholen", (len(d["teile"]), d["weg"][0]["opt"]["text"]), (vorher - 1, "Hallo"))
    x("windowactivate", fenster("Widgets")[0])
    time.sleep(.3)
    x("key", "Escape")
    rufen("--setze", "tisch=0")
    try:
        haupt.wait(8)
    except subprocess.TimeoutExpired:
        haupt.kill()
    pruefe("Nichts mehr zu zeigen: Programm beendet sich", haupt.returncode, 0)
    prot.seek(0)
    pruefe("Keine Fehlermeldungen", [z for z in prot.read().splitlines() if z.strip() and "dbind" not in z and "Gdk-WARNING" not in z][:12], [])
    wm.terminate()

print("Alles in Ordnung." if not FEHLER else "Es gab %d Fehler: %s" % (len(FEHLER), ", ".join(FEHLER)))
sys.exit(1 if FEHLER else 0)
