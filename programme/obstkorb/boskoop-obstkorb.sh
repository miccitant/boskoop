#!/bin/sh
# Obstkorb (alle Programme wie Launchpad am Mac): Dock-Symbol "Programme", vier Finger zusammenziehen,
# Vogelperspektive -> Programme. Steht er im Hintergrund bereit (ab dem Anmelden, --dienst), bekommt er nur
# das Signal USR1 und geht sofort auf; sonst startet er neu (auf alten Macs knapp eine Sekunde).
#   boskoop-obstkorb            zeigen (nochmal: schliessen)
#   boskoop-obstkorb --dienst   im Hintergrund bereitstellen (Autostart). Nur mit mindestens 1,5 GB
#                               Arbeitsspeicher und wenn nicht abgeschaltet; ab 3 GB nie ausgelagert
#                               (~/.config/boskoop/obstkorb-nicht-bereithalten)
# Lieber das alte Xfce-Fenster (Liste mit Kategorien): touch ~/.config/boskoop/obstkorb-klassisch
F=/usr/local/bin/boskoop-obstkorb-fenster
[ -x "$F" ] || F=$(dirname "$0")/boskoop-obstkorb
K=$HOME/.config/boskoop
if [ -e "$K/obstkorb-klassisch" ]; then
    [ "$1" = --dienst ] && exec xfce4-appfinder --im-hintergrund
    exec xfce4-appfinder
fi
PD=${XDG_RUNTIME_DIR:-/tmp}/boskoop-obstkorb.pid
if [ "$1" = --dienst ]; then
    [ -e "$K/obstkorb-nicht-bereithalten" ] && exit 0
    kb=$(awk '/^MemTotal:/{print $2}' /proc/meminfo)
    [ "${kb:-0}" -ge 1500000 ] || exit 0
    # ab 3 GB: der bereitstehende Obstkorb wird nicht ausgelagert (sonst muss er beim Oeffnen erst aus
    # dem Auslagerungsspeicher zurueckgeholt werden und geht trotz Bereitschaft langsam auf)
    if [ "$kb" -ge 3000000 ] && command -v systemd-run >/dev/null 2>&1 &&
        systemd-run --user --scope --quiet -p MemorySwapMax=0 true >/dev/null 2>&1; then
        exec systemd-run --user --scope --quiet -p MemorySwapMax=0 "$F" --dienst
    fi
    exec "$F" --dienst
fi
P=$(cat "$PD" 2>/dev/null)
if [ -n "$P" ] && grep -qs boskoop-obstkorb "/proc/$P/cmdline" && kill -USR1 "$P" 2>/dev/null; then
    exit 0
fi
# eigener Obstkorb geht nicht (z. B. Python-Teil fehlt): das Xfce-Fenster tut es auch
"$F" "$@" || exec xfce4-appfinder
