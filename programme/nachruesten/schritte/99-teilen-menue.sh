# "Teilen" im Rechtsklick (Mail, Brieftaube, iPhone) statt der zwei einzelnen Eintraege, nur wo die Brieftaube schon
# im Rechtsklick ist (also nicht bei Kinderkonten, in denen sie bewusst fehlt)
# frueh
U=$HOME/.config/Thunar/uca.xml
command -v boskoop-teilen >/dev/null || exit 1
[ -f "$U" ] && grep -q 'boskoop-localsend-1' "$U" || exit 0
grep -q 'boskoop-teilen-mail-1' "$U" && exit 0
python3 -I /usr/share/boskoop/mac-gewohnheiten/localsend-aktion.py "$U"
exit 0
