#!/bin/sh
# boskoop-Logo beim Hochfahren und Herunterfahren (statt "Linux Mint" mit Punkten).
# Start:  sudo sh einrichten.sh      Rueckgaengig:  sudo sh zurueck.sh
set -e
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
C=$(cd "$(dirname "$0")" && pwd)
T=/usr/share/plymouth/themes/boskoop
V=/var/lib/boskoop/startbild-vorher
mkdir -p /var/lib/boskoop
vorher=$(update-alternatives --query default.plymouth 2>/dev/null | sed -n 's/^Value: //p')
[ -n "$vorher" ] && [ "$vorher" != "$T/boskoop.plymouth" ] && echo "$vorher" > "$V"
rm -rf "$T"; install -d "$T"; install -m 644 "$C"/boskoop/* "$T"/
update-alternatives --install /usr/share/plymouth/themes/default.plymouth default.plymouth "$T/boskoop.plymouth" 150
update-alternatives --set default.plymouth "$T/boskoop.plymouth"
# Falls ein anderes Theme fest eingetragen ist, auf boskoop umstellen (Sicherung bleibt liegen)
if grep -qs '^Theme=' /etc/plymouth/plymouthd.conf; then
    [ -f /etc/plymouth/plymouthd.conf.vor-boskoop ] || cp /etc/plymouth/plymouthd.conf /etc/plymouth/plymouthd.conf.vor-boskoop
    sed -i 's/^Theme=.*/Theme=boskoop/' /etc/plymouth/plymouthd.conf
fi
echo "Startbild wird eingebaut, das dauert etwa eine Minute ..."
update-initramfs -u -k all
echo "Fertig. Beim naechsten Einschalten erscheint das boskoop-Logo."
