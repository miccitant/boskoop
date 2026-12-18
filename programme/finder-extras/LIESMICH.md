# Finder-Extras

Kleine Dinge, die der Mac-Finder kann und Thunar sonst nicht so macht:

- **Doppelklick auf ein Archiv** (zip, tar.gz, 7z, rar …) packt es wie am Mac gleich daneben aus, ohne Rückfrage (`boskoop-auspacken`, nutzt File Roller). Steckt ein Linux-Programm drin (z. B. `…-linux-x64.tar.gz`), kommt stattdessen das Installierfenster (`boskoop-installieren`).
- **Rechtsklick › Komprimieren** macht sofort `Name.zip` (bei mehreren Objekten `Archiv.zip`) im selben Ordner (`boskoop-komprimieren`).
- **Ordnergrößen in der Liste:** statt „4,0 KiB“ steht bei Ordnern die Anzahl der Objekte (nur lokale Ordner, damit alte Festplatten nicht rattern).

Dazu im boskoop-Thunar (`programme/thunar-blass`): Umbenennen direkt im Fenster und ein Infofenster (Cmd+I), das der Auswahl folgt.

Einrichten für alle Konten: `sudo sh einrichten.sh`, rückgängig: `sudo sh zurueck.sh`.
