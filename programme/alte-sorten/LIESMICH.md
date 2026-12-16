# Bildschirmschoner „Alte Sorten“

Eine ruhige, leicht schräge Kamerafahrt über einen stark vergrößerten, **selbst gezeichneten Linux-Schreibtisch von etwa 1996**: xterm mit Anmeldung und „Hello, world!“, eine Uhr mit der echten Uhrzeit, Augen, Auslastung, das Kernel-Menü im Textmodus, ein Zweispalten-Dateimanager, ein Editor, ein Taschenrechner, Startmeldungen, eine Rückfrage im dicken Rahmen, eine alte Leiste und der boskoop-Apfel im Bitmap-Editor. Einfarbig; die Pastellfarbe wandert langsam durch den Farbkreis, bei **gleichbleibender Helligkeit** (OKLCH), also ohne Flackern. Nichts blinkt. Hell oder dunkel je nach Erscheinungsbild.

In den alten Fenstern **lebt es**, wie beim Vorbild am Mac: der Balken im Kernel-Menü wandert die Liste hinunter und wieder hinauf, in mc springt die Auswahl durch die Dateien, im xterm wird getippt, die Augen schauen sich um, xload zeichnet weiter, xcalc rechnet, die Leiste wechselt ab und zu die Arbeitsfläche, Uhr und Leistenuhr zeigen die echte Zeit. Alles in ruhigen Schritten, nichts blinkt.

Die Fahrt ist gemächlich (rund 40–60 Sekunden je Ausschnitt) und gleitet ohne Ruckeln.

Ein **zweiter Schirm mit Klassikern, die jeder kennt**, alle selbst gezeichnet (keine Grafik aus Windows oder Mac OS, angelehnt an freie Programme und allgemein bekannte Arten von Fenstern): Musikspieler mit hüpfendem Spektrum und Lauftext, Minensuche (spielt sich selbst), Patience (wird ausgeteilt, dann fliegen alle Karten auf die Ablagen), Malprogramm (Haus, Sonne, Baum entstehen Strich für Strich), Festplatte aufräumen (Blöcke wandern nach vorn), fallende Steine, Schlange, Kopieren mit Fortschrittsbalken, Plauder-Kanal und Mischpult. Ein Mauszeiger fährt zu den Klicks, die Augen von xeyes folgen ihm.

Der Name: Boskoop ist selbst eine alte Apfelsorte.

| Datei | Zweck |
|---|---|
| `machen.py` | zeichnet `alte-sorten.png` (Grafik, 1020×940, nur Deckkraft), `alte-sorten-teile.png` (alle Zustände der bewegten Teile untereinander) und `alte-sorten.json` (Kamerafahrten, Uhr, Ziffern, Abläufe der bewegten Teile). Braucht nur zum Zeichnen `python3-pil` und `xfonts-base` (Schrift „fixed“, gemeinfrei). |
| `boskoop-alte-sorten` | der Schoner (Python, GTK 3, cairo) |
| `boskoop-alte-sorten.desktop` | Eintrag für xfce4-screensaver |

Im System: `/usr/libexec/xfce4-screensaver/boskoop-alte-sorten`, Daten in `/usr/share/boskoop/alte-sorten`, Eintrag in `/usr/share/applications/screensavers/`. Auswählen in **Systemeinstellungen › Bildschirmschoner › Motiv**.

## Flüssig und sparsam

**Mit OpenGL** (der Normalfall): die kleine Grafik (1 MB) liegt als Textur in der Grafikkarte. Jedes Bild ist ein einziges Rechteck; die Grafikkarte verschiebt, dreht und vergrößert es mit Unter-Pixel-Genauigkeit, im Takt des Bildschirms (über die GTK-Bilduhr jedes zweite Bild, also 30 Bilder/s; am MacBook Pro 2013 gemessen: 33,4 ms Abstand, kein Bild verspätet, mit 60 kam der Fenstermanager mit Compositing nicht gleichmäßig mit). Die großen Pixel bleiben knackig, nur ihre Kanten sind einen Bildschirmpunkt breit geglättet, darum gibt es weder Treppen noch Ruckeln. Python rechnet je Bild etwa 1 ms (am MacBook Pro 2013 rund 15 % eines Kerns). Nur wenn sich ein bewegter Teil ändert (höchstens etwa einmal je Sekunde), wird die Grafik neu hochgeladen. libGL wird über ctypes angesprochen, es braucht kein Zusatzpaket. Läuft mit OpenGL 3.2 und mit altem OpenGL 2.1 (weißes MacBook 2008).

Die erste Fassung schob ein vorgezeichnetes Bild in ganzen Bildpunkten mit 30 Bildern/s, nicht im Takt des Bildschirms: auf dem MacBook Pro mit Retina-Bildschirm waren das 5–6 Bildpunkte je Schritt in ungleichem Rhythmus, das sah nach Hängen aus.

**Ohne OpenGL** (oder mit `--ohne-gl`) zeichnet der Schoner wie die erste Fassung über XRender: je Fahrt einmal vorgezeichnet, dann ganze Bildpunkte verschoben. In den ersten Sekunden misst er, wie lange ein Bild dauert; über 12 ms wechselt er zu Standbildern.

## Bewegung reduzieren

Ist in den Bedienungshilfen „Bewegung reduzieren“ an (`gtk-enable-animations` aus), gibt es keine Fahrt: ruhige Standbilder, alle 36 s mit langsamer Überblendung, dazwischen nur ein Bild je Sekunde für den Farbverlauf. In der Grafik bewegt sich dann nichts außer den Uhrzeigern.

## Ausprobieren

```sh
programme/alte-sorten/boskoop-alte-sorten --fenster [--vollbild] [--standbild|--bewegt] [--hell|--dunkel] [--ohne-gl] [--bilder 30|60] [--fahrt N] [--zeigen]
programme/alte-sorten/boskoop-alte-sorten --bild aus.png --groesse 1280x800 --fahrt 3 --stelle 0.5 --farbton 200
```

Im Fenster: Leertaste = nächste Fahrt, Esc = beenden.

**English:** Screensaver “Heirlooms”: a slow, slightly tilted camera glide across a hand-drawn, heavily magnified Linux desktop from around 1996 (xterm, clock with the real time, eyes, kernel config menu, two-pane file manager, editor, the boskoop apple in a bitmap editor). Monochrome pastel colour slowly cycling at constant lightness, nothing flashes. The little windows come alive (menu highlight walks, typing in the xterm, eyes look around, xload scrolls, xcalc calculates). Rendered with OpenGL as one textured quad per frame, synced to the display at a steady 30 fps with sub-pixel motion, so the slow glide is perfectly smooth at almost no CPU; XRender fallback without OpenGL. With Reduce Motion it shows calm still images. Choose it in System Settings › Screen Saver › Motif.
