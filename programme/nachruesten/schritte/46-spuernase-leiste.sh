# Spürnase: die neue Finder-Symbolleiste (Zurück/Vor, Pfad, Darstellung, Sortieren, Teilen, Tags, Aktion, Suchen)
# auch in bestehenden Konten. Eine früher angepasste Thunar-Leiste kennt die neuen Knöpfe nicht und würde sie
# verstecken; sie wird deshalb einmal auf die neue Vorgabe zurückgesetzt (danach frei anpassbar wie am Mac).
command -v xfconf-query >/dev/null 2>&1 || exit 0
xfconf-query -c thunar -p /last-toolbar-item-order -r 2>/dev/null
xfconf-query -c thunar -p /last-toolbar-visible-buttons -r 2>/dev/null
exit 0
