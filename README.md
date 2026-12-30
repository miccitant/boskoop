<img src="iso/boskoop-schriftzug-hell.svg" width="360" alt="boskoop">

# boskoop

**Deutsch** · [English](README.en.md)

**Einen alten Intel-Mac (MacBook, iMac, Mac mini, vor allem 2009–2015) mit Linux Mint Xfce wieder flott machen – mit Mac-Gefühl.**

> [!IMPORTANT]
> **Du hast boskoop 22.3, 22.3.1 oder 22.3.2 schon installiert?** Dann schalte bitte einmal die boskoop-Updates ein. Sonst bekommst du Verbesserungen an boskoop nicht. Das dauert eine Minute: [so geht's](#updates-einschalten).

boskoop ist ein fertig eingerichtetes Linux Mint 22.3 Xfce für Intel-Macs, die kein aktuelles macOS mehr bekommen. Es sieht aus wie ein Mac, die Tasten funktionieren wie am Mac, und ein Umzugsassistent holt die Daten vom alten Mac oder aus dem Time Machine-Backup.

**[⬇️ boskoop herunterladen](https://pub-eedca3772b6a436a827a19651e6e90bb.r2.dev/aktuell/boskoop.iso)** · **[🌱 Stick machen: Setzling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip)** · [Anleitung](docs/SO-GEHTS.md) · [♥ Spenden](#unterstützen)

![Schreibtisch mit Dock und Menüleiste](docs/bilder/22.3.2/02-schreibtisch.jpg)

| | |
|---|---|
| ![Apfelmenü](docs/bilder/22.3.2/04-apfelmenue.jpg) | ![Spotlight](docs/bilder/22.3.2/07-spotlight-treffer.jpg) |
| Apfelmenü mit Mac-Kürzeln | Lupe mit ⌘ + Leertaste (wie Spotlight) |
| ![Stapel im Dock](docs/bilder/22.3.2/11a-dock-stapel-faecher.jpg) | ![Mission Control](docs/bilder/22.3.2/13a-mission-control.jpg) |
| Ordner im Dock als Stapel | Vogelperspektive (wie Mission Control) |
| ![Systemeinstellungen](docs/bilder/22.3.2/06c-systemeinstellungen-schreibtisch-dock.jpg) | ![Willkommenstour](docs/bilder/22.3.2/03i-willkommen-extras.jpg) |
| Systemeinstellungen wie am Mac | Willkommenstour mit Mac-Extras |
| ![Widgets am Schreibtisch](docs/bilder/widgets/schreibtisch.jpg) | ![Widget-Bibliothek](docs/bilder/widgets/bibliothek.jpg) |
| Widgets am Schreibtisch | 43 Widgets zur Auswahl |
| ![Kalender mit iCloud, Google und mehr](docs/bilder/programme/kalender.jpg) | ![Zettelkasten (wie Notizen)](docs/bilder/programme/zettelkasten.jpg) |
| Kalender mit iCloud, Google und mehr | Zettelkasten (wie Notizen) |
| ![Schaukasten (wie Vorschau)](docs/bilder/programme/schaukasten.jpg) | ![Knipskiste (wie Photo Booth)](docs/bilder/programme/knipskiste.jpg) |
| Schaukasten (wie Vorschau) | Knipskiste (wie Photo Booth) |
| ![Sofakino (wie Front Row)](docs/bilder/programme/sofakino.jpg) | ![Sammelalbum wie 1984](docs/bilder/programme/sammelalbum.jpg) |
| Sofakino (wie Front Row) | Sammelalbum wie 1984 |

Mehr Bilder und kurze Videos aller Funktionen: [Präsentation](https://github.com/miccitant/boskoop/tree/claude/praesentation-22-3-2/docs/praesentation)

## So kommst du zu boskoop

Du brauchst keine Linux-Kenntnisse und musst nichts eintippen. Kurz gesagt:

> [!TIP]
> **Am Mac am einfachsten: [Setzling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip)** (145 KB). Unser kleines Mac-Programm lädt boskoop, prüft es und macht den Stick, alles in einem. Ab macOS 10.9, ohne Terminal und ohne balenaEtcher. Damit sind Schritt 2 und 3 erledigt. [Mehr über Setzling](programme/setzling/LIESMICH.md)
>
> **Neu, auch für Linux** (bitte testen): [Setzling-Linux.deb](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.deb) für Ubuntu, Linux Mint, Debian · [Setzling-Linux.rpm](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.rpm) für Fedora, openSUSE. [Mehr](programme/setzling-linux/LIESMICH.md)

1. **Daten sichern**, zum Beispiel mit Time Machine. Beim Installieren wird macOS gelöscht.
2. **boskoop herunterladen:** [boskoop-22.3.5.iso direkt laden](https://pub-eedca3772b6a436a827a19651e6e90bb.r2.dev/aktuell/boskoop.iso) (ca. 4 GB, schnell auch in Europa). Weitere Orte: [SourceForge](https://sourceforge.net/projects/boskoop/files/latest/download) · [archive.org](https://archive.org/download/boskoop-22.3.5/boskoop-22.3.5.iso) · [Torrent](https://archive.org/download/boskoop-22.3.5/boskoop-22.3.5_archive.torrent).
3. **Auf einen USB-Stick schreiben** (mind. 8 GB) am Mac am einfachsten mit **[Setzling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip)** (siehe oben), sonst mit dem kostenlosen Programm [balenaEtcher](https://etcher.balena.io). Auf macOS 10.15 (Catalina) ist dessen Symbol durchgestrichen, dort [balenaEtcher 1.19.25](https://github.com/balena-io/etcher/releases/download/v1.19.25/balenaEtcher-1.19.25-x64.dmg) nehmen. Auf macOS 10.14 und älter nimm Setzling. Genaue Schritte mit Prüfsumme: [So geht's](docs/SO-GEHTS.md).
4. **Vom Stick starten:** Mac einschalten, sofort die Option-Taste (⌥) halten, „EFI Boot“ wählen, dann „Start boskoop … - Deutsch“ (vorausgewählt). Jetzt kannst du alles gefahrlos ausprobieren.
5. **Installieren:** auf dem Schreibtisch „boskoop 22.3.5 installieren“ doppelklicken und den Fragen folgen.
6. **Daten zurückholen** mit dem Umzugsassistenten in der Willkommenstour.

**macOS behalten?** boskoop lässt sich auch auf eine externe Platte installieren, die mit ⌥ startet. Die eingebaute Festplatte bleibt dabei unberührt: [so geht das](docs/ANLEITUNG.md#auf-eine-externe-platte-installieren-macos-bleibt).

**Jeden Schritt ausführlich erklärt: [Schritt-für-Schritt-Anleitung für Mac-Umsteiger](docs/SO-GEHTS.md)**

**Etwas geht nicht wie am Mac, oder dir fehlt etwas? [Wunsch oder Frage melden](https://github.com/miccitant/boskoop/issues/new/choose)** (kostenloses GitHub-Konto nötig)

## Wo boskoop alte Macs besser macht als macOS

- **Sicherheitsupdates bis April 2029**, kostenlos. Apple hat für ein MacBook von 2013 schon 2023 aufgehört. Unter Systemeinstellungen > Allgemein > Info steht, wie viele Jahre dein Modell dazugewinnt.
- **Schnell bleiben:** Allgemein > Tempo zeigt, was gerade bremst, wie lange der Start dauert, und macht den Mac mit **„Mach mich schnell“** wieder flott.
- **Akku-Bericht wie am iPhone:** Ladestand der letzten 24 Stunden, maximale Kapazität, Ladezyklen, eine ehrliche Restlaufzeit aus deinem Durchschnittsverbrauch, dazu Ladelimit und Leise-Modus.
- **Privatsphäre ab Werk:** kein Konto nötig, keine Telemetrie, Werbe- und Trackerblocker in Firefox und Chrome, Übersicht, welches Programm Kamera, Mikrofon, Internet und Dateien benutzen darf.
- **Bildschirmzeit ohne Apple-Konto:** Zeiten und Filter je Kind, alles bleibt auf dem Mac.
- **Umzug in einem Rutsch:** Fotos, Mails, Kontakte, Lesezeichen und Passwörter vom alten Mac übernehmen.
- **Mac retten:** Der boskoop-Stick ist auch ein Rettungs-Stick: Dateien retten, Startprobleme beheben, frühere Stände zurückholen.

## Was drin ist

- **Mac-Look:** WhiteSur-Theme (dunkel), Dock unten (Plank), Menüleiste oben mit globalem App-Menü
- **Startbild:** Beim Hoch- und Herunterfahren erscheint wie am Mac nur der helle Pixel-Apfel mit drei Ladepunkten (statt Linux Mint).
- **Finder-Symbol:** Der Dateimanager hat ein eigenes Symbol, ein zweifarbiges Pixel-Gesicht mit Sonnenbrille, statt des nachgezeichneten Apple-Finders.
- **Apfel-Menü oben links** wie am Mac: Über diesen Mac, Systemeinstellungen, App Store, Programme, Sofort beenden ⌥⌘⎋, Ruhezustand, Neustart, Ausschalten, Sperren ⌃⌘Q, Abmelden ⇧⌘Q. Programme startest du am besten aus dem Dock (Symbol „Obstkorb“, wie Launchpad).
- **Kürzel wie am Mac in den Menüs:** ⌘S statt Strg+S, ⌥ statt Alt, ⇧ statt Umschalt
- **Mac-Tastenkürzel** mit Cmd (Toshy): Cmd+C/V, Cmd+Tab, Cmd+Q, Ctrl+Option+Cmd+Ausschaltknopf zum Herunterfahren; Option-Taste für Sonderzeichen. Apple-Tastaturen bekommen beim ersten Start automatisch das Mac-Layout.
- **Trackpad:** natürliches Scrollen, ruhiger als bei Linux üblich und mit Nachscrollen wie am Mac („Schwung“), Tippen zum Klicken, Zwei-Finger-Rechtsklick, Gesten (Touchégg)
- **Spürnase (Dateien, wie der Finder; Thunar):** versteckte Dateien erscheinen blass wie am Mac, **Leertaste** zeigt die Übersicht (Bilder, PDFs, Texte, Filme), dazu Spalten (⌘3), Galerie (⌘4), Tags, eine anpassbare Symbolleiste und „Teilen“ im Rechtsklick
- **Mac-Gewohnheiten:** **⌘ Leertaste** Lupe wie Spotlight (Programme, Dateien, Rechnungen), **⇧⌘3/4/5** Bildschirmfotos auf den Schreibtisch, **Vogelperspektive** wie Mission Control mit drei Fingern, F3 oder aktiven Ecken, **Brieftaube** (LocalSend) statt AirDrop, **Kerzenlicht** statt Night Shift, Timeshift als **Einmachglas** (Datensicherung wie Time Machine). Warum eigene Namen: [eigene-namen](programme/eigene-namen/LIESMICH.md) ([Details](programme/mac-gewohnheiten/LIESMICH.md))
- **Eigene Programme, die du vom Mac kennst:**
  - **[Kalender](programme/kalender/LIESMICH.md):** Termine und Aufgaben aus iCloud, Google, Microsoft, Nextcloud, Abos und Dateien (Apples Erinnerungen gibt iCloud nicht heraus)
  - **[Zettelkasten](programme/notizen/LIESMICH.md)** wie Notizen: Ordner, Bilder, Checklisten, gesichert als normale Dateien
  - **[Schaukasten](programme/schaukasten/LIESMICH.md)** wie Vorschau: PDFs und Bilder markieren, unterschreiben, ordnen, Text aus Fotos kopieren
  - **[Knipskiste](programme/knipskiste/LIESMICH.md)** wie Photo Booth: Fotos, Fotostreifen und Videos mit 27 Effekten
  - **[Sofakino](programme/kino/LIESMICH.md)** wie Front Row: Filme, Musik und Fotos im Vollbild, gedacht auch für die alte Apple-Fernbedienung
  - **[Sammelalbum](programme/sammelalbum/LIESMICH.md)** wie 1984: Texte, Bilder und Links hineinziehen und wieder heraus
- **43 Widgets** für den Schreibtisch und das **Fensterbrett** (wie Dashboard), in bis zu vier Größen ([alle ansehen](docs/bilder/widgets/alle.jpg))
- **Zwei Symbolsätze:** Pixel oder „Feinschliff“, zur Wahl in der Willkommenstour und unter Erscheinungsbild
- **Mehrere Bildschirme wie am Mac:** anstecken, anordnen, jeder hat seine Menüleiste
- **Updatefest:** Dock, Fenster, Spürnase und Trackpad behalten ihre Mac-Anpassungen auch nach Mint-Updates. GitHub baut die angepassten Programme fertig und prüft alle 6 Stunden, ob Mint etwas Neues hat; die boskoop-Wache ist nur noch Notfallnetz ([so funktioniert's](docs/UPDATES.md))
- **Akku-Limit:** Ladegrenze 80 % über den Apple-SMC (eigenes kleines Programm `smc-akku`), schont alte Akkus. Auch für MacBooks von 2006 bis 2008, dort über den Akku-Bus (gemessen an einem MacBook von Anfang 2008)
- **Lüftersteuerung** (mbpfan), **zram** für wenig RAM, **GameMode** für Spiele
- **FaceTime-HD-Kamera der MacBooks 2013 bis 2017:** Linux bringt dafür keinen Treiber mit. boskoop bietet nach dem Anmelden an, sie einzurichten (Community-Treiber facetimehd, Firmware direkt von Apple), siehe [Die eingebaute Kamera](docs/KAMERA.md). Dort steht auch, wie die iSight der Macs von 2006 bis 2008 angeht.
- **Energiemodus Leise / Ausgewogen / Power:** Tacho-Symbol oben rechts. „Leise“ drosselt Prozessor und Grafik, damit der Lüfter fast still bleibt; „Ausgewogen“ gibt kurz volle Kraft (Programmstart, Seite laden) und deckelt nur die Dauerlast; „Power“ gibt volle Leistung. Passt sich an den Prozessor des jeweiligen Macs an (Core 2 Duo von 2006 bis Core i von 2017), siehe [Energie und Lüfter](docs/ENERGIE.md).
- **WLAN-Treiber** für Broadcom-Chips, APFS-Lesetreiber
- **Willkommenstour** mit Geräte-Check: passt Effekte, Skalierung (Retina/normal) und Festplatten-Optimierung ans Modell an
- **Umzugsassistent „Daten vom Mac übernehmen“:** Time Machine (HFS+), Mac-Festplatte (HFS+/APFS) oder Ordner; wandelt Apple Mail, Kontakte, Kalender und Lesezeichen um. Das Mac-Laufwerk wird nur gelesen.
- **Deutsch und Englisch:** Die eigenen Programme sprechen die Sprache, die beim Installieren gewählt wurde. Bei anderen Sprachen erscheinen sie auf Englisch, der Rest des Systems (Linux Mint) in der gewählten Sprache.

## Warum „boskoop“?

Der Macintosh ist nach einer Apfelsorte benannt. Der Boskoop ist auch eine: eine alte, robuste Sorte, die lange hält und immer noch schmeckt. Genau das soll aus einem alten Mac werden.

Das Logo ist eine gestufte Raute wie in einem gewebten Kelim, darin ein Pixel-Apfel aus groben Blöcken mit Stiel und Blatt. Flach, in Gold, Orange und Rostrot, und ein bisschen pixelig, wie es sich für alte Computer gehört. Der Pixel-Apfel stammt von **Heidi Trimmel**, danke! Der Name wird klein geschrieben: **boskoop**. Dateien: `iso/boskoop-logo.svg` (App-Symbol), `iso/boskoop-zeichen.svg` (Zeichen), `iso/boskoop-apfel.svg` (nur der Pixel-Apfel, oben links in der Leiste), `iso/boskoop-schriftzug-hell.svg` und `-dunkel.svg` (Schriftzug).

Ausführliche Anleitung für Anwender: [docs/ANLEITUNG.md](docs/ANLEITUNG.md)

## Herunterladen

Das fertige ISO (ca. 4 GB): **[boskoop-22.3.5.iso herunterladen](https://pub-eedca3772b6a436a827a19651e6e90bb.r2.dev/aktuell/boskoop.iso)** (Cloudflare, schnell auch in Europa). Prüfsumme (SHA-256):

Dieselbe Datei liegt auch auf [SourceForge](https://sourceforge.net/projects/boskoop/files/latest/download) und auf **archive.org** ([ISO direkt](https://archive.org/download/boskoop-22.3.5/boskoop-22.3.5.iso) · [Torrent](https://archive.org/download/boskoop-22.3.5/boskoop-22.3.5_archive.torrent), lädt nach einem Abbruch einfach weiter · [Seite](https://archive.org/details/boskoop-22.3.5)).

```
6960fdc4155808b2d0a0af2e861385da687e737caca5c93b6e304931f1b138a9  boskoop-22.3.5.iso
```

Ältere Versionen (22.3.3, 22.3.2, 22.3.1, 22.3) liegen weiter in der [Dateiliste auf SourceForge](https://sourceforge.net/projects/boskoop/files/).

### Updates

Linux Mint und boskoop selbst bekommen Updates mit einem Klick, ohne Neuinstallation: **Apfelmenü › Softwareupdate › „Jetzt aktualisieren“**. boskoop meldet sich, wenn etwas bereitsteht, und aktualisiert auf Wunsch von selbst. boskoops eigene Programme kommen dabei aus der [boskoop-Paketquelle](https://miccitant.github.io/boskoop/). Ab boskoop 22.3.3 ist das eingebaut.

#### Updates einschalten

Nur nötig, wenn du **boskoop 22.3, 22.3.1 oder 22.3.2** installiert hast. Einmal machen, dann nie wieder:

1. **[Diese Datei herunterladen](https://miccitant.github.io/boskoop/boskoop-updates-einschalten.deb)** (boskoop-updates-einschalten.deb).
2. **Im Ordner Downloads doppelklicken.**
3. **Auf „Installieren“ klicken** und dein Passwort eingeben (dasselbe wie beim Anmelden).

Nach etwa einer Minute ist es fertig, ganz ohne Terminal. Ab jetzt kommen neue boskoop-Versionen über das Softwareupdate, zusammen mit den Mint-Updates. Neu installieren musst du nicht, deine Dateien und eigenen Einstellungen bleiben, wie sie sind. Klappt etwas nicht? [Schreib uns](https://github.com/miccitant/boskoop/issues/new/choose).

Warum deine Mac-Anpassungen Updates überstehen: [Updates einfach erklärt](docs/UPDATES.md). Technik der Paketquelle: [paket/LIESMICH.md](paket/LIESMICH.md)

## Welche Macs?

boskoop ist für alle Intel-Macs gedacht, die kein aktuelles macOS mehr bekommen:

- **MacBook, MacBook Air und MacBook Pro 2009–2015:** dafür ist boskoop gemacht. Getestet auf einem MacBook Pro 13" Ende 2013 und Mitte 2012.
- **iMac (2009–2017), Mac mini (2009–2014) und Mac Pro (2009–2013):** sollten genauso laufen, sind aber noch ungetestet. **Tester gesucht!**
- **Macs von Ende 2006 bis 2008:** experimentell, Tester gesucht. Getestet auf einem weißen MacBook 13" Anfang 2008.
- **Jedes Modell einzeln**, mit „getestet“, „sollte laufen“ und bekannten Grenzen: [Modell-Liste](docs/MODELLE.md).
- **Nicht empfohlen:** MacBooks ab 2016 (Touch Bar, T1-Chip). **Geht nicht:** Macs mit T2-Chip (ab 2018) und Macs mit Apple-Chip (M1 und neuer).

Auf iMac, Mac mini und Mac Pro fallen nur die Laptop-Teile weg: Akku-Limit und Trackpad-Tour erscheinen dort nicht. Läuft boskoop auf deinem Mac? Trag ihn in die [Modell-Liste](docs/MODELLE.md) ein oder schreib uns über das [Formular](https://github.com/miccitant/boskoop/issues/new/choose).

## Für Fortgeschrittene

Dieser Teil ist für Leute, die schon mit Linux arbeiten. Zum Installieren brauchst du ihn nicht.

### Aufbau des Repos

| Ordner | Inhalt |
|---|---|
| `iso/` | ISO-Bau: `iso-bauen.sh` (entpackt das offizielle Mint-ISO, spielt das Setup ein, packt neu), `im-chroot.sh` (Pakete), `bundle-sammeln.sh` (sammelt die Einstellungen), `erster-start.sh` |
| `programme/willkommen/` | Willkommenstour und Mac-Extras (Python/GTK) |
| `programme/daten-uebernehmen/` | Umzugsassistent (Python/GTK, Helfer über polkit) |
| `programme/akku-limit/` | `smc-akku.c`, Dienst und kleine Einstellungs-App |
| `programme/leise/` | Energiemodus Leise / Ausgewogen / Power: Drossel, Lüfterkurve, Fenster und Symbol in der Leiste |
| `programme/mac-tastatur/` | Erkennt Apple-Tastaturen und stellt die Mac-Variante des Layouts ein |
| `programme/mac-skalierung/` | Retina-Erkennung und Skalierung beim Anmelden (auch für Qt-Programme wie KDE Connect) |
| `programme/mac-programme/` | Ersatz für Fotos, Mail/Kontakte, iCloud, Pages/Numbers/Keynote; Mac-Namen in Spotlight |
| `sprachen/` | Übersetzungen der eigenen Programme (`en.po`); Anleitung für neue Sprachen in `sprachen/README.md` |
| `config/` | Momentaufnahme der Einstellungen, die ins ISO gehen (`skel` = neue Benutzer, `root` = System) |
| `extras/` | Einzeln nutzbar: globales App-Menü für Xfce, Spiele-Tuning, ASCII-Logo (`extras/ascii/`), Startbild (`extras/startbild/`) |

### Einzelne Teile ohne ISO nutzen

Wer schon ein Linux Mint Xfce hat und nur das Akku-Limit oder das Mac-Menü oben möchte, kann diese Teile einzeln installieren, statt neu aufzusetzen. Die Befehle kommen ins Terminal, im Repo-Ordner.

```sh
# Akku-Limit (Intel-MacBook mit Apple-SMC; nur Laptops)
sudo apt install build-essential
sudo sh programme/akku-limit/install.sh

# Energiemodus Leise / Ausgewogen / Power
sudo sh programme/leise/install.sh

# Globales App-Menü in Xfce
sudo apt install xfce4-appmenu-plugin appmenu-gtk3-module appmenu-gtk2-module appmenu-registrar
sh extras/globales-menue/einrichten.sh
```

### ISO selbst bauen

So entsteht die Download-Datei. Das brauchst du nur, wenn du boskoop verändern und daraus dein eigenes ISO machen willst.

Der Bau läuft auf einem Linux Mint 22.3 Xfce, auf dem ein **Referenz-Konto** schon fertig eingerichtet ist (Toshy, WhiteSur-Theme und -Icons installiert). `bundle-sammeln.sh` übernimmt von dort nur eine Positivliste an Einstellungen, nichts Persönliches (keine Browserdaten, Passwörter, Logins).

```sh
mkdir build && cp linuxmint-22.3-xfce-64bit.iso build/
sudo sh iso/iso-bauen.sh        # 45–90 Minuten, braucht Internet
```

Ergebnis: `build/boskoop-22.3.5.iso` mit `.sha256`.

**Macs 2006–2008 (32-Bit-EFI, experimentell):** Diese Macs haben einen 64-Bit-Prozessor, starten aber nur 32-Bit-Startprogramme. Jedes ISO bringt deshalb `EFI/BOOT/BOOTIA32.EFI` mit (GRUB für i386-efi, zeigt das normale Startmenü). Nach der Installation richtet `boskoop-efi32` im neuen System GRUB für i386-efi ein; der Installer startet es selbst (`ubiquity/success_command`), auf anderen Macs tut es nichts. Falls nötig von Hand, in der Live-Sitzung nach der Installation: `sudo boskoop-efi32 /target`.

### Logo im Terminal

`boskoop-info` zeigt das Logo in Farbe und ein paar Eckdaten des Macs.

```text
                                          ##
                                        ######
                                      ##########
                                    ######++######
                                  ######++++++######
                                ######++++++++++######
                              ######++++++..++++++######
                            ######++++++......++++++######
                          ######++++++..........++++++######
                        ######++++++..............++++++######
                      ######++++++..................++++++######
                    ######++++++......................++++++######
                  ######++++++........@@................++++++######
                ######++++++.........@@@.......@@@@@@@@@@.++++++######
              ######++++++...............@@....@@@@@@@@@@...++++++######
            ######++++++.................@@....@@@@@@@@@@.....++++++######
          ######++++++.....................@@@@@@@@.............++++++######
        ######++++++.......................@@@@@@@@...............++++++######
      ######++++++.............@@@@@@@@....@@@@@@@@@@@@@............++++++######
    ######++++++...........@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@...........++++++######
  ######++++++.............@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@.............++++++######
######++++++...............@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@...............++++++######
  ######++++++.............@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@.............++++++######
    ######++++++...........@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@...........++++++######
      ######++++++.............@@@@@@@@@@@@@@@@@@@@@@@@@............++++++######
        ######++++++...........@@@@@@@@@@@@@@@@@@@@@@@@@..........++++++######
          ######++++++.........@@@@@@@@@@@@@@@@@@@@@@@@@........++++++######
            ######++++++.......@@@@@@@@@@@@@@@@@@@@@@@@@......++++++######
              ######++++++.....@@@@@@@@@@@@@@@@@@@@@@@@@....++++++######
                ######++++++.....@@@@@@@@@@....@@@@@@.....++++++######
                  ######++++++..................@@@@@...++++++######
                    ######++++++......................++++++######
                      ######++++++..................++++++######
                        ######++++++..............++++++######
                          ######++++++..........++++++######
                            ######++++++......++++++######
                              ######++++++..++++++######
                                ######++++++++++######
                                  ######++++++######
                                    ######++######
                                      ##########
                                        ######
                                          ##

                        _               _
                       | |__   ___  ___| | _____   ___  _ __
                       | '_ \ / _ \/ __| |/ / _ \ / _ \| '_ \
                       | |_) | (_) \__ \   < (_) | (_) | |_) |
                       |_.__/ \___/|___/_|\_\___/ \___/| .__/
                                                       |_|

                             Linux für alte Macs, mit Mac-Gefühl
```

## Mitmachen

Du musst nicht programmieren können, um zu helfen. Über [**Wunsch oder Frage melden**](https://github.com/miccitant/boskoop/issues/new/choose) gibt es drei einfache Formulare:

- **🍏 Wie am Mac?** „Am Mac habe ich das so gemacht, wie geht das in boskoop?“
- **💡 Wunsch:** boskoop fehlt etwas, oder etwas könnte einfacher sein.
- **🐞 Fehler:** etwas funktioniert nicht.

Deutsch oder Englisch, ganz in deinen eigenen Worten. Rückmeldungen, auf welchem Mac-Modell es (nicht) läuft, helfen besonders, vor allem von iMac, Mac mini und Mac Pro: Trag es in die [Modell-Liste](docs/MODELLE.md) ein. Alle Wege zum Mitmachen, auch Übersetzen und Code: [CONTRIBUTING.md](CONTRIBUTING.md).

- **❓ [Häufige Fragen](docs/FAQ.md)** und **💬 [Diskussionen](https://github.com/miccitant/boskoop/discussions)** für alles, was noch offen ist
- **📋 [Tester-Checkliste](docs/TESTEN.md):** in 15 Minuten vom USB-Stick testen, wer testet, steht in der Modell-Liste
- **📸 [Mein Mac lebt wieder](docs/GALERIE.md):** zeig deinen wiederbelebten Mac mit Foto
- **🌱 [Einsteiger-Aufgaben](https://github.com/miccitant/boskoop/labels/good%20first%20issue):** Übersetzen, Hintergründe, Pixel-Symbole, Anleitungen, ganz ohne Programmieren
- **🧭 [Roadmap](ROADMAP.md):** was als Nächstes kommt

In boskoop selbst findest du das alles im **Apfelmenü › Hilfe & Feedback**.

## Unterstützen

boskoop ist kostenlos und bleibt es. Es entsteht in sehr viel freier Zeit. Wenn dir boskoop gefällt und du etwas zurückgeben möchtest, freue ich mich über eine Spende, egal wie klein:

**[♥ Für boskoop spenden (Ko-fi)](https://ko-fi.com/supportboskoop)**: mit Karte, PayPal oder Apple Pay, einmalig oder monatlich, ohne Konto. Alle Wege, auch Überweisung: [macfixer.org/apps/boskoop/spenden](https://macfixer.org/apps/boskoop/spenden/)

In boskoop selbst: **Apfelmenü › Hilfe & Feedback › Für boskoop spenden**, oder unter **Über diesen Mac**. Genauso viel hilft es, boskoop weiterzuerzählen oder mitzumachen (siehe oben).

## Lizenz

Eigener Code: **GNU GPL v3** (siehe [LICENSE](LICENSE)). Mitgelieferte Fremdsoftware behält ihre Lizenz, siehe [THIRD-PARTY.md](THIRD-PARTY.md).

boskoop ist ein unabhängiges Projekt und nicht mit Apple Inc. oder dem Linux-Mint-Team verbunden. „Mac“, „MacBook“, „Finder“, „Spotlight“, „Mission Control“, „Launchpad“, „Night Shift“, „Time Machine“, „AirDrop“ und „VoiceOver“ sind Marken von Apple Inc. und werden hier nur zum Vergleich genannt.
