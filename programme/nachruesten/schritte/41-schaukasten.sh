# Schaukasten (eigene Vorschau-App) statt Xreader/Xviewer/Pix: eigene Zuordnungen des Kontos, die noch auf
# Mints Betrachter zeigen, und die PDF-Rechtsklick-Aktionen (bisher PDF Arranger/Xournal++) umstellen.
# Was jemand bewusst anders gewaehlt hat (z. B. GIMP), bleibt.
command -v boskoop-vorschau >/dev/null || exit 1
L=/usr/share/boskoop/mimeapps/schaukasten.list
M=$HOME/.config/mimeapps.list
if [ -f "$L" ] && [ -f "$M" ]; then
    grep '=' "$L" | while IFS= read -r z; do
        k=${z%%=*}
        sed -i -E "s#^($k=)(xreader|xviewer|pix|eog|org\.gnome\.eog|atril|evince|org\.gnome\.Evince|org\.x\.reader|org\.x\.viewer)\.desktop;?#\1boskoop-vorschau.desktop;#" "$M"
    done
fi
U=$HOME/.config/Thunar/uca.xml
if [ -f "$U" ] && grep -q 'boskoop-pdf-seiten-1' "$U" && grep -q 'pdfarranger %F\|xournalpp %f' "$U"; then
    python3 -I /usr/share/boskoop/mac-programme/pdf-aktionen.py "$U"
fi
exit 0
