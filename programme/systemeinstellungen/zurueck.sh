#!/bin/sh
# Systemeinstellungen (boskoop-einstellungen) wieder entfernen.
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
rm -f /usr/local/bin/boskoop-einstellungen /usr/share/applications/boskoop-einstellungen.desktop \
      /usr/share/icons/hicolor/scalable/apps/boskoop-einstellungen.svg
update-desktop-database -q /usr/share/applications 2>/dev/null || true
echo "Entfernt. Das Apfel-Menü öffnet wieder die Xfce-Einstellungen."
