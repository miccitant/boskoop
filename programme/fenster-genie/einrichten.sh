#!/bin/sh
# Genie-Effekt und gruener Knopf (Vollbild) wie am Mac, fuer schon installierte Systeme (das ISO bringt es mit).
# Baut den Fenstermanager (xfwm4) einmal mit der boskoop-Aenderung (auf alten Macs ca. 5 Minuten),
# meldet ihn bei der boskoop-Wache an (passt ihn nach Updates wieder an) und startet ihn in allen
# angemeldeten Konten neu (Fenster bleiben offen).
#   sudo sh einrichten.sh        Rueckgaengig: sudo sh zurueck.sh
set -e
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
D=$(cd "$(dirname "$0")" && pwd)
P=$(cd "$D/.." && pwd)          # Ordner "programme"
K=/etc/boskoop/wache.conf
an() { if grep -qs '^xfwm4=' $K; then sed -i 's/^xfwm4=.*/xfwm4=an/' $K; elif [ -f $K ]; then echo xfwm4=an >> $K; fi; }
an
echo "== Wache einrichten und Fenstermanager bauen (dauert ein paar Minuten) ..."
sh "$P/updatefest/einrichten.sh" >/dev/null
# die Wache baut nur, wenn die installierte Fassung nicht die aktuelle boskoop-Fassung ist
an; /usr/local/sbin/boskoop-wache || true
if dpkg-query -W -f='${Version}' xfwm4 2>/dev/null | grep -q '+genie'; then
    echo "Fenstermanager mit Genie-Effekt: ok ($(dpkg-query -W -f='${Version}' xfwm4))"
else
    echo "Der Fenstermanager liess sich nicht bauen. Details: /var/log/boskoop-wache.log"; exit 1
fi
# in jeder laufenden Sitzung neu starten (xfwm4 --replace behaelt alle Fenster)
for KID in $(loginctl list-users --no-legend 2>/dev/null | awk '{print $1}'); do
    K2=$(id -nu "$KID" 2>/dev/null) || continue
    SP=$(pgrep -u "$K2" -x xfce4-session | head -n1); [ -n "$SP" ] || continue
    DSP=$(tr '\0' '\n' < /proc/$SP/environ | sed -n 's/^DISPLAY=//p')
    XA=$(tr '\0' '\n' < /proc/$SP/environ | sed -n 's/^XAUTHORITY=//p')
    # SESSION_MANAGER mitgeben: sonst meldet sich xfwm4 nicht bei der Sitzung an, die gespeicherte
    # Sitzung vergisst den Fenstermanager und nach dem naechsten Anmelden fehlt er (Fenster ohne Rahmen)
    PP=$(pgrep -u "$K2" -x xfce4-panel | head -n1)
    SM=$(tr '\0' '\n' < /proc/${PP:-$SP}/environ 2>/dev/null | sed -n 's/^SESSION_MANAGER=//p')
    runuser -u "$K2" -- env DISPLAY="${DSP:-:0}" XAUTHORITY="$XA" XDG_RUNTIME_DIR=/run/user/$KID DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KID/bus \
        SESSION_MANAGER="$SM" setsid xfwm4 --replace >/dev/null 2>&1 &
    echo "  $K2: Fenstermanager neu gestartet"
done
echo "Fertig. Gelber Knopf oder ⌘M: Genie-Effekt. Grüner Knopf: Vollbild (⌃⌘F zurück), mit ⌥: maximieren. ⌘Tab: Q beendet, H blendet das Programm aus."
