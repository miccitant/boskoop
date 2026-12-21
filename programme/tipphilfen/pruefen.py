#!/usr/bin/env python3
"""Prüft boskoop-tipphilfen auf einem eigenen Bildschirm (Xvfb): Akzent-Auswahl und Textersetzung müssen auch beim
zweiten Mal gehen, und die Auswahl darf nicht stehen bleiben, wenn ein anderes Programm die Tastatur hat.
  python3 programme/tipphilfen/pruefen.py [QUELLE.c]
Baut das Programm in einen Wegwerfordner; eigenes HOME, eigener Sitzungsbus, nichts am echten Bildschirm."""
import ctypes as C
import os
import shutil
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
if os.environ.get("TIPP_PRUEFUNG") != "1":
    with tempfile.TemporaryDirectory(prefix="tipp-pruefung-") as h:
        quelle = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HIER, "boskoop-tipphilfen.c")
        shutil.copy(os.path.join(HIER, "bauen.sh"), h)
        shutil.copy(quelle, os.path.join(h, "boskoop-tipphilfen.c"))
        subprocess.run(["sh", h + "/bauen.sh", h + "/bin"], check=True)
        u = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "DBUS_", "WAYLAND", "BOSKOOP_"))}
        u.update(HOME=h, XDG_CONFIG_HOME=h + "/config", XDG_RUNTIME_DIR=h, LANG="de_DE.UTF-8", TIPP_PRUEFUNG="1",
                 DBUS_SYSTEM_BUS_ADDRESS="unix:path=/nicht/da")
        sys.exit(subprocess.run(["xvfb-run", "-a", "-s", "-screen 0 1000x700x24", "dbus-run-session", "--",
                                 sys.executable, os.path.abspath(__file__)], env=u, timeout=120).returncode)

X, T = C.CDLL("libX11.so.6"), C.CDLL("libXtst.so.6")
for name in ("XOpenDisplay", "XDefaultRootWindow", "XCreateSimpleWindow", "XStringToKeysym"):
    getattr(X, name).restype = C.c_void_p if name == "XOpenDisplay" else C.c_ulong
D = C.c_void_p(X.XOpenDisplay(None))
W = X.XDefaultRootWindow(D)


def taste(name, ab):
    T.XTestFakeKeyEvent(D, X.XKeysymToKeycode(D, C.c_ulong(X.XStringToKeysym(name.encode()))), ab, C.c_ulong(0))
    X.XSync(D, 0)


def tippen(name):
    taste(name, 1)
    time.sleep(0.03)
    taste(name, 0)
    time.sleep(0.03)


def auswahl_da():
    r, p, k, n = C.c_ulong(), C.c_ulong(), C.POINTER(C.c_ulong)(), C.c_uint()
    X.XQueryTree(D, C.c_ulong(W), C.byref(r), C.byref(p), C.byref(k), C.byref(n))
    da = False
    for i in range(n.value):
        s = C.c_char_p()
        if X.XFetchName(D, C.c_ulong(k[i]), C.byref(s)) and s.value == b"boskoop-akzente":
            da = True
    return da


def warte(bis, sek=2.0):
    ende = time.time() + sek
    while time.time() < ende:
        if bis():
            return True
        time.sleep(0.02)
    return False


def tasten_gezaehlt():
    """Tastendrücke, die seit dem letzten Mal im Textfenster ankamen"""
    ev, n = (C.c_long * 24)(), 0
    while X.XPending(D):
        X.XNextEvent(D, ev)
        n += C.cast(ev, C.POINTER(C.c_int))[0] == 2
    return n


schlecht = []


def pruefe(was, ok):
    print(("gut:    " if ok else "FEHLER: ") + was, flush=True)
    if not ok:
        schlecht.append(was)


F = X.XCreateSimpleWindow(D, C.c_ulong(W), 100, 100, 400, 300, 0, C.c_ulong(0), C.c_ulong(0xffffff))
X.XSelectInput(D, C.c_ulong(F), C.c_long(1))
X.XMapWindow(D, C.c_ulong(F))
X.XSync(D, 0)
time.sleep(0.3)
X.XSetInputFocus(D, C.c_ulong(F), 1, C.c_ulong(0))
X.XSync(D, 0)


def neu():
    """frisches Programm, damit die Punkte sich nicht gegenseitig stören"""
    p = subprocess.Popen([os.environ["HOME"] + "/bin/boskoop-tipphilfen"])
    time.sleep(1)
    return p


def halten():
    taste("e", 1)
    da = warte(auswahl_da)
    time.sleep(0.3)         # erst danach hat sie die Tastatur
    return da


p = neu()
pruefe("Taste halten zeigt die Akzente", halten())
tippen("Escape")
taste("e", 0)
pruefe("Esc schließt die Auswahl", warte(lambda: not auswahl_da()))
time.sleep(0.3)
pruefe("nach Esc zeigt Halten die Akzente wieder", halten())
tippen("Escape")
taste("e", 0)
p.terminate()
p.wait(5)

p = neu()
for mal in ("", " auch beim zweiten Mal"):
    tasten_gezaehlt()
    for z in ("l", "g", "space"):
        tippen(z)
    time.sleep(1.5)
    pruefe("„lg“ wird ersetzt" + mal, tasten_gezaehlt() > 10)
p.terminate()
p.wait(5)

p = neu()
taste("e", 1)
time.sleep(0.1)
X.XGrabKeyboard(D, C.c_ulong(F), 0, 1, 1, C.c_ulong(0))     # jetzt gehört die Tastatur einem anderen Programm
X.XSync(D, 0)
time.sleep(1.5)
pruefe("Auswahl bleibt nicht stehen, wenn ein anderes Programm die Tastatur hat", not auswahl_da())
X.XUngrabKeyboard(D, C.c_ulong(0))
taste("e", 0)
p.terminate()
p.wait(5)
print("%d Fehler" % len(schlecht))
sys.exit(1 if schlecht else 0)
