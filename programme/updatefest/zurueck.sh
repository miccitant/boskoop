#!/bin/sh
# boskoop-Wache entfernen. Die Anpassungen selbst bleiben, werden aber nicht mehr bewacht.
# Start:  sudo sh zurueck.sh
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
systemctl disable --now boskoop-wache.timer 2>/dev/null
rm -f /etc/apt/apt.conf.d/99boskoop-wache /usr/local/sbin/boskoop-wache \
      /etc/systemd/system/boskoop-wache.service /etc/systemd/system/boskoop-wache.timer
rm -rf /usr/local/share/boskoop/wache /var/lib/boskoop/wache /etc/boskoop/geschuetzt
rm -f /etc/boskoop/wache.conf
systemctl daemon-reload
echo "Wache entfernt. (Die Zeile --keep-configuration in /etc/mintupdate-automatic-upgrades.conf bleibt, sie schadet nicht.)"
