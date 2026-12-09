#!/bin/sh
# Papierkorb wieder aus dem Dock nehmen (alle Konten).
D=$(dirname "$(readlink -f "$0")")
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
sh "$D/einrichten.sh" aus
MO=/usr/share/locale/de/LC_MESSAGES/plank.mo
if dpkg-divert --list "$MO" | grep -q boskoop; then
    rm -f "$MO"; dpkg-divert --package boskoop --rename --remove "$MO" >/dev/null
fi
rm -rf /usr/share/boskoop/papierkorb
