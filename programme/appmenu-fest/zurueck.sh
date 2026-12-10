#!/bin/sh
# Wieder das normale Menue-Modul von Ubuntu (ohne Absturz-Korrektur).
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
sed -i 's/^appmenu=.*/appmenu=aus/' /etc/boskoop/wache.conf 2>/dev/null
v=$(dpkg-query -W -f='${Version}' xfce4-appmenu-plugin 2>/dev/null | sed -E 's/\+fest[0-9]*$//')
apt-get install -y -q --allow-downgrades "xfce4-appmenu-plugin=$v" && echo "Normales Menue-Modul installiert. Wirkt nach dem nächsten Anmelden."
