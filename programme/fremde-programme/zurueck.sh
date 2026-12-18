#!/bin/sh
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
sed -i '/=boskoop-\(fremdes-programm\|appimage\|flatpak\|installieren\).desktop$/d' /etc/xdg/mimeapps.list 2>/dev/null
rm -f /usr/local/bin/boskoop-fremdes-programm /usr/local/bin/boskoop-appimage /usr/local/bin/boskoop-flatpak /usr/local/bin/boskoop-installieren /usr/local/share/applications/boskoop-installieren.desktop /usr/lib/systemd/user/boskoop-downloads.path /usr/lib/systemd/user/boskoop-downloads.service /etc/xdg/autostart/boskoop-downloads-wache.desktop /usr/local/share/applications/boskoop-flatpak.desktop /usr/local/share/applications/boskoop-appimage.desktop /usr/local/share/applications/boskoop-fremdes-programm.desktop \
      /usr/share/boskoop/mimeapps/fremde-programme.list
update-desktop-database -q /usr/local/share/applications 2>/dev/null || true
echo "Rückgängig gemacht."
