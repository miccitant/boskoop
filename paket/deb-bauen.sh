#!/bin/sh
# Baut das Paket boskoop_<version>_amd64.deb nach AUSGABE (Standard: build/debs).
#   sh paket/deb-bauen.sh [AUSGABE]
# Version: paket/version + Anzahl der Commits (steigt mit jedem Commit, z. B. 22.3.3+412);
# PAKET_VERSION=... setzt sie fest. Was ins Paket kommt: paket/inhalt.sh
# Was die Aktualisierungsverwaltung zum Update anzeigt: paket/neu/*.txt (paket/neuigkeiten.py)
set -e
C=$(cd "$(dirname "$0")/.." && pwd)
A=${1:-$C/build/debs}
mkdir -p "$A"; A=$(cd "$A" && pwd)
V=${PAKET_VERSION:-$(cat "$C/paket/version")+$(git -C "$C" rev-list --count HEAD 2>/dev/null || echo 0)}
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
sh "$C/paket/inhalt.sh" "$T/root"
# Was in welcher Fassung neu war, fuer den Update-Verlauf (Systemeinstellungen > Softwareupdate). Fehlt es, zeigt
# der Verlauf nur die Versionen.
mkdir -p "$T/root/usr/share/boskoop"
python3 "$C/paket/neuigkeiten.py" --alle "$C" > "$T/neuigkeiten.json" &&
    install -m 644 "$T/neuigkeiten.json" "$T/root/usr/share/boskoop/neuigkeiten.json"
D=$T/root/DEBIAN
mkdir -p "$D"
install -m 755 "$C/paket/postinst" "$D/postinst"
install -m 755 "$C/paket/prerm" "$D/prerm"
groesse=$(du -sk "$T/root" | cut -f1)
cat > "$D/control" <<EOT
Package: boskoop
Version: $V
Architecture: amd64
Maintainer: miccitant <15572973+miccitant@users.noreply.github.com>
Installed-Size: $groesse
Depends: earlyoom, python3, python3-gi, python3-gi-cairo, ffmpeg, gir1.2-gtk-3.0, gir1.2-wnck-3.0, curl, libc6, libglib2.0-0t64, libgtk-3-0t64, libx11-6, libxi6, libxrandr2, libxcomposite1, libxrender1, libxft2, libxdamage1, libxtst6, libatspi2.0-0t64, libcairo2, libpolkit-agent-1-0, libpolkit-gobject-1-0, libxfixes3, libxext6, libxpresent1, libgdk-pixbuf-2.0-0, x11-utils, pulseaudio-utils, libpulse0, libpulse-mainloop-glib0, libnm0, libxfce4panel-2.0-4, gir1.2-poppler-0.18, gir1.2-webkit2-4.1, python3-pikepdf, python3-pil, tesseract-ocr, tesseract-ocr-deu, tesseract-ocr-eng, gir1.2-gstreamer-1.0, gir1.2-gst-plugins-base-1.0, gstreamer1.0-plugins-good, gstreamer1.0-gtk3, libmpv2, wmctrl, xclip, squashfs-tools, evolution-data-server, gir1.2-edataserver-1.2, gir1.2-edataserverui-1.2, gir1.2-ecal-2.0, gir1.2-ebook-1.2, gir1.2-ebookcontacts-1.2, gir1.2-ical-3.0
Recommends: gir1.2-secret-1, gstreamer1.0-plugins-bad, gstreamer1.0-pulseaudio, 7zip | p7zip-full, heif-gdk-pixbuf, libheif-examples, zenity, orca, onboard, speech-dispatcher, speech-dispatcher-pico, speech-dispatcher-espeak-ng, gnome-online-accounts-gtk, boskoop-microsoft-konten, blueferry-backend
Section: misc
Priority: optional
Homepage: https://github.com/miccitant/boskoop
EOT
# Beschreibung = was ist neu (paket/neu/*.txt): die Aktualisierungsverwaltung zeigt die erste Zeile in der
# Liste und den Rest im Reiter "Informationen". Siehe paket/neuigkeiten.py.
python3 "$C/paket/neuigkeiten.py" "$V" "$C" > "$T/beschreibung" 2>/dev/null || cat > "$T/beschreibung" <<EOT
Description: boskoop: Linux für alte Macs
 Apfelmenü, Systemeinstellungen, Willkommenstour, Lupe, Vogelperspektive,
 Kontrollzentrum, Energiemodus, Akku-Limit und alles Weitere, was boskoop ausmacht.
 Deine eigenen Einstellungen bleiben bei jedem Update, wie sie sind.
EOT
cat "$T/beschreibung" >> "$D/control"
# keine conffiles: boskoops Dateien in /etc (Dienste, Autostarts, Regeln) bringt jedes Update ohne Rueckfrage
# auf den neuen Stand. Was man selbst aendern darf (leise.conf, wache.conf), legt postinst nur an.
(cd "$T/root" && find . -path ./DEBIAN -prune -o -type f -print | sed 's#^\./##' | LC_ALL=C sort | \
    while IFS= read -r f; do md5sum "$f"; done) > "$D/md5sums"
rm -f "$A"/boskoop_*.deb
dpkg-deb --root-owner-group -Zxz --build "$T/root" "$A/boskoop_${V}_amd64.deb" >/dev/null
echo "Gebaut: $A/boskoop_${V}_amd64.deb ($(du -h "$A/boskoop_${V}_amd64.deb" | cut -f1))"
