#!/bin/sh
# Globales App-Menue wie am Mac (Menueleiste oben zeigt das Menue des aktiven Programms).
# Fuer das angemeldete Konto, OHNE sudo starten:   sh einrichten.sh
# Weitere (abgemeldete) Konten:                    sudo sh einrichten.sh --konto NAME
# Rueckgaengig:                                    sh zurueck.sh
set -e
H=$(dirname "$(readlink -f "$0")")
if [ "$1" = --konto ]; then
  U=$2; [ -n "$U" ] || { echo "Kontoname fehlt"; exit 1; }
  if who | grep -q "^$U "; then echo "$U ist angemeldet. Bitte zuerst abmelden."; exit 1; fi
  loginctl terminate-user "$U" 2>/dev/null || true; sleep 1   # sonst ueberschreibt xfconfd die Dateien
  UH=$(getent passwd "$U" | cut -d: -f6)
  python3 -I "$H/konto-xml.py" "$UH" an
  chown "$U:$U" "$UH/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml" \
                "$UH/.config/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml"
  echo "Fertig fuer $U. Beim naechsten Anmelden aktiv."
  exit 0
fi
command -v appmenu-registrar >/dev/null 2>&1 || dpkg -s xfce4-appmenu-plugin >/dev/null 2>&1 || \
  { echo "Bitte zuerst installieren: sudo apt install xfce4-appmenu-plugin appmenu-gtk3-module appmenu-gtk2-module appmenu-registrar"; exit 1; }
sh "$H/sitzung.sh" an
echo "Fertig. Programme, die jetzt neu gestartet werden, zeigen ihr Menue oben."
