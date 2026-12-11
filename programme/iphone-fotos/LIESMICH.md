# iPhone-Fotos importieren

Wie „Digitale Bilder“ am Mac: iPhone (oder Kamera) per USB anstecken, am iPhone „Vertrauen“ tippen, und boskoop fragt, ob die neuen Fotos und Videos übernommen werden sollen.

- `boskoop-iphone-fotos` zählt, was neu ist, und kopiert es nach `Bilder/iPhone/JJJJ-MM`. Auf dem iPhone wird nichts gelöscht. Schon Importiertes merkt es sich (`~/.local/share/boskoop/fotos-importiert.txt`), also kommt nichts doppelt.
- Danach öffnet sich **Fotos** (Shotwell), das den Bilder-Ordner selbst einliest.
- Startet von selbst über thunar-volman (`/autophoto/command`). Neue Konten: Willkommen-App, Punkt „iPhone-Fotos importieren“. Bestehende Konten: `boskoop-nachruesten` Schritt `30-iphone-fotos.sh` (nur wenn noch nichts Eigenes eingetragen ist).
- Von Hand: Spotlight → „Fotos vom iPhone importieren“.
- Test ohne iPhone: `boskoop-iphone-fotos --test ORDNER` zählt, was in einem DCIM-Ordner neu wäre.
