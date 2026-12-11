#!/bin/sh
# Baut ein falsches /sys fuer einen Mac-Typ: fake.sh ZIEL TYP
# TYPEN: haswell (MBP11,1: RAPL, intel_cpufreq, i915) · skylake (HWP) · core2 (acpi-cpufreq) · nehalem (acpi-cpufreq + boost) · imac (kein Akku, RAPL)
R=$1; T=$2
rm -rf "$R"; mkdir -p "$R/etc" "$R/var/lib" "$R/run" "$R/proc/sys/vm" "$R/sys/devices/system/cpu/cpufreq" "$R/sys/class/power_supply" "$R/sys/class/hwmon/hwmon1" "$R/sys/class/dmi/id" "$R/sys/class/powercap" "$R/sys/class/drm"
C=$R/sys/devices/system/cpu
printf '[general]\nlow_temp = 55\t\t\t\nhigh_temp = 60\nmax_temp = 80\npolling_interval = 1\n' > "$R/etc/mbpfan.conf"
echo coretemp > "$R/sys/class/hwmon/hwmon1/name"; echo 100000 > "$R/sys/class/hwmon/hwmon1/temp1_crit"; echo 60000 > "$R/sys/class/hwmon/hwmon1/temp1_input"
printf 'model name\t: Test CPU\nprocessor\t: 0\nprocessor\t: 1\n' > "$R/proc/cpuinfo"; echo "MemTotal: 3910000 kB" > "$R/proc/meminfo"
akku() { mkdir -p "$R/sys/class/power_supply/ADP1" "$R/sys/class/power_supply/BAT0"; echo Mains > "$R/sys/class/power_supply/ADP1/type"; echo ${1:-1} > "$R/sys/class/power_supply/ADP1/online"; echo Battery > "$R/sys/class/power_supply/BAT0/type"; }
rapl() { # tdp pl2 tau
  Z=$R/sys/class/powercap/intel-rapl:0; mkdir -p "$Z" "$R/sys/class/powercap/intel-rapl:0:0"
  echo package-0 > $Z/name; echo long_term > $Z/constraint_0_name; echo short_term > $Z/constraint_1_name
  echo $1 > $Z/constraint_0_power_limit_uw; echo $1 > $Z/constraint_0_max_power_uw; echo $2 > $Z/constraint_1_power_limit_uw
  echo 0 > $Z/constraint_1_max_power_uw; echo $3 > $Z/constraint_0_time_window_us; echo 1 > $Z/enabled
}
pol() { # treiber max min freqs
  for n in 0 1; do P=$C/cpufreq/policy$n; mkdir -p $P $C/cpu$n/power; echo $1 > $P/scaling_driver; echo schedutil > $P/scaling_governor
    echo $2 > $P/cpuinfo_max_freq; echo $2 > $P/scaling_max_freq; echo $3 > $P/cpuinfo_min_freq; [ -n "$4" ] && echo "$4" > $P/scaling_available_frequencies; done; }
i915() { D=$R/sys/class/drm/card1; mkdir -p $D/device; echo $1 > $D/gt_max_freq_mhz; echo $1 > $D/gt_boost_freq_mhz; echo $1 > $D/gt_RP0_freq_mhz; echo 200 > $D/gt_min_freq_mhz; echo 0x8086 > $D/device/vendor; echo 0x0a2e > $D/device/device; }
case "$T" in
  haswell) echo MacBookPro11,1 > "$R/sys/class/dmi/id/product_name"; akku 1; rapl 28000000 35000000 27983872; pol intel_cpufreq 3100000 800000
    mkdir -p $C/intel_pstate; echo 0 > $C/intel_pstate/no_turbo; echo 100 > $C/intel_pstate/max_perf_pct; echo passive > $C/intel_pstate/status
    for n in 0 1; do echo 6 > $C/cpu$n/power/energy_perf_bias; done; i915 1100;;
  skylake) echo MacBookPro13,1 > "$R/sys/class/dmi/id/product_name"; akku 1; rapl 15000000 25000000 27983872; pol intel_pstate 3100000 400000
    mkdir -p $C/intel_pstate; echo 0 > $C/intel_pstate/no_turbo; echo 100 > $C/intel_pstate/max_perf_pct; echo active > $C/intel_pstate/status
    for n in 0 1; do echo balance_performance > $C/cpufreq/policy$n/energy_performance_preference; done; i915 1050;;
  core2) echo MacBook4,1 > "$R/sys/class/dmi/id/product_name"; akku 1; pol acpi-cpufreq 2400000 800000 "2400000 2000000 1600000 1200000 800000"
    echo 105000 > "$R/sys/class/hwmon/hwmon1/temp1_crit";;
  nehalem) echo MacBookPro6,2 > "$R/sys/class/dmi/id/product_name"; akku 1; pol acpi-cpufreq 2667000 1199000 "2667000 2666000 2533000 2399000 2266000 2133000 1999000 1866000 1733000 1599000 1466000 1333000 1199000"
    echo 1 > $C/cpufreq/boost;;
  imac) echo iMac12,2 > "$R/sys/class/dmi/id/product_name"; rapl 65000000 81250000 1000000; pol intel_cpufreq 3400000 1600000
    mkdir -p $C/intel_pstate; echo 0 > $C/intel_pstate/no_turbo; echo 100 > $C/intel_pstate/max_perf_pct; echo 85000 > "$R/sys/class/hwmon/hwmon1/temp1_crit"
    for n in 0 1; do echo 6 > $C/cpu$n/power/energy_perf_bias; done;;
esac
