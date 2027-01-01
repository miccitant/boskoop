#!/bin/sh
# Prueft boskoop-firewall (Freigaben, Vorgaben bleiben aus) und boskoop-firewall-frage (wann gefragt wird)
# ohne echte Firewall: ufw wird durch ein Skript ersetzt, das nur mitschreibt.
#   sh programme/firewall-frage/pruefen.sh
set -u
D=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-python3}
T=$(mktemp -d); L1=; L2=; L3=; L4=; trap 'kill $L1 $L2 $L3 $L4 2>/dev/null; rm -rf "$T"' EXIT
export BOSKOOP_FIREWALL_DATEI=$T/freigaben.json BOSKOOP_FIREWALL_UFW=$T/ufw BOSKOOP_FIREWALL=$T/helfer
export BOSKOOP_FIREWALL_NMCLI=$T/nmcli NM_AKTIV=$T/nm-aktiv NM_ALLE=$T/nm-alle
printf '#!/bin/sh\necho "$*" >> %s/ufw.log\n' "$T" > $T/ufw; chmod +x $T/ufw
# NetworkManager zum Mitspielen: verbunden ist, was in nm-aktiv steht (GERAET:UUID:TYP:NAME), gespeichert nm-alle
cat > $T/nmcli <<'NM'
#!/bin/sh
[ -n "${NM_AUS:-}" ] && exit 8
if [ "$6" = "--active" ]; then [ -f "$NM_AKTIV" ] && cat "$NM_AKTIV"; exit 0; fi
if [ "$5" = show ]; then grep -i "^[^:]*:$6:" "$NM_ALLE" | head -1 | awk -F: '{print $4; print $3}' | grep . || exit 10; exit 0; fi
exit 1
NM
chmod +x $T/nmcli
HEIM=11111111-1111-1111-1111-111111111111; CAFE=22222222-2222-2222-2222-222222222222
printf 'wlp3s0:%s:802-11-wireless:Daheim\nwlp3s0:%s:802-11-wireless:Café\nenp0s20u1:33333333-3333-3333-3333-333333333333:802-3-ethernet:iPhone USB\n' $HEIM $CAFE > $T/nm-alle
printf 'wlp3s0:%s:802-11-wireless:Daheim\n' $HEIM > $T/nm-aktiv
printf '#!/bin/sh\nexec %s -I %s/boskoop-firewall "$@"\n' "$PY" "$D" > $T/helfer; chmod +x $T/helfer
F=0
ja() { if eval "$2"; then echo "ok   $1"; else echo "FEHLT $1"; F=$((F+1)); fi; }
H="$PY -I $D/boskoop-firewall"
Q="$PY -I $D/boskoop-firewall-frage"
liste() { $H liste | $PY -c "import json,sys; d={e['id']:e for e in json.load(sys.stdin)['freigaben']}; print($1)"; }

# Bau des ISO im chroot: das Netz des bauenden Rechners darf nirgends landen
BOSKOOP_FIREWALL_CHROOT=1 $H vorgaben
ja "im chroot: Vorgaben da, kein Netz gemerkt" '[ "$($PY -c "import json; d=json.load(open(\"$T/freigaben.json\")); print(len(d[\"freigaben\"]) > 0, d[\"zuhause\"], d[\"uebernommen\"], d[\"geraete\"])")" = "True [] [] []" ] && ! grep -q Daheim $T/freigaben.json'
ja "im chroot: keine Regel gesetzt" '! grep -q "^allow" $T/ufw.log 2>/dev/null'
rm -f $T/freigaben.json $T/ufw.log
export BOSKOOP_FIREWALL_CHROOT=0
$H vorgaben
ja "Vorgaben angelegt und an" '[ "$(liste "d[\"kdeconnect\"][\"an\"], d[\"airplay\"][\"an\"]")" = "True True" ]'
ja "KDE Connect nur aus dem lokalen Netz, nur im Zuhause-WLAN" 'grep -q "^allow in on wlp3s0 from 192.168.0.0/16 to any port 1714:1764 proto tcp comment boskoop KDE Connect" $T/ufw.log'
ja "keine offene Regel fuer alle" '! grep -q "from any\|^allow [0-9]\|^allow from" $T/ufw.log'
ja "erstes Mal: verbundenes Netz gilt als Zuhause (mit Hinweis)" '[ "$(liste "[n[\"name\"] for n in json.load(open(\"$T/freigaben.json\"))[\"uebernommen\"]]")" = "['"'"'Daheim'"'"']" ]'
: > $T/ufw.log
$H aus kdeconnect
ja "aus entfernt Regeln" 'grep -q "^delete allow in on wlp3s0 from 10.0.0.0/8 to any port 1714:1764 proto udp" $T/ufw.log'
: > $T/ufw.log
$H vorgaben
ja "Update laesst Abgeschaltetes aus" '[ "$(liste "d[\"kdeconnect\"][\"an\"]")" = False ] && ! grep -q "^allow .*1714" $T/ufw.log'
$H an kdeconnect
ja "wieder an" '[ "$(liste "d[\"kdeconnect\"][\"an\"]")" = True ] && grep -q "^allow .*1714" $T/ufw.log'
ja "falsche Regel abgewiesen" '! $H erlauben x X x "22;rm" 2>/dev/null'
ja "Bereich ohne Protokoll abgewiesen" '! $H erlauben x X x 1:9 2>/dev/null'
ja "falsche ID abgewiesen" '! $H erlauben "../a" X x 22/tcp 2>/dev/null'
# Die ganze Angabe muss passen, bis zum letzten Zeichen (auch ein Zeilenende am Schluss gilt nicht)
NL='
'
: > $T/ufw.log
ja "Regel mit Zeilenende am Schluss abgewiesen" '! $H erlauben x X x "22/tcp$NL" 2>/dev/null'
ja "ID mit Zeilenende am Schluss abgewiesen" '! $H erlauben "x$NL" X x 22/tcp 2>/dev/null'
ja "Pfad muss ganz angegeben sein" '! $H erlauben x X x 22/tcp pfad=irgendwo 2>/dev/null'
ja "Pfad ohne Regel reicht nicht" '! $H erlauben x X x pfad=/usr/bin/x 2>/dev/null'
ja "nichts davon kam bei ufw an" '[ ! -s $T/ufw.log ] && [ "$(liste "\"x\" in d")" = False ]'

# --- eine Liste, die nicht von diesem Helfer stammt: nur was er selbst so schreiben wuerde, zaehlt
cp $T/freigaben.json $T/freigaben.gut
$PY - "$T/freigaben.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
d["freigaben"] += [
    {"id": "gut", "name": "Gut", "programm": "gut", "regeln": ["4000/tcp", "4001/udp\n", "1;2", 7, "9:8/tcp"], "an": True,
     "pfad": "/opt/gut/gut"},
    {"id": "../weg", "name": "x", "programm": "x", "regeln": ["4002/tcp"], "an": True},
    {"id": "ohne-regeln", "an": "ja", "pfad": "nicht/ganz"},
    "kein Eintrag", None, {"name": "ohne ID"},
    {"id": "gut", "name": "doppelt", "programm": "x", "regeln": ["4003/tcp"], "an": True},
]
json.dump(d, open(sys.argv[1], "w"))
PY
ja "fremde Liste: Brauchbares bleibt, der Rest faellt weg" '[ "$(liste "d[\"gut\"][\"regeln\"], d[\"gut\"][\"name\"], d[\"gut\"][\"pfad\"], sorted(k for k in d if k not in (\"kdeconnect\", \"brieftaube\", \"brieftaube-iphone\", \"iphone-kopieren\", \"airplay\"))")" = "['"'"'4000/tcp'"'"', '"'"'4001/udp'"'"'] Gut /opt/gut/gut ['"'"'gut'"'"', '"'"'ohne-regeln'"'"']" ]'
ja "fremde Liste: ohne Regeln und nicht an" '[ "$(liste "d[\"ohne-regeln\"][\"regeln\"], d[\"ohne-regeln\"][\"an\"], \"pfad\" in d[\"ohne-regeln\"]")" = "[] False False" ]'
: > $T/ufw.log
ja "fremde Liste: aus geht ohne Absturz" '$H aus gut && grep -q "^delete allow in on wlp3s0 from 192.168.0.0/16 to any port 4001 proto udp$" $T/ufw.log'
ja "fremde Liste: nur saubere Regeln erreichen ufw" '! grep -v "^delete allow in on wlp3s0 from [0-9./]* to any port 400[01] proto [a-z]*$" $T/ufw.log | grep -q .'
ja "keine Datei, kaputte Datei: leere Liste statt Absturz" 'echo "{kaputt" > $T/freigaben.json && [ "$($H liste | $PY -c "import json,sys; print(json.load(sys.stdin)[\"freigaben\"])")" = "[]" ]'
cp $T/freigaben.gut $T/freigaben.json

# --- wann gefragt wird: ein Programm dieses Kontos wartet auf TCP 47123, eines nur lokal auf 47124
printf "import socket,time\ns=socket.socket(); s.bind((\"0.0.0.0\",47123)); s.listen()\nu=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); u.bind((\"0.0.0.0\",0))\nopen(\"%s/udp-port\",\"w\").write(str(u.getsockname()[1])); time.sleep(60)\n" "$T" > $T/mein-dienst; $PY -I $T/mein-dienst & L1=$!
$PY -c 'import socket,time; s=socket.socket(); s.bind(("127.0.0.1",47124)); s.listen(); time.sleep(60)' & L2=$!
# ein zweites Programm, das genauso heisst, aber woanders liegt, und eines, das wie eine feste Freigabe heisst
mkdir $T/woanders
printf "import socket,time\ns=socket.socket(); s.bind((\"0.0.0.0\",47125)); s.listen(); time.sleep(60)\n" > $T/woanders/mein-dienst
$PY -I $T/woanders/mein-dienst & L3=$!
printf "import socket,time\ns=socket.socket(); s.bind((\"0.0.0.0\",47126)); s.listen(); time.sleep(60)\n" > $T/airplay
$PY -I $T/airplay & L4=$!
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
# --- erlaubt ist genau das Programm, nach dem gefragt wurde
ja "die Nachfrage nennt, wo das Programm liegt" 'echo "$r" | grep -q "$T/mein-dienst.)\$"'
$H erlauben "$FID" Test python3 47123/tcp "pfad=$T/mein-dienst"
ja "gemerkt, wo das erlaubte Programm liegt" '[ "$(liste "d[\"$FID\"][\"pfad\"]")" = "$T/mein-dienst" ]'
r3=$($Q --zeile "$(printf "$Z" 47125)")
ja "gleicher Name, anderer Ort: eigene Frage unter eigener ID ($r3)" 'echo "$r3" | grep -q "^(.fragen., .mein-dienst+[0-9a-f]\{6\}., .*47125/tcp.*$T/woanders/mein-dienst.)\$"'
ja "und nichts davon kommt still zur ersten Freigabe" '[ "$(liste "d[\"$FID\"][\"regeln\"]")" = "['"'"'47000/tcp'"'"', '"'"'47123/tcp'"'"']" ]'
FID3=$(echo "$r3" | sed -E "s/^\('fragen', '([^']*)'.*/\1/")
$H ablehnen "$FID3" Test python3 47125/tcp "pfad=$T/woanders/mein-dienst"
ja "abgelehnt gilt fuer genau dieses Programm" '[ "$($Q --zeile "$(printf "$Z" 47125)")" = None ] && [ "$(liste "d[\"$FID\"][\"an\"], d[\"$FID3\"][\"an\"]")" = "True False" ]'
r4=$($Q --zeile "$(printf "$Z" 47126)")
ja "heisst wie eine feste Freigabe: eigene Frage, die feste bleibt wie sie ist ($r4)" 'echo "$r4" | grep -q "^(.fragen., .airplay+[0-9a-f]\{6\}., " && [ "$(liste "d[\"airplay\"][\"regeln\"]")" = "['"'"'6001:6002/udp'"'"']" ]'

# --- Zuhause-Netze: Freigaben nur, wo das Netz als Zuhause gemerkt ist
$H an kdeconnect; : > $T/ufw.log
$H netz wlp3s0 $HEIM down
printf 'wlp3s0:%s:802-11-wireless:Café\n' $CAFE > $T/nm-aktiv
$H netz wlp3s0 $CAFE pre-up
ja "fremdes WLAN: Regeln schon vor dem Verbinden weg" 'grep -q "^delete allow in on wlp3s0 .* 1714:1764" $T/ufw.log && ! grep -q "^allow" $T/ufw.log && [ "$(liste "json.load(open(\"$T/freigaben.json\"))[\"geraete\"]")" = "[]" ]'
r5=$($Q --zeile "$(printf "$Z" 1716)")
ja "erlaubt, aber unterwegs: Hinweis statt Frage ($r5)" '[ "$r5" = "('"'"'netz'"'"', '"'"'wlp3s0'"'"', '"'"'KDE Connect'"'"')" ]'
ja "liste nennt das verbundene Netz, nicht Zuhause" '[ "$($H liste | $PY -c "import json,sys; print([(n[\"name\"], n[\"zuhause\"]) for n in json.load(sys.stdin)[\"netze\"]])")" = "[('"'"'Café'"'"', False)]" ]'
: > $T/ufw.log
$H netz wlp3s0 $HEIM up
ja "spaetes up vom alten Netz oeffnet nichts" '[ ! -s $T/ufw.log ]'
$H zuhause $CAFE
ja "ein Klick: als Zuhause gemerkt, Regeln da" 'grep -q "^allow in on wlp3s0 from 10.0.0.0/8 to any port 1714:1764 proto udp" $T/ufw.log && [ "$($Q --zeile "$(printf "$Z" 1716)")" = None ]'
: > $T/ufw.log
$H unterwegs $CAFE
ja "und zurueck: Regeln wieder weg" 'grep -q "^delete allow in on wlp3s0 .* 1714:1764" $T/ufw.log && ! grep -q "^allow" $T/ufw.log'
ja "unbekannte oder falsche Verbindung abgewiesen" '! $H zuhause 44444444-4444-4444-4444-444444444444 2>/dev/null && ! $H zuhause "x;y" 2>/dev/null'
printf 'tun0:%s:vpn:Firma\n' 55555555-5555-5555-5555-555555555555 > $T/nm-aktiv
ja "VPN zaehlt nicht als Netz" '[ "$($H liste | $PY -c "import json,sys; print(json.load(sys.stdin)[\"netze\"])")" = "[]" ]'
printf 'wlp3s0:%s:802-11-wireless:Daheim\n' $HEIM > $T/nm-aktiv
: > $T/ufw.log
NM_AUS=1 $H netz
ja "NetworkManager antwortet nicht: alles bleibt, wie es ist" '[ ! -s $T/ufw.log ]'
$H netz
ja "wieder daheim: Regeln wieder da" 'grep -q "^allow in on wlp3s0 .* 1714:1764" $T/ufw.log'

# --- frische Installation (ISO im chroot, kein NetworkManager): noch kein Netz ist Zuhause
export BOSKOOP_FIREWALL_DATEI=$T/frisch.json; : > $T/ufw.log
NM_AUS=1 $H vorgaben
ja "frisch: nichts offen, kein Zuhause" '! grep -q "^allow" $T/ufw.log && [ "$($PY -c "import json; d=json.load(open(\"$T/frisch.json\")); print(d[\"zuhause\"], d[\"ausstehend\"])")" = "[] False" ]'
# --- Update ohne Netz: das erste Netz danach gilt als Zuhause
export BOSKOOP_FIREWALL_DATEI=$T/alt.json; : > $T/ufw.log
echo '{"freigaben":[{"id":"brieftaube","name":"Brieftaube","programm":"localsend_app","regeln":["53317"],"an":true}]}' > $T/alt.json
: > $T/nm-aktiv
$H vorgaben
ja "Update: alte Regeln fuer jedes Netz entfernt" 'grep -q "^delete allow from 192.168.0.0/16 to any port 53317$" $T/ufw.log && ! grep -q "^allow" $T/ufw.log'
printf 'wlp3s0:%s:802-11-wireless:Daheim\n' $HEIM > $T/nm-aktiv
$H netz wlp3s0 $HEIM up
ja "Update ohne Netz: erstes Netz danach ist Zuhause" 'grep -q "^allow in on wlp3s0 from 192.168.0.0/16 to any port 53317 comment boskoop Brieftaube" $T/ufw.log && [ "$($PY -c "import json; d=json.load(open(\"$T/alt.json\")); print(d[\"ausstehend\"], [n[\"name\"] for n in d[\"uebernommen\"]])")" = "False ['"'"'Daheim'"'"']" ]'
ja "NetworkManager-Skript ist gueltiges sh" 'sh -n $D/50-boskoop-firewall'

echo; [ $F = 0 ] && echo "Alles gut." || { echo "$F Fehler."; exit 1; }
