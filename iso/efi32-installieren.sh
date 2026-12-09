#!/bin/sh
# boskoop-efi32: MacBooks von 2006-2008 (z. B. MacBook4,1) haben einen 64-Bit-Prozessor,
# aber nur 32-Bit-EFI. Sie starten nur einen Startmanager fuer "i386-efi" (BOOTIA32.EFI).
# Laeuft nach der Installation automatisch aus der Live-Sitzung (ubiquity/success_command)
# und richtet im neu installierten System GRUB fuer 32-Bit-EFI ein.
# Von Hand (in der Live-Sitzung, nach der Installation, vor dem Neustart):
#   sudo boskoop-efi32 /target
# Auf allen anderen Rechnern (64-Bit-EFI oder BIOS) tut es nichts.
# Mit BOSKOOP_EFI32=1 laeuft es trotzdem (z. B. um eine Festplatte an einem anderen Rechner vorzubereiten).
T=${1:-/target}
LOG=/var/log/boskoop-efi32.log
exec 3>&1 >>"$LOG" 2>&1
echo "== $(date) boskoop-efi32 $T"
[ "$(cat /sys/firmware/efi/fw_platform_size 2>/dev/null)" = 32 ] || [ "$BOSKOOP_EFI32" = 1 ] || { echo "Kein 32-Bit-EFI: nichts zu tun."; exit 0; }
[ -x "$T/usr/sbin/grub-install" ] || { echo "Kein installiertes System unter $T"; exit 1; }
T=$(cd "$T" && pwd -P)
eingehaengt() { awk -v p="$1" '$2 == p {f=1} END {exit !f}' /proc/mounts; }
for m in dev dev/pts proc sys run; do eingehaengt "$T/$m" || mount --bind "/$m" "$T/$m"; done
[ -d /sys/firmware/efi/efivars ] && { eingehaengt "$T/sys/firmware/efi/efivars" || mount --bind /sys/firmware/efi/efivars "$T/sys/firmware/efi/efivars" 2>/dev/null; }
eingehaengt "$T/boot/efi" || chroot "$T" mount /boot/efi || { echo "EFI-Partition nicht eingehaengt"; exit 1; }

chroot "$T" /bin/sh -s <<'EOF'
set -x
export DEBIAN_FRONTEND=noninteractive
# GRUB fuer i386-efi kommt aus grub-efi-ia32-bin (liegt schon im System, sonst die mitgelieferte .deb).
# grub-efi-amd64 (signiert, Secure Boot) bleibt installiert und schadet nicht.
[ -f /usr/lib/grub/i386-efi/modinfo.sh ] || dpkg -i /usr/share/boskoop/efi32/grub-efi-ia32-bin_*.deb
# Startmanager am Standardort EFI/BOOT/BOOTIA32.EFI: den findet der Mac sicher
grub-install --target=i386-efi --efi-directory=/boot/efi --bootloader-id=boskoop --removable --no-nvram
update-grub
ls -l /boot/efi/EFI/BOOT/
EOF
ok=$?
for m in sys/firmware/efi/efivars run proc dev/pts dev; do umount "$T/$m" 2>/dev/null; done
if [ -f "$T/boot/efi/EFI/BOOT/BOOTIA32.EFI" ]; then
    echo "OK: BOOTIA32.EFI eingerichtet" | tee /dev/fd/3; cp "$LOG" "$T/var/log/" 2>/dev/null; exit 0
fi
echo "FEHLER: BOOTIA32.EFI fehlt (Rueckgabe $ok), siehe $LOG" | tee /dev/fd/3; exit 1
