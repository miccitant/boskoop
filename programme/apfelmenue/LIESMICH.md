# Apfel-Menü / Apple-style menu

**Deutsch:** Oben links sitzt der Pixel-Apfel. Ein Klick öffnet ein Menü wie das Apple-Menü am Mac, mit den Tastenkürzeln rechts:

| Eintrag | Kürzel |
|---|---|
| Über diesen Mac | |
| Systemeinstellungen … · App Store … · Softwareaktualisierung … | |
| Programme ▸ (alle Programme nach Kategorien) · Benutzte Objekte | |
| Sofort beenden … | ⌥⌘⎋ |
| Ruhezustand · Neustart … · Ausschalten … | |
| Bildschirm sperren | ⌃⌘Q |
| „Name“ abmelden … | ⇧⌘Q |

Hauptanlaufstelle für Programme ist das Dock: das Symbol „Programme“ (wie Launchpad) zeigt alle Programme mit Suche. Dasselbe Fenster öffnet die Cmd-Taste allein (Suche) und das Zusammenziehen mit vier Fingern.

- `boskoop-apfelmenue`: das Menü (Python/GTK). Es startet beim Anmelden im Hintergrund (`/etc/xdg/autostart`), damit es ohne Wartezeit aufgeht. Der Knopf in der Leiste ist ein Xfce-Starter, der `boskoop-apfelmenue-zeigen` aufruft.
- `boskoop-apfel`: die Fenster dahinter (Über diesen Mac, Sofort beenden, Nachfrage bei Neustart/Ausschalten/Abmelden).
- Kürzel: Toshy gibt Cmd als Strg weiter, Ctrl als Super und Option als Alt. Darum sind ⌥⌘⎋ = `<Primary><Alt>Escape`, ⌃⌘Q = `<Super><Primary>q`, ⇧⌘Q = `<Primary><Shift>q` in den Xfce-Tastenkürzeln.
- Bestehende Installation, alle Konten (auch angemeldete): `sudo sh programme/apfelmenue/einrichten.sh` (schaltet auch die Mac-Kürzel in den Programm-Menüs ein, siehe `programme/mac-kuerzel`); zurück zum Whisker-Menü: `sudo sh programme/apfelmenue/zurueck.sh`
- Neue Installationen aus der ISO haben es von Anfang an (`iso/panel-saeubern.py`, `iso/bundle-sammeln.sh`).
- Updatefest: Alle Dateien gehören keinem Paket, die Einstellungen liegen im Konto.

**English:** The pixel apple top left opens a menu like the Apple menu on a Mac, with shortcuts (Force Quit ⌥⌘⎋, Lock Screen ⌃⌘Q, Log Out ⇧⌘Q). Apps are started mainly from the dock (“Applications” icon, like Launchpad, with search); the Applications submenu lists them too. Install on an existing system for all accounts: `sudo sh programme/apfelmenue/einrichten.sh` (undo: `zurueck.sh`).
