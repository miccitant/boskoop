#!/bin/sh
# Mac-Gewohnheiten wieder entfernen (Tasten, Gesten, aktive Ecken, Spotlight, Uebersicht, Time-Machine-Name).
# LocalSend und der Finder (Thunar) bleiben; Thunar ohne boskoop-uebersicht verhaelt sich wie vorher.
#   sudo sh zurueck.sh
D=$(dirname "$(readlink -f "$0")")
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
sh "$D/konten.sh" aus
pkill -x boskoop-ecken 2>/dev/null
pkill -x boskoop-vollbild-raum 2>/dev/null
pkill -x boskoop-miniatur 2>/dev/null
rm -f /usr/local/bin/boskoop-spotlight /usr/local/bin/boskoop-spotlight-fenster /etc/xdg/autostart/boskoop-spotlight.desktop \
      /usr/local/bin/boskoop-uebersicht /usr/local/bin/boskoop-bildschirmfoto \
      /usr/local/bin/boskoop-aufnahme /usr/local/bin/boskoop-markieren \
      /usr/local/bin/boskoop-mission-control /usr/local/bin/boskoop-ecken /usr/local/bin/boskoop-mission /usr/local/bin/boskoop-wischen /usr/local/bin/boskoop-auswahl /usr/local/bin/boskoop-miniatur /usr/local/bin/boskoop-ecken-einstellen \
      /etc/xdg/autostart/boskoop-ecken.desktop /etc/xdg/autostart/boskoop-miniatur.desktop \
      /usr/local/bin/boskoop-vollbild-raum /etc/xdg/autostart/boskoop-vollbild-raum.desktop /etc/xdg/boskoop/ecken.conf \
      /usr/share/applications/boskoop-ecken-einstellen.desktop /usr/share/applications/mission-control.desktop \
      /usr/share/applications/boskoop-spotlight.desktop /usr/local/share/applications/timeshift-gtk.desktop \
      /etc/skel/.config/touchegg/touchegg.conf
rm -rf /usr/share/boskoop/mac-gewohnheiten
echo "Entfernt."
