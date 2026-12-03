#!/bin/sh
# Erkennt beim Start eine eingebaute Apple-Tastatur und stellt das gewaehlte Layout
# auf die Mac-Variante um (z. B. Deutsch -> Deutsch (Macintosh)). Laeuft vor dem Anmeldebildschirm.
# Hat der Benutzer schon eine Variante gewaehlt, wird nichts geaendert.
F=/etc/default/keyboard
[ -f "$F" ] || exit 0
# eingebaute oder externe Apple-Tastatur (USB bis 2015, SPI beim 12" MacBook)
{ grep -A1 -i 'Vendor=05ac' /proc/bus/input/devices | grep -qi 'keyboard' || grep -qi 'Name=".*Apple.*Keyboard' /proc/bus/input/devices; } || exit 0
. "$F"
LAYOUT=${XKBLAYOUT%%,*}
[ -z "$LAYOUT" ] && LAYOUT=us
[ -n "${XKBVARIANT%%,*}" ] && exit 0
case "$LAYOUT" in
    us|de|at|gb|fr|it|nl|se|no|dk|fi|pt) VAR=mac ;;
    ch) VAR=de_mac ;;
    *) exit 0 ;;
esac
sed -i -e "s/^XKBVARIANT=.*/XKBVARIANT=\"$VAR\"/" -e 's/^XKBMODEL=.*/XKBMODEL="pc105"/' "$F"
grep -q '^XKBVARIANT=' "$F" || echo "XKBVARIANT=\"$VAR\"" >> "$F"
logger -t mac-tastatur "Apple-Tastatur erkannt: $LAYOUT($VAR)"
# X liest das Layout aus udev: neu einlesen lassen
udevadm trigger --subsystem-match=input --action=change
udevadm settle -t 5 || true
