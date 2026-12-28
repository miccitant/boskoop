# Programme installieren wie am Mac (.dmg, .pkg, .exe, .AppImage)

**Deutsch:** Wer vom Mac kommt, lädt aus Gewohnheit die Mac-Version herunter (`Zoom.pkg`, `Discord.dmg`) oder bekommt eine `.exe` geschickt. Bisher passierte beim Doppelklick nichts oder ein Archivprogramm ging auf. Jetzt erklärt boskoop freundlich, was los ist, und hilft mit einem Klick weiter:

| Fall | Beispiel | Knopf |
|---|---|---|
| Gibt es im App Store (Flathub) | Zoom, Spotify, Discord, Signal, Telegram, Steam, VLC, GIMP, OBS … | „Zoom laden“ installiert es gleich im Fenster (wie „Laden“ im App Store, mit Fortschrittsbalken), danach „Zoom öffnen“ |
| Ist schon da | Firefox, Thunderbird, LibreOffice (auch für Microsoft Office), KeePassXC, Minecraft (Prism) | „… öffnen“ |
| Nur im Browser | WhatsApp, Teams, Outlook, Notion, ChatGPT … | öffnet die Web-Version und legt sie unter Programme ab (Spotlight findet sie) |
| Nur beim Hersteller | 1Password, TeamViewer | Download-Seite |
| Unbekannt | alles andere | „Im App Store suchen“ öffnet den App Store und kopiert den Namen (⌘V) |

Bei `.dmg` und `.pkg` gibt es zusätzlich „Trotzdem auspacken“ (7-Zip): praktisch für Schriften, Bilder oder Anleitungen, die in einem Mac-Abbild stecken.

## AppImage: „In Programme ziehen“

Linux-Programme, die als einzelne `.AppImage`-Datei kommen (z. B. Obsidian, Joplin, Kdenlive), gingen per Doppelklick bisher gar nicht auf (nicht startbar). Jetzt fragt boskoop einmal, wie das Kopieren in den Programme-Ordner am Mac:

- **In Programme legen und öffnen:** Die Datei wandert in den Ordner `~/Programme`, wird startbar und bekommt mit Namen und Symbol (aus der AppImage gelesen) einen Eintrag unter Programme. Spotlight und das Dock-Symbol Programme finden sie. Eine neue Version ersetzt die alte (die alte kommt in den Papierkorb).
- **Nur öffnen:** einmal starten, ohne etwas abzulegen.
- **Löschen:** die Datei aus `~/Programme` in den Papierkorb ziehen. Der Eintrag verschwindet beim nächsten Startversuch von selbst.
- Fehlt `libfuse2`, startet die AppImage trotzdem (`APPIMAGE_EXTRACT_AND_RUN=1`).
- Name und Symbol liest boskoop mit `unsquashfs` (Paket `squashfs-tools`) direkt aus der Datei. Gestartet und startbar gemacht wird sie erst nach „Installieren“ oder „Öffnen“. Prüfung: `python3 -I programme/fremde-programme/pruefen-appimage.py`.
- `.deb`-Pakete öffnet Mints Paket-Installer (Captain) mit „Installieren“-Knopf.

## Ein Fenster für jedes Linux-Programm (boskoop-installieren)

Viele Download-Seiten bieten dasselbe Programm drei- oder viermal an (Flatpak, AppImage, .deb, .tar.gz). Am Mac gibt es diese Wahl nicht, also soll sie auch hier egal sein: **Jede** dieser Dateien öffnet dasselbe Fenster „„StarDeck“ installieren?“ mit einem Knopf **Installieren**. Danach liegt das Programm unter Programme, im Dock und in der Lupe; der Knopf heißt dann „StarDeck öffnen“.

| Datei | Was passiert |
|---|---|
| `.flatpak`, `.flatpakref`, `.flatpakrepo` | `boskoop-flatpak` (siehe unten) |
| `.AppImage` | kommt nach `~/Programme`, Eintrag mit Name und Symbol (wie bisher `boskoop-appimage`) |
| `.deb` | `pkexec apt-get install` (holt fehlende Abhängigkeiten), Name und Symbol aus dem Paket |
| `.tar.gz`, `.tar.xz`, `.zip` … mit Programm | ausgepackt nach `~/.local/share/boskoop/pfluecker/apps/`, Programm und Symbol gesucht; steckt nur eine AppImage/.deb/.flatpak drin, wird die installiert |
| Tor Browser (`tor-browser-linux-….tar.xz` von torproject.org) | wie jedes Archiv; gestartet wird das Skript, das der mitgelieferte `.desktop`-Eintrag nennt. Er aktualisiert sich selbst, ein zweites Installieren lässt den Ordner mit den Lesezeichen in Ruhe. Prüfung: `python3 -I programme/pfluecker/pruefen-archiv.py` |
| Archiv ohne Programm (Fotos.zip) | wird wie gewohnt daneben ausgepackt (`boskoop-auspacken` fragt vorher `boskoop-installieren --ist-programm`; geprüft werden nur Archive mit „linux/x64/amd64“ im Namen) |
| `.rpm` | erklärt, dass auf der Seite meist auch .flatpak/.AppImage/.deb liegt |

- **Gleich nach dem Herunterladen** fragt boskoop von selbst (wie Safari am Mac): die systemd-Pfad-Einheit `boskoop-downloads.path` (Benutzer, gestartet von `/etc/xdg/autostart/boskoop-downloads-wache.desktop`) ruft `boskoop-installieren --neu-geladen` auf, sobald sich in `~/Downloads` etwas tut. Kein Dauerprozess. Jede Datei wird nur einmal angeboten; „Später“ schließt. Ausschalten: Datei `~/.config/boskoop/nach-download-nicht-fragen` anlegen.
- Installiert wird mit dem Pflücker (`pfluecker_laden`, Schlüssel `datei:<name>`): Entfernen geht wie am Mac im Obstkorb (lange drücken, ×) oder im Pflücker.
- Test ohne Fenster: `boskoop-installieren --test Datei`.

## Flatpak-Dateien: Doppelklick installiert

`.flatpakref`, `.flatpak` und `.flatpakrepo` öffnet `boskoop-flatpak`: ein Hinweisfenster mit Name und Beschreibung, Knopf **Installieren**, Fortschrittsbalken, danach **… öffnen**. Ist das Programm schon da, gibt es gleich „Öffnen“.

- Mints Anwendungsverwaltung (`mintinstall-fp-handler`) blieb bei `.flatpakref` auf der Startseite stehen und installierte nichts; für `.flatpak` war gar kein Programm eingetragen, Thunar fragte „Öffnen mit …“ (gefunden 2026-12-18 am MacBook Pro 2012).
- Installiert systemweit (`flatpak install --system --from` bzw. `--bundle`; ein Bundle fragt nach dem Passwort). Konten ohne Admin-Rechte installieren nur für sich (`--user`).
- **Fortschritt:** flatpak zeigt ihn nur in einem Terminal, darum läuft es in einem unsichtbaren (pty). Das Fenster zeigt „150 von 400 MB“ über alle Teile zusammen; „Abbrechen“ geht auch während des Ladens.
- **Nur ein Fenster:** Die Downloads-Wache und ein Doppelklick öffneten beide eins. Jetzt holt der zweite Aufruf das vorhandene nach vorn (`nur_einmal` in `boskoop_hinweis.py`). Prüfung: `python3 -I programme/fremde-programme/pruefen-flatpak.py`.
- Test ohne Fenster: `boskoop-flatpak --test Datei.flatpakref` Die Zuordnung `.deb` → `captain.desktop` trägt boskoop selbst ein: Mint verweist in `/usr/share/applications/mimeapps.list` auf das nicht installierte gdebi, sonst öffnete die Archivverwaltung die Pakete (gefunden 2026-12-17 mit Setzling-Linux.deb).

## Technik

- Programme: `boskoop-fremdes-programm`, `boskoop-appimage`; Hinweisfenster wie am Mac (ohne Titelleiste, runde Ecken, Symbol oben, Knöpfe untereinander) aus `boskoop_hinweis.py` (nach `/usr/share/boskoop/lib`, auch für spätere Dialoge) (Python/GTK, läuft nur, solange der Dialog offen ist). Liste der Programme oben in der Datei (`PROGRAMME`).
- Zuordnung: `/etc/xdg/mimeapps.list` für `application/x-apple-diskimage`, `application/x-xar` (.pkg), `.exe`- und `.msi`-Typen sowie `application/vnd.appimage` und `application/vnd.debian.binary-package` (Captain). Das boskoop-Paket trägt sie bei jeder Aktualisierung ein, aber nur, wenn noch nichts anderes eingestellt ist (z. B. Wine bleibt).
- Test ohne Fenster: `boskoop-fremdes-programm --test Discord.dmg`
- Einzeln einrichten: `sudo sh einrichten.sh`, rückgängig `sudo sh zurueck.sh`.

**English:** Double-clicking a Mac or Windows program (`.dmg`, `.pkg`, `.exe`, `.msi`) now explains that it won't run on Linux and offers the Linux version in one click: installs it from Flathub right in the dialog, the already installed app, a web app added to Applications, or the maker's download page. Unknown apps open the App Store with the name copied to the clipboard. Any downloaded Linux app file (`.flatpak`, `.flatpakref`, `.AppImage`, `.deb`, or a `.tar.gz`/`.zip` with an app inside) opens the same “Install?” window (`boskoop-installieren`); one click installs it into Applications, the Dock and Spotlight. Right after a download finishes, boskoop offers it by itself (user systemd path unit watching `~/Downloads`). `.dmg`/`.pkg` can still be unpacked with 7-Zip. Double-clicking an `.AppImage` asks once and then moves it to `~/Applications` (shown as `~/Programme` in German), makes it executable and adds it with its own name and icon to Applications and Spotlight.
