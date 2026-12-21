#!/bin/sh
# Prueft, dass Heisse Ecken (boskoop-ecken) und Vollbild-Raum (boskoop-vollbild-raum) X-Fehler und einen
# Neustart des Fenstermanagers ueberstehen.  Ohne root, eigenes Xvfb im eigenen Netz-Namensraum:
#   sh programme/mac-gewohnheiten/mission-control/pruefen-x-fehler.sh
# Fall 1: Zeiger oben am Rand, das "aktive Fenster" ist schon geschlossen  -> Ecken muss weiterlaufen
#         (vorher: BadWindow, Programm beendet, Heisse Ecken bis zur naechsten Anmeldung weg).
# Fall 2: Fensterliste kurz leer (Fenstermanager startet neu)            -> Vollbild-Raum entfernt keinen
#         Schreibtisch (vorher: alle Vollbild-Schreibtische abgebaut, waehrend keiner sie verwaltet).
H=$(cd "$(dirname "$0")" && pwd)
if [ -z "$XFEHLER_IM_NAMENSRAUM" ]; then
    command -v Xvfb >/dev/null && command -v unshare >/dev/null && command -v xprop >/dev/null \
        || { echo "Braucht Xvfb, unshare und xprop."; exit 2; }
    exec env XFEHLER_IM_NAMENSRAUM=1 unshare -rn sh "$0" "$@"
fi
T=$(mktemp -d)
PIDS=
trap 'kill $PIDS 2>/dev/null; rm -rf "$T"' EXIT
FEHLER=0
# so gebaut wie in mac-gewohnheiten/einrichten.sh
# shellcheck disable=SC2046
cc -O2 -o "$T/ecken" "$H/boskoop-ecken.c" $(pkg-config --cflags --libs cairo) -lX11 -lXi -lXrandr -lXfixes -lm || exit 1
cc -O2 -o "$T/vollbild-raum" "$H/boskoop-vollbild-raum.c" -lX11 -lXrandr || exit 1
cat > "$T/helfer.c" <<'EOF'
/* zeiger X Y: Zeiger per XTest bewegen.  aktiv ID: _NET_ACTIVE_WINDOW setzen.  wm: nimmt wie ein Fenstermanager Bitten an die Wurzel entgegen und
 * schreibt ihren Namen auf. */
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/extensions/XTest.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main (int argc, char **argv) { Display *d = XOpenDisplay (NULL); if (!d || argc < 2) return 1;
  Window r = DefaultRootWindow (d);
  if (strcmp (argv[1], "zeiger") == 0) {
    XTestFakeMotionEvent (d, -1, atoi (argv[2]), atoi (argv[3]), CurrentTime); XSync (d, False); return 0; }
  if (strcmp (argv[1], "aktiv") == 0) { Window w = strtoul (argv[2], NULL, 0);
    XChangeProperty (d, r, XInternAtom (d, "_NET_ACTIVE_WINDOW", False), XA_WINDOW, 32, PropModeReplace, (unsigned char *) &w, 1);
    XSync (d, False); return 0; }
  XSelectInput (d, r, SubstructureRedirectMask); XSync (d, False); printf ("bereit\n"); fflush (stdout);
  for (;;) { XEvent e; XNextEvent (d, &e);
    if (e.type == ClientMessage) { char *n = XGetAtomName (d, e.xclient.message_type); printf ("%s\n", n); fflush (stdout); XFree (n); } } }
EOF
cc -o "$T/helfer" "$T/helfer.c" -lX11 -lXtst || exit 1
Xvfb :81 -screen 0 800x600x24 -nolisten tcp -noreset >/dev/null 2>&1 & PIDS="$PIDS $!"
export DISPLAY=:81 HOME="$T" XDG_RUNTIME_DIR="$T" XDG_CONFIG_HOME="$T/config"
i=0; until xprop -root >/dev/null 2>&1; do i=$((i + 1)); [ $i -gt 50 ] && { echo "Xvfb startet nicht"; exit 2; }; sleep 0.1; done

# Fall 1
"$T/helfer" aktiv 0x7654321   # gibt es nicht (schon zu)
"$T/ecken" 2>"$T/ecken.log" & E=$!; PIDS="$PIDS $E"
sleep 1
for x in 400 401 402 403 404 405; do "$T/helfer" zeiger $x 0; sleep 0.4; done
sleep 1
if kill -0 $E 2>/dev/null; then echo "  ok      Heisse Ecken laufen nach X-Fehler weiter"
else echo "  FEHLER  Heisse Ecken beendet ($(grep -m1 'X Error' "$T/ecken.log"))"; FEHLER=1; fi

# Fall 2
"$T/helfer" wm > "$T/wm.out" & PIDS="$PIDS $!"
i=0; until grep -q bereit "$T/wm.out" 2>/dev/null; do i=$((i + 1)); [ $i -gt 50 ] && break; sleep 0.1; done
xprop -root -f _NET_NUMBER_OF_DESKTOPS 32c -set _NET_NUMBER_OF_DESKTOPS 2
xprop -root -f _NET_CURRENT_DESKTOP 32c -set _NET_CURRENT_DESKTOP 0
cat > "$T/fenster.c" <<'EOF'
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <stdio.h>
#include <unistd.h>
int main (void) { Display *d = XOpenDisplay (NULL); if (!d) return 1;
  Window r = DefaultRootWindow (d), w = XCreateSimpleWindow (d, r, 0, 0, 800, 600, 0, 0, 0);
  Atom voll = XInternAtom (d, "_NET_WM_STATE_FULLSCREEN", False); long eins = 1;
  XChangeProperty (d, w, XInternAtom (d, "_NET_WM_STATE", False), XA_ATOM, 32, PropModeReplace, (unsigned char *) &voll, 1);
  XChangeProperty (d, w, XInternAtom (d, "_NET_WM_DESKTOP", False), XA_CARDINAL, 32, PropModeReplace, (unsigned char *) &eins, 1);
  XChangeProperty (d, w, XInternAtom (d, "_BOSKOOP_VOLLBILD_RAUM", False), XA_CARDINAL, 32, PropModeReplace, (unsigned char *) &eins, 1);
  XChangeProperty (d, r, XInternAtom (d, "_NET_CLIENT_LIST", False), XA_WINDOW, 32, PropModeReplace, (unsigned char *) &w, 1);
  XSync (d, False); printf ("bereit\n"); fflush (stdout); for (;;) pause (); }
EOF
cc -o "$T/fenster" "$T/fenster.c" -lX11 || exit 1
"$T/fenster" > "$T/f.out" & PIDS="$PIDS $!"
i=0; until grep -q bereit "$T/f.out" 2>/dev/null; do i=$((i + 1)); [ $i -gt 50 ] && break; sleep 0.1; done
"$T/vollbild-raum" 2>"$T/vr.log" & PIDS="$PIDS $!"
sleep 1
xprop -root -remove _NET_CLIENT_LIST     # Fenstermanager weg
sleep 1
if grep -q _NET_NUMBER_OF_DESKTOPS "$T/wm.out"; then
    echo "  FEHLER  Vollbild-Raum entfernt bei leerer Fensterliste einen Schreibtisch"; FEHLER=1
else echo "  ok      Vollbild-Raum laesst die Schreibtische bei leerer Fensterliste in Ruhe"; fi

[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
