#!/usr/bin/python3
"""Prueft die Ansichten des Obstkorbs (Kategorie, Buchstabe, Datum, Nutzung, gespeicherte Wahl), ohne Fenster:
   python3 programme/obstkorb/pruefen-ansicht.py"""
import gzip
import os
import sys
import tempfile
import time
import types

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import obstkorb_ansicht as a  # noqa: E402

FEHLER = 0


def pruef(text, ist, soll):
    global FEHLER
    print("  %s  %s%s" % ("ok    " if ist == soll else "FEHLER", text, "" if ist == soll else ": %r statt %r" % (ist, soll)))
    FEHLER |= ist != soll


for kat, soll in (("GNOME;GTK;Network;WebBrowser", "internet"), ("Network;Email", "kommunikation"),
                  ("GTK;FileTransfer;Utility", "internet"), ("Office;FlowChart;Graphics;2DGraphics", "buero"),
                  ("Graphics;Viewer;Office", "kreativ"), ("AudioVideo;Video;Graphics;Photography", "kreativ"),
                  ("AudioVideo;Audio;Mixer;Settings", "system"), ("Game;Emulator", "spiele"),
                  ("Accessibility;AudioVideo", "werkzeuge"), ("GNOME;Utility", "werkzeuge"), ("", "sonstiges"),
                  ("X-Eigenes", "sonstiges"), ("Office;Dictionary", "lernen"), ("Development;IDE", "entwicklung")):
    pruef("Kategorie " + (kat or "(keine)"), a.kategorie([x for x in kat.split(";") if x]), soll)
for name, soll in (("Übersicht", "U"), ("éclair", "E"), ("7-Zip", "#"), ("  Musik", "M"), ("", "#"), ("Ωmega", "Ω")):
    pruef("Buchstabe %r" % name, a.buchstabe(name), soll)


def zeit(*t):
    return time.mktime(t + (0,) * (6 - len(t)) + (0, 0, -1))


jetzt = zeit(2027, 1, 2, 0, 30)
for z, soll in (((2027, 1, 2, 0, 5), "heute"), ((2027, 1, 1, 23, 50), "gestern"), ((2026, 12, 27, 1), "woche"),
                ((2026, 12, 26, 23), "monat"), ((2026, 12, 4, 12), "monat"), ((2026, 12, 3, 12), "frueher"),
                ((2027, 1, 3), "heute")):
    pruef("Zeitraum %s" % (z,), a.zeitraum(zeit(*z), jetzt), soll)
os.environ["TZ"] = "Europe/Vienna"
time.tzset()
pruef("Zeitumstellung: gestern bleibt gestern", a.zeitraum(zeit(2026, 3, 28, 23, 30), zeit(2026, 3, 29, 23)), "gestern")

with tempfile.TemporaryDirectory() as t:
    datei = os.path.join(t, "neu", "zeiten.json")
    z = a.Zeiten(datei)
    p = [types.SimpleNamespace(id=i) for i in "abcd"]
    z._dazu = {"a": 0, "b": zeit(2027, 1, 1, 12), "c": zeit(2026, 12, 20), "d": zeit(2027, 1, 1, 15)}

    def ids(g):
        return [(s, "".join(x.id for x in l)) for s, l in g]
    pruef("Datum: neueste zuerst, gleicher Tag nach Namen", ids(a.nach_datum(p, z, jetzt=jetzt)),
          [("gestern", "bd"), ("monat", "c"), ("anfang", "a")])
    pruef("Datum: aelteste zuerst", ids(a.nach_datum(p, z, True, jetzt)),
          [("anfang", "a"), ("monat", "c"), ("gestern", "bd")])
    pruef("Nutzung: noch nichts", ids(a.nach_nutzung(p, z)), [("nie", "abcd")])
    z.geoeffnet("c", jetzt - 90000)
    z.geoeffnet("c", jetzt - 86000)
    z.geoeffnet("b", jetzt - 60)
    pruef("doppelte Meldung zaehlt einmal", z.geoeffnet("b", jetzt - 59), False)
    pruef("Nutzung: zuletzt", ids(a.nach_nutzung(p, z, jetzt=jetzt)), [("heute", "b"), ("gestern", "c"), ("nie", "ad")])
    pruef("Nutzung: haeufig", ids(a.nach_nutzung(p, z, True)), [("haeufig", "cb"), ("nie", "ad")])
    pruef("Zeiten gemerkt", a.Zeiten(datei).anzahl("c"), 2)
    z.vergessen("c")
    pruef("geloescht: vergessen", (a.Zeiten(datei).anzahl("c"), "c" in a.Zeiten(datei)._dazu), (0, False))

    wahl = os.path.join(t, "ansicht.json")
    w = a.Wahl(wahl)
    pruef("von Haus aus wie bisher", (w.art, w.groesse, w.fein), ("eigen", "mittel", "ordner"))
    w.setzen(art="name")
    w.setzen(fein="ab")
    w.setzen(art="datum", groesse="gross")
    w = a.Wahl(wahl)
    pruef("Wahl gemerkt", (w.art, w.groesse, w.fein, w._fein["name"]), ("datum", "gross", "neu", "ab"))
    for kaputt in ("", "[]", '{"art": 7, "groesse": null, "fein": {"name": ["x"]}}', '{"fein": 3}'):
        with open(wahl, "w") as f:
            f.write(kaputt)
        w = a.Wahl(wahl)
        pruef("kaputte Datei %r" % kaputt, (w.art, w.groesse, w._fein["name"]), ("eigen", "mittel", "auf"))

    info = os.path.join(t, "info")
    os.makedirs(info)
    for paket in ("alt", "neu:amd64", "weg"):
        with open(os.path.join(info, paket + ".list"), "w") as f:
            f.write("/usr/share/applications\n/usr/share/applications/%s.desktop\n" % paket.split(":")[0])
    with gzip.open(os.path.join(t, "dpkg.log.2.gz"), "wt") as f:
        f.write("2026-03-01 10:00:00 install alt:amd64 <none> 1\n")
    with open(os.path.join(t, "dpkg.log"), "w") as f:
        f.write("2026-12-30 10:00:00 upgrade alt:amd64 1 2\n2026-12-31 09:00:00 install neu:amd64 <none> 1\n")
    pruef("Pakete: Tag der Installation, nicht der Aktualisierung",
          a.paket_zeiten(["/home/x/alt.desktop", "/usr/share/applications/neu.desktop", "/x/weg.desktop"],
                         os.path.join(t, "dpkg.log*"), info),
          {"alt.desktop": int(zeit(2026, 3, 1, 10)), "neu.desktop": int(zeit(2026, 12, 31, 9)), "weg.desktop": 0})
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
