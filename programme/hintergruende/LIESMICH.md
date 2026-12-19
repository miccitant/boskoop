# Hintergrundbilder

Zehn eigene boskoop-Hintergründe, alle selbst gerechnet (kein Bild von Apple, Linux Mint oder Xfce):

| Art | Bilder |
|---|---|
| Standard | **boskoop**: das Logo (Kelim-Raute mit Pixel-Apfel) auf dunklem Grund |
| psychedelisch | Kaleidoskop, Farbstrom, Strahlenkranz |
| einfach | Glut, Sand, Tinte |
| schön | Abendhügel, Obstgarten, Bergsee |

Jedes Motiv wird für jede Bildschirmgröße der Intel-MacBooks (2006–2017) eigens gezeichnet, nicht nur skaliert:
1280×800, 1366×768 (11" Air), 1440×900, 1680×1050, 1920×1200, 2304×1440 (12" MacBook), 2560×1600 (13" Retina), 2880×1800 (15" Retina).
Breitere Bildschirme zeigen links und rechts etwas mehr, nichts wird verzerrt.

- `machen.py` rechnet alle Bilder neu (`python3 machen.py bilder`; braucht numpy und Pillow). Eine Größe oder ein Motiv: `python3 machen.py /tmp/test --groessen 1440x900 bergsee`.
- `einrichten.sh` (root) legt sie nach `/usr/share/backgrounds/boskoop/` (große Fassung zum Wählen, alle Größen unter `groessen/`; Verknüpfungen in `/usr/share/xfce4/backdrops`, damit auch die Xfce-Schreibtisch-Einstellungen sie zeigen), setzt das Standardbild für den Anmeldebildschirm, entfernt alle Hintergründe, die Pakete mitbringen (Linux Mint, Xfce) und sperrt sie per `/etc/dpkg/dpkg.cfg.d/boskoop-hintergruende` auch für spätere Updates. Eigene Ordner (z. B. ein Kinderkonto-Bild) bleiben. Rückgängig: `zurueck.sh`.
- `boskoop-hintergrund-passend` tauscht ein gewähltes boskoop-Bild gegen die Fassung für die Auflösung des Bildschirms. Läuft beim Anmelden (`mac-skalierung`) und nach jeder Wahl in Systemeinstellungen › Hintergrundbild.

Der Pixel-Apfel im Standardbild und im Strahlenkranz ist von Heidi Trimmel (siehe THIRD-PARTY.md).

## Anmeldefenster mit eigenem Bild (`boskoop-anmeldebild`)

Wie am Mac zeigt das Anmeldefenster das Schreibtischbild des gewählten Benutzers (Urs sieht sein Minecraft-Bild).
Vorher stand dort immer das boskoop-Bild, wer ein anderes gewählt hatte, sah es beim Abmelden kurz aufblitzen.
`boskoop-anmeldebild --wachen` (Autostart) trägt Bild oder Farbe des Hauptbildschirms beim AccountsService ein
(`SetBackgroundFile`, für das eigene Konto ohne Passwort) und gleicht bei jeder Änderung neu ab (`xfconf-query -m`).
slick-greeter zeigt es mit `draw-user-backgrounds=true` (`programme/anmeldung`). Das Anmeldefenster läuft als eigener
Benutzer und kann den Home-Ordner nicht lesen: eigene Bilder von dort bleiben beim Standardbild.

Nach dem Abmelden startet slick-greeter neu und zeichnet zuerst sein Standardbild (`background=` in
`/etc/lightdm/slick-greeter.conf`), erst einen Augenblick später das Bild des Benutzers: Am MacBook Pro 2012 blitzte
das boskoop-Bild auf. `boskoop-anmeldebild-merken` läuft deshalb als `session-cleanup-script` von lightdm (root,
nach jeder Sitzung, `lightdm-anmeldebild.conf`) und setzt das Bild (oder die Farbe) des Benutzers, der sich gerade
abmeldet, als Standardbild des Anmeldefensters. Nur Bilder unter `/usr/share`, sonst wieder `boskoop.jpg`.
