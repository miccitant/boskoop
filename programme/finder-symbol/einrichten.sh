#!/bin/sh
# Eigenes Finder-Symbol (Pixel-Gesicht mit Sonnenbrille) statt des nachgezeichneten Apple-Finders.
# Aufruf: sudo sh einrichten.sh        Rueckgaengig: sudo sh zurueck.sh
# Updatefest: alles liegt in /usr/local und in den Benutzerordnern, apt fasst nichts davon an.
set -e
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
H=$(dirname "$(readlink -f "$0")")
SVG=$H/boskoop-finder.svg
A=/usr/local/share/icons/hicolor/scalable/apps
mkdir -p "$A"
# Eigener Name fuer Dock und Menue, dazu Thunars Fenstersymbol
install -m 644 "$SVG" "$A/boskoop-finder.svg"
install -m 644 "$SVG" "$A/org.xfce.thunar.svg"
install -m 644 "$SVG" "$A/Thunar.svg"
[ -f /usr/local/share/icons/hicolor/icon-theme.cache ] && gtk-update-icon-cache -f -t /usr/local/share/icons/hicolor >/dev/null 2>&1 || true
# WhiteSur zeichnet den Apple-Finder unter "file-manager" (viele Namen verweisen darauf):
# systemweite Kopien bekommen ein Symbol in /usr/local, das vor /usr/share gefunden wird.
for t in /usr/share/icons/WhiteSur*; do
    [ -e "$t/apps/scalable/file-manager.svg" ] || continue
    d=/usr/local/share/icons/$(basename "$t")/apps/scalable
    mkdir -p "$d"; install -m 644 "$SVG" "$d/file-manager.svg"
done
# Konten: Dock-Eintrag zeigt das neue Symbol; WhiteSur-Kopien im Benutzerordner bekommen es auch
for h in /home/*; do
    u=$(stat -c %U "$h"); [ -d "$h/.local/share" ] || continue
    f=$h/.local/share/applications/thunar.desktop
    if [ -f "$f" ]; then
        sed -i 's#^Icon=.*#Icon=boskoop-finder#' "$f"
    fi
    for t in "$h"/.local/share/icons/WhiteSur*; do
        s=$t/apps/scalable/file-manager.svg
        [ -f "$s" ] && [ ! -L "$s" ] || continue
        [ -f "$s.apple" ] || cp -p "$s" "$s.apple"
        install -o "$u" -g "$(id -gn "$u")" -m 644 "$SVG" "$s"
    done
    # Dock neu starten, damit es das Symbol sofort zeigt (nur wenn das Konto angemeldet ist)
    uid=$(id -u "$u")
    if pgrep -u "$uid" -x plank >/dev/null; then
        pkill -u "$uid" -x plank || true; sleep 1
        sudo -u "$u" env DISPLAY=:0 XDG_RUNTIME_DIR=/run/user/$uid \
            DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$uid/bus setsid -f sh -c 'command -v boskoop-dock >/dev/null && exec boskoop-dock || exec plank' >/dev/null 2>&1 || true
    fi
done
echo "Fertig: neues Finder-Symbol ist eingebaut."
