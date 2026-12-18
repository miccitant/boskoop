#!/bin/sh
# Mac- und Windows-Programme (.dmg, .pkg, .exe, .msi): Doppelklick erklaert, dass sie unter Linux nicht laufen,
# und bietet die Linux-Version an. Fuer alle Konten.   sudo sh einrichten.sh   Rueckgaengig: sudo sh zurueck.sh
# Im boskoop-Paket ist das schon drin (postinst traegt die Zuordnung in /etc/xdg/mimeapps.list ein).
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
D=$(cd "$(dirname "$0")" && pwd)
install -Dm755 "$D/boskoop-fremdes-programm" /usr/local/bin/boskoop-fremdes-programm
install -Dm644 "$D/boskoop-fremdes-programm.desktop" /usr/local/share/applications/boskoop-fremdes-programm.desktop
install -Dm755 "$D/boskoop-appimage" /usr/local/bin/boskoop-appimage
install -Dm755 "$D/boskoop-flatpak" /usr/local/bin/boskoop-flatpak
install -Dm644 "$D/boskoop-flatpak.desktop" /usr/local/share/applications/boskoop-flatpak.desktop
install -Dm755 "$D/boskoop-installieren" /usr/local/bin/boskoop-installieren
install -Dm644 "$D/boskoop-installieren.desktop" /usr/local/share/applications/boskoop-installieren.desktop
install -Dm644 "$D/boskoop-downloads.path" /usr/lib/systemd/user/boskoop-downloads.path
install -Dm644 "$D/boskoop-downloads.service" /usr/lib/systemd/user/boskoop-downloads.service
install -Dm644 "$D/boskoop-downloads-wache.desktop" /etc/xdg/autostart/boskoop-downloads-wache.desktop
install -Dm644 "$D/boskoop-appimage.desktop" /usr/local/share/applications/boskoop-appimage.desktop
install -Dm644 "$D/mimeapps.list" /usr/share/boskoop/mimeapps/fremde-programme.list
install -Dm644 "$D/boskoop_hinweis.py" /usr/share/boskoop/lib/boskoop_hinweis.py
update-desktop-database -q /usr/local/share/applications 2>/dev/null || true
M=/etc/xdg/mimeapps.list
[ -f $M ] || printf '[Default Applications]\n' > $M
grep -q '^\[Default Applications\]' $M || printf '[Default Applications]\n' >> $M
for z in $(grep '=' "$D/mimeapps.list"); do
    grep -q "^${z%%=*}=" $M || sed -i "/^\[Default Applications\]/a $z" $M
done
echo "Fertig. Doppelklick auf .dmg/.pkg/.exe/.msi zeigt die Linux-Version, .AppImage Flatpak, AppImage, .deb und Programm-Archive installiert ein Fenster."
