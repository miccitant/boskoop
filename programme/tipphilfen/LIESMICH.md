# Tipphilfen: Akzente durch Gedrückthalten und Textersetzung

Zwei Gewohnheiten vom Mac, in einem kleinen Hintergrundprogramm `boskoop-tipphilfen` (C, etwa 3 MB):

| Wie am Mac | So geht's in boskoop |
|---|---|
| **Akzente durch Gedrückthalten** | Einen Buchstaben wie „e“ etwas länger halten: über der Schreibmarke erscheint é è ê ë … Auswählen mit der Zahl, mit ← → und Eingabe oder per Klick; Esc schließt. Mit ⇧ oder Feststelltaste kommen die großen Buchstaben. Wie am Mac wiederholen diese Buchstaben beim Halten nicht mehr. |
| **Textersetzung** | „mfg“ und ein Leerzeichen (oder Satzzeichen) wird zu „Mit freundlichen Grüßen“. Eigene Kürzel in Systemeinstellungen › Tastatur › Textersetzungen … |
| **Zwischenablage-Verlauf** (macOS 26) | In der Lupe (⌘ Leertaste) mit ⌘4: die Texte, die du in den letzten 8 Stunden kopiert hast. Tippen filtert, ⏎ setzt den Text ins vordere Fenster ein. Auch „Zwischenablage“ in die Lupe tippen führt hin. |

Akzente und Textersetzung lassen sich in **Systemeinstellungen › Tastatur** ausschalten, der Verlauf in
**Systemeinstellungen › Lupe** (dort auch „Verlauf löschen“).

## Wie es arbeitet

- Liest die Tasten über XInput2 mit (wie die heißen Ecken die Maus) und merkt sich dabei höchstens das gerade
  getippte Wort, nur im Arbeitsspeicher. Ein Klick, Pfeiltasten oder ein Tastenkürzel vergessen es.
- Eingetippt wird über XTest auf einer freien Taste (wie beim Emoji-Fenster), die Zwischenablage bleibt unberührt.
- Die Schreibmarke findet es über die Barrierefreiheit (AT-SPI). Kennt ein Programm sie nicht, erscheint die
  Auswahl oben in der Mitte des Fensters.
- **Nicht** in Passwortfeldern; Textersetzung nicht im Terminal und in KeePassXC; Akzente nicht in Spielen
  (Minecraft, Steam …) und nicht im Vollbild.
- Einstellungen: `~/.config/boskoop/tipphilfen.conf` (`akzente=an|aus`, `ersetzen=an|aus`),
  Kürzel: `~/.config/boskoop/textersetzung.tsv` (Kürzel, Tabulator, Ersatz; `\n` für eine neue Zeile).
  Ohne Datei gelten die Vorgaben (Deutsch: mfg, lg, omw; Englisch: omw).
- Der Verlauf liegt in `$XDG_RUNTIME_DIR/boskoop-zwischenablage/verlauf` (nur Text, höchstens 60 Einträge und
  8 Stunden, Arbeitsspeicher, nach dem Abmelden weg). Nicht gemerkt wird, was eine Passwortverwaltung kopiert
  (Hinweis `x-kde-passwordManagerHint` wie bei KeePassXC, oder KeePassXC, Bitwarden & Co. als Besitzer).
  `--verlauf-loeschen` leert ihn.
- `boskoop-tipphilfen --neu` lässt das laufende Programm neu einlesen, `--ende` beendet es und gibt die
  Tastenwiederholung zurück. Gestartet wird es beim Anmelden (`/etc/xdg/autostart/boskoop-tipphilfen.desktop`).

Test ohne echten Mac: `BOSKOOP_TIPP_TEST=1` schreibt mit, wann die Auswahl kam und wo die Schreibmarke war.

**English:** Two Mac habits in one small background program: hold a letter such as "e" to pick é è ê ë …
(number, arrows + Return, or click), and text replacement ("omw" + space becomes "On my way!"). Both can be
switched off in System Settings › Keyboard, where you also edit your own shortcuts. Never in password fields;
no replacement in terminals, no accent picker in games or full screen. Clipboard history like macOS 26: in the
Loupe (⌘ Space) press ⌘4 to see text copied in the last 8 hours (RAM only, nothing from password managers).
