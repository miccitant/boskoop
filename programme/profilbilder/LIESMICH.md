# Profilbilder zur Auswahl

40 eigene Zeichnungen für das Kontobild (Tiere, Natur, Freizeit, Pixel). Dazu zeigt die Auswahl acht der
boskoop-Hintergrundbilder als „Farben“, dafür braucht es keine weiteren Dateien.

Zu finden in den Systemeinstellungen: oben auf den eigenen Namen, dann auf das Bild klicken.

- `quelle/motive.py` zeichnet alle Bilder, `python3 quelle/machen.py` schreibt sie nach `bilder/`.
- Volle Fläche 512 x 512, das Wichtige im Kreis. Nur Flächen und Verläufe, keine Filter, keine Schrift.
- Die Gruppe Pixel folgt den Regeln der Pixel-Symbole (`../pixel-symbole/quelle/heidi.py`); der Apfel darin ist der
  von Heidi Trimmel.
- Ein neues Bild braucht auch einen Eintrag mit Namen in `PROFILBILDER` in
  `../systemeinstellungen/boskoop-einstellungen`. `pruefen.py` meldet, wenn etwas fehlt.

Vorher geprüft: Mint bringt in „Mugshot“ und unter `/usr/share/pixmaps/faces` eigene Fotos mit. Sie sind zum großen
Teil nur 96 x 96 Pixel groß (auf Retina unscharf) und passen im Stil nicht zusammen, deshalb eigene Bilder.
