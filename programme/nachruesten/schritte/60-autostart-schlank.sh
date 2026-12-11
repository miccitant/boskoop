# Zwei Helfer starten bei jeder Anmeldung mit und belegen Arbeitsspeicher, ohne dass man auf einem Mac etwas
# davon hat:
#   hp-systray       Statusanzeige fuer HP-Drucker (bleibt, wenn ein Drucker ueber HPLIP eingerichtet ist)
#   mintreport-tray  Systemberichte von Linux Mint ("Systembericht" bleibt in den Systemeinstellungen)
# Wieder einschalten: Systemeinstellungen -> Allgemein -> Anmeldeobjekte.
A=$HOME/.config/autostart
S=${BOSKOOP_TEST_AUTOSTART:-/etc/xdg/autostart}
mkdir -p "$A"
for f in "$S"/*.desktop; do
    [ -f "$f" ] || continue
    case "$(sed -n 's/^Exec=//p' "$f" | head -n 1)" in
        *hp-systray*)      lpstat -v 2>/dev/null | grep -q 'hp:/' && continue; p=hp-systray;;
        *mintreport-tray*) p=mintreport-tray;;
        *) continue;;
    esac
    z=$A/$(basename "$f")
    [ -e "$z" ] && continue                 # im Konto schon selbst eingestellt
    { sed -n '1,/^\[Desktop Entry\]/p' "$f"; echo "Hidden=true"
      sed '1,/^\[Desktop Entry\]/d' "$f" | grep -v '^Hidden='; } > "$z"
    [ -n "$BOSKOOP_TEST_AUTOSTART" ] || pkill -u "$(id -u)" -f "/$p" 2>/dev/null
    echo "startet nicht mehr mit: $(basename "$f")"
done
exit 0
