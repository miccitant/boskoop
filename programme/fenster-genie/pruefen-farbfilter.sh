#!/bin/sh
# Prueft an einer entpackten xfwm4-Quelle (ohne zu bauen, ohne root), dass der Farbfilter einen Neustart
# des Fenstermanagers uebersteht:
#   sh programme/fenster-genie/pruefen-farbfilter.sh QUELLORDNER
# QUELLORDNER z. B. so holen (wie deb-bauen.sh, signiert geprueft):
#   D=$(sh programme/updatefest/quelle-holen.sh xfwm4 4.18.0-1build3 universe "noble noble-updates noble-security" \
#       http://archive.ubuntu.com/ubuntu http://de.archive.ubuntu.com/ubuntu) && dpkg-source -x "$D" quelle
# 1. alle Patches passen in der Reihenfolge von deb-bauen.sh
# 2. beim Start des Compositors wird ein schon gesetzter Filter (_BOSKOOP_FARBFILTER) gelesen; frueher nur bei
#    einer Aenderung, nach "xfwm4 --replace" (z.B. nach jedem Update) waren die Farben wieder normal
# 3. das Filter-Programm wird fuer einen neuen GL-Kontext neu gebaut (Compositor aus und wieder an)
P=$(cd "$(dirname "$0")" && pwd)
Q=$(realpath "${1:?Quellordner fehlt (siehe Kopf)}")
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cp -a "$Q" "$T/q"; cd "$T/q" || exit 2
FEHLER=0
for p in $(grep -o '"\$P/[a-z-]*\.patch"' "$P/deb-bauen.sh" | sed 's/"\$P\///; s/"//'); do
    patch -p0 -s --no-backup-if-mismatch --forward < "$P/$p" >/dev/null 2>&1 || { echo "  FEHLER  $p passt nicht"; FEHLER=1; }
done
[ $FEHLER = 0 ] && echo "  ok      alle Patches passen in der Reihenfolge von deb-bauen.sh"
C=src/compositor.c
z=$(awk '/^compositorManageScreen \(/{a=1} a{print} a&&/^}/{exit}' $C)
if echo "$z" | grep -q 'boskoop_filter_lesen (screen_info'; then echo "  ok      Start des Compositors liest den eingestellten Farbfilter"
else echo "  FEHLER  nach einem Neustart des Fenstermanagers ist der Farbfilter weg"; FEHLER=1; fi
z=$(awk '/^boskoop_filter_programm \(/{a=1} a{print} a&&/^}/{exit}' $C)
if echo "$z" | grep -q 'glx_context' && echo "$z" | grep -q 'boskoop_filter_prog = 0;'; then
    echo "  ok      neuer GL-Kontext bekommt ein neues Filter-Programm"
else echo "  FEHLER  Filter-Programm aus einem alten GL-Kontext wird weiterbenutzt"; FEHLER=1; fi
[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
