#!/bin/sh
# Stellt den urspruenglichen Startbildschirm (Linux Mint) wieder her.  Start:  sudo sh zurueck.sh
set -e
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
T=/usr/share/plymouth/themes/boskoop
V=/var/lib/boskoop/startbild-vorher
update-alternatives --remove default.plymouth "$T/boskoop.plymouth" 2>/dev/null || true
if [ -s "$V" ] && [ -f "$(cat "$V")" ]; then update-alternatives --set default.plymouth "$(cat "$V")"
else update-alternatives --auto default.plymouth; fi
rm -f "$V"
[ -f /etc/plymouth/plymouthd.conf.vor-boskoop ] && mv /etc/plymouth/plymouthd.conf.vor-boskoop /etc/plymouth/plymouthd.conf
rm -rf "$T"
echo "Startbild wird zurueckgebaut, das dauert etwa eine Minute ..."
update-initramfs -u -k all
echo "Fertig. Beim naechsten Einschalten erscheint wieder das Linux-Mint-Logo."
