# "Widgets bearbeiten ..." im Rechtsklick auf den Schreibtisch, wie am Mac
# frueh
U=$HOME/.config/Thunar/uca.xml
command -v boskoop-fensterbrett >/dev/null || exit 1
[ -f "$U" ] || exit 0
python3 -I /usr/share/boskoop/fensterbrett/rechtsklick.py "$U"
exit 0
