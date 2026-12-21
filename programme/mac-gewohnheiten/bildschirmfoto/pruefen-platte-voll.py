#!/usr/bin/env python3
"""Prüft Bildschirmaufnahme und Knipskiste, wenn sich nichts mehr schreiben lässt (Platte voll, Ordner gesperrt).
  python3 programme/mac-gewohnheiten/bildschirmfoto/pruefen-platte-voll.py [PROGRAMME-ORDNER]
Eigener Bildschirm (Xvfb), eigenes HOME, eigener Sitzungsbus; Töne und Meldungen gehen an Attrappen."""
import os
import signal
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
if os.environ.get("VOLL_PRUEFUNG") != "1":
    with tempfile.TemporaryDirectory(prefix="voll-pruefung-") as h:
        u = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "DBUS_", "WAYLAND", "BOSKOOP_", "PULSE"))}
        u.update(HOME=h, XDG_RUNTIME_DIR=h, XDG_CONFIG_HOME=h + "/.config", XDG_CACHE_HOME=h + "/.cache",
                 LANG="de_DE.UTF-8", LANGUAGE="de", PATH=h + "/bin:" + os.environ["PATH"], VOLL_PRUEFUNG="1",
                 DBUS_SYSTEM_BUS_ADDRESS="unix:path=/nicht/da", BOSKOOP_AUFNAHME_OHNE_VAAPI="1", GDK_BACKEND="x11",
                 PYTHONDONTWRITEBYTECODE="1", GTK_USE_PORTAL="0", KNIPSKISTE_TESTBILD=h + "/test.png")
        r = subprocess.run(["xvfb-run", "-a", "-s", "-screen 0 1280x900x24", "dbus-run-session", "--", sys.executable,
                            os.path.abspath(__file__)] + [os.path.abspath(a) for a in sys.argv[1:]], env=u, timeout=200)
        subprocess.run(["chmod", "-R", "u+w", h])
        sys.exit(r.returncode)

PROG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HIER, "..", "..")
H = os.environ["HOME"]
os.mkdir(H + "/bin")
schlecht = []


def attrappe(name, inhalt):
    with open(H + "/bin/" + name, "w") as d:
        d.write("#!/bin/sh\n" + inhalt + "\n")
    os.chmod(H + "/bin/" + name, 0o755)


def pruefe(was, ok, dazu=""):
    print(("gut:    " if ok else "FEHLER: ") + was + ("" if ok else "  (%s)" % (dazu,)), flush=True)
    if not ok:
        schlecht.append(was)


attrappe("boskoop-ton", ":")
attrappe("canberra-gtk-play", ":")
attrappe("xdg-user-dir", 'echo "$HOME/Tisch"')
attrappe("notify-send", 'printf "%s\\n" "$*" >> "$HOME/meldungen"')
os.mkdir(H + "/Tisch")


def aufnahme(grenze):
    """nimmt 3 Sekunden auf; grenze: ab so vielen 512-Byte-Blöcken schlägt das Schreiben fehl"""
    attrappe("ffmpeg", ("trap '' XFSZ; ulimit -f %d; " % grenze if grenze else "") + 'exec /usr/bin/ffmpeg "$@"')
    open(H + "/meldungen", "w").close()
    p = subprocess.Popen([sys.executable, PROG + "/mac-gewohnheiten/bildschirmfoto/boskoop-aufnahme", "--aufnehmen",
                          "0", "0", "640", "480", "1"], stderr=subprocess.DEVNULL)
    time.sleep(4)
    if p.poll() is None:
        p.send_signal(signal.SIGUSR1)
    p.wait(20)
    time.sleep(0.3)
    d = os.listdir(H + "/Tisch")
    gut = [x for x in d if subprocess.run(["ffprobe", "-v", "error", H + "/Tisch/" + x], capture_output=True).returncode == 0]
    for x in d:
        os.remove(H + "/Tisch/" + x)
    return open(H + "/meldungen").read(), d, gut


m, alle, gut = aufnahme(None)
pruefe("Aufnahme wird gesichert und ist lesbar", "Bildschirmaufnahme gesichert" in m and len(gut) == 1, (m, alle))
m, alle, gut = aufnahme(4)
pruefe("Platte voll: Aufnahme meldet den Fehler statt „gesichert“", "fehlgeschlagen" in m and "gesichert" not in m, m)
pruefe("Platte voll: keine unlesbare Datei auf dem Schreibtisch", not alle, alle)

# Knipskiste: Ordner lässt sich nicht beschreiben
sys.path.insert(0, PROG + "/knipskiste")
import gi  # noqa: E402
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, GdkPixbuf  # noqa: E402
pb = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 640, 480)
pb.fill(0x4A96E0FF)
pb.savev(H + "/test.png", "png", [], [])
ziel = H + "/Knipskiste"
os.mkdir(ziel)
os.makedirs(H + "/.config/boskoop")
with open(H + "/.config/boskoop/knipskiste.json", "w") as d:
    d.write('{"ordner": "%s", "countdown": false}' % ziel)
from knipskiste import app as A  # noqa: E402

a = A.App()


def lauf():
    f = a.fenster
    os.chmod(ziel, 0o555)
    f.modus_knoepfe["foto"].set_active(True)
    f.ausloesen()
    yield 1500
    pruefe("Ordner gesperrt: Blitz geht wieder weg", not f.blitz.get_visible())
    pruefe("Ordner gesperrt: Auslöser geht wieder", not f.beschaeftigt and f.ausloeser.get_sensitive())
    f.beschaeftigt = False
    f.blitz.hide()
    os.chmod(ziel, 0o755)
    f.ausloesen()
    yield 1500
    pruefe("danach wird wieder ein Foto gesichert", len(os.listdir(ziel)) == 1, os.listdir(ziel))
    a.quit()


def schritt(g):
    try:
        GLib.timeout_add(next(g), schritt, g)
    except StopIteration:
        pass
    return False


a.connect("activate", lambda *_x: GLib.timeout_add(1500, schritt, lauf()))
GLib.timeout_add_seconds(30, lambda: os._exit(2))
a.run(None)
print("%d Fehler" % len(schlecht))
sys.stdout.flush()
os._exit(1 if schlecht else 0)
