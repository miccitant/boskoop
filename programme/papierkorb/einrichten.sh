#!/bin/sh
# Papierkorb rechts im Dock wie am Mac, fuer ALLE Konten (duerfen angemeldet sein).
#   sudo sh einrichten.sh        Rueckgaengig: sudo sh zurueck.sh
D=$(dirname "$(readlink -f "$0")")
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
install -Dm755 "$D/papierkorb-konto" /usr/share/boskoop/papierkorb/papierkorb-konto
K=/usr/share/boskoop/papierkorb/papierkorb-konto
for H in /home/*; do
    KONTO=$(stat -c %U "$H" 2>/dev/null); [ -d "$H/.config/xfce4" ] || continue
    KID=$(id -u "$KONTO" 2>/dev/null) || continue
    if [ -S /run/user/$KID/bus ] && pgrep -u "$KONTO" -x xfce4-session >/dev/null 2>&1; then
        runuser -u "$KONTO" -- env HOME="$H" DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KID/bus \
            XDG_RUNTIME_DIR=/run/user/$KID sh $K "${1:-an}"
    else
        runuser -u "$KONTO" -- env HOME="$H" dbus-run-session -- sh $K "${1:-an}" >/dev/null 2>&1
        echo "$KONTO: abgemeldet, wirkt beim nächsten Anmelden"
    fi
done
