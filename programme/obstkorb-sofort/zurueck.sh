#!/bin/sh
# Wieder der normale Obstkorb von Ubuntu (xfce4-appfinder, geht nach etwa einer Sekunde auf).
# Nur fuer ein Konto abschalten geht auch ohne sudo: touch ~/.config/boskoop/obstkorb-nicht-bereithalten
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
sed -i 's/^appfinder=.*/appfinder=aus/' /etc/boskoop/wache.conf 2>/dev/null
v=$(dpkg-query -W -f='${Version}' xfce4-appfinder 2>/dev/null | sed -E 's/\+sofort[0-9]*$//')
apt-get install -y -q --allow-downgrades "xfce4-appfinder=$v" && echo "Normaler Obstkorb installiert. Wirkt nach dem nächsten Anmelden."
