#!/bin/sh
# Baut das globale Menue oben (xfce4-appmenu-plugin) aus der Ubuntu-Quelle mit einer Korrektur
# (absturz-fix.patch): Das Menue-Modell bleibt am Leben, solange eine D-Bus-Abfrage laeuft.
# Vorher las die Antwort ein schon freigegebenes Modell (use-after-free) und das Leisten-Modul
# stuerzte immer wieder ab (libappmenu-xfce.so+0x14f96, get_layout_cb).
# Gebaut wird nur die Xfce-Fassung (ohne Budgie/MATE/Vala-Panel: weniger Bauabhaengigkeiten).
# Start:  sh deb-bauen.sh ZIELORDNER [UBUNTU-VERSION]
# Ohne Version wird die bekannte 0.7.6+dfsg1-4build4 gebaut. Die Quelle kommt immer von Ubuntu,
# geprueft wie bei apt (quelle-holen.sh). Passt die Korrektur nicht mehr, bricht es ab und das
# Menue bleibt das normale.
# Bauabhaengigkeiten: meson valac libbamf3-dev bamfdaemon libglib2.0-dev libgtk-3-dev
#                     libxfce4panel-2.0-dev libxfconf-0-dev (iso-bauen.sh und die Wache installieren sie).
set -e
ZIEL=$(realpath -m "${1:?Zielordner fehlt}")
P=$(cd "$(dirname "$0")" && pwd)
V=${2:-0.7.6+dfsg1-4build4}
NEU=$V+fest8
ls "$ZIEL"/xfce4-appmenu-plugin_${NEU}_*.deb >/dev/null 2>&1 && { echo "Menue-Modul schon gebaut."; exit 0; }
Q=$(ls "$P/../quelle-holen.sh" "$P/../updatefest/quelle-holen.sh" 2>/dev/null | head -1)
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; cd "$W"
U1=http://archive.ubuntu.com/ubuntu; U2=http://de.archive.ubuntu.com/ubuntu
D=$(sh "$Q" vala-panel-appmenu "$V" universe "noble noble-updates noble-security" $U1 $U2)
dpkg-source -x "$D" quelle >/dev/null
cd quelle
patch -p0 --no-backup-if-mismatch --forward < "$P/absturz-fix.patch" || { echo "Korrektur passt nicht auf vala-panel-appmenu $V"; exit 1; }
# Am Schreibtisch das Menue des Schreibtischs zeigen (Spuernase wie der Finder am Mac) statt der Ordnerliste
patch -p0 --no-backup-if-mismatch --forward < "$P/schreibtisch-menue.patch" || { echo "Schreibtisch-Menue passt nicht auf vala-panel-appmenu $V"; exit 1; }
# Schreibtisch zeigen: das Menue der App bleibt, bis man am Schreibtisch ein Objekt anklickt (wie am Mac)
patch -p0 --no-backup-if-mismatch --forward < "$P/menue-halten.patch" || { echo "Menue-Halten passt nicht auf vala-panel-appmenu $V"; exit 1; }
# roter Knopf: das Programm ohne Fenster bleibt vorne, sein Menue bleibt (xfwm4 setzt _BOSKOOP_APP_VORNE)
patch -p0 --no-backup-if-mismatch --forward < "$P/menue-nurzu.patch" || { echo "Menue-Nur-zu passt nicht auf vala-panel-appmenu $V"; exit 1; }
# nach dem Anmelden: kommt das Menue des Schreibtischs erst spaeter, wird es noch nachgeholt
patch -p0 --no-backup-if-mismatch --forward < "$P/schreibtisch-spaeter.patch" || { echo "Schreibtisch-Spaeter passt nicht auf vala-panel-appmenu $V"; exit 1; }
# kein Absturz mehr beim Beenden des Moduls (Leiste neu laden, Bildschirm anstecken)
patch -p0 --no-backup-if-mismatch --forward < "$P/beenden-fest.patch" || { echo "Beenden-Korrektur passt nicht auf vala-panel-appmenu $V"; exit 1; }
# "Beenden" im Programm-Menue: Fenster hoeflich schliessen wie am Mac statt SIGQUIT an den D-Bus-Prozess
patch -p0 --no-backup-if-mismatch --forward < "$P/beenden-wie-am-mac.patch" || { echo "Beenden-wie-am-Mac passt nicht auf vala-panel-appmenu $V"; exit 1; }
# nur Xfce bauen: andere Fassungen aus rules und control nehmen
sed -i -e 's/-Dvalapanel=enabled/-Dvalapanel=disabled/' -e 's/-Dmate=enabled/-Dmate=disabled/' \
       -e 's/-Dbudgie=enabled/-Dbudgie=disabled/' -e 's/dh_missing --fail-missing/dh_missing/' \
       -e 's/^\trm debian/\trm -f debian/' -e 's/^\trmdir /\t-rmdir /' debian/rules
python3 -I - debian/control <<'PY'
import sys
p = sys.argv[1]; teile = open(p).read().split("\n\n")
# nur das Xfce-Modul ausliefern; die gemeinsamen Dateien (Uebersetzungen) bleiben die von Ubuntu.
# vala-panel-appmenu-common bleibt in der Liste (zwei Pakete: dh sammelt in debian/tmp), wird aber nicht verwendet.
weg = ("budgie-appmenu-applet", "mate-applet-appmenu", "vala-panel-appmenu")
teile = [t for t in teile if not (t.startswith("Package: ") and t.split("\n")[0][9:].strip() in weg)]
teile = [t.replace("vala-panel-appmenu-common (= ${source:Version})", "vala-panel-appmenu-common (>= ${source:Upstream-Version})") for t in teile]
import re
for x in ("budgie-core-dev", "libmate-panel-applet-dev", "libvalapanel-dev"):
    # nur den Eintrag entfernen, nicht die ganze Zeile (die erste beginnt mit "Build-Depends:")
    teile[0] = re.sub(r"(?m)(^Build-Depends:[ \t]*|^[ \t]+)" + re.escape(x) + r"[^,\n]*,[ \t]*\n?", r"\1", teile[0])
teile[0] = re.sub(r"(?m)^Build-Depends:[ \t]*\n[ \t]+", "Build-Depends: ", teile[0])
open(p, "w").write("\n\n".join(teile))
PY
sed -i '/gschema/d' debian/vala-panel-appmenu-common.install   # Schema gibt es nur mit Vala-Panel/MATE/Budgie
grep -q '^Package: xfce4-appmenu-plugin' debian/control || { echo "debian/control unerwartet"; exit 1; }
{ printf 'vala-panel-appmenu (%s) noble; urgency=medium\n\n' "$NEU"
  printf '  * Keep the menu model alive during GetLayout calls: fixes use-after-free crash (boskoop).\n'
  printf '  * Show the menu bar the desktop window exports instead of the folder list (boskoop).\n'
  printf '  * Show desktop keeps the menu of the app in front until an object on the desktop is clicked (boskoop).\n'
  printf '  * After the red button the app stays in front without a window: its menu stays, like on the Mac (boskoop).\n'
  printf '  * Until the desktop exports its menu after login show its name, not the folder list (boskoop).\n'
  printf '  * Keep the BAMF matcher until the process ends: fixes heap corruption when the plugin quits (boskoop).\n'
  printf '  * Quit closes the windows of the app and ends it politely instead of sending SIGQUIT (boskoop).\n'
  printf '  * Build only the Xfce plugin.\n\n'
  printf ' -- boskoop <boskoop@localhost>  %s\n\n' "$(date -R)"; cat debian/changelog; } > debian/changelog.neu
mv debian/changelog.neu debian/changelog
DEB_BUILD_OPTIONS="nocheck nodoc ${DEB_BUILD_OPTIONS:-}" dpkg-buildpackage -b -us -uc -d >../bau.log 2>&1 || { tail -30 ../bau.log; exit 1; }
mkdir -p "$ZIEL"; cp ../xfce4-appmenu-plugin_${NEU}_*.deb "$ZIEL/"
echo "Menue-Modul gebaut: $(ls "$ZIEL"/xfce4-appmenu-plugin_${NEU}_*.deb)"
