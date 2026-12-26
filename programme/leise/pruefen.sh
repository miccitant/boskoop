#!/bin/sh
# Prueft "leise" ohne Mac: baut fuer mehrere Mac-Generationen ein falsches /sys (test-mac.sh) und
# vergleicht, was jeder Modus dort einstellt. Aufruf im Repo-Ordner:  sh programme/leise/pruefen.sh
# Tests "leise" without a Mac: fake /sys trees for several Mac generations, compares what each mode sets.
D=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
FEHLER=0
zeig() {
  R=$1; C=$R/sys/devices/system/cpu; Z=$R/sys/class/powercap/intel-rapl:0
  l() { cat "$1" 2>/dev/null || echo -; }
  if [ -e "$C/intel_pstate/no_turbo" ]; then t="kein-turbo:$(l "$C/intel_pstate/no_turbo")"; else t="boost:$(l "$C/cpufreq/boost")"; fi
  echo "$(l "$R/run/leise/modus") $t pl1=$(l "$Z/constraint_0_power_limit_uw") pl2=$(l "$Z/constraint_1_power_limit_uw") fenster=$(l "$Z/constraint_0_time_window_us") takt=$(l "$C/cpufreq/policy0/scaling_max_freq") epp=$(l "$C/cpufreq/policy0/energy_performance_preference") epb=$(l "$C/cpu0/power/energy_perf_bias") gpu=$(l "$R/sys/class/drm/card1/gt_max_freq_mhz") luefter=$(grep -E '^(low|high|max)_temp' "$R/etc/mbpfan.conf" | sed 's/.*= *//' | tr -s '\t\n ' ' ' | sed 's/ $//')"
}
soll() {   # MAC BEFEHL... -- ERWARTET
  mac=$1; shift; bef=
  while [ "$1" != -- ]; do bef="$bef $1"; shift; done; shift
  LEISE_WURZEL=$T/$mac sh "$D/leise" $bef >/dev/null 2>&1
  ist=$(zeig "$T/$mac")
  if [ "$ist" = "$*" ]; then echo "ok    $mac:$bef"; else echo "FEHLER $mac:$bef"; echo "   soll: $*"; echo "   ist:  $ist"; FEHLER=1; fi
}
for m in haswell skylake core2 nehalem imac; do sh "$D/test-mac.sh" "$T/$m" $m; done

# MacBook Pro 13" 2013 (Haswell, 28 W): Leistungsgrenze, Turbo, Grafik-Takt, Energie-Neigung (EPB)
soll haswell start      -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
soll haswell leise      -- leise kein-turbo:1 pl1=11200000 pl2=14000000 fenster=27983872 takt=3100000 epp=- epb=8 gpu=660 luefter=68 75 88
soll haswell power      -- power kein-turbo:0 pl1=28000000 pl2=35000000 fenster=27983872 takt=3100000 epp=- epb=0 gpu=1100 luefter=55 60 80
soll haswell ausgewogen -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
soll haswell an         -- leise kein-turbo:1 pl1=11200000 pl2=14000000 fenster=27983872 takt=3100000 epp=- epb=8 gpu=660 luefter=68 75 88
soll haswell aus        -- power kein-turbo:0 pl1=28000000 pl2=35000000 fenster=27983872 takt=3100000 epp=- epb=0 gpu=1100 luefter=55 60 80
# feste Watt-Werte aus /etc/leise.conf (wie am Referenzgeraet)
printf 'PL1=8\nPL2=10\nGPU_MAX=600\n' > "$T/haswell/etc/leise.conf"
soll haswell leise      -- leise kein-turbo:1 pl1=8000000 pl2=10000000 fenster=27983872 takt=3100000 epp=- epb=8 gpu=600 luefter=68 75 88
soll haswell ausgewogen -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
# eigener Modus im Akkubetrieb: gilt erst, wenn das Netzteil ab ist
soll haswell akku leise -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
echo 0 > "$T/haswell/sys/class/power_supply/ADP1/online"
soll haswell start      -- leise kein-turbo:1 pl1=8000000 pl2=10000000 fenster=27983872 takt=3100000 epp=- epb=8 gpu=600 luefter=68 75 88
echo 1 > "$T/haswell/sys/class/power_supply/ADP1/online"
soll haswell start      -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
soll haswell akku gleich -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
[ -e "$T/haswell/var/lib/leise/modus-akku" ] && { echo "FEHLER: modus-akku nicht entfernt"; FEHLER=1; }
# ein Spiel (GameMode) hebt auf Power und gibt danach den gewaehlten Modus zurueck
: > "$T/haswell/run/leise/spiel/u1000"
soll haswell start      -- power kein-turbo:0 pl1=28000000 pl2=35000000 fenster=27983872 takt=3100000 epp=- epb=0 gpu=1100 luefter=55 60 80
rm "$T/haswell/run/leise/spiel/u1000"
soll haswell start      -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
# Messung (leise probe): gilt, ohne gemerkt zu werden, wahlweise mit eigener Dauerleistung. Solange sie laeuft,
# stellt "leise start" (Netzteil, Spiel, Aufwachen) nichts um; probe-ende bringt den gewaehlten Modus zurueck.
soll haswell probe leise -- leise kein-turbo:1 pl1=8000000 pl2=10000000 fenster=27983872 takt=3100000 epp=- epb=8 gpu=600 luefter=68 75 88
soll haswell start      -- leise kein-turbo:1 pl1=8000000 pl2=10000000 fenster=27983872 takt=3100000 epp=- epb=8 gpu=600 luefter=68 75 88
soll haswell probe ausgewogen 13 -- ausgewogen kein-turbo:0 pl1=13000000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
soll haswell probe ausgewogen x -- ausgewogen kein-turbo:0 pl1=13000000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
[ "$(cat "$T/haswell/var/lib/leise/modus")" = ausgewogen ] || { echo "FEHLER: probe hat den Modus gemerkt"; FEHLER=1; }
soll haswell probe leise 9 -- leise kein-turbo:1 pl1=9000000 pl2=11250000 fenster=27983872 takt=3100000 epp=- epb=8 gpu=600 luefter=68 75 88
soll haswell probe-ende -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
[ -e "$T/haswell/run/leise/probe" ] && { echo "FEHLER: Probe-Marke steht noch"; FEHLER=1; }
# eine vergessene Marke (aelter als 20 Minuten) haelt nichts auf; ein gewaehlter Modus raeumt sie weg
LEISE_WURZEL=$T/haswell sh "$D/leise" probe power >/dev/null 2>&1; touch -d '30 minutes ago' "$T/haswell/run/leise/probe"
soll haswell start      -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
LEISE_WURZEL=$T/haswell sh "$D/leise" probe power >/dev/null 2>&1
soll haswell ausgewogen -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
[ -e "$T/haswell/run/leise/probe" ] && { echo "FEHLER: Probe-Marke nach Moduswahl noch da"; FEHLER=1; }
# der Ordner fuer die Spiel-Marken wird nur angelegt, nie wieder angefasst (jede Aenderung weckt leise-spiel.path)
vor=$(stat -c %Z "$T/haswell/run/leise/spiel"); sleep 1.1
LEISE_WURZEL=$T/haswell sh "$D/leise" start >/dev/null 2>&1
[ "$(stat -c %Z "$T/haswell/run/leise/spiel")" = "$vor" ] || { echo "FEHLER: Spiel-Ordner wurde angefasst"; FEHLER=1; }
# gemessene Werte je Modell (leise-modelle.conf): gelten statt der Rechnung aus der Nennleistung, /etc/leise.conf geht vor
: > "$T/haswell/etc/leise.conf"; mkdir -p "$T/haswell/usr/share/boskoop"; cp "$D/leise-modelle.conf" "$T/haswell/usr/share/boskoop/"
soll haswell ausgewogen -- ausgewogen kein-turbo:0 pl1=13000000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
soll haswell leise      -- leise kein-turbo:1 pl1=8000000 pl2=10000000 fenster=27983872 takt=3100000 epp=- epb=8 gpu=660 luefter=68 75 88
soll haswell power      -- power kein-turbo:0 pl1=28000000 pl2=35000000 fenster=27983872 takt=3100000 epp=- epb=0 gpu=1100 luefter=55 60 80
printf 'AUSGEWOGEN_PL1=12\n' > "$T/haswell/etc/leise.conf"
soll haswell ausgewogen -- ausgewogen kein-turbo:0 pl1=12000000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
printf 'MacBookPro11,1 PL1=$(touch${IFS}/tmp/lt/boese) AUSGEWOGEN_PL1=9;x # PL1=5\nMacBookPro11,10 PL1=3\n' > "$T/haswell/usr/share/boskoop/leise-modelle.conf"; : > "$T/haswell/etc/leise.conf"
soll haswell ausgewogen -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
[ -e /tmp/lt/boese ] && { echo "FEHLER: Modell-Datei fuehrt Befehle aus"; FEHLER=1; }
rm -rf "$T/haswell/usr/share/boskoop"; printf 'PL1=8\nPL2=10\nGPU_MAX=600\n' > "$T/haswell/etc/leise.conf"
LEISE_WURZEL=$T/haswell sh "$D/leise" ausgewogen >/dev/null 2>&1
# unbekannte Eingaben aendern nichts
soll haswell "; rm -rf /" -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
soll haswell netz turbo -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86

# MacBook Pro 13" 2016 (Skylake, 15 W, HWP): Energie-Vorliebe (EPP) statt EPB
soll skylake start      -- ausgewogen kein-turbo:0 pl1=9000000 pl2=15000000 fenster=10000000 takt=3100000 epp=balance_performance epb=- gpu=1050 luefter=62 70 86
soll skylake leise      -- leise kein-turbo:1 pl1=6000000 pl2=7500000 fenster=27983872 takt=3100000 epp=balance_power epb=- gpu=630 luefter=68 75 88
soll skylake power      -- power kein-turbo:0 pl1=15000000 pl2=25000000 fenster=27983872 takt=3100000 epp=performance epb=- gpu=1050 luefter=55 60 80

# MacBook 2008 (Core 2 Duo): keine Leistungsgrenze, Leise deckelt den Takt auf eine echte Stufe (70 % -> 1,6 GHz)
soll core2 start        -- ausgewogen boost:- pl1=- pl2=- fenster=- takt=2400000 epp=- epb=- gpu=- luefter=62 70 86
soll core2 leise        -- leise boost:- pl1=- pl2=- fenster=- takt=1600000 epp=- epb=- gpu=- luefter=68 75 88
soll core2 power        -- power boost:- pl1=- pl2=- fenster=- takt=2400000 epp=- epb=- gpu=- luefter=55 60 80

# MacBook Pro 15" 2010 (erste Core i): Turbo nur in Power, Leise zusaetzlich mit gedeckeltem Takt
soll nehalem start      -- ausgewogen boost:0 pl1=- pl2=- fenster=- takt=2667000 epp=- epb=- gpu=- luefter=62 70 86
soll nehalem leise      -- leise boost:0 pl1=- pl2=- fenster=- takt=1866000 epp=- epb=- gpu=- luefter=68 75 88
soll nehalem power      -- power boost:1 pl1=- pl2=- fenster=- takt=2667000 epp=- epb=- gpu=- luefter=55 60 80

# iMac 27" 2011 (65 W, Prozessor-Grenze 85 Grad): Luefterkurve 15 Grad tiefer, kein Akku
soll imac start         -- ausgewogen kein-turbo:0 pl1=39000000 pl2=65000000 fenster=10000000 takt=3400000 epp=- epb=6 gpu=- luefter=47 55 71
soll imac leise         -- leise kein-turbo:1 pl1=26000000 pl2=32500000 fenster=1000000 takt=3400000 epp=- epb=8 gpu=- luefter=53 60 73
soll imac power         -- power kein-turbo:0 pl1=65000000 pl2=81250000 fenster=1000000 takt=3400000 epp=- epb=0 gpu=- luefter=40 45 65

# boskoop-klima: nur mit KLIMA=1 und Apple-Luefter schreibt "leise" die Vorgaben fuer den Dienst (/run/leise/klima)
# Grenze ab Werk offen (100 W / 125 W bei einem 28-W-Prozessor, so gemessen am MacBookPro11,1 nach einem Neustart):
# Power nimmt die Nennleistung, nicht den offenen Wert. POWER_PL1=0 laesst es wie ab Werk, POWER_PL1=20 setzt fest.
sh "$D/test-mac.sh" "$T/offen" haswell
echo 100000000 > "$T/offen/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw"
echo 125000000 > "$T/offen/sys/class/powercap/intel-rapl:0/constraint_1_power_limit_uw"
soll offen power      -- power kein-turbo:0 pl1=28000000 pl2=35000000 fenster=27983872 takt=3100000 epp=- epb=0 gpu=1100 luefter=55 60 80
soll offen ausgewogen -- ausgewogen kein-turbo:0 pl1=16800000 pl2=28000000 fenster=10000000 takt=3100000 epp=- epb=6 gpu=1100 luefter=62 70 86
echo POWER_PL1=0 > "$T/offen/etc/leise.conf"
soll offen power      -- power kein-turbo:0 pl1=100000000 pl2=125000000 fenster=27983872 takt=3100000 epp=- epb=0 gpu=1100 luefter=55 60 80
echo POWER_PL1=20 > "$T/offen/etc/leise.conf"
soll offen power      -- power kein-turbo:0 pl1=20000000 pl2=25000000 fenster=27983872 takt=3100000 epp=- epb=0 gpu=1100 luefter=55 60 80

klima_soll() {   # MAC MODUS -- ERWARTET (eine Zeile)
  LEISE_WURZEL=$T/$1 sh "$D/leise" "$2" >/dev/null 2>&1
  ist=$(cat "$T/$1/run/leise/klima" 2>/dev/null | tr '\n' ' ' | sed 's/ $//'); [ -n "$ist" ] || ist=-
  shift 3
  if [ "$ist" = "$*" ]; then echo "ok    klima: $*"; else echo "FEHLER klima"; echo "   soll: $*"; echo "   ist:  $ist"; FEHLER=1; fi
}
sh "$D/test-mac.sh" "$T/klima" haswell
mkdir -p "$T/klima/sys/devices/platform/applesmc.768"; echo 1300 > "$T/klima/sys/devices/platform/applesmc.768/fan1_min"
klima_soll klima ausgewogen -- -
echo KLIMA=1 > "$T/klima/etc/leise.conf"
klima_soll klima ausgewogen -- modus=ausgewogen t_steigt=70 t_voll=86 deckel=40 laden=1 pl1=16.8 boden=10.4
klima_soll klima leise      -- modus=leise t_steigt=75 t_voll=88 deckel=15 laden=1 pl1=11.2 boden=6.9
klima_soll klima power      -- modus=power t_steigt=64 t_voll=90 deckel=100 laden=1 pl1=28.0 boden=17.4
printf 'KLIMA=1\nAUSGEWOGEN_DECKEL=30\nAUSGEWOGEN_PL1=13\n' > "$T/klima/etc/leise.conf"
klima_soll klima ausgewogen -- modus=ausgewogen t_steigt=70 t_voll=86 deckel=30 laden=1 pl1=13.0 boden=8.1
# aus der Modell-Tabelle (nur NAME=ZAHL), eigene Datei geht vor
rm -f "$T/klima/etc/leise.conf"; mkdir -p "$T/klima/usr/share/boskoop"
echo "MacBookPro11,1 PL1=8 AUSGEWOGEN_PL1=13 KLIMA=1" > "$T/klima/usr/share/boskoop/leise-modelle.conf"
klima_soll klima leise      -- modus=leise t_steigt=75 t_voll=88 deckel=15 laden=1 pl1=8.0 boden=5.0
# boskoop-klima drosselt gerade (schreibt laufend seinen kleineren Wert in die Grenze): Beim Wechsel auf Power muss
# die Vorgabe trotzdem den Wert von Power nennen, nicht die Drosselung (sonst bliebe Power gedrosselt)
KZ=$T/klima/sys/class/powercap/intel-rapl:0/constraint_0_power_limit_uw
( while :; do echo 5000000 > "$KZ"; sleep 0.002; done ) & DROSSEL=$!
klima_soll klima power      -- modus=power t_steigt=64 t_voll=90 deckel=100 laden=1 pl1=28.0 boden=17.4
kill $DROSSEL; wait $DROSSEL 2>/dev/null
echo KLIMA=0 > "$T/klima/etc/leise.conf"
klima_soll klima leise      -- -
# "leise klima an|aus" merkt die Wahl in /etc/leise.conf und geht vor die Modell-Tabelle
LEISE_WURZEL=$T/klima sh "$D/leise" klima an >/dev/null 2>&1
klima_soll klima leise      -- modus=leise t_steigt=75 t_voll=88 deckel=15 laden=1 pl1=8.0 boden=5.0
LEISE_WURZEL=$T/klima sh "$D/leise" klima aus >/dev/null 2>&1
[ "$(cat "$T/klima/etc/leise.conf")" = KLIMA=0 ] && [ ! -e "$T/klima/run/leise/klima" ] && echo "ok    klima aus: gemerkt, Vorgabe entfernt" || { echo "FEHLER klima aus"; FEHLER=1; }
# Mac ohne Apple-Luefter (kein applesmc): nie
sh "$D/test-mac.sh" "$T/klima2" haswell; echo KLIMA=1 > "$T/klima2/etc/leise.conf"
klima_soll klima2 ausgewogen -- -
# Prozessor mit 85 Grad Grenze: Kurve 15 Grad tiefer, ohne Leistungsgrenze keine Watt
sh "$D/test-mac.sh" "$T/klima3" core2; echo KLIMA=1 > "$T/klima3/etc/leise.conf"; echo 85000 > "$T/klima3/sys/class/hwmon/hwmon1/temp1_crit"
mkdir -p "$T/klima3/sys/devices/platform/applesmc.768"; echo 1800 > "$T/klima3/sys/devices/platform/applesmc.768/fan1_min"
klima_soll klima3 ausgewogen -- modus=ausgewogen t_steigt=55 t_voll=71 deckel=40 laden=1

# Display im Akkubetrieb leicht abdunkeln: beim Abziehen 25 % dunkler, beim Anstecken wie vorher
LI=$T/licht; sh "$D/test-mac.sh" "$LI" haswell
for b in intel_backlight:raw:1000 acpi_video0:firmware:100; do
  n=${b%%:*}; r=${b#*:}; mkdir -p "$LI/sys/class/backlight/$n"
  echo "${r%%:*}" > "$LI/sys/class/backlight/$n/type"; echo "${r##*:}" > "$LI/sys/class/backlight/$n/max_brightness"; echo "${r##*:}" > "$LI/sys/class/backlight/$n/brightness"
done
HB=$LI/sys/class/backlight/acpi_video0/brightness
lz() { LEISE_WURZEL=$LI LANG=de_DE.UTF-8 sh "$D/leise" "$@" 2>&1; }
netzteil() { echo "$1" > "$LI/sys/class/power_supply/ADP1/online"; lz start >/dev/null; }
hell() { if [ "$(cat "$HB")" = "$2" ]; then echo "ok    licht: $1"; else echo "FEHLER licht: $1 (soll $2, ist $(cat "$HB"))"; FEHLER=1; fi; }
netzteil 1;                hell "erster Start am Netzteil: nichts aendert sich" 100
netzteil 0;                hell "Netzteil ab: 25 % dunkler" 75
[ "$(cat "$LI/sys/class/backlight/intel_backlight/brightness")" = 1000 ] || { echo "FEHLER licht: falsches Geraet angefasst"; FEHLER=1; }
lz status | grep -q "Display im Akkubetrieb: 25 % dunkler (gerade abgedunkelt)" || { echo "FEHLER licht: status nennt das Abdunkeln nicht"; FEHLER=1; }
netzteil 0;                hell "noch ein Start am Akku (Spiel, Aufwachen): nicht noch dunkler" 75
netzteil 1;                hell "Netzteil an: wieder wie vorher" 100
netzteil 0; echo 40 > "$HB"
netzteil 1;                hell "selbst nachgestellt: bleibt beim Anstecken, wie es ist" 40
echo 10 > "$HB"; netzteil 0; hell "schon dunkel: wird nicht noch dunkler (und nicht heller)" 10
netzteil 1; echo 18 > "$HB"; netzteil 0; hell "nie unter 15 % der vollen Helligkeit" 15
netzteil 1;                hell "und zurueck" 18
echo 80 > "$HB"; netzteil 0; hell "80 wird 60" 60
lz abdunkeln aus >/dev/null; hell "abdunkeln aus im Akkubetrieb: sofort wieder wie vorher" 80
grep -qx 'AKKU_DUNKLER=0' "$LI/etc/leise.conf" || { echo "FEHLER licht: aus nicht gemerkt"; FEHLER=1; }
netzteil 1; netzteil 0;    hell "abgeschaltet: Netzteil ab aendert nichts" 80
lz abdunkeln an >/dev/null;  hell "abdunkeln an im Akkubetrieb: gilt sofort" 60
netzteil 1;                hell "und beim Anstecken zurueck" 80
rm -rf "$LI/run/leise"; echo 0 > "$LI/sys/class/power_supply/ADP1/online"; lz start >/dev/null
                           hell "Einschalten im Akkubetrieb: Helligkeit bleibt" 80
# Aufwachen und Netzteil-Wechsel zugleich (zwei "leise start" gleichzeitig): nur einmal abdunkeln, beim Anstecken
# wieder die alte Helligkeit. Ein gebremstes "cat" stellt die ungluecklichste Reihenfolge nach: beide lesen die alte
# Stromquelle, der zweite liest die Helligkeit erst, nachdem der erste schon abgedunkelt hat.
mkdir -p "$LI/langsam"
cat > "$LI/langsam/cat" <<X
#!/bin/sh
case "\$1" in
  */quelle) sleep 0.2;;
  */brightness) mkdir "$LI/langsam/erster" 2>/dev/null || sleep 0.3;;
esac
exec $(command -v cat) "\$@"
X
chmod +x "$LI/langsam/cat"
d=0; for i in 1 2 3; do
  echo 1 > "$LI/sys/class/power_supply/ADP1/online"; lz start >/dev/null; echo 100 > "$HB"
  echo 0 > "$LI/sys/class/power_supply/ADP1/online"; rmdir "$LI/langsam/erster" 2>/dev/null
  PATH="$LI/langsam:$PATH" lz start >/dev/null & PATH="$LI/langsam:$PATH" lz start >/dev/null & wait
  [ "$(cat "$HB")" = 75 ] || d=$((d + 1))
done
[ $d = 0 ] && echo "ok    licht: zwei Starts zugleich dunkeln nur einmal ab" || { echo "FEHLER licht: zwei Starts zugleich: $d von 3 doppelt abgedunkelt"; FEHLER=1; }
netzteil 1;                hell "zwei Starts zugleich: beim Anstecken wieder wie vorher" 100
echo 80 > "$HB"
# Schreibtisch-Mac (kein Netzteil-Geraet, kein Akku): nie
mkdir -p "$T/imac/sys/class/backlight/acpi_video0"; echo firmware > "$T/imac/sys/class/backlight/acpi_video0/type"
echo 100 > "$T/imac/sys/class/backlight/acpi_video0/max_brightness"; echo 100 > "$T/imac/sys/class/backlight/acpi_video0/brightness"
LEISE_WURZEL=$T/imac sh "$D/leise" start >/dev/null 2>&1; LEISE_WURZEL=$T/imac sh "$D/leise" start >/dev/null 2>&1
[ "$(cat "$T/imac/sys/class/backlight/acpi_video0/brightness")" = 100 ] && echo "ok    licht: iMac bleibt hell" || { echo "FEHLER licht: iMac abgedunkelt"; FEHLER=1; }
LEISE_WURZEL=$T/imac LANG=de_DE.UTF-8 sh "$D/leise" status | grep -q "Display im Akkubetrieb" && { echo "FEHLER licht: iMac-Status nennt den Akkubetrieb"; FEHLER=1; }

# "leise-messen klima": schaltet boskoop-klima nur fuer die Messung ein und danach wieder aus
M=$T/messen; sh "$D/test-mac.sh" "$M" haswell
mkdir -p "$M/sys/devices/platform/applesmc.768" "$M/run/boskoop-klima" "$M/bin"
echo 1300 > "$M/sys/devices/platform/applesmc.768/fan1_min"; echo 2040 > "$M/sys/devices/platform/applesmc.768/fan1_input"
printf 'modus=leise\nluefter_soll=1990\ndeckel=2040\nleistung=11.2\nnotfall=0\n' > "$M/run/boskoop-klima/stand"
printf '#!/bin/sh\n[ "$1" = is-active ] && echo active\nexit 0\n' > "$M/bin/systemctl"
printf '#!/bin/sh\nexit 0\n' > "$M/bin/journalctl"
printf '#!/bin/sh\nLEISE_WURZEL=%s sh %s/leise "$@"; r=$?\n[ "$1" = probe ] && { [ -e %s/run/leise/klima ] && echo an || echo aus; } >> %s/spur\nexit $r\n' "$M" "$D" "$M" "$M" > "$M/bin/leise"
chmod +x "$M/bin/"*
PATH="$M/bin:$PATH" MESSEN_WURZEL=$M LEISE="$M/bin/leise" RUHE=0 SPITZE=1 AUSGABE="$M/aus.txt" sh "$D/leise-messen" klima 5 leise >/dev/null 2>&1
pruef() { if eval "$2"; then echo "ok    messen: $1"; else echo "FEHLER messen: $1"; FEHLER=1; fi; }
pruef "Kopf nennt den Regler" 'grep -q "Regler: boskoop-klima" "$M/aus.txt"'
pruef "waehrend der Messung ist klima an" '[ "$(sort -u "$M/spur" 2>/dev/null)" = an ]'
pruef "Lastspitzen stehen im Ergebnis" 'grep -q "^leise  *Spitzen 2 x 1 s: Luefter vorher 2040, hoechstens 2040 U/min (+0)" "$M/aus.txt"'
pruef "Zeile zeigt Grenze und Luefter" 'grep -q "klima: kleinste Grenze 11.2 W, Luefter mind. 1990 von hoechstens 2040 U/min" "$M/aus.txt"'
pruef "danach ist klima wieder aus" '[ ! -e "$M/run/leise/klima-probe" ] && [ ! -e "$M/run/leise/klima" ]'
: > "$M/spur"
PATH="$M/bin:$PATH" MESSEN_WURZEL=$M LEISE="$M/bin/leise" RUHE=0 SPITZE=1 AUSGABE="$M/aus2.txt" sh "$D/leise-messen" 5 leise >/dev/null 2>&1
pruef "ohne \"klima\" bleibt alles beim Alten" '[ "$(sort -u "$M/spur")" = aus ] && ! grep -q "klima: kleinste" "$M/aus2.txt"'

# Abbrechen aus den Systemeinstellungen: die schliessen die Eingabe (Signal duerfen sie dem root-Skript keins
# schicken). Die Messung muss dann bald enden und klima wieder ausschalten.
: > "$M/spur"; mkfifo "$M/ein"
( PATH="$M/bin:$PATH" MESSEN_WURZEL=$M LEISE="$M/bin/leise" RUHE=0 SPITZE=1 AUSGABE="$M/aus3.txt" \
    sh "$D/leise-messen" klima 60 leise < "$M/ein" >/dev/null 2>&1; echo $? > "$M/rc" ) &
exec 9> "$M/ein"; echo abbrechen-per-eingabe >&9; sleep 2; exec 9>&-
i=0; while [ ! -s "$M/rc" ] && [ $i -lt 100 ]; do i=$((i + 1)); sleep 0.1; done
pruef "Abbrechen per Eingabe beendet die Messung (nach $i Zehntelsekunden)" '[ -s "$M/rc" ] && [ "$(cat "$M/rc")" != 0 ]'
pruef "nach dem Abbrechen ist klima wieder aus" '[ ! -e "$M/run/leise/klima-probe" ] && [ ! -e "$M/run/leise/klima" ]'
wait

# Obergrenzen der Messung (sie laeuft ohne Passwort fuer jedes angemeldete Konto) und die Sperrdatei
mess() { PATH="$M/bin:$PATH" MESSEN_WURZEL=$M LEISE="$M/bin/leise" RUHE=0 SPITZE=0 AUSGABE="$M/aus4.txt" sh "$D/leise-messen" "$@" >/dev/null 2>&1; }
: > "$M/spur"
pruef "Dauer ueber 600 s wird abgewiesen" '! mess 601 leise && ! mess 99999999999999999999 leise'
pruef "Dauer unter 5 s wird abgewiesen" '! mess 4 leise'
pruef "unbekannter Modus wird abgewiesen" '! mess 5 leise irgendwas && ! mess 5 "leise:13 power"'
pruef "Watt muss eine Zahl bis 999 sein" '! mess 5 leise:1000 && ! mess 5 "power:1 2" && ! mess 5 leise:'
pruef "mehr als 6 Modi werden abgewiesen" '! mess 5 leise leise leise leise leise leise leise'
pruef "nichts davon hat den Modus angefasst" '[ ! -s "$M/spur" ]'
pruef "erlaubte Angaben laufen weiter" 'mess 5 leise:9 && grep -q "^leise:9 " "$M/aus4.txt"'
pruef "Sperrdatei darf nur der Besitzer oeffnen" '[ "$(stat -c %a "$M/run/leise/.sperre")" = 600 ]'
chmod 644 "$M/run/leise/.sperre"; LEISE_WURZEL=$M sh "$D/leise" start >/dev/null 2>&1
pruef "eine alte, fuer alle lesbare Sperrdatei wird enger gesetzt" '[ "$(stat -c %a "$M/run/leise/.sperre")" = 600 ]'

[ "$FEHLER" = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
