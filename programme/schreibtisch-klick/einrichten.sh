#!/bin/sh
# Klick auf den Schreibtisch zeigt ihn wie am Mac, fuer schon installierte Systeme (das ISO bringt es mit).
# Baut das Schreibtisch-Programm (xfdesktop4) einmal mit der Aenderung (2-5 Minuten) und meldet es bei der
# boskoop-Wache an, die es nach Updates wieder anpasst.
#   sudo sh einrichten.sh        Rueckgaengig: sudo sh zurueck.sh
set -e
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
D=$(cd "$(dirname "$0")" && pwd)
P=$(cd "$D/.." && pwd)          # Ordner "programme"
K=/etc/boskoop/wache.conf
an() { if grep -qs '^xfdesktop=' $K; then sed -i 's/^xfdesktop=.*/xfdesktop=an/' $K; elif [ -f $K ]; then echo xfdesktop=an >> $K; fi; }
an
echo "== Wache einrichten und Schreibtisch-Programm bauen (dauert ein paar Minuten) ..."
sh "$P/updatefest/einrichten.sh" >/dev/null
if ! dpkg-query -W -f='${Version}' xfdesktop4 2>/dev/null | grep -q '+klick'; then
    an; /usr/local/sbin/boskoop-wache || true
fi
if dpkg-query -W -f='${Version}' xfdesktop4 2>/dev/null | grep -q '+klick'; then
    echo "Schreibtisch mit Klick wie am Mac: ok ($(dpkg-query -W -f='${Version}' xfdesktop4))"
    echo "Wirkt nach dem naechsten Anmelden."
else
    echo "Das Schreibtisch-Programm liess sich nicht bauen. Details: /var/log/boskoop-wache.log"; exit 1
fi
