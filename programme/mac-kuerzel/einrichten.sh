#!/bin/sh
# Tastenkuerzel in Menues wie am Mac anzeigen (⌘S statt Strg+S), fuer ALLE Konten.
# Gilt fuer alle GTK-3-Programme und die Menueleiste oben; Programme, die schon laufen,
# zeigen es nach einem Neustart des Programms.
#   sudo sh einrichten.sh        Rueckgaengig: sudo sh zurueck.sh
D=$(dirname "$(readlink -f "$0")")
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
ZIEL=$(dirname "$(ls /usr/lib/*/libgtk-3.so.0 | head -n1)")/gtk-3.0/modules
if [ "${1:-an}" = an ]; then
    if command -v gcc >/dev/null && pkg-config --exists gtk+-3.0 2>/dev/null; then
        gcc -shared -fPIC -O2 -o /tmp/libmac-kuerzel.$$.so "$D/mac-kuerzel.c" $(pkg-config --cflags --libs gtk+-3.0) -lm && \
            install -Dm644 /tmp/libmac-kuerzel.$$.so "$ZIEL/libmac-kuerzel.so"; rm -f /tmp/libmac-kuerzel.$$.so
    fi
    [ -f "$ZIEL/libmac-kuerzel.so" ] || { [ -f "$D/libmac-kuerzel.so" ] && install -Dm644 "$D/libmac-kuerzel.so" "$ZIEL/libmac-kuerzel.so"; }
    [ -f "$ZIEL/libmac-kuerzel.so" ] || { echo "Konnte das Modul nicht bauen (gcc und libgtk-3-dev fehlen)."; exit 1; }
fi
for XML in /home/*/.config/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml; do
    [ -f "$XML" ] || continue
    KONTO=$(stat -c %U "$XML"); KID=$(id -u "$KONTO"); KH=$(getent passwd "$KONTO" | cut -d: -f6)
    if { pgrep -u "$KONTO" -x xfce4-session || pgrep -u "$KONTO" -x xfce4-panel || pgrep -u "$KONTO" -x xfconfd; } >/dev/null 2>&1 && [ -S /run/user/$KID/bus ]; then
        runuser -u "$KONTO" -- env HOME="$KH" DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KID/bus sh "$D/kuerzel-konto" "${1:-an}"
    else
        runuser -u "$KONTO" -- env HOME="$KH" dbus-run-session -- sh "$D/kuerzel-konto" "${1:-an}" 2>/dev/null
    fi
done
[ "${1:-an}" = aus ] && rm -f "$ZIEL/libmac-kuerzel.so"
[ "${1:-an}" = an ] && echo "Fertig. Programme, die du jetzt öffnest, zeigen ⌘ ⌥ ⇧ in ihren Menüs."
exit 0   # sonst endete "aus" (zurueck.sh) mit Code 1, weil die Zeile davor dann falsch ist
