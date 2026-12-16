#!/bin/sh
# Globales App-Menue wieder entfernen (angemeldetes Konto, ohne sudo).
# Abgemeldetes Konto: sudo sh zurueck.sh --konto NAME
H=$(dirname "$(readlink -f "$0")")
if [ "$1" = --konto ]; then
  U=$2; [ -n "$U" ] || { echo "Kontoname fehlt"; exit 1; }
  [ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
  UH=$(getent passwd "$U" | cut -d: -f6)
  [ -n "$UH" ] && [ "$U" != root ] || { echo "Konto $U gibt es nicht."; exit 1; }
  if who | grep -q "^$U "; then echo "$U ist angemeldet. Bitte zuerst abmelden."; exit 1; fi
  loginctl terminate-user "$U" 2>/dev/null || true; sleep 1
  # Mit den Rechten des Kontos arbeiten, nie als root (siehe einrichten.sh)
  cd /
  runuser -u "$U" -- python3 -I - "$UH" aus < "$H/konto-xml.py" || exit 1
  exit 0
fi
sh "$H/sitzung.sh" aus
