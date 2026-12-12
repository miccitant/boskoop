# Eigene Namen statt Apple-Namen: Finder -> Dateien, Time Machine -> Datensicherung (Eintraege im eigenen Konto)
[ -x /usr/local/sbin/boskoop-eigene-namen ] || exit 1
/usr/local/sbin/boskoop-eigene-namen "$HOME/.local/share/applications"
update-desktop-database -q "$HOME/.local/share/applications" >/dev/null 2>&1 || true
exit 0
