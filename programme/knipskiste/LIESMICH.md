# Knipskiste (Snap Box)

boskoops eigenes Programm für Fotos und Videos mit der Kamera, wie Photo Booth am Mac. In der Lupe auch unter
„Photo Booth“, „Webcam“ und „Selfie“ zu finden. Befehl und Symbolname: `boskoop-fotobox`.

## Was sie kann

- **Live-Bild** gespiegelt wie ein Spiegel, darunter die letzten Aufnahmen (neueste vorne).
- **Ein Foto**, **Fotostreifen** (vier Fotos im Abstand von knapp einer Sekunde, untereinander mit cremefarbenem Rand
  wie aus dem Automaten) und **Video** mit Ton (H.264/MP4, ohne x264 VP8/WebM).
- **Countdown** 3-2-1 und **Bildschirmblitz** (das Fenster wird kurz weiß und leuchtet das Gesicht aus). Beides im
  Menü Kamera abschaltbar.
- **27 Effekte** auf drei Seiten (Farben, Verzerren, Spielerei), alle neun einer Seite live nebeneinander wie am Mac,
  der Effekt wechselt im laufenden Bild ohne Ruckeln. Nichts blinkt: Effekte mit Lichtblitzen sind absichtlich nicht dabei.
- Aufnahmen liegen als ganz normale Dateien in **Bilder › Knipskiste**: Klick zeigt ein Foto groß, Doppelklick
  öffnet es (Schaukasten bzw. Videoprogramm), Rechtsklick: Öffnen, In Spürnase zeigen, In den Papierkorb.
- **Keine Kamera?** Die Seite sagt warum und hilft: iSight 2006-2008 braucht Firmware (**iSight einschalten**),
  FaceTime HD 2013-2017 braucht den Treiber (**Kamera einrichten**). Eine Kamera, die später dazukommt, startet von selbst.
- Tasten: ⌘T oder Leertaste nimmt auf, ⌘1/2/3 Foto/Streifen/Video, ⌘E Effekte, ← → Effektseiten, Esc zurück,
  ⌘⌫ in den Papierkorb.
- „Bewegung reduzieren“ (Bedienungshilfen): keine Überblendungen. Der Blitz bleibt ein einzelner (höchstens einer pro
  Sekunde), lässt sich im Menü Kamera ausschalten.

## Sparsam

Alles läuft über GStreamer auf dem Prozessor, ohne OpenGL (die Grafik der Macs von 2008 kann das nicht gut). Das Bild
wird auf höchstens 1280 Pixel Breite gebracht, die Effekt-Übersicht rechnet neun Felder zu je 212 × 160 Pixel (zusammen
kaum mehr als ein normales Bild). Gemessen im Container (Xeon 2,1 GHz, ein Kern, 640 × 480, 30 Bilder/s): Live-Bild
ohne Effekt 9 %, mit Verzerrung 18 %, Effekt-Übersicht 18 bis 23 %.

## Aufbau

| Datei | Zweck |
|---|---|
| `boskoop-fotobox` | Starter |
| `knipskiste/app.py` | Fenster, Leiste, Menüs, Countdown, Blitz, Streifen mit den Aufnahmen |
| `knipskiste/kamera.py` | Kameras finden (GStreamer DeviceMonitor), Ketten: live, Effekt-Übersicht, Video |
| `knipskiste/effekte.py` | die 27 Effekte (GStreamer-Elemente) |
| `knipskiste/ablage.py` | Ordner, Dateinamen, Miniaturen, Fotostreifen, Papierkorb, Einstellungen |
| `pruefen.py` | Test ohne Kamera (Testbild): Effekte, Foto, Streifen, Video |

Einstellungen: `~/.config/boskoop/knipskiste.json`. Vorschaubilder der Videos: `~/.cache/boskoop/knipskiste`.

Braucht: `gstreamer1.0-plugins-good`, `gstreamer1.0-gtk3`, `gir1.2-gst-plugins-base-1.0` (Abhängigkeiten im Paket),
für die meisten Effekte `gstreamer1.0-plugins-bad`, für Ton `gstreamer1.0-pulseaudio` (empfohlen). Fehlt etwas,
sind nur die betroffenen Effekte grau.

Ausprobieren ohne Paket und ohne Kamera: `KNIPSKISTE_TESTBILD=bild.png programme/knipskiste/boskoop-fotobox`
(PNG; mit `KNIPSKISTE_TESTBILD=1` ein bewegtes Testbild).
