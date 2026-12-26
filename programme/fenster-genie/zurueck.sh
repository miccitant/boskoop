#!/bin/sh
# Wieder der normale Fenstermanager (xfwm4 von Ubuntu) ohne Genie-Effekt und mit normalem gruenem Knopf.
# Nur den Genie-Effekt beim Ablegen abschalten (ein Konto): Datei ~/.config/boskoop/ablegen-ohne-genie anlegen.
# Alle Fenster-Bewegungen ("Bewegung reduzieren"): ~/.config/boskoop/kein-genie.
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
sed -i 's/^xfwm4=.*/xfwm4=aus/' /etc/boskoop/wache.conf 2>/dev/null
v=$(dpkg-query -W -f='${Version}' xfwm4 2>/dev/null | sed -E 's/\+genie[0-9]*$//')
apt-get install -y -q --allow-downgrades "xfwm4=$v" && echo "Normaler Fenstermanager installiert. Wirkt nach dem nächsten Anmelden."
