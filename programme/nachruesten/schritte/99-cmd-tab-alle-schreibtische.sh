# ⌘Tab zeigt die Programme auf allen Schreibtischen, wie am Mac. Seit Vollbild-Programme (Video, Spotify) einen
# eigenen Schreibtisch bekommen, fehlten dort im ⌘Tab alle anderen Programme. Das ist die xfwm4-Einstellung
# "Fenster von allen Arbeitsflaechen einbeziehen" (Fensterverwaltung - Feineinstellungen -> Wechseln); waehlt man ein
# Programm auf einem anderen Schreibtisch, wechselt xfwm4 dorthin. Nur wenn die Mac-Lieblinge an sind; der alte Wert
# kommt in lieblinge-vorher, damit "Mac-Lieblinge aus" ihn wiederherstellt.
F="$HOME/.config/boskoop/lieblinge-vorher"
[ -s "$F" ] || exit 0
command -v xfconf-query >/dev/null 2>&1 || exit 1
P=/general/cycle_workspaces
if ! grep -qs "^xfwm4 $P=" "$F"; then
    v=$(xfconf-query -c xfwm4 -p $P 2>/dev/null) || v="@leer@"
    printf 'xfwm4 %s=%s\n' "$P" "$v" >> "$F"
fi
xfconf-query -c xfwm4 -p $P -n -t bool -s true || exit 1
echo "cycle_workspaces: an"
exit 0
