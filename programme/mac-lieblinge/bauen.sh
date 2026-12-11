#!/bin/sh
# Baut die kleinen C-Programme der Mac-Lieblinge nach ZIEL (Standard: /usr/local/bin).
#   sh bauen.sh [ZIEL]
# Braucht: gcc pkg-config libgtk-3-dev libcairo2-dev libx11-dev libxrandr-dev libxtst-dev libatspi2.0-dev
set -e
D=$(cd "$(dirname "$0")" && pwd)
Z=${1:-/usr/local/bin}
mkdir -p "$Z"
G=$(pkg-config --cflags --libs gtk+-3.0)
cc -O2 -o "$Z/boskoop-nachtschicht" "$D/nachtschicht/boskoop-nachtschicht.c" -lX11 -lXrandr -lm
cc -O2 -o "$Z/boskoop-fensterwechsel" "$D/fensterwechsel/boskoop-fensterwechsel.c" -lX11
cc -O2 -o "$Z/boskoop-diktat-taste" "$D/diktat/boskoop-diktat-taste.c"
cc -O2 -I"$D/zentrale" -o "$Z/boskoop-kontrollzentrum" "$D/zentrale/boskoop-kontrollzentrum.c" $G -lm
cc -O2 -I"$D/zentrale" -o "$Z/boskoop-mitteilungen" "$D/zentrale/boskoop-mitteilungen.c" $G -lm
cc -O2 -o "$Z/boskoop-emoji" "$D/emoji/boskoop-emoji.c" $G $(pkg-config --cflags --libs x11 xtst atspi-2)
cc -O2 -o "$Z/boskoop-hud" "$D/hud/boskoop-hud.c" $(pkg-config --cflags --libs x11 xrandr cairo cairo-xlib gio-2.0) -lm
