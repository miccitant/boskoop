# Oben rechts stand das Hakerl der alten Aktualisierungsverwaltung (mintupdate): "Ihr System ist aktuell".
# boskoop hat dafuer das Softwareupdate in den Systemeinstellungen und meldet neue Updates selbst.
# Mints eigene Einstellung "Das Systemleistensymbol nur anzeigen, wenn Aktualisierungen verfuegbar sind
# oder Fehler auftreten" einschalten (Aktualisierungsverwaltung -> Bearbeiten -> Einstellungen).
# mintupdate laeuft weiter (automatische Flatpak-Updates brauchen es), nur ohne Hakerl.
command -v gsettings >/dev/null 2>&1 || exit 0
gsettings list-keys com.linuxmint.updates 2>/dev/null | grep -qx hide-systray || exit 0
[ "$(gsettings get com.linuxmint.updates hide-systray)" = true ] && exit 0
gsettings set com.linuxmint.updates hide-systray true
# laufende Aktualisierungsverwaltung liest das erst beim naechsten Start: still neu starten, wenn kein Fenster offen
if pgrep -u "$(id -u)" -f mintUpdate.py >/dev/null 2>&1 && ! wmctrl -lx 2>/dev/null | grep -qi mintupdate; then
    pkill -u "$(id -u)" -f mintUpdate.py
    (sleep 2; setsid mintupdate-launcher >/dev/null 2>&1 &) &
fi
echo "Hakerl der Aktualisierungsverwaltung ausgeblendet"
exit 0
