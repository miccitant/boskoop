#!/bin/sh
# Prueft boskoop-passwort mit einer echten polkit-Abfrage: richtiges und falsches Passwort, Abbrechen,
# Abbruch durch polkit, Ende mit dem Bildschirm.
#
#   sh programme/passwort/pruefen.sh --wegwerf
#
# NUR in einem Wegwerf-System (Container, VM) als root: Das Skript legt ein Testkonto und eine
# polkit-Testaktion an, startet bei Bedarf Systembus und polkitd und raeumt Konto und Aktion wieder ab.
# Braucht: gcc, pkg-config, libgtk-3-dev, libpolkit-agent-1-dev, libx11-dev, polkitd, dbus, xvfb, xdotool.
set -u
[ "${1:-}" = --wegwerf ] && [ "$(id -u)" = 0 ] || { sed -n '2,9p' "$0"; exit 2; }
H=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d /tmp/passwort-pruefen.XXXXXX); chmod 755 "$T"
NAME=boskooppruef; PW=apfel-$$; AKTION=at.macfixer.pruefung.passwort
POLICY=/usr/share/polkit-1/actions/at.macfixer.pruefung.policy
FEHLER=0
ok() { echo "  ok      $1"; }
fehler() { echo "  FEHLER  $1"; FEHLER=1; }

cc -O2 -Wall -o "$T/boskoop-passwort" "$H/boskoop-passwort.c" $(pkg-config --cflags --libs gtk+-3.0 polkit-agent-1 x11) 2>"$T/cc.log" \
    || { cat "$T/cc.log"; echo "Bauen ging nicht."; exit 1; }

id "$NAME" >/dev/null 2>&1 || useradd -m -c "Pia Pruefer" -G sudo "$NAME"
echo "$NAME:$PW" | chpasswd
cat > "$POLICY" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE policyconfig PUBLIC "-//freedesktop//DTD PolicyKit Policy Configuration 1.0//EN" "http://www.freedesktop.org/standards/PolicyKit/1/policyconfig.dtd">
<policyconfig>
  <action id="$AKTION">
    <description>Test</description>
    <message>Authentication is required to change system settings</message>
    <defaults><allow_any>auth_admin</allow_any><allow_inactive>auth_admin</allow_inactive><allow_active>auth_admin</allow_active></defaults>
  </action>
</policyconfig>
EOF
aufraeumen() {
    for p in $(pgrep -u "$NAME" 2>/dev/null); do kill "$p" 2>/dev/null; done
    [ -n "${XPID:-}" ] && kill "$XPID" 2>/dev/null
    sleep 0.5
    userdel -r "$NAME" >/dev/null 2>&1
    rm -f "$POLICY"
}
trap aufraeumen EXIT

if ! pgrep -x dbus-daemon >/dev/null; then
    mkdir -p /run/dbus; dbus-uuidgen --ensure=/etc/machine-id; rm -f /run/dbus/pid; dbus-daemon --system --fork
fi
pgrep -x polkitd >/dev/null || { /usr/lib/polkit-1/polkitd --no-debug >/dev/null 2>&1 & sleep 2; }
pkaction --action-id "$AKTION" >/dev/null 2>&1 || { sleep 2; pkaction --action-id "$AKTION" >/dev/null || { echo "polkitd kennt die Testaktion nicht."; exit 1; }; }

export DISPLAY=:79
Xvfb $DISPLAY -screen 0 900x600x24 -ac >/dev/null 2>&1 & XPID=$!
sleep 1

# als Testkonto: Zielprozess und Agent (nur fuer diesen Prozess, es gibt hier keine Anmeldesitzung)
cat > "$T/agent.sh" <<EOF
#!/bin/sh
sleep 600 & echo \$! > $T/ziel
$T/boskoop-passwort --prozess \$(cat $T/ziel) 2>$T/agent.err
echo \$? > $T/agent.rc
kill \$(cat $T/ziel) 2>/dev/null
EOF
chmod 755 "$T/agent.sh"; install -d -o "$NAME" -m 755 "$T"; chown "$NAME" "$T"
su "$NAME" -s /bin/sh -c "DISPLAY=$DISPLAY LANG=C.UTF-8 $T/agent.sh" &
sleep 1.5
ZIEL=$(cat "$T/ziel")
AGENT=$(pgrep -u "$NAME" -f "boskoop-passwort --prozess")
[ -n "$AGENT" ] && ok "Agent meldet sich bei polkit an ($(awk '/VmRSS/{print $2}' /proc/$AGENT/status) kB vor dem ersten Fenster)" || { fehler "Agent laeuft nicht: $(cat "$T/agent.err")"; exit 1; }

frage() { su "$NAME" -s /bin/sh -c "pkcheck --action-id $AKTION --process $ZIEL -u >/dev/null 2>&1; echo \$? > $T/$1" & sleep 1.5; }
fenster() { xdotool search --onlyvisible --name '^Passwor' 2>/dev/null | tail -1; }
tippen() { xdotool windowfocus "$(fenster)" 2>/dev/null; xdotool type --delay 20 "$1"; xdotool key Return; }

frage a
[ -n "$(fenster)" ] && ok "Fenster erscheint" || fehler "kein Fenster"
tippen "$PW"; sleep 2
[ "$(cat "$T/a" 2>/dev/null)" = 0 ] && ok "richtiges Passwort: erlaubt" || fehler "richtiges Passwort: nicht erlaubt"
[ -z "$(fenster)" ] && ok "Fenster ist wieder zu" || fehler "Fenster blieb offen"

frage b
tippen "ganz-falsch"; sleep 4
[ -n "$(fenster)" ] && [ ! -s "$T/b" ] && ok "falsches Passwort: Fenster bleibt und fragt noch einmal" || fehler "falsches Passwort: $(cat "$T/b" 2>/dev/null)"
tippen "$PW"; sleep 2
[ "$(cat "$T/b" 2>/dev/null)" = 0 ] && ok "danach richtiges Passwort: erlaubt" || fehler "zweiter Versuch: nicht erlaubt"

frage c
xdotool windowfocus "$(fenster)" 2>/dev/null; xdotool key Escape; sleep 1
[ "$(cat "$T/c" 2>/dev/null)" = 3 ] && ok "Escape: abgebrochen" || fehler "Escape: $(cat "$T/c" 2>/dev/null)"

frage d; frage e
tippen "$PW"; sleep 2; tippen "$PW"; sleep 2
[ "$(cat "$T/d" 2>/dev/null)$(cat "$T/e" 2>/dev/null)" = 00 ] && ok "zwei Abfragen: nacheinander, beide erlaubt" || fehler "zwei Abfragen: $(cat "$T/d" "$T/e" 2>/dev/null)"

frage f
for p in $(pgrep -u "$NAME" -x pkcheck); do kill "$p"; done; sleep 1.5
[ -z "$(fenster)" ] && kill -0 "$AGENT" 2>/dev/null && ok "Anfrager verschwindet: Fenster schliesst, Agent bleibt" || fehler "Abbruch durch polkit"

kill "$XPID"; XPID=; sleep 1.5
[ "$(cat "$T/agent.rc" 2>/dev/null)" = 0 ] && ok "Bildschirm weg: Agent endet mit 0" || fehler "Agent endet nicht mit der Sitzung"

[ $FEHLER = 0 ] && echo "Alles in Ordnung." || { echo "Es gab Fehler. Ausgabe des Agenten:"; cat "$T/agent.err"; }
exit $FEHLER
