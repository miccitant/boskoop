#!/usr/bin/python3 -I
"""Prueft den Wechsel Hell/Dunkel, wie ihn der Zeitgeber (Anmeldung, 7 und 19 Uhr) macht, ohne Fenster und ohne
   die Sitzung: eigenes HOME, nachgebildetes Grund-Thema.   python3 -I programme/systemeinstellungen/pruefen-modus.py"""
import configparser
import importlib.machinery
import os
import stat
import sys
import tempfile
import threading

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ["HOME"] = T
os.environ.pop("DISPLAY", None)
sys.argv = ["boskoop-einstellungen"]
e = importlib.machinery.SourceFileLoader("einstellungen", os.path.join(H, "boskoop-einstellungen")).load_module()
FEHLER = 0


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


# Grund-Thema nachgebildet
Q = os.path.join(T, "grund")
os.makedirs(os.path.join(Q, "gtk-3.0"))
os.makedirs(os.path.join(Q, "gtk-2.0"))
open(os.path.join(Q, "index.theme"), "w").write("[Desktop Entry]\nName=Grund\n")
open(os.path.join(Q, "gtk-3.0", "gtk.css"), "w").write("a { color: %s; }\n" % e.AKZENT_BASIS)
open(os.path.join(Q, "gtk-3.0", "bild.png"), "w").write("x")
e.thema_ordner = lambda _b: Q
akzent = [k for k, _n, _f in e.AKZENTE if k != "blau"][0]
THEMEN = os.path.join(T, ".local/share/themes")

# 1. Zweiter Lauf ohne Aenderung laesst das laufende Thema stehen (keine Luecke beim Anmelden)
name = e.akzent_thema("Grund", akzent)
css = os.path.join(THEMEN, name, "gtk-3.0", "gtk.css")
offen = os.open(css, os.O_RDONLY) if os.path.exists(css) else None
pruef("Akzent-Thema wird angelegt (%s)" % name, name != "Grund" and offen is not None)
pruef("zweiter Lauf: Thema bleibt unberuehrt (nicht geloescht und neu gebaut)",
      e.akzent_thema("Grund", akzent) == name and os.fstat(offen).st_nlink == 1)

# 2. Zwei Laeufe zugleich (Zeitgeber und offene Einstellungen) liefern beide das Akzent-Thema, keine Reste
erg = []
bremse = threading.Barrier(2)


def lauf(farbe):
    bremse.wait()
    for _ in range(30):
        erg.append(e.akzent_thema("Grund", farbe) == "Grund-" + farbe)
        try:
            open(css, "a").write("/* geaendert */\n")      # erzwingt Neubau
        except FileNotFoundError:
            pass                    # der andere Lauf tauscht gerade den Ordner (die Pruefung unten zaehlt)


th = [threading.Thread(target=lauf, args=(akzent,)) for _ in range(2)]
for t in th:
    t.start()
for t in th:
    t.join()
pruef("zwei Laeufe zugleich: immer das Akzent-Thema (%d von %d)" % (sum(erg), len(erg)), all(erg))
pruef("zwei Laeufe zugleich: keine halben Ordner liegen", sorted(os.listdir(THEMEN)) == [name]
      and os.path.isfile(os.path.join(THEMEN, name, "index.theme")))

# 3. KeePassXC-Einstellung nicht schreibbar: der Wechsel bricht nicht ab
K = os.path.join(T, ".config/keepassxc")
os.makedirs(K)
open(os.path.join(K, "keepassxc.ini"), "w").write("[GUI]\n")
os.chmod(K, stat.S_IRUSR | stat.S_IXUSR)
try:
    e.keepass_leiste("hell")
    ok = True
except OSError as x:
    ok = False
    print("      ", type(x).__name__, x)
os.chmod(K, stat.S_IRWXU)
pruef("KeePassXC-Einstellung schreibgeschuetzt: kein Abbruch", ok)

# 4. Zeitgeber-Dienst: der im Hintergrund gestartete Neustart des Toshy-Symbols darf das Ende des Laufs ueberleben
u = configparser.ConfigParser(strict=False)
u.read(os.path.join(H, "boskoop-modus.service"))
pruef("Zeitgeber-Dienst laesst das Toshy-Symbol weiterlaufen (KillMode=process)",
      u.get("Service", "KillMode", fallback="") == "process")

# 5. Akzentfarbe: auch die abgeleiteten Toene (Zeile unter der Maus, gedrueckter Knopf) werden umgefaerbt,
#    Links (anderer Blauton) bleiben
css = ("treeview.view:selected { background-color: #0860F2; }\n"
       "treeview.view:selected:hover { background-color: #085ae3; }\n"
       "button:active { background-color: #2e7cf7; box-shadow: 0 0 0 1px rgba(6, 76, 193, 0.5); }\n"
       "link { color: #3484e2; }\n")
lila = e.akzent_toene(css, "#A550A7")
pruef("Akzentfarbe ersetzt das Blau", "#a550a7" in lila.lower() and "#0860f2" not in lila.lower())
pruef("Akzentfarbe auch unter der Maus und gedrueckt",
      all(b not in lila for b in ("#085ae3", "#2e7cf7", "6, 76, 193")))
pruef("Links bleiben blau", "#3484e2" in lila)
pruef("Zeile unter der Maus bleibt etwas dunkler als die ausgewaehlte",
      "#085ae3" not in lila and lila.split("selected:hover { background-color: ")[1][:7] < "#a550a7")
# 6. Apfel oben links in der Akzentfarbe (Starter der Leiste zeigt die eingefaerbte Kopie)
st = os.path.join(T, ".config/xfce4/panel/launcher-3")
os.makedirs(st)
open(os.path.join(st, "boskoop-apfelmenue.desktop"), "w").write(
    "[Desktop Entry]\nExec=boskoop-apfelmenue-zeigen\nIcon=boskoop-apfel\n")
e.apfel_leiste("lila")
ic = [z for z in open(os.path.join(st, "boskoop-apfelmenue.desktop")).read().splitlines() if z.startswith("Icon=")]
pruef("Apfel in der Leiste lila", ic == ["Icon=" + os.path.join(T, ".local/share/boskoop/akzent/boskoop-apfel-lila.svg")]
      and "#A550A7" in open(ic[0][5:]).read())
e.apfel_leiste("blau")
pruef("Apfel in der Leiste wieder blau (Symbolthema)",
      "Icon=boskoop-apfel\n" in open(os.path.join(st, "boskoop-apfelmenue.desktop")).read())

# 7. Fensterknoepfe in Akzentfarbe: Rahmen (xfwm4) und eigene Titelleisten (windows-assets) bekommen eingefaerbte
#    Knoepfe, Ampelfarben (prelight/hover) und graue (inactive/backdrop) bleiben; Schalter aus = wie vorher
import gi  # noqa: E402
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, GLib  # noqa: E402


def knopf(pfad, rgb, alpha=False):
    n = 4 if alpha else 3
    px = bytearray()
    for y in range(8):
        for x in range(8):
            innen = (x - 3.5) ** 2 + (y - 3.5) ** 2 < 10
            px += bytes(rgb if innen else (240, 240, 240)) + (bytes([255 if innen else 0]) if alpha else b"")
    GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(px)), GdkPixbuf.Colorspace.RGB, alpha, 8, 8, 8,
                                    8 * n).savev(pfad, "png", [], [])


def mitte(pfad):
    pb = GdkPixbuf.Pixbuf.new_from_file(pfad)
    p = pb.get_pixels()
    i = 4 * pb.get_rowstride() + 4 * pb.get_n_channels()
    return tuple(p[i:i + 3]), tuple(p[0:3])


R = os.path.join(T, "rahmen")
os.makedirs(os.path.join(R, "xfwm4"))
os.makedirs(os.path.join(R, "gtk-3.0", "windows-assets"))
open(os.path.join(R, "index.theme"), "w").write("[Desktop Entry]\nName=Rahmen\n")
open(os.path.join(R, "gtk-3.0", "gtk.css"), "w").write("a { color: red; }\n")
open(os.path.join(R, "xfwm4", "themerc"), "w").write("button_offset=10\n")
for n, f in (("close-active", (242, 80, 86)), ("close-prelight", (242, 80, 86)), ("close-inactive", (208, 208, 208)),
             ("hide-active", (250, 196, 56))):
    knopf(os.path.join(R, "xfwm4", n + ".png"), f)
for n, f in (("titlebutton-close", (242, 80, 86)), ("titlebutton-close-hover", (242, 80, 86)),
             ("titlebutton-close-backdrop", (208, 208, 208)), ("titlebutton-minimize@2", (250, 196, 56))):
    knopf(os.path.join(R, "gtk-3.0", "windows-assets", n + ".png"), f, alpha=True)
e.thema_ordner = lambda _b: R
name = e.akzent_thema("Rahmen", "lila")
Z = os.path.join(THEMEN, name)
lila = (0xA5, 0x50, 0xA7)
nah = lambda a, b: all(abs(x - y) <= 12 for x, y in zip(a, b))  # noqa: E731
pruef("Rahmen-Knopf (rot und gelb) in Akzentfarbe, Hintergrund bleibt",
      all(nah(mitte(os.path.join(Z, "xfwm4", n + ".png"))[0], lila) for n in ("close-active", "hide-active"))
      and mitte(os.path.join(Z, "xfwm4", "close-active.png"))[1] == (240, 240, 240))
pruef("Rahmen: Ampel unter dem Zeiger und grau im Hintergrund bleiben",
      os.path.realpath(os.path.join(Z, "xfwm4", "close-prelight.png")) == os.path.join(R, "xfwm4", "close-prelight.png")
      and os.path.realpath(os.path.join(Z, "xfwm4", "close-inactive.png")) == os.path.join(R, "xfwm4", "close-inactive.png"))
W = os.path.join(Z, "gtk-3.0", "windows-assets")
pruef("eigene Titelleiste: Knoepfe in Akzentfarbe (auch @2), Ampel unter dem Zeiger",
      nah(mitte(os.path.join(W, "titlebutton-close.png"))[0], lila)
      and nah(mitte(os.path.join(W, "titlebutton-minimize@2.png"))[0], lila)
      and mitte(os.path.join(W, "titlebutton-close-hover.png"))[0] == (242, 80, 86)
      and mitte(os.path.join(W, "titlebutton-close-backdrop.png"))[0] == (208, 208, 208))
offen = os.open(os.path.join(Z, "index.theme"), os.O_RDONLY)
pruef("zweiter Lauf mit Knoepfen: Thema bleibt unberuehrt",
      e.akzent_thema("Rahmen", "lila") == name and os.fstat(offen).st_nlink == 1)
pruef("auch Blau bekommt eigene Knoepfe", e.akzent_thema("Rahmen", "blau") == "Rahmen-blau")
os.makedirs(os.path.dirname(e.KNOEPFE_AMPEL), exist_ok=True)
open(e.KNOEPFE_AMPEL, "w").close()
pruef("Schalter aus: Blau = Grundthema, Rahmen wie vorher",
      e.akzent_thema("Rahmen", "blau") == "Rahmen" and e.rahmen_thema("Rahmen-xhdpi", "lila") == "Rahmen-xhdpi")
e.akzent_thema("Rahmen", "lila")
pruef("Schalter aus: Ampel-Knoepfe auch im Akzentthema",
      os.path.islink(os.path.join(Z, "xfwm4")) and os.path.islink(os.path.join(Z, "gtk-3.0", "windows-assets")))
os.remove(e.KNOEPFE_AMPEL)
os.symlink(R, os.path.join(T, "rahmen-xhdpi"))
e.thema_ordner = lambda b: os.path.join(T, b.lower())
pruef("grosser Bildschirm: eigener Rahmen-Ordner <rahmen>-xhdpi-<farbe>",
      e.rahmen_thema("Rahmen-xhdpi", "lila") == "Rahmen-xhdpi-lila"
      and nah(mitte(os.path.join(THEMEN, "Rahmen-xhdpi-lila", "xfwm4", "close-active.png"))[0], lila))

print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
