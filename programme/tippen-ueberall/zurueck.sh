#!/bin/sh
# Wieder das normale libinput von Ubuntu (Tippen im unteren Streifen des Trackpads klickt dann nicht).
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
sed -i 's/^tippen=.*/tippen=aus/' /etc/boskoop/wache.conf 2>/dev/null
/usr/local/sbin/boskoop-wache >/dev/null 2>&1 || true     # boskoop-Fassung aus der Paketquelle nicht mehr nehmen
v=$(dpkg-query -W -f='${Version}' libinput10 2>/dev/null | sed -E 's/\+tippen[0-9]*$//')
pk=""; for p in libinput10 libinput-bin libinput-tools libinput-dev; do
    dpkg-query -W -f='${db:Status-Status}' $p 2>/dev/null | grep -q '^installed$' && pk="$pk $p=$v"; done
apt-get install -y -q --allow-downgrades $pk && echo "Normales libinput installiert. Wirkt nach dem nächsten Anmelden."
