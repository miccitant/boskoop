# Pflücker: Programme von GitHub installieren

**Deutsch:** Wer auf GitHub ein Programm entdeckt, soll es so leicht installieren können wie am Mac aus dem
App Store, ohne Terminal, ohne Bauen, ohne Linux-Wissen. Der Pflücker (Symbol: Apfel am Zweig) macht das:

1. **Link hineingeben:** einfügen, aus dem Browser ins Fenster oder aufs Dock-Symbol ziehen, oder einfach den
   Pflücker öffnen, nachdem man die Adresse kopiert hat (er bietet sie dann von selbst an). Im App Store geht
   „Von GitHub laden …“ links unten, und ein GitHub-Link in der App-Store-Suche öffnet ihn auch.
2. **Ansehen:** Name, Beschreibung, Sterne, Lizenz, Version und Bildschirmfotos aus der README.
3. **Laden:** ein Knopf, Fortschrittsbalken, danach liegt das Programm im Obstkorb, in der Lupe und (abwählbar)
   im Dock.

Welcher Weg genommen wird (der erste, den es gibt; die anderen unter „Andere Wege“):

| Weg | erkannt an | Updates |
|---|---|---|
| Flathub | Quelltext-Adresse im Flathub-Katalog auf der Platte (`appstream.xml.gz`) oder App-ID `io.github.besitzer.projekt` | Aktualisierungsverwaltung |
| Mint-/Ubuntu-Paketquellen | Feld `Homepage` in den apt-Listen | Aktualisierungsverwaltung |
| `.deb` aus den Releases | 64-Bit-Intel, Ubuntu 24.04 bevorzugt; installiert mit `apt-get` (holt Abhängigkeiten) | Pflücker täglich; bringt das Paket eine eigene Paketquelle mit (Chrome, VS Code …), von dort |
| AppImage | wie oben | Pflücker täglich; liegt wie bei boskoop-appimage in `~/Programme` |
| Flatpak (`.flatpakref`, `.flatpak`) | wie oben | Flatpak bzw. Pflücker |
| Archiv (`.tar.gz`, `.zip` mit „linux“ im Namen) | fertiges Programm darin (eigene `.desktop`-Datei oder ausführbare Datei mit Fenster-Bibliotheken) | Pflücker täglich |

**Ehrlich, wenn es nicht geht:** nur Mac/Windows, nur andere Prozessoren (ARM), nur Quelltext, keine Linux-Datei,
Werkzeug fürs Terminal ohne Fenster (dann „Trotzdem installieren“ für Profis). Aus dem Quelltext bauen tut der
Pflücker absichtlich nicht: auf alten Macs dauert das sehr lange und geht oft schief.

**Entfernen:** in der Liste „Von GitHub geladen“ (⋯ → Entfernen) oder per Rechtsklick auf den Programm-Eintrag.

## Technik

- `boskoop-pfluecker` (Fenster, GTK 3), `pfluecker_kern.py` (Link lesen, GitHub-API, Flathub/apt-Abgleich,
  Release-Dateien bewerten, Register), `pfluecker_laden.py` (installieren, entfernen, Dock). Beide Module
  landen in `/usr/share/boskoop/lib`.
- GitHub-API ohne Anmeldung (60 Anfragen je Stunde und Anschluss), Antworten 10 Minuten zwischengespeichert in
  `~/.cache/boskoop/pfluecker`.
- Register: `~/.local/share/boskoop/pfluecker/programme.json`. Updates: `/etc/xdg/autostart/boskoop-pfluecker-updates.desktop`
  ruft einmal am Tag `boskoop-pfluecker --updates` auf (nur wenn Programme aus Releases installiert sind) und zeigt
  eine Mitteilung mit „Aktualisieren“.
- Rechte: `pkexec apt-get` (boskoops Passwortfenster), Flatpak systemweit über Flatpaks eigenes Polkit.
- Ohne Fenster testen: `boskoop-pfluecker --plan github.com/localsend/localsend`. Mit nachgebildeter API:
  `PFLUECKER_API=http://127.0.0.1:8765`, eigener Flathub-Katalog: `PFLUECKER_FLATHUB=datei.xml.gz`.

**English:** Picker installs programs found on GitHub without a terminal: paste or drag the link (or copy it and
open Picker), look at the card, click Get. It prefers the same app on Flathub, then the Mint/Ubuntu repositories,
then release files (.deb, AppImage, Flatpak, Linux archive) for 64-bit Intel. It adds menu, Loupe and Dock entries,
checks GitHub releases for updates once a day and removes programs again. It never builds from source and says
honestly when something only exists for Mac/Windows, ARM, as source code or as a terminal tool.
