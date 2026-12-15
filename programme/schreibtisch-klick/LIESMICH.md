# Klick auf den Schreibtisch (schreibtisch-klick)

Wie am Mac (macOS Sonoma, „Klicken auf das Hintergrundbild, um den Schreibtisch anzuzeigen“):

- Ein Klick auf eine **freie Stelle** des Schreibtischs schiebt alle Fenster an den Bildschirmrand.
- Der nächste Klick auf den Schreibtisch (auch auf einen der Fensterstreifen am Rand) holt sie zurück.
- Klicks auf Symbole, Doppelklicks, Ziehen (Auswahlrahmen), Rechtsklick und Klicks mit ⇧/⌘/⌥/⌃ bleiben wie bisher.

Die Bewegung der Fenster macht der Fenstermanager (`fenster-genie/schreibtisch.patch`); dieses Programm
ändert nur das Schreibtisch-Programm `xfdesktop4` (`klick.patch`): Es meldet einen Klick ins Leere per
`_NET_SHOWING_DESKTOP` an den Fenstermanager, genau wie die Geste (vier Finger spreizen), die aktive Ecke
unten rechts und ⌘F3.

- Für ein Konto abschalten: `touch ~/.config/boskoop/kein-schreibtisch-klick` (wirkt sofort).
- Für alle: `sudo sh zurueck.sh` (Ubuntus Fassung, die Wache baut sie nicht mehr neu).

## Spürnase-Menü oben auch am Schreibtisch (`menue.patch`)

Wie der Finder am Mac: Ist der Schreibtisch vorne oder gar kein Fenster offen, zeigt die Menüleiste oben das
Spürnase-Menü statt einer Ordnerliste: Programm-Menü (Einstellungen, Schreibtisch-Einstellungen, Papierkorb leeren),
Datei (Neues Spürnase-Fenster ⌘N, Neuer Ordner ⇧⌘N, Öffnen ⌘O, Informationen ⌘I, Umbenennen, In den Papierkorb ⌘⌫,
Sofort löschen), Bearbeiten (⌘X ⌘C ⌘V ⌘A), Ansicht (Symbole aufräumen, Neu laden, Nächster Hintergrund),
Gehe zu (Schreibtisch ⇧⌘D, Dokumente ⇧⌘O, Downloads ⌥⌘L, Benutzerordner ⇧⌘H, Netzwerk ⇧⌘K, Papierkorb) und Hilfe.
Die Befehle wirken auf die ausgewählten Symbole; ohne Auswahl sind sie grau. Die Menütitel kommen aus Thunars
Übersetzung, damit die Leiste beim Wechsel zwischen Schreibtisch und Spürnase-Fenster gleich bleibt.

Technisch: `xfdesktop` legt das Menü (GMenuModel + Aktionen) unter `/org/boskoop/Schreibtisch` auf den Sitzungs-Bus und
schreibt die `_GTK_*_OBJECT_PATH`-Angaben an sein Fenster. Das Menü-Modul oben braucht dazu `appmenu-fest/schreibtisch-menue.patch`
(sonst zeigt es am Schreibtisch immer seine eigene Ordnerliste).

Gebaut wird `xfdesktop4` von der boskoop-Wache auf jedem Rechner (Kennung `+klick2`), nach jedem Update neu.
