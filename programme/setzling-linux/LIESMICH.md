# Setzling für Linux: den boskoop-Stick unter Linux machen (EN: Seedling)

**Deutsch:** Das Gegenstück zur Mac-App [Setzling](../setzling/LIESMICH.md), für alle, die schon Linux haben und
nicht lange herumprobieren wollen. Es lädt das aktuelle boskoop, prüft die Datei, schreibt sie auf den USB-Stick
und prüft den Stick danach noch einmal. Ganz ohne Terminal.

| Start | Stick wählen | Fertig |
|---|---|---|
| ![Start](bilder/start-de.png) | ![Stick wählen](bilder/stick-de.png) | ![Fertig](bilder/fertig-de.png) |

Herunterladen:
- **Ubuntu, Linux Mint, Debian, Pop!_OS, elementary, Zorin …:**
  **https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.deb**
- **Fedora, openSUSE …:** **https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.rpm**

## So geht es

1. Die passende Datei laden und doppelklicken → „Installieren“ (Mint: Paketinstallation, Ubuntu: App Center,
   Fedora: Software). Einmal das eigene Passwort eingeben.
2. „Setzling“ im Programm-Menü öffnen → „Los“. boskoop wird geladen (etwa 4 GB nach `~/.cache/setzling`;
   Abbrechen setzt später an derselben Stelle fort; liegt schon ein passendes `boskoop.iso` im Download-Ordner,
   nimmt Setzling das) und geprüft.
3. USB-Stick einstecken: Er erscheint von selbst in der Liste → „Löschen und schreiben …“ → Rückfrage bestätigen →
   das System fragt nach dem Passwort → warten (etwa 5 bis 15 Minuten).
4. „Fertig!“ → Stick abziehen, am Mac beim Einschalten die Wahltaste halten, „EFI Boot“ wählen.

Wer das ISO schon hat: „Eigene ISO-Datei …“. Passt sie nicht zur Prüfsumme der aktuellen Version, bietet Setzling
an, selbst zu laden.

Voraussetzungen: ein Linux-Schreibtisch mit GTK 3, Python 3.6+ und udisks2. Das haben Ubuntu ab 18.04, Mint ab 19,
Debian ab 10 und Fedora ohnehin; das Paket zieht Fehlendes selbst nach. Es ist reines Python, läuft also auch auf
32-Bit-Systemen. Andere Distributionen (Arch …): `setzling.py` direkt starten.

## Sicherheit

- In der Liste stehen nur **ganze, externe Datenträger** (USB, SD-Karte) zwischen 4 und 300 GB, die größer als das
  ISO sind. Nie die Platte mit `/`, `/boot`, `/home`, dem Zwischenspeicher oder dem ISO, nie interne Platten.
- Vor dem Schreiben eine Rückfrage mit dem Namen des Sticks; direkt davor wird noch einmal geprüft, ob es derselbe
  Stick ist.
- Setzling läuft nie als root. Den Stick öffnet udisks2 (`OpenDevice`), das System fragt dafür mit seinem eigenen
  Passwortfenster (polkit, Aktion `org.freedesktop.udisks2.open-device`).
- Prüfsumme: `boskoop.iso.sha256` vom Hauptlink (Cloudflare R2), mit Gegenprobe: Sie muss auch in der Liste
  [`iso/pruefsummen`](../../iso/pruefsummen) im Repo auf GitHub stehen (die letzten zwei Zeilen gelten). Passt das
  nicht zusammen, lädt Setzling nichts. Ist GitHub nicht erreichbar, gilt wie früher die Prüfsumme vom
  Download-Ort (steht dann im Protokoll). Nach dem Schreiben verwirft Setzling den Zwischenspeicher des Systems
  für den Stick (`posix_fadvise`) und liest ihn zurück: SHA-256 muss gleich sein.
- Während des Schreibens schläft der Computer nicht ein, und das Fenster lässt sich nicht versehentlich schließen.

Protokoll für Fehlermeldungen: `~/.cache/setzling/setzling.log` (Knopf „Protokoll zeigen“ bei Fehlern).

## Ehrlich: was getestet ist

- `test/test.py`: Regeln der Stick-Liste (interne Platte, 2-TB-Platte, zu kleiner Stick, Stick mit dem ISO,
  SD-Karte, leerer Kartenleser), Laden mit Fortsetzen, Prüfsumme, Schreiben + Zurücklesen, kaputter Stick wird
  erkannt, ganzer Ablauf der Oberfläche unter Xvfb auf Deutsch und Englisch (der „Stick“ ist eine Datei).
- Echtes udisks2 2.10 (Ubuntu 24.04): `OpenDevice` auf ein Loop-Gerät, schreiben, zurücklesen: in Ordnung (als root,
  also ohne Passwortfenster).
- **Noch nicht** mit echtem USB-Stick und Passwortfenster auf einem echten Linux-Schreibtisch.

## Technik

Eine Datei `setzling.py` (Python 3 + GTK 3 über PyGObject, udisks2 über D-Bus). Bilder des wachsenden
Pixel-Setzlings und die Sätze über boskoop teilt es mit der Mac-App (`../setzling/Setzling.app/Contents/Resources`).
`pakete-bauen.sh` baut `Setzling-Linux.deb` und `Setzling-Linux.rpm`; der Workflow
`.github/workflows/setzling-linux.yml` testet, baut und lädt beide bei jedem Merge in das Release `setzling`.

---

**English:** The Linux counterpart of the Mac app Seedling. Download the
[.deb](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.deb) (Ubuntu, Mint, Debian …)
or [.rpm](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.rpm) (Fedora, openSUSE …),
double-click it, install, open “Seedling”, click “Start”, plug in the stick, choose it, enter your password.
It downloads boskoop, verifies the SHA-256, writes it through udisks2 (never runs as root, only external sticks are
offered) and reads the stick back to verify. Needs GTK 3, Python 3.6+ and udisks2. Not yet tested with a real USB
stick on a real desktop.

| Start | Choose the stick | Done |
|---|---|---|
| ![Start](bilder/start-en.png) | ![Choose the stick](bilder/stick-en.png) | ![Done](bilder/fertig-en.png) |
