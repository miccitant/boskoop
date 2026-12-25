#!/bin/sh
# Laeuft INNERHALB des entpackten Mint-Systems (chroot) waehrend iso-bauen.sh.
set -e
export DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8
# Den Benutzer des Bau-Rechners gibt es im ISO nicht: einrichten.sh-Skripte sollen ihn nicht suchen
unset SUDO_USER SUDO_UID SUDO_GID SUDO_COMMAND
# Eigene Konfigurationsdateien (mbpfan, zramswap ...) behalten, ohne nachzufragen
# Downloads bei kurzen Netz- oder DNS-Aussetzern wiederholen
printf 'Dpkg::Options { "--force-confdef"; "--force-confold"; };\nAcquire::Retries "5";\n' > /etc/apt/apt.conf.d/99-eigene-konfig
ZULETZT="Start"
trap 'echo "FEHLER im chroot bei: $ZULETZT"' EXIT
# Netzwerk-Schritt bis zu 4-mal versuchen (15, 30, 45 s Pause), z. B. wenn der Router kurz kein DNS liefert
netz() {
    i=1
    while ! "$@"; do
        [ $i -ge 4 ] && return 1
        echo "Netzwerk-Fehler, Versuch $((i+1)) in $((i*15)) s: $*"
        sleep $((i*15)); i=$((i+1))
    done
}

ZULETZT='Paketquellen: Touchegg- und KeePassXC-PPA'
# Paketquellen: Touchegg- und KeePassXC-PPA
netz apt-get update
netz apt-get install -y software-properties-common gpg curl
netz add-apt-repository -y ppa:touchegg/stable || echo "HINWEIS: PPA touchegg/stable nicht hinzugefuegt"
netz add-apt-repository -y ppa:phoerious/keepassxc || echo "HINWEIS: PPA phoerious/keepassxc nicht hinzugefuegt"
netz apt-get update

ZULETZT='Programme unseres Setups'
# Programme unseres Setups
apt-get install -y --no-install-recommends \
    plank touchegg xfdashboard keepassxc mbpfan gamemode zram-tools ufw \
    fonts-inter fonts-jetbrains-mono \
    xfce4-appmenu-plugin appmenu-gtk3-module appmenu-gtk2-module appmenu-registrar \
    libdbusmenu-glib4 libdbusmenu-gtk3-4 libdbusmenu-qt5-2 \
    python3-dbus python3-tk python3-venv python3-gi libgirepository-2.0-0 gir1.2-ayatanaappindicator3-0.1 gir1.2-wnck-3.0 \
    libnotify-bin zenity input-utils libinput-tools acl wmctrl flatpak lm-sensors
# Bildschirmsperre: xfce4-screensaver (boskoop-sperren, Sperrbild sofort, Bildschirmschoner „Alte Sorten“).
# light-locker bleibt installiert (Mint-Metapaket), startet aber nicht mehr, sonst streiten sich zwei Sperren.
apt-get install -y --no-install-recommends xfce4-screensaver
# Live-Sitzung auch auf Deutsch (Startmenue-Eintrag "Deutsch" setzt locale=de_DE.UTF-8)
apt-get install -y language-pack-de language-pack-gnome-de || echo "HINWEIS: deutsche Sprachpakete fehlen"
locale-gen de_DE.UTF-8 de_AT.UTF-8 de_CH.UTF-8 >/dev/null 2>&1 || true
L=/etc/xdg/autostart/light-locker.desktop
if [ -f "$L" ] && ! grep -q '^Hidden=true' "$L"; then echo 'Hidden=true' >> "$L"; fi
ZULETZT='Mac-Extras: iPhone-Zugriff; Uebersicht (Leertaste) zeigt PDFs, Filme u'
# Mac-Extras: iPhone-Zugriff; Uebersicht (Leertaste) zeigt PDFs, Filme und Musik; Spotlight sucht mit plocate
apt-get install -y gvfs-backends gvfs-fuse libimobiledevice-utils ifuse
apt-get install -y --no-install-recommends gir1.2-poppler-0.18 gir1.2-gst-plugins-base-1.0 gstreamer1.0-gtk3 \
    plocate xfce4-screenshooter || echo "HINWEIS: Pakete fuer Uebersicht/Spotlight unvollstaendig"
ZULETZT='Umzugsassistent: Mac-Laufwerke (HFS+, APFS) und Time Machine lesen, HE'
# Umzugsassistent: Mac-Laufwerke (HFS+, APFS) und Time Machine lesen, HEIC-Fotos anzeigen
apt-get install -y hfsprogs tmfs heif-gdk-pixbuf heif-thumbnailer libheif-examples || echo "HINWEIS: Pakete fuer den Umzugsassistenten unvollstaendig"
ZULETZT='Aeltere Macs mit Festplatte: Programme vorladen (startet nur bei HDD)'
# Aeltere Macs mit Festplatte: Programme vorladen (startet nur bei HDD)
apt-get install -y preload
ZULETZT='Toshy braucht diese Bibliotheken zur Laufzeit (die Python-Umgebung lie'
# Toshy braucht diese Bibliotheken zur Laufzeit (die Python-Umgebung liegt schon in /etc/skel)
apt-get install -y --no-install-recommends libcairo2 libdbus-1-3 libxkbcommon0 libsystemd0 || true

ZULETZT='WLAN-Treiber fuer aeltere MacBooks (Broadcom BCM43xx), fuer jeden inst'
# WLAN-Treiber fuer aeltere MacBooks (Broadcom BCM43xx), fuer jeden installierten Kernel bauen
KV=$(ls /lib/modules | sort -V | tail -1)
apt-get install -y "linux-headers-$KV" broadcom-sta-dkms || echo "HINWEIS: Broadcom-Paket nicht installiert"
ZULETZT='APFS-Treiber (nur lesen) fuer neuere Mac-Festplatten'
# APFS-Treiber (nur lesen) fuer neuere Mac-Festplatten
# die neuere Fassung aus paket/fremd (die aus Ubuntu 24.04 baut ab Linux 7.0 nicht mehr), sonst die von Ubuntu
A=$(ls /tmp/debs/apfs-dkms_*.deb 2>/dev/null | sort -V | tail -1)
apt-get install -y ${A:-apfs-dkms} || echo "HINWEIS: apfs-dkms nicht installiert"
dkms autoinstall -k "$KV" || true
if ls /lib/modules/"$KV"/updates/dkms/apfs.ko* >/dev/null 2>&1; then echo "APFS-Treiber fuer $KV gebaut."
else echo "HINWEIS: APFS-Treiber NICHT gebaut (Mac-Festplatten mit APFS nicht lesbar)"; dpkg --configure -a || true; fi
ZULETZT='Flatpak 1.18 (neue Flathub-Programme verlangen mindestens 1.16)'
# Flatpak 1.18 aus paket/fremd (offizielle Flatpak-PPA): noble hat 1.14, neue Flathub-Programme verlangen 1.16
F=$(ls /tmp/debs/flatpak_1.18*.deb 2>/dev/null | tail -1)
if [ -n "$F" ]; then
    apt-get install -y /tmp/debs/bubblewrap_0.1[0-9]*.deb /tmp/debs/libflatpak0_1.18*.deb "$F" \
        /tmp/debs/gir1.2-flatpak-1.0_1.18*.deb || echo "HINWEIS: Flatpak 1.18 nicht installiert"
fi
flatpak --version || true
ZULETZT='Neuere MacBooks (2015, BCM43602) nutzen den Kernel-Treiber brcmfmac: F'
# Neuere MacBooks (2015, BCM43602) nutzen den Kernel-Treiber brcmfmac: Firmware sicherstellen
apt-get install -y linux-firmware-broadcom-wireless 2>/dev/null || true
ls /lib/firmware/brcm/brcmfmac43602-pcie.bin* >/dev/null 2>&1 && echo "Firmware fuer BCM43602 vorhanden." || echo "HINWEIS: BCM43602-Firmware fehlt"
ls /lib/modules/"$KV"/updates/dkms/wl.ko* >/dev/null 2>&1 && echo "Broadcom-WLAN-Treiber fuer $KV gebaut." || echo "HINWEIS: Broadcom-Treiber NICHT gebaut"

ZULETZT='Prism Launcher (Minecraft) und Touche (Gesten-Einstellungen) systemwei'
# Prism Launcher (Minecraft) und Touche (Gesten-Einstellungen) systemweit
netz flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo || echo "HINWEIS: Flathub nicht erreichbar"
netz flatpak install -y --noninteractive --system flathub org.prismlauncher.PrismLauncher com.github.joseexposito.touche org.localsend.localsend_app || \
    echo "HINWEIS: Flatpaks nicht installiert"

ZULETZT='Eigene Pakete: Trackpad-Treiber mit langsamerem Scrollen, Thunar mit b'
# Eigene Pakete: Trackpad-Treiber mit langsamerem Scrollen, Thunar mit blassen versteckten Dateien, Dock mit Stapeln.
# Nicht festgehalten: ersetzt ein Update sie, baut die boskoop-Wache die neue Version gleich wieder an.
# Zuerst boskoop selbst (eigene Programme, Paketquelle fuer Updates); apt holt fehlende Abhaengigkeiten
apt-get install -y /tmp/debs/boskoop_*.deb || echo "HINWEIS: Paket boskoop nicht installiert"
dpkg -s boskoop >/dev/null 2>&1 && echo "boskoop-Paket: $(dpkg-query -W -f='${Version}' boskoop)"
neu=""
for d in /tmp/debs/*.deb; do
    [ "$(dpkg-deb -f "$d" Package)" = boskoop ] && continue
    p=$(dpkg-deb -f "$d" Package); dpkg -s "$p" >/dev/null 2>&1 && neu="$neu $d"
done
dpkg -i $neu || echo "HINWEIS: eigene Pakete (Trackpad, Thunar, Dock, Menue) nicht installiert"
dpkg -s xserver-xorg-input-libinput | grep -q '+langsam' || echo "HINWEIS: Trackpad-Treiber ist nicht der langsame"
dpkg -s plank | grep -q '+stapel' || echo "HINWEIS: Dock ohne Stapel (plank-stapel nicht installiert)"
dpkg -s xfwm4 | grep -q '+genie' || echo "HINWEIS: Fenstermanager ohne Genie-Effekt (fenster-genie nicht installiert)"
dpkg -s xfce4-appmenu-plugin | grep -q '+fest' || echo "HINWEIS: Menue oben ohne Absturz-Korrektur (appmenu-fest nicht installiert)"
dpkg -s xfdesktop4 | grep -q '+klick' || echo "HINWEIS: Schreibtisch ohne Klick wie am Mac (schreibtisch-klick nicht installiert)"
dpkg -s xfce4-appfinder | grep -q '+sofort' || echo "HINWEIS: Obstkorb geht langsam auf (obstkorb-sofort nicht installiert)"
dpkg -s libinput10 | grep -q '+tippen' || echo "HINWEIS: Tippen unten am Trackpad klickt nicht (tippen-ueberall nicht installiert)"
ZULETZT='MacBooks 2006-2008 haben nur 32-Bit-EFI: GRUB fuer i386-efi bereitlege'
# MacBooks 2006-2008 haben nur 32-Bit-EFI: GRUB fuer i386-efi bereitlegen
# - grub-efi-ia32-bin im System (fuer den Start-Stick und boskoop-efi32)
# - als Reserve die .deb, falls der Installer das Paket im neuen System weglaesst
apt-get install -y --no-install-recommends grub-efi-ia32-bin mtools
mkdir -p /usr/share/boskoop/efi32
GV=$(dpkg-query -W -f='${Version}' grub-efi-ia32-bin)   # gleiche Version wie grub-common im System
( cd /usr/share/boskoop/efi32 && apt-get download "grub-efi-ia32-bin=$GV" ) || echo "HINWEIS: grub-efi-ia32-bin.deb nicht geladen (Reserve fuer boskoop-efi32)"
ZULETZT='Bildschirmzeit: Tuxsitter (Kinderschutz) vorinstalliert'
# Bildschirmzeit: Tuxsitter (github.com/chpusch/tuxsitter, GPL) vorinstalliert, damit Eltern in den
# Systemeinstellungen > Bildschirmzeit gleich Zeiten und Filter festlegen koennen. Tut nichts, solange kein
# Kind eingetragen ist (kein Filter, keine Browser-Regeln; die Zeitanzeige bleibt versteckt).
# boskoop-Fassung mit Abdeckschirm aus paket/fremd (Zeit um: Schirm statt Abmelden, Spiel kann noch gespeichert
# werden); fehlt sie, das offizielle 0.4.4 mit fester Pruefsumme. Neuere Versionen meldet Tuxsitter selbst.
T=$(ls /tmp/debs/tuxsitter_*.deb 2>/dev/null | sort -V | tail -1)
TUX=0.4.4; TUXSHA=f571ad1b5eb001598269e39129d552527bf9e156c6e8264900bd4c3b61aeb712
if [ -z "$T" ] && netz curl -fsSL -o /tmp/tuxsitter.deb "https://github.com/chpusch/tuxsitter/releases/download/v$TUX/tuxsitter_${TUX}_all.deb" \
   && echo "$TUXSHA  /tmp/tuxsitter.deb" | sha256sum -c -; then T=/tmp/tuxsitter.deb; fi
if [ -n "$T" ] && netz apt-get install -y "$T"; then
    # im chroot startet postinst die Dienste nicht (kein laufendes systemd): hier fest einschalten
    systemctl enable tuxsitter.service tuxsitter-dns.service || echo "HINWEIS: Tuxsitter-Dienste nicht eingeschaltet"
else echo "HINWEIS: Tuxsitter nicht installiert (Bildschirmzeit ohne Zeiten und Filter)"; fi
rm -f /tmp/tuxsitter.deb

ZULETZT='Startdatei BOOTIA32.EFI fuer den Stick: sucht das boskoop-ISO und zeig'
# Startdatei BOOTIA32.EFI fuer den Stick: sucht das boskoop-ISO und zeigt dessen normales Startmenue
# (alle GRUB-Module eingebaut, sonst meldet "search" fehlende Dateisystem-Module)
cat > /tmp/efi32-grub.cfg <<'EOT'
search --no-floppy --set=root --file /.disk/boskoop-efi32
if [ -z "$root" ]; then echo "boskoop-Stick nicht gefunden"; sleep 10; fi
configfile ($root)/boot/grub/grub.cfg
EOT
grub-mkstandalone -O i386-efi -o /tmp/BOOTIA32.EFI \
    --fonts="unicode" --locales="" --themes="" \
    "boot/grub/grub.cfg=/tmp/efi32-grub.cfg" && echo "BOOTIA32.EFI gebaut." || echo "HINWEIS: BOOTIA32.EFI nicht gebaut"

ZULETZT='Startbildschirm: Pixel-Apfel beim Hoch- und Herunterfahren (der Instal'
# Startbildschirm: Pixel-Apfel beim Hoch- und Herunterfahren (der Installer baut die Start-RAM-Disk neu)
T=/usr/share/plymouth/themes/boskoop/boskoop.plymouth
if [ -f "$T" ]; then
    update-alternatives --install /usr/share/plymouth/themes/default.plymouth default.plymouth "$T" 150
    update-alternatives --set default.plymouth "$T"
    [ -e "/boot/initrd.img-$KV" ] && update-initramfs -u -k "$KV" || true
else echo "HINWEIS: boskoop-Startbild fehlt"; fi

ZULETZT='Eigene Hintergrundbilder; Mint- und Xfce-Bilder weg (auch nach Updates'
# Eigene Hintergrundbilder; Mint- und Xfce-Bilder weg (auch nach Updates), Standardbild am Anmeldebildschirm
sh /usr/share/boskoop/hintergruende/quelle/einrichten.sh || echo "HINWEIS: Hintergrundbilder nicht eingerichtet"
rm -rf /usr/share/boskoop/hintergruende/quelle/bilder

ZULETZT='Mac-Programme: Vorschau, PDF-Seiten, Unterschreiben, Fotos, Mail/Kalen'
# Mac-Programme: Vorschau, PDF-Seiten, Unterschreiben, Fotos, Mail/Kalender/Kontakte, iCloud, Mac-Namen
sh /usr/share/boskoop/mac-programme/quelle/einrichten.sh || echo "HINWEIS: Mac-Programme nicht vollstaendig eingerichtet"
ZULETZT='Mac-Lieblinge: Uhr als Genmon (Klick oeffnet die Mitteilungszentrale),'
# Mac-Lieblinge: Uhr als Genmon (Klick oeffnet die Mitteilungszentrale), Tonausgabe waehlen, Diktieren (Vosk + Sprachmodelle)
apt-get install -y --no-install-recommends xfce4-genmon-plugin pavucontrol python3-pip python3-cffi python3-requests \
    python3-tqdm python3-srt python3-websockets pulseaudio-utils || echo "HINWEIS: Pakete fuer die Mac-Lieblinge unvollstaendig"
sh /usr/share/boskoop/mac-lieblinge/diktat-einrichten.sh / || echo "HINWEIS: Diktieren nicht eingerichtet"
ZULETZT='Finder-Extras: Archive per Doppelklick auspacken, Komprimieren, Objekt'
# Finder-Extras: Archive per Doppelklick auspacken, Komprimieren, Objektanzahl als Ordnergroesse
sh /usr/share/boskoop/finder-extras/quelle/einrichten.sh || echo "HINWEIS: Finder-Extras nicht vollstaendig eingerichtet"
ZULETZT='Papierkorb im Dock: Plank-Texte auf Deutsch (der Papierkorb selbst kom'
# Papierkorb im Dock: Plank-Texte auf Deutsch (der Papierkorb selbst kommt ueber das Dock der neuen Konten)
sh /usr/share/boskoop/papierkorb/quelle/einrichten.sh || echo "HINWEIS: Papierkorb-Texte nicht eingerichtet"
ZULETZT='Pixel-Symbole: eigene Symbole fuer Mac-Programme, Ordner und Papierkor'
# Pixel-Symbole: eigene Symbole fuer Mac-Programme, Ordner und Papierkorb, in jeder Groesse gleich
sh /usr/share/boskoop/pixel-symbole/quelle/einrichten.sh || echo "HINWEIS: Pixel-Symbole nicht eingerichtet"

ZULETZT='Dock wie am Mac: nur Programme, die es im System wirklich gibt (Mac-Na'
# Dock wie am Mac: nur Programme, die es im System wirklich gibt (Mac-Namen aus /usr/local zuerst),
# ganz rechts der Papierkorb. Gilt fuer neue Konten und die Live-Sitzung.
# Mints eigener Willkommensbildschirm: boskoop hat die Willkommenstour, also in Menues und
# Spotlight ausblenden (Kopie in /usr/local/share geht vor, das Mint-Paket bleibt unveraendert)
for f in mintwelcome.desktop; do
    [ -f /usr/share/applications/$f ] || continue
    mkdir -p /usr/local/share/applications
    grep -v '^NoDisplay=' /usr/share/applications/$f | sed '/^\[Desktop Entry\]/a NoDisplay=true' > /usr/local/share/applications/$f
done
rm -f /etc/xdg/autostart/mintwelcome.desktop /etc/skel/.config/autostart/mintwelcome.desktop
L=/etc/skel/.config/plank/dock1/launchers
mkdir -p "$L"; rm -f "$L"/*.dockitem
ITEMS=""
dock() {   # dock NAME DESKTOP-DATEI [WEITERE ...]: erste vorhandene nehmen
    n=$1; shift
    for d in "$@"; do
        for f in "/usr/local/share/applications/$d" "/usr/share/applications/$d" "/var/lib/flatpak/exports/share/applications/$d"; do
            if [ -f "$f" ]; then
                printf '[PlankDockItemPreferences]\nLauncher=file://%s\n' "$f" > "$L/$n.dockitem"
                ITEMS="$ITEMS, '$n.dockitem'"; return 0
            fi
        done
    done
    echo "HINWEIS: Dock ohne $n (Programm fehlt)"
}
dock thunar thunar.desktop
dock boskoop-programme boskoop-programme.desktop
dock firefox firefox.desktop
dock mail thunderbird.desktop
dock kalender boskoop-kalender.desktop
dock fotos org.gnome.Shotwell.desktop shotwell.desktop
dock appstore boskoop-appstore.desktop mintinstall.desktop
dock keepassxc org.keepassxc.KeePassXC.desktop
dock prismlauncher org.prismlauncher.PrismLauncher.desktop
dock xfce4-terminal xfce4-terminal.desktop
dock boskoop-einstellungen boskoop-einstellungen.desktop xfce-settings-manager.desktop
printf '[PlankDockItemPreferences]\nLauncher=docklet://trash\n' > "$L/trash.dockitem"
ITEMS="${ITEMS#, }, 'trash.dockitem'"
sed -i "s|^dock-items=.*|dock-items=[$ITEMS]|" /etc/dconf/db/local.d/10-boskoop
echo "Dock: $(grep '^dock-items=' /etc/dconf/db/local.d/10-boskoop)"

ZULETZT='Dienste'
# Dienste
systemctl enable mac-tastatur.service akku-limit.service mbpfan.service touchegg.service ufw.service 2>/dev/null || true
systemctl enable leise.service leise-resume.service leise-spiel.path boskoop-anpassen.service earlyoom.service 2>/dev/null || true
systemctl enable boskoop-wache.timer 2>/dev/null || true
sed -i 's/^ENABLED=no/ENABLED=yes/' /etc/ufw/ufw.conf
ZULETZT='Datenschutz ab Werk und schneller Start'
# Keine Telemetrie in Firefox/Chrome, Werbeblocker an, Start wartet nicht aufs Netzwerk
if [ -x /usr/local/sbin/boskoop-pflege ]; then
    /usr/local/sbin/boskoop-pflege telemetrie aus >/dev/null || echo "HINWEIS: Telemetrie nicht ausgeschaltet"
    /usr/local/sbin/boskoop-pflege werbeblocker an >/dev/null || echo "HINWEIS: Werbeblocker nicht eingeschaltet"
    /usr/local/sbin/boskoop-pflege schnellstart >/dev/null || true
fi
ZULETZT='LocalSend (AirDrop-Ersatz) im Heimnetz erlauben'
# LocalSend (AirDrop-Ersatz) nur aus dem Heimnetz erlauben (wie die iPhone-Seite der Brieftaube)
for netz in 192.168.0.0/16 172.16.0.0/12 10.0.0.0/8; do
    ufw allow from "$netz" to any port 53317 comment 'boskoop Brieftaube' >/dev/null 2>&1 || \
        sed -i "/^COMMIT/i -A ufw-user-input -p tcp --dport 53317 -s $netz -j ACCEPT\\n-A ufw-user-input -p udp --dport 53317 -s $netz -j ACCEPT" /etc/ufw/user.rules
    # KDE Connect (iPhone/Android) ebenfalls nur aus dem Heimnetz
    ufw allow from "$netz" to any port 1714:1764 proto udp comment 'boskoop KDE Connect' >/dev/null 2>&1 || \
        sed -i "/^COMMIT/i -A ufw-user-input -p udp -m multiport --dports 1714:1764 -s $netz -j ACCEPT" /etc/ufw/user.rules
    ufw allow from "$netz" to any port 1714:1764 proto tcp comment 'boskoop KDE Connect' >/dev/null 2>&1 || \
        sed -i "/^COMMIT/i -A ufw-user-input -p tcp -m multiport --dports 1714:1764 -s $netz -j ACCEPT" /etc/ufw/user.rules
done
ZULETZT='Einmachglas: Timeshift unter eigenem Namen im Menue (Kopie in /usr/local,'
# Einmachglas (Datensicherung wie Time Machine): Timeshift unter eigenem Namen im Menue (Kopie in /usr/local, Updates lassen sie in Ruhe)
if [ -f /usr/share/applications/timeshift-gtk.desktop ]; then
    mkdir -p /usr/local/share/applications
    sed -E -e '/^(Name|GenericName|Comment|Keywords)(\[[^]]*\])?=/d' \
        -e 's/^\[Desktop Entry\]$/[Desktop Entry]\nName=Preserves\nName[de]=Einmachglas\nGenericName=Backup (Timeshift)\nGenericName[de]=Datensicherung (Timeshift)\nComment=Make backups and go back to an earlier state\nComment[de]=Sicherungen anlegen und zu einem früheren Stand zurückkehren\nKeywords=Timeshift;Time Machine;Einmachglas;Preserves;Backup;Restore;Sicherung;Datensicherung;Wiederherstellen;/' \
        /usr/share/applications/timeshift-gtk.desktop > /usr/local/share/applications/timeshift-gtk.desktop
fi
dconf update
glib-compile-schemas /usr/share/glib-2.0/schemas
gtk-update-icon-cache -f /usr/share/icons/WhiteSur 2>/dev/null || true
gtk-update-icon-cache -f /usr/share/icons/hicolor 2>/dev/null || true
gtk-update-icon-cache -f /usr/share/icons/WhiteSur-dark 2>/dev/null || true
for t in boskoop-feinschliff boskoop-feinschliff-dark; do      # zweiter Symbolsatz zur Wahl
    [ -d "/usr/share/icons/$t" ] && gtk-update-icon-cache -f "/usr/share/icons/$t" 2>/dev/null || true
done

ZULETZT='Live-Stick: Abzieh-Hinweis beim Neustart auch auf Deutsch'
# Live-Stick: Abzieh-Hinweis beim Neustart auch auf Deutsch (casper hat dafuer keine Uebersetzung)
if [ -f /usr/sbin/casper-stop ] || [ -f /sbin/casper-stop ]; then
    CS=$(ls /usr/sbin/casper-stop /sbin/casper-stop 2>/dev/null | head -1)
    sed -i -e 's|MSG="Please remove the installation medium, then press ENTER: "|MSG="Bitte den USB-Stick abziehen, dann Eingabetaste drücken. / Please remove the USB stick, then press ENTER. "|' \
           -e 's|MSG_FALLBACK="Please remove the installation medium, then reboot."|MSG_FALLBACK="Bitte den USB-Stick abziehen und neu starten. / Please remove the USB stick, then reboot."|' "$CS"
    grep -q 'USB-Stick abziehen' "$CS" || echo "HINWEIS: casper-stop-Hinweis nicht uebersetzt"
fi

ZULETZT='Aufraeumen'
# Aufraeumen
apt-get clean
rm -f /etc/apt/apt.conf.d/99-eigene-konfig
rm -rf /var/lib/apt/lists/* /root/.bash_history
find /tmp -mindepth 1 ! -name BOOTIA32.EFI -delete
trap - EXIT
echo "chroot fertig."
