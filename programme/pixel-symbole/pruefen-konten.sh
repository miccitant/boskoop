#!/bin/sh
# Prueft, dass das Kalenderblatt in den Konten mit den Rechten des jeweiligen Kontos aufgefrischt wird und der
# Lauf mit Systemrechten nur Themen anfasst, die dem System gehoeren.
# Legt dafuer ein Test-Konto an und loescht es wieder. Darum nur in einem Wegwerf-System (Container, VM), als root:
#   BOSKOOP_WEGWERF=1 sh programme/pixel-symbole/pruefen-konten.sh
[ "$(id -u)" = 0 ] && [ "$BOSKOOP_WEGWERF" = 1 ] || {
    echo "Nur als root in einem Wegwerf-System: BOSKOOP_WEGWERF=1 sh $0"; exit 2; }
P=$(cd "$(dirname "$0")/.." && pwd)
W=$(mktemp -d); chmod 755 "$W"
KONTO=bskpruef$$
aufraeumen() { userdel "$KONTO" >/dev/null 2>&1; rm -rf "$W"; }
trap aufraeumen EXIT
useradd -M -U -s /bin/sh "$KONTO" || { echo "Test-Konto liess sich nicht anlegen"; exit 2; }
NR=$(id -u "$KONTO")
FEHLER=0
ok() { echo "  ok      $1"; }
fehler() { echo "  FEHLER  $1"; FEHLER=1; }
pruef() { if [ "$2" = "$3" ]; then ok "$1"; else fehler "$1 (ist: $2, soll: $3)"; fi; }

TAG=$(date +%-d)
Q=$W/usr/share/boskoop/pixel-symbole
mkdir -p "$Q/symbole/kalender" "$W/usr/share/boskoop/feinschliff-symbole/symbole/kalender" \
         "$W/usr/local/bin" "$W/usr/local/sbin"
cp "$P/pixel-symbole/namen.txt" "$Q/"
cp "$P/pixel-symbole/symbole/kalender/$TAG.svg" "$Q/symbole/kalender/"
cp "$P/feinschliff-symbole/symbole/kalender/$TAG.svg" "$W/usr/share/boskoop/feinschliff-symbole/symbole/kalender/"
install -m755 "$P/pixel-symbole/boskoop-kalender-heute" "$W/usr/local/bin/"
install -m755 "$P/pixel-symbole/boskoop-als-konto" "$W/usr/local/sbin/"
K=$W/usr/local/sbin/boskoop-als-konto
NAME=$(awk '$1=="kalender"{print $2; exit}' "$Q/namen.txt")
alt() { mkdir -p "$1"; echo alt > "$1/$NAME.svg"; }

# Themen des Systems: eines gehoert root, eines (falsch eingerichtet) einem Konto
alt "$W/usr/share/icons/WhiteSur/boskoop-pixel/scalable"
alt "$W/usr/share/icons/WhiteSur-fremd/boskoop-pixel/scalable"; chown -R "$KONTO": "$W/usr/share/icons/WhiteSur-fremd"
alt "$W/usr/share/icons/boskoop-feinschliff/symbole"
# Konten: eines mit eigenem Thema, ein Ordner ohne Konto (gehoert root)
alt "$W/home/eins/.local/share/icons/WhiteSur/boskoop-pixel/scalable"
alt "$W/home/eins/.local/share/icons/boskoop-feinschliff/symbole"; chown -R "$KONTO": "$W/home/eins"
alt "$W/home/niemand/.local/share/icons/WhiteSur/boskoop-pixel/scalable"

echo "boskoop-als-konto:"
pruef "Befehl laeuft mit der Nummer des Kontos" "$(sh "$K" "$W/home/eins" id -u)" "$NR"
pruef "keine Gruppe von root dabei" "$(sh "$K" "$W/home/eins" id -G | tr ' ' '\n' | grep -cx 0)" 0
pruef "HOME zeigt in den Ordner des Kontos" "$(sh "$K" "$W/home/eins" sh -c 'echo "$HOME"')" "$W/home/eins"
pruef "Umgebung ist frisch (nichts von root vererbt)" "$(GEHEIM=1 sh "$K" "$W/home/eins" sh -c 'echo "${GEHEIM:-leer}"')" leer
pruef "spaeter keine neuen Rechte mehr moeglich" \
    "$(sh "$K" "$W/home/eins" awk '/^NoNewPrivs/{print $2}' /proc/self/status)" 1
pruef "Ordner ohne Konto (gehoert root): nichts ausgefuehrt" "$(sh "$K" "$W/home/niemand" id -u; echo "rc=$?")" "rc=0"
pruef "Ordner, den es nicht gibt: nichts ausgefuehrt" "$(sh "$K" "$W/home/fehlt" id -u; echo "rc=$?")" "rc=0"
pruef "ohne Systemrechte aufgerufen: nichts ausgefuehrt" \
    "$(setpriv --reuid="$NR" --regid="$NR" --clear-groups sh "$K" "$W/home/eins" id -u; echo "rc=$?")" "rc=0"

echo "boskoop-kalender-heute (als root):"
BOSKOOP_WURZEL=$W sh "$W/usr/local/bin/boskoop-kalender-heute"
B=$Q/symbole/kalender/$TAG.svg
F=$W/usr/share/boskoop/feinschliff-symbole/symbole/kalender/$TAG.svg
gleich() { cmp -s "$1" "$2" && echo ja || echo nein; }
besitzer() { stat -c %u "$1"; }
z=$W/usr/share/icons/WhiteSur/boskoop-pixel/scalable/$NAME.svg
pruef "Thema des Systems: Blatt von heute" "$(gleich "$B" "$z")" ja
pruef "Thema des Systems: gehoert root" "$(besitzer "$z")" 0
pruef "Feinschliff im System: Blatt von heute" "$(gleich "$F" "$W/usr/share/icons/boskoop-feinschliff/symbole/$NAME.svg")" ja
pruef "Thema im System, das nicht root gehoert: nicht angefasst" \
    "$(cat "$W/usr/share/icons/WhiteSur-fremd/boskoop-pixel/scalable/$NAME.svg")" alt
z=$W/home/eins/.local/share/icons/WhiteSur/boskoop-pixel/scalable/$NAME.svg
pruef "Thema im Konto: Blatt von heute" "$(gleich "$B" "$z")" ja
pruef "Thema im Konto: vom Konto selbst geschrieben" "$(besitzer "$z")" "$NR"
z=$W/home/eins/.local/share/icons/boskoop-feinschliff/symbole/$NAME.svg
pruef "Feinschliff im Konto: Blatt von heute" "$(gleich "$F" "$z")" ja
pruef "Feinschliff im Konto: vom Konto selbst geschrieben" "$(besitzer "$z")" "$NR"
pruef "Ordner ohne Konto: nicht angefasst" \
    "$(cat "$W/home/niemand/.local/share/icons/WhiteSur/boskoop-pixel/scalable/$NAME.svg")" alt

echo "Skripte:"
for s in boskoop-kalender-heute einrichten.sh zurueck.sh; do
    pruef "$s wechselt keinen Besitzer" "$(grep -c 'chown' "$P/pixel-symbole/$s")" 0
done

[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
