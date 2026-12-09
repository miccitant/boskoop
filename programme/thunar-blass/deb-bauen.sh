#!/bin/sh
# Baut Thunar (Finder) aus der Linux-Mint-Quelle mit einer kleinen Aenderung:
# versteckte Dateien (".name") erscheinen blass und grau wie im Mac-Finder
# (siehe versteckt-blass.patch).  Start:  sh deb-bauen.sh ZIELORDNER [MINT-VERSION]
# Ohne Version wird die bekannte 4.18.8+mint1 gebaut (Pruefsumme fest eingetragen).
# Mit Version (so ruft es die boskoop-Wache nach einem Mint-Update auf) kommt die Quelle
# per HTTPS von Linux Mint. Passt die Aenderung nicht mehr, bricht es ab und Thunar bleibt normal.
# Bauabhaengigkeiten: siehe debian/control der Quelle (iso-bauen.sh installiert sie).
set -e
ZIEL=$(realpath -m "${1:?Zielordner fehlt}")
P=$(cd "$(dirname "$0")" && pwd)/versteckt-blass.patch
FEST=4.18.8+mint1
V=${2:-$FEST}
NEU=$V+blass1
T=thunar_$(echo "${V#*:}" | sed 's/+/%2B/g').tar.xz
ls "$ZIEL"/thunar_${NEU}_*.deb >/dev/null 2>&1 && { echo "Thunar schon gebaut."; exit 0; }
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; cd "$W"
curl -fsSL --retry 3 -m 300 -o quelle.tar.xz "https://packages.linuxmint.com/pool/upstream/t/thunar/$T" || \
    curl -fsSL --retry 3 -m 300 -o quelle.tar.xz "https://ftp.fau.de/mint/packages/pool/upstream/t/thunar/$T"
[ "$V" = "$FEST" ] && echo "9c6ff877a6cba3b1dbdfce3bf1b3457a60d6744c3e2dac779100ba0c3e7c9322  quelle.tar.xz" | sha256sum -c
mkdir quelle; tar xJf quelle.tar.xz -C quelle --strip-components=1
cd quelle
patch -p0 --no-backup-if-mismatch --forward < "$P" || { echo "Aenderung passt nicht auf Thunar $V"; exit 1; }
{ printf 'thunar (%s) noble; urgency=medium\n\n' "$NEU"
  printf '  * Show hidden files dimmed like the macOS Finder (boskoop).\n\n'
  printf ' -- boskoop <boskoop@localhost>  %s\n\n' "$(date -R)"; cat debian/changelog; } > debian/changelog.neu
mv debian/changelog.neu debian/changelog
dpkg-buildpackage -b -us -uc >../bau.log 2>&1 || { tail -30 ../bau.log; exit 1; }
mkdir -p "$ZIEL"; cp ../*_${NEU}_*.deb "$ZIEL/"
rm -f "$ZIEL"/*-dev_${NEU}_*.deb
echo "Thunar gebaut: $(ls "$ZIEL"/*_${NEU}_*.deb | wc -l) Pakete"
