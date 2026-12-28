#!/usr/bin/python3 -I
"""Prueft boskoop-bildschirme ohne Bildschirm: Lesen von xrandr, Groessen, Anordnung, Synchronisieren, Profile, Deckel.
   python3 -I programme/bildschirme/pruefen-logik.py"""
import importlib.machinery
import os
import random
import sys
import tempfile

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ.update(HOME=T, XDG_RUNTIME_DIR=T, XDG_CONFIG_HOME=T)
b = importlib.machinery.SourceFileLoader("bildschirme", os.path.join(H, "boskoop-bildschirme")).load_module()
with open(os.path.join(H, "test/xrandr-macbookpro11-lg4k.txt"), encoding="utf-8") as datei:
    TEXT = datei.read()
FEHLER = 0


def pruef(was, gut, mehr=""):
    global FEHLER
    print(("  ok      " if gut else "  FEHLER  ") + was + ("" if gut else "  " + str(mehr)))
    FEHLER |= not gut


def frisch():
    return b.xrandr_lesen(TEXT)[0]


def lage(l):
    return {s.name: b.rechteck(s) for s in l}


def sauber(l):
    r = [b.rechteck(s) for s in l if s.aktiv]
    return (not any(b.ueberlappt(p, q) for i, p in enumerate(r) for q in r[i + 1:])
            and (len(r) < 2 or all(any(b.beruehrt(p, q) for q in r if q is not p) for p in r))
            and min(p[0] for p in r) == 0 and min(p[1] for p in r) == 0)


# --- lesen
l, grenze = b.xrandr_lesen(TEXT)
mac, lg = l
pruef("zwei angesteckte Bildschirme, der leere Anschluss fehlt", [s.name for s in l] == ["eDP-1", "HDMI-2"])
pruef("Kennung wie Xfce (Pruefsumme vom MintBook)", lg.pruefsumme == "1674981ba86b3f51766c679911ba6d278540a66d", lg.pruefsumme)
pruef("Name aus der Kennung", lg.titel == "LG HDR 4K", lg.titel)
pruef("Bildrate so genau wie Xfce", abs(mac.nativ.rate - 59.971589) < 1e-5 and abs(lg.modus.rate - 59.950550105) < 1e-6)
pruef("Spiegelung erkannt", b.ist_synchron(l))
pruef("Grenze des Schreibtischs", grenze == 8192)

# --- neuer Bildschirm: wie am Mac rechts daneben, 4K mit 30 Hz -> fluessige 1440p, sieht aus wie 1920 x 1080
b.erweitern(l, 2)
pruef("erweitert, LG rechts, sieht aus wie 1920 x 1080", lage(l) == {"eDP-1": (0, 0, 2560, 1600), "HDMI-2": (2560, 0, 3840, 2160)}
      and b.groesse_jetzt(lg, 2) == (1920, 1080) and lg.modus.b == 2560 and lg.modus.rate > 59, lage(l))
pruef("MacBook ist Hauptdisplay", mac.haupt and not lg.haupt)
pruef("Stufen LG", b.groessen(lg, 2) == [(1280, 720), (1600, 900), (1920, 1080), (2560, 1440), (3008, 1692)], b.groessen(lg, 2))
pruef("Stufen MacBook wie macOS", b.groessen(mac, 2) == [(1024, 640), (1280, 800), (1440, 900), (1680, 1050)], b.groessen(mac, 2))

# --- Groesse aendern: Nachbar rueckt mit
b.neue_groesse(l, mac, 1440, 2)
pruef("MacBook mehr Platz: LG rueckt nach", lage(l)["eDP-1"] == (0, 0, 2880, 1800) and lg.x == 2880 and sauber(l), lage(l))
b.neue_groesse(l, mac, 1024, 2)
pruef("MacBook groesserer Text: keine Luecke", lg.x == 2048 and sauber(l), lage(l))

# --- Hochkant
l = b.erweitern(frisch(), 2)
alt = b.rechteck(l[1])
l[1].drehung = 90
l[1].platz()
b.nachruecken(l, l[1], alt)
pruef("hochkant: Breite und Hoehe getauscht", b.rechteck(l[1])[2:] == (2160, 3840) and sauber(l), lage(l))

# --- synchron und zurueck
l = b.synchron(frisch())
pruef("synchron: gleiche Flaeche, nicht verzerrt", b.ist_synchron(l) and all((s.b, s.h) == (2560, 1440) for s in l)
      and all(abs(s.modus.b * s.skala / (s.modus.h * s.skala) - 16 / 9) < 0.01 for s in l), lage(l))

# --- anordnen: egal wohin man ablegt, nie Luecke oder Ueberlappung
z = random.Random(7)
schlecht = 0
for _ in range(3000):
    n = z.choice((2, 2, 3, 4))
    l = []
    for i in range(n):
        s = b.Schirm("X%d" % i)
        s.modus = b.Modus(z.choice((1280, 1920, 2560, 1440)), z.choice((800, 1080, 1440, 900)), 60.0)
        s.skala = z.choice((1, 1.5, 0.75, 1.3125))
        s.platz()
        s.x, s.y, s.haupt = z.randint(-5000, 5000), z.randint(-5000, 5000), i == 0
        l.append(s)
    b.ordnen(l, z.choice(l))
    schlecht += not sauber(l)
pruef("3000 zufaellige Anordnungen lueckenlos und ohne Ueberlappung", schlecht == 0, schlecht)
r = b.einrasten((-3700, 30, 3840, 2160), [(0, 0, 2560, 1600)], fang=60)
pruef("links abgelegt, Oberkante rastet ein", r == (-3840, 0, 3840, 2160), r)

# --- Profile
kanal = {"/ActiveProfile": "Default", "/aa": "Fernseher", "/aa/eDP-1": "Laptop", "/aa/eDP-1/EDID": mac.pruefsumme,
         "/aa/HDMI-2": "TV", "/aa/HDMI-2/EDID": "fd10", "/Default/eDP-1": "Laptop", "/Default/HDMI-2": "LG",
         "/Default/eDP-1/EDID": mac.pruefsumme, "/Default/HDMI-2/EDID": lg.pruefsumme, "/Notify": "3"}
pruef("Default zaehlt nicht als gemerkt, Fernseher ist ein anderer", b.passende(kanal, frisch()) == [])

geschrieben = {}


def xset(k, eig, typ, wert):
    geschrieben[(k, eig)] = wert
    return True


b.xset = xset
b.xsetzen = lambda k, liste: all([xset(k, *e) for e in liste])   # nie ins echte xfconf
b.merken(b.erweitern(frisch(), 2), kanal)
neu = {e: (("true" if w else "false") if isinstance(w, bool) else str(w)) for (k, e), w in geschrieben.items() if k == "displays"}
kennung = neu["/Schemes/Apply"]
pruef("Profil angelegt und angewendet", neu["/" + kennung] == "MacBook + LG HDR 4K" and neu["/%s/HDMI-2/Position/X" % kennung] == "2560")
pruef("Xfce findet genau dieses Profil wieder", b.passende({**kanal, **neu}, frisch()) == [kennung])
l = frisch()
pruef("Profil zuruecklesen", b.aus_profil({**kanal, **neu}, kennung, l) and lage(l)["HDMI-2"] == (2560, 0, 3840, 2160), lage(l))

# --- nach dem Umstecken und Deckel
AUFRUFE = []


def probe(kanal, zu=False, netz=True, extern=True, lid="1", grund="", notify="3"):
    AUFRUFE.clear()
    geschrieben.clear()
    s = frisch() if extern else frisch()[:1]
    werte = {b.DECKEL_AC: lid, "/Notify": notify, "/Gdk/WindowScalingFactor": "2"}
    b.schirme_lesen = lambda: (s, 8192)
    b.kanal_lesen = lambda: dict(kanal)
    b.xget = lambda k, e: str(geschrieben.get((k, e), werte.get(e, "")))
    b.deckel_zu, b.am_netz = lambda: zu, lambda: netz
    b.ok = lambda *c: AUFRUFE.append(c) or True
    b.stand(grund)
    return geschrieben.get(("displays", "/Schemes/Apply")), geschrieben.get(("xfce4-power-manager", b.DECKEL_AC)), bool(AUFRUFE)


voll = {**kanal, **neu}
x = probe(kanal)
pruef("neuer Bildschirm: eingerichtet, Deckel darf zu", x == (kennung, 3, False), x)
pruef("bekannter Bildschirm: Xfce hat es schon gemacht", probe(voll, lid="3")[0] is None)
x = probe(voll, lid="3", grund="aufgeklappt")
pruef("Deckel wieder offen: Anordnung kommt zurueck", x[0] == kennung, (x, kennung))
pruef("Deckel zu am Netzteil: laeuft weiter", probe(voll, lid="3", zu=True) == (None, None, False))
pruef("Deckel zu, Netzteil abgezogen: schlaeft", probe(voll, lid="3", zu=True, netz=False)[2])
probe(voll, lid="3")
pruef("Deckel zu, Bildschirm abgezogen: schlaeft, eigene Wahl zurueck",
      probe(voll, lid="3", zu=True, extern=False, grund="abgesteckt") == (None, 1, True))
pruef("ohne Bildschirm nichts zu tun", probe(voll, extern=False) == (None, None, False))
pruef("nur sperren gewaehlt: bleibt so, schlaeft nicht", (probe(voll, lid="3") == (None, None, False))
      and probe(voll, lid="3", zu=True, extern=False, grund="abgesteckt") == (None, None, False))
pruef("Anstecken: nichts tun gewaehlt -> bleibt", probe(kanal, notify="0")[0] is None)
probe(kanal, extern=False)

# --- Anmeldeschirm: Anordnung merken und vor der Anmeldung herstellen
a = importlib.machinery.SourceFileLoader("anmelde", os.path.join(H, "boskoop-anmelde-bildschirme.py")).load_module()
a.ABLAGE = os.path.join(T, "anmelde", "b.json")
a.PROTOKOLL = os.path.join(T, "b.log")
befehle = []
a.subprocess = type("S", (), {"run": staticmethod(lambda c, **k: befehle.append(c)), "DEVNULL": None})
l = b.erweitern(frisch(), 2)
a.anwenden(b, frisch(), b.GROESSE_MAX)
pruef("Anmeldeschirm: unbekannte Bildschirme werden erweitert",
      len(befehle) == 1 and befehle[0].count("--output") == len(l) and befehle[0].count("--primary") == 1, befehle)
l[-1].y += 100
a.merken(l)
a.anwenden(b, l, b.GROESSE_MAX)
pruef("Anmeldeschirm: steht es schon so, wird nichts umgestellt", len(befehle) == 1, befehle)
a.anwenden(b, b.synchron(frisch()), b.GROESSE_MAX)
pruef("Anmeldeschirm: gemerkte Anordnung kommt", "%dx%d" % (l[-1].x, l[-1].y) in befehle[-1], befehle[-1])
anders = b.synchron(frisch())
anders[-1].edid = b""
a.anwenden(b, anders, b.GROESSE_MAX)
pruef("Anmeldeschirm: Bildschirm weist sich noch nicht aus -> trotzdem gemerkte Anordnung",
      a.gemerkt(anders)[1] == "gleiche Anschluesse" and "%dx%d" % (l[-1].x, l[-1].y) in befehle[-1], befehle[-1])
anders[-1].modi = anders[-1].modi[:0]
pruef("Anmeldeschirm: ein Bildschirm kann die gemerkte Groesse nicht -> nicht nehmen", a.gemerkt(anders)[0] is None)
# kurz nach dem Einschalten: eingebauter ohne Kennung, der externe fehlt -> noch einmal richtig nachsehen
class Frueh:
    aufrufe = []
    schirme_lesen = staticmethod(lambda: ([k for k in b.synchron(frisch())[:1] if not setattr(k, "edid", b"")], b.GROESSE_MAX))
    run = staticmethod(lambda *c: Frueh.aufrufe.append(c) or "")
    xrandr_lesen = staticmethod(lambda t: (b.synchron(frisch()), b.GROESSE_MAX))
    DREHUNGEN = b.DREHUNGEN
modul, a.modul, sys.argv = a.modul, lambda: Frueh, ["x", "anwenden"]
a.main()
a.modul = modul
pruef("Anmeldeschirm: Bildschirme noch nicht erkannt -> nachsehen, dann gemerkte Anordnung",
      Frueh.aufrufe == [("xrandr", "--verbose")] and "%dx%d" % (l[-1].x, l[-1].y) in befehle[-1], (Frueh.aufrufe, befehle[-1]))
vorher = a.lesen()
l[-1].modus = None
a.merken(l)
pruef("Anmeldeschirm: dunkler Bildschirm wird nicht gemerkt", a.lesen() == vorher)
befehle.clear()
a.anwenden(b, frisch()[:1], b.GROESSE_MAX)
pruef("Anmeldeschirm: ein Bildschirm bleibt, wie er ist", not befehle, befehle)
with open(a.PROTOKOLL, encoding="utf-8") as f:
    t = f.read()
pruef("Anmeldeschirm: Protokoll nennt Grund und Groessen", "nichts Passendes" in t and " kann: " in t, t)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
