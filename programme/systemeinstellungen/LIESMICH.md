# Systemeinstellungen (wie am Mac)

`boskoop-einstellungen` ist ein leichtes GTK-Programm (Python, ca. 40-60 MB solange offen), das wie die
Systemeinstellungen von macOS aufgebaut ist: Seitenleiste mit Suche und Benutzerkarte, Bereiche in
Gruppen, rechts die Einstellungen in abgerundeten Kästen, Zurück/Vor oben.

Es speichert nichts Eigenes: jeder Regler schreibt direkt die echte Einstellung (xfconf, NetworkManager,
bluetoothctl, pactl, Plank/dconf, xfce4-screensaver, xfce4-notifyd, Timeshift, ...). Wo es schon ein
boskoop-Werkzeug gibt, wird es benutzt: Leise/Power und Akku-Limit (Batterie), Schwung (Trackpad),
Aktive Ecken (Schreibtisch & Dock), Time Machine = Timeshift, Bildschirmzeit = tuxsitter,
Passwörter = KeePassXC, Internetaccounts = Thunderbird/iCloud.

| Gruppe | Bereiche |
|---|---|
| Netz | WLAN, Bluetooth, Netzwerk, Batterie |
| System | Allgemein (Info, Softwareupdate, Speicher, Anmeldeobjekte, Sprache & Region, Datum & Uhrzeit, Freigaben, Time Machine, Tempo), Leistung, Bedienungshilfen, Erscheinungsbild, Menüleiste, Spotlight, Schreibtisch & Dock, Displays, Bildschirmschoner, Hintergrundbild |
| Aufmerksamkeit | Mitteilungen, Ton, Fokus, Bildschirmzeit |
| Sicherheit | Sperrbildschirm, Datenschutz & Sicherheit, Benutzer & Gruppen |
| Konten | Internetaccounts, Passwörter |
| Eingabe | Tastatur, Trackpad, Maus, Drucker & Scanner |

Rechtliches: eigene Zeichnung (farbige Kacheln), Symbole aus dem freien Adwaita-Thema, Schrift Inter,
keine Apple-Grafik. Der Name ist das allgemeine Wort "Systemeinstellungen".

Aufruf: `boskoop-einstellungen [BEREICH]`, z. B. `boskoop-einstellungen trackpad` oder `allgemein/info`.
Prüfbild: `boskoop-einstellungen --bild datei.png BEREICH`.

Einrichten: `sudo sh programme/systemeinstellungen/einrichten.sh` (Rückgängig: `zurueck.sh`).
Nur im eigenen Konto ausprobieren (ohne sudo): `sh konto-testen.sh`.
Das Apfel-Menü öffnet danach diese Systemeinstellungen; die Xfce-Einstellungen heißen in Spotlight
"Alle Xfce-Einstellungen". Neue Konten aus dem ISO haben das Symbol im Dock.

## Leistung

Eine Seite für alles, was Arbeitsspeicher und Prozessor kostet (`bereich_leistung`). Jeder Schalter benutzt den
Weg, den es schon gibt: Merker in `~/.config/boskoop` (`obstkorb-`, `lupe-`, `zentrale-nicht-bereithalten`),
Autostart-Einträge (eigene Kopie mit `Hidden=true` in `~/.config/autostart`, wie bei den Anmeldeobjekten),
Bedienungshilfen (Bewegung, Transparenz), xfconf (Fensterschatten), Plank-Thema (Hüpfen) und
`boskoop-pflege entruempeln` (System, mit Passwort). Ausgeschaltete Helfer werden sofort beendet (SIGTERM),
eingeschaltete gleich gestartet. Je Helfer steht der gemessene Arbeitsspeicher (PSS) dabei.
„Alles sparen“ und „Standard“ merken vorher den Stand in `~/.config/boskoop/leistung-vorher.json`,
„Wie vorher“ stellt ihn wieder her.

## Schalter, die ein anderer aufhebt

Wie am Mac zeigt ein Schalter immer, was wirklich gilt. Hebt eine übergeordnete Einstellung ihn auf, ist er
gesperrt, zeigt den Wert, der gerade gilt, und sagt darunter warum; ein Klick auf die Zeile führt zur
übergeordneten Einstellung. Die eigene Wahl bleibt gespeichert und gilt wieder, sobald die übergeordnete aus ist
(`abhaengig()`, gespeichert wird beim Anzeigen nichts).

| Übergeordnet | hebt auf |
|---|---|
| „Bewegung reduzieren“ (Bedienungshilfen, auch Leistung › Animationen und Sparmodus) | Dock: „Öffnen von Programmen animieren“, „Effekt beim Ablegen“ (Genie); Leistung: „Hüpfendes Symbol“ |
| „Transparenz reduzieren“ | Menüleiste: „Menüleistenhintergrund anzeigen“ (Leiste wird deckend, `boskoop-hilfen` merkt sich die Leisten) |
| „Objekte auf dem Schreibtisch einblenden“ aus | „Zum Anzeigen des Schreibtischs auf Hintergrundbild klicken“ |

„Bewegung reduzieren“ ist dabei der eine Schalter für alle Animationen: Er schaltet die GTK-Animationen ab (das
Dock hüpft dann nicht) und legt `~/.config/boskoop/kein-genie` an (kein Genie, kein weiches Öffnen und Schließen,
kein Gleiten der Schreibtische). Der Sparmodus der Willkommenstour geht über denselben Weg. „Effekt beim Ablegen:
Linear“ im Dock legt dagegen nur `ablegen-ohne-genie` an (xfwm4 `ablegen.patch`, +genie27): ohne Genie, die
Fenster blenden weiter weich. Bestehende Konten gleicht `nachruesten/schritte/99-bewegung-einheitlich.sh` an.
Prüfen: `python3 -I programme/systemeinstellungen/pruefen-abhaengig.py` (Xvfb).
