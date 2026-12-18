# Ein Installierfenster fuer alle Programm-Dateien (boskoop-installieren): Zuordnungen, die sich das Konto
# frueher gemerkt hat (Captain, Anwendungsverwaltung, alte boskoop-Fenster), weg, damit das neue Fenster gilt.
# Was jemand bewusst auf ein anderes Programm gestellt hat (z. B. ein Archivprogramm), bleibt.
[ -x /usr/local/bin/boskoop-installieren ] || exit 0
for M in "$HOME/.config/mimeapps.list" "$HOME/.local/share/applications/mimeapps.list"; do
    [ -f "$M" ] || continue
    sed -i -E '/^application\/(vnd\.appimage|x-iso9660-appimage|vnd\.debian\.binary-package|x-rpm|vnd\.flatpak(\.ref|\.repo)?)=((boskoop-appimage|boskoop-flatpak|captain|gdebi|mintinstall[^;]*|org\.gnome\.Software|gnome-software[^;]*|userapp-[^;]*)\.desktop;?)+$/d' "$M"
done
exit 0
