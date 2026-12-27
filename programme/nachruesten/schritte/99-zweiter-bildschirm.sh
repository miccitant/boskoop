# Zweiter Bildschirm wie am Mac: beim Anstecken gleich den Schreibtisch erweitern (Xfce fragte bisher mit einem Fenster)
# und die gemerkte Anordnung wieder nehmen. Wer in Xfce ausdruecklich "nichts tun" oder "spiegeln" gewaehlt hat, behaelt das.
command -v boskoop-bildschirme >/dev/null || exit 1
case "$(xfconf-query -c displays -p /Notify 2>/dev/null)" in
    ""|1) xfconf-query -c displays -p /Notify -n -t int -s 3 || exit 1 ;;
    0|2) exit 0 ;;
esac
[ -n "$(xfconf-query -c displays -p /AutoEnableProfiles 2>/dev/null)" ] ||
    xfconf-query -c displays -p /AutoEnableProfiles -n -t bool -s true
exit 0
