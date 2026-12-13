#!/bin/sh
# Baut die signierte Paketquelle (fuer GitHub Pages) aus den .deb-Dateien in DEBORDNER nach SEITE.
#   sh paket/quelle-bauen.sh DEBORDNER SEITE
# Der private Signierschluessel muss im gpg-Schluesselbund liegen (GNUPGHOME); SCHLUESSEL=<Fingerabdruck>
# waehlt ihn, sonst der eigene Schluessel aus paket/boskoop-archiv.gpg.
# Ergebnis: SEITE/apt (dists/boskoop/..., pool/main/...), Schluessel, Einrichten-Skript, Startseite,
# boskoop-updates-einschalten.deb (neuestes Paket zum Doppelklicken).
set -e
C=$(cd "$(dirname "$0")/.." && pwd)
DEBS=${1:?DEBORDNER fehlt}; S=${2:?SEITE fehlt}
K=${SCHLUESSEL:-$(gpg --show-keys --with-colons "$C/paket/boskoop-archiv.gpg" 2>/dev/null | awk -F: '/^fpr/{print $10; exit}')}
gpg --list-secret-keys "$K" >/dev/null 2>&1 || { echo "Privater Signierschluessel $K fehlt (GNUPGHOME)."; exit 1; }
rm -rf "$S"; mkdir -p "$S/apt/pool/main" "$S/apt/dists/boskoop/main/binary-amd64"
S=$(cd "$S" && pwd)
# ALTE=ORDNER: vorige Versionen mit in den Pool (zuerst, damit die neuen aus DEBORDNER gewinnen)
if [ -n "${ALTE:-}" ] && [ -d "$ALTE" ]; then find "$ALTE" -maxdepth 1 -name '*.deb' -exec cp {} "$S/apt/pool/main/" \; ; fi
cp "$DEBS"/*.deb "$S/apt/pool/main/"
cd "$S/apt"
apt-ftparchive packages pool > dists/boskoop/main/binary-amd64/Packages
gzip -9nk dists/boskoop/main/binary-amd64/Packages
apt-ftparchive \
    -o APT::FTPArchive::Release::Origin=boskoop \
    -o APT::FTPArchive::Release::Label=boskoop \
    -o APT::FTPArchive::Release::Suite=boskoop \
    -o APT::FTPArchive::Release::Codename=boskoop \
    -o APT::FTPArchive::Release::Architectures=amd64 \
    -o APT::FTPArchive::Release::Components=main \
    -o "APT::FTPArchive::Release::Description=boskoop - Linux fuer alte Macs" \
    release dists/boskoop > dists/boskoop/Release.neu
mv dists/boskoop/Release.neu dists/boskoop/Release
gpg --batch --yes --local-user "$K" --digest-algo SHA512 -abs -o dists/boskoop/Release.gpg dists/boskoop/Release
gpg --batch --yes --local-user "$K" --digest-algo SHA512 --clearsign -o dists/boskoop/InRelease dists/boskoop/Release
cd "$S"
cp "$C/paket/boskoop-archiv.gpg" boskoop-archiv.gpg
cp "$C/paket/einrichten.sh" einrichten.sh
cp "$C/paket/seite.html" index.html
v=$(ls apt/pool/main/boskoop_*.deb | sed -E 's#.*/boskoop_(.*)_amd64\.deb#\1#' | sort -V | tail -1)
sed -i "s#@@VERSION@@#$v#g" index.html
# Zum Herunterladen und Doppelklicken (boskoop 22.3 bis 22.3.2, ganz ohne Terminal): das neueste Paket unter
# festem Namen. Es bringt Schluessel und Paketquelle selbst mit, danach kommen Updates von allein.
cp "apt/pool/main/boskoop_${v}_amd64.deb" boskoop-updates-einschalten.deb
# Setzling: macOS-Programm, das am alten Mac den boskoop-Stick macht (programme/setzling)
sh "$C/programme/setzling/zip-bauen.sh" "$S/Setzling.zip"
touch .nojekyll
echo "Paketquelle gebaut: $S (boskoop $v)"
