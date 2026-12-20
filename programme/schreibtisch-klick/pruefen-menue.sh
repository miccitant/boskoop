#!/bin/sh
# Prueft, dass das Menue oben am Schreibtisch (menue.patch) das Umschalten des Symboltyps uebersteht.
# Braucht ein mit AddressSanitizer gebautes xfdesktop (alle vier Patches, siehe deb-bauen.sh):
#   ./configure CFLAGS="-g -O1 -fsanitize=address" LDFLAGS=-fsanitize=address && make
#   sh programme/schreibtisch-klick/pruefen-menue.sh QUELLE/src/xfdesktop
# Laeuft abgeschottet (eigenes Netz, eigener D-Bus, eigenes HOME, Xvfb): die laufende Sitzung merkt nichts.
# Ablauf: Schreibtisch mit Dateisymbolen, Symboltyp "Keine" und zurueck, dann eine Menue-Aktion ueber D-Bus.
# Vorher blieb die alte Aktionsgruppe mit einem Zeiger auf den freigegebenen Verwalter angemeldet.
XFD=$(realpath "${1:?Pfad zum ASan-xfdesktop fehlt}")
if [ -z "$MENUE_IM_NAMENSRAUM" ]; then
    for w in Xvfb unshare dbus-run-session xfconf-query gdbus xprop; do
        command -v $w >/dev/null || { echo "Braucht $w."; exit 2; }
    done
    exec env MENUE_IM_NAMENSRAUM=1 unshare -rn dbus-run-session -- sh "$0" "$@"
fi
T=$(mktemp -d)
PIDS=
trap 'kill $PIDS 2>/dev/null; rm -rf "$T"' EXIT
export HOME=$T/home XDG_CONFIG_HOME=$T/home/.config XDG_DATA_HOME=$T/home/.local/share XDG_CACHE_HOME=$T/home/.cache
export XDG_RUNTIME_DIR=$T/run GIO_USE_VFS=local NO_AT_BRIDGE=1 DISPLAY=:83
export ASAN_OPTIONS=detect_leaks=0:halt_on_error=1
mkdir -p "$HOME/Desktop" "$XDG_RUNTIME_DIR" && chmod 700 "$XDG_RUNTIME_DIR"
echo hallo > "$HOME/Desktop/notiz.txt"
FEHLER=0
ok() { echo "  ok      $1"; }
fehler() { echo "  FEHLER  $1"; FEHLER=1; }

Xvfb :83 -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 & PIDS="$PIDS $!"
i=0; until xprop -root >/dev/null 2>&1; do i=$((i + 1)); [ $i -gt 50 ] && { echo "Xvfb startet nicht"; exit 2; }; sleep 0.1; done
xfconf-query -c xfce4-desktop -p /desktop-icons/style -n -t int -s 2

"$XFD" > "$T/log" 2>&1 & xp=$!; PIDS="$PIDS $xp"
aktion() {   # NAME -> Ende-Code von gdbus
    gdbus call --session --dest org.xfce.xfdesktop --object-path /org/boskoop/Schreibtisch \
        --method org.gtk.Actions.Activate "$1" '[]' '{}' >/dev/null 2>&1
}
i=0; until aktion nichts-auswaehlen; do i=$((i + 1)); [ $i -gt 100 ] && break; sleep 0.1; done
[ $i -le 100 ] && ok "Menue-Aktionen sind angemeldet" || fehler "Menue-Aktionen erscheinen nicht"

xfconf-query -c xfce4-desktop -p /desktop-icons/style -s 0; sleep 2
xfconf-query -c xfce4-desktop -p /desktop-icons/style -s 2; sleep 3
aktion alles-auswaehlen; rc=$?; sleep 1
aktion nichts-auswaehlen; sleep 1
if kill -0 $xp 2>/dev/null && ! grep -q AddressSanitizer "$T/log"; then
    ok "Symboltyp aus und wieder an, dann Menue-Aktion: Schreibtisch laeuft weiter"
    [ $rc = 0 ] && ok "danach sind die Menue-Aktionen wieder angemeldet" || fehler "danach fehlen die Menue-Aktionen"
else
    fehler "Schreibtisch nach Umschalten des Symboltyps abgestuerzt"
    grep -m4 -E 'ERROR: AddressSanitizer|#[0-9] .* in (boskoop|xfdesktop)_' "$T/log" | sed 's/^/          /'
fi

[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
