#!/bin/sh
# Prueft boskoop-wischen ohne Trackpad und ohne die laufende Sitzung zu beruehren: eigener Netz-Namensraum
# (unshare -rn, kein root), darin ein Xvfb mit Composite und ein nachgebildetes Touchegg.
#   sh programme/mac-gewohnheiten/mission-control/pruefen-wischen.sh
# Fall 1: Touchegg meldet den Anfang einer Geste und stirbt dann  -> Wischen muss gleich enden.
# Fall 2: Touchegg meldet den Anfang und dann nie wieder etwas    -> Wischen muss nach ~10 s enden.
# Ohne Zeitgrenze blieb in beiden Faellen das Vollbild mit dem eingefrorenen Bild fuer immer liegen.
H=$(cd "$(dirname "$0")" && pwd)
if [ -z "$WISCHEN_IM_NAMENSRAUM" ]; then
    command -v Xvfb >/dev/null && command -v unshare >/dev/null && command -v xprop >/dev/null \
        || { echo "Braucht Xvfb, unshare und xprop."; exit 2; }
    exec env WISCHEN_IM_NAMENSRAUM=1 unshare -rn sh "$0" "$@"
fi
T=$(mktemp -d)
PIDS=
trap 'kill $PIDS 2>/dev/null; rm -rf "$T"' EXIT
FEHLER=0
LIBS=$(pkg-config --cflags --libs x11 xcomposite xrender xfixes xext xrandr gio-2.0)
# shellcheck disable=SC2086
cc -O2 -o "$T/wischen" "$H/boskoop-wischen.c" $LIBS -lm || exit 1

# Fenstereffekte vortaeuschen: _NET_WM_CM_S0 besitzen (sonst wechselt boskoop-wischen nur ohne Gleiten)
cat > "$T/cm.c" <<'EOF'
#include <X11/Xlib.h>
#include <unistd.h>
int main (void) { Display *d = XOpenDisplay (NULL); if (!d) return 1;
  Window w = XCreateSimpleWindow (d, DefaultRootWindow (d), 0, 0, 1, 1, 0, 0, 0);
  XSetSelectionOwner (d, XInternAtom (d, "_NET_WM_CM_S0", False), w, CurrentTime); XSync (d, False);
  for (;;) pause (); }
EOF
cc -o "$T/cm" "$T/cm.c" -lX11 || exit 1

# Touchegg nachgebildet: meldet eine Wischgeste (30 %), dann je nach Fall auflegen oder schweigen
cat > "$T/touchegg.py" <<'EOF'
import sys
from gi.repository import Gio, GLib
fall = sys.argv[1]
loop = GLib.MainLoop()
def neu(server, c):
    def melden():
        c.emit_signal(None, "/io/github/joseexposito/Touchegg", "io.github.joseexposito.Touchegg",
                      "OnGestureUpdate", GLib.Variant("(uudiut)", (1, 1, 30.0, 3, 0, 0)))
        if fall == "stirbt":
            GLib.timeout_add(300, lambda: (c.close_sync(None), False)[1])
        return False
    GLib.timeout_add(20, melden)
    neu.c = c
    return True
s = Gio.DBusServer.new_sync("unix:abstract=touchegg", Gio.DBusServerFlags.AUTHENTICATION_ALLOW_ANONYMOUS,
                            Gio.dbus_generate_guid(), None, None)
s.connect("new-connection", neu)
s.start()
print("bereit", flush=True)
loop.run()
EOF

Xvfb :77 -screen 0 800x600x24 +extension Composite -nolisten tcp >/dev/null 2>&1 & PIDS="$PIDS $!"
export DISPLAY=:77 HOME="$T"
i=0; until xprop -root >/dev/null 2>&1; do i=$((i + 1)); [ $i -gt 50 ] && { echo "Xvfb startet nicht"; exit 2; }; sleep 0.1; done
"$T/cm" & PIDS="$PIDS $!"
xprop -root -f _NET_NUMBER_OF_DESKTOPS 32c -set _NET_NUMBER_OF_DESKTOPS 2
xprop -root -f _NET_CURRENT_DESKTOP 32c -set _NET_CURRENT_DESKTOP 0

fall() {   # fall NAME TOUCHEGG-FALL HOECHSTENS-SEKUNDEN
    python3 -I "$T/touchegg.py" "$2" > "$T/t.out" 2>&1 & tp=$!
    i=0; until grep -q bereit "$T/t.out" 2>/dev/null; do i=$((i + 1)); [ $i -gt 50 ] && break; sleep 0.1; done
    a=$(date +%s)
    BOSKOOP_WISCHEN_TEST=1 timeout 30 "$T/wischen" links 2>"$T/w.log"; rc=$?
    dauer=$(($(date +%s) - a))
    kill $tp 2>/dev/null; wait $tp 2>/dev/null
    if [ $rc -ne 124 ] && [ $dauer -le "$3" ]; then echo "  ok      $1 (Ende nach $dauer s)"
    else echo "  FEHLER  $1: haengt (Ende-Code $rc nach $dauer s)"; FEHLER=1; fi
    grep -q "losgelassen bei 30" "$T/w.log" || { echo "  FEHLER  $1: die Geste kam nicht an"; FEHLER=1; }
}
fall "Touchegg stirbt mitten in der Geste" stirbt 5
fall "Touchegg schweigt mitten in der Geste" schweigt 16

# Touchegg haengt: der Socket nimmt Verbindungen an, antwortet aber nie (Dienst verklemmt). Wischen per Taste muss
# trotzdem gleich wechseln, statt bei der Anmeldung ewig zu warten.
python3 -I -c 'import socket, time
s = socket.socket(socket.AF_UNIX); s.bind("\0touchegg"); s.listen(8); print("bereit", flush=True); time.sleep(120)' \
    > "$T/t.out" 2>&1 & tp=$!
i=0; until grep -q bereit "$T/t.out" 2>/dev/null; do i=$((i + 1)); [ $i -gt 50 ] && break; sleep 0.1; done
a=$(date +%s)
BOSKOOP_WISCHEN_TEST=1 timeout 15 "$T/wischen" links 2>"$T/w.log"; rc=$?
dauer=$(($(date +%s) - a)); kill $tp 2>/dev/null; wait $tp 2>/dev/null
if [ $rc -ne 124 ] && [ $dauer -le 5 ]; then echo "  ok      Touchegg haengt: Wischen geht trotzdem (Ende nach $dauer s)"
else echo "  FEHLER  Touchegg haengt: Wischen haengt mit (Ende-Code $rc nach $dauer s)"; FEHLER=1; fi

[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
