#!/bin/sh
# Leise / Power einrichten (mit sudo, im Repo-Ordner): sudo sh programme/leise/install.sh
# Sets up Quiet / Power (run with sudo from the repo folder).
set -e
D=$(dirname "$(readlink -f "$0")")
[ -e /etc/mbpfan.conf ] && [ ! -e /etc/mbpfan.conf.vor-leise ] && cp /etc/mbpfan.conf /etc/mbpfan.conf.vor-leise
install -m 755 "$D/leise" /usr/local/bin/leise
install -m 755 "$D/leise-power" /usr/local/bin/leise-power
install -m 755 "$D/leise-leiste" /usr/local/bin/leise-leiste
[ -e /etc/leise.conf ] || install -m 644 "$D/leise.conf" /etc/leise.conf
install -m 644 "$D/leise.service" "$D/leise-resume.service" /etc/systemd/system/
install -m 644 "$D/at.macfixer.leise.policy" /usr/share/polkit-1/actions/
install -m 644 "$D/leise-power.desktop" /usr/share/applications/
install -m 644 "$D/leise-leiste.desktop" /etc/xdg/autostart/leise-leiste.desktop
python3 -I "$D/../../sprachen/mo-bauen.py" /usr/share/locale >/dev/null 2>&1 || true
systemctl daemon-reload
systemctl enable leise.service leise-resume.service
systemctl restart leise.service
/usr/local/bin/leise status
echo "Fertig / done. Menü: Einstellungen > Leise / Power · Menu: Settings > Quiet / Power"
