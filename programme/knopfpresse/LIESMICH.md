# Knopfpresse (Button Press)

Eigene Pixel-Icons machen und gleich benutzen: für ein Programm, einen Ordner, den Papierkorb oder das ganze System.
Befehl und Symbolname: `boskoop-knopfpresse`. In der Lupe auch unter „Icon Composer“ und „Icons ändern“, dazu ein Knopf
in den Systemeinstellungen unter Erscheinungsbild › Symbole.

Die Formensprache stammt vom Pixel-Apfel von **Heidi Trimmel**. Der echte Button ist vermessen, „Heidis Hand“ zeichnet
die Kanten so rund, schief und zittrig wie dort.

## Was sie kann

- **Fünf Schritte:** Motiv, Farben, Material, Feinschliff, Fertig. Jedes Maß steht am Icon und lässt sich ziehen oder als
  Zahl eintippen. „Genaue Regler“ zeigt alles auf einmal, samt kleinen Programmen, die Icons zeichnen.
- **Eine App als Vorlage:** App anklicken, einen von mehreren Entwürfen mit Heidis Hand nehmen, nachbessern und mit einem
  Klick genau dieser App geben. Mit einer Bilddatei geht es genauso („Aus einem Bild“).
- **Im System benutzen:** Programm oder Ordner anklicken, das Dock zeigt sofort das neue Icon. Jedes Icon hat ein
  „Zurück zum Original“.
- **Ganzer Satz:** alle Icons von boskoop im Stil des offenen Icons, der Kalender mit allen 31 Blättern.
- **Als Datei:** SVG, PNG, ICO, ICNS, bewegtes PNG, Symbolthema, oder das Rezept zum Weiterarbeiten.
- Läuft ohne Internet. Alles bleibt im eigenen Konto, andere Konten merken davon nichts.

## Geprüft vor dem Bauen

| | Warum es nicht reicht |
|---|---|
| Menü bearbeiten (MenuLibre) | tauscht Icons nur einzeln, nur mit fertiger Bilddatei, und legt eingefrorene Kopien der Programmeinträge an |
| Spürnase (Thunar) | kennt Embleme, aber kein eigenes Icon für einen Ordner |
| Erscheinungsbild | wechselt nur zwischen ganzen Symbolsätzen |
| Dock (Plank) | nimmt immer das Icon aus dem Programmeintrag |
| „Bild in Module verwandeln“ (Genaue Regler) | mittelt nur jedes Feld, kennt keine Kachel und keine Apps |

## So kommen die Icons ins System

Die boskoop-Symbolthemen (WhiteSur und Feinschliff) führen ganz am Ende die Ordnergruppe `boskoop-eigene`
(`programme/pixel-symbole/einrichten.sh`, `programme/feinschliff-symbole/thema-bauen.sh`). GTK legt gleichnamige Themen
aus Konto und System übereinander und nimmt bei gleich guten Treffern den zuletzt gelesenen Ordner. Darum genügt im Konto:

    ~/.local/share/boskoop/knopfpresse/eingesetzt/<Pixel>/<Symbolname>.png      die Bilder, einmal
    ~/.local/share/icons/<Thema>/boskoop-eigene -> …/knopfpresse/eingesetzt     ein Verweis je Thema

- Die Bilder zeichnet WebKit, nicht librsvg: Knete, Linoldruck und Kreuzstich sehen dort anders aus.
- **Sofort sichtbar:** laufende Programme lesen Icons erst neu, wenn das Thema wechselt. `auffrischen()` schaltet darum
  kurz auf ein Hilfsthema, das nur aus `Inherits=<dein Thema>` besteht und deshalb genau gleich aussieht.
- **Kalender:** beim ganzen Satz liegen 31 Blätter bereit, `boskoop-kalender-heute --konto` legt nachts das neue hin.
- **AppImages** nennen oft eine Bilddatei statt eines Symbolnamens. Nur in Einträgen im eigenen Konto wird die Zeile
  `Icon=` getauscht und beim Zurücksetzen wiederhergestellt. Programme im System mit fester Bilddatei sind grau.
- Ohne Fenster alles zurücksetzen: `boskoop-knopfpresse --zuruecksetzen`

## So wird aus einem App-Icon ein Entwurf

`web/vorlage.js`, ohne Netz und ohne KI, in rund einer Viertelsekunde:

1. **Kachel erkennen:** Ist der Rand des Icons ruhig einfarbig (auch mit Verlauf), wird er zur Kachel, der Rest zur Figur.
   Ein Rahmen um eine zweite Scheibe zählt nicht (KeePassXC), Zierrat um eine klare Figur fällt weg (Signal).
2. **Farben:** ähnliche zusammenlegen, Weiß wird Leinwand, Schwarz wird Tinte. Ohne Kachel sucht das Programm einen Grund,
   vor dem alle Farben stehen.
3. **Raster:** Größe und Lage der Kästchen werden durchprobiert, das beste Ergebnis gewinnt. Schmale Lücken und Zipfel
   zählen doppelt, dünne Striche werden auf Kästchenbreite gebracht, was nur über Eck hängt, wird verbunden.

Vorlage ist immer das Icon, das die App selbst mitbringt, nicht das aus dem Symbolthema. An 25 bekannten Icons
ausprobiert: Klare Zeichen gelingen meist sofort, Icons mit vielen Einzelheiten (GIMP, HandBrake) nur als Anfang zum
Weiterzeichnen. Ein weiterer Stil hängt sich an `Vorlage.ARTEN` an (Kommentar dort).

## Aufbau

- `web/`: die Oberfläche in einfachem JavaScript, ohne fremde Bibliotheken. `kern.js` macht aus einem Rezept ein SVG,
  `bauplan.js` und `schritte.js` sind die Bedienung, `heimat.js` die Brücke zum Programm, `einsetzen.js` die Auswahl,
  `vorbild.js` die Fenster für „Eine App als Vorlage“.
  Dieselben Dateien laufen auch im Browser, dann ohne Brücke.
- `knopfpresse/app.py`: Fenster (GTK 3, WebKit2 4.1). Geladen wird nur `web/`, Netz und Dateien sind gesperrt.
- `knopfpresse/einsetzen.py`: alles, was Dateien im Konto ändert, ohne GTK.
- `quelle/daten.py` schreibt `web/daten.js` aus dem boskoop-Satz. **Nach jeder Änderung am Satz oder an `namen.txt` laufen
  lassen.**
- `quelle/englisch.txt` und `englisch.mjs`: die englischen Texte. Heraus kommt `web/en.json` mit genauen Stellen je Datei.
  **Nach jeder Änderung in `web/` laufen lassen** (braucht Node und `acorn`), sonst bleibt die geänderte Datei auf
  Englisch deutsch.

## Prüfen

    /usr/bin/python3 programme/knopfpresse/pruefen.py

Etwa eine Minute, drei Teile nebeneinander: Einsetzen (GTK in allen Themen, Größen und Maßstäben), das echte Fenster mit
ganzem Satz und Neustart, und die englische Fassung (kein deutscher Text übrig).
Fehlersuche: `KNOPFPRESSE_LUPE=1 boskoop-knopfpresse` schreibt Meldungen der Seite ins Terminal.
