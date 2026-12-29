#!/bin/sh
# Baut die kleinen C-Programme der Mac-Lieblinge nach ZIEL (Standard: /usr/local/bin).
#   sh bauen.sh [ZIEL]
# Braucht: gcc pkg-config libpulse-dev libgtk-3-dev libcairo2-dev libx11-dev libxrandr-dev libxtst-dev libatspi2.0-dev
set -e
D=$(cd "$(dirname "$0")" && pwd)
Z=${1:-/usr/local/bin}
mkdir -p "$Z"
G=$(pkg-config --cflags --libs gtk+-3.0 x11)
cc -O2 -o "$Z/boskoop-nachtschicht" "$D/nachtschicht/boskoop-nachtschicht.c" -lX11 -lXrandr -lm
cc -O2 -o "$Z/boskoop-fensterwechsel" "$D/fensterwechsel/boskoop-fensterwechsel.c" -lX11
cc -O2 -o "$Z/boskoop-diktat-taste" "$D/diktat/boskoop-diktat-taste.c"
# Kontrollzentrum und Mitteilungen: das GTK-Programm heisst ...-fenster, davor ein kleines Startskript, das ein
# im Hintergrund bereitstehendes Fenster per D-Bus oeffnet (boskoop-zentrale-bereit)
cc -O2 -I"$D/zentrale" -o "$Z/boskoop-kontrollzentrum-fenster" "$D/zentrale/boskoop-kontrollzentrum.c" $G -lm
cc -O2 -I"$D/zentrale" -o "$Z/boskoop-mitteilungen-fenster" "$D/zentrale/boskoop-mitteilungen.c" $G -lm
install -m755 "$D/zentrale/boskoop-kontrollzentrum.sh" "$Z/boskoop-kontrollzentrum"
install -m755 "$D/zentrale/boskoop-mitteilungen.sh" "$Z/boskoop-mitteilungen"
install -m755 "$D/zentrale/boskoop-zentrale-bereit" "$Z/boskoop-zentrale-bereit"
# Punkt fuer Kamera/Mikrofon am Kontrollzentrum (laeuft je Konto, ohne GTK)
cc -O2 -o "$Z/boskoop-aufnahmepunkt" "$D/zentrale/boskoop-aufnahmepunkt.c" $(pkg-config --cflags --libs gio-2.0 libpulse-mainloop-glib)
# Fenster eines Programms nach vorn holen (Kontrollzentrum, Menues oben rechts): nur Xlib
cc -O2 -o "$Z/boskoop-nach-vorn" "$D/vorne/boskoop-nach-vorn.c" -lX11
# Uhr in der Menueleiste: nur C-Bibliothek, die Leiste ruft sie alle 2 s auf
cc -O2 -o "$Z/boskoop-uhr" "$D/uhr/boskoop-uhr.c"
cc -O2 -o "$Z/boskoop-emoji" "$D/emoji/boskoop-emoji.c" $G $(pkg-config --cflags --libs x11 xtst atspi-2)
cc -O2 -o "$Z/boskoop-hud" "$D/hud/boskoop-hud.c" $(pkg-config --cflags --libs x11 xrandr cairo cairo-xlib gio-2.0) -lXtst -lm
