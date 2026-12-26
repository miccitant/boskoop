#!/bin/sh
# Apfel-Menue wieder durch das Whisker-Menue ersetzen (alle Konten). Aufruf: sudo sh zurueck.sh
D=$(dirname "$(readlink -f "$0")")
sh "$D/einrichten.sh" aus || exit 1
rm -f /usr/share/applications/boskoop-programme.desktop /etc/xdg/autostart/boskoop-apfelmenue.desktop
rm -f /etc/tmpfiles.d/boskoop-seriennummer.conf; chmod 0400 /sys/devices/virtual/dmi/id/product_serial 2>/dev/null
echo "Fertig. Oben links ist wieder das Whisker-Menü."
