#!/bin/sh
# Baut boskoop-microsoft-konten: nur die Teile von evolution-ews, mit denen der Kalender Microsoft-Konten abgleicht.
#   sh paket/fremd/microsoft-konten-bauen.sh [AUSGABE]       (Standard: paket/fremd/debs)
# Das Ubuntu-Paket evolution-ews verlangt das ganze Mailprogramm Evolution (43 MB). Die Abgleich-Module selbst brauchen
# es nicht, nur den Evolution-Data-Server, der in Mint schon steckt. Die Dateien sind unveraendert aus Ubuntu (LGPL-2.1+).
# Wer spaeter Evolution samt evolution-ews installiert, bekommt das volle Paket stattdessen (Conflicts/Replaces).
# Das Ergebnis ist bei jedem Lauf gleich; Pruefsumme danach in paket/fremd/liste eintragen.
set -e
C=$(cd "$(dirname "$0")/../.." && pwd)
A=${1:-$C/paket/fremd/debs}; mkdir -p "$A"; A=$(cd "$A" && pwd)
FASSUNG=3.52.0-1build1
SUMME=bbe366fe040946aac99d9f8a208ad9331df9c8bbe47080d5c5f2b3499ecafb17
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
curl -fsSL --retry 3 -o "$T/ews.deb" "https://archive.ubuntu.com/ubuntu/pool/universe/e/evolution-ews/evolution-ews_${FASSUNG}_amd64.deb"
[ "$(sha256sum < "$T/ews.deb" | cut -c1-64)" = "$SUMME" ] || { echo "FEHLER: evolution-ews hat eine andere Pruefsumme" >&2; exit 1; }
dpkg-deb -x "$T/ews.deb" "$T/x"
for f in lib/evolution-ews/libevolution-microsoft365.so lib/evolution-data-server/registry-modules/module-microsoft365-backend.so \
         lib/evolution-data-server/calendar-backends/libecalbackendmicrosoft365.so \
         lib/evolution-data-server/addressbook-backends/libebookbackendmicrosoft365.so; do
    install -Dm 644 "$T/x/usr/$f" "$T/r/usr/$f"
done
# Uebersetzt Microsofts Namen fuer Zeitzonen
install -Dm 644 "$T/x/usr/share/evolution-data-server/ews/windowsZones.xml" "$T/r/usr/share/evolution-data-server/ews/windowsZones.xml"
install -Dm 644 "$T/x/usr/share/doc/evolution-ews/copyright" "$T/r/usr/share/doc/boskoop-microsoft-konten/copyright"
mkdir -p "$T/r/DEBIAN"
cat > "$T/r/DEBIAN/control" <<EOT
Package: boskoop-microsoft-konten
Version: 3.52.0+boskoop1
Architecture: amd64
Maintainer: miccitant <15572973+miccitant@users.noreply.github.com>
Installed-Size: $(du -sk "$T/r/usr" | cut -f1)
Depends: evolution-data-server (>= 3.52), evolution-data-server (<< 3.53), libc6, libglib2.0-0t64, libjson-glib-1.0-0, libsoup-3.0-0, libxml2
Conflicts: evolution-ews
Replaces: evolution-ews
Section: gnome
Priority: optional
Homepage: https://gitlab.gnome.org/GNOME/evolution-ews
Description: Microsoft-Konten (Outlook, Office 365) im boskoop-Kalender
 Nur die Abgleich-Module aus evolution-ews $FASSUNG von Ubuntu, ohne das Mailprogramm Evolution.
EOT
(cd "$T/r" && find usr -type f | LC_ALL=C sort | xargs md5sum) > "$T/r/DEBIAN/md5sums"
SOURCE_DATE_EPOCH=1711929600; export SOURCE_DATE_EPOCH
find "$T/r" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group -Zxz --build "$T/r" "$A/boskoop-microsoft-konten_3.52.0+boskoop1_amd64.deb" >/dev/null
sha256sum "$A/boskoop-microsoft-konten_3.52.0+boskoop1_amd64.deb"
