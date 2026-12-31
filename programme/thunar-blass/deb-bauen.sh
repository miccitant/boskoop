#!/bin/sh
# Baut Thunar (Finder) aus der Linux-Mint-Quelle mit fuenf Aenderungen:
# versteckte Dateien (".name") erscheinen blass und grau wie im Mac-Finder (versteckt-blass.patch),
# die Leertaste zeigt die Uebersicht wie am Mac (uebersicht.patch, ruft boskoop-uebersicht auf),
# Umbenennen geschieht direkt im Fenster statt in einem eigenen Dialog (umbenennen.patch)
# das Infofenster folgt der Auswahl wie der Finder-Informationen-Inspektor (info-folgt.patch)
# und der Finder-Ausbau (finder-ausbau.patch): Spaltenansicht (Cmd+3) mit Vorschau-Spalte und ziehbaren Spaltenbreiten, Symbolleiste
# wie im Finder (Darstellung, Sortieren, Teilen, Tags, Aktion, Neuer Ordner, Papierkorb, Informationen,
# Uebersicht, Pfad, Auswerfen, Mit Server verbinden, Brieftaube, Abstaende) und "Symbol und Text".
# ⌘-Klick auf den Ordnernamen im Fenstertitel zeigt alle uebergeordneten Ordner wie im Finder (pfadmenue.patch,
# braucht den boskoop-Fenstermanager ab +genie28, der den Klick weiterreicht).
# Farbige Tags stehen in einer eigenen Liste "Tags" unter "Netzwerk", nur die gerade vergebenen; ein Klick zeigt nur die
# markierten Dateien, ohne Ueberordner, und Dateien auf einen Tag ziehen gibt ihnen den Tag (tags-liste.patch).
# Start:  sh deb-bauen.sh ZIELORDNER [MINT-VERSION]
# Ohne Version wird die bekannte 4.18.8+mint1 gebaut (Pruefsumme fest eingetragen).
# Mit Version (so ruft es die boskoop-Wache nach einem Mint-Update auf) kommt die Quelle
# von Linux Mint, geprueft wie bei apt (quelle-holen.sh: signierte Paketliste). Passt die Aenderung nicht mehr, bricht es ab und Thunar bleibt normal.
# Der Benutzerordner und Schreibtisch, Dokumente, Downloads, Musik, Bilder, Oeffentlich und Videos lassen sich wie am Mac
# nicht in den Papierkorb legen, loeschen, verschieben oder umbenennen (schutz.patch, Hinweis statt Fehler).
# Neuer Ordner (Cmd+Shift+N) wie im Finder: ohne Dialog sofort "Neuer Ordner", das Namensfeld geht direkt im Fenster auf;
# in der Spaltenansicht kommt er in den markierten Ordner (neuer-ordner.patch).
# Rueckgaengig (Cmd+Z) gilt wie am Mac auch fuer das, was Dock und Schreibtisch in den Papierkorb legen, kopieren oder
# umbenennen: ein Verlauf fuer alles, auch ohne offenes Fenster (rueckgaengig.patch). Dazu kein Haenger mehr, wenn beim
# Start der Spuernase gerade jemand nach ihr fragt.
# ⌥ (alt) in offenen Menues zeigt wie am Mac den verwandten Befehl: Sofort loeschen, Als Pfadname kopieren, Hierher
# bewegen, Immer oeffnen mit ... (alt-menue.patch; das Umschalten selbst macht mac-kuerzel/alt.h).
# Symbolleiste (symbolleiste.patch): ruhige Leiste in der Farbe der Titelleiste, eigene Symbole (leiste-symbole/, je ein Pixel in
# der Akzentfarbe) und "Symbolleiste anpassen" als Blatt unter der Leiste, aus dem man Symbole hinauf- und herauszieht.
# Ordner springen auf, wenn man beim Ziehen kurz darueber wartet, und auf Wunsch faerbt ein Tag die ganze Zeile
# (aufspringen.patch; Schalter misc-spring-folders und misc-tag-row-color, Systemeinstellungen > Schreibtisch & Dock).
# Ein geoeffneter Tag zeigt die Dateien selbst statt der Verknuepfungen darauf (tags-echt.patch): mit farbigem Punkt,
# Umbenennen, Loeschen, Bewegen und Tag wegnehmen treffen die echte Datei, und Tags folgen umbenannten und bewegten Dateien.
# Bauabhaengigkeiten: siehe debian/control der Quelle (iso-bauen.sh installiert sie).
set -e
ZIEL=$(realpath -m "${1:?Zielordner fehlt}")
P=$(cd "$(dirname "$0")" && pwd)
FEST=4.18.8+mint1
V=${2:-$FEST}
NEU=$V+blass21
ls "$ZIEL"/thunar_${NEU}_*.deb >/dev/null 2>&1 && { echo "Thunar schon gebaut."; exit 0; }
Q=$(cd "$(dirname "$0")" && pwd); Q=$(ls "$Q/../quelle-holen.sh" "$Q/../updatefest/quelle-holen.sh" 2>/dev/null | head -1)
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; cd "$W"
M1=https://ftp.fau.de/mint/packages; M2=http://packages.linuxmint.com
if [ "$V" = "$FEST" ]; then
    T=thunar_4.18.8%2Bmint1.tar.xz
    curl -fsSL --connect-timeout 20 --retry 3 --retry-all-errors --retry-delay 10 -m 300 -o quelle.tar.xz "$M1/pool/upstream/t/thunar/$T" || \
        curl -fsSL --connect-timeout 20 --retry 3 --retry-all-errors --retry-delay 10 -m 300 -o quelle.tar.xz "$M2/pool/upstream/t/thunar/$T"
    echo "9c6ff877a6cba3b1dbdfce3bf1b3457a60d6744c3e2dac779100ba0c3e7c9322  quelle.tar.xz" | sha256sum -c
    mkdir quelle; tar xJf quelle.tar.xz -C quelle --strip-components=1
else
    C=$(. /etc/os-release; echo "$VERSION_CODENAME")
    D=$(sh "$Q" thunar "$V" upstream "$C" $M1 $M2)
    dpkg-source -x "$D" quelle >/dev/null
fi
cd quelle
for p in versteckt-blass uebersicht umbenennen info-folgt finder-ausbau pfadmenue tags-liste schutz neuer-ordner rueckgaengig alt-menue symbolleiste aufspringen tags-echt; do
    patch -p0 --no-backup-if-mismatch --forward < "$P/$p.patch" || { echo "Aenderung $p passt nicht auf Thunar $V"; exit 1; }
done
{ printf 'thunar (%s) noble; urgency=medium\n\n' "$NEU"
  printf '  * Show hidden files dimmed like the macOS Finder (boskoop).\n'
  printf '  * Holding Option (Alt) in an open menu shows the related command, like on the Mac: delete immediately, copy as pathname, move item here, always open with (boskoop).\n'
  printf '  * Space bar shows Quick Look via boskoop-uebersicht; it follows the selection, Space or Esc closes it (boskoop).\n'
  printf '  * Rename files in place like the macOS Finder, with a solid field wide enough for the name (boskoop).\n'
  printf '  * Properties window follows the selection like the Finder inspector (boskoop).\n'
  printf '  * Column view (Ctrl+3), gallery view (Ctrl+4) and a Finder-like toolbar you can rearrange by Ctrl-dragging (boskoop).\n'
  printf '  * Drag the line after a column in the column view to resize it, each folder keeps its width; double click fits the names (boskoop).\n'
  printf '  * Toolbar menus (sort, share, tags, path): choosing an entry works again (boskoop).\n'
  printf '  * Inline rename renames the file being edited, even if a new file appears above it meanwhile (boskoop).\n'
  printf '  * Cmd-click on the folder name in the window title lists all enclosing folders, like the Finder; choosing one opens it in the same window (boskoop).\n'
  printf '  * Cmd-click folder menu opens under the title also on Retina screens (scale 2), not beside the window (boskoop).\n'
  printf '  * Colour tags get their own list below Network with only the tags in use; a tag shows just its files (boskoop).\n'
  printf '  * Like on the Mac, the home folder and Desktop, Documents, Downloads, Music, Pictures, Public and Videos cannot be trashed, deleted, moved or renamed; a short notice says why (boskoop).\n'
  printf '  * New Folder works like the Finder: no dialog, the folder is made at once and its name field opens in place; in the column view it goes into the selected folder (boskoop).\n'
  printf '  * Undo also covers what the dock and the desktop move to the trash, copy, move or rename; the history survives the last window; no more hang when a D-Bus call arrives during startup (boskoop).\n'
  printf '  * New look of the toolbar with its own set of symbols, and a sheet to customise it by dragging, like the Finder (boskoop).\n'
  printf '  * Folders spring open when files are held over them while dragging; optionally a tag tints the whole row (boskoop).\n'
  printf '  * An open tag lists the tagged files themselves instead of links: they show their dot, and renaming, deleting or removing the tag acts on the file; tags follow renamed and moved files (boskoop).\n\n'
  printf ' -- boskoop <boskoop@localhost>  %s\n\n' "$(date -R)"; cat debian/changelog; } > debian/changelog.neu
mv debian/changelog.neu debian/changelog
dpkg-buildpackage -b -us -uc >../bau.log 2>&1 || { tail -30 ../bau.log; exit 1; }
mkdir -p "$ZIEL"; cp ../*_${NEU}_*.deb "$ZIEL/"
rm -f "$ZIEL"/*-dev_${NEU}_*.deb
echo "Thunar gebaut: $(ls "$ZIEL"/*_${NEU}_*.deb | wc -l) Pakete"
