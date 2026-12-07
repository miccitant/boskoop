#!/bin/sh
# Baut den Trackpad-Treiber (xserver-xorg-input-libinput) mit hoeherer Grenze fuer
# "ScrollPixelDistance": Ubuntu erlaubt hoechstens 50, das ist auf dem Mac-Trackpad
# noch viel zu schnell. Mit 500 als Grenze kann boskoop 100 einstellen (halbes Tempo).
# Sonst keine Aenderung. Ohne sudo:  sh deb-bauen.sh ZIELORDNER
# Bauabhaengigkeiten: debhelper quilt libinput-dev libudev-dev xserver-xorg-dev x11proto-dev xutils-dev pkg-config
set -e
ZIEL=$(realpath "${1:?Zielordner fehlt}")
V=1.4.0-1ubuntu24.04.1
NEU=$V+langsam1
L=https://launchpad.net/ubuntu/+archive/primary/+sourcefiles/xserver-xorg-input-libinput/$V
ls "$ZIEL"/xserver-xorg-input-libinput_${NEU}_*.deb >/dev/null 2>&1 && { echo "Treiber schon gebaut."; exit 0; }
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; cd "$W"
for f in xserver-xorg-input-libinput_$V.dsc xserver-xorg-input-libinput_1.4.0.orig.tar.gz \
         xserver-xorg-input-libinput_1.4.0.orig.tar.gz.asc xserver-xorg-input-libinput_$V.diff.gz; do
    curl -fsSL --retry 3 -o "$f" "$L/$f"
done
sha256sum --quiet -c <<'SUMMEN'
db87c975d3934705ffc963de62b32d2587909ef7457c1f66c3b6e84b081acbbf  xserver-xorg-input-libinput_1.4.0-1ubuntu24.04.1.dsc
e49131746f6fc639f58ee014b424a90be2e2073b55b9392517505fd3302fbbbe  xserver-xorg-input-libinput_1.4.0.orig.tar.gz
52f964aaa1c9f71133c2a66466ce7693fe5aaa725619505a2cce2c078cb862b3  xserver-xorg-input-libinput_1.4.0.orig.tar.gz.asc
394be52707762125ff3dd529f386c71d55f96665c97e47c7b58e5f4e8c733bcf  xserver-xorg-input-libinput_1.4.0-1ubuntu24.04.1.diff.gz
SUMMEN
dpkg-source -x xserver-xorg-input-libinput_$V.dsc quelle >/dev/null 2>&1
cd quelle
sed -i 's|^#define TOUCHPAD_SCROLL_DIST_MAX 50 .*|#define TOUCHPAD_SCROLL_DIST_MAX 500 /* boskoop: hoeher fuer langsameres Scrollen */|' src/xf86libinput.c
grep -q 'TOUCHPAD_SCROLL_DIST_MAX 500' src/xf86libinput.c || { echo "Aenderung nicht moeglich"; exit 1; }
{ printf 'xserver-xorg-input-libinput (%s) noble; urgency=medium\n\n' "$NEU"
  printf '  * ScrollPixelDistance max raised from 50 to 500 for slower two-finger\n    scrolling (boskoop). No other changes.\n\n'
  printf ' -- boskoop <boskoop@localhost>  %s\n\n' "$(date -R)"; cat debian/changelog; } > debian/changelog.neu
mv debian/changelog.neu debian/changelog
dpkg-buildpackage -b -us -uc >../bau.log 2>&1 || { tail -30 ../bau.log; exit 1; }
mkdir -p "$ZIEL"; cp ../xserver-xorg-input-libinput_${NEU}_*.deb "$ZIEL/"
echo "Treiber gebaut: $(ls "$ZIEL"/xserver-xorg-input-libinput_${NEU}_*.deb)"
