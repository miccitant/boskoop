#!/bin/sh
# Papierkorb wieder aus dem Dock nehmen (alle Konten).
D=$(dirname "$(readlink -f "$0")")
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
sh "$D/einrichten.sh" aus
rm -rf /usr/share/boskoop/papierkorb
