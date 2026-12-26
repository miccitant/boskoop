#!/bin/sh
# boskoop-Wache einrichten (fuer schon installierte Systeme; das ISO bringt sie mit).
# Sorgt dafuer, dass Updates die boskoop-Anpassungen nicht still entfernen:
#  - Trackpad-Treiber und Finder (Thunar) werden nach einem Update automatisch neu angepasst
#  - Startbild, WLAN-Treiber und zram-Einstellung werden geprueft und wiederhergestellt
#  - automatische Updates behalten eigene Einstellungsdateien (--keep-configuration)
# Start:  sudo sh einrichten.sh        Rueckgaengig:  sudo sh zurueck.sh
set -e
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
C=$(cd "$(dirname "$0")" && pwd)
P=$(cd "$C/.." && pwd)          # Ordner "programme"
B=/usr/local/share/boskoop/wache
install -m 755 "$C/boskoop-wache" /usr/local/sbin/boskoop-wache
install -m 644 "$C/boskoop-wache.service" "$C/boskoop-wache.timer" /etc/systemd/system/
install -m 644 "$C/99boskoop-wache" /etc/apt/apt.conf.d/99boskoop-wache
install -d "$B/trackpad-treiber" "$B/thunar-blass" "$B/plank-stapel" "$B/fenster-genie" "$B/appmenu-fest" "$B/schreibtisch-klick" \
    "$B/obstkorb-sofort" "$B/tippen-ueberall"
install -m 644 "$P/fenster-genie/deb-bauen.sh" "$P"/fenster-genie/*.patch "$B/fenster-genie/"
install -m 644 "$P/appmenu-fest/deb-bauen.sh" "$P"/appmenu-fest/*.patch "$B/appmenu-fest/"
install -m 644 "$P/schreibtisch-klick/deb-bauen.sh" "$P"/schreibtisch-klick/*.patch "$B/schreibtisch-klick/"
install -m 644 "$P/obstkorb-sofort/deb-bauen.sh" "$P/obstkorb-sofort/sofort.patch" "$B/obstkorb-sofort/"
install -m 644 "$P/tippen-ueberall/deb-bauen.sh" "$P/tippen-ueberall/tippen.patch" "$P/tippen-ueberall/wischen-ein-finger.patch" "$B/tippen-ueberall/"
# alle Aenderungen am Dock (deb-bauen.sh wendet sie an), damit keine fehlt
install -m 644 "$P/plank-stapel/deb-bauen.sh" "$P"/plank-stapel/*.patch "$B/plank-stapel/"
install -m 644 "$P/trackpad-treiber/deb-bauen.sh" "$B/trackpad-treiber/"
install -m 644 "$P/thunar-blass/deb-bauen.sh" "$P/thunar-blass/versteckt-blass.patch" "$P/thunar-blass/uebersicht.patch" "$P/thunar-blass/umbenennen.patch" "$P/thunar-blass/info-folgt.patch" "$P/thunar-blass/finder-ausbau.patch" "$B/thunar-blass/"
install -m 644 "$C/quelle-holen.sh" "$B/quelle-holen.sh"

# Was bewacht wird: nur was auf diesem Rechner auch eingerichtet ist
install -d /etc/boskoop
if [ ! -f /etc/boskoop/wache.conf ]; then
    H=$(getent passwd "${SUDO_USER:-root}" | cut -d: -f6)
    dpkg-query -W -f='${Version}' xserver-xorg-input-libinput 2>/dev/null | grep -q '+langsam' && tp=an || tp=aus
    { dpkg-query -W -f='${Version}' thunar 2>/dev/null | grep -q '+blass' || [ -x "$H/.local/bin/thunar" ]; } && th=an || th=aus
    printf '# boskoop-Wache: was nach Updates automatisch wiederhergestellt wird (an/aus)\ntrackpad=%s\nthunar=%s\n' "$tp" "$th" > /etc/boskoop/wache.conf
fi
# Dock mit Stapeln: nur wenn es schon das boskoop-Dock ist (plank-stapel/einrichten.sh schaltet es ein)
if ! grep -qs '^plank=' /etc/boskoop/wache.conf; then
    dpkg-query -W -f='${Version}' plank 2>/dev/null | grep -q '+stapel' && pl=an || pl=aus
    echo "plank=$pl" >> /etc/boskoop/wache.conf
fi
# Fenstermanager mit Genie-Effekt: nur wenn er schon eingerichtet ist (fenster-genie/einrichten.sh schaltet ihn ein)
if ! grep -qs '^xfwm4=' /etc/boskoop/wache.conf; then
    dpkg-query -W -f='${Version}' xfwm4 2>/dev/null | grep -q '+genie' && fw=an || fw=aus
    echo "xfwm4=$fw" >> /etc/boskoop/wache.conf
fi
# Menue oben mit Absturz-Korrektur: nur wenn es schon die boskoop-Fassung ist (appmenu-fest/einrichten.sh schaltet es ein)
if ! grep -qs '^appmenu=' /etc/boskoop/wache.conf; then
    dpkg-query -W -f='${Version}' xfce4-appmenu-plugin 2>/dev/null | grep -q '+fest' && am=an || am=aus
    echo "appmenu=$am" >> /etc/boskoop/wache.conf
fi
# Klick auf den Schreibtisch wie am Mac: mit dem Fenstermanager zusammen (beide boskoop-Fassung)
if ! grep -qs '^xfdesktop=' /etc/boskoop/wache.conf; then
    dpkg-query -W -f='${Version}' xfwm4 2>/dev/null | grep -q '+genie' && xd=an || xd=aus
    echo "xfdesktop=$xd" >> /etc/boskoop/wache.conf
fi
# Obstkorb sofort: ebenso mit dem Fenstermanager zusammen
if ! grep -qs '^appfinder=' /etc/boskoop/wache.conf; then
    dpkg-query -W -f='${Version}' xfwm4 2>/dev/null | grep -q '+genie' && af=an || af=aus
    echo "appfinder=$af" >> /etc/boskoop/wache.conf
fi
# Tippen klickt ueberall (libinput): wie der Trackpad-Treiber, nur wenn der schon die boskoop-Fassung ist
if ! grep -qs '^tippen=' /etc/boskoop/wache.conf; then
    dpkg-query -W -f='${Version}' xserver-xorg-input-libinput 2>/dev/null | grep -q '+langsam' && ti=an || ti=aus
    echo "tippen=$ti" >> /etc/boskoop/wache.conf
fi
# Der Trackpad-Treiber muss nicht mehr festgehalten werden: Sicherheits-Updates duerfen kommen,
# die Wache passt die neue Version gleich wieder an
apt-mark unhold xserver-xorg-input-libinput >/dev/null 2>&1 || true

# zram-Einstellung schuetzen (gehoert dem Paket zram-tools)
if grep -qs '^PERCENT=' /etc/default/zramswap; then
    install -D -m 644 /etc/default/zramswap /etc/boskoop/geschuetzt/etc/default/zramswap
fi
# Automatische Updates der Aktualisierungsverwaltung: eigene Einstellungsdateien behalten
A=/etc/mintupdate-automatic-upgrades.conf
grep -qs -- '--keep-configuration' "$A" || echo "--keep-configuration" >> "$A"

systemctl daemon-reload
systemctl enable --now boskoop-wache.timer >/dev/null 2>&1
echo "Wache eingerichtet. Erste Pruefung (kann beim ersten Mal 10-20 Minuten dauern) ..."
/usr/local/sbin/boskoop-wache || true

# Frueherer Umweg fuers blasse Thunar im Benutzerordner: nicht mehr noetig, wenn das Paket da ist
if dpkg-query -W -f='${Version}' thunar 2>/dev/null | grep -q '+blass' && [ -n "$SUDO_USER" ]; then
    H=$(getent passwd "$SUDO_USER" | cut -d: -f6)
    alt="$H/.local/share/boskoop/thunar-umweg-alt"
    weg=""
    for f in "$H/.local/bin/thunar" "$H/.local/bin/Thunar" \
             "$H/.config/systemd/user/thunar.service.d/blass.conf" \
             "$H/.local/share/dbus-1/services/org.xfce.Thunar.service" \
             "$H/.local/share/dbus-1/services/org.xfce.Thunar.FileManager1.service" \
             "$H/.local/share/dbus-1/services/org.xfce.FileManager.service"; do
        [ -e "$f" ] || [ -L "$f" ] || continue
        case "$f" in *dbus-1*) grep -qs '\.local/bin/' "$f" || continue;; esac
        mkdir -p "$alt"; mv "$f" "$alt/"; weg=1
    done
    rmdir "$H/.config/systemd/user/thunar.service.d" 2>/dev/null || true
    if [ -n "$weg" ]; then
        chown -R "$SUDO_USER": "$H/.local/share/boskoop"
        uid=$(id -u "$SUDO_USER")
        runuser -u "$SUDO_USER" -- env DISPLAY=:0 XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" \
            sh -c 'systemctl --user daemon-reload; thunar -q; systemctl --user try-restart thunar.service' >/dev/null 2>&1 || true
        echo "Finder laeuft jetzt aus dem Systempaket (alter Umweg liegt in $alt)."
    fi
fi
echo
/usr/local/sbin/boskoop-wache --status | sed 's/^/  /'
echo "Fertig. Die Wache prueft ab jetzt nach jedem Update und einmal am Tag."
