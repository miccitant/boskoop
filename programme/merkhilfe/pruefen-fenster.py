#!/usr/bin/python3 -I
"""Prueft die Fenster "Merkhilfe" und "Passwort aendern" der Systemeinstellungen mit echtem Benutzerdienst und
echtem passwd. Wird von pruefen.sh als Testkonto aufgerufen: pruefen-fenster.py ALTES_PASSWORT [BILDERORDNER]"""
import importlib.machinery
import os
import sys
import time

H = os.path.dirname(os.path.abspath(__file__))
ALT = sys.argv[1]
BILDER = sys.argv[2] if len(sys.argv) > 2 else None
sys.argv = ["boskoop-einstellungen"]
sys.dont_write_bytecode = True
e = importlib.machinery.SourceFileLoader(
    "einstellungen", os.path.join(H, "../systemeinstellungen/boskoop-einstellungen")).load_module()
Gtk, Gdk = e.Gtk, e.Gdk
FEHLER = 0


def pruef(was, gut):
    global FEHLER
    print(("  ok      " if gut else "  FEHLER  ") + was)
    FEHLER |= not gut


def warte(bedingung, sekunden=25):
    ende = time.time() + sekunden
    while time.time() < ende:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        if bedingung():
            return True
        time.sleep(0.02)
    return False


def felder(w, art):
    if isinstance(w, art):
        return [w]
    return [x for k in w.get_children() for x in felder(k, art)] if isinstance(w, Gtk.Container) else []


def dialog():
    return next((w for w in Gtk.Window.list_toplevels() if isinstance(w, Gtk.MessageDialog) and w.get_visible()), None)


def bild(name):
    if BILDER:
        warte(lambda: False, 0.6)
        r = Gdk.get_default_root_window()
        x, y = dialog().get_position()
        b, h = dialog().get_size()
        Gdk.pixbuf_get_from_window(r, max(0, x - 20), max(0, y - 20), b + 40, h + 40).savev(
            os.path.join(BILDER, name + ".png"), "png", [], [])


def ok_und_warten(d):
    """OK druecken und warten, bis geprueft ist (Knopf wieder frei oder Fenster zu)."""
    d.response(Gtk.ResponseType.OK)
    zu = [False]
    d.connect("destroy", lambda *_a: zu.__setitem__(0, True))
    warte(lambda: zu[0] or felder(d, Gtk.Entry)[0].get_sensitive())
    return zu[0]


danach = []
e.merkhilfe_setzen("")
e.merkhilfe_dialog(None, lambda: danach.append(1))
d = dialog()
feld = felder(d, Gtk.Entry)[0]
bild("merkhilfe")
for text in (ALT, "es ist " + ALT, "Wort: \"%s\"!" % ALT):
    feld.set_text(text)
    pruef("Merkhilfe mit Passwort abgelehnt: " + text.replace(ALT, "***"), not ok_und_warten(d) and e.merkhilfe_lesen() == "")
bild("merkhilfe-abgelehnt")
feld.set_text("-Erstes  Haustier ß ")
pruef("gute Merkhilfe gesichert", ok_und_warten(d) and e.merkhilfe_lesen() == "-Erstes Haustier ß" and danach == [1])

NEU = "Boskoop-Apfel-%d" % os.getpid()
e.meldung_zeigen = lambda *a: danach.append(2)
e.passwort_dialog(None, lambda: None)
d = dialog()
alt, neu, noch, hilfe = felder(d, Gtk.Entry)
bild("passwort")


def versuch(a, n, b, h):
    for w, t in ((alt, a), (neu, n), (noch, b), (hilfe, h)):
        w.set_text(t)
    zu = ok_und_warten(d)
    return zu, "" if zu else [w.get_text() for w in felder(d, Gtk.Label) if w.get_visible()]


for was, werte, erwartet in (
        ("altes Passwort falsch", ("falsch", NEU, NEU, ""), "Das alte Passwort stimmt nicht."),
        ("Wiederholung falsch", (ALT, NEU, NEU + "x", ""), "Die Passwörter stimmen nicht überein."),
        ("zu kurz", (ALT, "ab", "ab", ""), "Das neue Passwort ist zu kurz."),
        ("Merkhilfe verraet neues Passwort", (ALT, NEU, NEU, "x" + NEU.lower()), None)):
    zu, texte = versuch(*werte)
    pruef(was + ": Fenster bleibt mit Hinweis, altes gilt weiter",
          not zu and (erwartet is None or e._(erwartet) in texte) and e.passwort_stimmt(ALT) is True)
zu, _t = versuch(ALT, NEU, NEU, "Apfelsorte")
pruef("Passwort geaendert, Merkhilfe gleich mit",
      zu and e.passwort_stimmt(NEU) is True and e.passwort_stimmt(ALT) is False and e.merkhilfe_lesen() == "Apfelsorte"
      and danach == [1, 2])
sys.exit(FEHLER)
