# Finder-Extras

Kleine Dinge, die der Mac-Finder kann und Thunar sonst nicht so macht:

- **Doppelklick auf ein Archiv** (zip, tar.gz, 7z, rar …) packt es wie am Mac gleich daneben aus, ohne Rückfrage (`boskoop-auspacken`, nutzt File Roller). Steckt ein Linux-Programm drin (z. B. `…-linux-x64.tar.gz`), kommt stattdessen das Installierfenster (`boskoop-installieren`).
- **Rechtsklick › Komprimieren** macht sofort `Name.zip` (bei mehreren Objekten `Archiv.zip`) im selben Ordner (`boskoop-komprimieren`).
- **Aufgeräumtes Rechtsklickmenü:** „Archiv erstellen …“ (Mints thunar-archive-plugin) ist weg, weil „Komprimieren“ dasselbe wie im Finder macht (`archiv-eintrag.sh`, legt die Erweiterung per dpkg-divert beiseite). „Löschen“ ohne Papierkorb steht wie am Mac nicht mehr im Menü (Einstellung der Spürnase und des Schreibtischs, für bestehende Konten über `nachruesten/schritte/99-loeschen-nur-papierkorb.sh`); ⇧⌦ löscht weiterhin endgültig.
- **Systemordner unsichtbar wie am Mac:** auf der Startplatte („Dateisystem“) zeigt die Spürnase nur noch `home`; bin, boot, etc, usr, var usw. stehen in `/.hidden`, die GLib (Spürnase, Öffnen/Sichern-Fenster) wie versteckte Dateien behandelt. Nur die Anzeige, nichts wird verschoben. ⇧⌘. zeigt sie blass. Das Paket trägt jeden Namen nur einmal ein (`boskoop-systemordner-ausblenden`, Merkliste `/var/lib/boskoop/systemordner-ausgeblendet`); wer eine Zeile selbst löscht, bekommt sie nicht zurück. Rückgängig: `sudo boskoop-systemordner-ausblenden zurueck`.
- **Ordnergrößen in der Liste:** statt „4,0 KiB“ steht bei Ordnern die Anzahl der Objekte (nur lokale Ordner, damit alte Festplatten nicht rattern).

Dazu im boskoop-Thunar (`programme/thunar-blass`): Umbenennen direkt im Fenster und ein Infofenster (Cmd+I), das der Auswahl folgt.

Einrichten für alle Konten: `sudo sh einrichten.sh`, rückgängig: `sudo sh zurueck.sh`.
