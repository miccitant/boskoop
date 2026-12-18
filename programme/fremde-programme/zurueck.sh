#!/bin/sh
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
sed -i '/=boskoop-\(fremdes-programm\|appimage\|flatpak\).desktop$/d' /etc/xdg/mimeapps.list 2>/dev/null
rm -f /usr/local/bin/boskoop-fremdes-programm /usr/local/bin/boskoop-appimage /usr/local/bin/boskoop-flatpak /usr/local/share/applications/boskoop-flatpak.desktop /usr/local/share/applications/boskoop-appimage.desktop /usr/local/share/applications/boskoop-fremdes-programm.desktop \
      /usr/share/boskoop/mimeapps/fremde-programme.list
update-desktop-database -q /usr/local/share/applications 2>/dev/null || true
echo "Rückgängig gemacht."
