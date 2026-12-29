#!/bin/sh
# Baut das GTK-Modul und prueft ⌥ in Menues in einem eigenen Xvfb. Braucht gcc, libgtk-3-dev, xvfb, xdotool, python3-gi.
#   sh programme/mac-kuerzel/pruefen-alt.sh [BILD.png]
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); X=
trap 'kill $X 2>/dev/null; rm -rf "$T"' EXIT
gcc -Wall -shared -fPIC -O2 -o "$T/libmac-kuerzel.so" "$H/mac-kuerzel.c" $(pkg-config --cflags --libs gtk+-3.0) -lm || exit 1
Xvfb :85 -screen 0 1140x700x24 >/dev/null 2>&1 & X=$!
sleep 1
export HOME=$T DISPLAY=:85 NO_AT_BRIDGE=1 GTK_MODULES=$T/libmac-kuerzel.so
setxkbmap us mac -option lv3:ralt_switch 2>/dev/null
${PYTHON:-/usr/bin/python3} -I "$H/pruefen-alt.py" "$@" && echo "Alles in Ordnung." || { echo "Es gab Fehler."; exit 1; }
