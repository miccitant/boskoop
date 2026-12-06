#!/bin/sh
# Installiert Akku-Limit (Programm, App, Dienst) fuer Intel-MacBooks mit Apple-SMC. Mit sudo starten.
set -e
D=$(dirname "$(readlink -f "$0")")
[ -x "$D/smc-akku" ] || cc -O2 -o "$D/smc-akku" "$D/smc-akku.c"   # braucht: sudo apt install build-essential
[ -f /etc/akku-limit.conf ] || echo 80 > /etc/akku-limit.conf
install -m 755 "$D/smc-akku" /usr/local/bin/smc-akku
install -m 755 "$D/akku-limit-apply" /usr/local/bin/akku-limit-apply
install -m 755 "$D/akku-limit-gui" /usr/local/bin/akku-limit-gui
install -m 644 "$D/akku-limit.service" /etc/systemd/system/akku-limit.service
install -m 644 "$D/at.macfixer.akkulimit.policy" /usr/share/polkit-1/actions/at.macfixer.akkulimit.policy
install -m 644 "$D/akku-limit.desktop" /usr/share/applications/akku-limit.desktop
# Uebersetzungen der App (Englisch usw.)
python3 -I "$D/../../sprachen/mo-bauen.py" /usr/share/locale >/dev/null 2>&1 || true
systemctl daemon-reload
systemctl enable akku-limit.service
systemctl restart akku-limit.service
echo "Fertig. Akku-Limit ist jetzt im Menü."
