#!/bin/sh
# Prueft die Fenstermanager-Aenderungen an einer entpackten xfwm4-Quelle (ohne zu bauen, ohne root):
#   sh programme/fenster-genie/pruefen-patches.sh QUELLORDNER
# QUELLORDNER z. B. so holen (wie deb-bauen.sh, signiert geprueft):
#   D=$(sh programme/updatefest/quelle-holen.sh xfwm4 4.18.0-1build3 universe "noble noble-updates noble-security" \
#       http://archive.ubuntu.com/ubuntu http://de.archive.ubuntu.com/ubuntu) && dpkg-source -x "$D" quelle
# 1. alle Patches passen in der Reihenfolge von deb-bauen.sh
# 2. Fenster bleiben nicht unsichtbar: wo eine Einblendung vor dem ersten Bild endet, kommt die Deckkraft zurueck;
#    wer eine Genie-Animation wegwirft, gibt das Fenster wieder frei (genie_hidden).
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
# Zweig "noch nie gezeichnet und nicht mehr sichtbar" in einblenden_tick: setzt die Deckkraft zurueck
z=$(awk '/^einblenden_tick/{a=1} a&&/if \(e->start == 0\)/{b=1} b{print} b&&/continue;/{n++} b&&n==2{exit}' $C)
if echo "$z" | grep -q 'set_win_opacity (cw, e->ziel)'; then echo "  ok      abgebrochene Einblendung stellt die Deckkraft zurueck"
else echo "  FEHLER  abgebrochene Einblendung laesst das Fenster bei 2 % Deckkraft"; FEHLER=1; fi
z=$(awk '/^genie_free \(GenieAnim/{a=1} a{print} a&&/^}/{exit}' $C)
if echo "$z" | grep -q 'genie_hidden = FALSE'; then echo "  ok      weggeworfene Genie-Animation gibt das Fenster frei"
else echo "  FEHLER  weggeworfene Genie-Animation laesst das Fenster versteckt"; FEHLER=1; fi
z=$(awk '/^genie_restore \(CWindow/{a=1} a{print} a&&/return;/{exit}' $C)
if echo "$z" | grep -q 'genie_hidden = FALSE'; then echo "  ok      Wiederherstellen ohne Animation zeigt das Fenster"
else echo "  FEHLER  Wiederherstellen ohne Animation (Groesse geaendert, Zoom, Effekt aus) laesst es versteckt"; FEHLER=1; fi
[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
