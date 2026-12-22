# Feinschliff: der zweite Symbolsatz

Die Pixel-Symbole (`programme/pixel-symbole`) sind und bleiben der Standard von boskoop. Wer es ruhiger mag, wählt in
den Systemeinstellungen unter **Erscheinungsbild** bei „Symbole“ den Satz **Feinschliff**. Das gilt sofort und nur für
das eigene Konto, ohne Passwort, für Dock, Obstkorb, Ordner, Papierkorb und Kalenderblatt.

## Regeln des Satzes

1. Ruhige, glatte Formen: ein weißer oder heller Gegenstand auf einer klaren Farbe.
2. Wenige Farben je Symbol, ein sanfter Verlauf von oben nach unten, ein weicher Schatten unter dem Gegenstand.
3. **Genau ein scharfes Pixel** in jedem Symbol: die Verbindung zum boskoop-Apfel.
4. Dieselben Motive wie im Pixel-Satz (Spürnase, Obstkorb, Einmachglas …), damit niemand umlernen muss.
5. Keine Apple-Motive: nie dieselbe Farbe **und** dasselbe Bild wie das Mac-Programm (Mail ist rot, der Kalender
   orange, der Browser eine weiße Windrose). Keine Raute, kein Gold.

## Technik

- `quelle/machen.py` schreibt alle Bilder nach `symbole/` (Formen in `motive.py`, Farben und Helfer in `form.py`).
  `ziffern.json` enthält die Umrisse der Ziffern 0 bis 9 aus Inter Display Bold (SIL Open Font License 1.1).
- `thema-bauen.sh ORDNER` macht daraus die Symbolthemen `boskoop-feinschliff` und `boskoop-feinschliff-dark`. Die Namen
  kommen aus `../pixel-symbole/namen.txt`; ein neues Programm dort braucht also auch hier ein Bild (`pruefen.py`
  meldet fehlende). Alles, was wir nicht zeichnen, kommt über `Inherits` aus WhiteSur, auch die Leisten-Symbole.
- Umgeschaltet wird nur die Xfce-Einstellung `/Net/IconThemeName`. Hell, Dunkel und Automatisch behalten den Satz.
- `boskoop-kalender-heute` legt das Blatt des Tages auch in diesen Satz.
- Das Paket baut die Themen fertig ein (`paket/inhalt.sh`). Ohne Paket: `sudo sh einrichten.sh`, zurück mit `zurueck.sh`.

Prüfen: `python3 -I programme/feinschliff-symbole/pruefen.py` (braucht python3-gi und GTK 3)
