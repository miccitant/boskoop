#!/bin/sh
# Prueft boskoop-schreibgrenze mit nachgebautem /sys.  sh programme/wechselplatten/pruefen.sh
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; F=0
S=$T/sys; mkdir -p "$S/dev/block" "$S/block" "$T/etc/boskoop"
platte() { mkdir -p "$S/devices/$1/${1}1" "$S/devices/$1/slaves"; echo "$2" > "$S/devices/$1/removable"
    echo 1 > "$S/devices/$1/${1}1/partition"; echo "$3:0" > "$S/devices/$1/dev"; echo "$3:1" > "$S/devices/$1/${1}1/dev"
    ln -s "../devices/$1" "$S/block/$1"; ln -s "../../devices/$1" "$S/dev/block/$3:0"; ln -s "../../devices/$1/${1}1" "$S/dev/block/$3:1"; }
platte sda 0 8; platte sdb 1 9; platte sdc 0 10; platte mmcblk0 0 11
mkdir -p "$S/devices/dm-0/slaves"; ln -s ../../sdc/sdc1 "$S/devices/dm-0/slaves/sdc1"; ln -s ../../devices/dm-0 "$S/dev/block/12:0"
pruef() { e=$(BOSKOOP_TEST_WURZEL=$T BOSKOOP_TEST_NR=$2 sh "$H/boskoop-schreibgrenze" "$3"); 
    if [ "$e" = "$4" ]; then echo "  ok      $1"; else echo "  FEHLER  $1: '$e' statt '$4'"; F=1; fi; }
pruef "Stick"                                 8:1  sdb 33554432
pruef "USB-Festplatte"                        8:1  sdc 134217728
pruef "Speicherkarte"                         8:1  mmcblk0 33554432
pruef "System laeuft von dieser USB-Platte"   10:1 sdc ""
pruef "System verschluesselt auf USB-Platte"  12:0 sdc ""
pruef "Platte gibt es nicht"                  8:1  sdz ""
touch "$T/etc/boskoop/schreibgrenze-aus"; pruef "abgeschaltet" 8:1 sdb ""
[ $F = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."; exit $F
