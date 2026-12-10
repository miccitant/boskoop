# Mac-Lieblinge

Was Mac-Umsteiger am meisten vermissen, als kleine eigene Programme (wenig RAM, keine Apple-Grafiken).

| Funktion | Taste / Ort | Programm |
|---|---|---|
| Kontrollzentrum (WLAN, Bluetooth, Nicht stören, Nachtmodus, Helligkeit, Ton) | Symbol oben rechts | `boskoop-kontrollzentrum` |
| Mitteilungszentrale mit Kalender, Wetter, Erinnerungen | Klick auf die Uhr | `boskoop-mitteilungen` |
| Nachtmodus (Night Shift), Sonnenuntergang bis -aufgang | Kontrollzentrum | `boskoop-nachtschicht` |
| ⌘Tab mit großen App-Symbolen, nur Apps | ⌘Tab | xfwm4-Einstellungen |
| Fenster derselben App wechseln | ⌘` | `boskoop-fensterwechsel` |
| Dock-Vergrößerung | Maus übers Dock | Plank (Zoom 160 %) |
| Genie-Effekt beim Minimieren, grüner Knopf = Vollbild (⌥-Klick: maximieren) | | `programme/fenster-genie` (xfwm4-Patch) |
| Emoji-Auswahl | ⌃⌘Leertaste | `boskoop-emoji` |
| Farbige Tags im Dateimanager | Rechtsklick → Tags | `boskoop-tags` |
| Diktat, offline (Vosk) | Fn zweimal | `boskoop-diktat` |

Einrichten (alle Konten): `sudo sh programme/mac-lieblinge/einrichten.sh`
Rückgängig: `sudo sh programme/mac-lieblinge/zurueck.sh`
Pro Konto ein/aus: Willkommen-App oder `sh lieblinge-konto an|aus`.

Abschalten einzelner Teile: `~/.config/boskoop/kein-genie` (Genie aus), `wetter=aus` in `~/.config/boskoop/mitteilungen.conf`, `plan=aus` in `~/.config/boskoop/nachtschicht.conf`.

---

## English

Small own tools for what Mac switchers miss most: Control Center, Notification Center (calendar, weather, reminders), Night Shift, ⌘Tab with big icons, ⌘` same-app windows, dock magnification, Genie minimize and green button = full screen (xfwm4 patch), emoji picker (⌃⌘Space), Finder colour tags, offline dictation (press Fn twice). Install for all accounts: `sudo sh programme/mac-lieblinge/einrichten.sh`.
