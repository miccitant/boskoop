# Sammelalbum (Scrapbook)

Texte, Bilder und Links dauerhaft ablegen und wieder herausziehen, wie im Sammelalbum am ersten Mac (1984 bis Mac OS 9).
Befehl und Symbolname: `boskoop-sammelalbum`. In der Lupe auch unter „Scrapbook“ und „Schnipsel“.

## Was es kann

- **Hinein:** Text, Bild, Link oder Datei ins Fenster ziehen, oder kopieren und ⌘V. Bilder von Webseiten werden
  geladen; geht das nicht, bleibt der Link. In der Lupe legt ⌘S im Zwischenablage-Verlauf (⌘4) einen Text ab.
- **Heraus:** Seite anfassen und dorthin ziehen, wo sie gebraucht wird, oder ⌘C. Ein Textfeld bekommt den Text, der
  Browser die Adresse, Spürnase und Schreibtisch eine Datei. Im Album bleibt immer das Original.
- **Seite für Seite** wie 1984 mit dem Schieber unten (auch ← →, oder zwei Finger waagrecht), dazu eine **Übersicht**
  (⌘2) und die Suche (⌘F) in Titeln, Texten und Adressen.
- ⌘⌫ legt eine Seite in den Papierkorb, ⌘Z holt sie zurück. **Fenster › Immer im Vordergrund** hält das Album beim
  Sammeln sichtbar.
- Passwörter (aus KeePassXC kopiert) nimmt es nicht an.

## Abgrenzung

| | Wofür |
|---|---|
| **Zwischenablage-Verlauf** (Lupe, ⌘4) | was man zuletzt kopiert hat, nur Text, vergisst nach 8 Stunden |
| **Sammelalbum** | einzelne Fundstücke, die bleiben sollen, zum Wiederverwenden. Nicht zum Schreiben |
| **Notizen** | selbst schreiben: Ordner, Formatierung, Checklisten |

Geprüft vor dem Bauen: Xfce Clipman und CopyQ (Verläufe mit Hintergrunddienst, kein Ziehen in Programme und Ordner),
Klebezettel (nur Text). Nichts davon ist ein dauerhaftes Album zum Hinein- und Herausziehen.

## Aufbau

| Datei | Zweck |
|---|---|
| `boskoop-sammelalbum` | Starter; `--ablegen` nimmt die Zwischenablage, `--text` die Standardeingabe, beides ohne Fenster |
| `sammelalbum/ablage.py` | Ordner, Dateinamen, lesen, suchen (ohne GTK) |
| `sammelalbum/uebergabe.py` | Formate beim Ziehen und Kopieren, XDS (Datei am Zielort speichern) |
| `sammelalbum/karten.py` | Karten der Übersicht, Bilder laden im Hintergrund |
| `sammelalbum/app.py` | Fenster, Menüs, Befehle |
| `pruefen.py` | Test mit echtem Ziehen in Textfeld und Thunar (eigene Sitzung in Xvfb) |

Die Seiten sind normale Dateien in **Dokumente › Sammelalbum** (.txt, Bilddatei, .desktop-Verknüpfung), ohne Liste
daneben: Reihenfolge ist das Änderungsdatum, die Herkunft eines Textes steht im Dateiattribut `user.xdg.origin.url`.
Was man in den Ordner legt, erscheint im Album. Einstellungen: `~/.config/boskoop/sammelalbum.json`.

Es läuft nur, solange das Fenster offen ist. Texte werden als reiner Text abgelegt, ohne Schriftarten und Farben.

**English:** Keep texts, pictures and links and drag them out again, like the Scrapbook on the first Mac. Pages are
plain files in Documents › Scrapbook. Nothing runs in the background.
