#!/bin/sh
# Prueft an einer entpackten xfwm4-Quelle (ohne zu bauen, ohne root) die Sperre (sperre-dunkel.patch):
#   sh programme/fenster-genie/pruefen-sperre.sh QUELLORDNER
# QUELLORDNER z. B. so holen (wie deb-bauen.sh, signiert geprueft):
#   D=$(sh programme/updatefest/quelle-holen.sh xfwm4 4.18.0-1build3 universe "noble noble-updates noble-security" \
#       http://archive.ubuntu.com/ubuntu http://de.archive.ubuntu.com/ubuntu) && dpkg-source -x "$D" quelle
# 1. alle Patches passen in der Reihenfolge von deb-bauen.sh
# 2. Aendert sich _BOSKOOP_GESPERRT, waehrend der Compositor aus ist, darf der gemerkte Zustand nicht stehen
#    bleiben: sonst bliebe nach dem Entsperren alles schwarz (nur die Sperre gemalt), sobald er wieder an ist.
P=$(cd "$(dirname "$0")" && pwd)
Q=$(realpath "${1:?Quellordner fehlt (siehe Kopf)}")
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cp -a "$Q" "$T/q"; cd "$T/q" || exit 2
FEHLER=0
for p in $(grep -o '"\$P/[a-z-]*\.patch"' "$P/deb-bauen.sh" | sed 's/"\$P\///; s/"//'); do
    patch -p0 -s --no-backup-if-mismatch --forward < "$P/$p" >/dev/null 2>&1 || { echo "  FEHLER  $p passt nicht"; FEHLER=1; }
done
[ $FEHLER = 0 ] && echo "  ok      alle Patches passen in der Reihenfolge von deb-bauen.sh"
# der Zweig fuer _BOSKOOP_GESPERRT in compositorHandlePropertyNotify, bis zu seinem return
z=$(awk '/if \(ev->atom == gesperrt_atom\)/{a=1} a{print} a&&/return;/{exit}' src/compositor.c)
if echo "$z" | grep -q 'boskoop_gesperrt = -1'; then echo "  ok      Sperre bei ausgeschaltetem Compositor wird beim nächsten Malen neu gelesen"
else echo "  FEHLER  Sperre bei ausgeschaltetem Compositor geht verloren (danach bleibt alles schwarz)"; FEHLER=1; fi
[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
