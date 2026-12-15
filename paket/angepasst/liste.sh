#!/bin/sh
# Welche Mint/Ubuntu-Pakete boskoop mit eigenen Patches ausliefert. Einzige Quelle: die bewachen-Zeilen in
# programme/updatefest/boskoop-wache (die Wache braucht dieselbe Liste als Notfallnetz). Ein neues angepasstes
# Paket bekommt also nur dort seine Zeile; der Paketbau (paketquelle.yml) findet es von selbst.
#   sh paket/angepasst/liste.sh          je Zeile: ORDNER PAKET WERKZEUG...
#   sh paket/angepasst/liste.sh --json   ["ORDNER", ...] fuer die Matrix im Workflow
set -e
C=$(cd "$(dirname "$0")/../.." && pwd)
# Fortsetzungszeilen (\ am Ende) zusammenfuegen, dann: bewachen SCHLUESSEL "Name" PAKET KENNUNG ORDNER/deb-bauen.sh WERKZEUGE
zeilen=$(sed -e ':a' -e '/\\$/N; s/\\\n//; ta' "$C/programme/updatefest/boskoop-wache" \
    | grep -E '^bewachen [a-z0-9_]+ "' \
    | sed -E 's/^bewachen [a-z0-9_]+ "[^"]*" +//' \
    | awk '{ split($3, s, "/"); printf "%s %s", s[1], $1; for (i = 4; i <= NF; i++) printf " %s", $i; print "" }')
[ -n "$zeilen" ] || { echo "Keine bewachen-Zeilen in boskoop-wache gefunden" >&2; exit 1; }
if [ "$1" = --json ]; then
    printf '%s\n' "$zeilen" | awk 'BEGIN{printf "["} {printf "%s\"%s\"", (NR>1?",":""), $1} END{print "]"}'
else
    printf '%s\n' "$zeilen"
fi
