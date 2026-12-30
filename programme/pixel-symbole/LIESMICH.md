# Pixel-Symbole

Eigene Symbole für alles, was Mac-Umsteiger täglich sehen: Programme im Dock und unter Programme, Ordner
(Dokumente, Downloads, Bilder …) und den Papierkorb. Es sind eigene Zeichnungen, keine Apple-Grafiken und
keine Apple-Logos.

## Die Formensprache: „Heidi pur“

Alle Symbole folgen dem Pixel-Apfel von Heidi Trimmel, der im boskoop-Logo sitzt. Die Regeln sind an ihrem
Apfel gemessen (10 mal 11 Module, 13 Blöcke):

1. **Ein Modul.** Jede Stufe, jede Kerbe und jedes lose Teil ist ein Modul groß (8 von 128 Einheiten).
   Nichts ist kleiner. Am Apfel sind 25 von 38 Kanten genau ein Modul lang.
2. **Keine lange Gerade.** Am Apfel misst die längste Kante 3 Module. Bei Gegenständen mit geraden Kanten
   (Brief, Blatt, Ordner) gilt das weicher, sonst erkennt man sie nicht mehr.
3. **Eine Masse.** Fast alles hängt zusammen. Lose sind höchstens zwei, drei Module, wie der Stiel des Apfels.
4. **Kerben statt Linien.** Innen wird nichts gezeichnet. Die Klappe am Brief, die Tasten am Rechner und die
   Zeilen am Blatt sind Lücken in der Masse.
5. **Schief mit System.** Links und rechts weichen um ein Modul voneinander ab, nichts ist gespiegelt.
6. **Eine Farbe und höchstens ein Akzent**, flach, ohne Verlauf, Schatten oder Glanz, auf einer ruhigen runden
   Kachel. Ordner, Papierkorb und Computer stehen ohne Kachel.
7. **Von Hand.** Jede Kante sitzt bis zu einem Achtel Modul daneben. Das ist fest ausgewürfelt, nicht zufällig:
   dasselbe Motiv sieht immer gleich aus.
8. **Heidis Hand.** Aus der Nähe sind die Ecken rund, die Kanten kippen und zittern leicht, so wie am echten
   Button. Die Werte stammen aus der Messung am Foto vom 30.12.2026: Eckradius im Mittel 0,19 Module, Kanten
   3,2 Grad gekippt, Beulen bis 0,1 Module. `quelle/hand.py` rechnet das aus, `HAND` in `quelle/heidi.py` stellt
   die Stärke ein (1 wie am Button, 0 mit dem Lineal). Heidis Apfel in Obstkorb, App-Laden und Einmachglas ist
   der wahre Umriss vom Foto (`quelle/apfel.json`).

**Keine Raute.** Die gewebte Raute gehört nur zum Logo der Distribution, nie in ein Symbol.

Wo ein Apfel vorkommt, ist es Heidis Apfel selbst: im Obstkorb in voller Größe, im App-Laden und im Einmachglas
verkleinert. `python3 quelle/machen.py messen` zeigt je Motiv die längste Kante, die Zahl der Teile und den
Anteil der größten Masse.

**Ein Bild für alle Größen.** WhiteSur zeichnet viele Symbole klein (16, 22, 24 px) anders als groß; im
Dock sprang das Bild beim Vergrößern. Hier gibt es je Motiv genau ein SVG, und die groben Blöcke bleiben
bis 16 px lesbar.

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
- Themen in den Konten (`~/.local/share/icons`) bearbeitet immer das Konto selbst: Einrichtung, Kalenderblatt und
  `zurueck.sh` rufen dafür `boskoop-als-konto ORDNER BEFEHL` auf, das den Befehl mit den Rechten des Kontos
  ausführt. Mit Systemrechten wird nur in `/usr/share/icons` geschrieben, und nur in Themen, die root gehören.
  Prüfung (Wegwerf-System, als root): `BOSKOOP_WEGWERF=1 sh programme/pixel-symbole/pruefen-konten.sh`.
- Updatefest: apt fasst WhiteSur, `/usr/local` und die Konten nicht an.

## Motive ändern

    python3 quelle/machen.py   # schreibt symbole/*.svg und symbole/kalender/1–31.svg neu

`quelle/satz.py` beschreibt jedes Motiv als Zeichenbild: `#` ist die Figur, `o` der Akzent, `.` ist leer,
ein Zeichen ist ein Modul. `quelle/heidi.py` hält die Regeln, die Farben, Heidis Apfel und die Kachel und macht
aus dem Zeichenbild den Umriss. Die Spürnase und die Einstellungen schreibt `machen.py` zu ihren Programmen
(`../finder-symbol`, `../systemeinstellungen`).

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
