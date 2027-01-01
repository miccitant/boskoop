# Knopfpresse (Button Press)

Eigene Pixel-Icons machen und gleich benutzen: für ein Programm, einen Ordner, den Papierkorb oder das ganze System.
Befehl und Symbolname: `boskoop-knopfpresse`. In der Lupe auch unter „Icon Composer“ und „Icons ändern“, dazu ein Knopf
in den Systemeinstellungen unter Erscheinungsbild › Symbole.

Die Formensprache stammt vom Pixel-Apfel von **Heidi Trimmel**. Der echte Button ist vermessen, „Heidis Hand“ zeichnet
die Kanten so rund, schief und zittrig wie dort.

## Was sie kann

- **Fünf Schritte:** Motiv, Farben, Material, Feinschliff, Fertig. Jedes Maß steht am Icon und lässt sich ziehen oder als
  Zahl eintippen. „Genaue Regler“ zeigt alles auf einmal, samt kleinen Programmen, die Icons zeichnen.
- **Zwölf Materialien**, darunter „Einlegearbeit“, die Sprache des Satzes „Feinschliff“: polierte Stücke, überall dieselbe
  Fuge, ein rohes Pixel. Fuge, Schliff und der Platz des Pixels lassen sich ziehen.
- **Eine App als Vorlage:** App anklicken, einen von mehreren Entwürfen (mit Heidis Hand oder im Feinschliff) nehmen, nachbessern und mit einem
  Klick genau dieser App geben. Mit einer Bilddatei geht es genauso („Aus einem Bild“).
- **Alle Apps umwandeln:** jede App mit Original und Entwurf nebeneinander, mit Heidis Hand oder im Feinschliff. Haken weg
  heißt weglassen, ein Klick aufs Icon zeigt andere Entwürfe oder führt in den Bauplan. Ein Knopf setzt alles ein, „Alle
  wieder zurück“ holt die Originale.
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
| „Ganzer Satz“ (Knopfpresse) | ändert nur die Icons, die boskoop selbst zeichnet, keine fremden Apps |
| „Bild in Module verwandeln“ (Genaue Regler) | mittelt nur jedes Feld, kennt keine Kachel und keine Apps |

## So kommen die Icons ins System

Die boskoop-Symbolthemen (WhiteSur und Feinschliff) führen ganz am Ende die Ordnergruppe `boskoop-eigene`
(`programme/pixel-symbole/einrichten.sh`, `programme/feinschliff-symbole/thema-bauen.sh`). GTK legt gleichnamige Themen
aus Konto und System übereinander und nimmt bei gleich guten Treffern den zuletzt gelesenen Ordner. Darum genügt im Konto:

    ~/.local/share/boskoop/knopfpresse/eingesetzt/<Pixel>/<Symbolname>.png      die Bilder, einmal
    ~/.local/share/icons/<Thema>/boskoop-eigene -> …/knopfpresse/eingesetzt     ein Verweis je Thema

- Die Bilder zeichnet WebKit, nicht librsvg: Knete, Linoldruck und Kreuzstich sehen dort anders aus.
- **Sofort sichtbar:** laufende Programme lesen Icons erst neu, wenn das Thema wechselt. `auffrischen()` schaltet darum
  kurz auf ein Hilfsthema, das nur aus `Inherits=<dein Thema>` besteht und deshalb genau gleich aussieht. Es bleibt drei
  Sekunden: Wer gerade beschäftigt ist, bekommt den Wechsel sonst nicht mit und behält seine alten Icons.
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
Weiterzeichnen.

Die Entwürfe **im Feinschliff** (`Vorlage.FEIN`) nehmen dieselbe Kachel und Figur, aber ein feines Raster (36 bis 44 statt
10 bis 14 Kästchen) und bis zu drei Farben. Zu dünne Teile werden gleichmäßig kräftiger, ohne dass getrennte Stücke
zusammenwachsen. Damit sie aussehen wie die von Hand gelegten Motive:

- **Klare Farben** (`klaretoene`): Helligkeit und Kraft kommen aus der nächsten Farbfamilie des Satzes, der Farbton bleibt
  der der App. Ohne eigene Kachel sucht das Programm aus zwölf hellen Gründen den, vor dem alles gut steht.
- **Glatte Umrisse** (`umriss`, im Rezept unter `formen`): Die Kante wird weichgezeichnet und genau auf halber Höhe
  nachgezogen, nicht über die Kästchen. Gemessen wird in Kästchen, darum passt sie auch nach dem Verschieben. Wer im
  Bauplan nachbessert, setzt an oder schneidet heraus (`umrissen` in `schliff.js`), der Rest bleibt glatt.
- **Fassung:** Sehen die Entwürfe einmal anders aus, `FASSUNG` in `vorlage.js` hochzählen. „Alle Apps umwandeln“ macht
  ältere Entwürfe dann neu. Im Bauplan bearbeitete bleiben, wie sie sind.

Geprüft an 38 bekannten Icons, schwach sind HandBrake, Audacity, Inkscape und Minecraft. Firmenzeichen legen wir nicht
von Hand nach, solche Apps bekommen immer einen Entwurf.

## Alle Apps auf einmal

`web/alle.js` und `b_sammlung` in `app.py`:

- **Welche Apps:** was der Obstkorb im Raster zeigt, jedes Icon einmal. Die Listen stehen doppelt (`echte_app`), `pruefen.py`
  vergleicht sie mit `programme/obstkorb/boskoop-obstkorb`.
- **Was bleibt:** einzeln ausgesuchte Icons (ein Klick nimmt sie doch dazu), Apps, die boskoop im gewählten Stil schon selbst
  zeichnet, und Programme im System mit fester Bilddatei. Zeichnet boskoop die App nur im anderen Stil, kommt das Motiv aus
  dem Satz, beim Kalender mit allen 31 Blättern.
- **Von Hand gelegt geht vor:** `bekannt()` in `vorbild.js` erkennt ein Programm am Symbolnamen, an der Bilddatei oder am
  Eintrag im Menü, nach `namen.txt` der Pixel-Symbole und `namen.txt` im Feinschliff (Programme von Mint und boskoop, die es
  nur dort gibt). Nur was dort fehlt, wird automatisch umgewandelt.
- **Gerechnet** wird der erste Entwurf jedes Stils in einem eigenen Arbeiter, das Fenster bleibt dabei flüssig. Er rechnet
  gleich in voller Feinheit, und die Karte zeigt genau so viele Bildpunkte, wie sie groß ist: nichts wird verkleinert und
  dabei unscharf. Alle anderen kleinen Bilder im Feinschliff (Entwürfe, Materialien, Farben) stehen zuerst grob gerechnet da
  (`K.eilig`), derselbe Arbeiter zeichnet sie nebenher fein nach (`K.feile`). Auf einem langsamen Mac sieht man also
  kurz die grobe Fassung, aber sie bleibt nicht stehen. „Genauer
  ansehen“ steht dort, wo der Entwurf weit von der Vorlage abweicht (`Vorlage.fehler()`, ab 0,27).
- **Gemerkt:** `eingesetzt.json` kennzeichnet diese Icons mit `apps`, darum holt „Alle wieder zurück“ genau sie zurück. Was
  weggelassen oder ausgesucht wurde, steht auf dem Merkzettel und gilt beim nächsten Öffnen wieder.

## Einlegearbeit: vom Kästchen zum polierten Stück

- `web/einlage.js` rechnet mit Abstandsfeldern: Es legt Stücke nacheinander in die Kachel, lässt überall dieselbe Fuge,
  rundet Ecken, entfernt, was für ein Stück zu schmal wäre, und zeichnet Fase und Politur als Flächen und Verläufe.
- `web/einlage-satz.js` sind die Motive des Satzes, Stück für Stück von Hand gelegt. Sie erscheinen, sobald ein Icon aus dem
  boskoop-Satz dieses Material bekommt. Andere Farben im Rezept verschieben die Farben der Stücke.
- `web/schliff.js` macht aus jedem anderen Rezept eine Einlegearbeit: Es verfolgt die Umrisse der Kästchen und legt glatte
  Kurven darüber, nach der Methode von Peter Selinger („Potrace: a polygon-based tracing algorithm“, 2003), selbst
  geschrieben. Dann sucht es eine gute Stelle für das rohe Pixel.
- Beim Ziehen wird grob gezeichnet und gleich danach fein. `Schliff.wechsel()` tauscht beim Materialwechsel Licht und
  Hausfarben, solange niemand eigene gewählt hat.
- Aus denselben zwei Dateien entstehen die Bilder in `../feinschliff-symbole` (`quelle/machen.mjs`).

## Aufbau

- `web/`: die Oberfläche in einfachem JavaScript, ohne fremde Bibliotheken. `kern.js` macht aus einem Rezept ein SVG
  (für das Material Einlegearbeit gibt er an `schliff.js` weiter),
  `bauplan.js` und `schritte.js` sind die Bedienung, `heimat.js` die Brücke zum Programm, `einsetzen.js` die Auswahl,
  `vorbild.js` die Fenster für „Eine App als Vorlage“, `alle.js` die Übersicht „Alle Apps umwandeln“.
  Dieselben Dateien laufen auch im Browser, dann ohne Brücke.
- `knopfpresse/app.py`: Fenster (GTK 3, WebKit2 4.1). Geladen wird nur `web/`, Netz und Dateien sind gesperrt.
  Auf Macs vor 2011 (Prozessor ohne AVX) zeichnet WebKit ohne den Grafikchip (`grafik_schonen`): Die GMA X3100 im MacBook
  2008 stürzt sonst ab, der Bildschirm wird kurz schwarz und die Seite bleibt stehen. Stürzt die Seite anderswo ab, lädt
  sie ebenso neu. `KNOPFPRESSE_GRAFIK=0` schaltet den Grafikchip zum Ausprobieren ab, `=1` erzwingt ihn.
- `knopfpresse/einsetzen.py`: alles, was Dateien im Konto ändert, ohne GTK.
- `quelle/daten.py` schreibt `web/daten.js` aus dem boskoop-Satz. **Nach jeder Änderung am Satz oder an einer `namen.txt` laufen
  lassen.**
- `quelle/englisch.txt` und `englisch.mjs`: die englischen Texte. Heraus kommt `web/en.json` mit genauen Stellen je Datei.
  **Nach jeder Änderung in `web/` laufen lassen** (braucht Node und `acorn`), sonst bleibt die geänderte Datei auf
  Englisch deutsch.

## Prüfen

    /usr/bin/python3 programme/knopfpresse/pruefen.py

Etwa eine Minute, vier Teile nebeneinander: Einsetzen (GTK in allen Themen, Größen und Maßstäben), das echte Fenster mit
ganzem Satz und Neustart, „Alle Apps umwandeln“, und die englische Fassung (kein deutscher Text übrig).
Fehlersuche: `KNOPFPRESSE_LUPE=1 boskoop-knopfpresse` schreibt Meldungen der Seite ins Terminal.
