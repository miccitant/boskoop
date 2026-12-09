#!/bin/sh
# Baut das "boskoop"-ISO aus dem offiziellen Linux Mint ISO + unserem Setup.
# Start (im Repo-Ordner, als Benutzer mit dem fertig eingerichteten Referenz-Konto):
#   sudo sh iso/iso-bauen.sh
# Vorher das offizielle Linux Mint Xfce ISO nach build/ legen (oder MINT_ISO=/pfad/zur.iso setzen).
# Dauer: ca. 45-90 Minuten auf einem MacBook 2013. Ergebnis landet in build/.
set -e
C=$(cd "$(dirname "$0")/.." && pwd)
D=$C/build
BENUTZER=${SUDO_USER:?Bitte mit sudo als normaler Benutzer starten}
W=${BAUORDNER:-/var/tmp/boskoop-bau}
mkdir -p "$D"; chown "$BENUTZER": "$D"
ISO=${MINT_ISO:-$(ls "$D"/linuxmint-*-xfce-64bit.iso 2>/dev/null | head -1)}
VERSION=${VERSION:-22.3.2}   # 22.3.2: langsameres Trackpad + Nachscrollen, blasse versteckte Dateien
OUT=$D/boskoop-$VERSION.iso
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
[ -f "$ISO" ] || { echo "Mint-ISO fehlt in $D"; exit 1; }
echo "== 0/6 Einstellungen frisch einsammeln (ohne Persoenliches)"
sudo -u "$BENUTZER" sh "$C/iso/bundle-sammeln.sh" | tail -6
[ -d "$D/bundle/skel" ] || { echo "bundle fehlt"; exit 1; }

R=$W/root
aufraeumen() {
    for m in run dev/pts dev sys proc; do umount -lf "$R/$m" 2>/dev/null || true; done
}
trap 'echo "FEHLER in Zeile $LINENO"; aufraeumen' EXIT

echo "== 1/6 Werkzeuge und eigene Pakete (Trackpad-Treiber, Thunar)"
command -v xorriso >/dev/null || apt-get install -y xorriso
apt-get install -y --no-install-recommends dpkg-dev debhelper fakeroot quilt \
    libinput-dev libudev-dev xserver-xorg-dev x11proto-dev xutils-dev pkg-config \
    gobject-introspection gtk-doc-tools intltool libgirepository1.0-dev libexif-dev libexo-2-dev \
    libglib2.0-dev libgtk-3-dev libgudev-1.0-dev libjpeg-dev libnotify-dev libpcre2-dev libtool \
    libxfce4panel-2.0-dev libxfce4ui-2-dev libxfce4util-dev libxfconf-0-dev xfce4-dev-tools >/dev/null
sudo -u "$BENUTZER" sh "$C/programme/trackpad-treiber/deb-bauen.sh" "$D/debs"
sudo -u "$BENUTZER" sh "$C/programme/thunar-blass/deb-bauen.sh" "$D/debs"

echo "== 2/6 Mint entpacken"
aufraeumen; rm -rf "$W"; mkdir -p "$W/iso"
xorriso -osirrox on -indev "$ISO" -extract /casper/filesystem.squashfs "$W/filesystem.squashfs" \
        -extract /md5sum.txt "$W/md5sum.txt" -extract /.disk/info "$W/info" \
        -extract /boot/grub/grub.cfg "$W/grub.cfg" -extract /boot/grub/loopback.cfg "$W/loopback.cfg" \
        -extract /isolinux/live.cfg "$W/live.cfg" 2>/dev/null
unsquashfs -d "$R" "$W/filesystem.squashfs"
rm "$W/filesystem.squashfs"

echo "== 3/6 Unser Setup hineinkopieren"
rsync -a --chown=root:root "$D/bundle/root/" "$R/"
rsync -a --chown=root:root "$D/bundle/skel/" "$R/etc/skel/"
echo 80 > "$R/etc/akku-limit.conf"
mkdir -p "$R/etc/boskoop"; echo "$VERSION" > "$R/etc/boskoop/version"
# Akku-Limit nur auf Macs mit Apple-SMC starten
sed -i '/^\[Unit\]/a ConditionPathExists=/sys/devices/platform/applesmc.768' "$R/etc/systemd/system/akku-limit.service"
install -m 755 "$C/iso/im-chroot.sh" "$R/tmp/im-chroot.sh"
mkdir -p "$R/tmp/debs"; cp "$D"/debs/*.deb "$R/tmp/debs/"

echo "== 4/6 Programme installieren (Internet noetig)"
for m in proc sys dev dev/pts run; do mount --bind "/$m" "$R/$m"; done
mv "$R/etc/resolv.conf" "$R/etc/resolv.conf.orig" 2>/dev/null || true
cp -L /etc/resolv.conf "$R/etc/resolv.conf"
printf '#!/bin/sh\nexit 101\n' > "$R/usr/sbin/policy-rc.d"; chmod 755 "$R/usr/sbin/policy-rc.d"
chroot "$R" /bin/sh /tmp/im-chroot.sh 2>&1 | tee "$D/bau-protokoll.txt"
[ "$(tail -1 "$D/bau-protokoll.txt")" = "chroot fertig." ] || { echo "Installation im ISO fehlgeschlagen, siehe bau-protokoll.txt"; exit 1; }
rm -f "$R/usr/sbin/policy-rc.d" "$R/tmp/im-chroot.sh"
rm -f "$R/etc/resolv.conf"; mv "$R/etc/resolv.conf.orig" "$R/etc/resolv.conf" 2>/dev/null || true
aufraeumen

echo "== 5/6 System wieder einpacken (dauert am laengsten)"
mkdir -p "$W/neu/casper" "$W/neu/.disk"
chroot "$R" dpkg-query -W --showformat='${Package}\t${Version}\n' > "$W/neu/casper/filesystem.manifest"
du -sx --block-size=1 "$R" | cut -f1 > "$W/neu/casper/filesystem.size"
mksquashfs "$R" "$W/neu/casper/filesystem.squashfs" -noappend -comp xz -b 1M -mem 1G
sed 's/^Linux Mint/boskoop (basierend auf Linux Mint)/' "$W/info" > "$W/neu/.disk/info"
# Startmenue: "boskoop" statt "Linux Mint"
mkdir -p "$W/neu/boot/grub" "$W/neu/isolinux"
for f in boot/grub/grub.cfg boot/grub/loopback.cfg isolinux/live.cfg; do
    if [ -f "$W/$(basename $f)" ]; then
        sed -e "s/Linux Mint 22\\.3 Xfce 64-bit/boskoop $VERSION (Linux Mint Xfce)/g" -e 's/Start Linux Mint\( \|$\)/Start boskoop\1/' "$W/$(basename $f)" > "$W/neu/$f"
    else cp /dev/null "$W/neu/$f.fehlt"; echo "HINWEIS: $f nicht im ISO"; fi
done
# Live-Stick: boskoop-Startbild als kleines Zusatz-Archiv hinten an die Start-RAM-Disk haengen
# (der Kernel liest aneinandergehaengte cpio-Archive; spaetere Dateien ersetzen fruehere)
STARTBILD=""
INITRD=$(sed -n 's#^[[:space:]]*initrd[[:space:]]\{1,\}/\(casper/[^ ]*\).*#\1#p' "$W/grub.cfg" | head -1)
if [ -n "$INITRD" ] && [ -d "$R/usr/share/plymouth/themes/boskoop" ] && \
   xorriso -osirrox on -indev "$ISO" -extract "/$INITRD" "$W/initrd" >/dev/null 2>&1; then
    if LC_ALL=C grep -qaF "$(printf '\002\041\114\030')" "$W/initrd" && ! LC_ALL=C grep -qaF "$(printf '\050\265\057\375')" "$W/initrd"; then
        echo "HINWEIS: Start-RAM-Disk ist lz4-gepackt, Live-Stick zeigt weiter das Mint-Startbild"
    else
        Z=$W/startbild; P=usr/share/plymouth/themes
        rm -rf "$Z"; mkdir -p "$Z/$P" "$Z/etc/plymouth"
        cp -r "$R/$P/boskoop" "$Z/$P/"
        ln -s "/$P/boskoop/boskoop.plymouth" "$Z/$P/default.plymouth"
        printf '[Daemon]\nTheme=boskoop\n' > "$Z/etc/plymouth/plymouthd.conf"
        # Skript-Modul mitgeben, falls die Mint-RAM-Disk ein anderes Modul nutzt
        L=usr/lib/x86_64-linux-gnu/plymouth
        [ -f "$R/$L/script.so" ] && { mkdir -p "$Z/$L"; cp "$R/$L/script.so" "$Z/$L/"; }
        mkdir -p "$W/neu/$(dirname "$INITRD")"; cp "$W/initrd" "$W/neu/$INITRD"
        # auf 512 Byte auffuellen (Nullen ueberspringt der Kernel), dann das Zusatz-Archiv
        n=$(stat -c %s "$W/neu/$INITRD"); head -c $(( (512 - n % 512) % 512 )) /dev/zero >> "$W/neu/$INITRD"
        (cd "$Z" && find . | cpio -o -H newc -R 0:0 --quiet) >> "$W/neu/$INITRD"
        STARTBILD="-map $W/neu/$INITRD /$INITRD"
        echo "Startbild im Live-System: /$INITRD"
    fi
else echo "HINWEIS: Start-RAM-Disk nicht gefunden, Live-Stick zeigt weiter das Mint-Startbild"; INITRD=""; fi

# Pruefsummen der geaenderten Dateien aktualisieren
cp "$W/md5sum.txt" "$W/neu/md5sum.txt"
for f in casper/filesystem.squashfs casper/filesystem.manifest casper/filesystem.size .disk/info \
         boot/grub/grub.cfg boot/grub/loopback.cfg isolinux/live.cfg $INITRD; do
    [ -f "$W/neu/$f" ] || continue
    sum=$(md5sum "$W/neu/$f" | cut -d' ' -f1)
    sed -i "s#^[0-9a-f]*  \./$f\$#$sum  ./$f#" "$W/neu/md5sum.txt"
done

echo "== 6/6 ISO schreiben"
rm -f "$OUT"
xorriso -indev "$ISO" -outdev "$OUT" -boot_image any replay \
    -map "$W/neu/casper/filesystem.squashfs" /casper/filesystem.squashfs \
    -map "$W/neu/casper/filesystem.manifest" /casper/filesystem.manifest \
    -map "$W/neu/casper/filesystem.size" /casper/filesystem.size \
    -map "$W/neu/.disk/info" /.disk/info \
    -map "$W/neu/md5sum.txt" /md5sum.txt \
    -map "$W/neu/boot/grub/grub.cfg" /boot/grub/grub.cfg \
    -map "$W/neu/boot/grub/loopback.cfg" /boot/grub/loopback.cfg \
    -map "$W/neu/isolinux/live.cfg" /isolinux/live.cfg \
    $STARTBILD
chown "$BENUTZER": "$OUT"
sha256sum "$OUT" | sed "s#$D/##" > "$OUT.sha256"; chown "$BENUTZER": "$OUT.sha256"
rm -rf "$W"
trap - EXIT
echo
grep HINWEIS "$D/bau-protokoll.txt" || true
echo "FERTIG: $OUT"
ls -lh "$OUT"
