# Gesten wie am Mac: Daumen und drei Finger spreizen zeigt den Schreibtisch (kein Umschalter mehr),
# zusammenziehen holt die Fenster zurueck, wenn der Schreibtisch frei liegt, sonst alle Programme.
# Vorher oeffnete Zusammenziehen bei freiem Schreibtisch den Obstkorb und die Fenster blieben am Rand.
# Nur in der boskoop-Gestendatei; ausgeschaltete Gesten (<!--aus ... aus-->) bleiben aus.
T=$HOME/.config/touchegg/touchegg.conf
grep -qs 'boskoop: Mac-Gesten' "$T" || exit 0
sed -i \
    -e 's#<command>boskoop-mission-control programme</command>#<command>boskoop-mission-control zusammen</command>#' \
    -e 's#<action type="SHOW_DESKTOP"><animate>false</animate></action>#<action type="RUN_COMMAND"><repeat>false</repeat><command>boskoop-mission-control spreizen</command><on>begin</on></action>#' \
    "$T"
# Touchegg-Client liest die Datei neu, wenn er neu startet
pgrep -u "$(id -u)" -x touchegg >/dev/null && { pkill -u "$(id -u)" -x touchegg; (sleep 0.4; setsid touchegg >/dev/null 2>&1 &) ; }
exit 0
