#!/bin/bash
# Test fuer boskoop-extern in QEMU (ohne KVM rund 10 Minuten, als root, braucht Internet fuer debootstrap):
#   sudo bash programme/extern/test/vm-test.sh [ARBEITSORDNER]
# Braucht: qemu-system-x86 ovmf ovmf-ia32 debootstrap gdisk dosfstools mtools e2fsprogs
# Lauf 1: Live-System (virtio) + "interne" SATA-Platte mit EFI-Partition + "externe" USB-Platte. Im Gast laeuft
#         test-im-gast.sh: liste, vorbereiten (intern muss verschwinden), Installer nachgestellt (wie ubiquity,
#         samt Eintrag im Startspeicher), fertig, GRUB-Update nachgestellt, aufraeumen.
# Danach: interne Platte bitgleich?
# Lauf 2: nur die externe Platte, frischer Startspeicher, 64-Bit-EFI (wie ⌥ an einem anderen Mac)
# Lauf 3: dasselbe mit 32-Bit-EFI (MacBooks 2006-2008)
set -e
C=$(cd "$(dirname "$0")/../../.." && pwd)
W=${1:-/tmp/boskoop-extern-test}; mkdir -p "$W"; cd "$W"; R=$W/root
if [ ! -x $R/usr/sbin/grub-install ]; then
  rm -rf $R
  debootstrap --variant=minbase --include=systemd-sysv,udev,kmod,util-linux,gdisk,dosfstools,rsync,efibootmgr,initramfs-tools,e2fsprogs,mount,procps \
    noble $R http://archive.ubuntu.com/ubuntu
  printf 'deb http://archive.ubuntu.com/ubuntu noble main universe\ndeb http://archive.ubuntu.com/ubuntu noble-updates main universe\n' > $R/etc/apt/sources.list
  for m in dev proc sys; do mount --bind /$m $R/$m; done
  chroot $R apt-get update
  DEBIAN_FRONTEND=noninteractive chroot $R apt-get install -y --no-install-recommends linux-image-virtual grub-efi-amd64-signed shim-signed grub-efi-amd64-bin
  mkdir -p $R/usr/share/boskoop/efi32
  chroot $R sh -c 'cd /usr/share/boskoop/efi32 && apt-get download "grub-efi-ia32-bin=$(dpkg-query -W -f "\${Version}" grub-common)"'
  for m in sys proc dev; do umount $R/$m; done
fi
install -D -m755 $C/programme/extern/boskoop-extern $R/usr/local/sbin/boskoop-extern
install -D -m755 $C/iso/efi32-installieren.sh $R/usr/local/sbin/boskoop-efi32
install -D -m644 $C/programme/extern/boskoop-platte.icns $R/usr/share/boskoop/extern/boskoop-platte.icns
install -D -m644 $C/programme/extern/90boskoop-extern $R/etc/apt/apt.conf.d/90boskoop-extern
install -D -m755 $C/programme/extern/test/test-im-gast.sh $R/root/test-im-gast.sh
cat > $R/etc/systemd/system/boskoop-test.service <<'EOT'
[Unit]
Description=boskoop-extern Test
After=multi-user.target
[Service]
Type=oneshot
StandardOutput=tty
StandardError=tty
TTYPath=/dev/ttyS0
TimeoutStartSec=infinity
ExecStart=/root/test-im-gast.sh
[Install]
WantedBy=multi-user.target
EOT
mkdir -p $R/etc/systemd/system/multi-user.target.wants
ln -sf ../boskoop-test.service $R/etc/systemd/system/multi-user.target.wants/boskoop-test.service
ln -sf /dev/null $R/etc/systemd/system/serial-getty@ttyS0.service
echo "/dev/vda / ext4 errors=remount-ro 0 1" > $R/etc/fstab
echo boskoop-test > $R/etc/hostname
sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT=.*/GRUB_CMDLINE_LINUX_DEFAULT="console=ttyS0"/; s/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=1/' $R/etc/default/grub
rm -f live.img intern.img extern.img lauf?.log
truncate -s 6G live.img; mkfs.ext4 -q -F -d $R live.img
cp $R/boot/vmlinuz vmlinuz; cp $R/boot/initrd.img initrd.img
# "interne" Platte wie in einem Mac: EFI-Partition mit Apple-Ordner + Datenpartition
truncate -s 1G intern.img
sgdisk -n1:0:+200M -t1:ef00 -c1:"EFI System Partition" -n2:0:0 -t2:af00 -c2:"Macintosh HD" intern.img >/dev/null
teil() { sgdisk -i$1 intern.img | awk '/First sector/{f=$3} /Last sector/{l=$3} END{print f*512, (l-f+1)*512}'; }
set -- $(teil 1); L=$(losetup -f --show -o $1 --sizelimit $2 intern.img)
mkfs.vfat -F32 -n EFI $L >/dev/null; echo "Apple-Startteil" > boot.efi
mmd -i $L ::EFI ::EFI/APPLE 2>/dev/null; mcopy -i $L boot.efi ::EFI/APPLE/boot.efi 2>/dev/null; losetup -d $L
set -- $(teil 2); L=$(losetup -f --show -o $1 --sizelimit $2 intern.img)
mkfs.ext4 -q -F -L MacintoshHD $L; losetup -d $L
truncate -s 24G extern.img
sha256sum intern.img > intern.sha
O=/usr/share/OVMF
qemu() { timeout "$1" qemu-system-x86_64 -machine q35 -cpu max -smp 4 -m 3072 -nographic -no-reboot -net none \
  -drive if=pflash,format=raw,readonly=on,file=$2 -drive if=pflash,format=raw,file=$3 "${@:4}" \
  -device qemu-xhci,id=xhci -drive if=none,id=ext,format=raw,file=extern.img -device usb-storage,drive=ext,bus=xhci.0; }
echo "== Lauf 1: Installation"
cp $O/OVMF_VARS_4M.fd vars1.fd
qemu 1800 $O/OVMF_CODE_4M.fd vars1.fd -kernel vmlinuz -initrd initrd.img -append "root=/dev/vda rw console=ttyS0 systemd.show_status=0 quiet" \
  -drive if=virtio,format=raw,file=live.img -drive if=none,id=int,format=raw,file=intern.img -device ide-hd,drive=int,bus=ide.0 > lauf1.log 2>&1 || true
echo "== Lauf 2: Start von der externen Platte, 64-Bit-EFI"
cp $O/OVMF_VARS_4M.fd vars2.fd; qemu 900 $O/OVMF_CODE_4M.fd vars2.fd > lauf2.log 2>&1 || true
echo "== Lauf 3: Start von der externen Platte, 32-Bit-EFI"
cp $O/OVMF32_VARS_4M.fd vars3.fd; qemu 900 $O/OVMF32_CODE_4M.fd vars3.fd > lauf3.log 2>&1 || true
ok=ja
pruef() { if grep -aq "$2" "$1"; then echo "  OK    $3"; else echo "  FEHLT $3 ($1)"; ok=; fi; }
pruef lauf1.log "### TEST-OK" "Installation: Startteil fuer 64- und 32-Bit-EFI auf der externen Platte"
pruef lauf1.log "### STARTSPEICHER-UNVERAENDERT" "Startspeicher nach der Installation wie vorher"
pruef lauf1.log "### AUFFRISCHEN-OK" "EFI/BOOT nach nachgestelltem GRUB-Update wieder richtig"
pruef lauf1.log "### INTERN-WIEDER-DA" "interne Platte nach dem Aufraeumen wieder zu sehen"
if sha256sum -c intern.sha >/dev/null 2>&1; then echo "  OK    interne Platte bitgleich"; else echo "  FEHLT interne Platte bitgleich"; ok=; fi
pruef lauf2.log "### BOSKOOP-EXTERN-GESTARTET.*usb" "externe Platte startet allein (64-Bit-EFI)"
if grep -ai "^Boot0.*ubuntu" lauf2.log; then echo "  FEHLT Start ohne neuen Eintrag im Startspeicher"; ok=; else echo "  OK    Start ohne neuen Eintrag im Startspeicher"; fi
pruef lauf3.log "### GAST-START.*fw=32" "externe Platte startet allein (32-Bit-EFI)"
[ -n "$ok" ] && echo "ALLES BESTANDEN" || { echo "NICHT BESTANDEN, Protokolle in $W"; exit 1; }
