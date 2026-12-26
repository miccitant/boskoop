#!/bin/sh
# Holt die Quelle eines Pakets genau so geprueft wie apt: signierte Paketliste (InRelease,
# mit den Schluesseln von Linux Mint und Ubuntu) -> Pruefsumme der Quellen-Liste -> Pruefsummen
# jeder Datei. Danach liegen .dsc und Archive im aktuellen Ordner; ausgegeben wird der .dsc-Name.
#   sh quelle-holen.sh PAKET VERSION KOMPONENTE "SUITES" BASIS-URL [WEITERE-BASIS-URLS ...]
# Beispiel: sh quelle-holen.sh thunar 4.18.9+mint1 upstream zena http://packages.linuxmint.com
set -e
PAKET=$1 VERSION=$2 KOMP=$3 SUITES=$4; shift 4
holen() { curl -fsSL --connect-timeout 20 --retry 2 --retry-all-errors --retry-delay 10 -m 900 -o "$2" "$1"; }
# Es zaehlen nur die Schluessel von Linux Mint und Ubuntu (Pakete linuxmint-keyring und ubuntu-keyring): von dort
# kommen die Quellen. Schluessel anderer Paketquellen auf diesem Rechner (Browser, PPAs ...) gelten hier nicht.
KEYS=""; for k in /etc/apt/trusted.gpg.d/linuxmint-keyring.gpg /usr/share/keyrings/linuxmint-keyring.gpg \
                  /usr/share/keyrings/ubuntu-archive-keyring.gpg /etc/apt/trusted.gpg.d/ubuntu-keyring-2018-archive.gpg; do
    # nur binaere Schluesselbunde (eine ASCII-Datei bringt gpgv durcheinander)
    [ -f "$k" ] && [ "$(head -c 5 "$k")" != "-----" ] && KEYS="$KEYS --keyring $k"; done
[ -n "$KEYS" ] || { echo "Schluesselbund von Linux Mint oder Ubuntu fehlt (Pakete linuxmint-keyring, ubuntu-keyring)" >&2; exit 1; }
for BASIS in "$@"; do
  for s in $SUITES; do
    rm -f InRelease Release Release.gpg Sources*
    if holen "$BASIS/dists/$s/InRelease" InRelease 2>/dev/null; then
        gpgv $KEYS --output Release InRelease >/dev/null 2>&1 || { echo "Unterschrift von $BASIS/$s ungueltig" >&2; continue; }
    else
        # Linux Mint: Release mit getrennter Unterschrift
        holen "$BASIS/dists/$s/Release" Release 2>/dev/null && holen "$BASIS/dists/$s/Release.gpg" Release.gpg 2>/dev/null || continue
        gpgv $KEYS Release.gpg Release >/dev/null 2>&1 || { echo "Unterschrift von $BASIS/$s ungueltig" >&2; continue; }
    fi
    for ext in xz gz; do
        f=$KOMP/source/Sources.$ext
        soll=$(awk -v f="$f" '/^SHA256:/{s=1;next} /^[^ ]/{s=0} s && $3==f {print $1}' Release)
        [ -n "$soll" ] || continue
        holen "$BASIS/dists/$s/$f" "Sources.$ext" && echo "$soll  Sources.$ext" | sha256sum --quiet -c && break
        rm -f "Sources.$ext"
    done
    if [ -f Sources.xz ]; then xz -dc Sources.xz > Sources; elif [ -f Sources.gz ]; then gzip -dc Sources.gz > Sources; else continue; fi
    awk -v p="$PAKET" -v v="$VERSION" 'BEGIN{RS="";FS="\n"} {pk=0;ve=0; for(i=1;i<=NF;i++){ if($i=="Package: " p) pk=1; if($i=="Version: " v) ve=1 } if(pk&&ve){print; exit}}' Sources > eintrag
    [ -s eintrag ] || continue
    dir=$(sed -n 's/^Directory: //p' eintrag)
    awk '/^Checksums-Sha256:/{s=1;next} /^[^ ]/{s=0} s{print $1"  "$3}' eintrag > summen
    for f in $(awk '{print $2}' summen); do holen "$BASIS/$dir/$f" "$f"; done
    sha256sum --quiet -c summen >&2 || { echo "Pruefsumme falsch" >&2; exit 1; }
    rm -f InRelease Release Release.gpg Sources* eintrag summen
    ls *.dsc | head -1
    exit 0
  done
done
echo "Quelle $PAKET $VERSION nicht gefunden" >&2; exit 1
