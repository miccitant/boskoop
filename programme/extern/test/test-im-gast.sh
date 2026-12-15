#!/bin/sh
# Laeuft im QEMU-Gast beim Start. Live-Platte = vda (virtio), intern = AHCI, extern = USB.
export LANG=C.UTF-8
W=$(findmnt -nro SOURCE /)
echo "### GAST-START wurzel=$W fw=$(cat /sys/firmware/efi/fw_platform_size 2>/dev/null)"
if [ "$W" != /dev/vda ]; then
  echo "### BOSKOOP-EXTERN-GESTARTET von $W ($(lsblk -ndo TRAN /dev/$(lsblk -nrso NAME,TYPE $W | awk '$2=="disk"{print $1}')))"
  efibootmgr -v 2>&1 | grep -a "^Boot"
  ls /boot/efi/EFI/BOOT; sh -c 'eval "$(sed -n "s/^DPkg::Post-Invoke { \"\(.*\)\"; };/\1/p" /etc/apt/apt.conf.d/90boskoop-extern)"'; echo "apt-Haken: $? $(grep -c auffrischen /var/log/boskoop-extern.log) mal aufgefrischt"
  sleep 2; systemctl poweroff -i; exit 0
fi
set -u
export BOSKOOP_EXTERN_TEST=1 BOSKOOP_EXTERN_LIVE_PLATTE=vda LANGUAGE=de
fail() { echo "### TEST-FEHLER: $*"; systemctl poweroff -i; exit 1; }
udevadm settle
lsblk -o NAME,TYPE,SIZE,TRAN,HOTPLUG,MODEL
echo "--- liste"; boskoop-extern liste | tee /tmp/liste
EXT=$(awk -F'\t' '$3 ~ /usb/ {print $1}' /tmp/liste)
INT=$(lsblk -dnro NAME,TRAN | awk '$2=="sata"{print $1}')
[ -n "$EXT" ] && [ -n "$INT" ] || fail "extern=$EXT intern=$INT"
grep -q "^$INT" /tmp/liste && fail "interne Platte in der Liste"
# wie im ISO: der Installer hat schon boskoop-efi32 als Abschlussbefehl
echo "ubiquity ubiquity/success_command string /usr/local/sbin/boskoop-efi32 /target || true" | debconf-set-selections
# interne Platte haengt in der Live-Sitzung (wie beim Durchklicken im Dateimanager)
mkdir -p /mnt/macos; mount -o ro,noload /dev/${INT}2 /mnt/macos && echo "intern eingehaengt"
# ein Starteintrag, den der Mac schon hat (wie macOS)
efibootmgr -q -c -d /dev/$INT -p 1 -L "Mac OS X" -l '\EFI\APPLE\boot.efi' && echo "Mac-Eintrag angelegt"
efibootmgr -v > /tmp/vorher; cat /tmp/vorher
echo "--- vorbereiten falsche Platte"; boskoop-extern vorbereiten $INT && fail "interne Platte angenommen"
echo "--- vorbereiten $EXT"; boskoop-extern vorbereiten $EXT || fail vorbereiten
[ -e /sys/block/$INT ] && fail "intern noch sichtbar"
lsblk -o NAME,TYPE,SIZE,TRAN
B=$(echo "GET ubiquity/success_command" | debconf-communicate | sed 's/^0 //'); echo "Abschlussbefehl: $B"
echo "--- Installer nachgestellt (wie ubiquity: GPT, ESP, ext4, Kopie, grub-install mit Startspeicher)"
D=/dev/$EXT
sgdisk -Z $D >/dev/null; sgdisk -n1:0:+512M -t1:ef00 -n2:0:0 -t2:8300 $D >/dev/null; partprobe $D 2>/dev/null; udevadm settle
mkfs.vfat -F32 ${D}1 >/dev/null; mkfs.ext4 -q -F ${D}2
mkdir -p /target; mount ${D}2 /target; mkdir -p /target/boot/efi; mount ${D}1 /target/boot/efi
rsync -aHAX --exclude=/proc/* --exclude=/sys/* --exclude=/dev/* --exclude=/run/* --exclude=/tmp/* --exclude=/target --exclude=/mnt/* / /target/ || fail rsync
mkdir -p /target/target
printf 'UUID=%s / ext4 errors=remount-ro 0 1\nUUID=%s /boot/efi vfat umask=0077 0 1\n' "$(blkid -s UUID -o value ${D}2)" "$(blkid -s UUID -o value ${D}1)" > /target/etc/fstab
for m in dev dev/pts proc sys run; do mount --bind /$m /target/$m; done
mount --bind /sys/firmware/efi/efivars /target/sys/firmware/efi/efivars 2>/dev/null
chroot /target update-initramfs -u >/dev/null 2>&1
chroot /target grub-install --target=x86_64-efi --efi-directory=/boot/efi || fail grub-install
chroot /target update-grub 2>&1 | tail -2
for m in sys/firmware/efi/efivars run proc dev/pts dev sys; do umount /target/$m 2>/dev/null; done
echo "Startspeicher nach dem Installer:"; efibootmgr -v
echo "--- Abschlussbefehl (wie ubiquity: sh -c)"; sh -c "$B"
echo "--- Protokoll"; cat /var/log/boskoop-extern.log; tail -5 /var/log/boskoop-efi32.log
ERG=$(cat /run/boskoop-extern/ergebnis); echo "ergebnis=$ERG"
find /target/boot/efi -type f | sort
efibootmgr -v > /tmp/nachher
diff /tmp/vorher /tmp/nachher && echo "### STARTSPEICHER-UNVERAENDERT" || echo "### STARTSPEICHER-GEAENDERT"
echo "--- spaeteres GRUB-Update nachgestellt (Ubuntu legt fallback zurueck, GRUB neuer)"
cp /target/boot/efi/EFI/ubuntu/shimx64.efi /target/boot/efi/EFI/BOOT/fbx64.efi; echo alt > /target/boot/efi/EFI/BOOT/grubx64.efi
for m in dev proc sys; do mount --bind /$m /target/$m; done
chroot /target sh -c 'eval "$(sed -n "s/^DPkg::Post-Invoke { \"\(.*\)\"; };/\1/p" /etc/apt/apt.conf.d/90boskoop-extern)"'
for m in sys proc dev; do umount /target/$m; done
[ ! -e /target/boot/efi/EFI/BOOT/fbx64.efi ] && cmp /target/boot/efi/EFI/ubuntu/grubx64.efi /target/boot/efi/EFI/BOOT/grubx64.efi && echo "### AUFFRISCHEN-OK"
cat /target/boot/efi/EFI/ubuntu/grub.cfg
efibootmgr -v > /tmp/nachher2; diff /tmp/vorher /tmp/nachher2 >/dev/null && echo "### STARTSPEICHER-WEITER-UNVERAENDERT"
umount /target/boot/efi /target
echo "--- aufraeumen"; boskoop-extern aufraeumen
sleep 2; udevadm settle
[ -e /sys/block/$INT ] && echo "### INTERN-WIEDER-DA" || echo "### INTERN-FEHLT"
echo "Abschlussbefehl jetzt: $(echo "GET ubiquity/success_command" | debconf-communicate)"
[ "$ERG" = ok ] && echo "### TEST-OK"
sync; systemctl poweroff -i
