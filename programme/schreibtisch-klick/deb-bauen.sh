#!/bin/sh
# Baut das Schreibtisch-Programm (xfdesktop4) aus der Ubuntu-Quelle mit einigen Aenderungen (uebersicht.patch: Leertaste zeigt die Uebersicht). menue.patch: das
# Spuernase-Menue oben auch am Schreibtisch (Ablage, Bearbeiten, ...) und Mac-Tasten (⌘N, ⌘I, ⌘O ...). klick.patch:
# ein Klick auf eine freie Stelle des Schreibtischs zeigt ihn wie am Mac (die Fenster flitzen an den Rand),
# der naechste Klick holt die Fenster zurueck. Klicks auf Symbole, Ziehen und Rechtsklick bleiben wie bisher.
# Abschalten pro Konto: Datei ~/.config/boskoop/kein-schreibtisch-klick anlegen.
# Start:  sh deb-bauen.sh ZIELORDNER [UBUNTU-VERSION]
# Ohne Version wird die bekannte 4.18.1-1build3 gebaut. Die Quelle kommt immer von Ubuntu,
# geprueft wie bei apt (quelle-holen.sh). Passt die Aenderung nicht mehr, bricht es ab und der
# Schreibtisch bleibt der normale.
# Bauabhaengigkeiten: siehe boskoop-wache (Punkt "xfdesktop"); iso-bauen.sh installiert sie auch.
# libthunarx-3-dev nicht installieren (passt nicht zum boskoop-Thunar), das Skript holt nur die Kopfdateien.
set -e
ZIEL=$(realpath -m "${1:?Zielordner fehlt}")
P=$(cd "$(dirname "$0")" && pwd)
V=${2:-4.18.1-1build3}
NEU=$V+klick10
ls "$ZIEL"/xfdesktop4_${NEU}_*.deb >/dev/null 2>&1 && { echo "Schreibtisch-Programm schon gebaut."; exit 0; }
Q=$(ls "$P/../quelle-holen.sh" "$P/../updatefest/quelle-holen.sh" 2>/dev/null | head -1)
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; cd "$W"
U1=http://archive.ubuntu.com/ubuntu; U2=http://de.archive.ubuntu.com/ubuntu
D=$(sh "$Q" xfdesktop4 "$V" universe "noble noble-updates noble-security" $U1 $U2)
dpkg-source -x "$D" quelle >/dev/null
cd quelle
patch -p0 --no-backup-if-mismatch --forward < "$P/klick.patch" || { echo "Aenderung passt nicht auf xfdesktop4 $V"; exit 1; }
# Spuernase-Menue oben auch am Schreibtisch (wie der Finder am Mac), Mac-Tasten am Schreibtisch
patch -p0 --no-backup-if-mismatch --forward < "$P/menue.patch" || { echo "Menue-Aenderung passt nicht auf xfdesktop4 $V"; exit 1; }
# Klick auf ein Objekt meldet dem Menue-Modul: jetzt die Spuernase oben (beim Schreibtisch-Zeigen bleibt sonst die App)
patch -p0 --no-backup-if-mismatch --forward < "$P/objekt-klick.patch" || { echo "Objekt-Klick-Aenderung passt nicht auf xfdesktop4 $V"; exit 1; }
# Leertaste auf einem Symbol zeigt die Uebersicht (boskoop-uebersicht) wie im Finder, statt die Datei zu oeffnen
patch -p0 --no-backup-if-mismatch --forward < "$P/uebersicht.patch" || { echo "Uebersicht-Aenderung passt nicht auf xfdesktop4 $V"; exit 1; }
# Untermenues von Spuernase-Aktionen (z. B. Tags) klappen im Rechtsklickmenue des Schreibtischs auf
patch -p0 --no-backup-if-mismatch --forward < "$P/untermenue.patch" || { echo "Untermenue-Aenderung passt nicht auf xfdesktop4 $V"; exit 1; }
# "Loeschen" (ohne Papierkorb) im Menue oben nur, wenn es auch im Rechtsklickmenue steht (wie in der Spuernase)
patch -p0 --no-backup-if-mismatch --forward < "$P/loeschen-wie-spuernase.patch" || { echo "Loeschen-Aenderung passt nicht auf xfdesktop4 $V"; exit 1; }
# mehrere Bildschirme: das Hintergrundbild bleibt beim Umstellen stehen, statt zu verschwinden und neu zu laden
patch -p0 --no-backup-if-mismatch --forward < "$P/bildschirme.patch" || { echo "Bildschirm-Aenderung passt nicht auf xfdesktop4 $V"; exit 1; }
# Rueckgaengig und Wiederholen (Cmd+Z, Cmd+Shift+Z) auch am Schreibtisch, mit dem Verlauf der Spuernase (ab +blass16)
patch -p0 --no-backup-if-mismatch --forward < "$P/rueckgaengig.patch" || { echo "Rueckgaengig-Aenderung passt nicht auf xfdesktop4 $V"; exit 1; }
# ⌥ (alt) im offenen Menue zeigt wie in der Spuernase den verwandten Befehl (Umschalten: mac-kuerzel/alt.h)
patch -p0 --no-backup-if-mismatch --forward < "$P/alt-menue.patch" || { echo "Alt-Menue-Aenderung passt nicht auf xfdesktop4 $V"; exit 1; }
# Thunar-Erweiterungen: libthunarx-3-dev verlangt genau Mints libthunarx-3-0, boskoop hat aber seinen eigenen
# Thunar (+blass). Statt das Paket zu installieren (apt wuerde den boskoop-Thunar zurueckstufen wollen), nur seine
# Kopfdateien auspacken und gegen die installierte Bibliothek bauen.
if ! dpkg -s libthunarx-3-dev >/dev/null 2>&1; then
    A=$(dpkg-architecture -qDEB_HOST_MULTIARCH)
    mkdir -p "$W/tx"; (cd "$W/tx" && apt-get download libthunarx-3-dev >/dev/null && dpkg-deb -x libthunarx-3-dev_*.deb .) \
        || { echo "Kopfdateien von libthunarx-3-dev nicht erhaeltlich"; exit 1; }
    ln -sf "/usr/lib/$A/libthunarx-3.so.0" "$W/tx/usr/lib/$A/libthunarx-3.so"
    sed -i "s#^prefix=.*#prefix=$W/tx/usr#" "$W/tx/usr/lib/$A/pkgconfig/thunarx-3.pc"
    export PKG_CONFIG_PATH="$W/tx/usr/lib/$A/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
    sed -i '/^[[:space:]]*libthunarx-3-dev/d' debian/control
fi
{ printf 'xfdesktop4 (%s) noble; urgency=medium\n\n' "$NEU"
  printf '  * Click on an empty spot of the desktop shows the desktop like on the Mac, the next click brings the windows back (boskoop).\n'
  printf '  * Desktop exports a file manager menu bar for the global menu, Mac shortcuts on the desktop (boskoop).\n'
  printf '  * Clicking an object on the desktop sets _BOSKOOP_SCHREIBTISCH_GEWAEHLT on the root window (boskoop).\n'
  printf '  * Space bar on desktop icons shows Quick Look via boskoop-uebersicht, like in the file manager (boskoop).\n'
  printf '  * Submenus of file manager actions (e.g. Tags) open in the desktop context menu (boskoop).\n'
  printf '  * Delete (without trash) in the desktop menu bar follows the context menu setting (boskoop).\n'
  printf '  * Several displays: the wallpaper stays in place while displays are rearranged instead of going blank and loading again (boskoop).\n'
  printf '  * Holding Option (Alt) in an open menu shows the related command, like in the file manager (boskoop).\n'
  printf '  * Undo and Redo on the desktop use the history of the file manager (boskoop).\n\n'
  printf ' -- boskoop <boskoop@localhost>  %s\n\n' "$(date -R)"; cat debian/changelog; } > debian/changelog.neu
mv debian/changelog.neu debian/changelog
DEB_BUILD_OPTIONS="nocheck nodoc ${DEB_BUILD_OPTIONS:-}" dpkg-buildpackage -b -us -uc >../bau.log 2>&1 || { tail -30 ../bau.log; exit 1; }
mkdir -p "$ZIEL"; cp ../xfdesktop4_${NEU}_*.deb ../xfdesktop4-data_${NEU}_*.deb "$ZIEL/"
echo "Schreibtisch-Programm gebaut: $(ls "$ZIEL"/*_${NEU}_*.deb | wc -l) Pakete"
