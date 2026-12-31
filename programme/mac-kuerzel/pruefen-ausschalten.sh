#!/bin/bash
# Prueft das Fenster hinter dem Ausschaltknopf (ausschalten.h) mit der echten xfce4-session in einem eigenen Xvfb.
# Neustart und Ausschalten gehen an ein nachgemachtes logind, es faehrt nichts herunter. Nur im Container laufen
# lassen (legt /run/systemd/seats an). Braucht gcc, libgtk-3-dev, xvfb, xdotool, x11-utils, imagemagick, xfce4-session,
# xfwm4, xfce4-settings, python3-dbusmock.
#   bash programme/mac-kuerzel/pruefen-ausschalten.sh [BILD.png]
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); PY=${PYTHON:-/usr/bin/python3}
trap 'kill $(jobs -p) 2>/dev/null; rm -rf "$T"' EXIT
mkdir -p /run/systemd/seats || exit 1
gcc -Wall -shared -fPIC -O2 -o "$T/libmac-kuerzel.so" "$H/mac-kuerzel.c" $(pkg-config --cflags --libs gtk+-3.0) -lm || exit 1
mkdir "$T/symbole" && sh "$H/../feinschliff-symbole/thema-bauen.sh" "$T/symbole" || exit 1
# Geht logind nicht, ruft Xfce "pkexec shutdown": auch das hier nur aufschreiben, nie ausfuehren
mkdir "$T/bin"; printf '#!/bin/sh\necho "$*" >> "$L/pkexec"\n' > "$T/bin/pkexec"; chmod +x "$T/bin/pkexec"

lauf() { # NAME ANZEIGE BARRIEREFREI DANN...  Protokolle in $T/NAME: fenster (xprop), logind, danach (Fenster noch da?)
    local N=$1 D=$2 A=$3 L=$T/$1; shift 3; mkdir -p "$L/run" "$L/leer" "$L/.local/share" "$L/.config/xfce4/xfconf/xfce-perchannel-xml"; chmod 700 "$L/run"
    local C=$L/.config/xfce4/xfconf/xfce-perchannel-xml
    [ "$N" = aus ] && { mkdir -p "$L/.config/boskoop"; : > "$L/.config/boskoop/dialoge-wie-frueher"; }
    ln -s "$T/symbole" "$L/.local/share/icons"
    cat > "$C/xfce4-session.xml" <<X
<?xml version="1.0"?><channel name="xfce4-session" version="1.0"><property name="general" type="empty">
<property name="FailsafeSessionName" type="string" value="F"/><property name="StartAssistiveTechnologies" type="bool" value="$A"/>
<property name="ShowScreenshots" type="bool" value="false"/></property>
<property name="sessions" type="empty"><property name="F" type="empty"><property name="IsFailsafe" type="bool" value="true"/>
<property name="Count" type="int" value="1"/>
<property name="Client0_Command" type="array"><value type="string" value="true"/></property></property></property></channel>
X
    cat > "$C/xsettings.xml" <<X
<?xml version="1.0"?><channel name="xsettings" version="1.0"><property name="Net" type="empty">
<property name="IconThemeName" type="string" value="boskoop-feinschliff"/></property><property name="Gtk" type="empty">
<property name="Modules" type="string" value="$T/libmac-kuerzel.so"/></property></channel>
X
    Xvfb "$D" -screen 0 1280x800x24 >/dev/null 2>&1 & local X=$!
    (
        export PATH=$T/bin:$PATH HOME=$L DISPLAY=$D XDG_RUNTIME_DIR=$L/run XDG_CONFIG_DIRS=$L/leer LANGUAGE=de LANG=C.UTF-8 NO_AT_BRIDGE=1 \
               XDG_CURRENT_DESKTOP=XFCE XDG_SEAT_PATH=/org/freedesktop/DisplayManager/Seat0 XDG_SESSION_ID=1 L
        unset GTK_MODULES LC_ALL SESSION_MANAGER
        dbus-daemon --session --print-address=3 --nofork 3> "$L/adresse" 2>/dev/null & B=$!
        sleep .5; export DBUS_SYSTEM_BUS_ADDRESS=$(cat "$L/adresse")
        $PY -m dbusmock --system -t logind -p '{"CanHibernate": "na", "CanHybridSleep": "na"}' > "$L/logind" 2>&1 & M=$!
        sleep 1
        timeout 25 dbus-run-session -- bash -c '
            xfsettingsd > /dev/null 2>&1 & sleep 1; xfwm4 > /dev/null 2>&1 & sleep .5   # selbst starten, damit es keine doppelten gibt
            xfce4-session > "$L/sitzung" 2>&1 & sleep 3; xfce4-session-logout & sleep 2
            for F in $(xdotool search --onlyvisible --class xfce4-session); do
                xprop -id "$F" _NET_WM_STATE _BAMF_DESKTOP_FILE WM_CLASS; done > "$L/fenster" 2>&1
            import -window root "$L/bild.png"
            for t in "$@"; do xdotool key $t; sleep .3; done; sleep 3
            xdotool search --onlyvisible --class xfce4-session > "$L/danach"' - "$@" > /dev/null 2>&1
        kill $M $B
    )
    kill $X
}
lauf knopf :71 true Right Right Return &       # Kacheln ohne Anmeldedienst: Abmelden, Ruhezustand, Neustart, Ausschalten (bei Xfce wäre es Ausschalten)
lauf aus-knopf :72 false Right Right Right Return &
lauf escape :73 false Escape &
lauf aus :74 true Escape &
for i in 1 2 3 4; do wait -n; done; wait 2>/dev/null

FEHLER=0
pruef() { if [ "$2" = "$3" ]; then echo "  ok      $1"; else echo "  FEHLER  $1: '$2' statt '$3'"; FEHLER=1; fi; }
tat() { # welche Aktion kam an, ueber logind oder pkexec
    { grep -oE ' (Reboot|PowerOff|Suspend) ' "$T/$1/logind"; sed -n 's/.*--restart.*/Reboot/p;s/.*--shutdown.*/PowerOff/p;s/.*--suspend.*/Suspend/p' "$T/$1/pkexec"; } 2>/dev/null | tr -d ' ' | sort -u | tr '\n' ' '; }
hat() { grep -qE "$2" "$T/$1" && echo ja || echo nein; }

pruef "Fenster ist da" "$(hat knopf/fenster WM_CLASS)" ja
pruef "kein Symbol im Dock" "$(hat knopf/fenster SKIP_TASKBAR)" ja
pruef "heisst in der Leiste wie der Starter Abmelden" "$(hat knopf/fenster 'xfce4-session-logout.desktop')" ja
pruef "Escape schliesst" "$(wc -l < "$T/escape/danach")" 0
pruef "Escape faehrt nichts herunter" "$(tat escape)" ""
pruef "dritte Kachel startet neu" "$(tat knopf)" "Reboot "
pruef "vierte Kachel schaltet aus" "$(tat aus-knopf)" "PowerOff "
pruef "dialoge-wie-frueher: Fenster bleibt von Xfce" "$(hat aus/fenster 'xfce4-session-logout.desktop')" nein
# "GError set over the top" kommt von Xfce selbst, wenn logind ablehnt
pruef "keine GTK-Fehler" "$(cat "$T"/*/sitzung | grep -E '(Gtk|GLib[^ ]*|Gdk)-(CRITICAL|WARNING)' | grep -vcE 'Locale not supported|GError set')" 0
grep -hE '(Gtk|GLib[^ ]*|Gdk)-(CRITICAL|WARNING)' "$T"/*/sitzung | grep -vE 'Locale not|GError set' | sort | uniq -c | head
[ -n "$1" ] && cp "$T/knopf/bild.png" "$1"
[ $FEHLER = 0 ] && echo "Alles in Ordnung." || { echo "Es gab Fehler."; exit 1; }
