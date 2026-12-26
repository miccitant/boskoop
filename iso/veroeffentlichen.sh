#!/bin/sh
# Laedt ein fertig gebautes und getestetes boskoop-ISO an alle Download-Orte:
#   0. Cloudflare R2 https://pub-eedca3772b6a436a827a19651e6e90bb.r2.dev/aktuell/boskoop.iso
#      (Haupt-Download, schnell auch in Europa; dort liegt immer NUR die neueste Version, der feste
#      Link auf macfixer.org und im README bleibt gleich, der Browser speichert boskoop-<VERSION>.iso)
#   1. SourceForge   https://sourceforge.net/projects/boskoop/files/<VERSION>/   (rsync, SSH-Schluessel)
#   2. archive.org   https://archive.org/details/boskoop-<VERSION>                (S3-Schnittstelle, macht selbst einen Torrent)
# Start (im Repo-Ordner, als normaler Benutzer, OHNE sudo):
#   sh iso/veroeffentlichen.sh 22.3.3                alle Orte
#   NUR=archive sh iso/veroeffentlichen.sh 22.3.3    nur archive.org (NUR=sourceforge, NUR=r2 entsprechend)
# Voraussetzungen:
#   - build/boskoop-<VERSION>.iso und .sha256 (legt iso-bauen.sh an)
#   - Die Pruefsumme steht als LETZTE Zeile in iso/pruefsummen und ist auf GitHub in main angekommen. Setzling
#     vergleicht damit, was am Download-Ort liegt; ohne diese Zeile wiese er das neue ISO ab. Das Skript prueft es.
#   - SourceForge: SSH-Schluessel in den SF-Kontoeinstellungen hinterlegt (SF_BENUTZER, Standard miccitant)
#   - archive.org: Schluessel von https://archive.org/account/s3.php in ~/.config/boskoop/archive-org.keys
#     als eine Zeile  ZUGRIFF:GEHEIM  (chmod 600). Die Datei gehoert nie ins Repo.
#   - Cloudflare R2: Schluessel (Bucket boskoop, Object Read & Write) in ~/.config/boskoop/r2.keys,
#     ebenso eine Zeile ZUGRIFF:GEHEIM (chmod 600). Einzelner PUT, geht bis 5 GiB.
# Ordner auf SourceForge werden NICHT "staged" angelegt (sonst 3 Tage unsichtbar).
set -e
VERSION=${1:?Version angeben, z. B. 22.3.3}
C=$(cd "$(dirname "$0")/.." && pwd)
D=${BUILDORDNER:-$C/build}
ISO=$D/boskoop-$VERSION.iso
SUM=$ISO.sha256
NUR=${NUR:-alle}
R2_ZIEL=${R2_ZIEL:-https://3a765ba7c44ba6385fabc82468404e37.r2.cloudflarestorage.com/boskoop/aktuell}
R2_SCHLUESSEL=${R2_SCHLUESSEL:-$HOME/.config/boskoop/r2.keys}
SF_BENUTZER=${SF_BENUTZER:-miccitant}
KENNUNG=boskoop-$VERSION
SCHLUESSEL=${ARCHIVE_SCHLUESSEL:-$HOME/.config/boskoop/archive-org.keys}

[ "$(id -u)" != 0 ] || { echo "Bitte ohne sudo starten."; exit 1; }
[ -f "$ISO" ] || { echo "ISO fehlt: $ISO"; exit 1; }
[ -f "$SUM" ] || { echo "Pruefsumme fehlt: $SUM"; exit 1; }
echo "Pruefe Pruefsumme ..."
(cd "$D" && sha256sum -c "$(basename "$SUM")")
# Erst die Liste auf GitHub, dann der Download-Ort: sonst weist Setzling das neue ISO ab, bis die Liste nachzieht.
LISTE_URL=${LISTE_URL:-https://raw.githubusercontent.com/miccitant/boskoop/main/iso/pruefsummen}
S=$(cut -c1-64 "$SUM")
letzte=$(curl -fsSL --max-time 30 "$LISTE_URL" | grep -Eo '^[0-9a-fA-F]{64}' | tail -1 | tr 'A-F' 'a-f') || letzte=
if [ "$letzte" != "$S" ]; then
    echo "Die Pruefsumme dieses ISO steht noch nicht als letzte Zeile in iso/pruefsummen auf GitHub (main)."
    echo "Dort steht zuletzt: ${letzte:-nichts (Liste nicht erreichbar)}"
    echo "Bitte diese Zeile ans Ende von iso/pruefsummen setzen, nach main bringen und dann noch einmal starten:"
    echo "  $S  boskoop-$VERSION.iso"
    exit 1
fi
echo "Pruefsumme steht in der Liste auf GitHub."
GROESSE=$(stat -c %s "$ISO")

if [ "$NUR" = alle ] || [ "$NUR" = r2 ]; then
    [ -f "$R2_SCHLUESSEL" ] || { echo "R2-Schluessel fehlt: $R2_SCHLUESSEL"; exit 1; }
    R2K=$(tr -d ' \n' < "$R2_SCHLUESSEL")
    r2() { curl --fail --retry 5 --retry-delay 30 --aws-sigv4 "aws:amz:auto:s3" --user "$R2K" \
        --header "x-amz-content-sha256: UNSIGNED-PAYLOAD" "$@"; }
    echo "== Cloudflare R2: aktuell/boskoop.iso (ersetzt die vorige Version, in Teilen)"
    # In Teilen (S3 Multipart): ein einzelner PUT ueber 4 GB brach bei 22.3.3 nach 58 % ab
    # (connection reset). Jeder Teil wird einzeln wiederholt; erst "Abschliessen" ersetzt die alte Datei.
    URL="$R2_ZIEL/boskoop.iso"
    TEIL_MB=${TEIL_MB:-64}
    TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
    r2 -sS -X POST -o "$TMP/start.xml" --header "Content-Type: application/x-iso9660-image" \
        --header "Content-Disposition: attachment; filename=\"boskoop-$VERSION.iso\"" "$URL?uploads="
    UPLOAD=$(sed -n 's:.*<UploadId>\(.*\)</UploadId>.*:\1:p' "$TMP/start.xml")
    [ -n "$UPLOAD" ] || { echo "R2: kein UploadId"; cat "$TMP/start.xml"; exit 1; }
    UID_Q=$(python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1],safe=""))' "$UPLOAD")
    TEILE=$(( (GROESSE + TEIL_MB*1048576 - 1) / (TEIL_MB*1048576) ))
    echo "<CompleteMultipartUpload>" > "$TMP/ende.xml"
    n=1
    while [ $n -le $TEILE ]; do
        dd if="$ISO" of="$TMP/teil" bs=1M skip=$(( (n-1)*TEIL_MB )) count=$TEIL_MB status=none
        r2 -sS -o /dev/null -D "$TMP/kopf" --upload-file "$TMP/teil" "$URL?partNumber=$n&uploadId=$UID_Q"
        ETAG=$(tr -d '\r' < "$TMP/kopf" | sed -n 's/^[Ee][Tt][Aa][Gg]: *//p' | tail -1)
        [ -n "$ETAG" ] || { echo "R2: Teil $n ohne ETag"; exit 1; }
        echo "<Part><PartNumber>$n</PartNumber><ETag>$ETAG</ETag></Part>" >> "$TMP/ende.xml"
        echo "  R2 Teil $n/$TEILE fertig ($(( n*100/TEILE )) %)"
        n=$((n + 1))
    done
    echo "</CompleteMultipartUpload>" >> "$TMP/ende.xml"
    r2 -sS -X POST -o "$TMP/fertig.xml" --header "Content-Type: application/xml" \
        --data-binary @"$TMP/ende.xml" "$URL?uploadId=$UID_Q"
    grep -q "<CompleteMultipartUploadResult" "$TMP/fertig.xml" || { echo "R2: Abschliessen fehlgeschlagen"; cat "$TMP/fertig.xml"; exit 1; }
    r2 -sS -o /dev/null --header "Content-Type: text/plain" --upload-file "$SUM" "$R2_ZIEL/boskoop.iso.sha256"
    echo "R2 fertig: https://pub-eedca3772b6a436a827a19651e6e90bb.r2.dev/aktuell/boskoop.iso"
fi

if [ "$NUR" = alle ] || [ "$NUR" = sourceforge ]; then
    echo "== SourceForge: Ordner $VERSION"
    rsync -avP -e ssh "$ISO" "$SUM" "$SF_BENUTZER@frs.sourceforge.net:/home/frs/project/boskoop/$VERSION/"
    echo "SourceForge fertig. Als Standard-Download setzen: Dateiliste > ⓘ neben der ISO > Default Download fuer alle Systeme."
fi

if [ "$NUR" = alle ] || [ "$NUR" = archive ]; then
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
