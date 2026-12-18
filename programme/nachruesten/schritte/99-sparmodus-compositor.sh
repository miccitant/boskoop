# Sparmodus schaltete bisher den Compositor ab. Dann zeigten durchscheinende Fenster (Willkommen, Stapel im Dock,
# Mitteilungen) schwarze Kaesten und das Dock vergroesserte nicht mehr. Jetzt bleibt er an, im Sparmodus nur ohne
# Schatten. Nur Konten, die der Sparmodus so eingestellt hat; wer ihn selbst ausgeschaltet hat, behaelt das.
grep -q '"_profil": *"sparsam"' "$HOME/.config/boskoop/extras.json" 2>/dev/null || exit 0
[ "$(xfconf-query -c xfwm4 -p /general/use_compositing 2>/dev/null)" = false ] || exit 0
for k in show_frame_shadow show_popup_shadow show_dock_shadow; do
    xfconf-query -c xfwm4 -p /general/$k -n -t bool -s false 2>/dev/null
done
xfconf-query -c xfwm4 -p /general/use_compositing -n -t bool -s true 2>/dev/null
exit 0
