# Setzling: den boskoop-Stick am Mac machen (EN: Seedling)

**Deutsch:** Ein kleines Programm für macOS. Man startet es am alten Mac, es lädt das aktuelle boskoop,
prüft die Datei, schreibt sie auf den USB-Stick und prüft den Stick danach noch einmal. Ganz ohne Terminal,
auch auf **macOS 10.11 bis 10.14**, wo kein brauchbares balenaEtcher mehr läuft (neue Versionen brauchen
macOS 11, alte meldet macOS als „beschädigt“, weil balenas altes Zertifikat zurückgezogen ist).

Herunterladen: **https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip**
(`.github/workflows/setzling.yml` signiert es mit Michaels Developer-ID, lässt es von Apple notarisieren und
lädt es bei jedem Merge neu hoch).

## So geht es

1. `Setzling.zip` laden. Safari packt es von selbst aus, sonst die Zip-Datei doppelklicken.
2. „Setzling“ doppelklicken, macOS fragt einmal „aus dem Internet geladen, öffnen?“ → „Öffnen“.
   (Signiert und notarisiert. Nur ein unsigniertes Zip, z. B. selbst gebaut, braucht Rechtsklick → Öffnen.)
3. „Los“ → boskoop wird geladen (etwa 4 GB nach `~/Library/Caches/Setzling`, nicht nach Downloads: dort
   verbietet macOS ab 10.15 Skript-Programmen das Lesen; Abbrechen setzt später an derselben Stelle fort;
   nach dem erfolgreichen Schreiben wird die Datei gelöscht) → geprüft. Protokoll: `~/Library/Logs/Setzling.log`.
4. Stick aus der Liste wählen → „Löschen und schreiben“ → Mac-Passwort → warten (etwa 10 Minuten).
5. „Fertig!“ → Stick abziehen, am Ziel-Mac beim Einschalten die Wahltaste halten, „EFI Boot“ wählen.

Wer das ISO schon hat: „Eigene ISO-Datei …“ wählen. Passt sie nicht zur Prüfsumme der aktuellen Version,
bietet Setzling an, selbst zu laden.

## Sicherheit

- In der Liste stehen nur **ganze, externe Datenträger** (oder SD-Karten) zwischen 4 und 300 GB, die größer als
  das ISO sind. Nie die Startplatte, nie die Platte mit dem ISO, nie Disk-Images, nie interne Platten.
- Vor dem Schreiben eine Rückfrage mit dem Namen des Sticks; direkt davor wird noch einmal geprüft, ob es
  derselbe Stick ist.
- Prüfsumme: `boskoop.iso.sha256` vom Hauptlink (Cloudflare R2), mit Gegenprobe: Sie muss auch in der Liste
  [`iso/pruefsummen`](../../iso/pruefsummen) im Repo auf GitHub stehen (die letzten zwei Zeilen gelten). Passt das
  nicht zusammen, lädt Setzling nichts. Erreicht ein sehr altes macOS GitHub nicht, gilt wie früher die Prüfsumme
  vom Download-Ort (steht dann im Protokoll). Nach dem Schreiben wird der Stick roh zurückgelesen (`/dev/rdiskN`,
  ohne Zwischenspeicher) und mit derselben Prüfsumme verglichen.
- Der Mac schläft währenddessen nicht ein (`caffeinate`).

## Ehrlich: was offen ist

- **Noch auf keinem echten Mac getestet.** Der Ablauf ist unter Linux mit Attrappen geprüft
  (`bash programme/setzling/test/test.sh`: laden, prüfen, Stick-Liste filtert interne Platte, Disk-Image und
  2-TB-Festplatte heraus, schreiben, zurücklesen). Erst nach einem Test am Mac in die Anleitungen aufnehmen.
- **Gatekeeper:** Mit Developer-ID-Signatur und Notarisierung (Workflow) startet Setzling per Doppelklick.
  Signiert wird nur auf `main` (Job `signieren`, Umgebung `setzling`). Auf anderen Zweigen baut der Workflow
  ein unsigniertes Zip zum Ausprobieren: dann einmal Rechtsklick → Öffnen (bis macOS 14).
- Ältere Systeme ohne aktuelle Zertifikate (vor allem 10.11): Falls das Laden über HTTPS scheitert, ISO an
  einem anderen Gerät laden, auf den Mac kopieren und „Eigene ISO-Datei …“ nehmen.
- Fortschritt: ein Fenster, das sich alle paar Sekunden erneuert (nur Bordmittel: bash + AppleScript, damit
  nichts gebaut werden muss und es auf jedem Intel-Mac ab 10.9 läuft).

## Technik

`Setzling.app/Contents/MacOS/Setzling` ist ein winziger Starter (`quelle/starter.c`, baut der Workflow), der
`Resources/setzling.sh` als Kindprozess startet: So fragt macOS nach „Setzling“, nicht nach „bash“. Das Skript ist bash 3.2, Dialoge über `osascript` (Texte als
UTF-8-Dateien, nie als Argumente; Sprache aus `AppleLanguages`). Geschrieben wird von
`MacOS/stickschreiber` (`quelle/stickschreiber.c`): Es öffnet `/dev/rdiskN` über Apples `/usr/libexec/authopen
-stdoutpipe` (Passwortfenster von macOS, die geöffnete Datei kommt per SCM_RIGHTS zurück), schreibt ganze 1-MB-Blöcke
und liest zur Kontrolle zurück (SHA-256). `dd` „als Administrator“ (`do shell script … with administrator
privileges`) geht ab macOS 10.15 nicht: Der Datenschutz verweigert das Öffnen des Sticks („Operation not permitted“).
Davor `diskutil unmountDisk`, danach `diskutil eject`.

**Wichtig in bash 3.2:** Variable vor Sonderzeichen immer mit Klammern (`„${NAME}“`), sonst zählt bash das erste
Byte von „ “ zum Namen (leerer Name, kaputter Text, AppleScript-Fehler -1700). `test/test.sh` prüft das.

**Probelauf:** `test/test.sh` läuft unter Linux mit Attrappen und im Workflow auf echtem macOS mit deutscher
Sprache: echte Dialoge (`SETZLING_AUTO=1` antwortet nach 2 s selbst), echter `stickschreiber` mit authopen, einmal in
eine Datei und einmal auf ein echtes Gerät (RAM-Disk). Bildschirmfotos stehen base64 im Protokoll. `zip-bauen.sh` packt die App unsigniert (zum Testen unter Linux). Symbol: boskoop-Zeichen
(`iso/boskoop-zeichen.svg`).

---

## English

**Seedling** is a small macOS app that downloads the current boskoop ISO, verifies its SHA-256, lets you pick
only external USB sticks, writes the image (admin password) and reads it back to verify. Works without a
terminal on macOS 10.9 and newer, including 10.11–10.14 where balenaEtcher no longer runs. Signed with a
Developer ID and notarized by the workflow, so it opens with a double-click. Tested on a real Mac with macOS 13 Ventura (stick written and booted); logic also tested on Linux with
mocks (`test/test.sh`). Feedback from other macOS versions is very welcome. Download: https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip
