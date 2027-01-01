# Oben rechts stand das Hakerl der alten Aktualisierungsverwaltung (mintupdate): "Ihr System ist aktuell".
# boskoop hat dafuer das Softwareupdate in den Systemeinstellungen und meldet neue Updates selbst.
# Mints eigene Einstellung "Das Systemleistensymbol nur anzeigen, wenn Aktualisierungen verfuegbar sind
# oder Fehler auftreten" einschalten (Aktualisierungsverwaltung -> Bearbeiten -> Einstellungen).
# Ganz weg ist das Symbol seit 99-update-symbol-weg.sh (mintupdate startet nicht mehr mit).
command -v gsettings >/dev/null 2>&1 || exit 0
gsettings list-keys com.linuxmint.updates 2>/dev/null | grep -qx hide-systray || exit 0
[ "$(gsettings get com.linuxmint.updates hide-systray)" = true ] && exit 0
gsettings set com.linuxmint.updates hide-systray true
echo "Hakerl der Aktualisierungsverwaltung ausgeblendet"
exit 0
