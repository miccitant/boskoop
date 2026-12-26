#!/bin/sh
# Apfel-Menue oben links wie am Mac (Ueber diesen Mac, Systemeinstellungen, App Store, Programme,
# Sofort beenden ⌥⌘⎋, Ruhezustand, Neustart, Ausschalten, Sperren ⌃⌘Q, Abmelden ⇧⌘Q) fuer ALLE Konten,
# dazu ein "Programme"-Symbol im Dock. Konten duerfen dabei angemeldet sein.
#   sudo sh einrichten.sh        Rueckgaengig: sudo sh zurueck.sh
D=$(dirname "$(readlink -f "$0")")
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
B=$D/../..   # Repo-Ordner (oder Ordner mit allen Dateien nebeneinander)
datei() { for f in "$D/$1" "$B/$2"; do [ -f "$f" ] && { echo "$f"; return; }; done; echo "FEHLT: $1" >&2; }

# Programmteile systemweit (gehoeren keinem Paket: Mint-Updates lassen sie in Ruhe)
install -Dm755 -t /usr/local/bin "$D/boskoop-apfel" "$D/boskoop-apfelmenue" "$D/boskoop-apfelmenue-zeigen"
install -Dm755 "$D/apfelmenue-konto" /usr/share/boskoop/apfelmenue/apfelmenue-konto
install -Dm644 "$D/boskoop-apfelmenue.desktop" /usr/share/boskoop/apfelmenue/boskoop-apfelmenue.desktop
install -Dm644 "$D/autostart-boskoop-apfelmenue.desktop" /etc/xdg/autostart/boskoop-apfelmenue.desktop
install -Dm644 "$D/boskoop-programme.desktop" /usr/share/applications/boskoop-programme.desktop
# Seriennummer fuer "Ueber diesen Mac" lesbar (beim Start und gleich jetzt)
install -Dm644 "$D/boskoop-seriennummer.tmpfiles" /etc/tmpfiles.d/boskoop-seriennummer.conf
systemd-tmpfiles --create /etc/tmpfiles.d/boskoop-seriennummer.conf 2>/dev/null || true
install -Dm644 "$(datei boskoop-apfel.svg iso/boskoop-apfel.svg)" /usr/share/icons/hicolor/scalable/apps/boskoop-apfel.svg
gtk-update-icon-cache -f -q /usr/share/icons/hicolor 2>/dev/null || true
# Englische Texte (die Programme sind Deutsch geschrieben)
if [ -f "$B/sprachen/mo-bauen.py" ]; then python3 -I "$B/sprachen/mo-bauen.py" /usr/share/locale >/dev/null
elif [ -f "$D/boskoop.mo" ]; then install -Dm644 "$D/boskoop.mo" /usr/share/locale/en/LC_MESSAGES/boskoop.mo; fi
# "Sofort beenden" braucht die Fensterliste (sonst oeffnet sich die Aufgabenverwaltung)
dpkg -s gir1.2-wnck-3.0 >/dev/null 2>&1 || apt-get install -y -q gir1.2-wnck-3.0 >/dev/null 2>&1 || \
    echo "Hinweis: gir1.2-wnck-3.0 nicht installiert, Sofort beenden nimmt die Aufgabenverwaltung."

KONTO_SKRIPT=/usr/share/boskoop/apfelmenue/apfelmenue-konto
for XML in /home/*/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml; do
    [ -f "$XML" ] || continue
    KONTO=$(stat -c %U "$XML"); KID=$(id -u "$KONTO"); KH=$(getent passwd "$KONTO" | cut -d: -f6)
    if { pgrep -u "$KONTO" -x xfce4-session || pgrep -u "$KONTO" -x xfce4-panel || pgrep -u "$KONTO" -x xfconfd; } >/dev/null 2>&1 && [ -S /run/user/$KID/bus ]; then
        # angemeldet: in der laufenden Sitzung (wirkt sofort); Bildschirm der Sitzung fuer die Leiste
        SP=$(pgrep -u "$KONTO" -x xfce4-session | head -n1)
        DSP=$(tr '\0' '\n' 2>/dev/null < /proc/${SP:-0}/environ | sed -n 's/^DISPLAY=//p'); XA=$(tr '\0' '\n' 2>/dev/null < /proc/${SP:-0}/environ | sed -n 's/^XAUTHORITY=//p')
        runuser -u "$KONTO" -- env HOME="$KH" DISPLAY="${DSP:-:0}" XAUTHORITY="${XA:-$KH/.Xauthority}" \
            DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KID/bus \
            sh $KONTO_SKRIPT "${1:-an}"
    else
        # abgemeldet: mit eigenem D-Bus, Einstellungen werden direkt gespeichert
        runuser -u "$KONTO" -- env HOME="$KH" OFFLINE=1 dbus-run-session -- sh $KONTO_SKRIPT "${1:-an}" 2>/dev/null
        echo "$KONTO ist abgemeldet: wirkt beim nächsten Anmelden."
    fi
done
[ "${1:-an}" = an ] && echo "Fertig. Oben links ist jetzt das Apfel-Menü, im Dock das Symbol „Programme“."
# Mac-Kuerzel in allen Programm-Menues (⌘S statt Strg+S)
for k in "$D/mac-kuerzel/einrichten.sh" "$B/programme/mac-kuerzel/einrichten.sh"; do
    [ -f "$k" ] && { sh "$k" "${1:-an}"; break; }
done
