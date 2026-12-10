#!/bin/sh
# Nur fuer das eigene Konto (ohne sudo) einrichten, zum Ausprobieren.
D=$(cd "$(dirname "$0")" && pwd)
install -Dm755 "$D/boskoop-einstellungen" "$HOME/.local/bin/boskoop-einstellungen"
install -Dm644 "$D/boskoop-einstellungen.svg" "$HOME/.local/share/icons/hicolor/scalable/apps/boskoop-einstellungen.svg"
sed "s#^Exec=boskoop-einstellungen#Exec=$HOME/.local/bin/boskoop-einstellungen#" "$D/boskoop-einstellungen.desktop" \
  | sed "/^\[Desktop Entry\]/a X-Boskoop-Test=1" > "$HOME/.local/share/applications/boskoop-einstellungen.desktop"
update-desktop-database -q "$HOME/.local/share/applications" 2>/dev/null || true
echo "Systemeinstellungen eingerichtet: $HOME/.local/bin/boskoop-einstellungen"
