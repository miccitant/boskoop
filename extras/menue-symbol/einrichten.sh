#!/bin/sh
# boskoop-Zeichen statt Linux-Mint-Logo oben links (Knopf des Whisker-Menues),
# fuer alle Konten. Aufruf: sudo sh einrichten.sh     Rueckgaengig: sudo sh zurueck.sh
SYMBOL=boskoop-zeichen
D=$(dirname "$(readlink -f "$0")")
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
SICHER=/var/lib/boskoop/menue-symbol; mkdir -p "$SICHER"

# Symbol systemweit (gehoert keinem Paket, Updates lassen es in Ruhe)
SVG="$D/boskoop-zeichen.svg"; [ -f "$SVG" ] || SVG="$D/../../iso/boskoop-zeichen.svg"
install -Dm644 "$SVG" /usr/share/icons/hicolor/scalable/apps/$SYMBOL.svg
gtk-update-icon-cache -f -q /usr/share/icons/hicolor 2>/dev/null || true

for XML in /home/*/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml; do
    [ -f "$XML" ] || continue
    KONTO=$(stat -c %U "$XML"); KID=$(id -u "$KONTO")
    if pgrep -u "$KONTO" -x xfconfd >/dev/null 2>&1 && [ -S /run/user/$KID/bus ]; then
        # Konto ist angemeldet: ueber xfconf setzen (wirkt sofort und bleibt)
        X="runuser -u $KONTO -- env DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KID/bus xfconf-query -c xfce4-panel"
        P=$($X -l -v | awk '$2=="whiskermenu"{print $1; exit}')
        [ -n "$P" ] || { echo "$KONTO: kein Whisker-Menue gefunden"; continue; }
        [ -f "$SICHER/$KONTO" ] || $X -p "$P/button-icon" 2>/dev/null > "$SICHER/$KONTO" || true
        $X -p "$P/button-icon" -n -t string -s $SYMBOL 2>/dev/null || $X -p "$P/button-icon" -s $SYMBOL
    else
        # Konto ist abgemeldet: Datei direkt aendern
        ALT=$(python3 -I "$D/knopf-setzen.py" "$XML" $SYMBOL)
        [ -f "$SICHER/$KONTO" ] || printf '%s\n' "$ALT" > "$SICHER/$KONTO"
    fi
    echo "$KONTO: boskoop-Zeichen gesetzt"
done
# Neue Konten
[ -f /etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml ] && \
    python3 -I "$D/knopf-setzen.py" /etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml $SYMBOL >/dev/null
echo "Fertig. Falls oben links noch das alte Logo ist: einmal ab- und wieder anmelden."
