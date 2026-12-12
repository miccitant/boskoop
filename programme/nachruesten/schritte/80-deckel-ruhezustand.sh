# Deckel zu = Ruhezustand, wie am Mac, auch am Netzteil. Ohne eigene Einstellung sperrt die Xfce-Energieverwaltung
# beim Zuklappen nur den Bildschirm: Der Mac laeuft zugeklappt weiter, wird warm und leert unterwegs den Akku.
# Setzt nur, was im Konto noch nicht eingestellt ist (1 = Ruhezustand). Aendern: Systemeinstellungen -> Batterie.
ls ${BOSKOOP_TEST_WURZEL:-}/sys/class/power_supply/BAT* >/dev/null 2>&1 || { echo "kein Akku: nichts zu tun"; exit 0; }
command -v xfconf-query >/dev/null 2>&1 || exit 1
for q in ac battery; do
    p=/xfce4-power-manager/lid-action-on-$q
    if xfconf-query -c xfce4-power-manager -p "$p" >/dev/null 2>&1; then echo "lid-action-on-$q: bleibt, wie eingestellt"; continue; fi
    xfconf-query -c xfce4-power-manager -p "$p" -n -t uint -s 1 || exit 1
    echo "lid-action-on-$q: Ruhezustand"
done
exit 0
