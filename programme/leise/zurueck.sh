#!/bin/sh
# Energiemodus komplett entfernen (mit sudo) / remove the energy mode completely (with sudo)
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten. / Please run with sudo."; exit 1; }
systemctl disable --now leise-spiel.path leise.service leise-resume.service 2>/dev/null
/usr/local/bin/leise aus >/dev/null 2>&1
pkill -f /usr/local/bin/leise-leiste
rm -rf /etc/systemd/system/leise.service /etc/systemd/system/leise-resume.service /usr/local/bin/leise \
       /etc/systemd/system/leise-wechsel.service /etc/systemd/system/leise-spiel.path /usr/local/bin/leise-spiel /usr/local/sbin/leise-messen /usr/share/boskoop/leise-modelle.conf \
       /etc/udev/rules.d/60-leise-strom.rules /etc/tmpfiles.d/leise.conf /run/leise \
       /usr/local/bin/leise-power /usr/local/bin/leise-leiste /etc/leise.conf /var/lib/leise \
       /usr/share/polkit-1/actions/at.macfixer.leise.policy /usr/share/applications/leise-power.desktop \
       /etc/xdg/autostart/leise-leiste.desktop
[ -e /etc/mbpfan.conf.vor-leise ] && mv /etc/mbpfan.conf.vor-leise /etc/mbpfan.conf
systemctl daemon-reload; systemctl try-restart mbpfan
echo "Alles wie vorher / all back as before."
