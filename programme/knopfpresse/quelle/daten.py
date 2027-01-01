#!/usr/bin/env python3
"""Schreibt ../web/daten.js: der boskoop-Satz (aus programme/pixel-symbole/quelle/satz.py) als Rezepte für die
Knopfpresse, dazu die gemessene Kontur von Heidi Trimmels Apfel und das entzerrte Foto ihres Buttons.
  python3 daten.py             neu schreiben (nach jeder Änderung am Satz oder an einer namen.txt)
  python3 daten.py --pruefen   nur vergleichen"""
import base64
import json
import os
import sys

sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(H, "..", "..", "pixel-symbole")
sys.path.insert(0, os.path.join(P, "quelle"))
import heidi  # noqa: E402

rezepte = {}


# satz.py baut fertige SVG; hier stehen dieselben drei Werkzeuge, sie schreiben aber Rezepte
def apfel(ox, oy, farbe=heidi.CREME, k=heidi.M / 5):
    return [dict(t="apfel", x=ox, y=oy, k=k, farbe=farbe)]


def figur(name, bild, farben, ox, oy):
    return [dict(t="bild", saat=name, bild=bild, farben=farben, ox=ox, oy=oy)]


def symbol(name, kachel, bild, farben, rechts=None, band=None, dx=0, dy=0, davor=None, dahinter=None):
    k = dict(form="rund" if kachel else "keine", farbe=kachel or "#ffffff")
    if rechts:
        k.update(teilung="halb", farbe2=rechts)
    if band:
        k.update(teilung="band", farbe2=band[0], band=band[1])
    r = dict(name=name, bild=bild, farben=farben, kachel=k)
    if dx or dy:
        r.update(dx=dx, dy=dy)
    x = [dict(e, hinten=1) for e in dahinter or []] + list(davor or [])
    if x:
        r["extra"] = x
    rezepte[name] = r
    return r


heidi.apfel, heidi.figur, heidi.symbol = apfel, figur, symbol
import satz  # noqa: E402

TITEL = dict(
    finder="Spürnase", suche="Lupe", programme="Obstkorb", teilen="Brieftaube", browser="Browser", mail="Mail",
    kontakte="Kontakte", fotos="Fotos", appladen="App-Laden", terminal="Terminal", vorschau="Schaukasten",
    rechner="Rechner", notizen="Notizen", zettel="Zettelkasten", flaschenpost="Flaschenpost", passwoerter="Passwörter", musik="Musik",
    videos="Videos", aktivitaet="Aktivität", zeitmaschine="Einmachglas", bildschirmfoto="Bildschirmfoto",
    fotobox="Knipskiste", kino="Sofakino", sammelalbum="Sammelalbum", knopfpresse="Knopfpresse", text="Text",
    pfluecker="Pflücker", erinnerungen="Erinnerungen", aktualisierung="Updates", festplatten="Laufwerke",
    archiv="Archiv", wolke="Wolke", missioncontrol="Vogelperspektive", drucker="Drucker", schreiben="Schreiben",
    tabellen="Tabellen", praesentation="Präsentation", einstellungen="Einstellungen", computer="Computer",
    streuobstwiese="Streuobstwiese", fensterbrett="Fensterbrett", zuletzt="Zuletzt benutzt",
    papierkorb="Papierkorb leer", ordner="Ordner", abmelden="Abmelden", neustart="Neustart", ausschalten="Ausschalten",
    ruhezustand="Ruhezustand", benutzer="Benutzer wechseln")
TITEL.update({
    "papierkorb-voll": "Papierkorb voll", "brieftaube-iphone": "iPhone teilen", "iphone-fotos": "iPhone-Fotos",
    "ordner-oeffentlich": "Ordner Öffentlich", "ordner-start": "Benutzerordner"})


def nur_feinschliff():
    """Motive, die es nur im Feinschliff gibt: {Motiv: [Symbolnamen und Einträge der Programme]}"""
    liste = {}
    with open(os.path.join(P, "..", "feinschliff-symbole", "namen.txt"), encoding="utf-8") as f:
        for z in f:
            z = z.split("#")[0].replace(":", " ").split()
            if z:
                liste[z[0]] = z[1:]
    return liste


def bauen():
    namen = {}
    with open(os.path.join(P, "namen.txt"), encoding="utf-8") as f:
        for z in f:
            z = z.split("#")[0].split()
            if z:
                namen[z[0].lstrip("@")] = z[1:]
    alle = [r for n, r in rezepte.items() if not n.startswith("kalender")]
    for r in alle:
        n = r["name"]
        r["titel"] = TITEL.get(n) or "Ordner " + n[7:].capitalize()
        r["symbole"] = namen.get(n, ["boskoop-" + n])
        r["hand"] = heidi.HAND
    alle.append(dict(satz.kalender_voll(16), titel="Kalender", datei="kalender", symbole=namen["kalender"],
                     hand=heidi.HAND))
    with open(os.path.join(H, "kontur.json"), encoding="utf-8") as f:
        kontur = f.read().strip()
    with open(os.path.join(H, "originalbutton.webp"), "rb") as f:
        foto = base64.b64encode(f.read()).decode()
    ziffern = {k: v for k, v in satz.ZIF.items() if k.isdigit()}
    js = lambda w: json.dumps(w, ensure_ascii=False, separators=(",", ":"))  # noqa: E731
    return ("// Erzeugt von quelle/daten.py, nicht von Hand ändern. Der boskoop-Satz (programme/pixel-symbole), die\n"
            "// gemessene Kontur von Heidi Trimmels Apfel und das entzerrte Foto ihres Buttons.\n"
            "const BIBLIOTHEK = " + js(alle) + ";\n// Programme, für die es nur im Feinschliff ein Motiv gibt (feinschliff-symbole/namen.txt)\nconst NURFEIN = "
            + js(nur_feinschliff()) + ";\nconst KONTUR = " + kontur + ";\nKern.setzKontur(KONTUR);\n"
            'const FOTO = "data:image/webp;base64,' + foto + '";\n'
            "// Ziffern der Kalenderblätter, daraus werden im Programm alle 31 Blätter\n"
            "const ZIFFERN = " + js(ziffern) + ";\n", len(alle))


if __name__ == "__main__":
    ziel = os.path.join(H, "..", "web", "daten.js")
    text, n = bauen()
    if sys.argv[1:] == ["--pruefen"]:
        with open(ziel, encoding="utf-8") as f:
            sys.exit(0 if f.read() == text else "web/daten.js ist veraltet: python3 quelle/daten.py")
    with open(ziel, "w", encoding="utf-8") as f:
        f.write(text)
    print(n, "Icons in web/daten.js")
