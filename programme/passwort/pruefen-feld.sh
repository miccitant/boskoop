#!/bin/sh
# Prueft das Passwortfeld von boskoop-passwort ohne polkit und ohne root (pruefen-feld.c), abgeschottet in
# eigenem Netz-Namensraum mit Xvfb: die laufende Sitzung merkt nichts.
#   sh programme/passwort/pruefen-feld.sh
H=$(cd "$(dirname "$0")" && pwd)
if [ -z "$FELD_IM_NAMENSRAUM" ]; then
    for w in Xvfb unshare xprop cc; do command -v $w >/dev/null || { echo "Braucht $w."; exit 2; }; done
    exec env FELD_IM_NAMENSRAUM=1 unshare -rn sh "$0" "$@"
fi
T=$(mktemp -d)
PIDS=
trap 'kill $PIDS 2>/dev/null; rm -rf "$T"' EXIT
# shellcheck disable=SC2046
cc -O1 -Wall -o "$T/pruefen" -I"$H" "$H/pruefen-feld.c" $(pkg-config --cflags --libs gtk+-3.0 polkit-agent-1 x11) || exit 1
Xvfb :81 -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 & PIDS="$PIDS $!"
export DISPLAY=:81 HOME=$T NO_AT_BRIDGE=1
i=0; until xprop -root >/dev/null 2>&1; do i=$((i + 1)); [ $i -gt 50 ] && { echo "Xvfb startet nicht"; exit 2; }; sleep 0.1; done
"$T/pruefen"
