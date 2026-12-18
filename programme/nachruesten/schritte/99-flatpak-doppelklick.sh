# Flatpak-Dateien per Doppelklick installieren (boskoop-flatpak): Wer vorher bei „Öffnen mit …“ die
# Anwendungsverwaltung gewaehlt hat, bei dem merkt sich Thunar das im eigenen Konto, und die blieb haengen.
# Solche Eintraege nehmen wir weg, damit die boskoop-Zuordnung (/etc/xdg/mimeapps.list) gilt.
# Was jemand bewusst auf ein anderes Programm gestellt hat, bleibt.
[ -x /usr/local/bin/boskoop-flatpak ] || exit 0
for M in "$HOME/.config/mimeapps.list" "$HOME/.local/share/applications/mimeapps.list"; do
    [ -f "$M" ] || continue
    sed -i -E '/^application\/vnd\.flatpak(\.ref|\.repo)?=(mintinstall[^;]*\.desktop;?|gnome-software[^;]*\.desktop;?|org\.gnome\.Software\.desktop;?|userapp-[^;]*\.desktop;?)+$/d' "$M"
done
exit 0
