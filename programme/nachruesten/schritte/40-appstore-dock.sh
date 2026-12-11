# Dock: das App-Store-Symbol öffnet jetzt den boskoop App Store (statt der Anwendungsverwaltung).
# Nur das Symbol, das boskoop selbst angelegt hat (appstore.dockitem mit mintinstall).
command -v boskoop-appstore >/dev/null || exit 1
D="$HOME/.config/plank/dock1/launchers/appstore.dockitem"
NEU=/usr/local/share/applications/boskoop-appstore.desktop
[ -f "$NEU" ] || exit 1
if [ -f "$D" ] && grep -q 'mintinstall.desktop' "$D"; then
    printf '[PlankDockItemPreferences]\nLauncher=file://%s\n' "$NEU" > "$D"
fi
exit 0
