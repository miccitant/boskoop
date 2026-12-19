# Apfel-Menü / Apple-style menu

**Deutsch:** Oben links sitzt der Pixel-Apfel. Ein Klick öffnet ein Menü wie das Apple-Menü am Mac, mit den Tastenkürzeln rechts:

| Eintrag | Kürzel |
|---|---|
| Über diesen Mac | |
| Systemeinstellungen … · App Store … · Softwareaktualisierung … | |
| Programme ▸ (alle Programme nach Kategorien) · Benutzte Objekte | |
| Hilfe & Feedback ▸ (Häufige Fragen, Anleitung, Frage/Wunsch/Fehler, Modell-Liste, „Mein Mac lebt wieder“, Mitmachen, Roadmap, Spenden) | |
| Sofort beenden … | ⌥⌘⎋ |
| Ruhezustand · Neustart … · Ausschalten … | |
| Bildschirm sperren | ⌃⌘Q |
| „Name“ abmelden … | ⇧⌘Q |

Hauptanlaufstelle für Programme ist das Dock: das Symbol „Programme“ (wie Launchpad) zeigt alle Programme mit Suche. Dasselbe Fenster öffnet das Zusammenziehen mit vier Fingern.

- `boskoop-apfelmenue`: das Menü (Python/GTK). Es startet beim Anmelden im Hintergrund (`/etc/xdg/autostart`), damit es ohne Wartezeit aufgeht. Der Knopf in der Leiste ist ein Xfce-Starter, der `boskoop-apfelmenue-zeigen` aufruft.
- `boskoop-apfel`: die Fenster dahinter (Über diesen Mac, Sofort beenden, Nachfrage bei Neustart/Ausschalten/Abmelden).
- `boskoop-apfel link ZIEL` öffnet eine Hilfe- oder Mitmach-Seite im Browser, auf Deutsch oder Englisch je nach Systemsprache (Ziele in `LINKS`). Die Formulare für die Modell-Liste und „Mein Mac lebt wieder“ bekommen Modell und Kennung des Macs schon eingetragen. Auch die Willkommenstour nutzt das.
- Kürzel: Toshy gibt Cmd als Strg weiter, Ctrl als Super und Option als Alt. Darum sind ⌥⌘⎋ = `<Primary><Alt>Escape`, ⌃⌘Q = `<Super><Primary>q`, ⇧⌘Q = `<Primary><Shift>q` in den Xfce-Tastenkürzeln.
- Bestehende Installation, alle Konten (auch angemeldete): `sudo sh programme/apfelmenue/einrichten.sh` (schaltet auch die Mac-Kürzel in den Programm-Menüs ein, siehe `programme/mac-kuerzel`); zurück zum Whisker-Menü: `sudo sh programme/apfelmenue/zurueck.sh`
- Neue Installationen aus der ISO haben es von Anfang an (`iso/panel-saeubern.py`, `iso/bundle-sammeln.sh`).
- Updatefest: Alle Dateien gehören keinem Paket, die Einstellungen liegen im Konto.

**English:** The pixel apple top left opens a menu like the Apple menu on a Mac, with shortcuts (Force Quit ⌥⌘⎋, Lock Screen ⌃⌘Q, Log Out ⇧⌘Q). “Help & Feedback” opens the FAQ, the guide, the feedback forms (model report and “My Mac lives again” come pre-filled with the Mac's model), how to contribute, the roadmap and a donation link (`boskoop-apfel link ZIEL`). Apps are started mainly from the dock (“Applications” icon, like Launchpad, with search); the Applications submenu lists them too. Install on an existing system for all accounts: `sudo sh programme/apfelmenue/einrichten.sh` (undo: `zurueck.sh`).
