#!/bin/sh
# Obstkorb geht sofort auf, fuer schon installierte Systeme (das ISO bringt es mit).
# Baut den Obstkorb (xfce4-appfinder) einmal mit der Aenderung (2-5 Minuten) und meldet es bei der
# boskoop-Wache an, die es nach Updates wieder anpasst.
#   sudo sh einrichten.sh        Rueckgaengig: sudo sh zurueck.sh
set -e
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
D=$(cd "$(dirname "$0")" && pwd)
P=$(cd "$D/.." && pwd)          # Ordner "programme"
K=/etc/boskoop/wache.conf
an() { if grep -qs '^appfinder=' $K; then sed -i 's/^appfinder=.*/appfinder=an/' $K; elif [ -f $K ]; then echo appfinder=an >> $K; fi; }
an
echo "== Wache einrichten und Obstkorb bauen (dauert ein paar Minuten) ..."
sh "$P/updatefest/einrichten.sh" >/dev/null
if ! dpkg-query -W -f='${Version}' xfce4-appfinder 2>/dev/null | grep -q '+sofort'; then
    an; /usr/local/sbin/boskoop-wache || true
fi
if dpkg-query -W -f='${Version}' xfce4-appfinder 2>/dev/null | grep -q '+sofort'; then
    echo "Obstkorb sofort: ok ($(dpkg-query -W -f='${Version}' xfce4-appfinder))"
    echo "Wirkt nach dem naechsten Anmelden."
else
    echo "Der Obstkorb liess sich nicht bauen. Details: /var/log/boskoop-wache.log"; exit 1
fi
