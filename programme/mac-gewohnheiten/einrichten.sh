#!/bin/sh
# Mac-Gewohnheiten fuer ALLE Konten (Konten duerfen dabei angemeldet sein):
#   Spotlight (⌘ Leertaste), Uebersicht (Leertaste im Finder), Bildschirmfotos (⇧⌘3/4/5 auf den Schreibtisch),
#   Mission Control (drei Finger nach oben, F3, ⌃↑), aktive Ecken, LocalSend (AirDrop-Ersatz),
#   Time Machine (Timeshift unter Mac-Namen).  Finder-Tasten (Enter, ⌘⌫, ⌘↓, ⌘↑) macht Toshy schon.
#   sudo sh einrichten.sh        Rueckgaengig: sudo sh zurueck.sh
#   OHNE_LOCALSEND=1 sudo sh einrichten.sh   LocalSend nicht installieren (ca. 300 MB Download)
D=$(dirname "$(readlink -f "$0")")
B=$(cd "$D/../.." && pwd)     # Repo-Ordner
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
S=/usr/share/boskoop/mac-gewohnheiten
inst() { apt-get install -y -q --no-install-recommends "$@" >/dev/null 2>&1; }

echo "1/6 Programme ..."
# Uebersicht braucht PDF- und Film-Anzeige, aktive Ecken werden hier gebaut
inst gir1.2-poppler-0.18 gir1.2-gst-plugins-base-1.0 gstreamer1.0-gtk3 xfce4-screenshooter xfdashboard wmctrl plocate \
    || echo "Hinweis: nicht alle Pakete installiert (kein Internet?)"
install -Dm755 "$D/spotlight/boskoop-spotlight.sh" /usr/local/bin/boskoop-spotlight
install -Dm755 "$D/spotlight/boskoop-spotlight" /usr/local/bin/boskoop-spotlight-fenster
install -Dm644 "$D/spotlight/autostart-boskoop-spotlight.desktop" /etc/xdg/autostart/boskoop-spotlight.desktop
install -Dm755 -t /usr/local/bin "$D/uebersicht/boskoop-uebersicht" \
    "$D/bildschirmfoto/boskoop-bildschirmfoto" "$D/bildschirmfoto/boskoop-aufnahme" "$D/bildschirmfoto/boskoop-markieren" "$D/mission-control/boskoop-mission-control" \
    "$D/mission-control/boskoop-ecken-einstellen"
# aktive Ecken und Mission Control werden hier gebaut (kleine C-Programme)
bauen() {
    cc -O2 -o /usr/local/bin/boskoop-ecken "$D/mission-control/boskoop-ecken.c" $(pkg-config --cflags --libs cairo) -lX11 -lXi -lXrandr -lXfixes -lm && \
    cc -O2 -o /usr/local/bin/boskoop-vollbild-raum "$D/mission-control/boskoop-vollbild-raum.c" -lX11 -lXrandr && \
    cc -O2 -o /usr/local/bin/boskoop-mission "$D/mission-control/boskoop-mission.c" \
        $(pkg-config --cflags --libs x11 xcomposite xrender xft xrandr xdamage gio-2.0) -lm && \
    cc -O2 -o /usr/local/bin/boskoop-wischen "$D/mission-control/boskoop-wischen.c" \
        $(pkg-config --cflags --libs x11 xcomposite xrender xfixes xext xrandr gio-2.0) -lm && \
    cc -O2 -o /usr/local/bin/boskoop-auswahl "$D/bildschirmfoto/boskoop-auswahl.c" \
        $(pkg-config --cflags --libs x11 xcomposite xrender xext xtst gdk-pixbuf-2.0) -lm && \
    cc -O2 -o /usr/local/bin/boskoop-miniatur "$D/bildschirmfoto/boskoop-miniatur.c" \
        $(pkg-config --cflags --libs gtk+-3.0 x11) -lm
}
if ! bauen 2>/dev/null; then
    inst gcc libc6-dev pkg-config libx11-dev libxi-dev libxrandr-dev libxcomposite-dev libxrender-dev libxft-dev libxdamage-dev libxfixes-dev libglib2.0-dev libxext-dev libxtst-dev libgdk-pixbuf-2.0-dev libgtk-3-dev
    bauen || echo "Hinweis: aktive Ecken / Mission Control nicht gebaut"
fi
install -Dm644 "$D/mission-control/ecken.conf" /etc/xdg/boskoop/ecken.conf
install -Dm644 "$D/mission-control/boskoop-ecken.desktop" /etc/xdg/autostart/boskoop-ecken.desktop
install -Dm644 "$D/mission-control/boskoop-vollbild-raum.desktop" /etc/xdg/autostart/boskoop-vollbild-raum.desktop
install -Dm644 "$D/bildschirmfoto/boskoop-miniatur.desktop" /etc/xdg/autostart/boskoop-miniatur.desktop
install -Dm644 -t /usr/share/applications "$D/mission-control/boskoop-ecken-einstellen.desktop" "$D/mission-control/mission-control.desktop" \
    "$D/spotlight/boskoop-spotlight.desktop"
install -Dm755 "$D/../teilen/boskoop-teilen" /usr/local/bin/boskoop-teilen
install -Dm755 -t $S "$D/gewohnheiten-konto" "$D/toshy-bildschirmfoto.py" "$D/localsend-aktion.py"
install -Dm644 "$D/touchegg.conf" $S/touchegg.conf

echo "2/6 Einmachglas (Datensicherung) ..."
# Timeshift heisst im Menue "Einmachglas" (Datensicherung wie Time Machine am Mac) (eigene Kopie in /usr/local: Updates von Timeshift lassen sie in Ruhe)
T=/usr/share/applications/timeshift-gtk.desktop
if [ -f $T ]; then
    mkdir -p /usr/local/share/applications
    sed -E -e '/^(Name|GenericName|Comment|Keywords)(\[[^]]*\])?=/d' \
        -e 's/^\[Desktop Entry\]$/[Desktop Entry]\nName=Preserves\nName[de]=Einmachglas\nGenericName=Backup (Timeshift)\nGenericName[de]=Datensicherung (Timeshift)\nComment=Make backups and go back to an earlier state\nComment[de]=Sicherungen anlegen und zu einem früheren Stand zurückkehren\nKeywords=Timeshift;Time Machine;Einmachglas;Preserves;Backup;Restore;Sicherung;Datensicherung;Wiederherstellen;/' \
        $T > /usr/local/share/applications/timeshift-gtk.desktop
else
    echo "Hinweis: Timeshift ist nicht installiert."
fi

echo "3/6 LocalSend (AirDrop-Ersatz) ..."
if [ -z "$OHNE_LOCALSEND" ]; then
    flatpak info --system org.localsend.localsend_app >/dev/null 2>&1 || \
        flatpak install -y --noninteractive --system flathub org.localsend.localsend_app >/dev/null 2>&1 || \
        echo "Hinweis: LocalSend nicht installiert (kein Internet?)"
    # im lokalen Netz erreichbar sein (Firewall; nur in Netzen, die als Zuhause gemerkt sind)
    if command -v ufw >/dev/null && [ -x /usr/local/sbin/boskoop-firewall ]; then
        /usr/local/sbin/boskoop-firewall vorgaben >/dev/null 2>&1 || true
    fi
fi

echo "4/6 Übersetzungen ..."
[ -f "$B/sprachen/mo-bauen.py" ] && python3 -I "$B/sprachen/mo-bauen.py" /usr/share/locale >/dev/null
update-desktop-database -q /usr/share/applications 2>/dev/null || true

echo "5/6 Konten ..."
sh "$D/konten.sh" an
# neue Konten bekommen die Gesten ueber /etc/skel
install -Dm644 $S/touchegg.conf /etc/skel/.config/touchegg/touchegg.conf

echo "6/6 Spürnase mit Übersicht (Leertaste) ..."
if [ -x /usr/local/sbin/boskoop-wache ] && grep -qs '^thunar=an' /etc/boskoop/wache.conf; then
    # die boskoop-Wache baut den Finder mit der neuen Aenderung (dauert einige Minuten)
    if [ -f "$B/programme/updatefest/einrichten.sh" ]; then sh "$B/programme/updatefest/einrichten.sh" >/dev/null; fi
    boskoop-wache | grep -i -E 'finder|fehl' || true
    # laufende Finder beenden, damit der neue gilt (offene Fenster gehen zu)
    for KID in $(loginctl list-users --no-legend 2>/dev/null | awk '{print $1}'); do
        K=$(id -nu "$KID" 2>/dev/null) || continue
        [ -S /run/user/$KID/bus ] && runuser -u "$K" -- env DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KID/bus thunar -q 2>/dev/null
    done
else
    echo "Hinweis: Die Leertaste in der Spürnase braucht das boskoop-Thunar (programme/thunar-blass) und die boskoop-Wache."
fi
echo "Fertig. ⌘ Leertaste: Lupe. Leertaste in der Spürnase: Übersicht. ⇧⌘3/4/5: Bildschirmfoto. F3 oder drei Finger nach oben: Vogelperspektive."
