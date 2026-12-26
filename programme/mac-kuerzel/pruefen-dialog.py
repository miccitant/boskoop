#!/usr/bin/python3 -I
"""Prueft den Aufbau der Hinweisfenster (dialog.h). Aufruf ueber pruefen-dialog.sh; pruefen-dialog.py [BILD.png]"""
import sys
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib  # noqa: E402

M, R, FEHLER = Gtk.MessageType, Gtk.ResponseType, 0


def pruef(was, gut):
    global FEHLER
    print(("  ok      " if gut else "  FEHLER  ") + was)
    FEHLER |= not gut


def fenster(art, titel, text, knoepfe, standard=None, symbol=None, rot=None, feld=False):
    d = Gtk.MessageDialog(message_type=art, buttons=Gtk.ButtonsType.NONE, text=titel)
    if symbol:
        d.set_icon_name(symbol)
    if text:
        d.format_secondary_text(text)
    for name, antwort in knoepfe:
        b = d.add_button(name, antwort)
        if name == rot:
            b.get_style_context().add_class("destructive-action")
    if standard:
        d.set_default_response(standard)
    if feld:
        d.get_message_area().pack_start(Gtk.Entry(placeholder_text="Passwort"), False, False, 0)
        d.get_message_area().show_all()
    d.show()
    return d


def lage(d, antwort):
    a = d.get_widget_for_response(antwort).get_allocation()
    return a.x, a.y, a.width


CANCEL, OK, NEIN = R.CANCEL, R.OK, R.NO
zwei = fenster(M.QUESTION, "„Heimnetz“ ignorieren?", "Der Mac verbindet sich dann nicht mehr von selbst.",
               [("Abbrechen", CANCEL), ("Ignorieren", OK)], symbol="folder", rot="Ignorieren")
drei = fenster(M.WARNING, "Möchtest du die Änderungen sichern?", "Sonst gehen sie verloren.",
               [("Nicht sichern", NEIN), ("Abbrechen", CANCEL), ("Sichern", OK)], standard=OK)
eins = fenster(M.INFO, "Fertig", None, [("OK", OK)])
feld = fenster(M.QUESTION, "WLAN-Passwort", "„Heim“ braucht ein Passwort.", [("Abbrechen", CANCEL), ("Verbinden", OK)],
               standard=OK, feld=True)
lang = fenster(M.ERROR, "Viel Text", "Ein langer Satz mit vielen Woertern. " * 20, [("OK", OK)])
fertig = []
GLib.timeout_add(700, lambda: Gtk.main_quit())
for i, d in enumerate((zwei, drei, eins, feld)):
    d.move(20 + 320 * (i % 2), 20 + 330 * (i // 2))
lang.move(660, 20)
Gtk.main()

klasse = lambda d, a, k: d.get_widget_for_response(a).get_style_context().has_class(k)  # noqa: E731
x1, y1, b1 = lage(zwei, CANCEL)
x2, y2, b2 = lage(zwei, OK)
pruef("zwei Knoepfe nebeneinander, gleich breit, Abbrechen links", y1 == y2 and b1 == b2 and x1 < x2)
pruef("drei Knoepfe untereinander: Sichern, Nicht sichern, Abbrechen",
      lage(drei, OK)[1] < lage(drei, NEIN)[1] < lage(drei, CANCEL)[1] and lage(drei, OK)[2] == lage(drei, CANCEL)[2])
pruef("Knopf fuer die Eingabetaste betont", klasse(drei, OK, "suggested-action") and klasse(eins, OK, "suggested-action"))
pruef("ohne Vorgabe wird nichts betont", not klasse(zwei, OK, "suggested-action"))
breiten = [d.get_allocated_width() for d in (zwei, drei, eins, feld)]
pruef("alle kurzen Fenster gleich breit: %s" % breiten, max(breiten) - min(breiten) <= 4)
pruef("viel Text: breiter statt turmhoch", lang.get_allocated_width() > eins.get_allocated_width()
      and lang.get_allocated_height() < 420)
antwort = []
zwei.connect("response", lambda _d, r: antwort.append(r))
zwei.get_widget_for_response(OK).clicked()
zwei.hide()
zwei.show()
pruef("Antwort kommt an, zweites Zeigen baut nicht noch einmal um", antwort == [OK] and lage(zwei, CANCEL)[0] == x1)
if len(sys.argv) > 1:
    GLib.timeout_add(500, lambda: Gtk.main_quit())
    Gtk.main()
    r = Gdk.get_default_root_window()
    Gdk.pixbuf_get_from_window(r, 0, 0, r.get_width(), r.get_height()).savev(sys.argv[1], "png", [], [])
sys.exit(FEHLER)
