#!/bin/sh
# Holt das WhiteSur-Finder-Symbol zurueck. Aufruf: sudo sh zurueck.sh
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
A=/usr/local/share/icons/hicolor/scalable/apps
rm -f "$A/boskoop-finder.svg" "$A/org.xfce.thunar.svg" "$A/Thunar.svg"
rm -f /usr/local/share/icons/WhiteSur*/apps/scalable/file-manager.svg
for h in /home/*; do
    for s in "$h"/.local/share/icons/WhiteSur*/apps/scalable/file-manager.svg.apple; do
        [ -f "$s" ] && mv "$s" "${s%.apple}"
    done
    f=$h/.local/share/applications/thunar.desktop
    t=$(ls -d "$h"/.local/share/icons/WhiteSur/apps/scalable 2>/dev/null)
    [ -f "$f" ] && sed -i "s#^Icon=boskoop-finder\$#Icon=${t:+$t/file-manager.svg}#; s#^Icon=\$#Icon=system-file-manager#" "$f"
done
echo "Altes Finder-Symbol ist zurueck (Dock neu starten oder ab- und anmelden)."
