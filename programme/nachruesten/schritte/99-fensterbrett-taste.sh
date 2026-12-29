# ⌥ + Vogelperspektive-Taste (⌥F3) oeffnet und schliesst das Fensterbrett, wenn die Mac-Gewohnheiten an sind
# (F3 = Vogelperspektive), die Taste frei ist und noch keine andere dafuer gewaehlt wurde.
# Andere Taste oder keine: Systemeinstellungen > Schreibtisch & Dock > Fensterbrett.
command -v boskoop-fensterbrett >/dev/null || exit 1
K=xfce4-keyboard-shortcuts
T="/commands/custom/<Alt>XF86LaunchA"
[ "$(xfconf-query -c $K -p "/commands/custom/XF86LaunchA" 2>/dev/null)" = "boskoop-mission-control fenster" ] || exit 0
xfconf-query -c $K -lv 2>/dev/null | grep -q '^/commands/custom/.*boskoop-\(mission-control \)\{0,1\}fensterbrett$' && exit 0
xfconf-query -c $K -p "$T" >/dev/null 2>&1 && exit 0
xfconf-query -c $K -p "$T" -n -t string -s "boskoop-mission-control fensterbrett"
mkdir -p "$HOME/.config/boskoop"; touch "$HOME/.config/boskoop/fensterbrett-taste"
exit 0
