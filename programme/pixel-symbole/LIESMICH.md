# Pixel-Symbole

Eigene Symbole im Pixel-Stil für alles, was Mac-Umsteiger täglich sehen: Programme im Dock und unter
Programme, Ordner (Dokumente, Downloads, Bilder …) und den Papierkorb. Es sind Parodien im Stil des
Finder-Gesichts, keine Apple-Grafiken und keine Apple-Logos.

**Ein Bild für alle Größen.** WhiteSur zeichnet viele Symbole klein (16, 22, 24 px) anders als groß; im
Dock sprang das Bild beim Vergrößern. Hier gibt es je Motiv genau ein SVG.

## Einbauen

    sudo sh einrichten.sh     # systemweit, alle Konten, Kalender zeigt täglich das Datum
    sh einrichten.sh          # nur im eigenen Konto, ohne sudo
    sudo sh zurueck.sh        # wieder heraus

## Wie es funktioniert

- `namen.txt`: welches Motiv unter welchen Symbolnamen liegt (z. B. `browser` → `firefox`).
- In jedes WhiteSur-Thema (`/usr/share/icons/WhiteSur*` und Kopien in `~/.local/share/icons`) kommt der
  Ordner `boskoop-pixel/scalable` mit den Bildern, dazu Verweise `16 … 512`, `16@2x … 512@2x` und `2x`.
  Sie stehen **am Ende** von `Directories=` (die @2x-Einträge am Ende von `ScaledDirectories=`, falls das
  Thema die Zeile hat): GTK nimmt bei gleich guten Treffern den zuletzt gelesenen Ordner (geprüft mit GTK 3.24,
  Maßstab 1 und 2, 16 bis 256 px).
- Kalender: `boskoop-kalender-heute` legt jeden Tag das passende Blatt aus `symbole/kalender/` hinein
  (systemd-Timer `boskoop-kalender.timer`: beim Start, stündlich und kurz nach Mitternacht).
- boskoops eigene Einträge (Programme, Spotlight, Kalender, Kontakte, iCloud …) heißen `boskoop-…`
  und liegen zusätzlich in hicolor.
- Updatefest: apt fasst WhiteSur, `/usr/local` und die Konten nicht an.

## Motive ändern

    python3 quelle/machen.py   # schreibt symbole/*.svg und symbole/kalender/1–31.svg neu

`quelle/satz.py` beschreibt jedes Motiv auf einem 16×16-Raster, `quelle/pixel.py` setzt es auf die
abgerundete Kachel (wie das Finder-Symbol). Der Finder selbst kommt aus `../finder-symbol`.

## Welche Programme ein Pixel-Symbol bekommen

Nur Programme, deren Bild im Dock **verlässlich** aus dem Symbolthema kommt. Das Dock (Plank mit bamf)
zeigt das Bild aus dem Starter (.desktop), solange es das laufende Fenster diesem Starter zuordnen kann.
Klappt die Zuordnung nicht, erscheint ein zweites Symbol mit dem Bild, das das Fenster selbst mitbringt.

- **Ja:** boskoops eigene Programme und Drittprogramme, deren Fensterklasse (`xprop WM_CLASS`) zum
  `StartupWMClass` bzw. Dateinamen ihres Starters passt. Am MintBook am 15.12.2026 live geprüft: LocalSend,
  Firefox, Rhythmbox, Thunderbird, Anwendungsverwaltung, Terminal, Rechner, Xreader, Xviewer, Xed,
  Archivmanager, Laufwerke, Warpinator, Sticky, LibreOffice Writer.
- **Nein, Originalsymbol lassen:** Programme, die ihr Bild selbst mitbringen und es bei Updates oder je nach
  Zustand wechseln (Electron/Chromium: Claude, Chrome, Brave, Signal; Spiele wie Prism/Minecraft).
  Ein wechselndes Bild wirkt kaputter als ein fremder Stil.
- **Passt die Klasse nicht,** wird der Starter berichtigt statt das Bild weggelassen: Deb-Programme über
  `klasse=` in `../mac-programme/boskoop-mac-namen` (z. B. Celluloid, Softwareupdate), Flatpaks über
  `../dock-zuordnung/boskoop-fensterklasse.trigger` (z. B. Signal).

Vor einem neuen Eintrag in `namen.txt`: Programm starten, `xprop WM_CLASS` aufs Fenster, mit dem Starter
vergleichen. Das Dock zoomt (Größe 60, Zoom 200 %, Maßstab 2 = bis 240 px): das Bild muss bei jeder Größe
von 16 bis 512 aus `boskoop-pixel` kommen.
