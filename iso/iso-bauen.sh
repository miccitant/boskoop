#!/bin/sh
# Baut das "boskoop"-ISO aus dem offiziellen Linux Mint ISO + unserem Setup.
# Start (im Repo-Ordner, als Benutzer mit dem fertig eingerichteten Referenz-Konto):
#   sudo sh iso/iso-bauen.sh
# Jedes ISO startet auch auf MacBooks 2006-2008 mit 32-Bit-EFI (BOOTIA32.EFI, boskoop-efi32).
# Vorher das offizielle Linux Mint Xfce ISO nach build/ legen (oder MINT_ISO=/pfad/zur.iso setzen).
# Dauer: ca. 45-90 Minuten auf einem MacBook 2013. Ergebnis landet in build/.
set -e
C=$(cd "$(dirname "$0")/.." && pwd)
D=$C/build
cd "$C"   # pkexec startet in /root; Teile laufen als Benutzer und duerfen dort nicht hinein
# sudo setzt SUDO_USER, pkexec (boskoop-Passwortfenster) setzt PKEXEC_UID
if [ -z "${SUDO_USER:-}" ] && [ -n "${PKEXEC_UID:-}" ]; then
    SUDO_USER=$(getent passwd "$PKEXEC_UID" | cut -d: -f1)
fi
BENUTZER=${SUDO_USER:?Bitte mit sudo oder pkexec als normaler Benutzer starten}
W=${BAUORDNER:-/var/tmp/boskoop-bau}
mkdir -p "$D"; chown "$BENUTZER": "$D"
ISO=${MINT_ISO:-$(ls "$D"/linuxmint-*-xfce-64bit.iso 2>/dev/null | head -1)}
VERSION=${VERSION:-22.3.5}   # 22.3.5: Softwareupdate mit einem Klick, Schaukasten, Knipskiste, iPhone-Fotos, zweiter Bildschirm wie am Mac, ein Installierfenster fuer alles
OUT=$D/boskoop-$VERSION.iso
NAME="boskoop $VERSION"
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
# Laeuft gerade die Softwareaktualisierung, wartet apt bis zu 15 Minuten auf sie, statt abzubrechen
WARTEN="-o DPkg::Lock::Timeout=900"
SCHRITT="Start"
[ -f "$ISO" ] || { echo "Mint-ISO fehlt in $D"; exit 1; }
SCHRITT="== 0/6 Einstellungen frisch einsammeln (ohne Persoenliches)"; echo "$SCHRITT"
# aktive Ecken (boskoop-ecken) und Mission Control (boskoop-mission) werden beim Einsammeln gebaut
apt-get $WARTEN install -y --no-install-recommends gcc libc6-dev pkg-config libx11-dev libxi-dev libxrandr-dev libxcomposite-dev libxrender-dev libxft-dev libxdamage-dev libxfixes-dev libglib2.0-dev libxext-dev libxtst-dev libgdk-pixbuf-2.0-dev >/dev/null
sudo -u "$BENUTZER" sh "$C/iso/bundle-sammeln.sh" > "$D/bundle-protokoll.txt" 2>&1 || true
chown "$BENUTZER": "$D/bundle-protokoll.txt"; sed -n '/^--- /,$p' "$D/bundle-protokoll.txt"
[ "$(tail -1 "$D/bundle-protokoll.txt")" = "Bundle fertig." ] || { echo "Einstellungen einsammeln fehlgeschlagen, siehe bundle-protokoll.txt"; exit 1; }
[ -d "$D/bundle/skel" ] || { echo "bundle fehlt"; exit 1; }
mkdir -p "$D/bundle/root/etc/boskoop"; printf "%s\n" "$VERSION" > "$D/bundle/root/etc/boskoop/version"   # fuer "Ueber diesen Mac"
chown -R "$BENUTZER": "$D/bundle/root/etc"   # sonst scheitert der naechste Bau beim Aufraeumen des Bundles (laeuft als Benutzer); im ISO gehoert es per rsync --chown root

R=$W/root
aufraeumen() {
    for m in run dev/pts dev sys proc; do umount -lf "$R/$m" 2>/dev/null || true; done
}
trap 'echo "FEHLER bei: $SCHRITT"; aufraeumen' EXIT

SCHRITT="== 1/6 Werkzeuge und eigene Pakete (boskoop, Trackpad-Treiber, Thunar)"; echo "$SCHRITT"
command -v xorriso >/dev/null || apt-get $WARTEN install -y xorriso
command -v mcopy >/dev/null && command -v mkfs.vfat >/dev/null || apt-get $WARTEN install -y mtools dosfstools
apt-get $WARTEN install -y --no-install-recommends dpkg-dev debhelper fakeroot quilt \
    libinput-dev libudev-dev xserver-xorg-dev x11proto-dev xutils-dev pkg-config \
    gobject-introspection gtk-doc-tools intltool libgirepository1.0-dev libexif-dev libexo-2-dev \
    libglib2.0-dev libgtk-3-dev libgudev-1.0-dev libjpeg-dev libnotify-dev libpcre2-dev libtool \
    libxfce4panel-2.0-dev libxfce4ui-2-dev libxfce4util-dev libxfconf-0-dev xfce4-dev-tools >/dev/null
sudo -u "$BENUTZER" sh "$C/programme/trackpad-treiber/deb-bauen.sh" "$D/debs"
sudo -u "$BENUTZER" sh "$C/programme/thunar-blass/deb-bauen.sh" "$D/debs"
# Dock (Plank) mit Ordnern als Stapel wie am Mac
apt-get $WARTEN install -y --no-install-recommends gnome-common valac libbamf3-dev libcairo2-dev libdbusmenu-gtk3-dev \
    libgdk-pixbuf-2.0-dev libgee-0.8-dev libgnome-menu-3-dev libwnck-3-dev libxml2-utils libx11-dev \
    valadoc at-spi2-core dbus-x11 xvfb >/dev/null
sudo -u "$BENUTZER" sh "$C/programme/plank-stapel/deb-bauen.sh" "$D/debs"
# Fenstermanager (xfwm4) mit Genie-Effekt und gruenem Knopf = Vollbild
apt-get $WARTEN install -y --no-install-recommends libdrm-dev libepoxy-dev libstartup-notification0-dev libxfixes-dev \
    libxpresent-dev libxres-dev x11proto-present-dev >/dev/null
sudo -u "$BENUTZER" sh "$C/programme/fenster-genie/deb-bauen.sh" "$D/debs"
# Mac-Lieblinge (Kontrollzentrum, Emoji ...) werden beim Einsammeln gebaut
apt-get $WARTEN install -y --no-install-recommends libxtst-dev libatspi2.0-dev libpolkit-agent-1-dev libxfixes-dev libxext-dev libxpresent-dev libcairo2-dev libpulse-dev libnm-dev libxfce4panel-2.0-dev xserver-xorg-dev >/dev/null
# Globales Menue oben ohne Abstuerze (Korrektur im Menue-Modul)
apt-get $WARTEN install -y --no-install-recommends meson valac libbamf3-dev bamfdaemon libglib2.0-dev libgtk-3-dev \
    libxfce4panel-2.0-dev libxfconf-0-dev >/dev/null
sudo -u "$BENUTZER" sh "$C/programme/appmenu-fest/deb-bauen.sh" "$D/debs"
# Schreibtisch: Klick auf eine freie Stelle zeigt ihn wie am Mac
apt-get $WARTEN install -y --no-install-recommends intltool libcairo2-dev libexo-2-dev libgarcon-1-dev libgarcon-gtk3-1-dev \
    libnotify-dev libwnck-3-dev libxfce4ui-2-dev libxfce4util-dev libxfconf-0-dev >/dev/null
sudo -u "$BENUTZER" sh "$C/programme/schreibtisch-klick/deb-bauen.sh" "$D/debs"
# Obstkorb (alle Programme): geht sofort auf
sudo -u "$BENUTZER" sh "$C/programme/obstkorb-sofort/deb-bauen.sh" "$D/debs"
# libinput: ein kurzer Tipp klickt ueberall auf dem Trackpad
apt-get $WARTEN install -y --no-install-recommends meson pkg-config libgtk-3-dev libmtdev-dev libudev-dev libevdev-dev \
    libwacom-dev >/dev/null
sudo -u "$BENUTZER" sh "$C/programme/tippen-ueberall/deb-bauen.sh" "$D/debs"
# boskoops eigene Programme als Paket "boskoop": so bekommt das installierte System spaeter
# Updates ueber die Paketquelle (siehe paket/LIESMICH.md)
sudo -u "$BENUTZER" sh "$C/paket/deb-bauen.sh" "$D/debs"
# Fertige Pakete aus neuerem Ubuntu (z. B. apfs-dkms, das ab Linux 7.0 sonst jedes Kernel-Update abbricht)
sudo -u "$BENUTZER" sh "$C/paket/fremd/holen.sh" "$D/debs"

SCHRITT="== 2/6 Mint entpacken"; echo "$SCHRITT"
aufraeumen; rm -rf "$W"; mkdir -p "$W/iso"
xorriso -osirrox on -indev "$ISO" -extract /casper/filesystem.squashfs "$W/filesystem.squashfs" \
        -extract /md5sum.txt "$W/md5sum.txt" -extract /.disk/info "$W/info" \
        -extract /boot/grub/grub.cfg "$W/grub.cfg" -extract /boot/grub/loopback.cfg "$W/loopback.cfg" \
        -extract /isolinux/live.cfg "$W/live.cfg" 2>/dev/null
unsquashfs -d "$R" "$W/filesystem.squashfs"
rm "$W/filesystem.squashfs"

SCHRITT="== 3/6 Unser Setup hineinkopieren"; echo "$SCHRITT"
rsync -a --chown=root:root "$D/bundle/root/" "$R/"
rsync -a --chown=root:root "$D/bundle/skel/" "$R/etc/skel/"
echo 80 > "$R/etc/akku-limit.conf"
mkdir -p "$R/etc/boskoop"; echo "$VERSION" > "$R/etc/boskoop/version"
install -m 755 "$C/iso/im-chroot.sh" "$R/tmp/im-chroot.sh"
# Nur die neueste Fassung jedes Pakets: in build/debs liegen auch Pakete frueherer Baue (z. B. plank +stapel8
# neben +stapel17). Alle zu installieren hiesse, die letzte nach Dateinamen gewinnt, nicht die neueste.
mkdir -p "$R/tmp/debs"
for d in "$D"/debs/*.deb; do
    p=$(dpkg-deb -f "$d" Package); v=$(dpkg-deb -f "$d" Version); a=$(dpkg-deb -f "$d" Architecture)
    ziel="$R/tmp/debs/${p}_${a}.deb"
    if [ -e "$ziel" ] && dpkg --compare-versions "$(dpkg-deb -f "$ziel" Version)" ge "$v"; then continue; fi
    cp "$d" "$ziel"
done
for d in "$R"/tmp/debs/*.deb; do echo "  ins ISO: $(dpkg-deb -f "$d" Package) $(dpkg-deb -f "$d" Version)"; done

SCHRITT="== 4/6 Programme installieren (Internet noetig)"; echo "$SCHRITT"
for m in proc sys dev dev/pts run; do mount --bind "/$m" "$R/$m"; done
mv "$R/etc/resolv.conf" "$R/etc/resolv.conf.orig" 2>/dev/null || true
# Namensaufloesung im chroot: zuerst wie der Rechner selbst, faellt die aus (manche Router liefern
# zeitweise kein DNS), weiter zu oeffentlichen Servern. Gilt nur waehrend des Baus.
{ grep '^nameserver' /etc/resolv.conf | head -1
  echo "nameserver 9.9.9.9"; echo "nameserver 1.1.1.1"
  echo "options timeout:3 attempts:3"; } > "$R/etc/resolv.conf"
# ... und wirklich ueber diese Datei fragen (nicht ueber systemd-resolved des Rechners)
cp -p "$R/etc/nsswitch.conf" "$R/etc/nsswitch.conf.bau"
sed -i 's/^hosts:.*/hosts: files dns/' "$R/etc/nsswitch.conf"
printf '#!/bin/sh\nexit 101\n' > "$R/usr/sbin/policy-rc.d"; chmod 755 "$R/usr/sbin/policy-rc.d"
chroot "$R" /bin/sh /tmp/im-chroot.sh 2>&1 | tee "$D/bau-protokoll.txt"
[ "$(tail -1 "$D/bau-protokoll.txt")" = "chroot fertig." ] || { echo "Installation im ISO fehlgeschlagen, siehe bau-protokoll.txt"; exit 1; }
rm -f "$R/usr/sbin/policy-rc.d" "$R/tmp/im-chroot.sh"
rm -f "$W/BOOTIA32.EFI"; [ -f "$R/tmp/BOOTIA32.EFI" ] && mv "$R/tmp/BOOTIA32.EFI" "$W/BOOTIA32.EFI"
rm -f "$R/etc/resolv.conf"; mv "$R/etc/resolv.conf.orig" "$R/etc/resolv.conf" 2>/dev/null || true
mv "$R/etc/nsswitch.conf.bau" "$R/etc/nsswitch.conf"
aufraeumen
# Installer: boskoops eigene Diashow statt der von Linux Mint
sh "$C/iso/diashow/einbauen.sh" "$R/usr/share/ubiquity-slideshow"
# Installer: eingebundene Platten (z. B. die eingebaute „Macintosh SSD“, im Finder angeklickt) vor dem
# Partitionieren selbst aushaengen, statt bei „Aushängen der Partitionen gescheitert“ haengen zu bleiben.
# Laeuft als partman-Schritt beim Start der Partitionierung (init.d) und noch einmal vor dem Schreiben (commit.d),
# jeweils als erster Schritt (00, vor Ubiquitys unmount_busy).
if [ -d "$R/lib/partman/init.d" ] && [ -d "$R/lib/partman/commit.d" ]; then
    install -m 755 "$C/programme/installer/boskoop-installer-aushaengen" "$R/usr/local/sbin/boskoop-installer-aushaengen"
    for d in init.d commit.d; do
        printf '#!/bin/sh\n/usr/local/sbin/boskoop-installer-aushaengen %s\nexit 0\n' "$d" > "$R/lib/partman/$d/00boskoop-aushaengen"
        chmod 755 "$R/lib/partman/$d/00boskoop-aushaengen"
    done
    echo "Installer: haengt eingebundene Platten vor dem Partitionieren aus"
else echo "HINWEIS: /lib/partman fehlt im ISO, Installer haengt eingebundene Platten nicht selbst aus"; fi
# Installer: Knoepfe ohne Uebersetzung bei Ubiquity (Dialog „Erweiterte Funktionen“ zeigte „Cancel“)
if [ -f "$R/usr/share/ubiquity/gtk/stepPartAsk.ui" ] || [ -d "$R/usr/lib/ubiquity" ]; then
    cp "$C/iso/installer-texte.templates" "$R/tmp/installer-texte.templates"
    # wie debconf-loadtemplate (debconf-utils ist in Mint nicht installiert)
    chroot "$R" perl -MDebconf::Db -MDebconf::Template -e \
        'Debconf::Db->load; Debconf::Template->load($ARGV[0], "ubiquity"); Debconf::Db->save' \
        /tmp/installer-texte.templates 2>/dev/null || echo "HINWEIS: Installer-Texte nicht geladen"
    rm -f "$R/tmp/installer-texte.templates"
fi

# MacBooks 2006-2008 (32-Bit-EFI): BOOTIA32.EFI in die EFI-Startpartition des ISOs,
# und nach der Installation GRUB fuer i386-efi einrichten (boskoop-efi32 via ubiquity/success_command)
EXTRA=""; EXTRA_NACH_REPLAY=""; EFI_IM_BAUM=""; SEED=""; SEED_NEU=""
efi32_einbauen() {
    mkdir -p "$W/neu/.disk"
    [ -f "$W/BOOTIA32.EFI" ] || { echo "HINWEIS: BOOTIA32.EFI fehlt, ISO startet nicht auf MacBooks 2006-2008"; return 0; }
    if xorriso -osirrox on -indev "$ISO" -extract /boot/grub/efi.img "$W/efi-alt.img" >/dev/null 2>&1 && [ -s "$W/efi-alt.img" ]; then
        EFI_IM_BAUM=boot/grub/efi.img
    else
        iv=$(xorriso -indev "$ISO" -report_el_torito as_mkisofs 2>/dev/null | \
             sed -n "s/^-append_partition 2 0xef --interval:local_fs:\([0-9]*\)d-\([0-9]*\)d::.*/\1 \2/p" | head -1)
        [ -n "$iv" ] || { echo "HINWEIS: EFI-Startpartition im Mint-ISO nicht gefunden (kein 32-Bit-EFI)"; return 0; }
        set -- $iv
        dd if="$ISO" of="$W/efi-alt.img" bs=512 skip="$1" count=$(( $2 - $1 + 1 )) status=none
    fi
    rm -rf "$W/efi-inhalt"; mkdir -p "$W/efi-inhalt"
    mcopy -s -n -D o -i "$W/efi-alt.img" '::/*' "$W/efi-inhalt/" </dev/null
    kb=$(( $(du -sk "$W/efi-inhalt" | cut -f1) + $(du -k "$W/BOOTIA32.EFI" | cut -f1) + 1024 ))
    rm -f "$W/neu/efi.img"; mkfs.vfat -C -n BOSKOOP "$W/neu/efi.img" "$kb" >/dev/null
    # mtools fragt sonst bei schon vorhandenen Namen nach (unsichtbar, der Bau haengt): -D o/s, keine Eingabe
    mcopy -s -D o -i "$W/neu/efi.img" "$W/efi-inhalt"/* ::/ </dev/null
    mmd -D s -i "$W/neu/efi.img" ::/EFI ::/EFI/BOOT </dev/null 2>/dev/null || true
    mcopy -D o -i "$W/neu/efi.img" "$W/BOOTIA32.EFI" ::/EFI/BOOT/BOOTIA32.EFI </dev/null
    echo "EFI-Startpartition ($kb KB):"; mdir -/ -b -i "$W/neu/efi.img" ::/EFI
    if [ -n "$EFI_IM_BAUM" ]; then mkdir -p "$W/neu/boot/grub"; mv "$W/neu/efi.img" "$W/neu/$EFI_IM_BAUM"
        EXTRA="$EXTRA -map $W/neu/$EFI_IM_BAUM /$EFI_IM_BAUM"
    else EXTRA_NACH_REPLAY="-append_partition 2 0xef $W/neu/efi.img"; fi
    # Auch im ISO-Baum (fuer DVD) und eine Markierung, an der BOOTIA32.EFI den Stick erkennt
    mkdir -p "$W/neu/EFI/boot"; cp "$W/BOOTIA32.EFI" "$W/neu/EFI/boot/bootia32.efi"
    echo "$NAME" > "$W/neu/.disk/boskoop-efi32"
    EXTRA="$EXTRA -map $W/neu/EFI/boot/bootia32.efi /EFI/boot/bootia32.efi -map $W/neu/.disk/boskoop-efi32 /.disk/boskoop-efi32"
    # Installer: nach der Installation boskoop-efi32 starten (tut nur auf 32-Bit-EFI etwas)
    SEED=$(grep -o 'file=/cdrom/[^ ]*\.seed' "$W/grub.cfg" | head -1 | sed 's#^file=/cdrom/##')
    if [ -n "$SEED" ] && xorriso -osirrox on -indev "$ISO" -extract "/$SEED" "$W/seed" >/dev/null 2>&1; then
        mkdir -p "$W/neu/$(dirname "$SEED")"; cp "$W/seed" "$W/neu/$SEED"
        CMD="/usr/local/sbin/boskoop-isight nachinstallieren /target || true; /usr/local/sbin/boskoop-efi32 /target || true; rm -f /target/lib/partman/init.d/00boskoop-aushaengen /target/lib/partman/commit.d/00boskoop-aushaengen /target/usr/local/sbin/boskoop-installer-aushaengen"
        if grep -q 'ubiquity/success_command' "$W/neu/$SEED"; then
            sed -i "s#\(ubiquity/success_command string \)#\1$CMD; #" "$W/neu/$SEED"
        else echo "ubiquity ubiquity/success_command string $CMD" >> "$W/neu/$SEED"; fi
        EXTRA="$EXTRA -map $W/neu/$SEED /$SEED"
        echo "Installer-Befehl: $(grep success_command "$W/neu/$SEED")"
    else
        # Mint 22.3 startet ohne Preseed-Datei: eigene mitgeben und in Schritt 5 in die Startzeilen haengen
        SEED=preseed/boskoop.seed; SEED_NEU=ja
        mkdir -p "$W/neu/preseed"
        echo "ubiquity ubiquity/success_command string /usr/local/sbin/boskoop-isight nachinstallieren /target || true; /usr/local/sbin/boskoop-efi32 /target || true; rm -f /target/lib/partman/init.d/00boskoop-aushaengen /target/lib/partman/commit.d/00boskoop-aushaengen /target/usr/local/sbin/boskoop-installer-aushaengen" > "$W/neu/$SEED"
        EXTRA="$EXTRA -map $W/neu/$SEED /$SEED"
        echo "Installer-Befehl (eigene Preseed-Datei): $(cat "$W/neu/$SEED")"
    fi
}
efi32_einbauen

SCHRITT="== 5/6 System wieder einpacken (dauert am laengsten)"; echo "$SCHRITT"
mkdir -p "$W/neu/casper" "$W/neu/.disk"
# Geraetekennung (machine-id): Pakete legen beim Bau eine an, dann haette jeder installierte Mac dieselbe.
# Leer lassen (nicht loeschen: das hiesse "erster Start"), dann wuerfelt jeder Mac beim Start seine eigene.
rm -f "$R/etc/machine-id" "$R/var/lib/dbus/machine-id" "$R/var/lib/systemd/random-seed" "$R/var/lib/NetworkManager/secret_key"
install -m 444 /dev/null "$R/etc/machine-id"
# Merkliste von preload (welche Programme dieser Rechner oft startet): faengt auf jedem Mac leer an
[ ! -f "$R/var/lib/preload/preload.state" ] || truncate -s 0 "$R/var/lib/preload/preload.state"
if [ -d "$R/var/lib/dbus" ]; then ln -s /etc/machine-id "$R/var/lib/dbus/machine-id"; fi
[ -f "$R/etc/machine-id" ] && [ ! -s "$R/etc/machine-id" ] || { echo "machine-id im ISO ist nicht leer"; exit 1; }
# Nichts vom Rechner, der baut: im chroot antworten dessen Dienste (einmal stand so sein WLAN im ISO). Kennungen von
# Netzen, Netzwerkkarten, Platten und dem Rechner selbst duerfen nirgends vorkommen.
{ nmcli -t -f UUID connection show 2>/dev/null || true
  cat /sys/class/net/*/address /etc/machine-id 2>/dev/null || true
  lsblk -rno UUID,PARTUUID,SERIAL 2>/dev/null | tr ' ' '\n' || true
} | awk 'length($0) >= 12 && !/^00:00:00:00:00:00/ && !/^ff:ff/' | sort -u > "$W/kennungen"
echo "Kennungen dieses Rechners: $(wc -l < "$W/kennungen")"
if [ -s "$W/kennungen" ]; then
    SPUREN=$(cd "$R" && grep -rlaiF -f "$W/kennungen" etc root home opt srv tmp usr/local usr/share/boskoop var 2>/dev/null || true)
    [ -z "$SPUREN" ] || { echo "ABBRUCH: Kennungen dieses Rechners im ISO:"; printf '%s\n' "$SPUREN" | head -20; exit 1; }
fi
# WLAN-Namen koennen Allerweltsworte sein: nur ein Hinweis
nmcli -t -f TYPE,NAME connection show 2>/dev/null | sed -n 's/^802-11-wireless://p' | awk 'length($0) >= 5' > "$W/wlan-namen" || true
if [ -s "$W/wlan-namen" ]; then
    (cd "$R" && grep -rlaF -f "$W/wlan-namen" etc root home var/lib 2>/dev/null) | head -10 | sed 's/^/HINWEIS: WLAN-Name dieses Rechners in /' || true
fi
chroot "$R" dpkg-query -W --showformat='${Package}\t${Version}\n' > "$W/neu/casper/filesystem.manifest"
du -sx --block-size=1 "$R" | cut -f1 > "$W/neu/casper/filesystem.size"
mksquashfs "$R" "$W/neu/casper/filesystem.squashfs" -noappend -comp xz -b 1M -mem 1G
# Der Live-Installer nimmt die ersten zwei Woerter als Namen ("Install boskoop 22.3.3")
sed "s/^Linux Mint/$NAME auf Basis von Linux Mint/" "$W/info" > "$W/neu/.disk/info"
# Startmenue: "boskoop" statt "Linux Mint"
mkdir -p "$W/neu/boot/grub" "$W/neu/isolinux"
for f in boot/grub/grub.cfg boot/grub/loopback.cfg isolinux/live.cfg; do
    if [ -f "$W/$(basename $f)" ]; then
        sed -e "s/Linux Mint 22\\.3 Xfce 64-bit/$NAME (Linux Mint Xfce)/g" -e 's/Start Linux Mint\( \|$\)/Start boskoop\1/' "$W/$(basename $f)" > "$W/neu/$f"
    else cp /dev/null "$W/neu/$f.fehlt"; echo "HINWEIS: $f nicht im ISO"; fi
    # eigene Preseed-Datei an jede Startzeile des Live-Systems haengen (nur einmal)
    if [ -n "$SEED_NEU" ] && [ -s "$W/neu/$f" ]; then
        sed -i "/boot=casper/{/file=\/cdrom\//!s#boot=casper#boot=casper file=/cdrom/$SEED#}" "$W/neu/$f"
        grep -q "file=/cdrom/$SEED" "$W/neu/$f" || echo "HINWEIS: keine Startzeile mit boot=casper in $f"
    fi
    # Alte Broadcom-WLAN-Chips (z. B. BCM4321 im MacBook 2008): die Start-RAM-Disk von Mint laedt sonst
    # ssb/ssb_hcd und haelt den Chip fest, der richtige Treiber wl findet dann kein Geraet ("Kein WLAN-Geraet").
    # Im installierten System sperrt broadcom-sta-dkms ssb schon (/etc/modprobe.d), im Live-System nur so.
    if [ -s "$W/neu/$f" ]; then
        sed -i '/boot=casper/{/modprobe\.blacklist=/!s#boot=casper#boot=casper modprobe.blacklist=ssb,ssb_hcd#}' "$W/neu/$f"
    fi
done
# Live-Stick auf Deutsch (Standard) oder Englisch starten
for f in boot/grub/grub.cfg boot/grub/loopback.cfg; do
    [ -s "$W/neu/$f" ] && python3 -I "$C/iso/startmenue-sprachen.py" "$W/neu/$f"
done
# Live-Stick: Startbild (Pixel-Apfel) als kleines Zusatz-Archiv hinten an die Start-RAM-Disk haengen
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
         boot/grub/grub.cfg boot/grub/loopback.cfg isolinux/live.cfg $EFI_IM_BAUM $SEED $INITRD; do
    [ -f "$W/neu/$f" ] || continue
    sum=$(md5sum "$W/neu/$f" | cut -d' ' -f1)
    if grep -q "  \./$f\$" "$W/neu/md5sum.txt"; then
        sed -i "s#^[0-9a-f]*  \./$f\$#$sum  ./$f#" "$W/neu/md5sum.txt"
    else echo "$sum  ./$f" >> "$W/neu/md5sum.txt"; fi
done

SCHRITT="== 6/6 ISO schreiben"; echo "$SCHRITT"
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
    $EXTRA $STARTBILD $EXTRA_NACH_REPLAY
chown "$BENUTZER": "$OUT"
sha256sum "$OUT" | sed "s#$D/##" > "$OUT.sha256"; chown "$BENUTZER": "$OUT.sha256"
rm -rf "$W"
trap - EXIT
echo
grep HINWEIS "$D/bau-protokoll.txt" || true
echo "32-Bit-EFI (MacBooks 2006-2008): $(xorriso -indev "$OUT" -find /EFI/boot -name bootia32.efi 2>/dev/null | grep -c bootia32)  (soll 1)"
echo "FERTIG: $OUT"
echo "Vor dem Hochladen diese Zeile ans Ende von iso/pruefsummen setzen und nach main bringen (Setzling prüft damit):"
echo "  $(sha256sum "$OUT" | cut -c1-64)  $(basename "$OUT")"
ls -lh "$OUT"
