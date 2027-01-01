"""Faehrt mit dem echten Zeiger (xdotool) ueber ein Rollfeld und liest, ob GTK den Rollbalken zeigt."""
import subprocess, sys, time
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk

VORHER = "--vorher" in sys.argv     # ohne das Modul: GTK zeigt ihn bei jeder Bewegung
f = Gtk.Window(type=Gtk.WindowType.POPUP)
f.move(100, 100); f.set_default_size(400, 300)
s = Gtk.ScrolledWindow()
t = Gtk.TextView(); t.get_buffer().set_text("\n".join("Zeile %d" % i for i in range(200)))
s.add(t); f.add(s); f.show_all()
v = s.get_vscrollbar()
fehler = 0


def lauf(sek):
    ende = time.time() + sek
    while time.time() < ende:
        while Gtk.events_pending():
            Gtk.main_iteration()
        time.sleep(0.01)


def zeiger(*punkte):
    for x, y in punkte:
        subprocess.run(["xdotool", "mousemove", str(x), str(y)], check=True)
        lauf(0.1)


def soll(was, sichtbar):
    global fehler
    ist = v.get_opacity() > 0.5
    ok = ist == sichtbar
    fehler += not ok
    print("  %s %s: %s" % ("ok    " if ok else "FEHLER", was, "sichtbar" if ist else "unsichtbar"))


zeiger((20, 20)); lauf(2.5)
soll("Anfang", False)
zeiger((200, 200), (220, 210), (250, 230)); lauf(0.5)
soll("Zeiger faehrt ins Feld", VORHER)
if not VORHER:
    subprocess.run(["xdotool", "click", "5"], check=True); lauf(0.5)
    soll("Scrollen", True)
    lauf(2.5)
    soll("danach", False)
    zeiger((400, 230), (470, 230), (497, 230), (498, 232)); lauf(2.5)
    soll("am Rollbalken, bleibt", True)
    breit = v.get_style_context().has_class("hovering")
    print("  breit am Rollbalken:", breit); fehler += not breit
    vorher = s.get_vadjustment().get_value()
    zeiger((497, 110)); subprocess.run(["xdotool", "mousedown", "1"]); zeiger((497, 180), (300, 250), (300, 300))
    soll("Ziehen, auch neben dem Balken", True)
    gezogen = s.get_vadjustment().get_value() > vorher + 50
    print("  gezogen:", gezogen); fehler += not gezogen
    subprocess.run(["xdotool", "mouseup", "1"]); lauf(0.2)
    zeiger((300, 240), (280, 240), (260, 240)); lauf(2.5)
    soll("wieder weg vom Balken", False)
    schmal = not v.get_style_context().has_class("hovering")
    print("  wieder schmal:", schmal); fehler += not schmal
    zeiger((200, 200), (220, 210)); lauf(0.4)
    soll("noch einmal durchs Feld", False)
sys.exit(1 if fehler else 0)
