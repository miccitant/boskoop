#!/bin/sh
# boskoop: Versuch, ob sich auf MacBooks 2006-2008 (Smart-Battery-Akku, kein BCLM im SMC) das Laden anhalten laesst.
# Laedt den Treiber sbshc 1.2 (mit Versuchsschalter /sys/kernel/debug/boskoop-sbshc/lader) bis zum naechsten
# Neustart, probiert nacheinander die Wege aus dem Smart-Battery-Standard und schreibt alles nach ~/ladetest.txt.
# Am Ende ist alles wieder wie vorher (Laden frei). Dauer etwa 6 Minuten. Netzteil muss stecken, Akku unter ~90 %.
#   sudo sh ladetest.sh
QUELLE=${QUELLE:-https://raw.githubusercontent.com/miccitant/boskoop/claude/project-thread-s2qdxh/programme/akku-sbs}
NUTZER=${SUDO_USER:-root}
HEIM=$(getent passwd "$NUTZER" | cut -d: -f6)
BERICHT=${HEIM:-/root}/ladetest.txt
L=/sys/kernel/debug/boskoop-sbshc/lader
SMC=/sys/devices/platform/applesmc.768
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
exec > "$BERICHT" 2>&1
chown "$NUTZER" "$BERICHT" 2>/dev/null
echo "ladetest $(date '+%F %T')  $(cat /sys/class/dmi/id/product_name)  Kernel $(uname -r)"
[ -d /sys/module/sbshc ] || { echo "Kein Smart-Battery-Bus (sbshc) auf diesem Mac: Test nicht noetig."; exit 0; }
if [ "$(cat /sys/class/power_supply/BAT0/status 2>/dev/null)" != Charging ]; then
    echo "Der Akku laedt gerade nicht ($(cat /sys/class/power_supply/BAT0/status 2>/dev/null), $(cat /sys/class/power_supply/BAT0/capacity 2>/dev/null) %)."
    echo "Bitte Netzteil abziehen, bis etwa 85 %, wieder anstecken und den Test neu starten."
    echo "Akku laedt nicht: Ergebnis steht in $BERICHT" >&2
    exit 0
fi

# SMC-Schluessel, die mit Akku und Netzteil zu tun haben, zum Mitlesen merken
SMCIDX=""
if [ -r $SMC/key_count ]; then
    n=$(cat $SMC/key_count); i=0
    while [ $i -lt "$n" ]; do
        echo $i > $SMC/key_at_index
        case "$(cat $SMC/key_at_index_name)" in AC*|B0A*|B0St|BSIn|BCCT|BBIN|BATP) SMCIDX="$SMCIDX $i";; esac
        i=$((i+1))
    done
fi

T=/tmp/boskoop-ladetest; rm -rf $T; mkdir -p $T
for f in sbshc.c sbshc.h Makefile; do curl -fsSL "$QUELLE/$f" -o "$T/$f" || { echo "Download $f fehlgeschlagen"; exit 1; }; done
make -C "/lib/modules/$(uname -r)/build" M=$T modules > $T/bau.log 2>&1 || { echo "Bauen fehlgeschlagen:"; tail -20 $T/bau.log; exit 1; }
echo "Treiber gebaut: $(modinfo -F version $T/sbshc.ko)"

modprobe -r sbs 2>/dev/null
rmmod sbshc 2>/dev/null
insmod $T/sbshc.ko || { echo "Laden des Versuchstreibers fehlgeschlagen"; modprobe sbs; exit 1; }
modprobe sbs
mountpoint -q /sys/kernel/debug || mount -t debugfs none /sys/kernel/debug
sleep 5
[ -e $L ] || { echo "Versuchsschalter fehlt"; exit 1; }

zurueck() { echo frei > $L 2>/dev/null; echo akku-normal > $L 2>/dev/null; }
trap 'zurueck' EXIT
trap 'exit 1' INT TERM HUP

bild() {
    echo "--- $(date +%T) $1"
    B=/sys/class/power_supply/BAT0
    echo "linux: status=$(cat $B/status 2>/dev/null) capacity=$(cat $B/capacity 2>/dev/null) current_now=$(cat $B/current_now 2>/dev/null) voltage_now=$(cat $B/voltage_now 2>/dev/null) netz=$(cat /sys/class/power_supply/ADP1/online 2>/dev/null)"
    for k in $SMCIDX; do
        echo $k > $SMC/key_at_index
        printf 'smc %s %s\n' "$(cat $SMC/key_at_index_name)" "$(od -An -tx1 $SMC/key_at_index_data 2>/dev/null)"
    done
    cat $L
}
schritt() { # NAME SEKUNDEN
    s=0
    while [ $s -lt "$2" ]; do bild "$1 +${s}s"; sleep 15; s=$((s+15)); done
}
tue() { echo "=== $1"; echo "$1" > $L && echo "-> angenommen" || echo "-> abgelehnt"; }

echo; echo "=== A: normal (sollte laden)"; schritt normal 30
tue sperren;                       schritt "B ChargerMode INHIBIT" 90
tue frei;                          schritt "C wieder frei" 45
tue akku-ruhig; tue "strom 0";     schritt "D Akku still + Ladestrom 0" 90
tue "strom 0";                     schritt "D2 Ladestrom 0 nochmal" 30
zurueck; echo "=== zurueck: frei + akku-normal"; schritt "E wieder normal" 45
dmesg | grep -i "boskoop-sbshc\|sbs" | tail -20
echo "fertig $(date +%T). Versuchstreiber bleibt bis zum naechsten Neustart geladen (sonst unveraendert)."
