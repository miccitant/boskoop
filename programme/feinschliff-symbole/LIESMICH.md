# Feinschliff: der zweite Symbolsatz

Die Pixel-Symbole (`programme/pixel-symbole`) sind und bleiben der Standard von boskoop. Wer es ruhiger mag, wählt in
den Systemeinstellungen unter **Erscheinungsbild** bei „Symbole“ den Satz **Feinschliff**. Das gilt sofort und nur für
das eigene Konto, ohne Passwort, für Dock, Obstkorb, Ordner, Papierkorb und Kalenderblatt.

## Regeln des Satzes: Einlegearbeit

Feinschliff heißt: aus rohen Kästchen werden polierte Stücke, die jemand mit Geduld passgenau nebeneinanderlegt. Darum:

1. **Eine Ebene.** Alle Stücke liegen nebeneinander, nichts schwebt, kein Schatten. Tiefe kommt nur von der schmalen
   Fase am Rand jedes Stücks.
2. **Eine Fuge.** Überall gleich breit (8 von 512 Einheiten) und in einem dunklen Ton der Kachelfarbe. Eine Fuge läuft
   immer weiter bis zur nächsten Fuge oder zum Rand, sie endet nie im Nichts.
3. **Ein Licht.** Es kommt für alle Stücke aus derselben Richtung, von oben. Benachbarte Stücke sind verschieden
   poliert, darum schimmert jedes anders.
4. **Genau ein rohes Pixel** in jedem Symbol: flach, scharfkantig, ungeschliffen. Das ist der Apfel, aus dem alles kommt.
5. Dieselben Motive wie im Pixel-Satz (Spürnase, Obstkorb, Einmachglas …), damit niemand umlernen muss. Dazu kommen
   Motive für Programme von Mint und boskoop, die der Pixel-Satz nicht kennt (`namen.txt` hier im Ordner).
6. Keine Apple-Motive: nie dieselbe Farbe **und** dasselbe Bild wie das Mac-Programm (der Browser ist eine weiße
   Windrose, Notizen ein Zettel vor Himmelblau). Keine Raute, kein Gold.

## Technik

- Gezeichnet wird in der Knopfpresse, damit ihr Material „Einlegearbeit“ und dieser Satz immer dasselbe zeigen:
  `../knopfpresse/web/einlage.js` ist der Zeichenmotor (legt Stücke ein, zieht die Fugen, poliert),
  `../knopfpresse/web/einlage-satz.js` enthält die Motive. Die Ziffern der Kalenderblätter sind Umrisse aus Inter Display
  Bold (SIL Open Font License 1.1).
- `node quelle/machen.mjs` schreibt daraus alle Bilder nach `symbole/` (knapp zehn Sekunden, ohne Zusatzpakete), mit
  Namen dahinter nur diese Motive. **Nach jeder Änderung an den zwei Dateien laufen lassen.**
- Jedes Bild besteht nur aus Flächen und Verläufen, ohne Filter: ein altes MacBook zeichnet es ohne Mühe.
- `thema-bauen.sh ORDNER` macht daraus die Symbolthemen `boskoop-feinschliff` und `boskoop-feinschliff-dark`. Die Namen
  kommen aus `../pixel-symbole/namen.txt`; ein neues Programm dort braucht also auch hier ein Bild (`pruefen.py`
  meldet fehlende). Dazu kommt `namen.txt` in diesem Ordner. Namen rechts vom Doppelpunkt stehen auch in Leisten und
  Menüs (Bluetooth, Mikrofon …): sie kommen nicht ins Thema, daran erkennt nur die Knopfpresse das Programm. Alles, was wir nicht zeichnen, kommt über `Inherits` aus WhiteSur, auch die Leisten-Symbole.
- Umgeschaltet wird nur die Xfce-Einstellung `/Net/IconThemeName`. Hell, Dunkel und Automatisch behalten den Satz.
- `boskoop-kalender-heute` legt das Blatt des Tages auch in diesen Satz.
- Das Paket baut die Themen fertig ein (`paket/inhalt.sh`). Ohne Paket: `sudo sh einrichten.sh`, zurück mit `zurueck.sh`.

Prüfen: `python3 -I programme/feinschliff-symbole/pruefen.py` (braucht python3-gi und GTK 3)
