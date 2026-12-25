#!/usr/bin/python3 -I
"""Prueft die Gruppe "Eingang direkt mithoeren" (Systemeinstellungen > Ton) mit einem gespielten amixer,
ohne Studio 1810. Braucht ein Display (xvfb-run). python3 -I programme/studio1810/pruefen-mithoeren.py"""
import importlib.machinery, os, sys, tempfile
os.environ["HOME"] = tempfile.mkdtemp()
sys.argv = ["boskoop-einstellungen"]
e = importlib.machinery.SourceFileLoader("einst", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "systemeinstellungen", "boskoop-einstellungen")).load_module()
from gi.repository import Gtk
antw = {"Direct Monitor Switch": "  ; type=BOOLEAN,access=rw------,values=1\n  : values=off\n",
        "Direct Monitor Volume": "  ; type=INTEGER,access=rw---R--,values=1,min=0,max=60,step=0\n  : values=48\n  | dBscale-min=-60.00dB,step=1.00dB,mute=1\n",
        "Direct Monitor Source": "  ; type=ENUMERATED,access=rw------,values=1,items=2\n  ; Item #0 'Stereo 1/2'\n  : values=1\n"}
gesetzt = []
e.run = lambda *a, **k: antw.get(a[-1][5:], "") if a[0] == "amixer" else ""
e.ok = lambda *a, **k: gesetzt.append(a[-2:]) or True
assert e.studio1810_mithoeren_lesen("2") == {"an": False, "lautstaerke": 48, "mono": True}
g = e.studio1810_gruppe("2")
def alle(w):
    yield w
    if isinstance(w, Gtk.Container):
        for c in w.get_children(): yield from alle(c)
sw = [w for w in alle(g) if isinstance(w, Gtk.Switch)][0]
sw.set_active(True)
sc = [w for w in alle(g) if isinstance(w, Gtk.Scale)][0]
assert sc.is_sensitive(); sc.set_value(30)
assert gesetzt == [("name=Direct Monitor Switch", "on"), ("name=Direct Monitor Volume", "30")], gesetzt
e.run = lambda *a, **k: ""
assert isinstance(e.studio1810_gruppe("2"), Gtk.Label)  # alter Treiber: nur Hinweis
print("Alles in Ordnung.")
