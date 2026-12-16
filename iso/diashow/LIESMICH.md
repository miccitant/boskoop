# Installer-Diashow

Während boskoop installiert, zeigt der Installer (ubiquity) diese Folien statt der von Linux Mint: acht Folien auf Deutsch und Englisch, dunkel, mit den Pixel-Symbolen und den eigenen Namen (Spürnase, Lupe, Obstkorb, Einmachglas, Brieftaube).

- `index.html` enthält alle Texte (DE/EN). Der Installer hängt die Sprache an (`#locale=de`); `de*` zeigt Deutsch, alles andere Englisch.
- `diashow.css`: Aussehen. Folien wechseln weich alle 30 Sekunden und bleiben auf der letzten stehen; mit „Bewegung reduzieren“ ohne Bewegung.
- `einbauen.sh ZIEL`: ersetzt beim ISO-Bau `usr/share/ubiquity-slideshow/slides` und kopiert die Bilder aus `programme/pixel-symbole`, `programme/finder-symbol` und `iso/`. Fehlt ein Bild, bricht der Bau ab.

Ansehen ohne ISO: `sh iso/diashow/einbauen.sh /tmp/diashow`, dann `/tmp/diashow/slides/index.html#locale=de` im Browser öffnen (Fenstergröße 752 × 442 wie im Installer).

**English:** boskoop's own installer slideshow (8 slides, German and English) replacing Linux Mint's. `einbauen.sh` installs it into the ISO during the build.
