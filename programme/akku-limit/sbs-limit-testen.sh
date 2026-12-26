#!/bin/sh
# Testpaket vor dem boskoop-Update: Ladelimit fuer MacBooks 2006-2008 (Smart Battery) aus dem Entwicklungszweig
# einspielen, ohne Neustart einschalten und auf 80 % stellen. Bericht in ~/sbs-limit.txt.
#   sudo sh sbs-limit-testen.sh [STAND]
STAND=${1:-claude/project-thread-s2qdxh}
Q=https://raw.githubusercontent.com/miccitant/boskoop/$STAND/programme
NUTZER=${SUDO_USER:-root}
HEIM=$(getent passwd "$NUTZER" | cut -d: -f6)
BERICHT=${HEIM:-/root}/sbs-limit.txt
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
exec > "$BERICHT" 2>&1
chown "$NUTZER" "$BERICHT" 2>/dev/null
echo "sbs-limit-testen $(date '+%F %T') $(cat /sys/class/dmi/id/product_name) $(uname -r)"
[ -d /sys/module/sbshc ] || { echo "Kein Smart-Battery-Bus: nicht noetig."; exit 0; }
T=/tmp/boskoop-sbs-limit; rm -rf $T; mkdir -p $T
for f in akku-sbs/sbshc.c akku-sbs/sbshc.h akku-sbs/Makefile akku-sbs/dkms.conf akku-limit/akku-limit-sbs \
         akku-limit/akku-limit-sbs.service akku-limit/akku-limit-apply akku-limit/boskoop-akku-sbs; do
    curl -fsSL "$Q/$f" -o "$T/${f#*/}" || { echo "Download $f fehlgeschlagen"; exit 1; }
done
# Treiber 1.2 fest einbauen (DKMS, auch fuer kuenftige Kernel) und gleich laden
mkdir -p /usr/share/boskoop/akku-sbs
cp $T/sbshc.c $T/sbshc.h $T/Makefile $T/dkms.conf /usr/share/boskoop/akku-sbs/
install -m 755 $T/boskoop-akku-sbs /usr/local/sbin/boskoop-akku-sbs
/usr/local/sbin/boskoop-akku-sbs treiber
dkms status boskoop-sbshc
M=$(find /lib/modules/"$(uname -r)" -name 'sbshc.ko*' -path '*updates*' | head -1)
echo "Modul: $M $(modinfo -F version "$M" 2>/dev/null)"
modprobe -r sbs 2>/dev/null; rmmod sbshc 2>/dev/null
modprobe sbshc && modprobe sbs
sleep 3
echo "geladen: $(cat /sys/module/sbshc/version 2>/dev/null)  lader_sperre=$(cat /sys/module/sbshc/parameters/lader_sperre 2>&1)"
install -m 755 $T/akku-limit-sbs /usr/local/sbin/akku-limit-sbs
install -m 755 $T/akku-limit-apply /usr/local/bin/akku-limit-apply
install -m 644 $T/akku-limit-sbs.service /etc/systemd/system/akku-limit-sbs.service
systemctl daemon-reload
systemctl enable --now akku-limit-sbs.service
/usr/local/bin/akku-limit-apply 80; echo "akku-limit-apply 80 -> $?  status=$(cat /run/akku-limit/status) grund=$(cat /run/akku-limit/grund 2>/dev/null)"
for s in 0 15 30 45 60; do
    sleep 15
    B=/sys/class/power_supply/BAT0
    echo "+$((s+15))s status=$(cat $B/status) capacity=$(cat $B/capacity) current_now=$(cat $B/current_now) sperre=$(cat /sys/module/sbshc/parameters/lader_sperre) soll=$(cat /run/akku-limit/sbs-soll 2>/dev/null)"
done
systemctl --no-pager status akku-limit-sbs.service | head -5
echo fertig
