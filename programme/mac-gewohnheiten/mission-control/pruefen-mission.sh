#!/bin/sh
# Prueft boskoop-mission (Mission Control) ohne Trackpad und ohne die laufende Sitzung zu beruehren: eigener
# Netz-Namensraum (unshare -rn, kein root), darin ein Xvfb mit Composite und ein nachgebildetes Touchegg.
#   sh programme/mac-gewohnheiten/mission-control/pruefen-mission.sh
# Fall 1: Oeffnen per Geste, Touchegg stirbt mittendrin          -> Uebersicht muss gleich wieder zugehen.
# Fall 2: Oeffnen per Geste, Touchegg schweigt danach            -> nach ~10 s zu.
# Fall 3: offen, Schliessen-Geste, Touchegg stirbt mittendrin    -> Uebersicht muss wieder bedienbar sein.
# Fall 4: ein Fenster verschwindet, waehrend die Uebersicht offen ist -> kein Absturz durch X-Fehler.
# Vorher lief die Schleife, die den Fingern folgt, in 1-3 ewig: Vollbild ueber allem, Tastatur gegriffen.
H=$(cd "$(dirname "$0")" && pwd)
if [ -z "$MISSION_IM_NAMENSRAUM" ]; then
    command -v Xvfb >/dev/null && command -v unshare >/dev/null && command -v xprop >/dev/null \
        || { echo "Braucht Xvfb, unshare und xprop."; exit 2; }
    exec env MISSION_IM_NAMENSRAUM=1 unshare -rn sh "$0" "$@"
fi
T=$(mktemp -d)
PIDS=
trap 'kill $PIDS 2>/dev/null; rm -rf "$T"' EXIT
FEHLER=0
LIBS=$(pkg-config --cflags --libs x11 xcomposite xrender xfixes xext xrandr xdamage xft gio-2.0)
# shellcheck disable=SC2086
cc -O2 -o "$T/mission" "$H/boskoop-mission.c" $LIBS -lm || exit 1

# Fenstereffekte vortaeuschen (_NET_WM_CM_S0 besitzen) und ein Fenster, das auf Wunsch verschwindet
cat > "$T/cm.c" <<'EOF'
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/extensions/Xcomposite.h>
#include <stdio.h>
#include <unistd.h>
#include <signal.h>
static volatile int weg = 0;
static void sig (int s) { (void) s; weg = 1; }
int main (void) { Display *d = XOpenDisplay (NULL); if (!d) return 1;
  Window r = DefaultRootWindow (d);
  Window w = XCreateSimpleWindow (d, r, 0, 0, 1, 1, 0, 0, 0);
  XSetSelectionOwner (d, XInternAtom (d, "_NET_WM_CM_S0", False), w, CurrentTime);
  XCompositeRedirectSubwindows (d, r, CompositeRedirectManual);   /* wie ein echter Compositor */
  Window f = XCreateSimpleWindow (d, r, 100, 100, 300, 200, 0, 0, 0xffffff);
  long null = 0;
  XChangeProperty (d, f, XInternAtom (d, "_NET_WM_DESKTOP", False), XA_CARDINAL, 32, PropModeReplace, (unsigned char *) &null, 1);
  XMapWindow (d, f);
  XChangeProperty (d, r, XInternAtom (d, "_NET_CLIENT_LIST_STACKING", False), XA_WINDOW, 32, PropModeReplace, (unsigned char *) &f, 1);
  XChangeProperty (d, r, XInternAtom (d, "_NET_CLIENT_LIST", False), XA_WINDOW, 32, PropModeReplace, (unsigned char *) &f, 1);
  XSync (d, False); printf ("bereit\n"); fflush (stdout);
  signal (SIGUSR1, sig);
  for (;;) { if (weg) { XDestroyWindow (d, f); XSync (d, False); weg = 0; } usleep (20000); } }
EOF
cc -o "$T/cm" "$T/cm.c" -lX11 -lXcomposite || exit 1

# Touchegg nachgebildet.  Fall "stirbt"/"schweigt": eine Wischgeste mit 10 %, dann auflegen bzw. nichts mehr.
# Fall "zu-stirbt": Geste nach oben bis 60 % mit Ende (Uebersicht offen), nach 1 s Geste nach unten, auflegen.
cat > "$T/touchegg.py" <<'EOF'
import sys
from gi.repository import Gio, GLib
fall = sys.argv[1]
loop = GLib.MainLoop()
def neu(server, c):
    def sende(sig, richtung, prozent):
        c.emit_signal(None, "/io/github/joseexposito/Touchegg", "io.github.joseexposito.Touchegg",
                      sig, GLib.Variant("(uudiut)", (1, richtung, prozent, 3, 0, 0)))
    def auflegen():
        c.close_sync(None); return False
    def los():
        if fall == "zu-stirbt":
            sende("OnGestureUpdate", 1, 60.0); sende("OnGestureEnd", 1, 60.0)
            GLib.timeout_add(1500, lambda: (sende("OnGestureUpdate", 2, 10.0), False)[1])
            GLib.timeout_add(1800, auflegen)
        else:
            sende("OnGestureUpdate", 1, 10.0)
            if fall == "stirbt":
                GLib.timeout_add(300, auflegen)
        return False
    GLib.timeout_add(100, los)
    neu.c = c
    return True
s = Gio.DBusServer.new_sync("unix:abstract=touchegg", Gio.DBusServerFlags.AUTHENTICATION_ALLOW_ANONYMOUS,
                            Gio.dbus_generate_guid(), None, None)
s.connect("new-connection", neu)
s.start()
print("bereit", flush=True)
loop.run()
EOF

Xvfb :78 -screen 0 800x600x24 +extension Composite -nolisten tcp >/dev/null 2>&1 & PIDS="$PIDS $!"
export DISPLAY=:78 HOME="$T" XDG_RUNTIME_DIR="$T" XDG_CACHE_HOME="$T/cache"
i=0; until xprop -root >/dev/null 2>&1; do i=$((i + 1)); [ $i -gt 50 ] && { echo "Xvfb startet nicht"; exit 2; }; sleep 0.1; done
"$T/cm" > "$T/cm.out" & CM=$!; PIDS="$PIDS $CM"
i=0; until grep -q bereit "$T/cm.out" 2>/dev/null; do i=$((i + 1)); [ $i -gt 50 ] && break; sleep 0.1; done
xprop -root -f _NET_NUMBER_OF_DESKTOPS 32c -set _NET_NUMBER_OF_DESKTOPS 2
xprop -root -f _NET_CURRENT_DESKTOP 32c -set _NET_CURRENT_DESKTOP 0

touchegg() {
    python3 -I "$T/touchegg.py" "$1" > "$T/t.out" 2>&1 & tp=$!
    i=0; until grep -q bereit "$T/t.out" 2>/dev/null; do i=$((i + 1)); [ $i -gt 50 ] && break; sleep 0.1; done
}
zu_nach() {   # zu_nach NAME PID HOECHSTENS-SEKUNDEN: endet das Programm rechtzeitig?
    i=0; while kill -0 "$2" 2>/dev/null && [ $i -lt $(($3 * 10)) ]; do i=$((i + 1)); sleep 0.1; done
    if kill -0 "$2" 2>/dev/null; then echo "  FEHLER  $1: haengt"; FEHLER=1; kill -9 "$2" 2>/dev/null
    else wait "$2"; rc=$?
         if [ $rc = 0 ]; then echo "  ok      $1"; else echo "  FEHLER  $1: Ende-Code $rc"; FEHLER=1; fi; fi
    kill $tp 2>/dev/null; wait $tp 2>/dev/null
}

touchegg stirbt;  "$T/mission" --geste 2>>"${MLOG:-$T/m.log}" & M=$!; zu_nach "Touchegg stirbt beim Oeffnen" $M 5
touchegg schweigt; "$T/mission" --geste 2>>"${MLOG:-$T/m.log}" & M=$!; zu_nach "Touchegg schweigt beim Oeffnen" $M 16

touchegg zu-stirbt; "$T/mission" --geste 2>>"${MLOG:-$T/m.log}" & M=$!
sleep 4
"$T/mission" 2>>"${MLOG:-$T/m.log}"   # zweiter Aufruf (F3 nochmal) bittet die offene Uebersicht zu schliessen
zu_nach "Touchegg stirbt beim Schliessen, danach noch bedienbar" $M 4

"$T/mission" 2>>"${MLOG:-$T/m.log}" & M=$!
sleep 1.5
kill -USR1 $CM; sleep 0.5
xprop -root -f _NET_CURRENT_DESKTOP 32c -set _NET_CURRENT_DESKTOP 1; sleep 0.5   # Uebersicht sammelt neu
"$T/mission" 2>>"${MLOG:-$T/m.log}"
zu_nach "Fenster verschwindet bei offener Uebersicht" $M 4

# Touchegg haengt (Socket nimmt an, antwortet nie): F3 muss trotzdem oeffnen und sich wieder schliessen lassen
python3 -I -c 'import socket, time
s = socket.socket(socket.AF_UNIX); s.bind("\0touchegg"); s.listen(8); print("bereit", flush=True); time.sleep(120)' \
    > "$T/t.out" 2>&1 & tp=$!
i=0; until grep -q bereit "$T/t.out" 2>/dev/null; do i=$((i + 1)); [ $i -gt 50 ] && break; sleep 0.1; done
"$T/mission" 2>>"${MLOG:-$T/m.log}" & M=$!
sleep 2
timeout 5 "$T/mission" 2>>"${MLOG:-$T/m.log}"
zu_nach "Touchegg haengt: F3 oeffnet und schliesst trotzdem" $M 4

[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
