# Mitteilungszentrale: Mitteilungen immer aufheben. Aeltere boskoop-Fassungen setzten /log-level als Zahl (int 1).
# xfce4-notifyd 0.9 erwartet dort ein Wort ("always") und wandelt nur uint um; eine int-Zahl ignoriert es und
# hebt dann nur waehrend "Nicht stoeren" etwas auf -- die Mitteilungszentrale blieb fast immer leer.
X="xfconf-query -c xfce4-notifyd -p /log-level"
v=$($X 2>/dev/null) || v=""
case "$v" in
    always|not-fully-shown) exit 0 ;;          # schon als Wort gespeichert, eigene Wahl bleibt
    0) w=not-fully-shown ;;
    *) w=always ;;
esac
$X -r 2>/dev/null
$X -n -t string -s "$w"
