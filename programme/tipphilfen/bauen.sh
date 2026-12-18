#!/bin/sh
# Baut boskoop-tipphilfen nach ZIEL (Standard: /usr/local/bin).
# Braucht: gcc pkg-config libx11-dev libxi-dev libxtst-dev libcairo2-dev libatspi2.0-dev
set -e
D=$(cd "$(dirname "$0")" && pwd)
Z=${1:-/usr/local/bin}
mkdir -p "$Z"
cc -O2 -o "$Z/boskoop-tipphilfen" "$D/boskoop-tipphilfen.c" \
   $(pkg-config --cflags --libs x11 xi xtst xfixes cairo cairo-xlib atspi-2 glib-2.0 gobject-2.0) -lm
