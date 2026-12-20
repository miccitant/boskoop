# ⌥⌘⎋ (Sofort beenden) ging nur mit der linken Wahltaste. Die rechte ist AltGr fuer Sonderzeichen
# (@, €, ~ ...) und meldet sich als Mod5 statt Alt: aus ⌥⌘⎋ wurde ⌘⎋ und das Schreibtischmenue ging auf.
# Zweites Kuerzel dazu, nur wenn das Apfelmenue-Kuerzel ueberhaupt aktiv ist und der Platz frei ist.
command -v xfconf-query >/dev/null 2>&1 || exit 0
K="xfconf-query -c xfce4-keyboard-shortcuts"
[ "$($K -p '/commands/custom/<Primary><Alt>Escape' 2>/dev/null)" = "boskoop-apfel beenden" ] || exit 0
[ -n "$($K -p '/commands/custom/<Primary><Mod5>Escape' 2>/dev/null)" ] && exit 0
$K -p '/commands/custom/<Primary><Mod5>Escape' -n -t string -s "boskoop-apfel beenden"
echo "⌥⌘⎋ auch mit der rechten Wahltaste"
exit 0
