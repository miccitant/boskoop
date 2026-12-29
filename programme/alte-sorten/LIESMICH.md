# Bildschirmschoner „Alte Sorten“

Alte Linux-Fenster von etwa 1996, **eines nach dem anderen, Pixel für Pixel auf Schwarz**. Alle selbst gezeichnet (keine Grafik aus Windows oder Mac OS). Der Name: Boskoop ist selbst eine alte Apfelsorte.

Im Dezember 2026 von Grund auf neu geschrieben, nach vier Regeln von Michael:

- **Quadratische, exakte Pixel.** Jedes alte Pixel ist ein Quadrat aus genau N × N echten Pixeln (1280×800: 4, Retina 2560×1600: 8). Nichts wird gedreht, gekippt oder geglättet. Rechnet die Anzeige um („Mehr Platz“, z. B. 2880 auf 2560), wird N so gewählt, dass auch am Bildschirm ganze Pixel herauskommen (9 → 8). Es gibt nur Schwarz und eine Pastellfarbe je Fenster; Grautöne sind Raster.
- **Kein Hintergrund.** Hinter dem Fenster ist Schwarz.
- **Ruhige Bewegung.** Das Fenster wandert je Schritt genau ein echtes Pixel, im Takt des Bildschirms (Present-Erweiterung): 30 Schritte/s, bei hoher Auflösung 60. Am Rand kehrt es um. Mauszeiger und gezogene Dinge gleiten in echten Pixeln und kommen genau im Raster zu stehen.
- **Exakte Mauszeiger.** Pfeil, Hand, Textstrich, Stift und Eimer sind Feld für Feld gezeichnet; die Spitze trifft genau das Feld, das angeklickt wird. Striche beim Malen und das Hervorheben im Menü folgen der Spitze.

## Die Fenster

Sortenbuch, xterm, xclock (echte Zeit), xeyes (schauen dem Zeiger nach), bitmap, Minen, Malen, Patience, Rechner (rechnet richtig), Dateien, Frage, Steine, Einstellungen, Menü, Musik, Leben. Jedes kommt an die Reihe, bevor sich eines wiederholt; was darin geschieht, ist jedes Mal anders gemischt. Deutsch oder Englisch je nach Systemsprache.

| Datei | Zweck |
|---|---|
| `boskoop-alte-sorten.c` | Ablauf, Bewegung, X11 |
| `fenster.h` | Mauszeiger und Fenster: je ein Drehbuch und ein Bild |
| `zeichnen.h` | Leinwand mit alten Pixeln, Linien, Ellipsen, Raster, Text |
| `schrift.h` | Schriften, erzeugt von `schrift-machen.py` aus misc-fixed (gemeinfrei) |
| `pruefen.c` | Prüfung ohne Bildschirm: quadratische Pixel, gleichmäßige Schritte, Zeiger im Raster, keine Spuren |

Im System: `/usr/libexec/xfce4-screensaver/boskoop-alte-sorten`, Eintrag in `/usr/share/applications/screensavers/`. Auswählen in **Systemeinstellungen › Bildschirmschoner › Motiv**.

## Sparsam

Das vergrößerte Fenster liegt als Pixmap beim X-Server. Ein Schritt ist eine einzige Kopie, nachgemalt werden nur geänderte Felder. Kein OpenGL (das ließ die Grafik des weißen MacBook 2008 abstürzen), kein GTK, kein Python. Im Testrechner (1280×800, Xvfb) gemessen: unter 1 % eines Kerns und unter 4 MB; der Vorgänger brauchte am MacBook Pro 2013 15 bis 20 % und 145 MB.

**Bewegung reduzieren** (Bedienungshilfen): stilles Bild in der Mitte, alle 36 s ein neues.

`xfce4-screensaver` hält den Schoner an (SIGSTOP), sobald sich der Bildschirm abschaltet, setzt ihn aber nicht fort (4.18.3). Darum passt ein winziger Kindprozess auf (`weckdienst`).

## Ausprobieren

```sh
cc -O2 -o /tmp/as boskoop-alte-sorten.c -lX11 -lXext -lXpresent -lXrandr -lm      # braucht libxpresent-dev
/tmp/as --vollbild [--nur malen] [--standbild] [--takt 30|60] [--keim N] [--zeigen]
/tmp/as --bild aus.ppm --groesse 1280x800 --nur patience --sekunde 12
```

Esc beendet. `--zeigen` schreibt alle 5 s Tempo und Rechenzeit.

**English:** Screen saver “Heirlooms”: hand-drawn Linux windows from around 1996, one at a time on plain black. Every old pixel is an exact square of N × N real pixels; the window moves exactly one real pixel per step, in time with the display; mouse pointers land exactly on the grid. Plain C and Xlib, one server-side copy per step. With Reduce Motion it shows still images. Choose it in System Settings › Screen Saver › Motif.
