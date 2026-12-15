# Sperrbild sofort beim Aufklappen: als Sperr-Befehl boskoop-sperren eintragen (wartet vor dem Schlafen, bis die Sperre
# wirklich zu sehen ist). Nur, wenn noch kein eigener Sperr-Befehl eingetragen ist. Zurueck: LockCommand leeren.
command -v xfconf-query >/dev/null 2>&1 || exit 1
command -v boskoop-sperren >/dev/null 2>&1 || exit 1
jetzt=$(xfconf-query -c xfce4-session -p /general/LockCommand 2>/dev/null)
case "$jetzt" in
    ""|boskoop-sperren) ;;
    *) echo "eigener Sperr-Befehl bleibt: $jetzt"; exit 0 ;;
esac
xfconf-query -c xfce4-session -p /general/LockCommand -n -t string -s boskoop-sperren || exit 1
echo "LockCommand: boskoop-sperren"
exit 0
