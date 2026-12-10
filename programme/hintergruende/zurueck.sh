#!/bin/sh
# Mint- und Xfce-Hintergruende wieder zulassen (kommen mit dem naechsten Neu-Installieren der Pakete zurueck).
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
rm -f /etc/dpkg/dpkg.cfg.d/boskoop-hintergruende
for p in $(dpkg-query -W -f='${Package}\n' 'mint-backgrounds*' mint-artwork xfdesktop4-data 2>/dev/null); do
    apt-get install --reinstall -y "$p" || true
done
echo "Fertig. Die boskoop-Bilder bleiben in /usr/share/backgrounds/boskoop."
