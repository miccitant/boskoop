# Bildschirmschoner „Alte Sorten“

Eine **endlose, ruhige Kamerafahrt durch einen Raum voller alter Linux-Fenster** von etwa 1996, alle selbst gezeichnet (keine Grafik aus Windows oder Mac OS). Einfarbig; die Pastellfarbe wandert langsam durch den Farbkreis, bei **gleichbleibender Helligkeit** (OKLCH). Nichts blinkt. Hell oder dunkel je nach Erscheinungsbild.

Der Name: Boskoop ist selbst eine alte Apfelsorte.

## Nichts wiederholt sich

- **Der Raum** wird laufend neu erfunden: welche der 38 Fenster wo stehen, wie tief, wohin die Kamera fliegt, wie nah sie herangeht. Jedes Fenster kommt an die Reihe, bevor eines zum zweiten Mal in der Mitte steht.
- **Jedes Fenster** hat einen Endlos-Erzähler (Generator) mit echtem Zufall: andere Befehle im xterm, andere Minenfelder, anders gemischte Karten, andere Bilder im Malprogramm, eine Melodie im Klavier, die sich selbst erfindet.
- Neben den bekannten (xterm, mc, Kernel-Menü, xclock, xeyes, Minen, Patience, Steine, Schlange, Malen ...) gibt es 14 Schaustücke: Sortenbuch, Regler, Kalender (echter Monat), Schiebepuzzle, Netz, Leben, Menü, Tracker, Drahtgitter, Dateien, Fraktal, Wellen, Klavier, Notiz.
- **Das Schmankerl** (Apfel aus Fenstern, Schnee je nach Jahreszeit): seit Dezember 2026 aus, der Schoner soll schlicht sein. Nur noch mit `--schmankerl`, siehe `Welt.schmankerl`.

| Datei | Zweck |
|---|---|
| `machen.py` | zeichnet `alte-sorten.png` (das Blatt mit allen Fenstern, nur Deckkraft), `alte-sorten-teile.png` (Schriften, Kartenzeichen) und `alte-sorten.json` (wo was liegt). Braucht nur zum Zeichnen `python3-pil` und `xfonts-base` (Schrift „fixed“, gemeinfrei). |
| `boskoop-alte-sorten` | der Schoner (Python, GTK 3, cairo, OpenGL) |
| `boskoop-alte-sorten.desktop` | Eintrag für xfce4-screensaver |

Im System: `/usr/libexec/xfce4-screensaver/boskoop-alte-sorten`, Daten in `/usr/share/boskoop/alte-sorten`, Eintrag in `/usr/share/applications/screensavers/`. Auswählen in **Systemeinstellungen › Bildschirmschoner › Motiv**.

## Warum er früher stehen blieb

`xfce4-screensaver` hält den Schoner an (SIGSTOP), sobald sich der Bildschirm abschaltet, setzt ihn beim Einschalten aber nicht fort: `deepsleep_idle()` in `gs-manager.c` löscht nur sein Merkzeichen, ein SIGCONT fehlt (nachgestellt mit 4.18.3). Übrig blieb das letzte Bild. Ein angehaltener Prozess kann sich nicht selbst wecken, darum passt ein winziger Kindprozess auf (`weckdienst`): Schoner angehalten, Bildschirm aber an, dann weiter. Bei ausgeschaltetem Bildschirm bleibt er angehalten und braucht keinen Strom.

Außerdem: Eine Panne in einem Fenster lässt nur dieses Fenster neu beginnen, eine Panne im Takt beendet den Takt nicht mehr, und nach einer Pause geht es genau dort weiter, wo es aufhörte. Von sich aus schaltet der Schoner nie auf Standbilder um.

## Flüssig und sparsam

- Alle Fenster liegen auf **einem Blatt** (3 MB) in der Grafikkarte. Immer nur ein Fenster im Bild: es baut sich Pixel für Pixel in Fahrtrichtung ab, kurz ist der leere Raum zu sehen, dann baut sich das nächste auf (wie in der Vorlage). Je Bild zwei Rechtecke mit echter Perspektive, hartem Schatten und Dunst in der Tiefe. Der Prozessor malt nur nach, was zu sehen ist und sich ändert, und lädt nur diese Rechtecke hoch.
- **Harte Pixel wie damals:** Gross gezeigt wird jedes Grafik-Pixel als Block gezeichnet (nichts geglättet), auch Fensterrand, Ecken und Schatten folgen dem Pixelraster. Klein und weit weg wird gemittelt, damit nichts flimmert.
- **Kamera ohne Knick:** Bahnen fünften Grades, Ort und Tempo gehen stetig ineinander über.
- **Tempo:** misst sich selbst. 60 Bilder/s, wo das gleichmäßig geht, sonst 30, auf sehr schwacher Grafik 30 ohne Rundung. Wer die 60 nicht schafft, beginnt 30 Tage lang gleich mit 30 (`~/.cache/boskoop/alte-sorten-tempo`). Am MacBook Pro 13" Ende 2013 gemessen: 30 Bilder/s, 0 % verspätet, 15 bis 20 % eines Kerns, kurz 35 % beim Apfel, 145 MB. OpenGL 3.2 oder 2.1 (weißes MacBook 2008), libGL über ctypes, kein Zusatzpaket.
- **Intel-Grafik der 4. Generation** (GMA X3100/X4500, z. B. weißes MacBook 2008): hängt sich auf („GPU HANG“ im Kernel, Schoner bleibt schwarz), wenn mehrere Zeichenschritte dicht aufeinander folgen. Darum wird dort jeder Schritt einzeln abgeschickt (`glFlush`) und gleich die schlichte Stufe genommen. Am MacBook4,1 (965GM) gemessen: kein Hänger, etwa 15 Bilder/s im Fenster. Zum Vergleichen: `BOSKOOP_ALTE_SORTEN_WARTEN=finish` bzw. `=aus`.
- **Ohne OpenGL** (`--ohne-gl`): Standbilder, je Bild einmal mit cairo gemalt, alle 36 s ein neues.

## Bewegung reduzieren

Ist in den Bedienungshilfen „Bewegung reduzieren“ an (`gtk-enable-animations` aus), gibt es keine Fahrt: ruhige Standbilder, alle 36 s ein neues mit langsamer Überblendung.

## Ausprobieren

```sh
programme/alte-sorten/boskoop-alte-sorten --fenster [--vollbild] [--standbild|--bewegt] [--hell|--dunkel] [--ohne-gl] [--bilder 30|60] [--keim N] [--schmankerl] [--zeigen]
programme/alte-sorten/boskoop-alte-sorten --bild aus.png --groesse 1280x800 --keim 3 --farbton 200
```

Esc beendet. `--keim` macht Lage und Ablauf wiederholbar (zum Suchen von Fehlern), `--zeigen` schreibt alle 5 s das Tempo.

**English:** Screensaver “Heirlooms”: an endless, calm camera flight through a space full of hand-drawn Linux windows from around 1996. Nothing repeats: placement, camera path and what happens inside each of the 38 windows are invented as it runs, with a small surprise every few minutes. One texture, about ten perspective quads per frame, old pixels rounded into fine lines by the shader; it measures itself and runs at 60 fps where that is even, otherwise 30. It used to freeze because xfce4-screensaver sends SIGSTOP when the display powers off and never SIGCONT when it comes back; a tiny helper process now wakes it. With Reduce Motion, or without OpenGL, it shows calm still images. Choose it in System Settings › Screen Saver › Motif.
