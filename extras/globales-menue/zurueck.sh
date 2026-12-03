#!/bin/sh
# Globales App-Menue wieder entfernen (angemeldetes Konto, ohne sudo).
# Abgemeldetes Konto: sudo sh zurueck.sh --konto NAME
H=$(dirname "$(readlink -f "$0")")
if [ "$1" = --konto ]; then
  U=$2; UH=$(getent passwd "$U" | cut -d: -f6)
  loginctl terminate-user "$U" 2>/dev/null || true; sleep 1
  python3 -I "$H/konto-xml.py" "$UH" aus
  chown "$U:$U" "$UH/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml" "$UH/.config/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml"
  exit 0
fi
sh "$H/sitzung.sh" aus
