#!/bin/sh
# Baut das GTK-Modul und prueft in einem eigenen Xvfb, wann Rollbalken erscheinen.
# Braucht gcc, libgtk-3-dev, xvfb, xdotool, python3-gi.   sh programme/mac-kuerzel/pruefen-rollbalken.sh
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); X=
trap 'kill $X 2>/dev/null; rm -rf "$T"' EXIT
gcc -Wall -shared -fPIC -O2 -o "$T/libmac-kuerzel.so" "$H/mac-kuerzel.c" $(pkg-config --cflags --libs gtk+-3.0) -lm || exit 1
Xvfb :86 -screen 0 800x600x24 >/dev/null 2>&1 & X=$!
sleep 1
export HOME=$T XDG_CONFIG_HOME=$T/.config DISPLAY=:86 NO_AT_BRIDGE=1 GTK_OVERLAY_SCROLLING=1
P="${PYTHON:-/usr/bin/python3} -I $H/pruefen-rollbalken.py"; F=0
echo "Ohne Modul (so macht es GTK):"; $P --vorher || F=1
echo "Mit Modul:"; GTK_MODULES=$T/libmac-kuerzel.so $P || F=1
echo "Mit Modul, abgeschaltet:"; mkdir -p "$T/.config/boskoop"; : > "$T/.config/boskoop/rollbalken-wie-frueher"
GTK_MODULES=$T/libmac-kuerzel.so $P --vorher || F=1
[ $F = 0 ] && echo "Alles in Ordnung." || { echo "Es gab Fehler."; exit 1; }
