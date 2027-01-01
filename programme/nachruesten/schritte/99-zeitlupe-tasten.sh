# Zeitlupe mit ⇧ wie am Mac: ⇧F3, ⇧⌃↑ und ⇧F4 dazubelegen, wenn die Mac-Gewohnheiten an sind
# (F3 = Vogelperspektive) und die Tasten frei sind.
G=/usr/share/boskoop/mac-gewohnheiten/gewohnheiten-konto
[ -e "$G" ] || exit 1
[ "$(xfconf-query -c xfce4-keyboard-shortcuts -p "/commands/custom/XF86LaunchA" 2>/dev/null)" = "boskoop-mission-control fenster" ] || exit 0
sh "$G" zeitlupe
