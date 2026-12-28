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
Spürnase-Menü statt einer Ordnerliste, aufgebaut wie im Spürnase-Fenster und mit Thunars eigenen Texten
(Übersetzung aus Thunar), damit die Leiste beim Wechsel zwischen Schreibtisch und Fenster gleich bleibt:

- Programm-Menü: Einstellungen ⌘,, Schreibtisch-Einstellungen, Papierkorb leeren ⇧⌘⌫
- Datei: Neues Fenster ⌘N · Öffnen ⌘O, In neuem Fenster öffnen ⇧⌘O, Mit anderer Anwendung öffnen · Ordner erstellen ⇧⌘N,
  Dokument erstellen (Vorlagen + Leere Datei) · Eigenschaften ⌘I · Fenster schließen (grau)
- Bearbeiten: Rückgängig ⌘Z/Wiederholen ⇧⌘Z (Verlauf der Spürnase, `rueckgaengig.patch`) · Ausschneiden, Kopieren, Einfügen, In Ordner einfügen, In den Papierkorb ⌘⌫,
  Löschen · Alles auswählen ⌘A, Muster auswählen ⌘S, Auswahl umkehren, Auswahl aufheben · Verdoppeln, Verknüpfung
  erstellen, Umbenennen F2 · Einstellungen
- Ansicht: Neu laden ⌘R · Verborgene Dateien anzeigen ⌘H · Symbole aufräumen · Vergrößern/Verkleinern/Normale Größe
  (Symbolgröße am Schreibtisch) · Nächster Hintergrund, Schreibtisch-Einstellungen
- Gehe zu: Elternordner, Rechner, Persönlicher Ordner, Schreibtisch, Dokumente, Downloads, Neueste, Papierkorb, Vorlagen,
  Dateisystem, Netzwerk, Ort öffnen ⌘L, Suche nach Dateien ⌘F (öffnet die Lupe)
- Lesezeichen: Lesezeichen hinzufügen ⌘D + die Lesezeichen der Seitenleiste · Hilfe (boskoop-Hilfe)

Die Befehle wirken auf die ausgewählten Symbole; was nicht passt, ist grau. Die Tasten wirken auch direkt am Schreibtisch.
Verdoppeln läuft über die Spürnase (D-Bus `CopyTo`, mit Fortschritt), Verknüpfungen heißen wie dort „Verknüpfung mit …“.

Technisch: `xfdesktop` legt das Menü (GMenuModel + Aktionen) unter `/org/boskoop/Schreibtisch` auf den Sitzungs-Bus und
schreibt die `_GTK_*_OBJECT_PATH`-Angaben an sein Fenster. Das Menü-Modul oben braucht dazu `appmenu-fest/schreibtisch-menue.patch`
(sonst zeigt es am Schreibtisch immer seine eigene Ordnerliste).

Gebaut wird `xfdesktop4` von der boskoop-Wache auf jedem Rechner (Kennung `+klick2`), nach jedem Update neu.

## Untermenüs im Rechtsklickmenü (`untermenue.patch`)

xfdesktop 4.18 übernimmt die eigenen Aktionen der Spürnase (Thunar-Erweiterungen, z. B. „Tags“) nur als flache
Einträge: ein Eintrag mit Untermenü klappte am Schreibtisch nicht auf. Der Patch baut das Untermenü wie in der
Spürnase nach, so dass Rechtsklick › Tags › Rot usw. auch auf dem Schreibtisch geht.

## Ruhiges Hintergrundbild mit mehreren Bildschirmen (`bildschirme.patch`)

xfdesktop warf bei jedem Umstellen der Bildschirme alle Hintergrundbilder weg und lud sie aus den Dateien neu; solange
war der Schreibtisch leer. Jetzt wird ein passendes Bild weiterbenutzt, sonst steht es vergrößert da, bis das scharfe
fertig ist. Die alten Bilder bleiben dafür höchstens 8 Sekunden im Speicher.
