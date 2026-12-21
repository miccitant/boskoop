#!/bin/sh
# Prueft den spaeten Abbruch von Anfragen in boskoop-passwort (pruefen-abbruch.c), ohne polkit, ohne Bildschirm.
#   sh programme/passwort/pruefen-abbruch.sh
H=$(cd "$(dirname "$0")" && pwd)
command -v cc >/dev/null || { echo "Braucht cc."; exit 2; }
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
# shellcheck disable=SC2046
cc -O1 -Wall -o "$T/pruefen" -I"$H" "$H/pruefen-abbruch.c" $(pkg-config --cflags --libs gtk+-3.0 polkit-agent-1 x11) || exit 1
"$T/pruefen"
