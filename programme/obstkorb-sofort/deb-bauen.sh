#!/bin/sh
# Baut den Obstkorb (xfce4-appfinder, "alle Programme auf einen Blick") aus der Ubuntu-Quelle mit einer Aenderung
# (sofort.patch), damit er sofort aufgeht statt nach einer Sekunde:
# - Schliessen versteckt das Fenster nur, das naechste Oeffnen holt es zurueck (leere Suche) statt alles neu zu bauen.
# - Der Aufruf xfce4-appfinder ruft einen bereitstehenden Obstkorb direkt, ohne erst GTK zu laden.
# - xfce4-appfinder --im-hintergrund (Autostart) stellt ihn beim Anmelden versteckt bereit; nur mit mindestens
#   3 GB Arbeitsspeicher. Abschalten pro Konto: Datei ~/.config/boskoop/obstkorb-nicht-bereithalten anlegen.
# Start:  sh deb-bauen.sh ZIELORDNER [UBUNTU-VERSION]
# Ohne Version wird die bekannte 4.18.0-1build2 gebaut. Die Quelle kommt immer von Ubuntu,
# geprueft wie bei apt (quelle-holen.sh). Passt die Aenderung nicht mehr, bricht es ab und der
# Obstkorb bleibt der normale.
# Bauabhaengigkeiten: siehe boskoop-wache (Punkt "appfinder"); iso-bauen.sh installiert sie auch.
set -e
ZIEL=$(realpath -m "${1:?Zielordner fehlt}")
P=$(cd "$(dirname "$0")" && pwd)
V=${2:-4.18.0-1build2}
NEU=$V+sofort1
ls "$ZIEL"/xfce4-appfinder_${NEU}_*.deb >/dev/null 2>&1 && { echo "Obstkorb schon gebaut."; exit 0; }
Q=$(ls "$P/../quelle-holen.sh" "$P/../updatefest/quelle-holen.sh" 2>/dev/null | head -1)
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; cd "$W"
U1=http://archive.ubuntu.com/ubuntu; U2=http://de.archive.ubuntu.com/ubuntu
D=$(sh "$Q" xfce4-appfinder "$V" universe "noble noble-updates noble-security" $U1 $U2)
dpkg-source -x "$D" quelle >/dev/null
cd quelle
patch -p0 --no-backup-if-mismatch --forward < "$P/sofort.patch" || { echo "Aenderung passt nicht auf xfce4-appfinder $V"; exit 1; }
{ printf 'xfce4-appfinder (%s) noble; urgency=medium\n\n' "$NEU"
  printf '  * Opens instantly: closing only hides the window, the launcher calls a running instance without loading GTK, optional hidden start at login (boskoop).\n\n'
  printf ' -- boskoop <boskoop@localhost>  %s\n\n' "$(date -R)"; cat debian/changelog; } > debian/changelog.neu
mv debian/changelog.neu debian/changelog
DEB_BUILD_OPTIONS="nocheck nodoc ${DEB_BUILD_OPTIONS:-}" dpkg-buildpackage -b -us -uc >../bau.log 2>&1 || { tail -30 ../bau.log; exit 1; }
mkdir -p "$ZIEL"; cp ../xfce4-appfinder_${NEU}_*.deb "$ZIEL/"
echo "Obstkorb gebaut: $(ls "$ZIEL"/*_${NEU}_*.deb | wc -l) Paket"
