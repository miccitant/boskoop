# boskoop 22.3 (basierend auf Linux Mint Xfce) für ältere MacBooks

**Deutsch** · [English](GUIDE.md)

Ein fertig eingerichtetes Linux Mint, das sich auf einem älteren Intel-MacBook (ca. 2009–2015) wie ein Mac anfühlt.

Noch nie Linux benutzt? Dann lies zuerst die [Schritt-für-Schritt-Anleitung für Mac-Umsteiger](SO-GEHTS.md).

## Was drin ist

- Mac-Look: WhiteSur-Theme (dunkel), Dock unten (Plank), Leiste oben mit globalem App-Menü
- Mac-Tastenkürzel mit Cmd (Toshy): Cmd+C/V, Cmd+Tab, Cmd+Q usw.; Option-Taste für Sonderzeichen
- Trackpad: natürliches Scrollen, Tippen zum Klicken, Zwei-Finger-Rechtsklick, langsames Scrollen, Gesten (Touchégg)
- Akku-Ladelimit 80 % (App „Akku-Limit“ im Menü Einstellungen), schont alte Akkus
- Lüftersteuerung für MacBooks (mbpfan), damit es nicht zu heiß wird
- Leise / Power (Tacho-Symbol oben rechts): „Leise“ hält den Lüfter fast still, „Power“ gibt volle Leistung, z. B. für Spiele
- WLAN-Treiber für Broadcom-Chips (die meisten MacBooks bis 2015)
- Mehr Leistung bei wenig RAM: zram (komprimierter Arbeitsspeicher), GameMode für Spiele
- Firewall eingeschaltet
- KeePassXC (Passwörter ohne Cloud), Prism Launcher (Minecraft Java)
- Umzugsassistent „Daten vom Mac übernehmen“ (siehe unten)
- Deutsch und Englisch: Die eigenen Programme folgen der Sprache, die beim Installieren gewählt wurde

Nicht dabei: Google Chrome und andere Programme, die man nicht weitergeben darf. Die installiert jeder selbst.

## Auf einen USB-Stick schreiben (mind. 8 GB, wird gelöscht)

- Linux Mint: Rechtsklick auf die ISO-Datei → „Mit USB-Abbilderstellung öffnen“ → Stick wählen → Schreiben
- Mac oder Windows: mit balenaEtcher (etcher.balena.io)

## Installieren

1. Stick ins MacBook stecken, einschalten und sofort die **Option-Taste (Alt)** gedrückt halten.
2. Das gelbe Symbol **„EFI Boot“** wählen.
3. Im Startmenü „Start boskoop“ wählen. Jetzt läuft alles vom Stick und kann ausprobiert werden.
4. Auf dem Schreibtisch auf **„Linux Mint installieren“** doppelklicken: Sprache, Tastatur (einfach die Sprache wählen, z. B. „Deutsch“: die Mac-Variante stellt sich auf einem MacBook beim ersten Start selbst ein), WLAN, „Festplatte löschen und Linux Mint installieren“, Name und Passwort.
5. Neu starten, Stick abziehen, anmelden. Beim ersten Anmelden richtet sich das Mac-Setup kurz selbst ein. Danach **einmal ab- und wieder anmelden**.

Achtung: „Festplatte löschen“ entfernt macOS und alle Daten auf dem MacBook. Vorher sichern!

## Welche MacBooks?

| Modell | WLAN | Hinweis |
|---|---|---|
| MacBook, MacBook Pro / Air 2009–2011 | ✓ (Broadcom- oder Atheros-Treiber) | Sparmodus wird automatisch gewählt; SSD und 4 GB RAM sehr empfohlen |
| MacBook Pro / Air 2012 | ✓ (Broadcom-Treiber) | Bildschirm ohne Retina wird automatisch normal skaliert |
| MacBook Pro / Air 2013–2014 | ✓ (Broadcom-Treiber) | |
| MacBook Pro 2015 | ✓ (Kernel-Treiber brcmfmac) | |
| MacBook Air 2015 | ✓ (Broadcom-Treiber) | |
| MacBook 12" 2015 | ✓ | Tastatur und Trackpad über eigenen Treiber, eingeschränkt |
| ab 2016 (Touch Bar, T1/T2-Chip) | – | nicht empfohlen: Tastatur, Trackpad und Ton machen Probleme |

Beim ersten Start prüft ein **Geräte-Check** Modell, Baujahr, Arbeitsspeicher, Festplatte und Grafik und stellt das passende Profil ein: „Volle Effekte“ für MacBooks ab 2012 mit SSD, sonst den „Sparmodus“ (ohne Fenstereffekte, flotter). In der Willkommenstour lässt sich das umschalten. Bei alten Festplatten werden zusätzlich Programme vorgeladen.
Macs von 2006–2007 (32-Bit-EFI) starten das ISO nicht. Zeigt ein alter Mac mit NVIDIA-Grafik beim Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen.

Retina-Bildschirme bekommen automatisch doppelte Größe, normale Bildschirme einfache. Die Mac-Tastatur und das Akku-Limit stellen sich je nach Modell selbst ein.
Tipp: Vor dem Installieren kurz vom Stick ausprobieren, ob WLAN, Ton und Trackpad gehen.

## Daten vom alten Mac übernehmen

Im Menü unter Zubehör > „Daten vom Mac übernehmen“ (und in der Willkommenstour). Quellen:

- **Time Machine-Backup** auf einer HFS+-Festplatte (macOS bis 10.15 Catalina). Jeder gespeicherte Stand ist wählbar, der neueste ist vorausgewählt.
- **Festplatte eines Macs**, HFS+ oder APFS: ausgebaut im USB-Gehäuse, oder der alte Mac selbst per Thunderbolt/FireWire im Festplattenmodus (beim Einschalten T halten).
- **Ordner oder USB-Stick**, auf den die Daten schon kopiert wurden.

Was übernommen wird: Dokumente, Schreibtisch, Fotos-Mediathek (Fotos und iPhoto, Originale nach Jahren), Bilder, Musik, Filme, Downloads, iCloud-Drive-Dateien, die lokal lagen, und alles Weitere aus dem Benutzerordner. Dazu umgewandelt:

- Apple Mail → Postfächer für Thunderbird (Dokumente › Mails vom Mac, mit Anleitung „LIES MICH“)
- Kontakte → Kontakte.vcf, Kalender → .ics-Dateien (Dokumente › Vom Mac)
- Safari- und Chrome-Lesezeichen → HTML zum Import in Firefox; Firefox vom Mac wird komplett übernommen, mit Passwörtern

Das Mac-Laufwerk wird nur gelesen. Schon übernommene Dateien werden beim zweiten Durchlauf übersprungen.

Grenzen: Mit FileVault verschlüsselte Laufwerke vorher am Mac entschlüsseln. Time Machine auf APFS (ab macOS 11) kann Linux noch nicht lesen, dann die Daten am Mac auf einen Stick holen. Passwörter aus Safari/Schlüsselbund am Mac als CSV exportieren und in Firefox oder KeePassXC importieren, danach die CSV löschen.

## Nur für MacBooks

Akku-Limit, Lüftersteuerung und Trackpad-Einstellungen sind für Apple-Hardware gedacht. Auf anderen Computern startet das System auch, diese Teile tun dann einfach nichts.
