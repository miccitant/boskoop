# boskoop 22.3 (basierend auf Linux Mint Xfce) für ältere Intel-Macs

**Deutsch** · [English](GUIDE.md)

Ein fertig eingerichtetes Linux Mint, das sich auf einem älteren Intel-Mac (MacBook, iMac, Mac mini, ca. 2009–2015) wie ein Mac anfühlt.

Noch nie Linux benutzt? Dann lies zuerst die [Schritt-für-Schritt-Anleitung für Mac-Umsteiger](SO-GEHTS.md).

## Was drin ist

- Mac-Look: WhiteSur-Theme (dunkel), Dock unten (Plank), Leiste oben mit globalem App-Menü
- Mac-Tastenkürzel mit Cmd (Toshy): Cmd+C/V, Cmd+Tab, Cmd+Q usw.; Option-Taste für Sonderzeichen
- Trackpad: natürliches Scrollen, Tippen zum Klicken, Zwei-Finger-Rechtsklick, ruhiges Scrollen mit Nachlaufen, Gesten; mit drei Fingern gleitet man zum nächsten Schreibtisch
- Eigene Programme: Kalender, Zettelkasten (Notizen), Schaukasten (PDFs und Bilder), Knipskiste (Fotos mit der Kamera), Sofakino (Filme, Musik, Fotos im Vollbild), Sammelalbum, Knopfpresse (eigene Pixel-Icons), Pflücker (Programme von GitHub)
- 43 Widgets für Schreibtisch und Fensterbrett, zwei Symbolsätze (Pixel oder „Feinschliff“)
- Mehrere Bildschirme wie am Mac, jeder mit eigener Menüleiste
- Akku-Ladelimit 80 % bei MacBooks (App „Akku-Limit“ im Menü Einstellungen), schont alte Akkus
- Lüftersteuerung für Macs (mbpfan), damit es nicht zu heiß wird
- Energiemodus (Tacho-Symbol oben rechts): „Leise“ hält den Lüfter fast still, „Ausgewogen“ gibt kurz volle Kraft und bleibt auf Dauer ruhig, „Power“ gibt volle Leistung, z. B. für Spiele (startet ein Spiel, schaltet boskoop selbst auf Power). Mehr dazu: [Energie und Lüfter](ENERGIE.md)
- WLAN-Treiber für Broadcom-Chips (die meisten Macs bis 2015)
- Mehr Leistung bei wenig RAM: zram (komprimierter Arbeitsspeicher), GameMode für Spiele
- Softwareupdate mit einem Klick (Apfelmenü), auf Wunsch automatisch
- Firewall eingeschaltet; sie fragt, wenn ein Programm Verbindungen annehmen will. Freigaben gelten nur in Netzen, die du als Zuhause merkst
- KeePassXC (Passwörter ohne Cloud), Prism Launcher (Minecraft Java)
- Umzugsassistent „Daten vom Mac übernehmen“ (siehe unten)
- Deutsch und Englisch: Die eigenen Programme folgen der Sprache, die beim Installieren gewählt wurde

Nicht dabei: Google Chrome und andere Programme, die man nicht weitergeben darf. Die installiert jeder selbst.

## Auf einen USB-Stick schreiben (mind. 8 GB, wird gelöscht)

- Linux (neu, bitte testen): [Setzling-Linux.deb](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.deb) (Ubuntu, Mint, Debian) oder [.rpm](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.rpm) (Fedora, openSUSE)
- Linux Mint: Rechtsklick auf die ISO-Datei → „Mit USB-Abbilderstellung öffnen“ → Stick wählen → Schreiben
- Mac: am einfachsten mit [Setzling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip), lädt und prüft boskoop selbst und schreibt den Stick (ab macOS 10.9, siehe [LIESMICH](../programme/setzling/LIESMICH.md))
- Mac oder Windows: mit balenaEtcher (etcher.balena.io). Auf macOS 10.15 (Catalina) ist dessen Symbol durchgestrichen, dort [balenaEtcher 1.19.25](https://github.com/balena-io/etcher/releases/download/v1.19.25/balenaEtcher-1.19.25-x64.dmg) nehmen. Auf macOS 10.14 und älter Setzling nehmen.

## Installieren

1. Stick in den Mac stecken, einschalten und sofort die **Option-Taste (Alt)** gedrückt halten.
2. Das gelbe Symbol **„EFI Boot“** wählen.
3. Im Startmenü „Start boskoop“ wählen. Jetzt läuft alles vom Stick und kann ausprobiert werden.
4. Auf dem Schreibtisch auf **„boskoop … installieren“** doppelklicken: Sprache, Tastatur (einfach die Sprache wählen, z. B. „Deutsch“: die Mac-Variante stellt sich auf einem MacBook beim ersten Start selbst ein), WLAN, „Festplatte löschen und … installieren“, Name und Passwort.
5. Neu starten, Stick abziehen, anmelden. Beim ersten Anmelden richtet sich das Mac-Setup kurz selbst ein. Danach **einmal ab- und wieder anmelden**.

Achtung: „Festplatte löschen“ entfernt macOS und alle Daten auf dem Mac. Vorher sichern!

## Auf eine externe Platte installieren (macOS bleibt)

boskoop läuft auch von einer externen Platte (USB, Thunderbolt oder FireWire, mindestens 20 GB). Die eingebaute Festplatte mit macOS bleibt dabei unberührt. Das ist ab boskoop 22.3.4 dabei.

1. Mac vom Stick starten (Schritte 1 bis 3 oben) und die externe Platte anstecken. Andere externe Platten, etwa die Time-Machine-Sicherung, abstecken.
2. Auf dem Schreibtisch auf **„Auf externe Platte installieren“** doppelklicken, die Platte wählen und bestätigen, dass sie gelöscht wird.
3. Der gewohnte Installer öffnet sich. Bei „Installationsart“ **„Festplatte löschen und … installieren“** wählen: Zu sehen ist nur noch die externe Platte, die eingebaute ist bis zum Ende ausgeblendet.
4. **Starten:** Platte anstecken, Mac einschalten und sofort **⌥** gedrückt halten, dann **„EFI Boot“** mit dem boskoop-Zeichen wählen. Ohne ⌥ startet der Mac wie gewohnt macOS.

Die Platte startet für sich allein, auch an einem anderen Intel-Mac (2006 bis 2017, siehe [Modell-Liste](MODELLE.md)). An USB 3 oder Thunderbolt läuft das flott. An USB 2 (die meisten Macs vor 2012) geht es auch, aber deutlich langsamer.

## Welche Macs?

| Modell | Status | Hinweis |
|---|---|---|
| MacBook, MacBook Pro / Air 2009–2011 | ✓ (Broadcom- oder Atheros-Treiber) | Sparmodus wird automatisch gewählt; SSD und 4 GB RAM sehr empfohlen |
| MacBook Pro / Air 2012 | ✓ (Broadcom-Treiber) | Bildschirm ohne Retina wird automatisch normal skaliert; getestet: MacBook Pro 13" Mitte 2012 |
| MacBook Pro / Air 2013–2014 | ✓ (Broadcom-Treiber) | getestet: MacBook Pro 13" Ende 2013 |
| MacBook Pro 2015 | ✓ (Kernel-Treiber brcmfmac) | |
| MacBook Air 2015 | ✓ (Broadcom-Treiber) | |
| MacBook 12" 2015 | ✓ | Tastatur und Trackpad über eigenen Treiber, eingeschränkt |
| iMac 2009–2017 | ungetestet, **Tester gesucht** | sollte laufen (gleiche WLAN- und Grafikchips wie die MacBooks) |
| Mac mini 2009–2014 | ungetestet, **Tester gesucht** | sollte laufen |
| Mac Pro 2009–2013 | ungetestet, **Tester gesucht** | sollte laufen |
| Macs Ende 2006–2008 (MacBook, iMac, Mac mini, Mac Pro) | experimentell, **Tester gesucht** (getestet: weißes MacBook 13" Anfang 2008) | 32-Bit-EFI bei manchen Modellen, läuft im Sparmodus |
| MacBooks ab 2016 (Touch Bar, T1-Chip) | – | nicht empfohlen: Tastatur, Trackpad und Ton machen Probleme |
| Macs mit T2-Chip (ab 2018) oder Apple-Chip (M1 und neuer) | – | geht nicht |

Beim ersten Start prüft ein **Geräte-Check** Modell, Baujahr, Arbeitsspeicher, Festplatte und Grafik und stellt das passende Profil ein: „Volle Effekte“ für Macs ab 2012 mit SSD, sonst den „Sparmodus“ (ohne Fenstereffekte, flotter). In der Willkommenstour lässt sich das umschalten. Bei alten Festplatten werden zusätzlich Programme vorgeladen.
Macs von Ende 2006 bis 2008 mit 32-Bit-EFI starten das ISO ab 22.3.2 über ein eigenes Startprogramm (experimentell). Macs mit Core Duo von Anfang 2006 (32-Bit-Prozessor) gehen nicht. Zeigt ein alter Mac mit NVIDIA-Grafik beim Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen.

Jedes Modell einzeln, mit „getestet“ und „sollte laufen“: [Modell-Liste](MODELLE.md).

Retina-Bildschirme bekommen automatisch doppelte Größe, normale Bildschirme einfache. Die Mac-Tastatur und das Akku-Limit stellen sich je nach Modell selbst ein.
Tipp: Vor dem Installieren kurz vom Stick ausprobieren, ob WLAN, Ton und Trackpad gehen.

## Daten vom alten Mac übernehmen

In der Willkommenstour, und jederzeit wieder: ⌘ + Leertaste drücken und „Umzug“ tippen, im Obstkorb, oder in den Systemeinstellungen unter Allgemein („Daten vom Mac übernehmen“). Quellen:

- **Time Machine-Backup** auf einer HFS+-Festplatte (macOS bis 10.15 Catalina). Jeder gespeicherte Stand ist wählbar, der neueste ist vorausgewählt.
- **Festplatte eines Macs**, HFS+ oder APFS: ausgebaut im USB-Gehäuse, oder der alte Mac selbst per Thunderbolt/FireWire im Festplattenmodus (beim Einschalten T halten).
- **Ordner oder USB-Stick**, auf den die Daten schon kopiert wurden.

Was übernommen wird: Dokumente, Schreibtisch, Fotos-Mediathek (Fotos und iPhoto, Originale nach Jahren), Bilder, Musik, Filme, Downloads, iCloud-Drive-Dateien, die lokal lagen, und alles Weitere aus dem Benutzerordner. Dazu umgewandelt:

- Apple Mail → Postfächer für Thunderbird (Dokumente › Mails vom Mac, mit Anleitung „LIES MICH“)
- Kontakte → Kontakte.vcf, Kalender → .ics-Dateien (Dokumente › Vom Mac)
- Safari- und Chrome-Lesezeichen → HTML zum Import in Firefox; Firefox vom Mac wird komplett übernommen, mit Passwörtern

Das Mac-Laufwerk wird nur gelesen. Schon übernommene Dateien werden beim zweiten Durchlauf übersprungen.

Grenzen: Mit FileVault verschlüsselte Laufwerke vorher am Mac entschlüsseln. Time Machine auf APFS (ab macOS 11) kann Linux noch nicht lesen, dann die Daten am Mac auf einen Stick holen. Passwörter aus Safari/Schlüsselbund am Mac als CSV exportieren und in Firefox oder KeePassXC importieren, danach die CSV löschen.

## iMac, Mac mini und Mac Pro

Auf Schreibtisch-Macs läuft alles wie auf einem MacBook. Nur die Laptop-Teile fallen weg: Akku-Limit und die Trackpad-Seite der Willkommenstour erscheinen nicht (die Trackpad-Seite kommt, wenn ein Magic Trackpad verbunden ist). Leise/Power und die Lüftersteuerung sind auf MacBooks abgestimmt. Wie gut sie auf Schreibtisch-Macs passen, sollen die ersten Tester zeigen.

- **Vom Stick starten:** Die Option-Taste (⌥) am besten an einer Apple-Tastatur oder einer Tastatur mit Kabel halten. Bei einer Windows-Tastatur ist es die Alt-Taste.
- **iMac mit Fusion Drive:** Der Installer zeigt SSD und Festplatte als zwei getrennte Laufwerke. Installiere boskoop auf die SSD (die kleinere), die Festplatte kannst du danach als Datenlaufwerk nutzen.
- **Mac mini und Mac Pro:** Bildschirm, Tastatur und Maus wie gewohnt anschließen.

Hast du boskoop auf einem iMac, Mac mini oder Mac Pro ausprobiert? Bitte trag dein Modell in die [Modell-Liste](MODELLE.md) ein, auch wenn etwas nicht geht.

## Nur für Apple-Hardware

Akku-Limit, Lüftersteuerung und Trackpad-Einstellungen sind für Apple-Hardware gedacht. Auf anderen Computern startet das System auch, diese Teile tun dann einfach nichts.
