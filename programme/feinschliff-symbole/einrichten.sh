#!/bin/sh
# Zweiter Symbolsatz "Feinschliff" zum Auswaehlen (Systemeinstellungen, Erscheinungsbild, Symbole).
#   sudo sh einrichten.sh     fuer alle Konten      sh einrichten.sh     nur im eigenen Konto
# Stellt nichts um: die Pixel-Symbole bleiben Standard. Rueckgaengig: zurueck.sh
set -e
D=$(dirname "$(readlink -f "$0")")
if [ "$(id -u)" = 0 ]; then
    Q=/usr/share/boskoop/feinschliff-symbole
    if [ "$D" != "$Q" ]; then
        rm -rf "$Q"; mkdir -p "$Q"
        cp -r "$D/symbole" "$D/thema-bauen.sh" "$D/einrichten.sh" "$D/zurueck.sh" "$Q/"
    fi
    Z=/usr/share/icons
else
    Z=$HOME/.local/share/icons
fi
mkdir -p "$Z"
sh "$D/thema-bauen.sh" "$Z"
touch "$Z"
echo "Fertig: Feinschliff steht in den Systemeinstellungen unter Erscheinungsbild zur Wahl."
