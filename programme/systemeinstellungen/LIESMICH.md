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
| System | Allgemein (Info, Softwareupdate, Speicher, Anmeldeobjekte, Sprache & Region, Datum & Uhrzeit, Freigaben, Time Machine), Bedienungshilfen, Erscheinungsbild, Menüleiste, Spotlight, Schreibtisch & Dock, Displays, Bildschirmschoner, Hintergrundbild |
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
