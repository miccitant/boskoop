#!/bin/sh
# Menue oben ohne Abstuerze, fuer schon installierte Systeme (das ISO bringt es mit).
# Baut das Menue-Modul (xfce4-appmenu-plugin) einmal mit der Korrektur (2-5 Minuten) und meldet es
# bei der boskoop-Wache an, die es nach Updates wieder anpasst. Danach startet die Leiste neu.
#   sudo sh einrichten.sh        Rueckgaengig: sudo sh zurueck.sh
set -e
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
D=$(cd "$(dirname "$0")" && pwd)
P=$(cd "$D/.." && pwd)          # Ordner "programme"
K=/etc/boskoop/wache.conf
an() { if grep -qs '^appmenu=' $K; then sed -i 's/^appmenu=.*/appmenu=an/' $K; elif [ -f $K ]; then echo appmenu=an >> $K; fi; }
an
echo "== Wache einrichten und Menue-Modul bauen (dauert ein paar Minuten) ..."
sh "$P/updatefest/einrichten.sh"
if ! dpkg-query -W -f='${Version}' xfce4-appmenu-plugin 2>/dev/null | grep -q '+fest'; then
    an; /usr/local/sbin/boskoop-wache || true
fi
if dpkg-query -W -f='${Version}' xfce4-appmenu-plugin 2>/dev/null | grep -q '+fest'; then
    echo "Menue oben mit Absturz-Korrektur: ok ($(dpkg-query -W -f='${Version}' xfce4-appmenu-plugin))"
    echo "Wirkt nach dem naechsten Anmelden (oder sofort, wenn das Menue das naechste Mal neu startet)."
else
    echo "Das Menue-Modul liess sich nicht bauen. Details: /var/log/boskoop-wache.log"; exit 1
fi
