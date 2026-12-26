#!/bin/sh
# Baut die signierte Paketquelle (fuer GitHub Pages) nach SEITE, mit den eben gebauten .deb-Dateien aus NEU...
#   sh paket/quelle-bauen.sh SEITE NEU [NEU ...]
# Zwei Suites im selben Pool (siehe paket/freigabe.py und paket/freigabe): "boskoop-vorab" bekommt alles Neue
# sofort, "boskoop" (alle) erst nach ein paar Tagen. Was schon veroeffentlicht ist, holt freigabe.py aus der
# veroeffentlichten Quelle (geprueft wie apt).
# Der private Signierschluessel muss im gpg-Schluesselbund liegen (GNUPGHOME); SCHLUESSEL=<Fingerabdruck>
# waehlt ihn, sonst der eigene Schluessel aus paket/boskoop-archiv.gpg.
# Ergebnis: SEITE/apt (dists/boskoop, dists/boskoop-vorab, pool/main), freigabe.json/.txt, Schluessel,
# Einrichten-Skript, Startseite, boskoop-updates-einschalten.deb (Paket, das alle bekommen, zum Doppelklicken).
set -e
C=$(cd "$(dirname "$0")/.." && pwd)
S=${1:?SEITE fehlt}; shift
[ $# -gt 0 ] || { echo "NEU (Ordner mit .deb-Dateien) fehlt"; exit 1; }
K=${SCHLUESSEL:-$(gpg --show-keys --with-colons "$C/paket/boskoop-archiv.gpg" 2>/dev/null | awk -F: '/^fpr/{print $10; exit}')}
gpg --list-secret-keys "$K" >/dev/null 2>&1 || { echo "Privater Signierschluessel $K fehlt (GNUPGHOME)."; exit 1; }
rm -rf "$S"; mkdir -p "$S"
S=$(cd "$S" && pwd)
python3 "$C/paket/freigabe.py" bauen "$S" "$@"
cd "$S/apt"
for suite in boskoop boskoop-vorab; do
    case $suite in
        boskoop) text="boskoop - Linux fuer alte Macs" ;;
        *) text="boskoop - Vorab-Updates (zuerst zum Testen, nach ein paar Tagen fuer alle)" ;;
    esac
    apt-ftparchive \
        -o APT::FTPArchive::Release::Origin=boskoop \
        -o APT::FTPArchive::Release::Label=boskoop \
        -o APT::FTPArchive::Release::Suite=$suite \
        -o APT::FTPArchive::Release::Codename=$suite \
        -o APT::FTPArchive::Release::Architectures=amd64 \
        -o APT::FTPArchive::Release::Components=main \
        -o "APT::FTPArchive::Release::Description=$text" \
        release dists/$suite > dists/$suite/Release.neu
    mv dists/$suite/Release.neu dists/$suite/Release
    gpg --batch --yes --local-user "$K" --digest-algo SHA512 -abs -o dists/$suite/Release.gpg dists/$suite/Release
    gpg --batch --yes --local-user "$K" --digest-algo SHA512 --clearsign -o dists/$suite/InRelease dists/$suite/Release
done
cd "$S"
cp "$C/paket/boskoop-archiv.gpg" boskoop-archiv.gpg
cp "$C/paket/einrichten.sh" einrichten.sh
cp "$C/paket/seite.html" index.html
# die Fassung, die alle bekommen (nicht die neueste aus dem Vorab-Kanal)
v=$(awk '/^Package: boskoop$/{p=1;next} /^Package:/{p=0} p&&/^Version: /{print $2}' apt/dists/boskoop/main/binary-amd64/Packages | sort -V | tail -1)
[ -n "$v" ] || { echo "Paket boskoop fehlt in der Suite boskoop"; exit 1; }
sed -i "s#@@VERSION@@#$v#g" index.html
# Zum Herunterladen und Doppelklicken (boskoop 22.3 bis 22.3.2, ganz ohne Terminal): das neueste Paket unter
# festem Namen. Es bringt Schluessel und Paketquelle selbst mit, danach kommen Updates von allein.
cp "apt/pool/main/boskoop_${v}_amd64.deb" boskoop-updates-einschalten.deb
touch .nojekyll
echo "Paketquelle gebaut: $S (boskoop $v)"
