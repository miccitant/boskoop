#!/bin/sh
# Baut das GTK-Modul und prueft die Hinweisfenster in einem eigenen Xvfb. Braucht gcc, libgtk-3-dev, xvfb, python3-gi.
#   sh programme/mac-kuerzel/pruefen-dialog.sh [BILD.png]
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); X=
trap 'kill $X 2>/dev/null; rm -rf "$T"' EXIT
gcc -Wall -shared -fPIC -O2 -o "$T/libmac-kuerzel.so" "$H/mac-kuerzel.c" $(pkg-config --cflags --libs gtk+-3.0) -lm || exit 1
Xvfb :84 -screen 0 1140x700x24 >/dev/null 2>&1 & X=$!
sleep 1
HOME=$T DISPLAY=:84 NO_AT_BRIDGE=1 GTK_MODULES=$T/libmac-kuerzel.so ${PYTHON:-/usr/bin/python3} -I "$H/pruefen-dialog.py" "$@" \
    && echo "Alles in Ordnung." || { echo "Es gab Fehler."; exit 1; }
