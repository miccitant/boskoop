# GameMode: boskoops Einstellungen gelten jetzt fuer alle Konten aus /etc/gamemode.ini (waehrend eines Spiels
# Energiemodus "Power"). Die alte Kopie im Konto weg, sonst gilt sie weiter; eine selbst geaenderte Datei bleibt,
# nur die Zeile "defaultgov=schedutil" faellt weg (auf Macs ab 2016 gibt es diesen Regler nicht, die CPU bliebe
# nach dem Spiel auf voller Leistung).
[ -f /etc/gamemode.ini ] || exit 1
F=$HOME/.config/gamemode.ini
[ -f "$F" ] || exit 0
kern() { grep -v -E '^[[:space:]]*(;|#|$)' "$1" | tr -d ' \t'; }
ALT='[general]
desiredgov=performance
defaultgov=schedutil
[custom]
start=xfconf-query-cxfwm4-p/general/use_compositing-sfalse
end=xfconf-query-cxfwm4-p/general/use_compositing-strue'
if [ "$(kern "$F")" = "$ALT" ]; then rm -f "$F"; echo "alte boskoop-Vorgabe entfernt"
else sed -i '/^[[:space:]]*defaultgov[[:space:]]*=[[:space:]]*schedutil[[:space:]]*$/d' "$F"; echo "eigene Datei behalten"; fi
exit 0
