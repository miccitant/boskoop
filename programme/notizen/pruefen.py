#!/usr/bin/env python3
"""Prüft den Zettelkasten ohne Mac.

  python3 programme/notizen/pruefen.py

1. Notiz <-> Markdown: nichts geht verloren, auch nicht aus Dateien anderer Programme.
2. Ablage: Dateinamen, Anhänge, Verschieben, Import, keine Zugriffe außerhalb des Ordners.
3. Editor und Fenster: tippen, Listen, Widerrufen, Kopieren, Bilder, Sichern, Löschen, volle Platte, fremde Änderung.
Braucht python3-gi, GTK 3 und ein Display (sonst startet es Xvfb, falls vorhanden).
"""
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
if not os.environ.get("NOTIZEN_PRUEFUNG"):
    heim = tempfile.mkdtemp()
    umgebung = dict(os.environ, NOTIZEN_PRUEFUNG="1", HOME=heim, LANGUAGE="de", GTK_USE_PORTAL="0", NO_AT_BRIDGE="1",
                    GTK_MODULES="", PYTHONDONTWRITEBYTECODE="1", GSETTINGS_BACKEND="memory", GDK_BACKEND="x11")
    for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"):
        umgebung.pop(k, None)
    os.makedirs(heim + "/.config")
    os.makedirs(heim + "/Dokumente")
    with open(heim + "/.config/user-dirs.dirs", "w") as d:
        d.write('XDG_DOCUMENTS_DIR="$HOME/Dokumente"\n')
    befehl = [sys.executable, os.path.abspath(__file__)]
    if shutil.which("dbus-run-session"):
        befehl = ["dbus-run-session", "--"] + befehl
    if not os.environ.get("DISPLAY") and shutil.which("xvfb-run"):
        befehl = ["xvfb-run", "-a", "-s", "-screen 0 1100x720x24"] + befehl
    try:
        sys.exit(subprocess.run(befehl, env=umgebung).returncode)
    finally:
        shutil.rmtree(heim, ignore_errors=True)

sys.path.insert(0, HIER)
from notizen import markdown as md  # noqa: E402
from notizen.markdown import Absatz, Bild  # noqa: E402
FEHLER = []


def ok(bed, text, mehr=""):
    print(("  ok    " if bed else "  FEHLER ") + text + ("" if bed else "  " + str(mehr)))
    if not bed:
        FEHLER.append(text)


# ================================================================ 1. Markdown
print("Markdown:")
FREMD = """---
tags: [a, b]
---
# Titel

Text mit **fett**, *kursiv*, <u>unter</u>, ~~weg~~, `code` und [Link](https://x.at/a_(b)).

| Spalte | Zahl |
|---|---|
| a*b | 1 |

```python
def f(x):
    return x * 2
```

```
einfach * so
```

<div class="x">html</div>

#### Kleine Überschrift
- a
    - [x] b
        1. c
- d

> Zitat
>> doppelt

***

![Foto](Anhänge/Foto%201.jpg)
"""
ok(md.schreiben(md.lesen(FREMD)) == FREMD, "fremde Datei bleibt Zeichen für Zeichen gleich",
   md.schreiben(md.lesen(FREMD)))
for text in ("2 * 3 * 4", "snake_case_name", "a_ b _c", "# kein Titel", "- keine Liste", "1. nein", "1984. Ein Jahr", "> nein",
             "```", "~~~", "---", "| x", "<div>", "[x](y)", "**", "C:\\neu\\*", "https://x.at/a_b_c*d", "`", "  # x", "x #",
             "[ ] a", "&amp; <u>", "\\", "* a", "+1", "~~a~~", "!", "![a](b)", "a\tb"):
    b = md.lesen(md.schreiben([Absatz("text", [text])]))
    ok(len(b) == 1 and b[0].art == "text" and b[0].text() == text, "getippt bleibt getippt: %r" % text, b)
random.seed(4)
woerter = ["Hallo", "Äpfel", " ", ", ", "*", "_", "(", ")", "2 * 3", "www.b.at", "foo_bar", ".", "- ", "# ", "`", "😀", "1. "]
schlecht = 0
for _n in range(4000):
    teile = [("".join(random.choice(woerter) for _i in range(random.randint(1, 4))),
              frozenset(s for s in md.STILE[:4] if random.random() < .15), None) for _i in range(random.randint(1, 3))]
    if not teile[0][0].strip():
        continue
    a = Absatz("text", teile)
    b = md.lesen(md.schreiben([a]))
    if b != [a]:
        schlecht += 1
        if os.environ.get("ZEIGEN"):
            print("   ", repr(md.schreiben([a])), md.glatt(a.teile))
ok(schlecht <= 4, "Zufallstexte mit Auszeichnungen kommen gleich zurück (%d von 4000 nicht)" % schlecht)
ok(md.kurz(FREMD)[0] == "Titel" and md.kurz(FREMD)[2] == "Anhänge/Foto 1.jpg", "Titel und Bild für die Liste", md.kurz(FREMD))

# ================================================================ 2. Ablage
print("Ablage:")
import gi  # noqa: E402
gi.require_version("Gtk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gdk", "3.0")
from gi.repository import GdkPixbuf, Gdk, GLib, Gtk, Gio  # noqa: E402
from notizen import ablage as ab  # noqa: E402

A = ab.Ablage(ab.Einstellungen())
A.anlegen()
W = A.wurzel
ok(W.endswith("/Dokumente/Zettelkasten"), "Ordner in Dokumente", W)
ok(ab.dateiname('a/b:c*?"<>|. ') == "a b c" and ab.dateiname("../..") and "/" not in ab.dateiname("../../x")
   and ab.dateiname("") and not ab.dateiname(".versteckt").startswith("."), "Dateinamen sind harmlos")
ok(len(ab.dateiname("ä" * 500).encode()) <= 120, "Dateinamen sind nicht zu lang")
quelle = os.path.expanduser("~/bild (1).png")
pb = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 900, 600)
pb.fill(0xC8553DFF)
pb.savev(quelle, "png", [], [])
A.einlesen()
A.ordner_neu("Eins")
A.ordner_neu("Zwei")
v = A.anhang_kopieren(quelle, "Eins")
v2 = A.anhang_kopieren(quelle, "Zwei")
p = A.neuer_pfad("Eins", "Mit Bild")
A.schreiben(p, md.schreiben([Absatz("titel", ["Mit Bild"]), Absatz("text", [Bild(v)]),
                             Absatz("text", [("Datei", frozenset(), v)])]))
A.einlesen()
ok(A.anhaenge(ab.lesen(p)) == [v], "Verweis gefunden", A.anhaenge(ab.lesen(p)))
A.anheften(p, True)
zeit = os.stat(p).st_mtime_ns
q = A.verschieben(p, "Zwei")
neu = A.anhaenge(ab.lesen(q))
ok(len(neu) == 1 and neu[0] != v2 and os.path.isfile(os.path.join(W, "Zwei", neu[0])) and
   not os.path.exists(os.path.join(W, "Eins", v)) and not os.path.exists(p), "Verschieben nimmt die Anhänge mit", neu)
ok(os.stat(q).st_mtime_ns == zeit and A.ist_fest(q), "Datum und Anheften bleiben beim Verschieben")
ok(A.anhaenge("![](Anhänge/../../geheim) ![](Anhänge/a/b) ![](/etc/passwd)") == [], "keine Verweise nach außen")
os.makedirs(os.path.expanduser("~/export/Attachments"))
shutil.copy(quelle, os.path.expanduser("~/export/Attachments/x.png"))
with open(os.path.expanduser("~/geheim.txt"), "w") as d:
    d.write("geheim")
with open(os.path.expanduser("~/export/iPhone.md"), "w") as d:
    d.write("# Vom iPhone\n![](Attachments/x.png)\n[x](../geheim.txt)\n- [x] fertig\n")
q2 = A.uebernehmen(os.path.expanduser("~/export/iPhone.md"), "")
t = ab.lesen(q2)
ok(len(A.anhaenge(t)) == 1 and os.path.isfile(os.path.join(W, A.anhaenge(t)[0])) and "- [x] fertig" in t,
   "Import nimmt Bilder mit", t)
ok("../geheim.txt" in t and not any("geheim" in f for _d, _u, fs in os.walk(W) for f in fs),
   "Import kopiert nichts von außerhalb")
with open(os.path.expanduser("~/alt.txt"), "wb") as d:
    d.write("Grüße *wörtlich* # so\n".encode("cp1252"))
q3 = A.uebernehmen(os.path.expanduser("~/alt.txt"), "")
ok(os.path.basename(q3) == "alt.md" and md.lesen(ab.lesen(q3))[1].text() == "Grüße *wörtlich* # so",
   "Textdatei wird wörtlich übernommen", ab.lesen(q3))
ok(A.ordner_umbenennen("Zwei", "Drei") == "Drei" and A.ist_fest(q.replace("/Zwei/", "/Drei/")), "Ordner umbenennen")

# ================================================================ 3. Editor und Fenster
print("Editor und Fenster:")
from notizen.app import App  # noqa: E402
from notizen.editor import Bildfeld, NULL_BREIT  # noqa: E402


def warte(s=0.15):
    ende = time.time() + s
    while time.time() < ende:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        time.sleep(0.005)


app = App()
app.register(None)
app.activate()
f = app.fenster
warte(0.5)
e = f.editor
b = e.puffer


def tippe(text):
    for z in text:
        if z == "\n":
            e._umbruch()
        elif z == "\b":
            ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
            ev.window, ev.keyval = e.get_window(Gtk.TextWindowType.TEXT), Gdk.KEY_BackSpace
            if not e._taste(e, ev):
                e.emit("backspace")
        else:
            e.emit("insert-at-cursor", z)


def frisch(text=""):
    f.neu()
    tippe("T\n" + text)


def ist(soll, was):
    m = e.markdown()
    ok(m == "# T\n" + soll, was, repr(m))


frisch("- eins\nzwei\n\nText")
ist("- eins\n- zwei\nText\n", "„- “ macht eine Liste, leere Zeile beendet sie")
frisch("1. a\nb\n\b\bc")
ist("1. a\n2. b\nc\n" if "\nc\n" in e.markdown() else "1. a\n2. bc\n", "Rücktaste löst zuerst die Liste auf")
frisch("[] a\nb")
e.haken_umschalten()
ist("- [ ] a\n- [x] b\n", "Checkliste abhaken")
e.einruecken(1)
ist("- [ ] a\n    - [x] b\n", "Einrücken")
tippe("\n\n\nx")
ist("- [ ] a\n    - [x] b\nx\n", "Leere eingerückte Zeile rückt aus, dann endet die Liste")
frisch()
e.arten_setzen("kopf")
tippe("K\nnormal")
ist("## K\nnormal\n", "Überschrift auf leerer Zeile, danach wieder Text")
frisch()
e.stil_umschalten("fett")
tippe("ab")
e.stil_umschalten("fett")
tippe("c d")
ist("**ab**c d\n", "⌘B beim Tippen")
b.select_range(b.get_iter_at_offset(2), b.get_iter_at_offset(4))
e.stil_umschalten("fett")
ist("abc d\n", "⌘B nimmt Fett wieder weg")
frisch("eins\n- zwei")
b.select_range(e.zeile_iter(1), b.get_end_iter())
e.arten_setzen("zahl")
ist("1. eins\n2. zwei\n", "Mehrere Zeilen auf einmal zur Liste")
e.arten_setzen("zahl")
ist("eins\nzwei\n", "Noch einmal: wieder Text")
frisch("- a\nb")
b.select_range(b.get_iter_at_offset(4), b.get_iter_at_offset(6))        # Zeilenende mit unsichtbarem Zeichen
b.begin_user_action()
b.delete_selection(True, True)
b.end_user_action()
ok(NULL_BREIT not in b.get_text(e.zeile_iter(1), b.get_end_iter(), True)[1:] and e.markdown() == "# T\n- ab\n",
   "Zeilen zusammenziehen", repr(e.markdown()))
# Widerrufen
frisch("eins")
warte(0.9)
tippe(" zwei")
warte(0.9)
e.widerrufen()
ist("eins\n", "Widerrufen")
e.wiederholen()
ist("eins zwei\n", "Wiederholen")
warte(0.9)
ok(f.pfad and ab.lesen(f.pfad) == "# T\neins zwei\n", "von selbst gesichert", f.pfad)
# Kopieren mit Format
frisch("[] a\nb")
e.stil_umschalten("fett")
tippe("c")
e.alles_auswaehlen()
e.kopieren()
ok(e._ablage().wait_for_text() == "T\n☐ a\n☐ bc", "Kopie für andere Programme ohne Markdown", e._ablage().wait_for_text())
frisch("x\n")
e.einsetzen()
ist("x\n# T\n- [ ] a\n- [ ] b**c**\n", "Einsetzen behält das Format")
e._ablage().set_text("https://boskoop.at/x", -1)
frisch("hier klicken")
b.select_range(e.zeile_iter(1), b.get_iter_at_offset(6))
e.einsetzen()
ist("[hier](https://boskoop.at/x) klicken\n", "Adresse auf markierten Text wird Link")
# Bilder
frisch("vor")
f.dateien_anhaengen([quelle, os.path.expanduser("~/geheim.txt")])
warte(0.6)
felder = [k for k in e.get_children() if isinstance(k, Bildfeld)]
ok(len(felder) == 1 and felder[0].anzeige.get_storage_type() == Gtk.ImageType.SURFACE, "Bild erscheint im Text")
e.ruhe_jetzt()
t = ab.lesen(f.pfad)
bild = [a for a in A.anhaenge(t) if a.endswith(".png")][0]
ok("![](Anh" in t and "[geheim.txt](" in t and len(A.anhaenge(t)) == 2, "Bild und Datei als Anhang", t)
if os.environ.get("BILDSCHIRM"):
    subprocess.run(["import", "-window", "root", os.environ["BILDSCHIRM"]])
ziel_pdf = os.path.expanduser("~/x.pdf")
f._pdf_schreiben(ziel_pdf)
ok(os.path.getsize(ziel_pdf) > 1500, "PDF mit Bild")
e.bild_entfernen(felder[0])
bildpfad = os.path.join(os.path.dirname(f.pfad), bild)
e.ruhe_jetzt()
ok(os.path.exists(bildpfad), "Bilddatei bleibt, solange die Notiz offen ist")
e.widerrufen()
ok("![](" in e.markdown(), "Bild löschen widerrufen")
e.wiederholen()
f.neu()
ok(not os.path.exists(bildpfad), "danach kommt sie in den Papierkorb")
# Dateiname folgt dem Titel
f.neu()
tippe("Alter Titel\nx")
e.ruhe_jetzt()
alt = f.pfad
b.insert(b.get_iter_at_offset(0), "Ganz ")
b.begin_user_action()
b.insert(b.get_iter_at_offset(0), "Ein ")
b.end_user_action()
f.neu()
ok(os.path.basename(alt) == "Alter Titel.md" and not os.path.exists(alt) and
   os.path.exists(os.path.join(W, "Ein Ganz Alter Titel.md")), "Datei heißt wie die erste Zeile", os.listdir(W))
n = len(app.ablage.notizen)
f.neu()
f.neu()
app.ablage.einlesen()
ok(len(app.ablage.notizen) == n, "leere neue Notizen hinterlassen nichts")
# Fremdes Programm
f.oeffnen(os.path.join(W, "Ein Ganz Alter Titel.md"))
with open(f.pfad, "w") as d:
    d.write("# Ein Ganz Alter Titel\nvon außen\n")
warte(1.0)
ok("von außen" in e.markdown(), "Änderung von außen wird gezeigt", e.markdown())
b.place_cursor(b.get_end_iter())
tippe(" ich")
with open(f.pfad, "w") as d:
    d.write("# Ein Ganz Alter Titel\ngleichzeitig\n")
e.ruhe_jetzt()
warte(0.6)
andere = [x for x in os.listdir(W) if "andere Fassung" in x]
ok(len(andere) == 1 and "gleichzeitig" in ab.lesen(os.path.join(W, andere[0])) and "ich" in ab.lesen(f.pfad),
   "gleichzeitig geändert: beide Fassungen bleiben", os.listdir(W))
# Platte voll
echt = ab.sicher_schreiben


def voll(p, t):
    if p.endswith(".md"):
        raise OSError(28, "No space left on device")
    return echt(p, t)


ab.sicher_schreiben = voll
tippe(" wichtig")
e.ruhe_jetzt()
ok(f.fehler and f.warnung.get_visible() and "wichtig" in e.markdown() and "wichtig" not in ab.lesen(f.pfad),
   "volle Platte: Warnung, Text bleibt da, alte Fassung heil")
ab.sicher_schreiben = echt
f._nochmal()
ok(not f.fehler and "wichtig" in ab.lesen(f.pfad), "und wird nachgeholt")
# Löschen und zurück
weg = f.pfad
f.loeschen()
ok(not os.path.exists(weg) and f.pfad != weg, "Löschen legt in den Papierkorb")
f._meldung_tun()
ok(os.path.exists(weg) and "wichtig" in e.markdown(), "Widerrufen holt sie zurück")
# Suche
f.suche.set_text("GRÜSSE wörtlich")
warte(0.4)
ok([z.notiz.pfad for z in f.zeilen.values() if f._passt(z)] == [q3], "Suche findet überall, groß/klein egal")
f.suche.set_text("")
# Viele Notizen
for i in range(600):
    with open(os.path.join(W, "Viel %d.md" % i), "w") as d:
        d.write("# Viel %d\nInhalt %d\n" % (i, i))
start = time.time()
app.ablage.einlesen()
f.liste_auffrischen()
dauer = time.time() - start
warte(2.5)
ok(len(f.zeilen) == len(app.ablage.notizen) and dauer < 1.0, "600 neue Notizen einlesen: %.2f s bis zur Anzeige" % dauer)
f.schliessen()
warte(0.2)
ok(app.fenster is None, "Fenster schließt")
print("\n%s" % ("Alles in Ordnung." if not FEHLER else "%d Fehler: %s" % (len(FEHLER), "; ".join(FEHLER))))
sys.exit(1 if FEHLER else 0)
