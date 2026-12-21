#!/usr/bin/python3 -I
"""Prueft "Mac retten": Ein zweiter Klick auf "Stick machen …" waehrend des Downloads darf keinen zweiten Download
   in dieselbe Datei starten (das Abbild bekam sonst Loecher und wurde danach ungeprueft auf den Stick geschrieben).
   Ohne Netz, ohne root, eigenes Xvfb im eigenen Netz-Namensraum:  python3 -I programme/besser/pruefen-rettung.py"""
import importlib.machinery
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

H = os.path.dirname(os.path.abspath(__file__))
if not os.environ.get("RETTUNG_IM_NAMENSRAUM"):
    if not (shutil.which("Xvfb") and shutil.which("unshare") and shutil.which("xprop")):
        print("Braucht Xvfb, unshare und xprop.")
        sys.exit(2)
    os.environ["RETTUNG_IM_NAMENSRAUM"] = "1"
    os.execvp("unshare", ["unshare", "-rn", sys.executable, "-I", os.path.abspath(__file__)])

T = tempfile.mkdtemp()
x = subprocess.Popen(["Xvfb", ":89", "-screen", "0", "800x600x24", "-nolisten", "tcp", "-noreset"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.environ.update(DISPLAY=":89", HOME=T, XDG_RUNTIME_DIR=T, XDG_CONFIG_HOME=os.path.join(T, ".config"),
                  NO_AT_BRIDGE="1")
for _ in range(50):
    if subprocess.run(["xprop", "-root"], capture_output=True).returncode == 0:
        break
    time.sleep(0.1)
sys.argv = ["boskoop-rettung"]
lader = importlib.machinery.SourceFileLoader("rettung", os.path.join(H, "boskoop-rettung"))
spec = importlib.util.spec_from_loader("rettung", lader)
r = importlib.util.module_from_spec(spec)
lader.exec_module(r)
import gi  # noqa: E402
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

ABBILD = bytes(range(256)) * 4096 * 8          # 8 MB "ISO"
geladen = []
geschrieben = []


class Langsam(io.BytesIO):
    headers = {"Content-Length": str(len(ABBILD))}

    def read(self, n=-1):
        time.sleep(0.05)
        return super().read(min(n, 1 << 18) if n and n > 0 else 1 << 18)


def urlopen(*_a, **_k):
    geladen.append(1)
    return Langsam(ABBILD)


urllib.request.urlopen = urlopen
r.start = lambda *a: geschrieben.append(a) or True
f = r.Fenster()
f.stick()
GLib.timeout_add(300, lambda: (f.stick(), False)[1])     # zweiter Klick mitten im Download
GLib.timeout_add(12000, lambda: (Gtk.main_quit(), False)[1])
GLib.timeout_add(100, lambda: (Gtk.main_quit(), False)[1] if geschrieben else True)
Gtk.main()

FEHLER = 0


def pruef(text, ja):
    global FEHLER
    print(("  ok      " if ja else "  FEHLER  ") + text)
    FEHLER |= not ja


iso = os.path.join(T, "boskoop.iso")
pruef("zweiter Klick: nur ein Download (%d)" % len(geladen), len(geladen) == 1)
pruef("Abbild vollstaendig und unversehrt", os.path.exists(iso) and open(iso, "rb").read() == ABBILD)
pruef("danach wird der Stick geschrieben", len(geschrieben) == 1 and geschrieben[0][0] == "mintstick")

# Pruefen/Reparieren (laeuft als root, z. B. fsck): ein zweiter Klick darf keinen zweiten Lauf auf dieselbe
# Festplatte starten
laeufe = []
r.pflege = lambda befehl, fertig: laeufe.append((befehl, fertig))
f2 = r.Fenster()
f2.root("rettung-pruefen")
f2.root("rettung-pruefen")
f2.root("rettung-start")
pruef("Pruefen doppelt geklickt: nur ein Lauf (%d)" % len(laeufe), len(laeufe) == 1)
if laeufe:
    laeufe[0][1]({"ok": True, "was": "keine-fehler"})
f2.root("rettung-pruefen")
pruef("danach geht es wieder", len(laeufe) == 2)
x.terminate()
shutil.rmtree(T, ignore_errors=True)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
