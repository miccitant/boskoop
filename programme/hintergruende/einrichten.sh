#!/bin/sh
# boskoop-Hintergrundbilder einrichten (als root): 10 eigene Bilder in allen MacBook-Aufloesungen,
# Standardbild auch am Anmeldebildschirm, alle fremden Hintergruende (Linux Mint, Xfce) entfernen.
# Eigene Bilder von Benutzern (z.B. /usr/share/backgrounds/urs) bleiben.
#   sudo sh einrichten.sh            (Rueckgaengig: sudo sh zurueck.sh)
set -e
Q=$(cd "$(dirname "$0")" && pwd)
D=/usr/share/backgrounds/boskoop
STANDARD=boskoop
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
if [ -d "$Q/bilder/2880x1800" ]; then
# 1. eigene Bilder: grosse Fassung zum Waehlen, alle Groessen unter groessen/
rm -rf "$D.neu"; mkdir -p "$D.neu/groessen"
cp "$Q"/bilder/2880x1800/*.jpg "$D.neu/"
for g in "$Q"/bilder/*x*; do cp -r "$g" "$D.neu/groessen/"; done
ln -s "$STANDARD.jpg" "$D.neu/boskoop.png"        # alter Name (fruehere boskoop-Versionen)
chmod -R a+rX "$D.neu"
rm -rf "$D.alt"; [ -d "$D" ] && mv "$D" "$D.alt"; mv "$D.neu" "$D"; rm -rf "$D.alt"
install -m 755 "$Q/boskoop-hintergrund-passend" /usr/local/bin/boskoop-hintergrund-passend
elif [ -f "$D/$STANDARD.jpg" ]; then
    : # 1. Bilder hat schon das Paket "boskoop" gebracht (/usr/share/backgrounds/boskoop)
else echo "Bilder fehlen in $Q/bilder"; exit 1; fi

# 2. fremde Hintergruende weg, und Updates bringen sie nicht wieder
cat > /etc/dpkg/dpkg.cfg.d/boskoop-hintergruende <<'EOT'
# boskoop: nur eigene Hintergrundbilder (siehe programme/hintergruende im boskoop-Repo)
path-exclude=/usr/share/backgrounds/linuxmint*
path-exclude=/usr/share/backgrounds/xfce*
path-exclude=/usr/share/backgrounds/ubuntu*
path-exclude=/usr/share/xfce4/backdrops/*
EOT
for f in /usr/share/backgrounds/*; do
    [ -e "$f" ] || [ -L "$f" ] || continue
    [ "$f" = "$D" ] && continue
    # nur, was ein Paket mitgebracht hat (Mint, Xfce, Ubuntu); eigene Ordner wie .../urs bleiben
    dpkg -S "$f" >/dev/null 2>&1 || case "$(basename "$f")" in linuxmint*|xfce*|ubuntu*) ;; *) continue ;; esac
    rm -rf "$f"
done
rm -rf /usr/share/xfce4/backdrops/*
# Wer noch nach dem Mint-Standardbild fragt, bekommt das boskoop-Bild
mkdir -p /usr/share/backgrounds/linuxmint /usr/share/xfce4/backdrops
ln -sfn "$D/$STANDARD.jpg" /usr/share/backgrounds/linuxmint/default_background.jpg
# Xfce-Schreibtisch-Einstellungen oeffnen /usr/share/xfce4/backdrops: dort die 10 boskoop-Bilder zeigen
for f in "$D"/*.jpg; do ln -sfn "$f" "/usr/share/xfce4/backdrops/$(basename "$f")"; done

# 3. Anmeldebildschirm: Standardbild (eigene Bilder der Benutzer zeigt er weiterhin, wenn eingestellt)
setze() {   # setze DATEI SCHLUESSEL WERT  (im Abschnitt [Greeter])
    [ -f "$1" ] || printf '[Greeter]\n' > "$1"
    grep -q '^\[Greeter\]' "$1" || printf '[Greeter]\n' >> "$1"
    if grep -q "^$2=" "$1"; then sed -i "s|^$2=.*|$2=$3|" "$1"
    else sed -i "/^\[Greeter\]/a $2=$3" "$1"; fi
}
setze /etc/lightdm/slick-greeter.conf background "$D/$STANDARD.jpg"
[ -f /etc/lightdm/lightdm-gtk-greeter.conf ] && setze /etc/lightdm/lightdm-gtk-greeter.conf background "$D/$STANDARD.jpg"

# 4. aufrufender Benutzer (sudo): gleich die passende Groesse zeigen
if [ -n "$SUDO_USER" ] && [ "$SUDO_USER" != root ]; then
    U=$(id -u "$SUDO_USER")
    if [ -S "/run/user/$U/bus" ]; then
        sudo -u "$SUDO_USER" DISPLAY="${DISPLAY:-:0}" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$U/bus" \
            /usr/local/bin/boskoop-hintergrund-passend || true
        sudo -u "$SUDO_USER" DISPLAY="${DISPLAY:-:0}" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$U/bus" \
            xfdesktop --reload >/dev/null 2>&1 || true
    fi
fi
echo "boskoop-Hintergrundbilder eingerichtet: $(ls "$D"/*.jpg | wc -l) Bilder, $(ls -d "$D"/groessen/* | wc -l) Groessen."
