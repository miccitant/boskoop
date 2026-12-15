#!/bin/sh
# Wieder das normale Schreibtisch-Programm von Ubuntu (Klick auf den Schreibtisch tut nichts).
# Nur fuer ein Konto abschalten geht auch ohne sudo: touch ~/.config/boskoop/kein-schreibtisch-klick
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
sed -i 's/^xfdesktop=.*/xfdesktop=aus/' /etc/boskoop/wache.conf 2>/dev/null
v=$(dpkg-query -W -f='${Version}' xfdesktop4 2>/dev/null | sed -E 's/\+klick[0-9]*$//')
apt-get install -y -q --allow-downgrades "xfdesktop4=$v" "xfdesktop4-data=$v" && echo "Normales Schreibtisch-Programm installiert. Wirkt nach dem nächsten Anmelden."
