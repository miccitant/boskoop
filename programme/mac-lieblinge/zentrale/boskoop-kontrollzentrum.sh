#!/bin/sh
# Kontrollzentrum oeffnen/schliessen (Symbol oben rechts). Steht es im Hintergrund bereit (Autostart
# boskoop-zentrale-bereit), genuegt ein D-Bus-Aufruf: das Fenster ist nach gut 0,1 s da. Sonst startet
# das eigentliche Programm (GTK laden, auf alten Macs rund eine Sekunde).
#   boskoop-kontrollzentrum [--nachtschicht|--dienst]
F=/usr/local/bin/boskoop-kontrollzentrum-fenster
[ -x "$F" ] || F=$(dirname "$0")/boskoop-kontrollzentrum-fenster
if [ $# -eq 0 ] && gdbus call --session --dest at.macfixer.boskoop.Kontrollzentrum \
        --object-path /at/macfixer/boskoop/Kontrollzentrum --method org.gtk.Application.Activate '{}' >/dev/null 2>&1; then
    exit 0
fi
exec "$F" "$@"
