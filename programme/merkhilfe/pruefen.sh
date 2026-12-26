#!/bin/sh
# Prueft die Merkhilfe mit echtem PAM: Anmelden geht immer (auch ohne unser Skript), die Merkhilfe kommt erst nach
# drei falschen Versuchen und nur an Anmeldebild und Sperrbildschirm; danach die Fenster der Systemeinstellungen.
#
#   sh programme/merkhilfe/pruefen.sh --wegwerf [BILDERORDNER]
#
# NUR in einem Wegwerf-System (Container, VM) als root: legt ein Testkonto an, aendert dessen Passwort und richtet
# die PAM-Profile ein; raeumt am Ende alles wieder ab.
# Braucht: pamtester, accountsservice, polkitd, dbus, xvfb, python3-gi, lightdm und xfce4-screensaver (PAM-Dateien).
set -u
[ "${1:-}" = --wegwerf ] && [ "$(id -u)" = 0 ] || { sed -n '2,11p' "$0"; exit 2; }
H=$(cd "$(dirname "$0")" && pwd); BILDER=${2:-}
N=merkpruef; PW=birne-$$; FEHLER=0; E=/usr/lib/boskoop/boskoop-merkhilfe-pam
pruef() { if [ "$2" = "$3" ]; then echo "  ok      $1"; else echo "  FEHLER  $1 (war: $2)"; FEHLER=1; fi; }

if ! pgrep -x dbus-daemon >/dev/null; then
    mkdir -p /run/dbus; dbus-uuidgen --ensure=/etc/machine-id; rm -f /run/dbus/pid; dbus-daemon --system --fork
fi
pgrep -x polkitd >/dev/null || { /usr/lib/polkit-1/polkitd --no-debug >/dev/null 2>&1 & sleep 1; }
pgrep -x accounts-daemon >/dev/null || { /usr/libexec/accounts-daemon >/dev/null 2>&1 & sleep 1; }
id "$N" >/dev/null 2>&1 || useradd -m -c "Pia Pruefer" "$N"
echo "$N:$PW" | chpasswd
U=$(id -u "$N"); mkdir -p "/run/user/$U"; chown "$N" "/run/user/$U"; chmod 700 "/run/user/$U"
aufraeumen() {
    [ -n "${XPID:-}" ] && kill "$XPID" 2>/dev/null
    pam-auth-update --package --remove boskoop-merkhilfe-zeigen boskoop-merkhilfe-fehler boskoop-merkhilfe-geschafft
    rm -f /usr/share/pam-configs/boskoop-merkhilfe-* "$E" "/run/boskoop-merkhilfe/$N"; rm -rf "/run/user/$U"
    userdel -r "$N" >/dev/null 2>&1
    grep -q merkhilfe /etc/pam.d/common-auth && echo "  FEHLER  PAM-Profile blieben zurueck"
}
trap aufraeumen EXIT
install -D -m 755 "$H/boskoop-merkhilfe-pam" "$E"
for p in zeigen fehler geschafft; do install -m 644 "$H/pam-$p" "/usr/share/pam-configs/boskoop-merkhilfe-$p"; done
pam-auth-update --package
pruef "PAM: drei Profile eingetragen, alle ohne Einfluss aufs Ergebnis" \
      "$(grep -c '^auth.\[default=ignore\] pam_exec.so quiet.*boskoop-merkhilfe-pam' /etc/pam.d/common-auth)" 3

busctl call org.freedesktop.Accounts "/org/freedesktop/Accounts/User$(busctl call org.freedesktop.Accounts \
    /org/freedesktop/Accounts org.freedesktop.Accounts FindUserByName s "$N" >/dev/null; echo "$U")" \
    org.freedesktop.Accounts.User SetPasswordHint s "Erstes Haustier ß"
# DIENST PASSWORT -> "ja|nein" und "+hilfe", wenn die Merkhilfe kam
versuch() {
    a=$(echo "$2" | pamtester "$1" "$N" authenticate 2>&1); r=nein
    case $a in *"successfully authenticated"*) r=ja ;; esac
    case $a in *"Erstes Haustier ß"*) r=$r+hilfe ;; esac
    echo $r
}
for d in lightdm xfce4-screensaver; do
    pruef "$d: richtiges Passwort" "$(versuch $d "$PW")" ja
    pruef "$d: drei falsche, noch keine Merkhilfe" "$(versuch $d x) $(versuch $d x) $(versuch $d x)" "nein nein nein"
    pruef "$d: beim vierten Mal mit Merkhilfe" "$(versuch $d x)" nein+hilfe
    pruef "$d: richtiges Passwort geht trotzdem" "$(versuch $d "$PW")" ja+hilfe
    pruef "$d: danach von vorn" "$(versuch $d x)" nein
    versuch $d "$PW" >/dev/null
done
printf 'auth include common-auth\naccount include common-account\n' > /etc/pam.d/boskoop-pruef
pruef "anderer Dienst (sudo usw.): nie eine Merkhilfe" \
      "$(for i in 1 2 3 4; do versuch boskoop-pruef x; done | sort -u) $(versuch boskoop-pruef "$PW")" "nein ja"
rm -f /etc/pam.d/boskoop-pruef
vorher=$(ls -A /run/boskoop-merkhilfe)
for boese in ../../etc/x -rf . 'a b' 'x;id'; do
    PAM_SERVICE=lightdm PAM_USER=$boese sh "$E" fehler; PAM_SERVICE=lightdm PAM_USER=$boese sh "$E" zeigen
done
pruef "erfundene Namen am Anmeldebild hinterlassen nichts" "$(ls -A /run/boskoop-merkhilfe)" "$vorher"
mv "$E" "$E.weg"
pruef "Skript fehlt: Anmelden geht, falsches bleibt falsch" "$(versuch lightdm "$PW") $(versuch lightdm x)" "ja nein"
printf '#!/bin/sh\nexit 1\n' > "$E"; chmod 755 "$E"
pruef "Skript kaputt: Anmelden geht, falsches bleibt falsch" "$(versuch lightdm "$PW") $(versuch lightdm x)" "ja nein"
mv "$E.weg" "$E"

Xvfb :83 -screen 0 900x700x24 >/dev/null 2>&1 & XPID=$!
sleep 1
[ -z "$BILDER" ] || { mkdir -p "$BILDER"; chown "$N" "$BILDER"; }
su "$N" -s /bin/sh -c "env -u XDG_RUNTIME_DIR HOME=~$N DISPLAY=:83 NO_AT_BRIDGE=1 LANG=C.UTF-8 LANGUAGE=de GTK_MODULES='${GTK_MODULES:-}' GTK_THEME='${GTK_THEME:-}' ${PYTHON:-/usr/bin/python3} -I '$H/pruefen-fenster.py' '$PW' $BILDER" || FEHLER=1
[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
