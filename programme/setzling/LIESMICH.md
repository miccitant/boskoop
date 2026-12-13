# Setzling: den boskoop-Stick am Mac machen (EN: Seedling)

**Deutsch:** Ein kleines Programm für macOS. Man startet es am alten Mac, es lädt das aktuelle boskoop,
prüft die Datei, schreibt sie auf den USB-Stick und prüft den Stick danach noch einmal. Ganz ohne Terminal,
auch auf **macOS 10.11 bis 10.14**, wo kein brauchbares balenaEtcher mehr läuft (neue Versionen brauchen
macOS 11, alte meldet macOS als „beschädigt“, weil balenas altes Zertifikat zurückgezogen ist).

Herunterladen: **https://miccitant.github.io/boskoop/Setzling.zip** (baut die Paketquelle bei jedem Merge neu).

## So geht es

1. `Setzling.zip` laden. Safari packt es von selbst aus, sonst die Zip-Datei doppelklicken.
2. **Beim ersten Mal: Rechtsklick (oder ctrl-Klick) auf „Setzling“ → „Öffnen“ → „Öffnen“.** Ein normaler
   Doppelklick meldet „nicht verifizierter Entwickler“, weil boskoop keinen bezahlten Apple-Entwickler-Zugang
   (99 €/Jahr) hat. Danach geht Doppelklick.
3. „Los“ → boskoop wird geladen (etwa 4 GB, liegt danach als `boskoop.iso` im Ordner Downloads und wird
   beim nächsten Mal wiederverwendet; Abbrechen setzt später an derselben Stelle fort) → geprüft.
4. Stick aus der Liste wählen → „Löschen und schreiben“ → Mac-Passwort → warten (etwa 10 Minuten).
5. „Fertig!“ → Stick abziehen, am Ziel-Mac beim Einschalten die Wahltaste halten, „EFI Boot“ wählen.

Wer das ISO schon hat: „Eigene ISO-Datei …“ wählen. Passt sie nicht zur Prüfsumme der aktuellen Version,
bietet Setzling an, selbst zu laden.

## Sicherheit

- In der Liste stehen nur **ganze, externe Datenträger** (oder SD-Karten) zwischen 4 und 300 GB, die größer als
  das ISO sind. Nie die Startplatte, nie die Platte mit dem ISO, nie Disk-Images, nie interne Platten.
- Vor dem Schreiben eine Rückfrage mit dem Namen des Sticks; direkt davor wird noch einmal geprüft, ob es
  derselbe Stick ist. `schreiben.sh` (läuft als Administrator) prüft das alles selbst noch einmal.
- Prüfsumme: `boskoop.iso.sha256` vom Hauptlink (Cloudflare R2). Nach dem Schreiben wird der Stick roh
  zurückgelesen (`/dev/rdiskN`, ohne Zwischenspeicher) und mit derselben Prüfsumme verglichen.
- Der Mac schläft währenddessen nicht ein (`caffeinate`).

## Ehrlich: was offen ist

- **Noch auf keinem echten Mac getestet.** Der Ablauf ist unter Linux mit Attrappen geprüft
  (`bash programme/setzling/test/test.sh`: laden, prüfen, Stick-Liste filtert interne Platte, Disk-Image und
  2-TB-Festplatte heraus, schreiben, zurücklesen). Erst nach einem Test am Mac in die Anleitungen aufnehmen.
- **Gatekeeper:** ohne Apple-Developer-ID (99 €/Jahr) geht es nicht ohne den einmaligen Rechtsklick → Öffnen.
  Das klappt von macOS 10.9 bis macOS 14. Ab macOS 15 gibt es den Rechtsklick-Weg nicht mehr (dort:
  Systemeinstellungen → Datenschutz & Sicherheit → „Dennoch öffnen“), aber dort läuft ohnehin das aktuelle
  balenaEtcher. Mit Developer-ID + Notarisierung entfiele der Rechtsklick auf 10.15 und neuer.
- Ältere Systeme ohne aktuelle Zertifikate (vor allem 10.11): Falls das Laden über HTTPS scheitert, ISO an
  einem anderen Gerät laden, auf den Mac kopieren und „Eigene ISO-Datei …“ nehmen.
- Fortschritt: ein Fenster, das sich alle paar Sekunden erneuert (nur Bordmittel: bash + AppleScript, damit
  nichts gebaut werden muss und es auf jedem Intel-Mac ab 10.9 läuft).

## Technik

`Setzling.app/Contents/MacOS/setzling` ist ein bash-3.2-Skript, Dialoge über `osascript` (Texte als
Argumente, Sprache aus `AppleLanguages`). `Resources/schreiben.sh` läuft per `do shell script … with
administrator privileges`: `diskutil unmountDisk`, `dd bs=1m` auf `/dev/rdiskN` (Fortschritt per SIGINFO),
zurücklesen, `diskutil eject`. `zip-bauen.sh` packt die App mit Ausführungsrechten. Symbol: boskoop-Zeichen
(`iso/boskoop-zeichen.svg`).

---

**English:** A small macOS app that downloads the current boskoop ISO, verifies its SHA-256, lets you pick
only external USB sticks, writes the image (admin password) and reads it back to verify. Works without a
terminal on macOS 10.9 and newer, including 10.11–10.14 where balenaEtcher no longer runs. First launch:
right-click → Open (no paid Apple Developer ID). Not yet tested on a real Mac; logic tested on Linux with
mocks (`test/test.sh`). Download: https://miccitant.github.io/boskoop/Setzling.zip
