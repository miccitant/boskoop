#!/bin/sh
# Mac-Programme wieder entfernen: Namen, eigene Eintraege, Voreinstellungen. Die geladenen Programme
# (PDF Arranger, Xournal++, Shotwell, Sukapura) bleiben installiert.
#   sudo sh zurueck.sh
D=$(dirname "$(readlink -f "$0")")
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
sh "$D/konten.sh" aus
[ -x /usr/local/sbin/boskoop-mac-namen ] && /usr/local/sbin/boskoop-mac-namen --weg
[ -f /etc/skel/.config/Thunar/uca.xml ] && python3 -I "$D/pdf-aktionen.py" /etc/skel/.config/Thunar/uca.xml --weg
rm -f /usr/local/sbin/boskoop-mac-namen /usr/local/bin/boskoop-icloud /usr/share/applications/boskoop-kalender.desktop \
      /usr/share/applications/boskoop-kontakte.desktop /usr/share/applications/boskoop-icloud-*.desktop \
      /etc/apt/apt.conf.d/99boskoop-mac-namen /usr/lib/thunderbird/defaults/pref/boskoop.js \
      /usr/lib/libreoffice/share/registry/boskoop.xcd
[ -f /etc/xdg/mimeapps.list ] && sed -i -e '/^text\/calendar=thunderbird.desktop$/d' -e '/^application\/ics=thunderbird.desktop$/d' /etc/xdg/mimeapps.list
rm -rf /usr/share/boskoop/mac-programme
update-desktop-database -q /usr/share/applications /usr/local/share/applications 2>/dev/null || true
echo "Entfernt."
