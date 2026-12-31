# Bildschirmschoner kam nach dem ersten Wachhalten (Film, Claude, Download) nicht mehr: Danach stellt die
# Xfce-Energieverwaltung das Zeitlimit von X11 auf blank-on-ac/-battery zurueck, und bei 0 startet
# xfce4-screensaver nie. Nur Konten mit eingeschaltetem Schoner und einer 0 dort; andere Werte bleiben.
command -v xfconf-query >/dev/null 2>&1 || exit 1
[ "$(xfconf-query -c xfce4-screensaver -p /saver/enabled 2>/dev/null)" = false ] && exit 0
[ "$(xfconf-query -c xfce4-screensaver -p /saver/idle-activation/enabled 2>/dev/null)" = false ] && exit 0
min=$(xfconf-query -c xfce4-screensaver -p /saver/idle-activation/delay 2>/dev/null)
case "$min" in ''|0|*[!0-9]*) min=10 ;; esac
for q in ac battery; do
    p=/xfce4-power-manager/blank-on-$q
    [ "$(xfconf-query -c xfce4-power-manager -p "$p" 2>/dev/null)" = 0 ] || continue
    xfconf-query -c xfce4-power-manager -p "$p" -n -t int -s "$min" || exit 1
    echo "blank-on-$q: 0 -> $min"
done
exit 0
