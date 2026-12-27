#!/bin/sh
# Baut das X-Server-Modul: sh bauen.sh ZIELDATEI
# Braucht: gcc pkg-config xserver-xorg-dev
set -e
H=$(cd "$(dirname "$0")" && pwd)
gcc -shared -fPIC -O2 -Wall -Wno-attributes -o "${1:?Zieldatei fehlt}" "$H/boskoop-zeiger.c" $(pkg-config --cflags xorg-server) -lm
