# ⌃⌘D schlägt das markierte Wort nach, wie am Mac. Toshy gibt Ctrl als Super und Cmd als Strg weiter,
# darum <Super><Primary>d. Nur setzen, wenn das Kürzel frei ist.
command -v boskoop-nachschlagen >/dev/null || exit 1
K="xfconf-query -c xfce4-keyboard-shortcuts"
P="/commands/custom/<Super><Primary>d"
alt=$($K -p "$P" 2>/dev/null)
case "$alt" in ""|boskoop-*) $K -p "$P" -n -t string -s boskoop-nachschlagen ;; esac
exit 0
