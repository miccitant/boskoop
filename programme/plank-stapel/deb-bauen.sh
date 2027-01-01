#!/bin/sh
# Baut das Dock (Plank) aus der Ubuntu-Quelle mit einer Aenderung (stapel.patch):
# Ordner im Dock sind Stapel wie am Mac. Klick zeigt den Inhalt als Faecher, Raster oder Liste,
# Rechtsklick: Sortieren nach, Anzeigen als (Ordner/Stapel), Inhalt anzeigen als (Faecher, Raster,
# Liste, Automatisch). Dateien auf den Stapel ziehen legt sie in den Ordner.
# Start:  sh deb-bauen.sh ZIELORDNER [UBUNTU-VERSION]
# Ohne Version wird die bekannte 0.11.89-4ubuntu5 gebaut. Die Quelle kommt immer von Ubuntu,
# geprueft wie bei apt (quelle-holen.sh: signierte Paketliste). Passt die Aenderung nicht mehr,
# bricht es ab und das Dock bleibt normal.
# Bauabhaengigkeiten: siehe debian/control der Quelle (iso-bauen.sh und die Wache installieren sie).
set -e
ZIEL=$(realpath -m "${1:?Zielordner fehlt}")
P=$(cd "$(dirname "$0")" && pwd)
V=${2:-0.11.89-4ubuntu5}
NEU=$V+stapel43
ls "$ZIEL"/plank_${NEU}_*.deb >/dev/null 2>&1 && { echo "Dock schon gebaut."; exit 0; }
Q=$(ls "$P/../quelle-holen.sh" "$P/../updatefest/quelle-holen.sh" 2>/dev/null | head -1)
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; cd "$W"
U1=http://archive.ubuntu.com/ubuntu; U2=http://de.archive.ubuntu.com/ubuntu
D=$(sh "$Q" plank "$V" universe "noble noble-updates noble-security" $U1 $U2)
dpkg-source -x "$D" quelle >/dev/null
cd quelle
patch -p0 --no-backup-if-mismatch --forward < "$P/stapel.patch" || { echo "Aenderung passt nicht auf Plank $V"; exit 1; }
# Papierkorb-Symbol zeigt "voll" verlaesslich (beobachtet den Papierkorb-Ordner direkt, nicht nur gvfs)
patch -p0 --no-backup-if-mismatch --forward < "$P/papierkorb-voll.patch" || { echo "Papierkorb-Symbol-Aenderung passt nicht auf Plank $V"; exit 1; }
# fluessige Vergroesserung: Zwischengroessen werden aus einem grossen Bild skaliert statt neu gezeichnet
patch -p0 --no-backup-if-mismatch --forward < "$P/zoom-fluessig.patch" || { echo "Zoom-Aenderung passt nicht auf Plank $V"; exit 1; }
# minimierte Fenster als eigene Symbole rechts im Dock (Bild vom Fenstermanager fenster-genie)
patch -p0 --no-backup-if-mismatch --forward < "$P/minimiert.patch" || { echo "Minimiert-Aenderung passt nicht auf Plank $V"; exit 1; }
# Finder fest ganz links, Papierkorb fest ganz rechts
patch -p0 --no-backup-if-mismatch --forward < "$P/mac-ordnung.patch" || { echo "Ordnungs-Aenderung passt nicht auf Plank $V"; exit 1; }
# Meldungen sicher formatieren (lange/kaputte Meldungen liessen pcre2 und damit das Dock abstuerzen)
patch -p0 --no-backup-if-mismatch --forward < "$P/log-sicher.patch" || { echo "Log-Aenderung passt nicht auf Plank $V"; exit 1; }
# Papierkorb: "Zuruecklegen" funktioniert (Rueckfall auf Kopieren, Ordner anlegen, nichts ueberschreiben)
patch -p0 --no-backup-if-mismatch --forward < "$P/papierkorb-zuruecklegen.patch" || { echo "Papierkorb-Aenderung passt nicht auf Plank $V"; exit 1; }
# Papierkorb entleeren: Mac-Hinweisfenster und Rascheln (boskoop-papierkorb-leeren, falls vorhanden)
patch -p0 --no-backup-if-mismatch --forward < "$P/papierkorb-leeren.patch" || { echo "Entleeren-Aenderung passt nicht auf Plank $V"; exit 1; }
# ausgeblendetes Dock klappt an der ganzen Bildschirmkante auf, nicht nur unter dem Dock (wie am Mac)
patch -p0 --no-backup-if-mismatch --forward < "$P/kante.patch" || { echo "Kanten-Aenderung passt nicht auf Plank $V"; exit 1; }
# Apps links, Strich, Ordner und Papierkorb rechts (wie am Mac; Systemeinstellungen > Dock)
patch -p0 --no-backup-if-mismatch --forward < "$P/ordnung-strich.patch" || { echo "Ordnungs-Strich-Aenderung passt nicht auf Plank $V"; exit 1; }
# Symbol huepft wie am Mac weiter, bis das Programm ein Fenster zeigt; bei "Bewegung reduzieren" ruhig abgedunkelt
patch -p0 --no-backup-if-mismatch --forward < "$P/startet.patch" || { echo "Start-Aenderung passt nicht auf Plank $V"; exit 1; }
# langes Druecken auf ein Dock-Symbol (z.B. Papierkorb) oeffnet sein Kontextmenue (wie am Mac)
patch -p0 --no-backup-if-mismatch --forward < "$P/lange-druecken.patch" || { echo "Lang-Druecken-Aenderung passt nicht auf Plank $V"; exit 1; }
# Schreibtisch zeigen: weggeschobene Fenster bekommen kein Minimiert-Symbol im Dock
patch -p0 --no-backup-if-mismatch --forward < "$P/schreibtisch-zeigen.patch" || { echo "Schreibtisch-Aenderung passt nicht auf Plank $V"; exit 1; }
# weichere Lupe: etwas breiter, Nachbarn wachsen und schrumpfen ohne Ruck (wie am Mac)
patch -p0 --no-backup-if-mismatch --forward < "$P/lupe-weich.patch" || { echo "Lupen-Aenderung passt nicht auf Plank $V"; exit 1; }
# kurzer Knuell-Ton, wenn etwas in den Papierkorb kommt (boskoop-ton trash-add, wie am Mac)
patch -p0 --no-backup-if-mismatch --forward < "$P/papierkorb-ton.patch" || { echo "Papierkorb-Ton-Aenderung passt nicht auf Plank $V"; exit 1; }
# Genie-Ziel: das neue Minimiert-Symbol kommt vor den Papierkorb, das mittige Dock rueckt dabei ein halbes Symbol
patch -p0 --no-backup-if-mismatch --forward < "$P/genie-ziel.patch" || { echo "Genie-Ziel-Aenderung passt nicht auf Plank $V"; exit 1; }
# ruhigeres Huepfen (niedriger, etwas langsamer, keine Schlieren) und Schluss, wenn der Start gleich wieder endet
patch -p0 --no-backup-if-mismatch --forward < "$P/huepfen-ruhig.patch" || { echo "Huepf-Aenderung passt nicht auf Plank $V"; exit 1; }
# Programm ins Dock ziehen: die Nachbarn gehen weich auseinander und machen genau einem Symbol Platz (wie am Mac)
patch -p0 --no-backup-if-mismatch --forward < "$P/luecke.patch" || { echo "Luecken-Aenderung passt nicht auf Plank $V"; exit 1; }
# deutlicher Punkt unter laufenden Programmen wie am Mac (fest, hell auf dunklem Dock, ein Punkt pro Programm)
patch -p0 --no-backup-if-mismatch --forward < "$P/punkt.patch" || { echo "Punkt-Aenderung passt nicht auf Plank $V"; exit 1; }
# nur geschlossene Fenster (roter Knopf, Programm laeuft weiter) bekommen kein Minimiert-Symbol
patch -p0 --no-backup-if-mismatch --forward < "$P/nur-zu.patch" || { echo "Nur-zu-Aenderung passt nicht auf Plank $V"; exit 1; }
# Dock-Klick auf ein Programm, dessen Fenster nur geschlossen sind: neues Fenster wie am Mac, nicht das alte
patch -p0 --no-backup-if-mismatch --forward < "$P/nur-zu-neu.patch" || { echo "Nur-zu-Neu-Aenderung passt nicht auf Plank $V"; exit 1; }
# Programm auf den Papierkorb ziehen loescht es wie am Mac (boskoop-programm-entfernen fragt vorher)
patch -p0 --no-backup-if-mismatch --forward < "$P/programm-loeschen.patch" || { echo "Programm-Loeschen-Aenderung passt nicht auf Plank $V"; exit 1; }
# ausgeblendetes Dock: Zeiger sparsam beobachten (eine Anfrage statt drei, langsamer solange er ruht; schont den Akku)
patch -p0 --no-backup-if-mismatch --forward < "$P/kante-sparsam.patch" || { echo "Kanten-Spar-Aenderung passt nicht auf Plank $V"; exit 1; }
# laufendes Programm gehoert zum festen Symbol, auch wenn bamf die System-Datei statt der eigenen Kopie
# (~/.local/share/applications, eigene Namen wie Spuernase) nennt: sonst stand es ein zweites Mal im Dock
patch -p0 --no-backup-if-mismatch --forward < "$P/gleiche-id.patch" || { echo "Zuordnungs-Aenderung passt nicht auf Plank $V"; exit 1; }
# minimiertes Fenster ohne Bild vom Fenstermanager: kleines Fenster statt eines zweiten App-Symbols
patch -p0 --no-backup-if-mismatch --forward < "$P/minimiert-ohne-bild.patch" || { echo "Minimiert-Bild-Aenderung passt nicht auf Plank $V"; exit 1; }
# zweiter Bildschirm: rueckt ein Bildschirm nur an eine andere Stelle, geht das Dock mit
patch -p0 --no-backup-if-mismatch --forward < "$P/bildschirme.patch" || { echo "Bildschirm-Aenderung passt nicht auf Plank $V"; exit 1; }
# Dock kommt gerade hoch, die Lupe erst danach (beides zugleich sah aus, als rutsche es schraeg herein)
patch -p0 --no-backup-if-mismatch --forward < "$P/gerade-hoch.patch" || { echo "Gerade-hoch-Aenderung passt nicht auf Plank $V"; exit 1; }
# Benutzerordner, Schreibtisch, Dokumente, Downloads ... nimmt der Papierkorb nicht an (wie am Mac und in der Spuernase)
patch -p0 --no-backup-if-mismatch --forward < "$P/papierkorb-schutz.patch" || { echo "Papierkorb-Schutz-Aenderung passt nicht auf Plank $V"; exit 1; }
# Ordner und Dateien ins Dock ziehen wie am Mac: Luecke zwischen den Ordnern (auch vor dem Papierkorb), mitten auf einem
# Stapel in den Ordner (mit Hinweis), der Papierkorb sagt, dass der Schreibtisch & Co. nicht geloescht werden koennen
patch -p0 --no-backup-if-mismatch --forward < "$P/ablegen.patch" || { echo "Ablege-Aenderung passt nicht auf Plank $V"; exit 1; }
# was in den Papierkorb gezogen wird, legt die Spuernase hinein: damit holt "Rueckgaengig" (Cmd+Z) es zurueck wie am Mac
patch -p0 --no-backup-if-mismatch --forward < "$P/papierkorb-rueckgaengig.patch" || { echo "Papierkorb-Rueckgaengig-Aenderung passt nicht auf Plank $V"; exit 1; }
# Rechtsklick: "Ausblenden"; ⌥ (alt) im offenen Menue zeigt wie am Mac "Andere ausblenden", "Sofort beenden", bei der
# Spuernase "Neu starten" und beim Papierkorb das Entleeren ohne Rueckfrage (Umschalten: mac-kuerzel/alt.h)
patch -p0 --no-backup-if-mismatch --forward < "$P/alt-menue.patch" || { echo "Alt-Menue-Aenderung passt nicht auf Plank $V"; exit 1; }
# Fenster verschieben (Zeiger mit vier Pfeilen): die Lupe folgt dem Zeiger, statt an einer Stelle stehen zu bleiben
patch -p0 --no-backup-if-mismatch --forward < "$P/zeiger-folgen.patch" || { echo "Zeiger-Folgen-Aenderung passt nicht auf Plank $V"; exit 1; }
# offener Stapel: das Dock-Symbol wird wie am Mac zum Pfeil nach unten, Faecher und Raster wandern mit der Lupe mit
patch -p0 --no-backup-if-mismatch --forward < "$P/faecher-mit.patch" || { echo "Faecher-Aenderung passt nicht auf Plank $V"; exit 1; }
# Genie-Effekt: Plaetze der minimierten Fenster bei jedem Bild melden, Luecke bis das Fenster angekommen ist
patch -p0 --no-backup-if-mismatch --forward < "$P/genie-exakt.patch" || { echo "Genie-Exakt-Aenderung passt nicht auf Plank $V"; exit 1; }
# Zeitlupe mit gedrueckter ⇧ wie am Mac: Ordner gehen langsam auf, das Fensterbild wartet auf das langsame Fenster
patch -p0 --no-backup-if-mismatch --forward < "$P/zeitlupe.patch" || { echo "Zeitlupe-Aenderung passt nicht auf Plank $V"; exit 1; }
{ printf 'plank (%s) noble; urgency=medium\n\n' "$NEU"
  printf '  * Folders in the dock are stacks like on the Mac: fan, grid or list (boskoop).\n'
  printf '  * Dock menus have Hide; holding Option (Alt) shows Hide Others, Force Quit, Relaunch (file manager) and emptying the trash without asking, like on the Mac (boskoop).\n'
  printf '  * Trash icon also watches the local trash folder, so it shows "full" after gvfsd-trash restarts (boskoop).\n'
  printf '  * Smooth magnification: zoomed icon sizes are scaled from one cached surface (boskoop).\n'
  printf '  * Minimized windows get their own item at the right end of the dock (boskoop).\n'
  printf '  * Stacks: "Open in Sniffer" instead of Apple'"'"'s name "Finder" (boskoop).\n'
  printf '  * Sniffer (file manager, like the Finder) always first, trash always last, neither movable nor removable (boskoop).\n'
  printf '  * Logger: no regex on long or invalid UTF-8 messages, fixes crash at first login (boskoop).\n'
  printf '  * Trash: restoring a file works (move with copy fallback, create folder, no overwrite) (boskoop).\n'
  printf '  * Hidden dock is revealed anywhere along its screen edge, like on the Mac (boskoop).\n'
  printf '  * Trash: emptying uses boskoop-papierkorb-leeren (Mac-style alert, sound) when installed (boskoop).\n'
  printf '  * Apps left, divider, folders and trash right, like on the Mac; switchable in System Settings (boskoop).\n'
  printf '  * Launching: the icon bounces like a ball (like on the Mac: full hops until the app shows a window, then two small settling hops); with reduced motion it stays dimmed instead (boskoop).\n'
  printf '  * Click and hold on a dock item (e.g. the trash) opens its menu, like on the Mac (boskoop).\n'
  printf '  * Show Desktop: windows pushed aside get no minimized item in the dock (boskoop).\n'
  printf '  * Softer magnification: slightly wider, neighbours grow and shrink without a jump, zoom eases out both ways and reverses smoothly (boskoop).\n'
  printf '  * Trash: short crumple sound when something is moved to the trash, like on the Mac (boskoop).\n'
  printf '  * Genie target: minimized windows land exactly where their new dock item appears (before the trash, centred dock shift) (boskoop).\n'
  printf '  * Calmer launch bounce (lower, a little slower, no smearing on old displays); stops when the launched process ends (e.g. Fruit Basket overlay) and after 10 s at most (boskoop).\n'
  printf '  * Dragging an app onto the dock opens a real gap between two icons that glides along with the pointer; the app lands exactly there (boskoop).\n'
  printf '  * Running apps get a clear solid dot like on the Mac (light on a dark dock, dark on a light one, one dot per app) (boskoop).\n'
  printf '  * Windows only closed with the red button (app keeps running) get no minimized item (boskoop).\n'
  printf '  * Clicking an app whose windows were only closed opens a new window, like on the Mac (boskoop).\n'
  printf '  * Dropping an app (from the Fruit Basket) on the trash deletes the app like on the Mac, after asking (boskoop).\n'
  printf '  * Hidden dock watches the pointer frugally: one X request per look and only 3 looks a second while the pointer rests (saves battery) (boskoop).\n'
  printf '  * Stacks: a list that cannot show no longer keeps the dock from hiding; no stale item after the folder goes away; dropped files from other drives are copied in the background (boskoop).\n'
  printf '  * A running app always joins its pinned item, also when bamf names the system desktop file instead of the user copy with the same ID; no second icon (boskoop).\n'
  printf '  * A minimized window without a picture from the window manager shows a small window with the app icon, not a second app icon (boskoop).\n'
  printf '  * Several displays: the dock follows when its display only moves to another place instead of staying behind (boskoop).\n'
  printf '  * Trash: the home folder and Desktop, Documents, Downloads, Music, Pictures, Public and Videos are not accepted, like on the Mac (boskoop).\n'
  printf '  * Dragging folders and files onto the dock works like on the Mac: a gap opens between the folders (also right before the trash) and the item lands there; on the middle of a stack it goes into the folder with a hint; the trash says right away that Desktop and co. cannot be deleted (boskoop).\n'
  printf '  * Files dropped on the trash go through the file manager, so Undo brings them back, like on the Mac (boskoop).\n'
  printf '  * Magnification follows the pointer while a window is being moved over the dock, instead of staying in one place (boskoop).\n'
  printf '  * Open stacks: the dock icon becomes an arrow, like on the Mac; fan and grid move along with the magnification (boskoop).\n'
  printf '  * Genie effect: the window manager always knows the exact place of every minimized window, also with magnification; the item appears when the window has arrived (boskoop).\n'
  printf '  * Slow motion like on the Mac: stacks open slowly with Shift held, and a minimized window appears when it has arrived (boskoop).\n'
  printf '  * Dock rises straight up, magnification starts afterwards (boskoop).\n\n'
  printf ' -- boskoop <boskoop@localhost>  %s\n\n' "$(date -R)"; cat debian/changelog; } > debian/changelog.neu
mv debian/changelog.neu debian/changelog
# ohne Dokumentation und Tests bauen (spart auf alten Macs viel Zeit)
DEB_BUILD_OPTIONS="nocheck nodoc ${DEB_BUILD_OPTIONS:-}" dpkg-buildpackage -b -us -uc >../bau.log 2>&1 || { tail -30 ../bau.log; exit 1; }
mkdir -p "$ZIEL"; cp ../*_${NEU}_*.deb "$ZIEL/"
rm -f "$ZIEL"/*-dev_${NEU}_*.deb "$ZIEL"/*-doc_${NEU}_*.deb
echo "Dock gebaut: $(ls "$ZIEL"/*_${NEU}_*.deb | wc -l) Pakete"
