# Flaschenpost (Bottle Post)

SMS und iMessage vom eigenen iPhone auf dem Mac lesen und beantworten, wie Nachrichten am Mac. In der Lupe auch unter
„Nachrichten“, „iMessage“ und „SMS“ zu finden. Befehl und Symbolname: `boskoop-nachrichten`.

**Warum ein eigenes?** Vorher geprüft: Mint hat dafür keine Einstellung, und KDE Connect kann SMS nur mit Android. Die
Verbindung zum iPhone hält das freie Programm [BlueFerry](https://github.com/erikwb/blueferry) über Bluetooth. Sein
eigenes Fenster (`blueferry-gtk`) ist englisch, braucht GTK 4 und sieht hier fremd aus. Darum nutzt boskoop nur den Dienst
(`blueferry-backend`, unverändert, über `paket/fremd/liste`) und bringt das Fenster selbst mit.

## Was sie kann

- **Unterhaltungen** links mit Foto, Vorschau und Punkt für Ungelesenes, angeheftete groß darüber. Rechts Sprechblasen.
- **Antworten und neue Nachrichten** mit Vorschlägen aus den iPhone-Kontakten, Emoji, Entwürfe je Unterhaltung.
- **Anmeldecodes:** liegen beim Eintreffen schon in der Zwischenablage, dazu ein Knopf „Code … kopieren“.
- **Koppeln in der App:** sucht das iPhone gleich beim Öffnen, dann nur noch „Koppeln“ und den Code bestätigen. Der Dienst
  kommt mit dem Paket boskoop (Recommends). Nach iOS 18 oder älter fragt die App erst, wenn es normal nicht ging.
- **Von selbst:** Verbinden, Entsperren des Verlaufs, Kontaktfotos. Einstellungen gibt es nur, wo man etwas entscheiden muss.
- Klick auf eine Mitteilung öffnet die Unterhaltung. Die Zahl der ungelesenen steht am Dock-Symbol.

| Tasten | |
|---|---|
| ⏎, ⇧⏎ | senden, neue Zeile |
| ⌘N | neue Nachricht |
| ⌘F | suchen |
| ⌘] und ⌘[ | nächste und vorige Unterhaltung |
| ⌘⌫ | Unterhaltung auf diesem Mac löschen |
| ⌘, | Einstellungen |

## Was nicht geht

Das iPhone gibt über Bluetooth nur **neue** Nachrichten weiter: kein alter Verlauf, keine Bilder, keine Reaktionen. Auch in die andere
Richtung geht nur Text: [iOS nimmt so keine Anhänge an](https://developer.apple.com/forums/thread/772378). Es sagt
auch nicht, ob etwas SMS oder iMessage ist. In Gruppen lässt sich nur schreiben, wenn das iPhone die Teilnehmer verrät.
Nötig ist Bluetooth 4.0; ältere Macs bekommen das gleich am Anfang erklärt.

## Aufbau

| Datei | Zweck |
|---|---|
| `boskoop-nachrichten` | Starter |
| `nachrichten/app.py` | Programm, Menüleiste, Tasten, Aussehen |
| `nachrichten/fenster.py` | Liste, Verlauf, Schreiben, neue Nachricht |
| `nachrichten/blasen.py` | Sprechblasen und runde Bilder |
| `nachrichten/daten.py` | Nachrichten ordnen, Codes und Links erkennen, ohne GTK |
| `nachrichten/dienst.py` | Gespräch mit BlueFerry über D-Bus, nie im Vordergrund wartend |
| `nachrichten/koppeln.py` | Einrichtung |
| `nachrichten/einstellungen.py` | Einstellungen |
| `pruefen.py` | Test ohne iPhone mit nachgemachtem BlueFerry |

BlueFerry steht unter der GPL 2, boskoop unter der GPL 3: kein Code von dort hier einbauen und nichts davon importieren.
Die App spricht nur über D-Bus (`io.weirdware.BlueFerry`) und den Befehl `blueferry` mit ihm.

BlueFerry sucht bei einem Klick auf seine Mitteilung ein laufendes Fenster unter `io.weirdware.BlueFerry.Client.Gtk` und
startet sonst `blueferry-gtk`. Den Namen belegt die Flaschenpost, und `/usr/local/bin/blueferry-gtk` startet sie.
`io.weirdware.BlueFerry.Gtk.desktop` gibt den Mitteilungen Namen und Symbol.

Datenschutz: Nachrichten speichert nur BlueFerry (`~/.local/state/blueferry`, 30 Tage). Die App merkt sich Fenstergröße und
die zuletzt offene Unterhaltung in `~/.config/boskoop/nachrichten.json` (nur für den eigenen Benutzer lesbar). Links gehen
nur bei http und https auf; es wird nichts aus dem Internet geladen.

Prüfen: `python3 programme/nachrichten/pruefen.py`, mit Bildern: `--bilder ORDNER`.
