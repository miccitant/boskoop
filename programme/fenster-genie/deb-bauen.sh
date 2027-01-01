#!/bin/sh
# Baut den Fenstermanager (xfwm4) aus der Ubuntu-Quelle mit einer Aenderung (genie.patch):
#  - ⌘Tab-Leiste wie am Mac: ein grosses Symbol pro Programm, Q beendet, H blendet aus (cmd-tab.patch)
#  - Genie-Effekt wie am Mac: minimierte Fenster werden ins Dock gesaugt und kommen so zurueck
#    (genau auf ihr Bild dort, auch mit Vergroesserung: genie-exakt.patch, zusammen mit dem Dock)
#  - gruener Fensterknopf macht Vollbild, mit ⌥ (Alt) gedrueckt wird maximiert
#  - Schreibtisch zeigen wie am Mac: Fenster flitzen an den Rand und bleiben als Streifen sichtbar (schreibtisch.patch)
#  - Fenster an den oberen Rand ziehen macht Vollbild, Kacheln auf Wunsch mit Abstand (kacheln.patch)
#  - neue Fenster blenden weich ein statt schlagartig da zu sein (einblenden.patch)
#  - neue Fenster wachsen dabei leicht, geschlossene blenden weich aus (weich.patch)
#  - Schreibtisch zeigen logisch wie am Mac: ohne Fenster kein leerer Rahmen, neues Fenster oder
#    Schreibtischwechsel holen die Fenster zurueck (schreibtisch-logik.patch)
#  - gesperrt nur die Sperre malen, kein Aufblitzen des Schreibtischs nach dem Aufwachen (sperre-dunkel.patch); kurz nach dem Aufwachen ganz schwarz, bis die Passwortabfrage steht
#  - als undurchsichtig gemeldete Fensterteile kopieren statt mischen, keine Dock-Schlieren auf Electron-Fenstern (undurchsichtig.patch)
#  - Fenster bleiben beim An- und Abstecken auf ihrem Bildschirm (bildschirme.patch)
#  - Schreibtisch zeigen mit mehreren Bildschirmen: Fenster gleiten an den Rand ihres eigenen, Rahmen je Bildschirm
#    (schreibtisch-bildschirme.patch)
#  - Bildschirme uebereinander: Fenster gleiten beim Ziehen frei durch die Menueleiste (ziehen-bildschirme.patch)
#  - Hintergrundbild steht beim Umstellen der Bildschirme nie gekachelt da (nicht-kacheln.patch)
#  - minimierte Fenster gehen nach dem Anmelden sichtbar auf, nicht nur als Symbol im Dock (anmelden-sichtbar.patch)
#  - Vollbild bleibt Vollbild, waehrend am anderen Bildschirm gearbeitet wird (vollbild-bildschirm.patch)
#  - Klick auf den leeren Schreibtisch ohne Fenster: Tasten wie Cmd+Z gehen weiter dorthin (schreibtisch-fokus.patch)
#  - roter Knopf schliesst nur das Fenster, das Programm laeuft weiter wie am Mac (nur-zu.patch)
#  - ⌥-Doppelklick auf die Titelleiste rollt ein Fenster ein und aus (einrollen.patch)
# Start:  sh deb-bauen.sh ZIELORDNER [UBUNTU-VERSION]
# Ohne Version wird die bekannte 4.18.0-1build3 gebaut. Die Quelle kommt immer von Ubuntu,
# geprueft wie bei apt (quelle-holen.sh: signierte Paketliste). Passt die Aenderung nicht mehr,
# bricht es ab und der Fenstermanager bleibt normal.
set -e
ZIEL=$(realpath -m "${1:?Zielordner fehlt}")
P=$(cd "$(dirname "$0")" && pwd)
V=${2:-4.18.0-1build3}
NEU=$V+genie37
ls "$ZIEL"/xfwm4_${NEU}_*.deb >/dev/null 2>&1 && { echo "Fenstermanager schon gebaut."; exit 0; }
Q=$(ls "$P/../quelle-holen.sh" "$P/../updatefest/quelle-holen.sh" 2>/dev/null | head -1)
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; cd "$W"
U1=http://archive.ubuntu.com/ubuntu; U2=http://de.archive.ubuntu.com/ubuntu
D=$(sh "$Q" xfwm4 "$V" universe "noble noble-updates noble-security" $U1 $U2)
dpkg-source -x "$D" quelle >/dev/null
cd quelle
patch -p0 --no-backup-if-mismatch --forward < "$P/genie.patch" || { echo "Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Zoomen wie am Mac: ⌃ (kommt ueber Toshy als Super) + Scrollen, zusaetzlich zu ⌥ + Scrollen
patch -p0 --no-backup-if-mismatch --forward < "$P/zoom.patch" || { echo "Zoom-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Bedienungshilfen: Farbfilter (umkehren, Graustufen, Farbenblindheit) und Zoom per Tastatur (⌥⌘8, ⌥⌘=, ⌥⌘-)
patch -p0 --no-backup-if-mismatch --forward < "$P/bedienungshilfen.patch" || { echo "Bedienungshilfen-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Farbfilter gilt auch nach einem Neustart des Fenstermanagers oder Aus- und Einschalten des Compositors
patch -p0 --no-backup-if-mismatch --forward < "$P/farbfilter-start.patch" || { echo "Farbfilter-Start passt nicht auf xfwm4 $V"; exit 1; }
# ⌘Tab wie am Mac: Aussehen, ein Symbol pro Programm, Q beendet, H blendet aus
patch -p0 --no-backup-if-mismatch --forward < "$P/cmd-tab.patch" || { echo "⌘Tab-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Schreibtisch zeigen wie am Mac: Fenster gleiten an den Rand, bleiben mit dunklem Rand als Streifen sichtbar
patch -p0 --no-backup-if-mismatch --forward < "$P/schreibtisch.patch" || { echo "Schreibtisch-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Fenster nach oben ziehen = Vollbild wie am Mac, Kacheln mit Abstand (Systemeinstellungen > Schreibtisch & Dock)
patch -p0 --no-backup-if-mismatch --forward < "$P/kacheln.patch" || { echo "Kachel-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Neue Fenster blenden weich ein (180 ms), ausser bei "Bewegung reduzieren"
patch -p0 --no-backup-if-mismatch --forward < "$P/einblenden.patch" || { echo "Einblend-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Fenster wie am Mac: beim Oeffnen leicht wachsen (mit Schatten), beim Schliessen weich ausblenden
patch -p0 --no-backup-if-mismatch --forward < "$P/weich.patch" || { echo "Weich-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# gesperrt (Wurzel-Eigenschaft _BOSKOOP_GESPERRT): nur die Sperre malen, darunter schwarz; kein Schreibtisch-Blitzen beim Aufwachen
patch -p0 --no-backup-if-mismatch --forward < "$P/sperre-dunkel.patch" || { echo "Sperre-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# als undurchsichtig gemeldete Fensterteile (Electron/Chromium) mit Src malen: keine Schlieren von Dock und Lupe
patch -p0 --no-backup-if-mismatch --forward < "$P/undurchsichtig.patch" || { echo "Undurchsichtig-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Schreibtisch zeigen wie am Mac (Sonoma): dunkler Rahmen mit runden Ecken, Fenster als gedaempfte Streifen darin
patch -p0 --no-backup-if-mismatch --forward < "$P/rahmen.patch" || { echo "Rahmen-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# roter Knopf wie am Mac: beim letzten Fenster von Browser, Mail, Musik nur das Fenster weg, das Programm laeuft weiter
patch -p0 --no-backup-if-mismatch --forward < "$P/nur-zu.patch" || { echo "Nur-zu-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Schreibtisch zeigen logisch wie am Mac: ohne sichtbares Fenster passiert nichts (kein leerer grauer Rahmen),
# ein neues Fenster oder ein Schreibtischwechsel beendet es und holt alle Fenster zurueck
patch -p0 --no-backup-if-mismatch --forward < "$P/schreibtisch-logik.patch" || { echo "Schreibtisch-Logik passt nicht auf xfwm4 $V"; exit 1; }
# roter Knopf wie am Mac, Teil 2: kein anderes Programm kommt nach vorne; ⌘Tab gibt dem Programm ein neues Fenster
patch -p0 --no-backup-if-mismatch --forward < "$P/nur-zu-mac.patch" || { echo "Nur-zu-Mac-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# roter Knopf, Teil 3: das Programm bleibt vorne, das Menue oben bleibt seines (_BOSKOOP_APP_VORNE)
patch -p0 --no-backup-if-mismatch --forward < "$P/nur-zu-menue.patch" || { echo "Nur-zu-Menue-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Fenster bleiben nicht unsichtbar (Einblenden abgebrochen bei 2 %, Genie-Markierung nach schnellem Hin und Her)
patch -p0 --no-backup-if-mismatch --forward < "$P/unsichtbar.patch" || { echo "Unsichtbar-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Fensterknoepfe wie am Mac: Zeiger auf einem der drei zeigt alle drei in Ampelfarben (sonst Akzentfarbe des Themas)
patch -p0 --no-backup-if-mismatch --forward < "$P/ampel.patch" || { echo "Ampel-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# "Effekt beim Ablegen: Linear" schaltet nur den Genie-Effekt ab (ablegen-ohne-genie), nicht das weiche Oeffnen und Schliessen
patch -p0 --no-backup-if-mismatch --forward < "$P/ablegen.patch" || { echo "Ablegen-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# ⌘-Klick auf den Fenstertitel: Spuernase zeigt die uebergeordneten Ordner wie im Finder (ClientMessage _BOSKOOP_PFADMENUE)
patch -p0 --no-backup-if-mismatch --forward < "$P/pfadmenue.patch" || { echo "Pfadmenue-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Zweiter Bildschirm wie am Mac: Fenster bleiben beim Umstecken auf ihrem Bildschirm und kommen beim Anstecken dorthin zurueck
patch -p0 --no-backup-if-mismatch --forward < "$P/bildschirme.patch" || { echo "Bildschirm-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Schreibtisch zeigen mit mehreren Bildschirmen: jedes Fenster verschwindet am Rand seines eigenen Bildschirms
patch -p0 --no-backup-if-mismatch --forward < "$P/schreibtisch-bildschirme.patch" || { echo "Schreibtisch-Bildschirm-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Bildschirme uebereinander: beim Ziehen haelt die Menueleiste des unteren ein Fenster nicht mehr fest
patch -p0 --no-backup-if-mismatch --forward < "$P/ziehen-bildschirme.patch" || { echo "Zieh-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Hintergrundbild nie kacheln, wenn die Flaeche beim Umstellen der Bildschirme kurz groesser ist als das Bild
patch -p0 --no-backup-if-mismatch --forward < "$P/nicht-kacheln.patch" || { echo "Kachel-frei-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Nach dem Anmelden: war ein Fenster beim Abmelden minimiert, ging das Programm beim ersten Oeffnen nur als Symbol im Dock auf
patch -p0 --no-backup-if-mismatch --forward < "$P/anmelden-sichtbar.patch" || { echo "Anmelde-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Klick auf den leeren Schreibtisch ohne offenes Fenster: der Schreibtisch behaelt die Tastatur (Cmd+Z, Leertaste ...)
patch -p0 --no-backup-if-mismatch --forward < "$P/schreibtisch-fokus.patch" || { echo "Schreibtisch-Fokus-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Vollbild auf einem von mehreren Bildschirmen bleibt vor Leiste und Dock, wenn auf einem anderen gearbeitet wird
patch -p0 --no-backup-if-mismatch --forward < "$P/vollbild-bildschirm.patch" || { echo "Vollbild-Bildschirm-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# ⌥-Doppelklick auf die Titelleiste rollt ein und aus, der einfache Doppelklick behaelt seine eingestellte Aktion
patch -p0 --no-backup-if-mismatch --forward < "$P/einrollen.patch" || { echo "Einroll-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Genie-Effekt trifft genau das Fensterbild im Dock und kommt genau dort wieder heraus (Gegenstueck: plank-stapel/genie-exakt.patch)
patch -p0 --no-backup-if-mismatch --forward < "$P/genie-exakt.patch" || { echo "Genie-Ziel-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
# Zeitlupe mit gedrueckter ⇧ wie am Mac: Ablegen, Zurueckholen, Schreibtisch zeigen (Gegenstueck: plank-stapel/zeitlupe.patch)
patch -p0 --no-backup-if-mismatch --forward < "$P/zeitlupe.patch" || { echo "Zeitlupe-Aenderung passt nicht auf xfwm4 $V"; exit 1; }
{ printf 'xfwm4 (%s) noble; urgency=medium\n\n' "$NEU"
  printf '  * Genie effect when minimizing, green button makes full screen (boskoop).\n'
  printf '  * Zoom the screen with Super (Mac Control) + scroll like on the Mac (boskoop).\n'
  printf '  * Accessibility: colour filters and keyboard zoom via root properties (boskoop).\n'
  printf '  * Cmd+Tab switcher like on the Mac: one big icon per app, Finder always listed, Q quits, H hides (boskoop).\n'
  printf '  * Show desktop like on the Mac: windows slide to the screen edges and stay visible there (boskoop).\n'
  printf '  * Drag a window to the top edge for full screen, optional gaps between tiled windows (boskoop).\n'
  printf '  * New windows fade in softly (260 ms, strong ease-out); off with reduced motion (boskoop).\n'
  printf '  * New windows grow slightly while fading in, closed windows fade out faster (150 ms) and shrink a little, like on the Mac (boskoop).\n'
  printf '  * While locked (_BOSKOOP_GESPERRT on the root window) only the lock screen is painted, over black: no desktop flashes after resume (boskoop).\n'
  printf '  * Parts an ARGB window declares opaque (_NET_WM_OPAQUE_REGION, e.g. Electron) are copied, not blended: no dock/magnifier trails while the app is still drawing (boskoop).\n'
  printf '  * Show desktop: a dark frame with rounded corners around the desktop, windows stay visible in it as dimmed slivers, like on the Mac (boskoop).\n'
  printf '  * Red close button like on the Mac: for listed apps (browsers, mail, music) the last window only fades out, the app keeps running and comes back from the dock (boskoop).\n'
  printf '  * Show desktop like on the Mac: nothing happens without a visible window (no empty frame); a new window or a workspace switch ends it and brings all windows back (boskoop).\n'
  printf '  * Red button, part 2: after the last window is only closed no other app comes to the front, and Cmd+Tab gives the app a new window instead of the closed one (boskoop).\n'
  printf '  * Red button, part 3: the app stays in front without a window (_BOSKOOP_APP_VORNE on the root window), so the menu bar keeps its menu (boskoop).\n'
  printf '  * Windows no longer stay invisible: a fade-in cut short before the first paint restores the opacity, and dropping a genie animation always unhides the window (boskoop).\n'
  printf '  * Colour filter: an already set _BOSKOOP_FARBFILTER is read when compositing starts, and the shader is rebuilt for a new GL context, so the filter survives a window manager restart (boskoop).\n'
  printf '  * Lock: a change of _BOSKOOP_GESPERRT while compositing is off is no longer lost, so the screen does not stay black after unlocking once compositing is back (boskoop).\n'
  printf '  * Red button: a hidden window is only closed for a new one if it supports WM_DELETE_WINDOW (otherwise XKillClient would also kill the new window of the same app) (boskoop).\n'
  printf '  * Window buttons like on the Mac: hovering one of close/minimize/maximize shows all three in their prelight look (traffic lights), otherwise the theme colour (boskoop).\n'
  printf '  * Dock setting "minimize effect: linear" (~/.config/boskoop/ablegen-ohne-genie) only turns off the genie effect; windows keep fading in and out. kein-genie (reduce motion) still turns off all window motion (boskoop).\n'
  printf '  * Cmd-click (or Ctrl-click) on the title of a window with _BOSKOOP_ORDNER sends it _BOSKOOP_PFADMENUE, so the file manager can list the enclosing folders like the Finder; dragging still moves the window (boskoop).\n'
  printf '  * Several displays like on the Mac: windows stay on their display when the arrangement changes, move to the main display when theirs is unplugged and return when it is plugged in again; maximized windows no longer end up below the menu bar (boskoop).\n'
  printf '  * Show desktop with several displays: windows slide to the edge of their own display, never onto the next one, and every display gets its own frame (boskoop).\n'
  printf '  * Displays above each other: a dragged window moves freely through the menu bar between them instead of sticking and jumping (boskoop).\n'
  printf '  * A full-size wallpaper is never tiled while displays are being rearranged (boskoop).\n'
  printf '  * After login, windows that were minimized at logout open visibly (place and size are still restored) instead of only as an item in the dock (boskoop).\n'
  printf '  * Show desktop without a visible window gives the keyboard focus back, so shortcuts on the desktop keep working after a click on it (boskoop).\n'
  printf '  * Several displays: a full-screen window stays above panel and dock while a window on another display has the focus (boskoop).\n'
  printf '  * Option (Alt) double-click on the title bar always shades and unshades the window; the plain double-click keeps its configured action (boskoop).\n'
  printf '  * Genie effect lands exactly on the picture of the window in the dock and starts exactly there, also with magnification; minimizing can be reversed midway (boskoop).\n'
  printf '  * Slow motion like on the Mac: with Shift held, minimizing, restoring and show desktop run ten times slower; holding the show desktop key toggles only once (boskoop).\n\n'
  printf ' -- boskoop <boskoop@localhost>  %s\n\n' "$(date -R)"; cat debian/changelog; } > debian/changelog.neu
mv debian/changelog.neu debian/changelog
DEB_BUILD_OPTIONS="nocheck nodoc ${DEB_BUILD_OPTIONS:-}" dpkg-buildpackage -b -us -uc >../bau.log 2>&1 || { tail -30 ../bau.log; exit 1; }
mkdir -p "$ZIEL"; cp ../xfwm4_${NEU}_*.deb "$ZIEL/"
echo "Fenstermanager gebaut: $(ls "$ZIEL"/*_${NEU}_*.deb | wc -l) Paket"
