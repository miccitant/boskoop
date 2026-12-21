#!/bin/sh
# Prueft den Import bei voller Platte: sofort aufhoeren statt je Datei drei Versuche mit Pause (bei 1000 Fotos
# Stunden). Ohne iPhone, ohne root: eigener Einhaengebereich (unshare -rm) mit einer 1-MB-Ramdisk als Ziel.
#   sh programme/iphone-fotos/pruefen-platte-voll.sh
H=$(cd "$(dirname "$0")" && pwd)
if [ -z "$FOTOS_IM_NAMENSRAUM" ]; then
    command -v unshare >/dev/null || { echo "Braucht unshare."; exit 2; }
    exec env FOTOS_IM_NAMENSRAUM=1 unshare -rm sh "$0" "$@"
fi
T=$(mktemp -d); trap 'umount "$T/ziel" 2>/dev/null; rm -rf "$T"' EXIT
mkdir -p "$T/DCIM/100APPLE" "$T/ziel" "$T/home"
mount -t tmpfs -o size=1M none "$T/ziel" || { echo "tmpfs laesst sich nicht einhaengen"; exit 2; }
for i in 1 2 3 4 5 6; do head -c 600000 /dev/urandom > "$T/DCIM/100APPLE/IMG_000$i.JPG"; done
a=$(date +%s)
HOME=$T/home timeout 120 python3 -I "$H/boskoop-iphone-fotos" --test-import "$T" "$T/ziel" >/dev/null 2>"$T/log"
dauer=$(($(date +%s) - a))
FEHLER=0
if [ $dauer -le 10 ]; then echo "  ok      volle Platte: Import hoert sofort auf ($dauer s)"
else echo "  FEHLER  volle Platte: Import versucht weiter ($dauer s)"; FEHLER=1; fi
grep -q ZielFehler "$T/log" && echo "  ok      volle Platte wird als Problem des Macs erkannt" \
    || { echo "  FEHLER  volle Platte nicht erkannt: $(tail -1 "$T/log")"; FEHLER=1; }
[ -z "$(find "$T/ziel" -name '*.teil')" ] && echo "  ok      keine halben Dateien" || { echo "  FEHLER  halbe Dateien liegen"; FEHLER=1; }
[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
