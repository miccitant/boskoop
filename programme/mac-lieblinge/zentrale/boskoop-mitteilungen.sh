#!/bin/sh
# Mitteilungszentrale oeffnen/schliessen (Klick auf Datum und Uhrzeit oben rechts). Steht sie im Hintergrund
# bereit (Autostart boskoop-zentrale-bereit), genuegt ein D-Bus-Aufruf. Sonst startet das eigentliche Programm.
#   boskoop-mitteilungen [--dienst]
#   boskoop-mitteilungen --uhr [FORMAT]   alter Aufruf der Uhr in der Menueleiste, jetzt boskoop-uhr (ohne GTK)
case "$1" in --uhr) shift; exec boskoop-uhr "$@";; esac
F=/usr/local/bin/boskoop-mitteilungen-fenster
[ -x "$F" ] || F=$(dirname "$0")/boskoop-mitteilungen-fenster
if [ $# -eq 0 ] && gdbus call --session --dest at.macfixer.boskoop.Mitteilungen \
        --object-path /at/macfixer/boskoop/Mitteilungen --method org.gtk.Application.Activate '{}' >/dev/null 2>&1; then
    exit 0
fi
exec "$F" "$@"
