#!/usr/bin/python3 -I
"""Prueft den zweiten Symbolsatz "Feinschliff" ohne Fenster und ohne die Sitzung (braucht python3-gi, GTK 3).
   python3 -I programme/feinschliff-symbole/pruefen.py"""
import importlib.machinery
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.dom.minidom

H = os.path.dirname(os.path.abspath(__file__))
PIXEL = os.path.join(H, "..", "pixel-symbole")
EINST = os.path.join(H, "..", "systemeinstellungen", "boskoop-einstellungen")
T = tempfile.mkdtemp()
ICONS = os.path.join(T, ".local/share/icons")
os.environ["HOME"] = T
os.environ["XDG_DATA_HOME"] = os.path.join(T, ".local/share")
os.environ["XDG_DATA_DIRS"] = "/usr/share"
os.environ.pop("DISPLAY", None)
FEHLER = 0


def pruef(text, ja, mehr=""):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text + ("" if ja else ": %s" % mehr))
    FEHLER |= not ja


namen = {}
for z in open(os.path.join(PIXEL, "namen.txt"), encoding="utf-8"):
    if z.strip() and not z.startswith("#"):
        motiv, *n = z.split()
        namen[motiv] = n
namen["einstellungen"], namen["rettung"] = ["boskoop-einstellungen"], ["boskoop-rettung"]
nurhier, erkannt = {}, []       # Programme, die es nur in diesem Satz gibt; rechts vom Doppelpunkt nur fuer die Knopfpresse
for z in open(os.path.join(H, "namen.txt"), encoding="utf-8"):
    if z.strip() and not z.startswith("#"):
        links, _, rechts = z.partition(":")
        motiv, *n = links.split()
        nurhier[motiv] = n
        erkannt += rechts.split()
doppelt = [n for n in namen if n in nurhier]
namen.update(nurhier)
alle = [n for liste in namen.values() for n in liste]
doppelt += [n for n in set(alle + erkannt) if (alle + erkannt).count(n) > 1]
pruef("kein Name steht zweimal in den zwei Listen", not doppelt, doppelt)

# 1. Bilder: zu jedem Motiv gibt es hier eines, alle sind gueltig und quadratisch
SYM = os.path.join(H, "symbole")
fehlt = [m for m in namen if m not in ("@finder", "kalender") and not os.path.isfile(os.path.join(SYM, m + ".svg"))]
fehlt += [str(t) for t in range(1, 32) if not os.path.isfile(os.path.join(SYM, "kalender", "%d.svg" % t))]
pruef("jedes Motiv der zwei Listen hat ein Feinschliff-Bild", not fehlt, fehlt)
krumm = []
for wurzel, _o, dateien in os.walk(SYM):
    for d in dateien:
        try:
            k = xml.dom.minidom.parse(os.path.join(wurzel, d)).documentElement
            b = k.getAttribute("viewBox").split()
            if len(b) != 4 or b[2] != b[3]:
                krumm.append(d)
        except Exception as x:  # noqa: BLE001
            krumm.append("%s (%s)" % (d, x))
pruef("alle Bilder sind gueltige, quadratische SVG-Dateien", not krumm, krumm)
regel = []
for wurzel, _o, dateien in os.walk(SYM):
    for d in dateien:
        s = open(os.path.join(wurzel, d), encoding="utf-8").read()
        q = re.findall(r"<rect [^>]*?width=\"([\d.]+)\" height=\"([\d.]+)\"", s)
        # genau ein rohes Pixel, quadratisch und ohne Verlauf; keine Schatten, Bilder oder Schriften
        if len(q) != 1 or q[0][0] != q[0][1] or re.search(r"<(filter|image|text|style|script)\b|https?://(?!www\.w3\.org/2000/svg)", s) \
                or re.search(r"<rect [^>]*url\(", s):
            regel.append(d)
pruef("jedes Bild hat genau ein rohes Pixel und keine Schatten", not regel, regel)

# 2. Themen bauen; WhiteSur nachgebildet mit denselben Namen (dort gewinnt sonst das andere Bild) und einem fremden
os.makedirs(ICONS)
r = subprocess.run(["sh", os.path.join(H, "thema-bauen.sh"), ICONS], capture_output=True, text=True)
pruef("thema-bauen.sh laeuft ohne Meldung", r.returncode == 0 and not (r.stdout + r.stderr), r.stdout + r.stderr)
LEER = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><rect width="16" height="16"/></svg>'
GR = (16, 22, 24, 32, 48, 64, 128)
for thema in ("WhiteSur", "WhiteSur-dark"):
    os.makedirs(os.path.join(ICONS, thema))
    with open(os.path.join(ICONS, thema, "index.theme"), "w") as f:
        f.write("[Icon Theme]\nName=%s\nDirectories=%s\n" % (thema, ",".join("a%d" % g for g in GR)))
        for g in GR:
            f.write("\n[a%d]\nSize=%d\nType=Fixed\n" % (g, g))
    for g in GR:
        d = os.path.join(ICONS, thema, "a%d" % g)
        os.makedirs(d)
        for n in alle + ["nur-in-whitesur", "folder-symbolic"]:
            open(os.path.join(d, n + ".svg"), "w").write(LEER)

sys.argv = ["boskoop-einstellungen"]
e = importlib.machinery.SourceFileLoader("einstellungen", EINST).load_module()
Gtk = e.Gtk
for thema in ("boskoop-feinschliff", "boskoop-feinschliff-dark"):
    it = Gtk.IconTheme()
    it.set_search_path([ICONS])
    it.set_custom_theme(thema)
    falsch = []
    for n in alle:
        for g in (16, 22, 24, 32, 48, 57, 64, 96, 128, 240, 256, 512):
            for s in (1, 2):
                i = it.lookup_icon_for_scale(n, g, s, 0)
                if not i or "boskoop-feinschliff" not in (i.get_filename() or ""):
                    falsch.append("%s %d@%d" % (n, g, s))
    pruef("%s: eigenes Bild in jeder Groesse, 1x und 2x" % thema, not falsch, falsch[:5])
    i = it.lookup_icon("nur-in-whitesur", 24, 0)
    grund = "WhiteSur-dark" if thema.endswith("dark") else "WhiteSur"
    pruef("%s: alles andere kommt aus %s" % (thema, grund), i and "/%s/" % grund in i.get_filename(),
          i and i.get_filename())
    i = [n for n in erkannt if it.has_icon(n)]
    pruef("%s: Namen, die auch in Leisten vorkommen, bleiben frei" % thema, not i, i)
    i = it.lookup_icon("folder-symbolic", 16, 0)
    pruef("%s: einfarbige Leisten-Symbole bleiben" % thema, i and "/WhiteSur" in i.get_filename())

# 3. Umschalten in den Systemeinstellungen (xfconf nachgebildet)
wert = {("xsettings", "/Net/ThemeName"): "WhiteSur-Light-solid", ("xsettings", "/Net/IconThemeName"): "WhiteSur"}
e.xget = lambda k, p, v=None: wert.get((k, p), v)
e.xset = lambda k, p, _t, w: wert.__setitem__((k, p), w)
e.gset = lambda *a, **k: None
e.keepass_leiste = lambda _m: None
e.toshy_leiste = lambda: None


def symbole():
    return wert["xsettings", "/Net/IconThemeName"]


pruef("Standard sind die Pixel-Symbole", e.symbolsatz_jetzt() == "pixel")
e.modus_setzen("dunkel")
pruef("Pixel: Dunkel nimmt WhiteSur-dark wie bisher", symbole() == "WhiteSur-dark", symbole())
e.symbolsatz_setzen("feinschliff")
pruef("Feinschliff waehlen (dunkel)", symbole() == "boskoop-feinschliff-dark", symbole())
e.modus_setzen("hell")
pruef("Wechsel auf Hell behaelt Feinschliff", symbole() == "boskoop-feinschliff", symbole())
e.modus_setzen("auto")
pruef("Automatisch behaelt Feinschliff", e.symbolsatz_jetzt() == "feinschliff", symbole())
e.modus_setzen("hell")
e.symbolsatz_setzen("pixel")
pruef("zurueck zu Pixel", symbole() == "WhiteSur", symbole())
e.symbolsatz_setzen("feinschliff")
e.symbole_da = lambda n: n.startswith("WhiteSur")
e.modus_setzen("dunkel")
pruef("Feinschliff nicht mehr installiert: Wechsel faellt auf Pixel zurueck", symbole() == "WhiteSur-dark", symbole())

# 4. Kalenderblatt: boskoop-kalender-heute tauscht das Blatt in beiden Themen (Pfade auf den Probeordner umgebogen)
q = os.path.join(T, "share")
os.makedirs(os.path.join(q, "pixel-symbole"))
os.symlink(os.path.abspath(SYM), os.path.join(q, "feinschliff"))
s = open(os.path.join(PIXEL, "boskoop-kalender-heute"), encoding="utf-8").read()
s = s.replace("/usr/share/boskoop/feinschliff-symbole/symbole", q + "/feinschliff").replace(
    "/usr/share/boskoop/pixel-symbole", os.path.abspath(PIXEL)).replace("/usr/share/icons", ICONS)
s = re.sub(r"/home/\*", T + "/keine", s)
kal = [os.path.join(ICONS, "boskoop-feinschliff-dark/symbole", n + ".svg") for n in namen["kalender"]]
heute = open(os.path.join(SYM, "kalender", "%d.svg" % time.localtime().tm_mday)).read()
pruef("Kalenderblatt vom Bautag im Thema", all(open(k).read() == heute for k in kal))
open(os.path.join(ICONS, "boskoop-feinschliff/symbole", namen["kalender"][0] + ".svg"), "w").write(LEER)   # "gestern"
subprocess.run(["sh", "-c", s], check=False)
pruef("boskoop-kalender-heute legt das heutige Blatt in beide Themen", all(open(k).read() == heute for k in kal))

subprocess.run(["rm", "-rf", T], check=False)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
