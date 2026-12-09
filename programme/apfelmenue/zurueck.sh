#!/bin/sh
# Apfel-Menue wieder durch das Whisker-Menue ersetzen (alle Konten). Aufruf: sudo sh zurueck.sh
D=$(dirname "$(readlink -f "$0")")
sh "$D/einrichten.sh" aus || exit 1
rm -f /usr/share/applications/boskoop-programme.desktop /etc/xdg/autostart/boskoop-apfelmenue.desktop
echo "Fertig. Oben links ist wieder das Whisker-Menü."
