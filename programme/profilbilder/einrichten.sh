#!/bin/sh
# Profilbilder zur Auswahl (Systemeinstellungen -> Konto) fuer alle Konten.
#   sudo sh einrichten.sh        Rueckgaengig: sudo rm -r /usr/share/boskoop/profilbilder
D=$(dirname "$(readlink -f "$0")")
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
rm -rf /usr/share/boskoop/profilbilder
mkdir -p /usr/share/boskoop/profilbilder
install -m644 "$D"/bilder/*.svg /usr/share/boskoop/profilbilder/
echo "Fertig: Systemeinstellungen, oben auf deinen Namen, dann auf das Bild klicken."
