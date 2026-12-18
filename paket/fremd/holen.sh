#!/bin/sh
# Holt die Pakete aus paket/fremd/liste nach ZIEL und prueft ihre Pruefsumme.
#   sh paket/fremd/holen.sh ZIEL
# Benutzt vom Paketquellen-Bau (.github/workflows/paketquelle.yml) und vom ISO-Bau (iso/iso-bauen.sh).
# Reihenfolge der Quellen: die eigene Quelle der Zeile (5. Spalte, z. B. eine PPA), Ubuntu, ein zweiter Ubuntu-Spiegel, zuletzt die boskoop-Paketquelle selbst
# (falls Ubuntu die Datei einmal aus dem Pool nimmt). Passt die Pruefsumme nicht, wird die Datei verworfen.
set -e
C=$(cd "$(dirname "$0")/../.." && pwd)
Z=${1:?Zielordner fehlt}; mkdir -p "$Z"
QUELLEN="${FREMD_QUELLEN:-https://archive.ubuntu.com/ubuntu http://de.archive.ubuntu.com/ubuntu https://miccitant.github.io/boskoop/apt}"
fehlt=0
grep -v '^[[:space:]]*\(#\|$\)' "$C/paket/fremd/liste" | while read -r paket version summe pfad quelle; do
    n=${pfad##*/}
    if [ -f "$Z/$n" ] && [ "$(sha256sum < "$Z/$n" | cut -c1-64)" = "$summe" ]; then echo "$n schon da"; continue; fi
    ok=""
    for q in $quelle $QUELLEN; do
        case $q in *github.io*) u="$q/pool/main/$n" ;; *) u="$q/$pfad" ;; esac
        if curl -fsSL --retry 3 -o "$Z/$n.neu" "$u" 2>/dev/null && [ "$(sha256sum < "$Z/$n.neu" | cut -c1-64)" = "$summe" ]; then
            mv "$Z/$n.neu" "$Z/$n"; ok=1; echo "$n von $q"; break
        fi
        rm -f "$Z/$n.neu"
    done
    [ -n "$ok" ] || { echo "FEHLER: $paket $version nicht zu holen (oder Pruefsumme falsch)" >&2; exit 1; }
done
