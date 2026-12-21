#!/bin/sh
# Prueft an einer entpackten xfwm4-Quelle (ohne zu bauen, ohne root) den roten Knopf wie am Mac (nur-zu.patch):
#   sh programme/fenster-genie/pruefen-nur-zu.sh QUELLORDNER
# QUELLORDNER z. B. so holen (wie deb-bauen.sh, signiert geprueft):
#   D=$(sh programme/updatefest/quelle-holen.sh xfwm4 4.18.0-1build3 universe "noble noble-updates noble-security" \
#       http://archive.ubuntu.com/ubuntu http://de.archive.ubuntu.com/ubuntu) && dpkg-source -x "$D" quelle
# 1. alle Patches passen in der Reihenfolge von deb-bauen.sh (und die Kopfzeilen der Abschnitte stimmen)
# 2. Oeffnet ein Programm ein neues Fenster, wird sein verstecktes altes nur hoeflich geschlossen (WM_DELETE_WINDOW).
#    Sonst kappt clientClose die ganze Verbindung (XKillClient) - samt dem neuen Fenster.
P=$(cd "$(dirname "$0")" && pwd)
Q=$(realpath "${1:?Quellordner fehlt (siehe Kopf)}")
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cp -a "$Q" "$T/q"; cd "$T/q" || exit 2
FEHLER=0
for p in $(grep -o '"\$P/[a-z-]*\.patch"' "$P/deb-bauen.sh" | sed 's/"\$P\///; s/"//'); do
    patch -p0 -s --no-backup-if-mismatch --forward < "$P/$p" >/dev/null 2>&1 || { echo "  FEHLER  $p passt nicht"; FEHLER=1; }
done
[ $FEHLER = 0 ] && echo "  ok      alle Patches passen in der Reihenfolge von deb-bauen.sh"
z=$(awk '/^nurzu_neues_fenster \(Client/{a=1} a{print} a&&/^}/{exit}' src/client.c)
if echo "$z" | grep -q 'WM_FLAG_DELETE'; then echo "  ok      verstecktes altes Fenster wird nur höflich geschlossen"
else echo "  FEHLER  verstecktes altes Fenster ohne WM_DELETE_WINDOW: das neue Fenster stirbt mit"; FEHLER=1; fi
[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
