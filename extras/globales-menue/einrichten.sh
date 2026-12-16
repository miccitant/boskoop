#!/bin/sh
# Globales App-Menue wie am Mac (Menueleiste oben zeigt das Menue des aktiven Programms).
# Fuer das angemeldete Konto, OHNE sudo starten:   sh einrichten.sh
# Weitere (abgemeldete) Konten:                    sudo sh einrichten.sh --konto NAME
# Rueckgaengig:                                    sh zurueck.sh
set -e
H=$(dirname "$(readlink -f "$0")")
if [ "$1" = --konto ]; then
  U=$2; [ -n "$U" ] || { echo "Kontoname fehlt"; exit 1; }
  [ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
  UH=$(getent passwd "$U" | cut -d: -f6)
  [ -n "$UH" ] && [ "$U" != root ] || { echo "Konto $U gibt es nicht."; exit 1; }
  if who | grep -q "^$U "; then echo "$U ist angemeldet. Bitte zuerst abmelden."; exit 1; fi
  loginctl terminate-user "$U" 2>/dev/null || true; sleep 1   # sonst ueberschreibt xfconfd die Dateien
  # Mit den Rechten des Kontos arbeiten, nie als root: sonst koennte das Konto ueber
  # symbolische Links Systemdateien ueberschreiben lassen. Das Skript kommt ueber stdin,
  # weil das Konto den Ordner dieses Skripts oft nicht lesen darf.
  cd /
  runuser -u "$U" -- python3 -I - "$UH" an < "$H/konto-xml.py"
  echo "Fertig fuer $U. Beim naechsten Anmelden aktiv."
  exit 0
fi
command -v appmenu-registrar >/dev/null 2>&1 || dpkg -s xfce4-appmenu-plugin >/dev/null 2>&1 || \
  { echo "Bitte zuerst installieren: sudo apt install xfce4-appmenu-plugin appmenu-gtk3-module appmenu-gtk2-module appmenu-registrar"; exit 1; }
sh "$H/sitzung.sh" an
echo "Fertig. Programme, die jetzt neu gestartet werden, zeigen ihr Menue oben."
