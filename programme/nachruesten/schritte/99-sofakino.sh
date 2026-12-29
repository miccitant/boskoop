# Sofakino: Die Menü-Taste der alten Apple-Fernbedienung öffnet es, wie früher Front Row, und ihre Pfeile wechseln das
# Lied. Der Kern meldet die Pfeile als "Browser vor/zurück"; diese Tasten haben nur manche PC-Tastaturen, darum nur auf
# Macs mit Infrarot-Empfänger. Eigene Belegungen bleiben. Ohne Empfänger: beim nächsten Anmelden wieder nachsehen.
command -v xfconf-query >/dev/null 2>&1 || exit 0
[ "$(/usr/local/bin/boskoop-fernbedienung status 2>/dev/null)" != fehlt ] || exit 1
belegen() {
    [ -n "$(xfconf-query -c xfce4-keyboard-shortcuts -p "/commands/custom/$1" 2>/dev/null)" ] && return
    xfconf-query -c xfce4-keyboard-shortcuts -p "/commands/custom/$1" -n -t string -s "$2"
}
belegen XF86MenuKB "boskoop-kino --fernbedienung"
belegen XF86Forward "boskoop-hud vor"
belegen XF86Back "boskoop-hud zurueck"
exit 0
