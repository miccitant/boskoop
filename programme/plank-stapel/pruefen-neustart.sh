#!/bin/sh
# Prueft, dass Einrichtungs-Skripte das Dock ueber seine Wache boskoop-dock neu starten (startet es nach einem
# Absturz von selbst neu) und nicht als blosses "plank": sonst kam das Dock nach dem naechsten Absturz bis zur
# naechsten Anmeldung nicht wieder.  Ohne root, aendert nichts:  sh programme/plank-stapel/pruefen-neustart.sh
P=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
FEHLER=0
# 1. kein Skript startet "plank" direkt
nackt=$(grep -rnE 'setsid( -f)? plank( |$)' "$P" --include='*.sh' | sed "s|$P/||")
if [ -z "$nackt" ]; then echo "  ok      kein Einrichtungs-Skript startet das Dock ohne seine Wache"
else echo "  FEHLER  Dock ohne Wache gestartet in:"; echo "$nackt" | sed 's/^/            /'; FEHLER=1; fi
# 2. die benutzte Zeile nimmt boskoop-dock, wenn es da ist, sonst plank
z=$(grep -rhoE "sh -c '[^']*boskoop-dock[^']*'" "$P/finder-symbol/einrichten.sh" | head -1 | sed "s/^sh -c '//; s/'\$//")
mkdir -p "$T/mit" "$T/ohne"
for d in mit ohne; do printf '#!/bin/sh\necho plank\n' > "$T/$d/plank"; done
printf '#!/bin/sh\necho boskoop-dock\n' > "$T/mit/boskoop-dock"
chmod +x "$T"/*/*
a=$(PATH="$T/mit:/usr/bin:/bin" sh -c "$z"); b=$(PATH="$T/ohne:/usr/bin:/bin" sh -c "$z")
if [ "$a $b" = "boskoop-dock plank" ]; then echo "  ok      mit boskoop-dock startet die Wache, ohne das blosse Dock"
else echo "  FEHLER  Start-Zeile: mit -> $a, ohne -> $b"; FEHLER=1; fi
[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
