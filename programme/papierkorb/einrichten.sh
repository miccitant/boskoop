#!/bin/sh
# Papierkorb rechts im Dock wie am Mac, fuer ALLE Konten (duerfen angemeldet sein).
#   sudo sh einrichten.sh        Rueckgaengig: sudo sh zurueck.sh
D=$(dirname "$(readlink -f "$0")")
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
install -Dm755 "$D/papierkorb-konto" /usr/share/boskoop/papierkorb/papierkorb-konto
install -Dm755 "$D/plank-deutsch.py" /usr/share/boskoop/papierkorb/plank-deutsch.py

# Deutsche Texte fuer den Papierkorb (Plank hat sie nur Englisch). Plank's Datei wird umgeleitet
# (dpkg-divert): ein Plank-Update schreibt seine Fassung daneben und laesst unsere in Ruhe.
MO=/usr/share/locale/de/LC_MESSAGES/plank.mo
if [ "${1:-an}" = an ]; then
    dpkg-divert --list "$MO" | grep -q boskoop || [ ! -f "$MO" ] || \
        dpkg-divert --package boskoop --divert "$MO.plank" --rename --add "$MO" >/dev/null
    python3 -I /usr/share/boskoop/papierkorb/plank-deutsch.py "$MO.plank" "$MO" && echo "Papierkorb-Texte auf Deutsch: ok"
fi
K=/usr/share/boskoop/papierkorb/papierkorb-konto
for H in /home/*; do
    KONTO=$(stat -c %U "$H" 2>/dev/null); [ -d "$H/.config/xfce4" ] || continue
    KID=$(id -u "$KONTO" 2>/dev/null) || continue
    if [ -S /run/user/$KID/bus ] && pgrep -u "$KONTO" -x xfce4-session >/dev/null 2>&1; then
        runuser -u "$KONTO" -- env HOME="$H" DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KID/bus \
            XDG_RUNTIME_DIR=/run/user/$KID sh $K "${1:-an}"
        # Dock neu starten, damit es die deutschen Texte liest
        if pgrep -u "$KONTO" -x plank >/dev/null; then
            SP=$(pgrep -u "$KONTO" -x xfce4-session | head -n1)
            DSP=$(tr '\0' '\n' 2>/dev/null < /proc/$SP/environ | sed -n 's/^DISPLAY=//p')
            XA=$(tr '\0' '\n' 2>/dev/null < /proc/$SP/environ | sed -n 's/^XAUTHORITY=//p')
            pkill -u "$KONTO" -x plank; sleep 1
            runuser -u "$KONTO" -- env HOME="$H" DISPLAY="${DSP:-:0}" XAUTHORITY="${XA:-$H/.Xauthority}" \
                DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KID/bus XDG_RUNTIME_DIR=/run/user/$KID \
                setsid plank >/dev/null 2>&1 &
        fi
    else
        runuser -u "$KONTO" -- env HOME="$H" dbus-run-session -- sh $K "${1:-an}" >/dev/null 2>&1
        echo "$KONTO: abgemeldet, wirkt beim nächsten Anmelden"
    fi
done
[ "${1:-an}" = an ] && echo "Fertig: Papierkorb rechts im Dock."
