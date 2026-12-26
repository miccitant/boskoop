#!/bin/sh
# Baut libinput aus der Ubuntu-Quelle mit zwei Aenderungen:
# 1. tippen.patch: ein kurzer Tipp aufs Trackpad klickt ueberall, wie am Mac. Ubuntu-libinput sperrt die
#    unteren 15 % des Trackpads fuer den Daumen; ein Tipp, der dort aufsetzt, ging still verloren (Druecken
#    klickte). Ein dort aufliegender Daumen wird nach 180 ms weiter wie bisher ignoriert.
# 2. wischen-ein-finger.patch: Wischen mit drei Fingern auch auf alten Trackpads (appletouch, MacBooks bis
#    Anfang 2008), die nur einen Finger orten, aber die Fingerzahl melden. libinput schaltete dort alle
#    Gesten ab, Touchégg bekam nichts.
# Start:  sh deb-bauen.sh ZIELORDNER [UBUNTU-VERSION]
# Ohne Version wird die bekannte 1.25.0-1ubuntu3.7 gebaut. Die Quelle kommt immer von Ubuntu, geprueft wie
# bei apt (quelle-holen.sh). Passt die Aenderung nicht mehr, bricht es ab und libinput bleibt das normale.
# Bauabhaengigkeiten: siehe boskoop-wache (Punkt "tippen"); iso-bauen.sh installiert sie auch.
set -e
ZIEL=$(realpath -m "${1:?Zielordner fehlt}")
P=$(cd "$(dirname "$0")" && pwd)
V=${2:-1.25.0-1ubuntu3.7}
NEU=$V+tippen2
ls "$ZIEL"/libinput10_${NEU}_*.deb >/dev/null 2>&1 && { echo "libinput schon gebaut."; exit 0; }
Q=$(ls "$P/../quelle-holen.sh" "$P/../updatefest/quelle-holen.sh" 2>/dev/null | head -1)
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; cd "$W"
U1=http://archive.ubuntu.com/ubuntu; U2=http://security.ubuntu.com/ubuntu
D=$(sh "$Q" libinput "$V" main "noble-updates noble-security noble" $U1 $U2)
dpkg-source -x "$D" quelle >/dev/null
cd quelle
for f in tippen.patch wischen-ein-finger.patch; do
    patch -p0 --no-backup-if-mismatch --forward < "$P/$f" || { echo "Aenderung $f passt nicht auf libinput $V"; exit 1; }
done
# Tests brauchen das Paket "check" und laufen ohnehin nicht (nocheck); ohne sie baut es auch ohne check.
sed -i 's|-Ddocumentation=false \\|-Ddocumentation=false -Dtests=false \\|' debian/rules
sed -i '/^ check,$/d' debian/control
{ printf 'libinput (%s) noble; urgency=medium\n\n' "$NEU"
  printf '  * A short tap clicks everywhere on the touchpad, also in the bottom thumb area (boskoop).\n'
  printf '  * Three-finger swipes on single-touch touchpads that count fingers (appletouch, boskoop).\n\n'
  printf ' -- boskoop <boskoop@localhost>  %s\n\n' "$(date -R)"; cat debian/changelog; } > debian/changelog.neu
mv debian/changelog.neu debian/changelog
DEB_BUILD_PROFILES="noudeb" DEB_BUILD_OPTIONS="nocheck nodoc ${DEB_BUILD_OPTIONS:-}" \
    dpkg-buildpackage -b -us -uc >../bau.log 2>&1 || { tail -30 ../bau.log; exit 1; }
mkdir -p "$ZIEL"
for p in libinput10 libinput-bin libinput-tools libinput-dev; do cp ../${p}_${NEU}_*.deb "$ZIEL/"; done
echo "libinput gebaut: $(ls "$ZIEL"/*_${NEU}_*.deb | wc -l) Pakete"
