#!/bin/sh
# Mac-Lieblinge wieder ausschalten (alle Konten). Die Programme bleiben installiert, stoeren aber nicht.
# Den Fenstermanager (Genie-Effekt) stellt programme/fenster-genie/zurueck.sh zurueck.
#   sudo sh zurueck.sh
D=$(cd "$(dirname "$0")" && pwd)
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
sh "$D/konten.sh" aus
rm -f /etc/xdg/autostart/boskoop-aufnahmepunkt.desktop /etc/xdg/autostart/boskoop-nachtschicht.desktop /etc/xdg/autostart/boskoop-diktat-taste.desktop \
      /etc/xdg/autostart/boskoop-zentrale-bereit.desktop
echo "Fertig. Genie-Effekt zurück: sudo sh $(cd "$D/.." && pwd)/fenster-genie/zurueck.sh"
