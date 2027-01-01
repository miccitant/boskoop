# Gab es Updates, stand oben rechts das Symbol von Mints Aktualisierungsverwaltung (mintupdate), und ein Klick
# oeffnete deren Fenster statt boskoops Softwareupdate. Ihre Einstellung "hide-systray" hilft nur, wenn alles
# aktuell ist. Darum startet sie nicht mehr mit: Updates meldet boskoop-softwareupdate --melder, der auch die
# automatischen Flatpak-Updates uebernimmt. Von Hand: Softwareupdate -> "Erweitert ...".
# Wieder einschalten: Systemeinstellungen -> Allgemein -> Anmeldeobjekte.
command -v boskoop-softwareupdate >/dev/null 2>&1 || exit 0
A=$HOME/.config/autostart
f=${BOSKOOP_TEST_AUTOSTART:-/etc/xdg/autostart}/mintupdate.desktop
z=$A/mintupdate.desktop
[ -f "$f" ] || exit 0
[ -e "$z" ] && exit 0                       # im Konto schon selbst eingestellt
mkdir -p "$A"
{ sed -n '1,/^\[Desktop Entry\]/p' "$f"; echo "Hidden=true"
  sed '1,/^\[Desktop Entry\]/d' "$f" | grep -v '^Hidden='; } > "$z"
echo "startet nicht mehr mit: mintupdate.desktop"
[ -n "$BOSKOOP_TEST_AUTOSTART" ] && exit 0
# In dieser Sitzung laeuft sie schon oder startet gerade noch (langsame Macs): eine halbe Minute lang beenden,
# ausser ihr Fenster ist offen
(
    for i in 1 2 3 4 5 6; do
        wmctrl -lx 2>/dev/null | grep -qi mintupdate && break
        pkill -u "$(id -u)" -x mintUpdate
        pkill -u "$(id -u)" -f '/mintUpdate/mintUpdate\.py$'
        sleep 5
    done
) >/dev/null 2>&1 &
exit 0
