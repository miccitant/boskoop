#!/bin/sh
# Wieder das normale Dock (Plank von Ubuntu) ohne Stapel. Die Einstellungen der Stapel
# (~/.config/boskoop/stapel.ini) bleiben liegen und schaden nicht.
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
sed -i 's/^plank=.*/plank=aus/' /etc/boskoop/wache.conf 2>/dev/null
v=$(dpkg-query -W -f='${Version}' plank 2>/dev/null | sed -E 's/\+stapel[0-9]*$//')
pk=""; for p in plank libplank1 libplank-common; do dpkg -s $p >/dev/null 2>&1 && pk="$pk $p=$v"; done
[ -n "$pk" ] || { echo "Plank ist nicht installiert, es gibt nichts zurückzunehmen."; exit 0; }
apt-get install -y -q --allow-downgrades $pk && echo "Normales Dock installiert. Wirkt nach dem nächsten Anmelden."
