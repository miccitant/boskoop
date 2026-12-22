#!/bin/sh
# Nimmt die Finder-Extras wieder heraus. Aufruf: sudo sh zurueck.sh
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
S=/usr/share/boskoop/finder-extras
sed -i '/=boskoop-auspacken.desktop$/d' /etc/xdg/mimeapps.list 2>/dev/null
[ -f $S/archiv-eintrag.sh ] && sh $S/archiv-eintrag.sh zurueck
for H in /home/*; do
    K=$(stat -c %U "$H" 2>/dev/null); [ -d "$H/.config/xfce4" ] || continue
    KID=$(id -u "$K" 2>/dev/null) || continue
    if pgrep -u "$K" -x xfconfd >/dev/null 2>&1 && [ -S /run/user/$KID/bus ]; then
        runuser -u "$K" -- env HOME="$H" DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KID/bus sh $S/konto.sh aus
    else
        runuser -u "$K" -- env HOME="$H" dbus-run-session -- sh $S/konto.sh aus >/dev/null 2>&1
    fi
done
[ -d /etc/skel/.config ] && python3 -I $S/konto.py /etc/skel/.config/Thunar/uca.xml \
    /etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/thunar.xml --weg
rm -f /etc/xdg/autostart/boskoop-finder-dienst.desktop
rm -f /usr/local/bin/boskoop-auspacken /usr/local/bin/boskoop-komprimieren \
      /usr/local/share/applications/boskoop-auspacken.desktop
rm -rf $S
update-desktop-database -q /usr/local/share/applications 2>/dev/null || true
echo "Finder-Extras entfernt."
