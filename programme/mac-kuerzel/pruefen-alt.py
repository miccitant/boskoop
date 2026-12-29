"""Prueft ⌥ in offenen Menues (alt.h): Tausch beim Druecken, zurueck beim Loslassen, richtige Aktion, gleiche Breite."""
import subprocess
import sys
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

A = "\u2063"
log, fehler = [], []


def warten(ms=250):
    ml = GLib.MainLoop()
    GLib.timeout_add(ms, ml.quit)
    ml.run()


def x(*a):
    subprocess.run(["xdotool", *map(str, a)], check=True)
    warten()


def soll(was, ist, erwartet):
    print("ok  " if ist == erwartet else "FEHLER", was, "" if ist == erwartet else "%r statt %r" % (ist, erwartet))
    if ist != erwartet:
        fehler.append(was)


def menue():
    m = Gtk.Menu()
    for t in ("_Öffnen", "In den _Papierkorb", A + "_Sofort löschen, für immer und ewig …", "Kopieren", A + "Als Pfad kopieren",
              A + A + "Library"):
        i = Gtk.MenuItem.new_with_mnemonic(t)
        i.connect("activate", lambda _i, t=t: log.append(t.replace("_", "").replace(A, "")))
        m.append(i)
    m.show_all()
    return m


def sichtbar(m):
    return [i.get_label().replace("_", "").replace(A, "") for i in m.get_children() if i.get_visible()]


def auf(m):
    m.popup_at_rect(Gdk.get_default_root_window(), Gdk.Rectangle(), Gdk.Gravity.SOUTH_WEST, Gdk.Gravity.NORTH_WEST, None)
    warten()


def mitte(i):
    _ok, x0, y0 = i.get_window().get_origin()
    a = i.get_allocation()
    return x0 + a.x + a.width // 2, y0 + a.y + a.height // 2


normal = ["Öffnen", "In den Papierkorb", "Kopieren"]
alt = ["Öffnen", "Sofort löschen, für immer und ewig …", "Als Pfad kopieren", "Library"]
m = menue()
x("mousemove", 700, 500)
auf(m)
soll("normal geöffnet", sichtbar(m), normal)
zeile = m.get_children()[0].get_allocated_height()
breite, hoehe = m.get_toplevel().get_size()
for taste in ("Alt_L", "ISO_Level3_Shift"):
    x("keydown", taste)
    soll(taste + " gedrückt", sichtbar(m), alt)
    soll("Breite bleibt, Höhe wächst um den Zusatzpunkt", m.get_toplevel().get_size(), (breite, hoehe + zeile))
    if len(sys.argv) > 1 and taste == "Alt_L":
        subprocess.run(["import", "-window", "root", sys.argv[1]])
    x("keyup", taste)
    soll(taste + " losgelassen", (sichtbar(m), m.get_toplevel().get_size()), (normal, (breite, hoehe)))
x("keydown", "Shift_L")
soll("Umschalttaste ändert nichts", sichtbar(m), normal)
x("keyup", "Shift_L")
# Zeiger liegt ruhig ueber dem Punkt, erst dann ⌥: der neue Punkt ist markiert und der Klick trifft ihn
x("mousemove", *mitte(m.get_children()[1]))
x("keydown", "Alt_L")
soll("neuer Punkt markiert", m.get_selected_item(), m.get_children()[2])
x("click", 1)
x("keyup", "Alt_L")
soll("Klick mit ⌥", log, ["Sofort löschen, für immer und ewig …"])
auf(m)
soll("danach wieder normal", (sichtbar(m), m.get_toplevel().get_size()), (normal, (breite, hoehe)))
x("mousemove", *mitte(m.get_children()[1]))
x("keydown", "Alt_L")
x("keyup", "Alt_L")
x("click", 1)
soll("Klick nach dem Loslassen", log[1:], ["In den Papierkorb"])
x("keydown", "Alt_L")
auf(m)
soll("schon beim Öffnen gedrückt", sichtbar(m), alt)
x("keyup", "Alt_L")
soll("dann losgelassen", sichtbar(m), normal)
m.popdown()
sys.exit(1 if fehler else 0)
