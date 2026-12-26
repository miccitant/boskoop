#!/bin/sh
# Prueft boskoop-sparsam ohne Mac: falsches /sys wie am MacBook Pro 13" 2013 (SSD am AHCI, Kartenleser am USB,
# FaceTime-HD-Kamera ohne Treiber, ASPM umstellbar).   sh programme/sparsam/pruefen.sh
D=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
FEHLER=0
ok() { echo "ok     $1"; }
fehler() { echo "FEHLER $1"; FEHLER=1; }
pruef() { if [ "$2" = "$3" ]; then ok "$1"; else fehler "$1: ist '$2', soll '$3'"; fi; }
mac() {
  R=$1; rm -rf "$R"
  mkdir -p "$R/sys/class/scsi_host/host1" "$R/proc/sys/kernel" "$R/sys/module/pcie_aspm/parameters" "$R/etc/boskoop" "$R/run" "$R/var/log" \
           "$R/sys/class/power_supply/BAT0" "$R/sys/class/powercap/intel-rapl:0" "$R/sys/class/dmi/id" "$R/sys/class/backlight/intel_backlight"
  echo max_performance > "$R/sys/class/scsi_host/host1/link_power_management_policy"
  echo 1 > "$R/proc/sys/kernel/nmi_watchdog"; echo "quiet splash" > "$R/proc/cmdline"
  echo "[default] performance powersave powersupersave " > "$R/sys/module/pcie_aspm/parameters/policy"
  echo MacBookPro11,1 > "$R/sys/class/dmi/id/product_name"; echo 400 > "$R/sys/class/backlight/intel_backlight/actual_brightness"
  usb() { mkdir -p "$R/sys/bus/usb/devices/$1/power"; echo "$2" > "$R/sys/bus/usb/devices/$1/idVendor"; echo "$3" > "$R/sys/bus/usb/devices/$1/product"; echo on > "$R/sys/bus/usb/devices/$1/power/control"; echo 0 > "$R/sys/bus/usb/devices/$1/power/autosuspend_delay_ms"; }
  usb 1-5 05ac "Apple Internal Keyboard / Trackpad"; usb 2-3 05ac "Card Reader"; usb 1-2 046d "USB Receiver"
  pci() { mkdir -p "$R/sys/bus/pci/devices/$1/power"; echo "$2" > "$R/sys/bus/pci/devices/$1/class"; echo on > "$R/sys/bus/pci/devices/$1/power/control"; [ -n "$3" ] && mkdir "$R/sys/bus/pci/devices/$1/driver"; }
  pci 0000:02:00.0 0x048000 ""          # Kamera ohne Treiber
  pci 0000:03:00.0 0x028000 wl          # WLAN mit Treiber
  pci 0000:00:1f.0 0x060100 ""          # Bruecke ohne Treiber: bleibt
  echo Discharging > "$R/sys/class/power_supply/BAT0/status"; echo 7500000 > "$R/sys/class/power_supply/BAT0/power_now"
  echo 1000000 > "$R/sys/class/powercap/intel-rapl:0/energy_uj"
}
S() { SPARSAM_WURZEL=$R LANGUAGE= sh "$D/boskoop-sparsam" "$@"; }   # LANGUAGE ginge sonst vor LANG
l() { cat "$R/$1"; }

mac "$T/a"
pruef "status ohne root-Rechte und ohne Aenderung" "$(LANG=de_DE.UTF-8 S status | grep -c jetzt)" 5
pruef "status aendert nichts" "$(l sys/class/scsi_host/host1/link_power_management_policy)" max_performance
S an >/dev/null
pruef "an: SSD-Verbindung" "$(l sys/class/scsi_host/host1/link_power_management_policy)" med_power_with_dipm
pruef "an: NMI-Waechter" "$(l proc/sys/kernel/nmi_watchdog)" 0
pruef "an: Kartenleser schlaeft" "$(l sys/bus/usb/devices/2-3/power/control) $(l sys/bus/usb/devices/2-3/power/autosuspend_delay_ms)" "auto 2000"
pruef "an: Tastatur und fremde USB-Geraete bleiben" "$(l sys/bus/usb/devices/1-5/power/control) $(l sys/bus/usb/devices/1-2/power/control)" "on on"
pruef "an: Kamera ohne Treiber darf abschalten" "$(l sys/bus/pci/devices/0000:02:00.0/power/control)" auto
pruef "an: Geraete mit Treiber und Bruecken bleiben" "$(l sys/bus/pci/devices/0000:03:00.0/power/control) $(l sys/bus/pci/devices/0000:00:1f.0/power/control)" "on on"
pruef "an: ASPM" "$(l sys/module/pcie_aspm/parameters/policy)" powersave
pruef "an: gemerkt" "$(sort "$R/etc/boskoop/sparsam.conf" | tr '\n' ' ')" "funk=1 kartenleser=1 platte=1 ungenutzt=1 waechter=1 "
S aus funk >/dev/null
pruef "aus funk: zurueck auf den Stand vom Start" "$(l sys/module/pcie_aspm/parameters/policy)" default
pruef "aus funk: die anderen bleiben" "$(l proc/sys/kernel/nmi_watchdog) $(grep -c '=1' "$R/etc/boskoop/sparsam.conf")" "0 4"
S aus >/dev/null
pruef "aus: alles wie vorher" "$(l sys/class/scsi_host/host1/link_power_management_policy) $(l proc/sys/kernel/nmi_watchdog) $(l sys/bus/usb/devices/2-3/power/control) $(l sys/bus/pci/devices/0000:02:00.0/power/control)" "max_performance 1 on on"
pruef "aus: nichts mehr gemerkt" "$(grep -c '=1' "$R/etc/boskoop/sparsam.conf")" 0

# start setzt nur, was gemerkt ist
mac "$T/b"; echo waechter=1 > "$R/etc/boskoop/sparsam.conf"
S start
pruef "start: nur der gemerkte Schalter" "$(l proc/sys/kernel/nmi_watchdog) $(l sys/class/scsi_host/host1/link_power_management_policy)" "0 max_performance"

# Mac ohne Kartenleser, ohne ASPM-Datei, SSD schon sparsam: ehrlich melden, nichts kaputt machen
mac "$T/c"; rm -rf "$R/sys/bus/usb/devices/2-3" "$R/sys/module/pcie_aspm"; echo med_power_with_dipm > "$R/sys/class/scsi_host/host1/link_power_management_policy"
aus=$(LANG=de_DE.UTF-8 S an)
echo "$aus" | grep -q "kartenleser: gibt es auf diesem Mac nicht" && echo "$aus" | grep -q "funk: gibt es auf diesem Mac nicht" && echo "$aus" | grep -q "platte: an" && ok "fehlende Schalter werden genannt" || fehler "Meldung bei fehlenden Schaltern: $aus"
S aus >/dev/null
pruef "SSD, die schon sparsam war, bleibt es" "$(l sys/class/scsi_host/host1/link_power_management_policy)" med_power_with_dipm
pruef "unbekannter Schalter" "$(S an quatsch >/dev/null 2>&1; echo $?)" 1
vorher=$(cat "$R/etc/boskoop/sparsam.conf" 2>/dev/null)
pruef "zwei Schalternamen in einem Wort sind kein Schalter" "$(S an "platte waechter" >/dev/null 2>&1; echo $?)$(S aus "waechter kartenleser ungenutzt" >/dev/null 2>&1; echo $?)" 11
pruef "und hinterlassen nichts in der Einstellungsdatei" "$(cat "$R/etc/boskoop/sparsam.conf" 2>/dev/null)" "$vorher"

# messen: nur am Akku; misst jede Stufe und stellt danach den gemerkten Stand wieder her
mac "$T/d"; echo Charging > "$R/sys/class/power_supply/BAT0/status"
pruef "messen am Netzteil: Abbruch" "$(S messen >/dev/null 2>&1; echo $?)" 1
mac "$T/e"; echo waechter=1 > "$R/etc/boskoop/sparsam.conf"
SPARSAM_WURZEL=$R SPARSAM_RUHE=0 SPARSAM_TAKT=1 LANG=de_DE.UTF-8 sh "$D/boskoop-sparsam" messen 1 > "$R/aus" 2>&1
pruef "messen: alle Stufen gemessen, dazwischen jedes Mal ohne" "$(grep -cE '^(ohne|platte|waechter|kartenleser|ungenutzt|funk|alle) +7\.50 W' "$R/var/log/boskoop-sparsam.txt") $(grep -cE '^ohne +7\.50 W' "$R/var/log/boskoop-sparsam.txt")" "13 7"
pruef "messen: Vergleich ohne Unterschied" "$(grep -cE '^(platte|waechter|kartenleser|ungenutzt|funk|alle) +\+0\.00 W +\+0\.00 W$' "$R/var/log/boskoop-sparsam.txt")" 6
pruef "messen: danach wieder der gemerkte Stand" "$(l proc/sys/kernel/nmi_watchdog) $(l sys/class/scsi_host/host1/link_power_management_policy) $(l sys/module/pcie_aspm/parameters/policy)" "0 max_performance default"
grep -q "ACHTUNG" "$R/var/log/boskoop-sparsam.txt" && fehler "Helligkeits-Warnung ohne Grund" || ok "messen: keine Warnung bei gleicher Helligkeit"

# Abbrechen aus den Systemeinstellungen: die schliessen die Eingabe (Signal duerfen sie dem root-Skript keins
# schicken). Die Messung muss dann bald enden und den gemerkten Stand wiederherstellen.
mac "$T/e2"; echo waechter=1 > "$R/etc/boskoop/sparsam.conf"; mkfifo "$T/ein"
( SPARSAM_WURZEL=$R SPARSAM_RUHE=0 SPARSAM_TAKT=1 LANG=de_DE.UTF-8 sh "$D/boskoop-sparsam" messen 30 < "$T/ein" \
    > "$R/aus" 2>&1; echo $? > "$T/rc" ) &
exec 9> "$T/ein"; echo abbrechen-per-eingabe >&9; sleep 2; exec 9>&-
i=0; while [ ! -s "$T/rc" ] && [ $i -lt 100 ]; do i=$((i + 1)); sleep 0.1; done
pruef "messen: Abbrechen per Eingabe beendet die Messung" "$([ -s "$T/rc" ] && cat "$T/rc")" 1
pruef "messen: nach dem Abbrechen wieder der gemerkte Stand" "$(l proc/sys/kernel/nmi_watchdog) $(l sys/class/scsi_host/host1/link_power_management_policy)" "0 max_performance"
wait

# Helligkeit aendert sich mitten in der Messung: Warnung
mac "$T/f"
( sleep 3; echo 100 > "$R/sys/class/backlight/intel_backlight/actual_brightness" ) &
SPARSAM_WURZEL=$R SPARSAM_RUHE=0 SPARSAM_TAKT=1 LANG=de_DE.UTF-8 sh "$D/boskoop-sparsam" messen 1 > "$R/aus" 2>&1; wait
grep -q "ACHTUNG" "$R/var/log/boskoop-sparsam.txt" && ok "messen: Warnung, wenn die Helligkeit wechselt" || fehler "keine Warnung bei Helligkeitswechsel"
# so zeigt der echte Kernel die ASPM-Stufe: die eingeklammerte gilt
mac "$T/g"; echo "default performance [powersave] powersupersave " > "$R/sys/module/pcie_aspm/parameters/policy"
pruef "ASPM-Anzeige des Kernels wird verstanden" "$(LANG=de_DE.UTF-8 S status | sed -n 's/^funk .*jetzt: *//p')" powersave
# Akku ohne power_now (Strom mal Spannung), englische Ausgabe
mac "$T/h"; rm "$R/sys/class/power_supply/BAT0/power_now"; echo -650000 > "$R/sys/class/power_supply/BAT0/current_now"; echo 11400000 > "$R/sys/class/power_supply/BAT0/voltage_now"
pruef "Akku-Leistung aus Strom und Spannung, englisch" "$(LANG=en_US.UTF-8 S status | tail -1)" "Battery: Discharging, 7.41 W"
# Akku meldet nichts (leeres power_now): kein Rechenfehler, status laeuft durch
mac "$T/h2"; : > "$R/sys/class/power_supply/BAT0/power_now"
pruef "leeres power_now: 0 W statt Abbruch" "$(LANG=en_US.UTF-8 S status 2>&1 | tail -1)" "Battery: Discharging, 0.00 W"
# Schalter laesst sich nicht umstellen: "an" endet mit Fehler (die Systemeinstellungen zeigen ihn sonst als an)
mac "$T/h3"; chmod 444 "$R/sys/module/pcie_aspm/parameters/policy"
S an funk >/dev/null 2>&1; pruef "nicht umstellbar: an endet mit Code 1" "$?" 1
S an funk-gibts-nicht >/dev/null 2>&1; pruef "unbekannter Schalter: Code 1" "$?" 1

# Ein Mac, an dem ASPM wirklich 0,5 W spart und der Verbrauch dabei langsam wandert: der Vergleich mit den
# Nachbarstufen findet den Unterschied trotzdem
mac "$T/i"
( v=7500000; while [ -d "$R" ]; do
    v=$((v - 4000)); if grep -q '^powersave' "$R/sys/module/pcie_aspm/parameters/policy" 2>/dev/null; then echo $((v - 500000)); else echo $v; fi > "$R/sys/class/power_supply/BAT0/power_now.neu" 2>/dev/null
    mv "$R/sys/class/power_supply/BAT0/power_now.neu" "$R/sys/class/power_supply/BAT0/power_now" 2>/dev/null; sleep 0.1; done ) &
WANDER=$!
SPARSAM_WURZEL=$R SPARSAM_RUHE=1 SPARSAM_TAKT=1 SPARSAM_SEK=2 LANG=de_DE.UTF-8 sh "$D/boskoop-sparsam" messen funk 3 > "$R/aus" 2>&1
pruef "messen funk: drei Runden" "$(grep -c '^Runde ' "$R/var/log/boskoop-sparsam.txt")" 3
grep -qE '^Akku: in allen 3 Runden weniger, im Mittel -0\.(4[5-9]|5[0-5]) W' "$R/var/log/boskoop-sparsam.txt" && ok "messen funk: Unterschied trotz Wandern gefunden" || fehler "messen funk: $(grep -E '^(Runde|Akku:|Prozessor:)' "$R/var/log/boskoop-sparsam.txt" | tr '\n' '|')"
SPARSAM_WURZEL=$R SPARSAM_RUHE=1 SPARSAM_TAKT=1 LANG=de_DE.UTF-8 sh "$D/boskoop-sparsam" messen 2 > "$R/aus" 2>&1
grep -qE '^funk +-0\.(4[5-9]|5[0-5]) W .*spart mehr als die Schwankung' "$R/var/log/boskoop-sparsam.txt" && ok "Ueberblick: funk faellt auf" || fehler "Ueberblick: $(grep -E '^(funk|waechter|Schwankung)' "$R/var/log/boskoop-sparsam.txt" | tr '\n' '|')"
pruef "Ueberblick: die anderen fallen nicht auf" "$(grep -cE '^(platte|waechter|kartenleser|ungenutzt) .*spart mehr' "$R/var/log/boskoop-sparsam.txt")" 0
kill $WANDER 2>/dev/null; wait $WANDER 2>/dev/null
# Ein Schalter, der jedes Mal nur 20 mW spart: nicht als echter Unterschied melden
mac "$T/m"
( while [ -d "$R" ]; do
    if grep -q '^powersave' "$R/sys/module/pcie_aspm/parameters/policy" 2>/dev/null; then echo 7480000; else echo 7500000; fi > "$R/sys/class/power_supply/BAT0/power_now.neu" 2>/dev/null
    mv "$R/sys/class/power_supply/BAT0/power_now.neu" "$R/sys/class/power_supply/BAT0/power_now" 2>/dev/null; sleep 0.1; done ) &
WINZIG=$!
SPARSAM_WURZEL=$R SPARSAM_RUHE=1 SPARSAM_TAKT=1 SPARSAM_SEK=2 LANG=de_DE.UTF-8 sh "$D/boskoop-sparsam" messen funk 3 > "$R/aus" 2>&1
kill $WINZIG 2>/dev/null; wait $WINZIG 2>/dev/null
grep -q '^Akku: im Mittel nur -0\.02 W. Das ist zu wenig' "$R/var/log/boskoop-sparsam.txt" && ok "messen funk: 20 mW zaehlen nicht" || fehler "messen funk winzig: $(grep -E '^(Akku:|Prozessor:)' "$R/var/log/boskoop-sparsam.txt" | tr '\n' '|')"
pruef "messen mit Schalter, den es nicht gibt" "$(mac "$T/j"; rm -rf "$R/sys/module/pcie_aspm"; S messen funk >/dev/null 2>&1; echo $?)" 1

# Modell-Tabelle: am MacBook Pro 13" 2013 ist funk von selbst an, anderswo nichts; die eigene Wahl geht vor
mac "$T/k"; mkdir -p "$R/usr/share/boskoop"; cp "$D/sparsam-modelle.conf" "$R/usr/share/boskoop/"
pruef "Modell: vor dem Start noch nichts gesetzt" "$(l sys/module/pcie_aspm/parameters/policy | cut -c1-9)" "[default]"
S start
pruef "Modell: start setzt funk und sonst nichts" "$(l sys/module/pcie_aspm/parameters/policy) $(l proc/sys/kernel/nmi_watchdog) $(l sys/bus/usb/devices/2-3/power/control)" "powersave 1 on"
pruef "Modell: status nennt es" "$(LANG=de_DE.UTF-8 S status | grep -c '^funk  *Modell ')" 1
[ -e "$R/etc/boskoop/sparsam.conf" ] && fehler "Modell: start hat eine Einstellungsdatei angelegt" || ok "Modell: start legt keine Einstellungsdatei an"
SPARSAM_WURZEL=$R SPARSAM_RUHE=0 SPARSAM_TAKT=1 SPARSAM_SEK=1 sh "$D/boskoop-sparsam" messen waechter 1 >/dev/null 2>&1
pruef "Modell: nach einer Messung wieder an" "$(l sys/module/pcie_aspm/parameters/policy)" powersave
S aus funk >/dev/null
pruef "Modell: aus funk stellt zurueck und merkt es" "$(l sys/module/pcie_aspm/parameters/policy) $(cat "$R/etc/boskoop/sparsam.conf")" "default funk=0"
S start
pruef "Modell: abgewaehlt bleibt aus" "$(l sys/module/pcie_aspm/parameters/policy) $(LANG=de_DE.UTF-8 S status | grep -c '^funk  *abgewählt ')" "default 1"
S an funk >/dev/null
pruef "Modell: wieder an" "$(l sys/module/pcie_aspm/parameters/policy) $(LANG=de_DE.UTF-8 S status | grep -c '^funk  *gewollt ')" "powersave 1"
mac "$T/l"; mkdir -p "$R/usr/share/boskoop"; cp "$D/sparsam-modelle.conf" "$R/usr/share/boskoop/"; echo MacBookPro12,1 > "$R/sys/class/dmi/id/product_name"
S start
pruef "anderes Modell: start setzt nichts" "$(l sys/module/pcie_aspm/parameters/policy | cut -c1-9) $(LANG=de_DE.UTF-8 S status | grep -c Modell)" "[default] 0"
mac "$T/n"; mkdir -p "$R/usr/share/boskoop"; cp "$D/sparsam-modelle.conf" "$R/usr/share/boskoop/"; echo MacBookPro9,2 > "$R/sys/class/dmi/id/product_name"
S start
pruef "MacBook Pro 2012: start setzt funk" "$(l sys/module/pcie_aspm/parameters/policy) $(l proc/sys/kernel/nmi_watchdog)" "powersave 1"
pruef "Modell-Tabelle: nur bekannte Schalter" "$(grep -v '^#' "$D/sparsam-modelle.conf" | awk 'NF { for (i = 2; i <= NF; i++) print $i }' | grep -cvxE 'platte|waechter|kartenleser|ungenutzt|funk')" 0

[ "$FEHLER" = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
