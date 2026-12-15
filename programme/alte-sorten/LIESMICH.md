# Bildschirmschoner „Alte Sorten“

Eine ruhige, leicht schräge Kamerafahrt über einen stark vergrößerten, **selbst gezeichneten Linux-Schreibtisch von etwa 1996**: xterm mit Anmeldung und „Hello, world!“, eine Uhr mit der echten Uhrzeit, Augen, Auslastung, das Kernel-Menü im Textmodus, ein Zweispalten-Dateimanager, ein Editor, ein Taschenrechner, Startmeldungen, eine Rückfrage im dicken Rahmen, eine alte Leiste und der boskoop-Apfel im Bitmap-Editor. Einfarbig; die Pastellfarbe wandert langsam durch den Farbkreis, bei **gleichbleibender Helligkeit** (OKLCH), also ohne Flackern. Nichts blinkt. Hell oder dunkel je nach Erscheinungsbild.

Der Name: Boskoop ist selbst eine alte Apfelsorte.

| Datei | Zweck |
|---|---|
| `machen.py` | zeichnet `alte-sorten.png` (Grafik, 1020×940, nur Deckkraft) und `alte-sorten.json` (Kamerafahrten, Uhr, Ziffern). Braucht nur zum Zeichnen `python3-pil` und `xfonts-base` (Schrift „fixed“, gemeinfrei). |
| `boskoop-alte-sorten` | der Schoner (Python, GTK 3, cairo) |
| `boskoop-alte-sorten.desktop` | Eintrag für xfce4-screensaver |

Im System: `/usr/libexec/xfce4-screensaver/boskoop-alte-sorten`, Daten in `/usr/share/boskoop/alte-sorten`, Eintrag in `/usr/share/applications/screensavers/`. Auswählen in **Systemeinstellungen › Bildschirmschoner › Motiv**.

## Sparsam

Je Kamerafahrt wird der Ausschnitt **einmal** vergrößert und gedreht in ein Bild im X-Server gelegt (in der kurzen Pause zwischen zwei Fahrten, wenn nur Farbe zu sehen ist). Danach ist jedes Bild nur „Farbe durch diese Maske, um ganze Bildpunkte verschoben“, das schafft jede Grafikkarte nebenbei. Gemessen in Xvfb (reine Software, 1280×800, 30 Bilder/s): X-Server etwa 5 % eines Kerns, Schoner etwa 2 %. In den ersten Sekunden misst der Schoner selbst, wie lange ein Bild dauert; über 12 ms wechselt er zu Standbildern.

## Bewegung reduzieren

Ist in den Bedienungshilfen „Bewegung reduzieren“ an (`gtk-enable-animations` aus), gibt es keine Fahrt: ruhige Standbilder, alle 36 s mit langsamer Überblendung, dazwischen nur ein Bild je Sekunde für den Farbverlauf.

## Ausprobieren

```sh
programme/alte-sorten/boskoop-alte-sorten --fenster [--vollbild] [--standbild|--bewegt] [--hell|--dunkel] [--zeigen]
programme/alte-sorten/boskoop-alte-sorten --bild aus.png --groesse 1280x800 --fahrt 3 --stelle 0.5 --farbton 200
```

Im Fenster: Leertaste = nächste Fahrt, Esc = beenden.

**English:** Screensaver “Heirlooms”: a slow, slightly tilted camera glide across a hand-drawn, heavily magnified Linux desktop from around 1996 (xterm, clock with the real time, eyes, kernel config menu, two-pane file manager, editor, the boskoop apple in a bitmap editor). Monochrome pastel colour slowly cycling at constant lightness, nothing flashes. Each glide is pre-rendered once, so every frame is just a whole-pixel shift (about 5 % of one core in pure software rendering). With Reduce Motion it shows calm still images. Choose it in System Settings › Screen Saver › Motif.
