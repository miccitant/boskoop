# iPhone-Fotos importieren

Wie „Digitale Bilder“ am Mac: iPhone (oder Kamera) per USB anstecken, und boskoop fragt, ob die neuen Fotos und Videos übernommen werden sollen.

- **Vertrauen:** `boskoop-iphone-fotos` fragt das iPhone über libimobiledevice (`idevicepair`) und führt Schritt für Schritt: „iPhone entsperren“, „Am iPhone ‚Vertrauen‘ tippen“ (mit Code), „Nicht vertraut“ (Kabel neu einstecken). Danach hängt es das iPhone neu ein, weil gvfs es vorher ohne Fotos sieht.
- **Kopieren:** direkt über gvfs (gphoto2, sonst afc), ohne FUSE-Pfad. Fortschrittsbalken mit „noch etwa N Minuten“, **Stopp** behält das schon Kopierte. Ziel `Bilder/iPhone/JJJJ-MM`. Auf dem iPhone wird nichts gelöscht. Schon Importiertes merkt es sich (`~/.local/share/boskoop/fotos-importiert.txt`), also kommt nichts doppelt.
- **HEIC:** Häkchen „HEIC-Fotos als JPEG sichern“ (gemerkt in `~/.config/boskoop/iphone-fotos.json`), mit `heif-convert` (behält die Aufnahmedaten), sonst über gdk-pixbuf. Ohne Häkchen bleibt HEIC; Fotos, Vorschau und die Spürnase zeigen es trotzdem (heif-gdk-pixbuf).
- **Nur zum Laden angesteckt:** Ist nichts Neues da und kam der Start vom Anstecken (thunar-volman), geht das Fenster still wieder zu.
- Danach öffnet sich **Fotos** (Shotwell), das den Bilder-Ordner selbst einliest.
- Startet von selbst über thunar-volman (`/autophoto/command`; libgphoto2 erkennt jedes iPhone ab dem 5er als Kamera). Neue Konten: Willkommen-App, Punkt „iPhone-Fotos importieren“. Bestehende Konten: `boskoop-nachruesten` Schritt `30-iphone-fotos.sh` (nur wenn noch nichts Eigenes eingetragen ist).
- Von Hand: Lupe → „Fotos vom iPhone importieren“ (auch „Digitale Bilder“, „Image Capture“), Systemeinstellungen → Teilen.
- Ohne Kabel: **Mit dem iPhone teilen** (`programme/brieftaube`), QR-Code ohne App.
- Tests ohne iPhone: `boskoop-iphone-fotos --test ORDNER` zählt, was in einem DCIM-Ordner neu wäre; `--test-import ORDNER ZIEL` importiert (mit `JPEG=1` auch die Umwandlung).
