#!/bin/sh
# Baut den Trackpad-Treiber (xserver-xorg-input-libinput) mit hoeherer Grenze fuer
# "ScrollPixelDistance": Ubuntu erlaubt hoechstens 50, das ist auf dem Mac-Trackpad
# noch viel zu schnell. Mit 500 als Grenze kann boskoop 100 einstellen (halbes Tempo).
# Sonst keine Aenderung.  Start:  sh deb-bauen.sh ZIELORDNER [UBUNTU-VERSION]
# Ohne Version wird die bekannte 1.4.0-1ubuntu24.04.1 gebaut (Pruefsummen fest eingetragen).
# Mit Version (so ruft es die boskoop-Wache nach einem Ubuntu-Update auf) kommt die Quelle
# per HTTPS von Launchpad und wird gegen die Pruefsummen in ihrer .dsc-Datei geprueft.
# Bauabhaengigkeiten: debhelper quilt libinput-dev libudev-dev xserver-xorg-dev x11proto-dev xutils-dev pkg-config
set -e
ZIEL=$(realpath -m "${1:?Zielordner fehlt}")
FEST=1.4.0-1ubuntu24.04.1
V=${2:-$FEST}
NEU=$V+langsam1
P=xserver-xorg-input-libinput
L=https://launchpad.net/ubuntu/+archive/primary/+sourcefiles/$P/$V
ls "$ZIEL"/${P}_${NEU}_*.deb >/dev/null 2>&1 && { echo "Treiber schon gebaut."; exit 0; }
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; cd "$W"
D=${P}_${V#*:}.dsc
curl -fsSL --retry 3 -o "$D" "$L/$D"
# Dateien laut .dsc holen (Name steht in der 3. Spalte unter Checksums-Sha256)
for f in $(awk '/^Checksums-Sha256:/{s=1;next} /^[^ ]/{s=0} s{print $3}' "$D"); do
    curl -fsSL --retry 3 -o "$f" "$L/$f"
done
if [ "$V" = "$FEST" ]; then
sha256sum --quiet -c <<'SUMMEN'
db87c975d3934705ffc963de62b32d2587909ef7457c1f66c3b6e84b081acbbf  xserver-xorg-input-libinput_1.4.0-1ubuntu24.04.1.dsc
e49131746f6fc639f58ee014b424a90be2e2073b55b9392517505fd3302fbbbe  xserver-xorg-input-libinput_1.4.0.orig.tar.gz
52f964aaa1c9f71133c2a66466ce7693fe5aaa725619505a2cce2c078cb862b3  xserver-xorg-input-libinput_1.4.0.orig.tar.gz.asc
394be52707762125ff3dd529f386c71d55f96665c97e47c7b58e5f4e8c733bcf  xserver-xorg-input-libinput_1.4.0-1ubuntu24.04.1.diff.gz
SUMMEN
fi
# dpkg-source prueft jede Datei gegen die Pruefsummen in der .dsc
dpkg-source -x "$D" quelle >/dev/null
cd quelle
sed -i 's|^#define TOUCHPAD_SCROLL_DIST_MAX 50 .*|#define TOUCHPAD_SCROLL_DIST_MAX 500 /* boskoop: hoeher fuer langsameres Scrollen */|' src/xf86libinput.c
grep -q 'TOUCHPAD_SCROLL_DIST_MAX 500' src/xf86libinput.c || { echo "Aenderung nicht moeglich"; exit 1; }
{ printf '%s (%s) noble; urgency=medium\n\n' "$P" "$NEU"
  printf '  * ScrollPixelDistance max raised from 50 to 500 for slower two-finger\n    scrolling (boskoop). No other changes.\n\n'
  printf ' -- boskoop <boskoop@localhost>  %s\n\n' "$(date -R)"; cat debian/changelog; } > debian/changelog.neu
mv debian/changelog.neu debian/changelog
dpkg-buildpackage -b -us -uc >../bau.log 2>&1 || { tail -30 ../bau.log; exit 1; }
mkdir -p "$ZIEL"; cp ../${P}_${NEU}_*.deb "$ZIEL/"
echo "Treiber gebaut: $(ls "$ZIEL"/${P}_${NEU}_*.deb)"
