# Drei Finger seitlich: der Schreibtisch gleitet jetzt wirklich mit den Fingern hinueber (boskoop-wischen),
# statt Toucheggs Kreis mit Pfeil.  Nur in der boskoop-Gestendatei; ausgeschaltete Gesten (<!--aus ... aus-->)
# bleiben aus, auf vier Finger verlegte Gesten (Ziehen mit drei Fingern) bleiben auf vier Fingern.
T=$HOME/.config/touchegg/touchegg.conf
grep -qs 'boskoop: Mac-Gesten' "$T" || exit 0
command -v boskoop-wischen >/dev/null || exit 0
sed -i \
    -e 's#<action type="CHANGE_DESKTOP"><direction>next</direction><animate>true</animate><animationPosition>right</animationPosition></action>#<action type="RUN_COMMAND"><repeat>false</repeat><command>boskoop-mission-control wischen links</command><on>begin</on></action>#' \
    -e 's#<action type="CHANGE_DESKTOP"><direction>previous</direction><animate>true</animate><animationPosition>left</animationPosition></action>#<action type="RUN_COMMAND"><repeat>false</repeat><command>boskoop-mission-control wischen rechts</command><on>begin</on></action>#' \
    "$T"
# Touchegg-Client liest die Datei neu, wenn er neu startet
pgrep -u "$(id -u)" -x touchegg >/dev/null && { pkill -u "$(id -u)" -x touchegg; (sleep 0.4; setsid touchegg >/dev/null 2>&1 &) ; }
exit 0
