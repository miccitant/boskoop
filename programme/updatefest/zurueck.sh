#!/bin/sh
# boskoop-Wache entfernen. Die Anpassungen selbst bleiben, werden aber nicht mehr bewacht.
# Start:  sudo sh zurueck.sh
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
# erst den apt-Haken und den Zeitgeber weg (startet keine neue Wache mehr), dann eine laufende Wache zu Ende
# laufen lassen: nicht abbrechen (sie installiert evtl. gerade), aber auch nicht unter ihr die Dateien loeschen
rm -f /etc/apt/apt.conf.d/99boskoop-wache
systemctl disable --now boskoop-wache.timer 2>/dev/null
if [ -e /run/boskoop-wache.lock ] && ! flock -n /run/boskoop-wache.lock true; then
    echo "Die Wache arbeitet gerade, ich warte, bis sie fertig ist ..."
    flock /run/boskoop-wache.lock true
fi
rm -f /run/boskoop-wache.nochmal
rm -f /usr/local/sbin/boskoop-wache \
      /etc/systemd/system/boskoop-wache.service /etc/systemd/system/boskoop-wache.timer
rm -rf /usr/local/share/boskoop/wache /var/lib/boskoop/wache /etc/boskoop/geschuetzt
rm -f /etc/boskoop/wache.conf
systemctl daemon-reload
echo "Wache entfernt. (Die Zeile --keep-configuration in /etc/mintupdate-automatic-upgrades.conf bleibt, sie schadet nicht.)"
