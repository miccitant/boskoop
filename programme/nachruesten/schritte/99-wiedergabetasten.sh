# Wiedergabetasten F7-F9 (zurueck, spielen/pause, vor) steuern Spotify, Brave & Co. (boskoop-hud ueber
# MPRIS). Vorher tat sich nichts, weil die Leisten-Lautstaerke, die das sonst macht, in boskoop fehlt.
# hud-konto an setzt nur fehlende Kuerzel dazu, die anderen bleiben, wie sie sind.
[ -s "$HOME/.config/boskoop/lieblinge-vorher" ] || exit 0
[ -f /usr/share/boskoop/mac-lieblinge/hud-konto ] || exit 1
sh /usr/share/boskoop/mac-lieblinge/hud-konto an
