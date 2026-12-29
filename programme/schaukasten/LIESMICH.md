# Schaukasten (Showcase)

boskoops eigene App zum Ansehen und Bearbeiten von PDFs und Bildern, wie Vorschau am Mac. Ersetzt Xreader, Xviewer, PDF Arranger und das Unterschreiben mit Xournal++. Befehl und Symbolname: `boskoop-vorschau`.

## Was sie kann

- **Ansehen:** PDFs und Bilder (auch HEIC, WebP, AVIF), mehrere Bilder in einem Fenster, Miniaturen und Inhaltsverzeichnis in der Seitenleiste, Zoom (⌘+/⌘−, Zwei-Finger-Zoom, ⌘ + Scrollen), Diashow, Drucken.
- **PDF:** Suche (⌘F) mit Trefferliste in der Seitenleiste (Zeile mit fettem Treffer, wie am Mac), Text auswählen und kopieren, Links, Formulare ausfüllen, Seiten drehen, löschen, duplizieren, per Ziehen ordnen, Seiten aus anderen PDFs oder Bildern einfügen (auch per Ziehen zwischen Fenstern), leere Seite, Passwort setzen oder entfernen, Dateigröße reduzieren, Seiten als Bilder exportieren.
- **Markieren (⇧⌘A):** der Markieren-Editor von boskoop (Stift, Formen, Text, Pfeile, Lupe, Verpixeln, Unterschrift). In PDFs bleibt das Markierte Vektor und lässt sich nach dem Öffnen wieder bearbeiten.
- **Unterschriften:** mit dem Trackpad zeichnen oder aus einem Foto; liegen in `~/.config/boskoop/unterschriften.json` (nur für dich lesbar).
- **Bilder:** Rechteck auswählen, zuschneiden (⌘K), drehen, spiegeln, Größe anpassen, Farbe anpassen (Belichtung, Kontrast, Lichter, Tiefen, Sättigung, Farbtemperatur, Sepia, Schärfe) mit Live-Vorschau, Hintergrund entfernen, exportieren als PNG, JPEG, HEIC, WebP, AVIF, TIFF, PDF.
- **Text im Bild:** in Fotos und Bildschirmfotos Text direkt mit der Maus markieren und mit ⌘C kopieren (Doppelklick: Wort, Dreifachklick: Zeile). Der Schaukasten liest das Bild kurz nach dem Öffnen von selbst, im Hintergrund mit niedrigster Priorität, auf einem Kern und nur auf diesem Computer. Gefunden: Knopf unten rechts, er hebt allen Text hervor; ⌘A nimmt ihn dann ganz. Neben dem Text zieht die Maus wie bisher ein Rechteck auf.
- **Text erkennen:** macht gescannte PDFs durchsuchbar (tesseract, Deutsch und Englisch).
- **Informationen (⌘I):** PDF-Eigenschaften, EXIF mit Kamera, Belichtung, Ort.
- ⌘Z/⇧⌘Z für alles, Fragen vor dem Schließen ohne Sichern, Bewegung aus bei „Bewegung reduzieren“.

## Aufbau

| Datei | Zweck |
|---|---|
| `boskoop-vorschau` | Starter (`--markieren DATEI` öffnet gleich das Markieren, für den Rechtsklick im Finder) |
| `schaukasten/app.py` | Programm, Menüleiste, Tastenkürzel |
| `schaukasten/fenster.py` | Fenster mit allen Befehlen |
| `schaukasten/ansicht.py` | Seitenansicht: Zeichnen in Kacheln im Leerlauf, Zwischenspeicher (180 MB), Text- und Rechteckauswahl |
| `schaukasten/seitenleiste.py` | Miniaturen (Ziehen und Ablegen), Inhaltsverzeichnis |
| `schaukasten/modell.py` | Dokument, Seiten, Ebenen, Rückgängig |
| `schaukasten/sichern.py` | PDF sichern (pikepdf: Seiten, Markierungen als Vektor-Overlay, Passwort), Bilder sichern |
| `schaukasten/werkzeuge.py` | Farbe, Größe, Hintergrund, Unterschriften, Texterkennung |
| `schaukasten/bildtext.py` | Text im Bild: wo steht welcher Buchstabe; auch `boskoop-vorschau --text-kopieren BILD` ohne Fenster (Rechtsklick auf das Vorschaubild eines Bildschirmfotos) |
| `schaukasten/diashow.py` | Diashow |

Braucht: `gir1.2-poppler-0.18`, `python3-pikepdf`, `python3-pil`, `tesseract-ocr` mit `-deu` und `-eng` (im Paket als Abhängigkeit), für HEIC `libheif-examples` (heif-enc), für „Dateigröße reduzieren“ `ghostscript`.

Das Paket legt Schaukasten als Standard für PDFs und Bilder fest (`/etc/xdg/mimeapps.list`), aber nur wo noch Xreader, Xviewer, Pix, Eye of GNOME, Atril oder Evince eingetragen war. Was jemand selbst gewählt hat, bleibt. Für bestehende Konten macht das der Nachrüsten-Schritt `41-schaukasten.sh`.

Ausprobieren ohne Paket: `programme/schaukasten/boskoop-vorschau datei.pdf` (sucht `boskoop-markieren` im Repo daneben).
