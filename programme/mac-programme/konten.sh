#!/bin/sh
# Mac-Programme in jedem Konto ein- oder ausschalten (von einrichten.sh / zurueck.sh aufgerufen).
#   sudo sh konten.sh an|aus
#   OHNE_ICLOUD="urs anna"  in diesen Konten keine iCloud-Eintraege zeigen (z. B. Kinderkonten)
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
S=/usr/share/boskoop/mac-programme
for H in /home/*; do
    KONTO=$(stat -c %U "$H" 2>/dev/null); [ -d "$H/.config/xfce4" ] || continue
    KID=$(id -u "$KONTO" 2>/dev/null) || continue
    EXTRA=""
    for k in $OHNE_ICLOUD; do [ "$k" = "$KONTO" ] && EXTRA=--ohne-icloud; done
    if pgrep -u "$KONTO" -x xfce4-session >/dev/null 2>&1 && [ -S /run/user/$KID/bus ]; then
        runuser -u "$KONTO" -- env HOME="$H" DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KID/bus \
            XDG_RUNTIME_DIR=/run/user/$KID sh $S/programme-konto "${1:-an}" $EXTRA
        echo "  $KONTO: fertig"
    else
        runuser -u "$KONTO" -- env HOME="$H" dbus-run-session -- sh $S/programme-konto "${1:-an}" $EXTRA >/dev/null 2>&1
        echo "  $KONTO: fertig (abgemeldet)"
    fi
done
