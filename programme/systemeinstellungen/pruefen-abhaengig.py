#!/usr/bin/python3 -I
"""Prueft Schalter, die ein anderer aufhebt (wie am Mac): solange „Bewegung reduzieren“ an ist, zeigen das Hüpfen
   im Dock und der Genie-Effekt „aus“, sind gesperrt und sagen warum; die eigene Wahl bleibt gespeichert.
   Dasselbe auf der Seite Leistung (Animationen -> Hüpfen) und auf dem Schreibtisch (Objekte -> Klick).
   Ohne root, eigenes Xvfb im eigenen Netz-Namensraum:  python3 -I programme/systemeinstellungen/pruefen-abhaengig.py"""
import importlib.machinery
import os
import shutil
import subprocess
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
if not os.environ.get("ABHAENGIG_IM_NAMENSRAUM"):
    if not (shutil.which("Xvfb") and shutil.which("unshare")):
        print("Braucht Xvfb und unshare.")
        sys.exit(2)
    os.environ["ABHAENGIG_IM_NAMENSRAUM"] = "1"
    os.execvp("unshare", ["unshare", "-rn", sys.executable, "-I", os.path.abspath(__file__)])

T = tempfile.mkdtemp()
x = subprocess.Popen(["Xvfb", ":85", "-screen", "0", "800x600x24", "-nolisten", "tcp", "-noreset"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.environ.update(DISPLAY=":85", HOME=T, XDG_RUNTIME_DIR=T, NO_AT_BRIDGE="1")
time.sleep(1)
sys.argv = ["boskoop-einstellungen"]
e = importlib.machinery.SourceFileLoader("einstellungen", os.path.join(H, "boskoop-einstellungen")).load_module()
from gi.repository import Gtk  # noqa: E402

FEHLER = 0


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


# Zustand des Kontos, ohne xfconf, Plank und boskoop-hilfen
Z = {"bewegung": "0", "animationen": True, "huepfen": 0.625, "icons": 2}
gesetzt = []


def hilfen_werte():
    return {"bewegung": Z["bewegung"], "transparenz": "0"}


def hilfe_setzen(k, v, warten=True):
    if k == "bewegung":
        Z["bewegung"] = "1" if v else "0"
        Z["animationen"] = not v
    gesetzt.append((k, v))


def xbool(kanal, eig, vorgabe=False):
    if eig == "/Gtk/EnableAnimations":
        return Z["animationen"]
    return vorgabe


def xint(kanal, eig, vorgabe=0):
    return Z["icons"] if eig == "/desktop-icons/style" else vorgabe


def xset(kanal, eig, typ, wert):
    if eig == "/desktop-icons/style":
        Z["icons"] = int(wert)
    gesetzt.append((eig, wert))


def thema_setzen(werte):
    if "LaunchBounceHeight" in werte:
        Z["huepfen"] = float(werte["LaunchBounceHeight"])
    gesetzt.append(("huepfen", werte))


e.hilfen_werte = hilfen_werte
e.hilfe_setzen = hilfe_setzen
e.hilfen_da = lambda: True
e.xbool = xbool
e.xint = xint
e.xset = xset
e.xget = lambda kanal, eig, vorgabe=None: vorgabe
e.plank_thema_lesen = lambda k, v: Z["huepfen"] if k == "LaunchBounceHeight" else v
e.plank_thema_setzen = thema_setzen
e.gget = lambda schema, k, pfad=None: {"icon-size": "48", "zoom-enabled": "true", "position": "'bottom'",
                                       "hide-mode": "'none'", "zoom-percent": "150"}.get(k, "")
_have = e.have
e.have = lambda n: n in ("plank", "boskoop-hilfen", "xfwm4") or (n not in ("xdg-settings",) and _have(n))
e.genie_da = lambda: True
e.ins_symbol_da = lambda: False
e.dock_ordnung_da = lambda: False
e.programm_kann = lambda name, merkmal: merkmal in (b"kein-schreibtisch-klick", b"ablegen-ohne-genie")
e.ecken_lesen = lambda: {k: "nichts" for k in e.ECKEN}
e.autostart_da = lambda d: False
e.speicher_lage = lambda: ({"MemTotal": 4000000, "MemAvailable": 2000000}, None)
e.prozesse_pss = lambda *a, **k: {}
os.makedirs(os.path.join(T, ".config/boskoop"), exist_ok=True)


class Fenster:
    def __init__(self):
        self.wege = []

    def zeige(self, bid, **_k):
        self.wege.append(bid)


def alle_zeilen(w):
    erg = []

    def geh(k):
        if isinstance(k, Gtk.ListBoxRow):
            erg.append(k)
        if isinstance(k, Gtk.Container):
            for c in k.get_children():
                geh(c)
    geh(w)
    return erg


def zeile(seite, titel):
    for r in alle_zeilen(seite):
        if getattr(r, "titel", None) is not None and r.titel.get_text() == titel:
            return r
    return None


def wert(r):
    return r.schalter.get_active() if hasattr(r, "schalter") else r.auswahl.get_active_id()


def grund_sichtbar(r):
    return hasattr(r, "grund") and r.grund.get_visible() and bool(r.grund.get_text())


# 1. Dock: Bewegung reduzieren an -> Hüpfen und Ablegen gesperrt, zeigen was gilt, führen zu den Bedienungshilfen
for reduziert, nur_gtk in ((True, False), (True, True), (False, False)):
    Z.update(bewegung="1" if reduziert and not nur_gtk else "0", animationen=not reduziert, huepfen=0.625)
    gesetzt.clear()
    f = Fenster()
    s = e.bereich_dock(f)
    s.show_all()
    h = zeile(s, "Öffnen von Programmen animieren")
    a = zeile(s, "Effekt beim Ablegen")
    art = "nur Sparmodus alt (GTK-Animationen aus)" if nur_gtk else ("an" if reduziert else "aus")
    if reduziert:
        pruef("Dock, Bewegung reduzieren %s: Hüpfen zeigt aus, gesperrt, sagt warum" % art,
              h and not wert(h) and not h.schalter.get_sensitive() and grund_sichtbar(h))
        pruef("Dock, Bewegung reduzieren %s: Ablegen zeigt Linear, gesperrt, sagt warum" % art,
              a and wert(a) == "linear" and not a.auswahl.get_sensitive() and grund_sichtbar(a))
        h.bei_klick()
        pruef("Dock: Klick auf die gesperrte Zeile führt zu Bedienungshilfen › Anzeige",
              f.wege == ["bedienungshilfen/anzeige"])
        pruef("Dock: dabei wurde nichts gespeichert (eigene Wahl bleibt)", gesetzt == [] and Z["huepfen"] > 0)
    else:
        pruef("Dock, Bewegung reduzieren aus: Hüpfen zeigt die eigene Wahl und ist frei",
              h and wert(h) and h.schalter.get_sensitive() and not grund_sichtbar(h))
        pruef("Dock, Bewegung reduzieren aus: Ablegen zeigt Genie und ist frei",
              a and wert(a) == "genie" and a.auswahl.get_sensitive())
        a.auswahl.set_active_id("linear")
        pruef("Dock: Linear legt nur ablegen-ohne-genie an, nicht kein-genie (Fenster blenden weiter weich)",
              os.path.exists(os.path.join(T, ".config/boskoop/ablegen-ohne-genie"))
              and not os.path.exists(os.path.join(T, ".config/boskoop/kein-genie")))
        a.auswahl.set_active_id("genie")
    s.destroy()

# 2. Bedienungshilfen: auch nur abgeschaltete GTK-Animationen zeigen "Bewegung reduzieren" an
Z.update(bewegung="0", animationen=False)
s = e.bereich_hilfen_anzeige(Fenster())
r = zeile(s, "Bewegung reduzieren")
pruef("Bedienungshilfen: GTK-Animationen aus -> „Bewegung reduzieren“ zeigt an", r and wert(r))
gesetzt.clear()
r.schalter.set_active(False)
pruef("Bedienungshilfen: Ausschalten schaltet die Animationen wirklich ein",
      ("bewegung", False) in gesetzt and Z["animationen"])
s.destroy()

# 3. Schreibtisch: ohne Objekte kein Klick aufs Hintergrundbild, live beim Umschalten
Z.update(bewegung="0", animationen=True, icons=2)
s = e.bereich_dock(Fenster())
s.show_all()
o = zeile(s, "Objekte auf dem Schreibtisch einblenden")
k = zeile(s, "Zum Anzeigen des Schreibtischs auf Hintergrundbild klicken")
pruef("Schreibtisch: mit Objekten ist der Klick frei", k and k.auswahl.get_sensitive() and wert(k) == "immer")
o.schalter.set_active(False)
pruef("Schreibtisch: Objekte aus -> Klick zeigt Nie, gesperrt, sagt warum",
      wert(k) == "nie" and not k.auswahl.get_sensitive() and grund_sichtbar(k)
      and not os.path.exists(e.SCHREIBTISCH_KLICK_AUS))
o.schalter.set_active(True)
pruef("Schreibtisch: Objekte wieder an -> Klick zeigt wieder Immer und ist frei",
      wert(k) == "immer" and k.auswahl.get_sensitive() and not grund_sichtbar(k))
s.destroy()

# 4. Leistung: Animationen aus sperrt das Hüpfen; „Alles sparen“ und „Wie vorher“ behalten die eigene Wahl
Z.update(bewegung="1", animationen=False, huepfen=0.625)
s = e.bereich_leistung(Fenster())
s.show_all()
an_ = zeile(s, "Animationen")
h = zeile(s, "Hüpfendes Symbol beim Öffnen")
pruef("Leistung: Animationen zeigt aus", an_ and not wert(an_))
pruef("Leistung: Hüpfen zeigt aus, gesperrt, sagt warum",
      h and not wert(h) and not h.schalter.get_sensitive() and grund_sichtbar(h))
an_.schalter.set_active(True)
pruef("Leistung: Animationen an -> Hüpfen frei und zeigt die eigene Wahl (an)",
      wert(h) and h.schalter.get_sensitive() and not grund_sichtbar(h) and Z["bewegung"] == "0")
an_.schalter.set_active(False)
pruef("Leistung: Animationen wieder aus -> Hüpfen wieder gesperrt", not wert(h) and not h.schalter.get_sensitive())
vorher = os.path.join(T, ".config/boskoop/leistung-vorher.json")
if os.path.exists(vorher):
    os.remove(vorher)
spar = zurueck = None
for b in [w for w in s.get_children() if isinstance(w, Gtk.Box)]:
    for k_ in b.get_children():
        if isinstance(k_, Gtk.Button) and k_.get_label() == "Alles sparen":
            spar = k_
        if isinstance(k_, Gtk.Button) and k_.get_label() == "Wie vorher":
            zurueck = k_
spar.clicked()
import json  # noqa: E402
gemerkt = json.load(open(vorher)) if os.path.exists(vorher) else {}
pruef("Leistung: „Alles sparen“ merkt das Hüpfen als an (eigene Wahl), obwohl es gesperrt aus zeigt",
      gemerkt.get("huepfen") is True)
pruef("Leistung: „Alles sparen“ schaltet das gesperrte Hüpfen trotzdem ab", Z["huepfen"] == 0)
zurueck.clicked()
pruef("Leistung: „Wie vorher“ stellt das Hüpfen wieder an", Z["huepfen"] > 0)
s.destroy()

x.terminate()
shutil.rmtree(T, ignore_errors=True)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
