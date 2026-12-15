# Schreibtisch zeigen wie am Mac: die Fenster flitzen jetzt im Fenstermanager an den Rand.
# Toucheggs eigene Animation (vier Finger spreizen) waere langsamer und kaeme doppelt: abschalten.
# Dazu ⌘F3 = Schreibtisch zeigen, wenn die Mac-Gewohnheiten an sind (F3 = Mission Control) und die Taste frei ist.
T=$HOME/.config/touchegg/touchegg.conf
if grep -qs 'boskoop: Mac-Gesten' "$T" && grep -q '<action type="SHOW_DESKTOP"><animate>true</animate>' "$T"; then
    sed -i 's#<action type="SHOW_DESKTOP"><animate>true</animate>#<action type="SHOW_DESKTOP"><animate>false</animate>#' "$T"
fi
K=xfce4-keyboard-shortcuts
SD="/xfwm4/custom/<Primary>XF86LaunchA"
if [ "$(xfconf-query -c $K -p "/commands/custom/XF86LaunchA" 2>/dev/null)" = "boskoop-mission-control fenster" ] \
   && ! xfconf-query -c $K -p "$SD" >/dev/null 2>&1; then
    xfconf-query -c $K -p "$SD" -n -t string -s show_desktop_key
    mkdir -p "$HOME/.config/boskoop"; touch "$HOME/.config/boskoop/cmd-f3-schreibtisch"
fi
exit 0
