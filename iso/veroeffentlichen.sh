#!/bin/sh
# Laedt ein fertig gebautes und getestetes boskoop-ISO an beide Download-Orte:
#   1. SourceForge   https://sourceforge.net/projects/boskoop/files/<VERSION>/   (rsync, SSH-Schluessel)
#   2. archive.org   https://archive.org/details/boskoop-<VERSION>                (S3-Schnittstelle, macht selbst einen Torrent)
# Start (im Repo-Ordner, als normaler Benutzer, OHNE sudo):
#   sh iso/veroeffentlichen.sh 22.3.3            beide Orte
#   NUR=archive sh iso/veroeffentlichen.sh 22.3.3   nur archive.org (NUR=sourceforge entsprechend)
# Voraussetzungen:
#   - build/boskoop-<VERSION>.iso und .sha256 (legt iso-bauen.sh an)
#   - SourceForge: SSH-Schluessel in den SF-Kontoeinstellungen hinterlegt (SF_BENUTZER, Standard miccitant)
#   - archive.org: Schluessel von https://archive.org/account/s3.php in ~/.config/boskoop/archive-org.keys
#     als eine Zeile  ZUGRIFF:GEHEIM  (chmod 600). Die Datei gehoert nie ins Repo.
# Ordner auf SourceForge werden NICHT "staged" angelegt (sonst 3 Tage unsichtbar).
set -e
VERSION=${1:?Version angeben, z. B. 22.3.3}
C=$(cd "$(dirname "$0")/.." && pwd)
D=${BUILDORDNER:-$C/build}
ISO=$D/boskoop-$VERSION.iso
SUM=$ISO.sha256
NUR=${NUR:-beide}
SF_BENUTZER=${SF_BENUTZER:-miccitant}
KENNUNG=boskoop-$VERSION
SCHLUESSEL=${ARCHIVE_SCHLUESSEL:-$HOME/.config/boskoop/archive-org.keys}

[ "$(id -u)" != 0 ] || { echo "Bitte ohne sudo starten."; exit 1; }
[ -f "$ISO" ] || { echo "ISO fehlt: $ISO"; exit 1; }
[ -f "$SUM" ] || { echo "Pruefsumme fehlt: $SUM"; exit 1; }
echo "Pruefe Pruefsumme ..."
(cd "$D" && sha256sum -c "$(basename "$SUM")")
GROESSE=$(stat -c %s "$ISO")

if [ "$NUR" = beide ] || [ "$NUR" = sourceforge ]; then
    echo "== SourceForge: Ordner $VERSION"
    rsync -avP -e ssh "$ISO" "$SUM" "$SF_BENUTZER@frs.sourceforge.net:/home/frs/project/boskoop/$VERSION/"
    echo "SourceForge fertig. Als Standard-Download setzen: Dateiliste > ⓘ neben der ISO > Default Download fuer alle Systeme."
fi

if [ "$NUR" = beide ] || [ "$NUR" = archive ]; then
    [ -f "$SCHLUESSEL" ] || { echo "archive.org-Schluessel fehlt: $SCHLUESSEL"; exit 1; }
    AUTH="LOW $(tr -d ' \n' < "$SCHLUESSEL")"
    hochladen() {   # $1 Datei, weitere Argumente: zusaetzliche Kopfzeilen
        f=$1; shift
        echo "== archive.org: $(basename "$f")"
        curl --fail --location --retry 5 --retry-delay 30 --progress-bar -o /dev/null \
            --header "authorization: $AUTH" "$@" \
            --upload-file "$f" "https://s3.us.archive.org/$KENNUNG/$(basename "$f")"
    }
    # Beim ersten Hochladen legt archive.org den Eintrag mit diesen Angaben an.
    BESCHREIBUNG="boskoop $VERSION: Linux for old Intel Macs (2009-2017), looks and feels like macOS. Based on Linux Mint Xfce. German and English. Write the ISO to a USB stick with balenaEtcher, start the Mac holding the Option key. Website: https://macfixer.org/apps/boskoop/ Source: https://github.com/miccitant/boskoop"
    hochladen "$ISO" \
        --header "x-archive-auto-make-bucket:1" \
        --header "x-archive-size-hint:$GROESSE" \
        --header "x-archive-meta-mediatype:software" \
        --header "x-archive-meta-collection:opensource_media" \
        --header "x-archive-meta-title:boskoop $VERSION (Linux for old Intel Macs)" \
        --header "x-archive-meta-creator:boskoop" \
        --header "x-archive-meta-subject:boskoop;linux;linux mint;macbook;mac;iso;distribution" \
        --header "x-archive-meta-language:ger" \
        --header "x-archive-meta-language:eng" \
        --header "x-archive-meta-licenseurl:https://www.gnu.org/licenses/gpl-3.0.html" \
        --header "x-archive-meta-description:$BESCHREIBUNG"
    hochladen "$SUM"
    echo "archive.org fertig (der Eintrag braucht ein paar Minuten, bis er erscheint):"
    echo "  Seite:    https://archive.org/details/$KENNUNG"
    echo "  ISO:      https://archive.org/download/$KENNUNG/boskoop-$VERSION.iso"
    echo "  Torrent:  https://archive.org/download/$KENNUNG/${KENNUNG}_archive.torrent"
fi
