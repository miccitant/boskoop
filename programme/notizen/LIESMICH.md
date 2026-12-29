# Zettelkasten (Slip Box)

boskoops eigenes Programm für Notizen, wie Notizen am Mac. In der Lupe auch unter „Notizen“ und „Notes“ zu finden.
Befehl und Symbolname: `boskoop-notizen`.

**Warum ein eigenes?** Vorher geprüft: Die Klebezettel von Mint (Sticky) können Gruppen und Checklisten, aber keine Bilder
im Text. Gnote braucht GTK 4 und libadwaita und sieht hier fremd aus. Zim kann fast alles, arbeitet aber
wie ein Wiki mit eigener Schreibweise. Obsidian und Joplin sind für Macs mit 4 GB zu schwer.

**Abgrenzung:** Das Sammelalbum hebt einzelne Fundstücke auf (Text, Bild, Link), die man wieder herauszieht. Der
Zettelkasten ist zum Schreiben da. Klebezettel (Sticky) bleiben für kurze Zettel auf dem Schreibtisch.

## Was er kann

- Drei Spalten: **Ordner** (auch verschachtelt), **Liste** nach Datum mit Vorschaubild, **Notiz**.
- Titel, Überschriften, fett/kursiv/unterstrichen/durchgestrichen, Punkte, Nummern, Zitat, feste Zeichenbreite, Links.
- **Checklisten** zum Abhaken, auch eingerückt (Tab und ⇧Tab).
- **Bilder und Dateien** einsetzen, hineinziehen oder anhängen. Doppelklick öffnet sie (Schaukasten).
- Tippen wie gewohnt: `- `, `1. `, `[] ` und `# ` am Zeilenanfang werden zur Liste oder Überschrift.
- **Sichert von selbst**, nach kurzer Pause, beim Wechseln, Schließen und Abmelden. Widerrufen geht 200 Schritte zurück.
- Suchen in allen Notizen, Anheften, in Ordner ziehen, Löschen in den Papierkorb (mit Widerrufen).
- **Importieren** von Markdown- und Textdateien mit ihren Bildern, zum Beispiel aus Notizen am iPhone (ab iOS 26:
  Teilen, als Markdown exportieren).
- Drucken, als PDF sichern, per Mail, Brieftaube oder aufs iPhone teilen (als PDF).

| Tasten | |
|---|---|
| ⌘N, ⇧⌘N | neue Notiz, neuer Ordner |
| ⇧⌘T / H / J / B / M | Titel, Überschrift, Zwischenüberschrift, Text, feste Breite |
| ⇧⌘L, ⇧⌘U | Checkliste, abhaken |
| ⇧⌘7, ⇧⌘9 | Punkte, Nummern |
| ⌘B, ⌘I, ⌘U, ⌘K | fett, kursiv, unterstrichen, Link |
| ⌘F | suchen |

## Wo die Notizen liegen

In **Dokumente › Zettelkasten** als ganz normale Markdown-Dateien. Ordner sind Ordner, Bilder liegen daneben in
`Anhänge`. Der Dateiname folgt der ersten Zeile; wer eine Datei selbst umbenennt, behält seinen Namen. Es gibt keine
Datenbank: sichern, auf den Stick kopieren oder mit einem anderen Programm bearbeiten geht jederzeit. Ändert ein anderes
Programm eine offene Notiz, zeigt der Zettelkasten sie neu; bei gleichzeitigen Änderungen bleiben beide Fassungen.

Was er nicht kennt (Tabellen, HTML, Codeblöcke mit Sprache, Kopfdaten), zeigt er als Klartext und sichert es unverändert.
Listenzeichen und Leerraum schreibt er beim Sichern einheitlich, aber nur in Notizen, die man wirklich ändert.

Einstellungen (Fenstergröße, angeheftete Notizen, Ort): `~/.config/boskoop/notizen.json`.

## Aufbau

| Datei | Zweck |
|---|---|
| `boskoop-notizen` | Starter |
| `notizen/app.py` | Programm, Menüleiste, Tasten, Aussehen |
| `notizen/fenster.py` | Fenster, Ordner, Liste, Sichern, Teilen |
| `notizen/editor.py` | Schreibbereich (GtkTextView), Listen, Bilder, Widerrufen |
| `notizen/markdown.py` | Notiz ↔ Markdown, ohne GTK |
| `notizen/ablage.py` | Dateien, Ordner, Anhänge, Import |
| `notizen/bilder.py` | Bilder verkleinert im Hintergrund laden |
| `notizen/druck.py` | Drucken und PDF |
| `pruefen.py` | Test ohne Mac |

Sicherheit: Es werden keine Bilder aus dem Internet geladen. Links öffnen nur http(s), mailto, tel und Dateien, die im
Ordner `Anhänge` liegen. Der Import nimmt nur Dateien mit, die bei der importierten Notiz liegen.

## Was er nicht kann

Kein Abgleich mit iCloud (dafür bleibt „iCloud Notizen“), keine gesperrten Notizen (Geheimes gehört in KeePassXC), keine
Zeichnungen und Tabellen. Der Vorleser (Orca) liest den Text, aber nicht, ob ein Punkt abgehakt ist.

Ausprobieren ohne Paket: `programme/notizen/boskoop-notizen`. Prüfen: `python3 programme/notizen/pruefen.py`.
