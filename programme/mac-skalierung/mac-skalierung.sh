#!/bin/sh
# Passt die Bildschirm-Skalierung an das MacBook an (bei jedem Anmelden):
# Retina (2012-2015 Retina, 12" MacBook): 2-fach.  Normale Bildschirme (MacBook Air, MacBook Pro ohne Retina): 1-fach.
# Hat der Benutzer die Skalierung selbst geaendert, bleibt seine Einstellung.
MERK="$HOME/.config/boskoop/skalierung"
# Hintergrundbild fuer jeden angeschlossenen Bildschirm, der noch keines hat
BILD=/usr/share/backgrounds/boskoop/boskoop.jpg
for mon in $(xrandr --current 2>/dev/null | awk '/ connected/ {print $1}'); do
    for ws in 0 1 2 3; do
        p=/backdrop/screen0/monitor$mon/workspace$ws
        if ! xfconf-query -c xfce4-desktop -p $p/last-image >/dev/null 2>&1; then
            xfconf-query -c xfce4-desktop -p $p/last-image -n -t string -s "$BILD"
            xfconf-query -c xfce4-desktop -p $p/image-style -n -t int -s 5
        fi
    done
done
# boskoop-Bilder in der Fassung fuer genau diese Aufloesung
command -v boskoop-hintergrund-passend >/dev/null && boskoop-hintergrund-passend
out=$(xrandr --current 2>/dev/null | awk '/ connected primary/ {print; exit}')
[ -z "$out" ] && out=$(xrandr --current 2>/dev/null | awk '/ connected/ {print; exit}')
px=$(echo "$out" | grep -o '[0-9]*x[0-9]*+' | head -1 | cut -dx -f1)
mm=$(echo "$out" | grep -o '[0-9]*mm x' | head -1 | grep -o '[0-9]*')
soll=1
if [ -n "$px" ] && [ -n "$mm" ] && [ "$mm" -gt 0 ] 2>/dev/null; then
    dpi=$((px * 254 / mm / 10))
    [ "$dpi" -ge 170 ] && soll=2
fi
ist=$(xfconf-query -c xsettings -p /Gdk/WindowScalingFactor 2>/dev/null || echo 1)
letzt=$(cat "$MERK" 2>/dev/null)
# Nur automatisch aendern, wenn der aktuelle Wert noch von uns stammt
if [ -n "$letzt" ] && [ "$ist" != "$letzt" ]; then exit 0; fi
mkdir -p "$(dirname "$MERK")"; echo "$soll" > "$MERK"
[ "$ist" = "$soll" ] && [ -n "$letzt" ] && exit 0
if [ "$soll" = 2 ]; then cursor=42; wm=WhiteSur-Dark-solid-xhdpi; dock=44
else cursor=24; wm=WhiteSur-Dark-solid; dock=40; fi
xfconf-query -c xsettings -p /Gdk/WindowScalingFactor -n -t int -s "$soll"
xfconf-query -c xsettings -p /Gtk/CursorThemeSize -n -t int -s "$cursor"
xfconf-query -c xfwm4 -p /general/theme -n -t string -s "$wm"
gsettings set net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/ icon-size "$dock" 2>/dev/null
exit 0
