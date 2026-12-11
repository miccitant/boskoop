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
S() { SPARSAM_WURZEL=$R sh "$D/boskoop-sparsam" "$@"; }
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

# messen: nur am Akku; misst jede Stufe und stellt danach den gemerkten Stand wieder her
mac "$T/d"; echo Charging > "$R/sys/class/power_supply/BAT0/status"
pruef "messen am Netzteil: Abbruch" "$(S messen >/dev/null 2>&1; echo $?)" 1
mac "$T/e"; echo waechter=1 > "$R/etc/boskoop/sparsam.conf"
SPARSAM_WURZEL=$R SPARSAM_RUHE=0 SPARSAM_TAKT=1 LANG=de_DE.UTF-8 sh "$D/boskoop-sparsam" messen 1 > "$R/aus" 2>&1
pruef "messen: alle Stufen gemessen" "$(grep -cE '^(ohne|platte|waechter|kartenleser|ungenutzt|funk|alle) +7\.50 W' "$R/var/log/boskoop-sparsam.txt")" 8
pruef "messen: danach wieder der gemerkte Stand" "$(l proc/sys/kernel/nmi_watchdog) $(l sys/class/scsi_host/host1/link_power_management_policy) $(l sys/module/pcie_aspm/parameters/policy)" "0 max_performance default"
grep -q "ACHTUNG" "$R/var/log/boskoop-sparsam.txt" && fehler "Helligkeits-Warnung ohne Grund" || ok "messen: keine Warnung bei gleicher Helligkeit"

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

[ "$FEHLER" = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
