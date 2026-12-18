#!/bin/sh
# Testpaket "Roter Knopf wie am Mac" + deutlicher Dock-Punkt (boskoop PR). Start: sudo sh einrichten.sh
set -e
D=$(cd "$(dirname "$0")" && pwd)
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
apt-get install -y --allow-downgrades "$D"/xfwm4_*.deb "$D"/libplank-common_*.deb "$D"/libplank1_*.deb "$D"/plank_*.deb
install -Dm644 "$D/weiterlaufen.conf" /etc/xdg/boskoop/weiterlaufen.conf
# Fenstermanager und Dock im laufenden Konto neu starten (nicht, solange der Bildschirm gesperrt ist)
U=${SUDO_USER:-michael}
for pid in $(pgrep -u "$U" -x xfce4-session); do
  E=$(tr '\0' '\n' < /proc/$pid/environ | grep -E '^(DISPLAY|XAUTHORITY|DBUS_SESSION_BUS_ADDRESS|XDG_RUNTIME_DIR|HOME|PATH|UBUNTU_MENUPROXY|GTK_MODULES|LANG)=' | tr '\n' ' ')
  if env $E xfce4-screensaver-command -q 2>/dev/null | grep -qi "is active"; then
    echo "Bildschirm ist gesperrt: bitte ab- und wieder anmelden."; exit 0
  fi
  su "$U" -c "env $E sh -c 'setsid xfwm4 --replace >/dev/null 2>&1 & sleep 2; pkill -x plank; sleep 1; pgrep -f boskoop-dock >/dev/null || setsid plank >/dev/null 2>&1 &'"
done
echo "Fertig: roter Knopf bei Firefox, Mail und Musik schließt jetzt nur das Fenster."
