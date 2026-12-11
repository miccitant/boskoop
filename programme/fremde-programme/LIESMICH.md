# Programme für andere Computer (.dmg, .pkg, .exe)

**Deutsch:** Wer vom Mac kommt, lädt aus Gewohnheit die Mac-Version herunter (`Zoom.pkg`, `Discord.dmg`) oder bekommt eine `.exe` geschickt. Bisher passierte beim Doppelklick nichts oder ein Archivprogramm ging auf. Jetzt erklärt boskoop freundlich, was los ist, und hilft mit einem Klick weiter:

| Fall | Beispiel | Knopf |
|---|---|---|
| Gibt es im App Store (Flathub) | Zoom, Spotify, Discord, Signal, Telegram, Steam, VLC, GIMP, OBS … | „Zoom für Linux holen“ öffnet die Seite im App Store, dort „Installieren“ |
| Ist schon da | Firefox, Thunderbird, LibreOffice (auch für Microsoft Office), KeePassXC, Minecraft (Prism) | „… öffnen“ |
| Nur im Browser | WhatsApp, Teams, Outlook, Notion, ChatGPT … | öffnet die Web-Version und legt sie unter Programme ab (Spotlight findet sie) |
| Nur beim Hersteller | 1Password, TeamViewer | Download-Seite |
| Unbekannt | alles andere | „App Store öffnen“, der Name ist schon kopiert (⌘V) |

Bei `.dmg` und `.pkg` gibt es zusätzlich „Trotzdem auspacken“ (7-Zip): praktisch für Schriften, Bilder oder Anleitungen, die in einem Mac-Abbild stecken.

- Programm: `boskoop-fremdes-programm` (Python/GTK, läuft nur, solange der Dialog offen ist). Liste der Programme oben in der Datei (`PROGRAMME`).
- Zuordnung: `/etc/xdg/mimeapps.list` für `application/x-apple-diskimage`, `application/x-xar` (.pkg), `.exe`- und `.msi`-Typen. Das boskoop-Paket trägt sie bei jeder Aktualisierung ein, aber nur, wenn noch nichts anderes eingestellt ist (z. B. Wine bleibt).
- Test ohne Fenster: `boskoop-fremdes-programm --test Discord.dmg`
- Einzeln einrichten: `sudo sh einrichten.sh`, rückgängig `sudo sh zurueck.sh`.

**English:** Double-clicking a Mac or Windows program (`.dmg`, `.pkg`, `.exe`, `.msi`) now explains that it won't run on Linux and offers the Linux version in one click: its App Store page (Flathub), the already installed app, a web app added to Applications, or the maker's download page. Unknown apps open the App Store with the name copied to the clipboard. `.dmg`/`.pkg` can still be unpacked with 7-Zip.
