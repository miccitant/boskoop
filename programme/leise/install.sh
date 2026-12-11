#!/bin/sh
# Energiemodus Leise / Ausgewogen / Power einrichten (mit sudo, im Repo-Ordner): sudo sh programme/leise/install.sh
# Sets up the energy mode quiet / balanced / power (run with sudo from the repo folder).
set -e
D=$(dirname "$(readlink -f "$0")")
[ -e /etc/mbpfan.conf ] && [ ! -e /etc/mbpfan.conf.vor-leise ] && cp /etc/mbpfan.conf /etc/mbpfan.conf.vor-leise
install -m 755 "$D/leise" /usr/local/bin/leise
install -m 755 "$D/leise-power" /usr/local/bin/leise-power
install -m 755 "$D/leise-leiste" /usr/local/bin/leise-leiste
[ -e /etc/leise.conf ] || install -m 644 "$D/leise.conf" /etc/leise.conf
install -m 755 "$D/leise-spiel" /usr/local/bin/leise-spiel
install -m 755 "$D/leise-messen" /usr/local/sbin/leise-messen
install -D -m 644 "$D/leise-modelle.conf" /usr/share/boskoop/leise-modelle.conf
install -m 644 "$D/leise.service" "$D/leise-resume.service" "$D/leise-wechsel.service" "$D/leise-spiel.path" /etc/systemd/system/
install -m 644 "$D/60-leise-strom.rules" /etc/udev/rules.d/60-leise-strom.rules
install -m 644 "$D/leise.tmpfiles" /etc/tmpfiles.d/leise.conf
[ -e /etc/gamemode.ini ] || install -m 644 "$D/gamemode.ini" /etc/gamemode.ini
install -m 644 "$D/at.macfixer.leise.policy" /usr/share/polkit-1/actions/
install -m 644 "$D/leise-power.desktop" /usr/share/applications/
install -m 644 "$D/leise-leiste.desktop" /etc/xdg/autostart/leise-leiste.desktop
python3 -I "$D/../../sprachen/mo-bauen.py" /usr/share/locale >/dev/null 2>&1 || true
systemctl daemon-reload
systemd-tmpfiles --create /etc/tmpfiles.d/leise.conf 2>/dev/null || true
udevadm control --reload 2>/dev/null || true
systemctl enable leise.service leise-resume.service leise-spiel.path
systemctl restart leise.service
systemctl start leise-spiel.path
/usr/local/bin/leise status
echo "Fertig / done. Menü: Einstellungen > Energiemodus · Menu: Settings > Energy Mode"
