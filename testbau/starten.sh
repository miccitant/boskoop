#!/bin/sh
# Testfassung des Fenstermanagers starten (⌘Tab: Q beendet, H blendet aus). Kein sudo noetig.
# Rueckgaengig: sh zurueck.sh (startet wieder den installierten /usr/bin/xfwm4)
D=$(cd "$(dirname "$0")" && pwd)
chmod +x "$D/xfwm4-test2"
PP=$(pgrep -u "$(id -u)" -x xfce4-panel | head -n1)
SM=$(tr '\0' '\n' < /proc/$PP/environ 2>/dev/null | sed -n 's/^SESSION_MANAGER=//p')
SESSION_MANAGER="$SM" setsid "$D/xfwm4-test2" --replace >/dev/null 2>&1 &
sleep 2; pgrep -af xfwm4
