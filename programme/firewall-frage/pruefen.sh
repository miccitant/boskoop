#!/bin/sh
# Prueft boskoop-firewall (Freigaben, Vorgaben bleiben aus) und boskoop-firewall-frage (wann gefragt wird)
# ohne echte Firewall: ufw wird durch ein Skript ersetzt, das nur mitschreibt.
#   sh programme/firewall-frage/pruefen.sh
set -u
D=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-python3}
T=$(mktemp -d); trap 'kill $L1 $L2 2>/dev/null; rm -rf "$T"' EXIT
export BOSKOOP_FIREWALL_DATEI=$T/freigaben.json BOSKOOP_FIREWALL_UFW=$T/ufw BOSKOOP_FIREWALL=$T/helfer
printf '#!/bin/sh\necho "$*" >> %s/ufw.log\n' "$T" > $T/ufw; chmod +x $T/ufw
printf '#!/bin/sh\nexec %s -I %s/boskoop-firewall "$@"\n' "$PY" "$D" > $T/helfer; chmod +x $T/helfer
F=0
ja() { if eval "$2"; then echo "ok   $1"; else echo "FEHLT $1"; F=$((F+1)); fi; }
H="$PY -I $D/boskoop-firewall"
Q="$PY -I $D/boskoop-firewall-frage"
liste() { $H liste | $PY -c "import json,sys; d={e['id']:e for e in json.load(sys.stdin)['freigaben']}; print($1)"; }

$H vorgaben
ja "Vorgaben angelegt und an" '[ "$(liste "d[\"kdeconnect\"][\"an\"], d[\"airplay\"][\"an\"]")" = "True True" ]'
ja "KDE Connect nur aus dem Heimnetz" 'grep -q "^allow from 192.168.0.0/16 to any port 1714:1764 proto tcp comment boskoop KDE Connect" $T/ufw.log'
ja "keine offene Regel fuer alle" '! grep -q "from any\|^allow [0-9]" $T/ufw.log'
: > $T/ufw.log
$H aus kdeconnect
ja "aus entfernt Regeln" 'grep -q "^delete allow from 10.0.0.0/8 to any port 1714:1764 proto udp" $T/ufw.log'
: > $T/ufw.log
$H vorgaben
ja "Update laesst Abgeschaltetes aus" '[ "$(liste "d[\"kdeconnect\"][\"an\"]")" = False ] && ! grep -q "^allow .*1714" $T/ufw.log'
$H an kdeconnect
ja "wieder an" '[ "$(liste "d[\"kdeconnect\"][\"an\"]")" = True ] && grep -q "^allow .*1714" $T/ufw.log'
ja "falsche Regel abgewiesen" '! $H erlauben x X x "22;rm" 2>/dev/null'
ja "Bereich ohne Protokoll abgewiesen" '! $H erlauben x X x 1:9 2>/dev/null'
ja "falsche ID abgewiesen" '! $H erlauben "../a" X x 22/tcp 2>/dev/null'

# --- wann gefragt wird: ein Programm dieses Kontos wartet auf TCP 47123, eines nur lokal auf 47124
printf "import socket,time\ns=socket.socket(); s.bind((\"0.0.0.0\",47123)); s.listen()\nu=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); u.bind((\"0.0.0.0\",0))\nopen(\"%s/udp-port\",\"w\").write(str(u.getsockname()[1])); time.sleep(60)\n" "$T" > $T/mein-dienst; $PY -I $T/mein-dienst & L1=$!
$PY -c 'import socket,time; s=socket.socket(); s.bind(("127.0.0.1",47124)); s.listen(); time.sleep(60)' & L2=$!
sleep 1
Z='[UFW BLOCK] IN=wlp3s0 OUT= MAC=aa SRC=192.168.0.108 DST=192.168.0.20 LEN=64 TOS=0x00 PROTO=TCP SPT=50000 DPT=%s WINDOW=65535 SYN URGP=0'
r=$($Q --zeile "$(printf "$Z" 47123)")
ja "fragt, wenn ein eigenes Programm wartet ($r)" 'echo "$r" | grep -q "^(.fragen., .mein-dienst., .mein-dienst.*47123/tcp"'
ja "zufaelliger UDP-Port (nur ausgehend) nicht mit freigegeben" '! echo "$r" | grep -q "/udp"'
UP=$(cat $T/udp-port)
ZU='[UFW BLOCK] IN=wlp3s0 OUT= MAC=aa SRC=192.168.0.108 DST=192.168.0.20 LEN=64 TOS=0x00 PROTO=UDP SPT=50000 DPT=%s LEN=20'
r2=$($Q --zeile "$(printf "$ZU" $UP)")
ja "kommt genau dort etwas an, wird dieser UDP-Port gefragt ($r2)" 'echo "$r2" | grep -q "$UP/udp"'
ja "fragt nicht, wenn niemand wartet" '[ "$($Q --zeile "$(printf "$Z" 47999)")" = None ]'
ja "fragt nicht bei nur lokal" '[ "$($Q --zeile "$(printf "$Z" 47124)")" = None ]'
ja "fragt nicht aus dem Internet" '[ "$($Q --zeile "$(printf "$Z" 47123 | sed s/192.168.0.108/8.8.8.8/)")" = None ]'
ja "fragt nicht bei gesperrter Vorgabe" '$H aus kdeconnect && [ "$($Q --zeile "$(printf "$Z" 1716)")" = None ]'
FID=$(echo "$r" | sed -E "s/^\('fragen', '([^']*)'.*/\1/")
$H ablehnen "$FID" Test python3 47123/tcp
ja "nach Ablehnen nicht wieder fragen" '[ "$($Q --zeile "$(printf "$Z" 47123)")" = None ]'
$H entfernen "$FID"; : > $T/ufw.log
$H erlauben "$FID" Test python3 47000/tcp
r=$($Q --zeile "$(printf "$Z" 47123)")
ja "erlaubtes Programm, neuer Port: still dazu ($r)" 'echo "$r" | grep -q "^(.still."'
echo; [ $F = 0 ] && echo "Alles gut." || { echo "$F Fehler."; exit 1; }
