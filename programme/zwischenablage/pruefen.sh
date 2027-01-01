#!/bin/sh
# Zwei "Macs" in eigenen Netzen auf diesem Rechner, beide mit echtem KDE Connect: koppeln, kopieren, Passwoerter.
# Braucht root, kdeconnect, xvfb, xclip, dbus, iproute2, python3-gi, python3-pyqt5:
#   sudo sh programme/zwischenablage/pruefen.sh
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); PY=${PYTHON:-/usr/bin/python3}; FEHLER=0
D=$(ls /usr/lib/*/libexec/kdeconnectd | head -1); PIDS=""
ende() { kill $PIDS 2>/dev/null; ip netns del bzA 2>/dev/null; ip netns del bzB 2>/dev/null; rm -rf "$T"; }
trap ende EXIT
pruefe() { if [ "$2" = "$3" ]; then echo "  ok      $1"; else echo "  FEHLER  $1: '$2' statt '$3'"; FEHLER=1; fi; }
ip netns add bzA; ip netns add bzB
ip link add bzva netns bzA type veth peer name bzvb netns bzB
ip -n bzA addr add 10.78.0.1/24 dev bzva; ip -n bzB addr add 10.78.0.2/24 dev bzvb
for n in bzA bzB; do ip -n $n link set lo up; done
ip -n bzA link set bzva up; ip -n bzB link set bzvb up
ip -n bzA route add default via 10.78.0.2; ip -n bzB route add default via 10.78.0.1
nr=91
for n in A B; do
    mkdir -p "$T/$n/run" "$T/$n/home"; chmod 700 "$T/$n/run"
    printf 'export HOME=%s/home XDG_RUNTIME_DIR=%s/run XDG_CONFIG_HOME= DISPLAY=:%s DBUS_SESSION_BUS_ADDRESS=unix:path=%s/run/bus\n' \
        "$T/$n" "$T/$n" $nr "$T/$n" > "$T/$n/env"
    Xvfb :$nr >/dev/null 2>&1 & PIDS="$PIDS $!"
    dbus-daemon --session --address="unix:path=$T/$n/run/bus" --nofork >/dev/null 2>&1 & PIDS="$PIDS $!"
    nr=$((nr + 1))
done
auf() { n=$1; shift; ( . "$T/$n/env"; exec ip netns exec "bz$n" "$@" ); }
ablage() { auf "$1" timeout 3 xclip -o -selection clipboard 2>/dev/null; }
kopiere() { printf %s "$2" | auf "$1" xclip -i -selection clipboard >/dev/null 2>&1; }
bz() { n=$1; shift; auf $n $PY -I "$H/boskoop-zwischenablage" "$@"; }
feld() { bz "$1" liste | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[0]['$2'] if d else '')"; }
cat > "$T/pw.py" <<'P'
# kopiert wie KeePassXC: Text und Kennzeichen, danach leeren
import sys
from PyQt5.QtCore import QMimeData, QTimer
from PyQt5.QtWidgets import QApplication
a = QApplication(sys.argv[:1]); m = QMimeData(); m.setText(sys.argv[1])
m.setData("x-kde-passwordManagerHint", b"secret"); a.clipboard().setMimeData(m)
QTimer.singleShot(2500, a.quit); a.exec_()
P
passwort() { auf A $PY "$T/pw.py" "$1" >/dev/null 2>&1 & w=$!; sleep 1.5; ablage B; wait $w; }
sleep 1
for n in A B; do auf $n "$D" >/dev/null 2>&1 & PIDS="$PIDS $!"; done
# bis sich beide sehen (starten beide zugleich, verwirft KDE Connect manchmal die erste Verbindung)
for i in 1 2 3 4 5 6; do
    sleep 2; [ -n "$(feld A id)" ] && [ -n "$(feld B id)" ] && break
    bz B liste --umsehen >/dev/null
done
b=$(feld A id); a=$(feld B id)
bz A liste --umsehen >/dev/null; bz B liste --umsehen >/dev/null; sleep 1
pruefe "Geraet gefunden, nicht gekoppelt" "$(feld A da) $(feld A gekoppelt)" "True False"
bz A koppeln "$b"; sleep 1
pruefe "B sieht die Anfrage" "$(feld B will_koppeln)" True
s=$(feld A schluessel); pruefe "gleicher Schluessel auf beiden" "$s" "$(feld B schluessel)"
pruefe "Schluessel hat acht Zeichen" "${#s}" 8
bz B annehmen "$a"; sleep 1
pruefe "gekoppelt" "$(feld A gekoppelt) $(feld B gekoppelt)" "True True"
kopiere A "Grüße von A"; sleep 1; pruefe "A kopiert, B setzt ein" "$(ablage B)" "Grüße von A"
kopiere B "zurück von B"; sleep 1; pruefe "B kopiert, A setzt ein" "$(ablage A)" "zurück von B"
f="$T/A/home/.config/kdeconnect/$b/kdeconnect_clipboard/config"
rm -f "$f"; auf A dbus-send --session --type=signal "/kdeconnect/$b/kdeconnect_clipboard" org.kde.kdeconnect.config.configChanged; sleep .5
pruefe "ohne Schutz geht das Passwort mit (KDE Connects Vorgabe)" "$(passwort geheim1)" geheim1
bz A schutz; kopiere A normal; sleep 1
pruefe "mit Schutz bleibt es hier" "$(passwort geheim2)" normal
kopiere A "weiter"; sleep 1; pruefe "anderes geht weiter mit" "$(ablage B)" weiter
sed -i 's/sendPassword=false/sendPassword=true/' "$f"; bz A schutz
pruefe "eigene Wahl in KDE Connect bleibt" "$(grep sendPassword "$f")" sendPassword=true
bz A teilen "$b" aus; kopiere A "nur hier"; sleep 1; pruefe "Schalter aus: B bleibt" "$(ablage B)" weiter
pruefe "Liste zeigt aus" "$(feld A teilen)" False
bz A teilen "$b" an; kopiere A "wieder"; sleep 1; pruefe "Schalter an" "$(ablage B)" wieder
bz A teilen "../x" an 2>/dev/null; pruefe "fremde Kennung abgelehnt" $? 2
bz A trennen "$b"; sleep 1; pruefe "getrennt" "$(feld A gekoppelt)" False
kopiere A "privat"; sleep 1; pruefe "getrennt: nichts geht mehr mit" "$(ablage B)" wieder
[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
