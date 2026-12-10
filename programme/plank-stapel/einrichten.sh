#!/bin/sh
# Ordner im Dock als Stapel wie am Mac, fuer schon installierte Systeme (das ISO bringt es mit).
# Baut das Dock (Plank) einmal mit der boskoop-Aenderung (auf alten Macs 5-15 Minuten) und
# meldet es bei der boskoop-Wache an, die es nach Updates wieder anpasst. Danach kommen die
# deutschen Texte und der Papierkorb dazu und das Dock startet in allen Konten neu.
#   sudo sh einrichten.sh        Rueckgaengig: sudo sh zurueck.sh
set -e
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
D=$(cd "$(dirname "$0")" && pwd)
P=$(cd "$D/.." && pwd)          # Ordner "programme"
K=/etc/boskoop/wache.conf
an() { if grep -qs '^plank=' $K; then sed -i 's/^plank=.*/plank=an/' $K; elif [ -f $K ]; then echo plank=an >> $K; fi; }
an
echo "== Wache einrichten und Dock bauen (dauert ein paar Minuten) ..."
sh "$P/updatefest/einrichten.sh"
# die Wache baut nur, wenn die installierte Fassung nicht die aktuelle boskoop-Fassung ist
an; /usr/local/sbin/boskoop-wache || true
if dpkg-query -W -f='${Version}' plank 2>/dev/null | grep -q '+stapel'; then
    echo "Dock mit Stapeln: ok ($(dpkg-query -W -f='${Version}' plank))"
else
    echo "Das Dock liess sich nicht bauen. Details: /var/log/boskoop-wache.log"; exit 1
fi
echo "== Deutsche Texte, Papierkorb, Dock neu starten ..."
sh "$P/papierkorb/einrichten.sh"
echo "Fertig. Ordner ins Dock ziehen (in eine Lücke, nicht auf ein Symbol), dann Klick oder Rechtsklick darauf."
