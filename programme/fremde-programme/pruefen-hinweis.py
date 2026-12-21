#!/usr/bin/python3 -I
"""Prueft das Hinweisfenster (boskoop_hinweis.Hinweis), das beim Installieren und Loeschen laeuft:
   Waehrend die Arbeit laeuft (Knoepfe gesperrt), duerfen Escape und Schliessen (⌘Q/Alt+F4) das Fenster nicht
   zumachen - sonst endet das Programm und die Arbeit bricht mittendrin ab (halb installiert/geloescht).
   Ohne root, eigenes Xvfb im eigenen Netz-Namensraum:  python3 -I programme/fremde-programme/pruefen-hinweis.py"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
if not os.environ.get("HINWEIS_IM_NAMENSRAUM"):
    if not (shutil.which("Xvfb") and shutil.which("unshare")):
        print("Braucht Xvfb und unshare.")
        sys.exit(2)
    os.environ["HINWEIS_IM_NAMENSRAUM"] = "1"
    os.execvp("unshare", ["unshare", "-rn", sys.executable, "-I", os.path.abspath(__file__)])

T = tempfile.mkdtemp()
x = subprocess.Popen(["Xvfb", ":85", "-screen", "0", "800x600x24", "-nolisten", "tcp", "-noreset"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.environ.update(DISPLAY=":85", HOME=T, XDG_RUNTIME_DIR=T, NO_AT_BRIDGE="1")
for _ in range(50):
    if subprocess.run(["xprop", "-root"], capture_output=True).returncode == 0:
        break
    time.sleep(0.1)
sys.path.insert(0, H)
from boskoop_hinweis import Hinweis  # noqa: E402
from gi.repository import Gdk  # noqa: E402

FEHLER = 0


def pruef(name, ok):
    global FEHLER
    print(("  ok      " if ok else "  FEHLER  ") + name)
    FEHLER |= not ok


def fenster():
    h = Hinweis("„Spiel“ löschen?", "Text")
    zu = []
    h.win.connect("destroy", lambda *_a: zu.append(1))
    h.knopf("Löschen", lambda h: None, haupt=True)
    h.knopf("Abbrechen", lambda h: h.schliessen(), abbrechen=True)
    return h, zu


def escape(h):
    ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
    ev.keyval = Gdk.KEY_Escape
    h._taste(h.win, ev)


h, zu = fenster()
h.gesperrt(True)                      # die Arbeit laeuft
escape(h)
pruef("Escape während der Arbeit lässt das Fenster offen", not zu)
if not zu:
    blockiert = h.win.emit("delete-event", Gdk.Event.new(Gdk.EventType.DELETE))
    pruef("Schließen (⌘Q) während der Arbeit wird abgewiesen", blockiert)
    h.gesperrt(False)                 # fertig oder Fehler: wieder bedienbar
    pruef("danach darf Schließen wieder", not h.win.emit("delete-event", Gdk.Event.new(Gdk.EventType.DELETE)))
    escape(h)
    pruef("danach schließt Escape (wie Abbrechen)", bool(zu))

h, zu = fenster()                     # Abbrechen bleibt bedienbar (z.B. „Stopp“ beim iPhone-Import)
h.gesperrt(True)
h._abbrechen.set_sensitive(True)
escape(h)
pruef("Escape mit bedienbarem Abbrechen-Knopf bricht ab", bool(zu))

x.terminate()
shutil.rmtree(T, ignore_errors=True)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(1 if FEHLER else 0)
