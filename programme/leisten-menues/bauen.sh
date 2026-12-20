#!/bin/sh
# Baut boskoops Leisten-Menues (Xfce-Leisten-Plugin) nach ZIEL.
#   sh bauen.sh ZIEL      -> ZIEL/libboskoop-leiste.so
# Braucht: gcc pkg-config libgtk-3-dev libpulse-dev libnm-dev libxfce4panel-2.0-dev
set -e
D=$(cd "$(dirname "$0")" && pwd)
Z=${1:?Zielordner fehlt}
mkdir -p "$Z"
cc -O2 -Wall -Wno-unused-function -shared -fPIC -o "$Z/libboskoop-leiste.so" "$D/leiste.c" \
    $(pkg-config --cflags --libs gtk+-3.0 x11 libpulse libpulse-mainloop-glib libnm libxfce4panel-2.0) -lm
