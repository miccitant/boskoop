# Apfel-Menü / Apple-style menu

**Deutsch:** Oben links sitzt der Pixel-Apfel (von **Heidi Trimmel**). Ein Klick öffnet ein Menü wie das Apple-Menü am Mac:
Über diesen Mac · Systemeinstellungen … · App Store … · Softwareaktualisierung … · Programme ▸ · Benutzte Objekte · Sofort beenden … · Ruhezustand · Neustart … · Ausschalten … · Bildschirm sperren · Abmelden …

Hauptanlaufstelle für Programme ist das Dock: das Symbol „Programme“ (wie Launchpad) zeigt alle Programme mit Suche. Dasselbe Fenster öffnet die Cmd-Taste allein (Suche) und das Zusammenziehen mit vier Fingern.

- Technik: Xfce-Plugin „Anwendungsmenü“ mit eigener Menüdatei `apfelmenue.menu` (`/usr/share/boskoop/apfelmenue`), Einträge in `eintraege/` (Deutsch und Englisch), kleine Fenster in `boskoop-apfel` (Texte über `sprachen/`).
- Bestehende Installation, alle Konten (auch angemeldete): `sudo sh programme/apfelmenue/einrichten.sh`; zurück zum Whisker-Menü: `sudo sh programme/apfelmenue/zurueck.sh`
- Neue Installationen aus der ISO haben es von Anfang an (`iso/panel-saeubern.py`, `iso/bundle-sammeln.sh`).
- Updatefest: Alle Dateien gehören keinem Paket, die Einstellungen liegen im Konto. Mint-Updates ändern daran nichts.

**English:** The pixel apple top left opens a menu like the Apple menu on a Mac. Apps are started mainly from the dock (“Applications” icon, like Launchpad, with search); the Applications submenu in the apple menu lists them too. Install on an existing system for all accounts: `sudo sh programme/apfelmenue/einrichten.sh` (undo: `zurueck.sh`).
