# Gestendateien aus der Willkommenstour hatten keine Kennzeile "boskoop: Mac-Gesten" und bekamen deshalb die
# Neuerungen der anderen Schritte nicht (z.B. das Gleiten beim Schreibtischwechsel, Spreizen/Zusammenziehen wie am
# Mac).  Hier einmal nachholen: Kennzeile dazu, dann dieselben Aenderungen.  Ausgeschaltete Gesten (<!--aus ... aus-->)
# und auf vier Finger verlegte Gesten (Ziehen mit drei Fingern) bleiben, wie sie sind.
T=$HOME/.config/touchegg/touchegg.conf
[ -f "$T" ] || exit 0
grep -qs 'boskoop: Mac-Gesten' "$T" && exit 0
grep -qs 'boskoop-mission-control' "$T" || exit 0     # nur unsere Datei aus der Willkommenstour, keine fremde
sed -i \
    -e '0,/<touchégg>/s#<touchégg>#<touchégg>\n  <!-- boskoop: Mac-Gesten (Datei von boskoop/mac-gewohnheiten) -->#' \
    -e 's#<command>boskoop-mission-control programme</command>#<command>boskoop-mission-control zusammen</command>#' \
    -e 's#<action type="SHOW_DESKTOP"><animate>[a-z]*</animate></action>#<action type="RUN_COMMAND"><repeat>false</repeat><command>boskoop-mission-control spreizen</command><on>begin</on></action>#' \
    -e 's#<action type="CHANGE_DESKTOP"><direction>next</direction>.*</action>#<action type="RUN_COMMAND"><repeat>false</repeat><command>boskoop-mission-control wischen links</command><on>begin</on></action>#' \
    -e 's#<action type="CHANGE_DESKTOP"><direction>previous</direction>.*</action>#<action type="RUN_COMMAND"><repeat>false</repeat><command>boskoop-mission-control wischen rechts</command><on>begin</on></action>#' \
    "$T"
# Touchegg-Client liest die Datei neu, wenn er neu startet
pgrep -u "$(id -u)" -x touchegg >/dev/null && { pkill -u "$(id -u)" -x touchegg; (sleep 0.4; setsid touchegg >/dev/null 2>&1 &) ; }
exit 0
