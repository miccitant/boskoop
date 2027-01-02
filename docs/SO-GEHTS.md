# boskoop installieren: Schritt für Schritt für Mac-Umsteiger

**Deutsch** · [English](HOW-TO.md)

Diese Anleitung ist für dich, wenn du bisher nur einen Mac benutzt hast und noch nie mit Linux zu tun hattest. Du brauchst keine Vorkenntnisse und musst keine Befehle eintippen.

**Was ist boskoop?** Ein kostenloses Betriebssystem für alte Intel-Macs (MacBook, iMac, Mac mini), also ein Ersatz für macOS. Es heißt Linux, sieht aber aus wie ein Mac und lässt sich auch so bedienen: Dock unten, Menüleiste oben, Cmd+C und Cmd+V wie gewohnt.

**Dauer:** etwa eine Stunde, plus Zeit fürs Herunterladen.

**Sprache:** boskoop spricht Deutsch und Englisch, je nachdem, welche Sprache du beim Installieren wählst.

## Was du brauchst

- Deinen alten Mac (Intel, Baujahr etwa 2009 bis 2015), ein MacBook am Strom. iMac und Mac mini gehen auch, sind aber noch ungetestet: Wir freuen uns über deine Rückmeldung.
- Einen **USB-Stick mit mindestens 8 GB**. Alles, was darauf ist, wird gelöscht.
- Einen Computer mit Internet zum Herunterladen. Das kann der alte Mac selbst sein, solange er noch startet.
- Bei MacBooks ab 2015 mit nur USB-C: einen Adapter für den Stick
- Bei iMac, Mac mini und Mac Pro: eine Tastatur mit Option-Taste (⌥), am besten eine Apple-Tastatur oder eine mit Kabel
- Für WLAN während der Einrichtung: dein WLAN-Passwort

Nicht sicher, welchen Mac du hast? Am Mac oben links auf das Apfel-Menü und „Über diesen Mac“ klicken. Dort steht zum Beispiel „MacBook Pro (13 Zoll, Ende 2013)“.

## Schritt 1: Deine Daten sichern

**Wichtig:** Beim Installieren wird macOS mit allen Daten vom Mac gelöscht. Sichere deshalb vorher alles, was du behalten willst.

- Am einfachsten mit **Time Machine** auf eine externe Festplatte (Systemeinstellungen › Time Machine).
- Oder Fotos, Dokumente und Musik von Hand auf eine externe Festplatte oder einen zweiten Stick kopieren.
- Passwörter aus Safari: Safari › Einstellungen › Passwörter › Exportieren. Die Datei gut aufheben und später wieder löschen.

Später holt der eingebaute Umzugsassistent deine Daten aus der Sicherung zurück.

## Schritt 2: boskoop herunterladen

> 🌱 **Am Mac geht es einfacher: [Setzling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip)** (145 KB). Unser eigenes kleines Mac-Programm lädt boskoop, prüft es und macht den Stick, alles in einem: laden, öffnen, „Los“ klicken, Stick auswählen, Passwort eingeben. Ab macOS 10.9, ohne Terminal und ohne balenaEtcher. **Damit überspringst du Schritt 2 und 3 und machst bei [Schritt 4](#schritt-4-den-mac-vom-stick-starten) weiter.** Bisher getestet auf macOS 13 Ventura. Sag uns bitte im [Forum für Rückmeldungen](https://github.com/miccitant/boskoop/issues/new/choose), ob es auf deinem Mac klappt; wenn nicht, schick das Protokoll `~/Library/Logs/Setzling.log` mit.
>
> **Neu, auch für Linux** (bitte testen): [Setzling-Linux.deb](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.deb) für Ubuntu, Linux Mint und Debian, [Setzling-Linux.rpm](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.rpm) für Fedora und openSUSE. Doppelklicken, installieren, „Setzling“ im Programm-Menü öffnen.

Ohne Setzling geht es so:

1. Auf diesen Link klicken: **[boskoop-22.3.5.iso herunterladen](https://pub-eedca3772b6a436a827a19651e6e90bb.r2.dev/aktuell/boskoop.iso)**. Der Download startet sofort.
2. Die Datei heißt `boskoop-22.3.5.iso` und ist etwa 4 GB groß. Mit schnellem Internet dauert das ein paar Minuten, sonst eine halbe Stunde oder länger.
3. **Klappt es nicht?** Dieselbe Datei gibt es auch auf [SourceForge](https://sourceforge.net/projects/boskoop/files/latest/download).

4. **Prüfen, ob der Download heil ist** (empfohlen, dauert eine Minute): Terminal öffnen (Programme › Dienstprogramme › Terminal), diese Zeile hineinkopieren und Enter drücken:

   ```
   shasum -a 256 ~/Downloads/boskoop-22.3.5.iso
   ```

   Wichtig ist das Leerzeichen zwischen `256` und `~/Downloads`. Herauskommen muss genau diese Zeichenfolge:

   `6960fdc4155808b2d0a0af2e861385da687e737caca5c93b6e304931f1b138a9`

   Steht dort etwas anderes, die Datei löschen und noch einmal herunterladen.

Eine „ISO“ ist eine Art Paket, in dem das ganze System steckt. Öffne sie nicht per Doppelklick, sie kommt im nächsten Schritt auf den Stick.

## Schritt 3: Den USB-Stick vorbereiten

Am Mac am einfachsten mit **[Setzling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip)** (siehe Schritt 2). Sonst gibt es dafür das kostenlose Programm **balenaEtcher**.

1. Auf **[etcher.balena.io](https://etcher.balena.io)** balenaEtcher für deinen Computer herunterladen und öffnen. Am Mac: die Datei öffnen und das Programm in den Ordner „Programme“ ziehen.
   - **Mac mit macOS 10.15 Catalina?** Die neueste Version braucht macOS 11 oder neuer, ihr Symbol ist dann durchgestrichen. Nimm stattdessen **[balenaEtcher 1.19.25](https://github.com/balena-io/etcher/releases/download/v1.19.25/balenaEtcher-1.19.25-x64.dmg)**, sie macht genau dasselbe.
   - **Mac mit macOS 10.14 Mojave oder älter?** Dort läuft kein brauchbares balenaEtcher mehr. Nimm **[Setzling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip)** (siehe Schritt 2) oder mach den Stick an einem anderen Computer.

2. Den USB-Stick einstecken.
3. In balenaEtcher:
   - **„Flash from file“** klicken und `boskoop-22.3.5.iso` aus dem Ordner „Downloads“ wählen.
   - **„Select target“** klicken und deinen USB-Stick wählen. Achte darauf, dass es wirklich der Stick ist und nicht eine externe Festplatte.
   - **„Flash!“** klicken und dein Passwort eingeben, wenn der Mac danach fragt.
4. Warten, bis „Flash Complete“ erscheint (etwa 10 Minuten). Danach meldet der Mac vielleicht, dass er den Stick nicht lesen kann. Das ist normal, einfach auf „Auswerfen“ klicken.

## Schritt 4: Den Mac vom Stick starten

1. Den Mac ausschalten und den Stick einstecken.
2. Einschalten und **sofort die Option-Taste (⌥, auch „alt“) gedrückt halten**, bis Symbole erscheinen.
3. Das gelbe Symbol **„EFI Boot“** anklicken (oder mit den Pfeiltasten wählen und Enter drücken).
4. Es erscheint ein Menü mit weißer Schrift. **„Start boskoop … - Deutsch“** ist schon ausgewählt, einfach Enter drücken (für Englisch den Eintrag darunter wählen). Nach ein bis zwei Minuten siehst du den boskoop-Schreibtisch.

Jetzt läuft boskoop nur vom Stick. Auf dem Mac ist noch nichts verändert. Probier in Ruhe aus, ob WLAN, Ton und Trackpad gehen. Wenn du doch nicht willst: ausschalten, Stick abziehen, und dein Mac startet wie vorher.

Der Bildschirm bleibt schwarz? Noch einmal starten und im weißen Menü „Kompatibilitätsmodus“ wählen.

## Schritt 5: boskoop fest installieren

1. Auf dem Schreibtisch doppelt auf **„boskoop 22.3.5 installieren“** klicken. Deutsch und die deutsche Tastatur sind im Installer schon ausgewählt.
2. Sprache wählen, zum Beispiel **Deutsch**, dann „Weiter“. Diese Sprache gilt auch für die boskoop-Programme wie die Willkommenstour.
3. Tastatur: einfach die Sprache wählen, zum Beispiel „Deutsch“. Die Mac-Tastatur stellt sich später von selbst richtig ein.
4. Mit dem WLAN verbinden, wenn gefragt.
5. Den Haken bei **„Multimedia-Codecs installieren“** setzen. Damit laufen später Videos und Musik.
6. Bei der Frage nach der Installationsart **„Festplatte löschen und … installieren“** wählen und bestätigen. Ab hier wird macOS gelöscht.
7. Ort wählen (Klick auf die Karte bei Wien, Berlin oder Zürich).
8. Deinen Namen, einen Namen für den Computer und ein **Passwort** eingeben. Das Passwort gut merken, du brauchst es zum Anmelden und wenn du etwas am System änderst.
9. Warten, bis die Installation fertig ist (etwa 15 bis 30 Minuten). Dann auf **„Jetzt neu starten“** klicken und den Stick abziehen, wenn du dazu aufgefordert wirst.

## Schritt 6: Der erste Start

1. Mit deinem Passwort anmelden.
2. boskoop richtet sich kurz selbst ein: Mac-Tastatur, Bildschirmgröße und beim MacBook der Akku-Schutz, passend zu deinem Mac.
3. Wenn es darum bittet, **einmal abmelden und wieder anmelden**.
4. Die **Willkommenstour** öffnet sich. Sie zeigt dir die wichtigsten Dinge und bietet an, deine Daten vom Mac zu übernehmen.

## Deine Daten zurückholen

In der Willkommenstour, und jederzeit wieder: ⌘ + Leertaste drücken und **„Umzug“** tippen (oder im Obstkorb bzw. in den Systemeinstellungen unter Allgemein) › **„Daten vom Mac übernehmen“**. Schließ deine Time Machine-Festplatte oder die Festplatte mit deinen Sicherungen an und folge den Schritten. Der Assistent übernimmt Dokumente, Fotos, Musik, Mail, Kontakte, Kalender und Lesezeichen. Deine Sicherung wird dabei nur gelesen, nicht verändert.

Ein Haken: Time Machine-Sicherungen von macOS 11 (Big Sur) oder neuer kann boskoop noch nicht lesen. Kopiere die Daten dann am Mac von Hand auf eine Festplatte oder einen Stick.

## Was wo ist: vom Mac zu boskoop

| Am Mac | In boskoop |
|---|---|
| Finder | Spürnase (erstes Symbol im Dock) |
| Spotlight (⌘ Leertaste) | Lupe (⌘ Leertaste) |
| Mission Control | Vogelperspektive (drei Finger nach oben, F3) |
| Launchpad | Obstkorb (im Dock), oben rechts lässt sich die Ansicht umstellen: Kategorien, Name, Datum … |
| Night Shift | Kerzenlicht (im Kontrollzentrum) |
| Time Machine | Einmachglas (Datensicherung) |
| AirDrop | Brieftaube (LocalSend), ohne App am iPhone: „Mit dem iPhone teilen“ (QR-Code) |
| Allgemeine Zwischenablage | Gemeinsame Zwischenablage: Einstellungen › Allgemein › Teilen, Geräte koppeln; vom iPhone mit Doppeltippen auf die Rückseite |
| Teilen im Rechtsklick | Rechtsklick auf Dateien, „Teilen“: Mail, Brieftaube oder iPhone |
| Dateifreigabe, Druckerfreigabe | Einstellungen › Allgemein › Teilen (nur im Heimnetz) |
| Dashboard (bis 2019) | Fensterbrett (⌥ und die Vogelperspektive-Taste F3, im Menü oder als Aktive Ecke) |
| Schreibtisch-Widgets | Rechtsklick auf den Schreibtisch, „Widgets bearbeiten …“: 43 Widgets in bis zu vier Größen |
| Fenster einrollen (bis Mac OS 9) | ⌥-Doppelklick auf die Titelleiste, oder als normaler Doppelklick: Einstellungen › Schreibtisch & Dock |
| Zeitplan zum Ein- und Ausschalten (bis 2022) | Einstellungen › Batterie › Zeitplan |
| Papierkorb nach 30 Tagen leeren | Einstellungen › Allgemein › Speicher, dort räumen sich auch Ordner selbst auf |
| System 1 bis Mac OS 9 | Streuobstwiese (im Menü): alte Macs im Browser |
| VoiceOver (⌘F5) | Vorleser (⌘F5) |
| Vorschau | Schaukasten (öffnet PDFs und Bilder per Doppelklick; Text in Fotos markieren und kopieren) |
| Photo Booth | Knipskiste: Fotos, Fotostreifen und Videos mit Effekten |
| Lexikon (⌃⌘D) | Wörterbuch (Wort markieren, ⌃⌘D) |
| Zwischenablage-Verlauf (ab macOS 26) | Lupe öffnen (⌘ Leertaste), dann ⌘4 |
| Startvolume | Einstellungen › Allgemein › Startvolume |
| Front Row (bis 2011) | Sofakino: Filme, Musik und Fotos im Vollbild, auch mit der alten Apple-Fernbedienung |
| Nachrichten | Flaschenpost: SMS und iMessage vom iPhone lesen und beantworten (koppeln über Bluetooth; nur neue Nachrichten, keine Bilder; Macs ab Bluetooth 4.0, also etwa ab 2011/2012) |
| Notizen | Zettelkasten (Ordner, Bilder, Checklisten; die iCloud-Notizen bleiben unter „iCloud Notizen“) |
| Sammelalbum (1984 bis Mac OS 9) | Sammelalbum: Texte, Bilder und Links hineinziehen oder ⌘V, bei Bedarf wieder herausziehen |
| Icon austauschen (Informationen › Icon einsetzen) | Knopfpresse: eigenes Pixel-Icon machen oder „Eine App als Vorlage“ umwandeln, dann „Im System benutzen“. Alle auf einmal: „Alle Apps umwandeln“ |
| App Store | App Store (im Menü), dazu der Pflücker für Programme von GitHub |
| Systemeinstellungen | Einstellungen (im Menü) |
| Safari | Firefox |
| Kalender | Kalender: Termine und Aufgaben aus iCloud, Google, Microsoft, Nextcloud, Abos und Dateien |
| Mail, Kontakte | Thunderbird |
| Pages, Numbers, Keynote | LibreOffice Writer, Calc, Impress |
| Softwareupdate | Softwareupdate (Apfelmenü, ein Klick auf „Jetzt aktualisieren“) |

Die Tastenkürzel sind wie am Mac: Cmd+C kopieren, Cmd+V einfügen, Cmd+Q beenden, Cmd+Tab Programme wechseln. Umlaute und Sonderzeichen gehen wie gewohnt mit der Option-Taste.

## Updates

boskoop sagt dir von selbst Bescheid, wenn Updates bereitstehen. Dann genügt ein Klick: **Apfelmenü › Softwareupdate › „Jetzt aktualisieren“**, ohne Passwort. Du kannst dabei weiterarbeiten. Wer sich gar nicht darum kümmern mag, schaltet dort „Automatisch aktualisieren“ ein. Was wann neu war, steht im „Update-Verlauf“.

## Hilfe

Die ausführliche Beschreibung aller Funktionen und eine Liste der Mac-Modelle steht in der [Anleitung](ANLEITUNG.md). Fragen und Probleme kannst du auf [macfixer.org](https://macfixer.org) oder als [Issue auf GitHub](https://github.com/miccitant/boskoop/issues) melden. Schreib dazu, welchen Mac du hast.
