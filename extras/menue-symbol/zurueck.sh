#!/bin/sh
# Stellt das vorherige Symbol oben links wieder her. Aufruf: sudo sh zurueck.sh
D=$(dirname "$(readlink -f "$0")")
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
SICHER=/var/lib/boskoop/menue-symbol
for XML in /home/*/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml; do
    [ -f "$XML" ] || continue
    KONTO=$(stat -c %U "$XML"); KID=$(id -u "$KONTO")
    ALT=$(cat "$SICHER/$KONTO" 2>/dev/null)
    if pgrep -u "$KONTO" -x xfconfd >/dev/null 2>&1 && [ -S /run/user/$KID/bus ]; then
        X="runuser -u $KONTO -- env DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KID/bus xfconf-query -c xfce4-panel"
        P=$($X -l -v | awk '$2=="whiskermenu"{print $1; exit}')
        [ -n "$P" ] || continue
        if [ -n "$ALT" ]; then $X -p "$P/button-icon" -s "$ALT"; else $X -p "$P/button-icon" -r 2>/dev/null; fi
    else
        python3 -I "$D/knopf-setzen.py" "$XML" "$ALT" >/dev/null
    fi
    echo "$KONTO: altes Symbol zurueck"
done
rm -rf "$SICHER"
