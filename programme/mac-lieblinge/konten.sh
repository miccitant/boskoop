#!/bin/sh
# Mac-Lieblinge in jedem Konto ein- oder ausschalten (von einrichten.sh / zurueck.sh aufgerufen).
#   sudo sh konten.sh an|aus
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
S=/usr/share/boskoop/mac-lieblinge
for H in /home/*; do
    KONTO=$(stat -c %U "$H" 2>/dev/null); [ -d "$H/.config/xfce4" ] || continue
    KID=$(id -u "$KONTO" 2>/dev/null) || continue
    if pgrep -u "$KONTO" -x xfce4-session >/dev/null 2>&1 && [ -S /run/user/$KID/bus ]; then
        SP=$(pgrep -u "$KONTO" -x xfce4-session | head -n1)
        DSP=$(tr '\0' '\n' 2>/dev/null < /proc/$SP/environ | sed -n 's/^DISPLAY=//p')
        XA=$(tr '\0' '\n' 2>/dev/null < /proc/$SP/environ | sed -n 's/^XAUTHORITY=//p')
        runuser -u "$KONTO" -- env HOME="$H" DISPLAY="${DSP:-:0}" XAUTHORITY="${XA:-$H/.Xauthority}" \
            DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KID/bus XDG_RUNTIME_DIR=/run/user/$KID \
            sh $S/lieblinge-konto "${1:-an}"
    else
        runuser -u "$KONTO" -- env HOME="$H" OFFLINE=1 dbus-run-session -- sh $S/lieblinge-konto "${1:-an}" >/dev/null 2>&1
        echo "  $KONTO: abgemeldet, wirkt beim nächsten Anmelden"
    fi
done
