# Lautstaerke/Helligkeit als Mac-Quadrat (boskoop-hud), nur wenn die Mac-Lieblinge an sind
[ -s "$HOME/.config/boskoop/lieblinge-vorher" ] || exit 0
[ -f /usr/share/boskoop/mac-lieblinge/hud-konto ] || exit 1
sh /usr/share/boskoop/mac-lieblinge/hud-konto an
