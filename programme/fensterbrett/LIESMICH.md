# Fensterbrett und Schreibtisch-Widgets

43 kleine Programme zum Hinlegen: Uhren, Wetter, Kalender, Aufgaben, Musik, Fotos, Mac-Werte, Rechner, Notizen, ein
Apfelbäumchen und mehr. Dasselbe Widget kann an zwei Orten liegen:

- **Am Schreibtisch**, immer sichtbar unter allen Fenstern.
- **Am Fensterbrett** (Lupe „Fensterbrett“ oder aktive Ecke), einer Ebene, die bei Bedarf über allem erscheint.

Geprüft vor dem Bauen: Xfce und Mint Xfce haben keine Schreibtisch-Widgets (Desklets gibt es nur in Cinnamon), „Sticky“ kann
nur Notizen, Conky wird über Textdateien eingerichtet.

## Aufbau (`fensterbrett/`)

| Datei | Aufgabe |
| --- | --- |
| `app` | Programm, Befehle: `boskoop-fensterbrett [--bibliothek] [--dazu ART[:s|m|l|xl]] [--setze stil=…] [--dienst] [--beenden]` |
| `lager` | Was wo liegt (`~/.config/boskoop/fensterbrett.json`), übernimmt die alte Datei |
| `tisch`, `brett`, `wirt`, `kachel`, `raster` | Fenster am Schreibtisch, Ebene Fensterbrett, Gemeinsames, eine Karte, Einrasten |
| `bibliothek`, `einstellen` | Bibliothek mit echten Vorschauen, Rückseite mit den Einstellungen eines Widgets |
| `basis`, `maler`, `symbole`, `hintergrund` | Grundklasse, Zeichnen, Liniensymbole, Milchglas aus dem Hintergrundbild |
| `takt`, `quellen` | ein gemeinsamer Zeitgeber, Datenquellen (Netz nur über `curl` und https, mit Zwischenspeicher) |
| `taste` | ein Tastenkürzel öffnet und schließt, eine gehaltene Taste zählt nur einmal. ⌥ kommt als AltGr an, das Xfce übersieht: siehe `mit_option` in `boskoop-mission-control` |
| `w_*.py` | die Widgets, nach Gruppen |

## Ein neues Widget

Klasse von `Widget` ableiten, mit `@dabei` anmelden, `art`, `name`, `text`, `symbol`, `farbe`, `gruppe`, `groessen` setzen
und `malen(self, m)` schreiben. Beispielwerte für die Bibliothek stehen in `proben.py`. Mehr ist nicht nötig, Bibliothek,
Einstellungen und Größen kommen von selbst.

## Sparsam

- Ein Prozess für alles. Liegt nichts am Schreibtisch, läuft nichts.
- Ein Zeitgeber weckt alle Widgets gemeinsam. Verdeckte Widgets, andere Vollbildprogramme und der gesperrte Bildschirm: kein
  Aufwachen, keine Abfragen.
- Milchglas wird einmal je Hintergrundbild gerechnet, nicht laufend vom Fenstermanager.

## Ansehen und prüfen

```
xvfb-run -a python3 programme/fensterbrett/vorschau.py bild.png [--dunkel] [--en] [uhr wetter …]
python3 programme/fensterbrett/pruefen.py
```
