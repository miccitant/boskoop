# Bildschirmschoner „Alte Sorten“

Alte Linux-Fenster von etwa 1996, **eines nach dem anderen, Pixel für Pixel auf Schwarz**, jedes in den Farben einer alten Apfelsorte. Alle selbst gezeichnet (keine Grafik aus Windows oder Mac OS). Boskoop ist selbst eine alte Sorte.

## Gestaltung

- **Quadratische, exakte Pixel.** Jedes alte Pixel ist ein Quadrat aus genau N × N echten Pixeln. Nichts wird gedreht, gekippt oder geglättet; Zwischentöne sind Raster. Rechnet die Anzeige um („Mehr Platz“, z. B. 2880 auf 2560), wird N so gewählt, dass auch am Bildschirm ganze Pixel herauskommen (9 → 8).
- **Kein Hintergrund.** Hinter dem Fenster ist Schwarz.
- **Zwei Einstellungen wie im Film.** Zuerst eine **Nahaufnahme** (jedes Pixel dreimal so groß, bildfüllend, eine ruhige Fahrt), dann die **Totale**: das ganze Fenster gleitet herein, wird sanft langsamer und steht.
- **Glühender Übergang.** Bilder bauen sich im Raster auf und ab; die Kante der Front leuchtet kurz in der Akzentfarbe der Sorte.
- **16 Sorten, 16 Farbwelten.** Jedes Fenster trägt zwölf feste Töne seiner Sorte. Darunter steht ein Etikett wie im Obstgarten: Apfel, Name, Herkunft, Jahr, vier Farbfelder. Die **Obsttafel** zeigt alle 16 Sorten auf einmal.
- **Echte Schriften der Zeit.** Helvetica, Times und New Century Schoolbook als Bitmaps von 1989, dazu die xterm-Schrift, alle aus X11.
- **Exakte Mauszeiger.** Pfeil, Hand, Textstrich, Stift und Eimer sind Feld für Feld gezeichnet; die Spitze trifft genau das Feld, das angeklickt wird.
- **Nachts gedimmt.** Von 22 bis 6 Uhr sind alle Farben um ein Fünftel dunkler.

## Die Fenster

Sortenbuch, xterm, xclock (echte Zeit), xeyes (schauen dem Zeiger nach), bitmap, Minen, Malen, Patience, Rechner (rechnet richtig), Dateien, Frage, Steine, Einstellungen, Menü, Musik, Leben, Obsttafel. Jedes kommt an die Reihe, bevor sich eines wiederholt; was darin geschieht, ist jedes Mal anders gemischt. Deutsch oder Englisch je nach Systemsprache. Und wer länger zusieht, findet vielleicht noch etwas.

| Datei | Zweck |
|---|---|
| `boskoop-alte-sorten.c` | Ablauf, Kamera, Übergänge, X11 |
| `farben.h` | die Sorten (Name, Herkunft, Jahr, Geschmack) und ihre Töne |
| `fenster.h` | Mauszeiger, Äpfel, Etikett und Fenster: je ein Drehbuch und ein Bild |
| `zeichnen.h` | Leinwand mit alten Pixeln, Linien, Ellipsen, Raster, Text |
| `schrift.h` | Schriften, erzeugt von `schrift-machen.py`; Lizenz: `SCHRIFT-LIZENZ.txt` |
| `pruefen.c` | Prüfung ohne Bildschirm: quadratische Pixel, Kameraschritte, Zeiger im Raster, keine Spuren, nichts verschlafen |

Im System: `/usr/libexec/xfce4-screensaver/boskoop-alte-sorten`, Eintrag in `/usr/share/applications/screensavers/`. Auswählen in **Systemeinstellungen › Bildschirmschoner › Motiv**.

## Sparsam

Das vergrößerte Bild liegt als Pixmap beim X-Server. Ein Kameraschritt ist eine einzige Kopie im Takt des Bildschirms (Present-Erweiterung), nachgemalt werden nur geänderte Felder. Steht die Kamera, werden nur diese Felder kopiert; geschieht nichts, schläft das Programm. Kein OpenGL (das ließ die Grafik des weißen MacBook 2008 abstürzen), kein GTK, kein Python. Aufwendige Äpfel werden einmal gerechnet und aufgehoben; ein Zeiger, der nur über das Bild gleitet, löst kein Neumalen aus. Am MacBook Pro 13" Ende 2013 (2880×1800 auf 2560×1600) gemessen: 60 Schritte/s, gut 4 MB, 1 bis 9 % eines Kerns vor der letzten Verbesserung (Patience braucht seither im Testrechner 60 % weniger); in der Ruhephase etwa 6 Bilder/s.

**Bewegung reduzieren** (Bedienungshilfen): stilles Bild in der Mitte, alle 36 s ein neues.

`xfce4-screensaver` hält den Schoner an (SIGSTOP), sobald sich der Bildschirm abschaltet, setzt ihn aber nicht fort (4.18.3). Darum passt ein winziger Kindprozess auf (`weckdienst`).

## Ausprobieren

```sh
cc -O2 -o /tmp/as boskoop-alte-sorten.c -lX11 -lXext -lXpresent -lXrandr -lm      # braucht libxpresent-dev
/tmp/as --vollbild [--nur malen] [--nah|--totale] [--nacht] [--standbild] [--keim N] [--zeigen]
/tmp/as --bild aus.ppm --groesse 1280x800 --nur patience --totale --sekunde 12
cc -O2 -o /tmp/pruefen pruefen.c -lX11 -lXext -lXpresent -lXrandr -lm && /tmp/pruefen
```

Esc beendet. `--zeigen` schreibt alle 5 s Tempo und Rechenzeit.

**English:** Screen saver “Heirlooms”: hand-drawn Linux windows from around 1996, one at a time on plain black, each in the colours of an old apple variety. Every window appears twice, like in a film: first a full-screen close-up, then the whole window gliding to rest above a small orchard label. Every old pixel is an exact square of real pixels, the camera moves in whole pixels in time with the display, and the type is the original X11 bitmap type of 1989. Plain C and Xlib, one server-side copy per step, and it sleeps whenever nothing changes. With Reduce Motion it shows still images. Choose it in System Settings › Screen Saver › Motif.
