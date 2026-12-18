# Downloads-Stapel im Dock: fehlte in neuen Konten von boskoop 22.3.4 (die Dock-Vorlage kennt den Ordner nicht).
# Nur in Konten, die noch gar keinen Ordner im Dock haben; wer Ordner-Stapel hat oder selbst aufgeraeumt hat,
# behaelt sein Dock. Danach merkt sich die Willkommenstour, dass es erledigt ist.
L=$HOME/.config/plank/dock1/launchers
[ -d "$L" ] || exit 0
grep -lq '^Launcher=file:///home/' "$L"/*.dockitem 2>/dev/null && exit 0
command -v willkommen >/dev/null && willkommen --downloads-stapel >/dev/null 2>&1
exit 0
