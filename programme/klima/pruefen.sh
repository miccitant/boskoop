#!/bin/sh
# Prueft boskoop-klima ohne echten Mac: erst den Regler an einem nachgebildeten MacBook Pro 2013 (pruefen.c),
# dann den Dienst mit einem falschen /sys (Fuehler, Luefter, Leistungsgrenze als Dateien).
#   sh programme/klima/pruefen.sh
set -u
H=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
FEHLER=0
ok() { echo "  ok      $1"; }
fehler() { echo "  FEHLER  $1"; FEHLER=1; }
pruef() { if [ "$2" = "$3" ]; then ok "$1"; else fehler "$1: erwartet $3, ist $2"; fi; }

cc -O2 -Wall -Wextra -Werror -o "$T/regler" "$H/pruefen.c" || exit 1
cc -O2 -Wall -Wextra -Werror -o "$T/klima" "$H/boskoop-klima.c" || exit 1
"$T/regler" | sed 's/^/  /' | cut -c1-120
[ "$("$T/regler" | tail -1)" = "Regler in Ordnung." ] || FEHLER=1

# ---- falscher Mac: MacBook Pro 11,1 (ein Luefter 1300 bis 6200, Prozessor-Grenze 100 Grad, 13 W im Modus)
mac() {   # mac ORDNER TEMPERATUR
  W=$1
  rm -rf "$W"; S=$W/sys/devices/platform/applesmc.768; C=$W/sys/class/hwmon/hwmon2; R=$W/sys/class/powercap/intel-rapl:0
  mkdir -p "$S" "$C" "$R" "$W/run/leise"
  echo coretemp > "$C/name"; echo "$2" > "$C/temp1_input"; echo $(($2 - 3000)) > "$C/temp2_input"; echo 100000 > "$C/temp1_crit"
  echo 1300 > "$S/fan1_min"; echo 6200 > "$S/fan1_max"; echo 1300 > "$S/fan1_input"; echo 1 > "$S/fan1_manual"
  echo long_term > "$R/constraint_0_name"; echo 13000000 > "$R/constraint_0_power_limit_uw"
  echo short_term > "$R/constraint_1_name"; echo 28000000 > "$R/constraint_1_power_limit_uw"
  printf 'modus=ausgewogen\nt_steigt=70\nt_voll=86\ndeckel=40\npl1=13\nboden=8\n' > "$W/run/leise/klima"
}
lauf() {   # lauf ORDNER SCHRITTE  -> Ende-Code
  KLIMA_WURZEL=$1 KLIMA_TAKT_MS=1 KLIMA_SCHRITTE=$2 "$T/klima" 2>"$1/log"; echo $?
}
S() { cat "$1/sys/devices/platform/applesmc.768/$2"; }
P() { cat "$1/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw"; }

echo "Dienst:"
# 1) kuehl: Luefter bleibt am Minimum, Automatik an, Leistung unberuehrt
mac "$T/a" 55000
( sleep 0.3; cp "$T/a/sys/devices/platform/applesmc.768/fan1_min" "$T/a/mitte.min"; cp "$T/a/run/boskoop-klima/stand" "$T/a/mitte.stand" 2>/dev/null ) &
pruef "kuehl: endet sauber" "$(lauf "$T/a" 600)" 0; wait
pruef "kuehl: Mindestdrehzahl bleibt ab Werk" "$(S "$T/a" fan1_min)" 1300
pruef "kuehl: Apples Automatik eingeschaltet" "$(S "$T/a" fan1_manual)" 0
pruef "kuehl: Leistung unberuehrt" "$(P "$T/a")" 13000000
grep -q "^modus=ausgewogen" "$T/a/mitte.stand" 2>/dev/null && ok "Stand-Datei waehrend des Laufs" || fehler "Stand-Datei fehlt"
[ ! -e "$T/a/run/boskoop-klima/stand" ] && [ ! -e "$T/a/run/boskoop-klima/fan1.werk" ] && ok "nach dem Ende aufgeraeumt" || fehler "Reste in /run/boskoop-klima"

# 2) warm (78 Grad): Luefter steigt auf die Kurve, hoechstens bis zum Deckel (40 % = 3260); am Ende wieder ab Werk
mac "$T/b" 78000
( sleep 0.5; cp "$T/b/sys/devices/platform/applesmc.768/fan1_min" "$T/b/mitte.min" ) &
# der falsche Luefter "folgt": Ist-Drehzahl hoch, sonst meldet der Dienst zu Recht einen Fehler
echo 3000 > "$T/b/sys/devices/platform/applesmc.768/fan1_input"
pruef "warm: endet sauber" "$(lauf "$T/b" 1500)" 0; wait
m=$(cat "$T/b/mitte.min")
[ "$m" -gt 2300 ] && [ "$m" -le 3260 ] && ok "warm: Mindestdrehzahl waehrend des Laufs $m U/min (Kurve, unter dem Deckel)" || fehler "warm: Mindestdrehzahl $m"
pruef "warm: danach wieder ab Werk" "$(S "$T/b" fan1_min)" 1300
pruef "warm: Leistung unberuehrt (unter der Deckel-Temperatur)" "$(P "$T/b")" 13000000

# 2b) Grenze ab Werk offen (100 W) und heiss: Die Ruecknahme setzt beim Verbrauch an (19 W), nicht bei 100 W
mac "$T/o" 93000
printf 'modus=power\nt_steigt=64\nt_voll=90\ndeckel=100\npl1=100\nboden=62\n' > "$T/o/run/leise/klima"
echo 100000000 > "$T/o/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw"; echo 6200 > "$T/o/sys/devices/platform/applesmc.768/fan1_input"
( sleep 1.2; cp "$T/o/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw" "$T/o/mitte.pl1" ) &
pruef "offen: endet sauber" "$(KLIMA_TEST_WATT=19 lauf "$T/o" 4000)" 0; wait
p=$(cat "$T/o/mitte.pl1")
[ "$p" -lt 19000000 ] && [ "$p" -ge 11700000 ] && ok "offen: Leistung vom Verbrauch aus zurueckgenommen ($p)" || fehler "offen: Leistung $p"
pruef "offen: danach wieder 100 W" "$(P "$T/o")" 100000000

# 3) heiss am Deckel (88 Grad): Leistung wird zurueckgenommen, nicht unter den Boden; am Ende wieder 13 W
mac "$T/c" 88000
echo 3260 > "$T/c/sys/devices/platform/applesmc.768/fan1_input"
( sleep 1.2; cp "$T/c/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw" "$T/c/mitte.pl1"; cp "$T/c/sys/devices/platform/applesmc.768/fan1_min" "$T/c/mitte.min" ) &
pruef "heiss: endet sauber" "$(lauf "$T/c" 4000)" 0; wait
p=$(cat "$T/c/mitte.pl1"); m=$(cat "$T/c/mitte.min")
[ "$p" -lt 13000000 ] && [ "$p" -ge 8000000 ] && ok "heiss: Leistung zurueckgenommen auf $((p / 100000)) Zehntel-Watt (Boden 8 W)" || fehler "heiss: Leistung $p"
[ "$m" -le 3260 ] && ok "heiss: Luefter bleibt am Deckel ($m U/min)" || fehler "heiss: Luefter $m ueber dem Deckel"
pruef "heiss: danach wieder die Leistung des Modus" "$(P "$T/c")" 13000000
pruef "heiss: Kurzzeit-Grenze nie angefasst" "$(cat "$T/c/sys/class/powercap/intel-rapl:0/constraint_1_power_limit_uw")" 28000000

# 3b) gedrosselt, dann setzt "leise" einen neuen Modus (Power, 28 W) und schaltet Klima ab: Beim Ende darf der
#     Dienst nicht die 13 W des alten Modus zurueckschreiben (sonst gilt bis zum naechsten Wechsel die alte Grenze)
mac "$T/r" 88000
echo 3260 > "$T/r/sys/devices/platform/applesmc.768/fan1_input"
KLIMA_WURZEL=$T/r KLIMA_TAKT_MS=50 KLIMA_SCHRITTE=100000 "$T/klima" 2>"$T/r/log" & KP=$!
i=0; while [ "$(P "$T/r")" -ge 13000000 ] && [ $i -lt 400 ]; do sleep 0.05; i=$((i + 1)); done
[ "$(P "$T/r")" -lt 13000000 ] && ok "Wechsel: erst gedrosselt" || fehler "Wechsel: drosselt nicht"
echo 28000000 > "$T/r/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw"; rm -f "$T/r/run/leise/klima"
wait $KP
pruef "Wechsel und Klima aus: die Grenze des neuen Modus bleibt" "$(P "$T/r")" 28000000

# 4) Notfall (95 Grad): voller Luefter trotz Deckel
mac "$T/d" 95000
echo 6200 > "$T/d/sys/devices/platform/applesmc.768/fan1_input"
( sleep 0.3; cp "$T/d/sys/devices/platform/applesmc.768/fan1_min" "$T/d/mitte.min" ) &
lauf "$T/d" 600 >/dev/null; wait
pruef "Notfall: Luefter voll" "$(cat "$T/d/mitte.min")" 6200

# 5) Luefter folgt nicht: Fehler 4 (systemd startet dann mbpfan), Mindestdrehzahl wieder ab Werk
mac "$T/e" 82000
pruef "Luefter folgt nicht: Ende mit 4" "$(lauf "$T/e" 4000)" 4
pruef "Luefter folgt nicht: Mindestdrehzahl wieder ab Werk" "$(S "$T/e" fan1_min)" 1300

# 6) Fuehler verschwindet: Fehler 3
mac "$T/f" 60000
( sleep 0.2; rm -f "$T/f/sys/class/hwmon/hwmon2/temp1_input" "$T/f/sys/class/hwmon/hwmon2/temp2_input" ) &
pruef "Fuehler weg: Ende mit 3" "$(lauf "$T/f" 100000)" 3; wait

# 7) "leise" schaltet Klima ab (Vorgabe-Datei weg): sauberes Ende; ohne Datei startet der Dienst gar nicht erst
mac "$T/g" 60000
( sleep 0.2; rm -f "$T/g/run/leise/klima" ) &
pruef "Vorgabe weg: Ende mit 0" "$(lauf "$T/g" 100000)" 0; wait
pruef "ohne Vorgabe: Ende mit 0" "$(lauf "$T/g" 10)" 0

# 8) Moduswechsel im Lauf: neue Vorgabe (Leise, Deckel 15 % = 2035) wird uebernommen
mac "$T/h" 84000
echo 3260 > "$T/h/sys/devices/platform/applesmc.768/fan1_input"
( sleep 0.6; printf 'modus=leise\nt_steigt=75\nt_voll=88\ndeckel=15\npl1=8\nboden=5\n' > "$T/h/run/leise/klima.neu"; mv "$T/h/run/leise/klima.neu" "$T/h/run/leise/klima"
  sleep 1.2; cp "$T/h/sys/devices/platform/applesmc.768/fan1_min" "$T/h/mitte.min"; cp "$T/h/run/boskoop-klima/stand" "$T/h/mitte.stand" ) &
lauf "$T/h" 6000 >/dev/null; wait
m=$(cat "$T/h/mitte.min")
grep -q "^modus=leise" "$T/h/mitte.stand" && [ "$m" -le 2040 ] && ok "Moduswechsel: Leise uebernommen, Luefter sinkt auf den neuen Deckel ($m U/min)" || fehler "Moduswechsel: $m $(head -1 "$T/h/mitte.stand")"

# 9) Mac ohne applesmc: Ende mit 2; --zeigen aendert nichts
mac "$T/i" 60000; rm -rf "$T/i/sys/devices/platform/applesmc.768"
pruef "kein Luefter: Ende mit 2" "$(lauf "$T/i" 10)" 2
mac "$T/j" 60000
KLIMA_WURZEL=$T/j "$T/klima" --zeigen > "$T/j/zeigen"
grep -q "Luefter 1: 1300 bis 6200" "$T/j/zeigen" && [ "$(S "$T/j" fan1_manual)" = 1 ] && ok "--zeigen liest nur" || fehler "--zeigen: $(cat "$T/j/zeigen")"

# 10) Netzteil reicht nicht (MintBook 12.12.2026): am Netzteil, unter dem Ladelimit, Akku entlaedt
netzmac() {   # netzmac ORDNER PROZENT [laden=0]
  mac "$1" 60000
  printf 'modus=power\nt_steigt=64\nt_voll=90\ndeckel=100\npl1=28\nboden=17\n%s' "${3:-}" > "$1/run/leise/klima"
  echo 28000000 > "$1/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw"
  A=$1/sys/class/power_supply; mkdir -p "$A/ADP1" "$A/BAT0" "$1/etc"
  echo Mains > "$A/ADP1/type"; echo 1 > "$A/ADP1/online"
  echo Battery > "$A/BAT0/type"; echo Discharging > "$A/BAT0/status"; echo 400000 > "$A/BAT0/current_now"; echo "$2" > "$A/BAT0/capacity"
  echo 90 > "$1/etc/akku-limit.conf"
}
netzmac "$T/n" 65
( sleep 1.2; cp "$T/n/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw" "$T/n/mitte.pl1"; cp "$T/n/run/boskoop-klima/stand" "$T/n/mitte.stand" ) &
pruef "Netzteil zu schwach: endet sauber" "$(KLIMA_TEST_WATT=20 lauf "$T/n" 4000)" 0; wait
p=$(cat "$T/n/mitte.pl1")
[ "$p" -lt 20000000 ] && [ "$p" -ge 11200000 ] && grep -q "^netzteil_grenze=[1-9]" "$T/n/mitte.stand" \
  && ok "Netzteil zu schwach: Leistung zurueckgenommen ($((p / 100000)) Zehntel-Watt, Boden 11,2 W)" || fehler "Netzteil zu schwach: Leistung $p"
pruef "Netzteil zu schwach: danach wieder 28 W" "$(P "$T/n")" 28000000
netzmac "$T/m" 90
lauf "$T/m" 3000 >/dev/null & ( sleep 1; cp "$T/m/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw" "$T/m/mitte.pl1" ); wait
pruef "am Ladelimit (90 von 90 %): Leistung bleibt" "$(cat "$T/m/mitte.pl1")" 28000000
netzmac "$T/q" 89
( sleep 1; cp "$T/q/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw" "$T/q/mitte.pl1" ) &
KLIMA_TEST_WATT=20 lauf "$T/q" 3000 >/dev/null; wait
[ "$(cat "$T/q/mitte.pl1")" -lt 20000000 ] && ok "1 % unter dem Limit (89 von 90 %): Leistung zurueckgenommen" || fehler "89 von 90 %: $(cat "$T/q/mitte.pl1")"
netzmac "$T/l" 65 'laden=0
'
lauf "$T/l" 3000 >/dev/null & ( sleep 1; cp "$T/l/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw" "$T/l/mitte.pl1" ); wait
pruef "laden=0 (abgeschaltet): Leistung bleibt" "$(cat "$T/l/mitte.pl1")" 28000000
netzmac "$T/k" 65; echo 0 > "$T/k/sys/class/power_supply/ADP1/online"
lauf "$T/k" 3000 >/dev/null & ( sleep 1; cp "$T/k/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw" "$T/k/mitte.pl1" ); wait
pruef "ohne Netzteil: Leistung bleibt" "$(cat "$T/k/mitte.pl1")" 28000000

[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
