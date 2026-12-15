#!/bin/sh
# ⌘ Leertaste: die Lupe (Spotlight) sofort zeigen. Steht sie im Hintergrund bereit (ab dem Anmelden,
# boskoop-spotlight --dienst), bekommt sie nur das Signal USR1 (ein paar Millisekunden); sonst startet
# sie wie frueher (auf alten Macs gut eine Sekunde, Python und GTK laden).
#   boskoop-spotlight            zeigen (nochmal: schliessen)
#   boskoop-spotlight --dienst   im Hintergrund bereitstellen (Autostart). Nur mit mindestens 3 GB
#                                Arbeitsspeicher, wenn ⌘ Leertaste die Lupe ist und nicht abgeschaltet
#                                (~/.config/boskoop/lupe-nicht-bereithalten)
F=/usr/local/bin/boskoop-spotlight-fenster
[ -x "$F" ] || F=$(dirname "$0")/boskoop-spotlight-fenster
PD=${XDG_RUNTIME_DIR:-/tmp}/boskoop-spotlight.pid
if [ "$1" = --dienst ]; then
    [ -e "$HOME/.config/boskoop/lupe-nicht-bereithalten" ] && exit 0
    kb=$(awk '/^MemTotal:/{print $2}' /proc/meminfo)
    [ "${kb:-0}" -ge 3000000 ] || exit 0
    [ "$(xfconf-query -c xfce4-keyboard-shortcuts -p '/commands/custom/<Super>space' 2>/dev/null)" = boskoop-spotlight ] || exit 0
    exec "$F" --dienst
fi
P=$(cat "$PD" 2>/dev/null)
if [ -n "$P" ] && grep -qs boskoop-spotlight "/proc/$P/cmdline" && kill -USR1 "$P" 2>/dev/null; then
    exit 0
fi
exec "$F" "$@"
