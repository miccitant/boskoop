#!/bin/sh
# Mint- und Xfce-Hintergruende wieder zulassen (kommen mit dem naechsten Neu-Installieren der Pakete zurueck).
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
rm -f /etc/dpkg/dpkg.cfg.d/boskoop-hintergruende
# nur wirklich installierte Pakete: mit Muster nennt dpkg-query auch frueher entfernte oder nur bekannte ("un"),
# und "--reinstall" haette die dann neu installiert
for p in $(dpkg-query -W -f='${db:Status-Abbrev} ${Package}\n' 'mint-backgrounds*' mint-artwork xfdesktop4-data \
           2>/dev/null | awk '$1 == "ii" {print $2}'); do
    apt-get install --reinstall -y "$p" || true
done
echo "Fertig. Die boskoop-Bilder bleiben in /usr/share/backgrounds/boskoop."
