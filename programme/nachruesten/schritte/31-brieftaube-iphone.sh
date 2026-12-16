# Spürnase-Rechtsklick "An iPhone schicken (QR-Code)" neben "Per Brieftaube senden" (nur wo die Brieftaube
# schon im Rechtsklick ist, also nicht bei Kinderkonten, in denen sie bewusst fehlt)
U=$HOME/.config/Thunar/uca.xml
command -v boskoop-brieftaube-iphone >/dev/null || exit 1
[ -f "$U" ] && grep -q 'boskoop-localsend-1' "$U" || exit 0
grep -q 'boskoop-brieftaube-iphone-1' "$U" && exit 0
python3 -I /usr/share/boskoop/mac-gewohnheiten/localsend-aktion.py "$U"
exit 0
